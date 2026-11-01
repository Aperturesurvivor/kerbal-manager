"""Discover owned game files and prepare isolated, version-pinned game bases."""
import json
import os
import queue
from pathlib import Path
import re
import secrets
import shutil
import sys
import threading
import time
import uuid

from .files import ManagerError, check_space, copy_profile, read_json, tree_bytes, validate_game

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

    def status(self, pending_deletions=()):
        detected = self.sources()
        cached = {}
        for directory in self.root.iterdir():
            if directory.name.startswith('.') or directory.is_symlink() or not directory.is_dir():
                continue
            record = read_json(directory / '.vector-base.json')
            version = record.get('version')
            if not version:
                identity = [directory.stat().st_dev, directory.stat().st_ino]
                pending = next((p for p in pending_deletions if p.get('owned') and p.get('result') is None and p.get('identity') == identity and directory.name == 'macos-' + p['version']), None)
                if pending: version = pending['version']
            if not isinstance(version, str) or not re.fullmatch(r'\d+\.\d+\.\d+', version) or directory.name != 'macos-' + version:
                continue
            ready = False
            try:
                _, detected_version = validate_game(directory)
                ready = version == detected_version and record.get('version') == version
            except (ManagerError, OSError):
                pass
            cached[version] = {**record, 'ready': ready, 'logicalBytes': tree_bytes(directory)}
        available = {item['version']: dict(item) for item in self.catalog.get('versions', [])}
        for item in detected:
            available.setdefault(item['version'], {'version': item['version']})
        for version, item in cached.items():
            available.setdefault(version, {'version': version})
        versions = []
        for version, item in available.items():
            local = next((source for source in detected if source['version'] == version), None)
            versions.append({'version': version, 'ready': cached.get(version, {}).get('ready', False), 'cached': version in cached, 'incomplete': version in cached and not cached[version]['ready'], 'detected': bool(local),
                             'logicalBytes': cached.get(version, {}).get('logicalBytes', 0),
                             'source': local['source'] if local else None,
                             'downloadBytes': item.get('downloadBytes', 0), 'downloadable': bool(item.get('manifest')) and sys.platform == 'darwin',
                             'dlc': cached.get(version, {}).get('dlc', local.get('dlc', False) if local else False)})
        versions.sort(key=lambda item: tuple(map(int, item['version'].split('.'))), reverse=True)
        return {'versions': versions, 'detectedCount': len(detected), 'helperAvailable': self.helper.is_file(),
                'steamConnected': (self.session_home / 'user.json').is_file(), 'platform': 'macos'}

    def deletion_target(self, version, pending_identity=None):
        if not isinstance(version, str) or not re.fullmatch(r'\d+\.\d+\.\d+', version):
            raise ManagerError('Choose an installed KSP version.')
        destination = self.root / ('macos-' + version)
        if self.root.is_symlink() or self.root.resolve() != self.home.resolve() / 'game-bases':
            raise ManagerError('The game cache location needs inspection before deletion.')
        if destination.is_symlink(): raise ManagerError('A linked game cache cannot be deleted here.')
        if not destination.exists(): return destination
        marker = destination / '.vector-base.json'
        identity = [destination.stat().st_dev, destination.stat().st_ino]
        if not destination.is_dir() or marker.is_symlink() or (read_json(marker).get('version') != version and identity != pending_identity):
            raise ManagerError('This folder is not a recognized Vector game cache.')
        return destination

    def delete_base(self, version, pending_identity=None):
        """Remove only an owned cache; caller holds the shared operation lock."""
        destination = self.deletion_target(version, pending_identity)
        if not destination.exists(): return {'version': version, 'removed': False}
        marker = destination / '.vector-base.json'
        # Keep ownership metadata until last so an interrupted cleanup can retry.
        for child in destination.iterdir():
            if child.name == marker.name: continue
            if child.is_symlink() or not child.is_dir(): child.unlink()
            else: shutil.rmtree(child)
        marker.unlink(missing_ok=True); destination.rmdir()
        return {'version': version, 'removed': True}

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
            raise ManagerError('Vector never accepts Steam credentials. Continue in the Steam client.')
        with self.auth_lock:
            current = self.auth.get(job_id, {})
            channel = self.inputs.get(job_id)
            if channel is None or payload.get('inputId') != current.get('inputId') or current.get('phase') != 'method':
                raise ManagerError('That Steam sign-in prompt expired. Use the current prompt.')
            if payload.get('method') not in ('steam',):
                raise ManagerError('Continue in the Steam client.')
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
            # Steam chooses the download volume and manages its own allocation.
            # Vector checks its copy headroom when importing the finished game.
            check_space(self.home)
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
        # Authentication stays in the actual Steam client. Vector receives only
        # installed game files; it never imports Steam cookies or login tokens.
        return self.wait_for_steam_client(item, report, cancelled, job_id)
