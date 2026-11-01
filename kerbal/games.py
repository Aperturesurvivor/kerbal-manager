"""Discover owned game files and prepare isolated, version-pinned game bases."""
import codecs
import hashlib
import json
import os
import queue
from pathlib import Path
import re
import secrets
import selectors
import shutil
import signal
import subprocess
import sys
import threading
import time
import uuid

from .files import ManagerError, check_space, copy_profile, read_json, validate_game

HELPER_VERSION = "3.4.0"
HELPER_SHA256 = "e5588dff802b7395b22b308ee796dd57bacbbbb2decddb12fd94101cb4f40fa5"
CATALOG = Path(__file__).resolve().parent.parent / "media/game-versions.json"


def vdf_values(text, key):
    """Read only quoted values needed for discovery, never account config."""
    return [value.replace('\\\\', '\\').replace('\\"', '"') for value in
            re.findall(r'"' + re.escape(key) + r'"\s*"((?:\\.|[^"\\])*)"', text)]


def discover_games(user_home=None, known=(), platform=None):
    home = Path(user_home or Path.home())
    platform = platform or sys.platform
    candidates = [(str(value), "Known game") for value in known if value]
    if os.environ.get("KSP_ROOT"):
        candidates.append((os.environ["KSP_ROOT"], "Configured game"))
    steam_roots = [home / "Library/Application Support/Steam", home / ".steam/steam", home / ".local/share/Steam"]
    if platform == "win32":
        steam_roots += [Path(os.environ.get("PROGRAMFILES(X86)", "C:/Program Files (x86)")) / "Steam"]
    libraries = set(steam_roots)
    for steam in steam_roots:
        metadata = steam / "steamapps/libraryfolders.vdf"
        if metadata.is_file():
            try:
                libraries.update(Path(value) for value in vdf_values(metadata.read_text(errors="replace")[:1024*1024], "path"))
            except OSError:
                pass
    blocked = []
    for library in sorted(libraries):
        manifest = library / "steamapps/appmanifest_220200.acf"
        if manifest.is_file():
            try:
                text = manifest.read_text(errors="replace")[:65536]
                flags = vdf_values(text, 'StateFlags')
                folders = vdf_values(text, 'installdir')
                if flags and flags[0] != '4':
                    blocked += [(library / 'steamapps/common' / folder).resolve() for folder in folders if Path(folder).name==folder]
                    continue
                for folder in folders:
                    if Path(folder).name == folder:
                        candidates.append((library / "steamapps/common" / folder, "Steam"))
            except OSError:
                pass
        candidates.append((library / "steamapps/common/Kerbal Space Program", "Steam"))
    candidates += [(home / "GOG Games/Kerbal Space Program", "GOG"),
                   (home / "Games/Kerbal Space Program", "Game folder"),
                   (Path("/Applications/Kerbal Space Program"), "Game folder")]
    epic = [home / "Library/Application Support/Epic/EpicGamesLauncher/Data/Manifests"]
    if platform == "win32":
        epic.append(Path(os.environ.get("PROGRAMDATA", "C:/ProgramData")) / "Epic/EpicGamesLauncher/Data/Manifests")
    for manifests in epic:
        for manifest in list(manifests.glob("*.item"))[:1000]:
            data = read_json(manifest)
            if str(data.get("DisplayName", "")).casefold() == "kerbal space program" and data.get("InstallLocation"):
                candidates.append((data["InstallLocation"], "Epic"))
    found, seen = [], set()
    for candidate, source in candidates:
        try:
            if any(Path(candidate).expanduser().resolve().is_relative_to(root) for root in blocked):
                continue
            root, version = validate_game(candidate)
            if root in seen:
                continue
            seen.add(root)
            found.append({"path": str(root), "version": version, "source": source,
                          "dlc": (root / "GameData/SquadExpansion").is_dir()})
        except (OSError, ManagerError, ValueError):
            continue
    return found


def qr_svg(rows):
    """Convert the helper's terminal QR into an image, without external services."""
    width = max((len(row) for row in rows), default=0)
    if not width or len(rows) > 120 or width > 240:
        return ""
    cells = []
    for y, row in enumerate(rows):
        for x, char in enumerate(row):
            if char == "█":
                cells.append(f'<rect x="{x}" y="{y*2}" width="1" height="2"/>')
            elif char in "▀▄":
                cells.append(f'<rect x="{x}" y="{y*2+(char == "▄")}" width="1" height="1"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-4 -4 {width+8} {len(rows)*2+8}" '
            'role="img" aria-label="Steam sign-in QR code" shape-rendering="crispEdges">'
            f'<path fill="white" d="M-4-4H{width+4}V{len(rows)*2+4}H-4Z"/>'
            '<g fill="black">' + ''.join(cells) + '</g></svg>')


class GameLibrary:
    def __init__(self, home, known=lambda: (), discover=True, user_home=None, catalog=CATALOG):
        self.home = Path(home)
        self.root = self.home / "game-bases"
        self.root.mkdir(exist_ok=True, mode=0o700)
        self.known = known
        self.discovery_enabled = discover
        self.user_home = user_home
        self.catalog = read_json(catalog)
        self.auth = {}
        self.inputs = {}
        self.auth_lock = threading.Lock()

    @property
    def helper(self):
        return self.home / "tools" / f"DepotDownloader-{HELPER_VERSION}" / "DepotDownloader"

    @property
    def session_home(self):
        return self.home / "steam-session"

    def sources(self):
        known = [value for value in self.known() if value]
        if self.discovery_enabled:
            return discover_games(self.user_home, known)
        result = []
        for value in known:
            try:
                root, version = validate_game(value)
                result.append({"path": str(root), "version": version, "source": "Known game", "dlc": (root / "GameData/SquadExpansion").is_dir()})
            except (ManagerError, OSError):
                pass
        return result

    def status(self):
        detected = self.sources()
        ready = {}
        for directory in self.root.iterdir():
            if directory.name.startswith('.') or directory.is_symlink() or not directory.is_dir():
                continue
            record = read_json(directory / '.vector-base.json')
            try:
                _, version = validate_game(directory)
                if record.get('version') == version:
                    ready[version] = record
            except (ManagerError, OSError):
                pass
        available = {item['version']: dict(item) for item in self.catalog.get('versions', [])}
        for item in detected:
            available.setdefault(item['version'], {'version': item['version']})
        for version, item in ready.items():
            available.setdefault(version, {'version': version})
        versions = []
        for version, item in available.items():
            local = next((source for source in detected if source['version'] == version), None)
            versions.append({'version': version, 'ready': version in ready, 'detected': bool(local),
                             'source': local['source'] if local else None,
                             'downloadBytes': item.get('downloadBytes', 0), 'downloadable': bool(item.get('manifest')) and sys.platform == 'darwin',
                             'dlc': ready.get(version, {}).get('dlc', local.get('dlc', False) if local else False)})
        versions.sort(key=lambda item: tuple(map(int, item['version'].split('.'))), reverse=True)
        return {'versions': versions, 'detectedCount': len(detected), 'helperAvailable': self.helper.is_file(),
                'steamConnected': (self.session_home / 'user.json').is_file(), 'platform': 'macos'}

    def auth_for(self, job_id):
        with self.auth_lock:
            return dict(self.auth.get(job_id, {}))

    def set_auth(self, job_id, value=None):
        with self.auth_lock:
            if value is None:
                self.auth.pop(job_id, None)
            else:
                self.auth[job_id] = value

    def submit_auth(self, job_id, payload):
        """Accept a sign-in route; Vector never accepts passwords or Guard codes."""
        if any(key in payload for key in ('password', 'username', 'code', 'token')):
            raise ManagerError('Enter Steam credentials only in Steam itself. Use mobile approval or the Steam client.')
        with self.auth_lock:
            current = self.auth.get(job_id, {})
            channel = self.inputs.get(job_id)
            if channel is None or payload.get('inputId') != current.get('inputId') or current.get('phase') != 'method':
                raise ManagerError('That Steam sign-in prompt expired. Use the current prompt.')
            if payload.get('method') not in ('qr', 'steam'):
                raise ManagerError('Choose Steam mobile approval or the Steam client.')
            self.auth[job_id] = {'phase':'connecting', 'message':'Waiting for Steam…'}
            channel.put({'method':payload['method']})
        return {'submitted':True}

    def wait_for_input(self, job_id, phase, message, report, cancelled):
        self.set_auth(job_id, {'phase':phase, 'inputId':secrets.token_urlsafe(16), 'message':message})
        report(message)
        started = time.monotonic()
        while time.monotonic()-started < 600:
            if cancelled():
                raise ManagerError('Steam sign-in cancelled. Select the version again to resume.')
            try:
                return self.inputs[job_id].get(timeout=.25)
            except queue.Empty:
                continue
        raise ManagerError('Steam sign-in timed out. Retry setup to continue.')

    def prepare(self, version, report, cancelled, job_id):
        if not isinstance(version, str) or not re.fullmatch(r'\d+\.\d+\.\d+', version):
            raise ManagerError('Choose a listed KSP version.')
        destination = self.root / ('macos-' + version)
        if destination.exists() or destination.is_symlink():
            record = read_json(destination / '.vector-base.json')
            if destination.is_symlink() or not record:
                raise ManagerError('The cached game base needs inspection before reuse.')
            _, detected = validate_game(destination)
            if detected != version or record.get('version') != version:
                raise ManagerError('The cached game version changed. It will not be used.')
            report('Using the prepared KSP ' + version + ' base.')
            return destination
        source = next((item for item in self.sources() if item['version'] == version), None)
        item = next((item for item in self.catalog.get('versions', []) if item['version'] == version), None)
        if not source and not item:
            raise ManagerError('That version is not available locally or from the supported Steam catalog.')
        staging = self.root / ('.local-' + uuid.uuid4().hex if source else '.download-macos-' + version)
        if source:
            report('Found KSP ' + version + '. Preparing a clean reusable base…')
            try:
                copy_profile(source['path'], staging, 'clean', False,
                             lambda message: self.progress(message, report, cancelled))
            except BaseException:
                if staging.exists():
                    shutil.rmtree(staging)
                raise
        else:
            if sys.platform != 'darwin':
                raise ManagerError('Automatic Steam downloads currently support macOS. Local game discovery is still available.')
            # Include compressed download headroom; keep partials for a safe retry.
            check_space(self.home, item['installedBytes'] + item['downloadBytes'])
            staging.mkdir(exist_ok=True, mode=0o700)
            staging = self.download(item, staging, report, cancelled, job_id) or staging
        try:
            self.progress('Checking the downloaded game version…', report, cancelled)
            _, detected = validate_game(staging)
            if detected != version:
                raise ManagerError(f'Expected KSP {version}, but found {detected}. The profile was not changed.')
            if not source and not (staging / 'KSP.app/Contents/MacOS/KSP').is_file():
                raise ManagerError('The Steam download is incomplete: the macOS game executable is missing.')
            # A base contains game files, never a source profile's preferences.
            for name in ('settings.cfg', 'PartDatabase.cfg'):
                (staging / name).unlink(missing_ok=True)
            record = {'version': version, 'platform': 'macos', 'source': source['source'] if source else 'Steam',
                      'manifest': item['manifest'] if item and not source else None,
                      'dlc': (staging / 'GameData/SquadExpansion').is_dir()}
            (staging / '.vector-base.json').write_text(json.dumps(record))
            staging.rename(destination)
        except BaseException:
            if source and staging.exists():
                shutil.rmtree(staging)
            raise
        return destination

    def progress(self, message, report, cancelled):
        if cancelled():
            raise ManagerError('Game preparation cancelled. You can retry to resume a download.')
        check_space(self.home)
        report(message)

    def download(self, item, destination, report, cancelled, job_id):
        with self.auth_lock:
            self.inputs[job_id] = queue.Queue()
        try:
            return self._download(item, destination, report, cancelled, job_id)
        finally:
            self.set_auth(job_id)
            with self.auth_lock:
                self.inputs.pop(job_id, None)

    def wait_for_steam_client(self, item, report, cancelled, job_id):
        message = ('Install KSP ' + item['version'] + ' in Steam. Vector will continue when it is ready.')
        self.set_auth(job_id, {'phase':'steam-client', 'message':message,
                              'steamUrl':'steam://install/220200' if item['branch']=='public' else 'steam://gameproperties/220200/betas',
                              'version':item['version']})
        report(message)
        started = time.monotonic()
        while time.monotonic()-started < 3600:
            if cancelled():
                raise ManagerError('Waiting for Steam cancelled. Your Steam installation is unchanged by Vector.')
            source = next((game for game in self.sources() if game['version']==item['version']), None)
            if source:
                destination = self.root / ('.steam-client-' + uuid.uuid4().hex)
                try:
                    copy_profile(source['path'], destination, 'clean', False,
                                 lambda message:self.progress(message, report, cancelled))
                except BaseException:
                    if destination.exists():shutil.rmtree(destination)
                    raise
                return destination
            time.sleep(.5)
        raise ManagerError('Steam preparation timed out. Retry after Steam finishes installing the selected version.')

    def _download(self, item, destination, report, cancelled, job_id):
        self.session_home.mkdir(exist_ok=True, mode=0o700)
        self.session_home.chmod(0o700)
        user = read_json(self.session_home / 'user.json').get('username')
        if self.helper.is_file() and isinstance(user, str) and re.fullmatch(r'[A-Za-z0-9_]{1,64}', user):
            auth_args = ['-username', user, '-remember-password']
        else:
            choice = self.wait_for_input(job_id, 'method', 'Connect Steam to download this game version.', report, cancelled)
            if choice['method'] == 'steam':
                choice.clear()
                return self.wait_for_steam_client(item, report, cancelled, job_id)
            auth_args = ['-qr', '-remember-password']
            choice.clear()
        if not self.helper.is_file():
            raise ManagerError('Mobile approval needs the Steam download helper. You can use the Steam client instead.')
        if hashlib.sha256(self.helper.read_bytes()).hexdigest() != HELPER_SHA256:
            raise ManagerError('The Steam helper does not match the approved version. Reinstall the pinned helper.')
        self.set_auth(job_id, {'phase':'connecting', 'message':'Connecting to Steam…'})
        command = [str(self.helper), '-app', '220200', '-depot', item['depot'], '-manifest', item['manifest'],
                   '-branch', item['branch'], '-dir', str(destination), '-os', 'macos', '-osarch', '64',
                   '-loginid', str(secrets.randbelow(2**31-1)+1), '-max-downloads', '8', '-validate', *auth_args]
        report('Connecting to Steam…')
        process = subprocess.Popen(command, cwd=self.session_home, stdin=subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True,
                                   env={**os.environ, 'DOTNET_EnableDiagnostics': '0'}, umask=0o077)
        decoder = codecs.getincrementaldecoder('utf-8')(errors='replace')
        pending, qr, collecting, last_report, last_progress = '', [], False, 0.0, time.monotonic()
        selector = selectors.DefaultSelector()
        selector.register(process.stdout, selectors.EVENT_READ)
        started = time.monotonic()
        failure = None

        def consume(line):
            nonlocal qr, collecting, last_report, failure, last_progress
            line = re.sub(r'\x1b\[[0-9;]*[A-Za-z]', '', line).rstrip('\r')
            if 'Use the Steam Mobile App to sign in with this QR code:' in line:
                collecting = True; qr = []
                report('Scan the QR code with the Steam mobile app to continue.')
                return
            if collecting and (not line.strip() or set(line) <= set(' █▀▄')):
                qr.append(line)
                if len(qr) > 120:
                    raise ManagerError('The Steam helper returned an invalid QR code.')
                image = qr_svg(qr)
                if image:
                    self.set_auth(job_id, {'qrSvg': image, 'message': 'Scan with the Steam mobile app and approve the sign-in.'})
                return
            collecting = False
            match = re.search(r"Logging '([A-Za-z0-9_]{1,64})' into Steam3", line) or re.search(r'-username ([A-Za-z0-9_]{1,64}) -remember-password', line)
            if match:
                file = self.session_home / 'user.json'
                file.write_text(json.dumps({'username': match[1]})); file.chmod(0o600)
                self.set_auth(job_id)
            if any(value in line for value in ('not available from this account', 'No manifest request code', 'Failed to authenticate', 'Unable to login', 'Insufficient privileges', 'InvalidPassword', 'Access token was rejected')):
                failure = 'Steam could not authorize this version. Sign in with an account that owns KSP and retry.'
                report(failure)
            if 'Use the Steam Mobile App to confirm your sign in' in line:
                self.set_auth(job_id, {'phase':'approval', 'message':'Approve the sign-in in your Steam mobile app.'})
                report('Approve the sign-in in your Steam mobile app.')
            percent = re.search(r'(\d+(?:\.\d+)?)%\s', line)
            if percent or 'download complete' in line.lower():
                last_progress = time.monotonic(); self.set_auth(job_id)
                if time.monotonic() - last_report > .7:
                    report('Downloading KSP ' + item['version'] + (f' · {percent[1]}%' if percent else '…'))
                    last_report = time.monotonic()

        try:
            while True:
                if cancelled():
                    raise ManagerError('Game download cancelled. Select the version again to resume.')
                if time.monotonic() - started > 1800:
                    raise ManagerError('Steam preparation timed out. Select the version again to resume.')
                if failure:
                    raise ManagerError(failure)
                if time.monotonic() - last_progress > 240 and self.auth_for(job_id):
                    raise ManagerError('Steam sign-in expired. Retry to request a fresh QR code.')
                check_space(self.home)
                events = selector.select(.25)
                if events:
                    data = os.read(process.stdout.fileno(), 65536)
                    if data:
                        pending += decoder.decode(data)
                        if len(pending) > 131072:
                            raise ManagerError('Steam helper output exceeded its safe limit.')
                        while '\n' in pending:
                            line, pending = pending.split('\n', 1); consume(line)
                        if 'Enter account password for' in pending or ('Please enter' in pending and ('auth code' in pending or 'authentication code' in pending)):
                            failure = 'Steam needs a fresh sign-in. Retry setup and use mobile approval or the Steam client.'
                    elif process.poll() is not None:
                        if pending:
                            consume(pending)
                        break
                elif process.poll() is not None:
                    break
            if process.wait() != 0 or failure:
                (self.session_home / 'user.json').unlink(missing_ok=True)
                raise ManagerError(failure or 'Steam download stopped before completion. Retry to resume.')
        except BaseException:
            if failure:
                (self.session_home / 'user.json').unlink(missing_ok=True)
            raise
        finally:
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL); process.wait(timeout=5)
            selector.close(); process.stdout.close(); self.set_auth(job_id)
            for file in self.session_home.iterdir():
                if file.is_file():
                    file.chmod(0o600)
