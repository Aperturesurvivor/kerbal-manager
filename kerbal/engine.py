"""Real operations, independent of the browser, native window, or MCP transport."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import threading
import time
import uuid

from .catalog import Catalog, compatible
from .ckan import CKAN, operation_progress, parse_changes, same_changes
from .files import ManagerError, check_space, copy_profile, independent_copy, managed_root, operation_lock, profile_fingerprint, read_json, running_in, stage_restore, tree_bytes, validate_game, RECOVERY_ROOTS, RECOVERY_MANIFEST
from .store import Store
from .media import MediaLibrary
from .games import GameLibrary


def now(): return datetime.now(timezone.utc).isoformat()
def uid(): return uuid.uuid4().hex[:16]


class Engine:
    def __init__(self, home=None, catalog_file=None, ckan=None, discover=True):
        self.home = Path(home or os.environ.get("KERBAL_MANAGER_HOME") or Path.home() / "Library/Application Support/KerbalManager").expanduser().resolve()
        self.store = Store(self.home)
        (self.home / "profiles").mkdir(exist_ok=True)
        (self.home / "snapshots").mkdir(exist_ok=True)
        catalog_file = catalog_file or Path.home() / "Library/Application Support/CKAN/repos/4A85405A-KSP-default.json"
        self.media = MediaLibrary(self.home)
        self.catalog = Catalog(catalog_file, media=self.media)
        self.ckan = ckan or CKAN()
        self.catalog_startup_lock=threading.Lock()
        self.catalog_startup={'loading':False}
        self.job_lock = threading.Lock()
        self.cancel_events = {}
        self.active_job = None
        for job in self.store.all("job"):
            if job["status"] in ("running", "queued"):
                try:
                    worker_pid = job.get("workerPid", -1)
                    if worker_pid > 0:
                        os.kill(worker_pid, 0)
                        self.active_job = job["id"]
                        continue
                except (OSError, ValueError):
                    pass
                job.update(status="interrupted", message="The app stopped during this operation. Review the recovery point before continuing.", ended=now())
                self.store.put("job", job["id"], job)
                if job.get("snapshot") and self.store.get("profile", job.get("profile")):
                    p = self.store.get("profile", job["profile"]); p["needsRecovery"] = True; self.store.put("profile", p["id"], p)
        # Game sources are a library, not playable sidebar profiles. Keep existing
        # records intact, including archived sources that discovery may reuse.
        self.games = GameLibrary(self.home, known=lambda: [p.get('path') for p in self.store.all('profile') + self.store.all('game-source')], discover=discover)

    def register(self, path):
        root, version = validate_game(path)
        for p in self.store.all("profile"):
            if p.get("path") and Path(p["path"]).resolve() == root:
                if p["version"] != version:
                    if p["managed"]: raise ManagerError("This managed profile's game version changed outside the manager. Restore its original game files or create a separate profile from an installed source.")
                    p["version"] = version
                    self.store.put("profile", p["id"], p)
                return p
        p = {"id": uid(), "name": "Steam installation" if "steamapps" in str(root) else root.name, "path": str(root), "version": version, "managed": False, "created": now(), "description": "Detected installation · view-only", "needsRecovery": False}
        self.store.put("profile", p["id"], p)
        if not self.store.get("setting", "active"): self.store.put("setting", "active", p["id"])
        return p

    def idle(self):
        if any(j["status"] in ("running", "queued") for j in self.store.all("job")):
            raise ManagerError("Wait for the current operation to finish.")

    @staticmethod
    def profile_name(name):
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 60:
            raise ManagerError("Enter a profile name of 1–60 characters.")
        return name.strip()

    def profile_record(self, identifier=None):
        p = self.store.get("profile", identifier or self.store.get("setting", "active"))
        if not p or p.get("archived"): raise ManagerError("Choose or add a KSP installation first.")
        return p

    def profile(self, identifier=None):
        p = self.profile_record(identifier)
        if p.get("draft"): raise ManagerError("Configure this profile with a game version first.")
        _, detected = validate_game(p["path"])
        if detected != p["version"]: raise ManagerError("The installation game version changed. Add the source installation again to detect its current version before continuing.")
        return p

    def draft_profile(self, name):
        self.idle()
        p = {"id": uid(), "name": self.profile_name(name), "path": None, "version": None,
             "managed": True, "draft": True, "created": now(), "description": "Choose a game version in Config", "needsRecovery": False}
        self.store.put("profile", p["id"], p)
        self.store.put("setting", "active", p["id"])
        return p

    def edit_profile(self, identifier, name):
        self.idle(); p = self.profile_record(identifier)
        p["name"] = self.profile_name(name)
        return self.store.put("profile", identifier, p)

    def order_profiles(self, order):
        self.idle()
        ids = [p["id"] for p in self.store.all("profile") if not p.get("archived")]
        if not isinstance(order, list) or len(order) != len(ids) or any(not isinstance(i, str) for i in order) or set(order) != set(ids):
            raise ManagerError("Provide each current profile exactly once.")
        self.store.put("setting", "profileOrder", order)
        return order

    def archive_profile(self, identifier):
        self.idle(); p = self.profile_record(identifier)
        if p.get("path") and running_in(p["path"]): raise ManagerError("Close this profile's game before removing it.")
        p["archived"] = True
        self.store.put("profile", identifier, p)
        if self.store.get("setting", "active") == identifier:
            self.store.put("setting", "active", next((q["id"] for q in self.store.all("profile") if not q.get("archived")), None))
        return {"archived": identifier, "filesPreserved": True}

    def restore_profile(self, identifier):
        with operation_lock(self.home):
            self.idle(); p = self.store.get("profile", identifier)
            if not p or not p.get("archived"): raise ManagerError("That archived profile was not found.")
            if any(d['profile'] == identifier and not d.get('completed') for d in self.store.all('profile-delete')):
                raise ManagerError('Deletion was interrupted. Finish deleting this archived profile before restoring it.')
            p.pop("archived", None)
            return self.store.put("profile", identifier, p)

    def delete_archived_profile(self, identifier, request_id):
        """Idempotent, explicit permanent deletion of only Vector-owned trees."""
        if not isinstance(identifier,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',identifier) or not isinstance(request_id,str) or not re.fullmatch(r'[A-Za-z0-9-]{16,80}',request_id):
            raise ManagerError('Invalid profile deletion request.')
        with operation_lock(self.home):
            self.idle()
            receipt=self.store.get('profile-delete',request_id)
            if receipt and receipt['profile'] != identifier: raise ManagerError('That deletion request belongs to another profile.')
            if receipt and receipt.get('completed'): return receipt['result']
            p=self.store.get('profile',identifier)
            if not p or not p.get('archived'): raise ManagerError('Archive this profile before permanently deleting it.')
            if any(r.get('profile')==identifier and r.get('status') in ('queued','running','stopping','resolving','starting','applying','cancelling') for kind in ('assistant-run','chat-action') for r in self.store.all(kind)):
                raise ManagerError('Wait for this profile’s chat and mod operations to finish before deleting it.')
            if p.get('path') and running_in(p['path']): raise ManagerError('Close this profile’s game before deleting it.')
            def target(kind, key):
                if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',key): raise ManagerError('Invalid owned folder.')
                parent=self.home/('profiles' if kind=='profile' else 'snapshots')
                if parent.is_symlink() or parent.resolve()!=parent: raise ManagerError('The managed folder is linked; deletion is blocked.')
                folder=parent/key
                if folder.is_symlink() or (folder.exists() and not folder.is_dir()): raise ManagerError('The owned folder changed; deletion is blocked.')
                return folder
            if not receipt:
                # Reuse ownership evidence from an interrupted attempt, without
                # capturing a replacement folder's identity as a new target.
                receipt=next((d for d in self.store.all('profile-delete') if d['profile']==identifier and not d.get('completed')),None)
            if not receipt:
                targets=[]
                if p.get('managed') and p.get('path'):
                    folder=target('profile',identifier)
                    if Path(p['path'])!=folder: raise ManagerError('This profile is outside the owned workspace; deletion is blocked.')
                    targets.append(('profile',identifier))
                    for snap in self.snapshots_for_archive(identifier):
                        folder=target('snapshot',snap['id'])
                        if Path(snap['path'])!=folder: raise ManagerError('A recovery point is outside the owned workspace.')
                        targets.append(('snapshot',snap['id']))
                receipt={'profile':identifier,'revision':{k:p.get(k) for k in ('path','managed','draft','archived')},'targets':[{'kind':kind,'id':key,'identity':list((folder.lstat().st_dev,folder.lstat().st_ino)) if folder.exists() else None} for kind,key in targets for folder in [target(kind,key)]]}
            if receipt['revision']!={k:p.get(k) for k in ('path','managed','draft','archived')}: raise ManagerError('The archived profile changed. Reopen Settings.')
            self.store.put('profile-delete',request_id,receipt)
            # Check every target before removing the first one.
            for item in receipt['targets']:
                folder=target(item['kind'],item['id'])
                if folder.exists() and list((folder.lstat().st_dev,folder.lstat().st_ino))!=item['identity']:
                    raise ManagerError('An owned folder was replaced. Deletion stopped to preserve the replacement.')
            for item in receipt['targets']:
                folder=target(item['kind'],item['id'])
                if folder.exists():
                    if list((folder.lstat().st_dev,folder.lstat().st_ino))!=item['identity']: raise ManagerError('An owned folder was replaced. Deletion stopped.')
                    shutil.rmtree(folder)
            result={'deleted':identifier,'externalFilesPreserved':not bool(p.get('managed'))}
            with self.store.connection() as db:
                db.execute('BEGIN IMMEDIATE')
                for kind,key,value in db.execute('SELECT kind,id,value FROM records').fetchall():
                    record=json.loads(value)
                    if (kind in ('profile','conversation','queue','chat-permission') and key==identifier) or (kind in ('snapshot','plan','job','chat-action','assistant-run') and isinstance(record,dict) and record.get('profile')==identifier):
                        db.execute('DELETE FROM records WHERE kind=? AND id=?',(kind,key))
                receipt.update(completed=True,result=result)
                for key,value in db.execute("SELECT id,value FROM records WHERE kind='profile-delete'").fetchall():
                    old=json.loads(value)
                    if old['profile']==identifier:
                        old.update(completed=True,result=result)
                        db.execute("UPDATE records SET value=? WHERE kind='profile-delete' AND id=?",(json.dumps(old),key))
                db.execute('INSERT INTO records VALUES (?,?,?) ON CONFLICT(kind,id) DO UPDATE SET value=excluded.value',('profile-delete',request_id,json.dumps(receipt)))
            return result

    def snapshots_for_archive(self, identifier):
        return [s for s in self.store.all('snapshot') if s.get('profile')==identifier]

    def writable(self, identifier, allow_recovery=False):
        p = self.profile(identifier)
        root = managed_root(p, self.home)
        if running_in(root): raise ManagerError("Close KSP for this profile before changing its files.")
        if p.get("needsRecovery") and not allow_recovery: raise ManagerError("This profile has an interrupted operation. Restore a recovery point before making changes.")
        return p, root

    def installed_metadata(self, p):
        registry = read_json(Path(p["path"]) / "CKAN/registry.json")
        return {key: entry["source_module"] for key, entry in registry.get("installed_modules", {}).items() if isinstance(entry, dict) and entry.get("source_module")}

    def inventory(self, p):
        root = Path(p["path"])
        registry = read_json(root / "CKAN/registry.json")
        modules = self.installed_metadata(p)
        result, owned = [], set()
        for identifier, mod in modules.items():
            entry = registry.get("installed_modules", {}).get(identifier, {})
            file_map = entry.get("installed_files", {})
            paths = list(file_map) if isinstance(file_map, dict) else file_map
            for relative in paths:
                if isinstance(relative, str):
                    parts = Path(relative.replace('\\', '/')).parts
                    if len(parts) > 1 and parts[0].lower() == "gamedata": owned.add(parts[1])
            data = self.catalog.summary(mod, p["version"])
            data.update(managed=True, installedVersion=str(mod["version"]), official=mod.get("kind") == "dlc")
            try:
                latest = self.catalog.metadata(identifier, game=p["version"])
                data["availableVersion"] = str(latest["version"]) if latest and compatible(latest, p["version"]) else None
            except (ManagerError, OSError): data["availableVersion"] = None
            result.append(data)
        unmanaged = []
        for entry in sorted((root / "GameData").iterdir()):
            if entry.name.startswith('.') or entry.name in {"Squad", "SquadExpansion"} or entry.name in owned: continue
            if entry.is_file() and entry.suffix.lower() in {".cfg", ".log", ".txt", ".cache", ".sha", ".json"}: continue
            versions = []
            if entry.is_dir() and not entry.is_symlink():
                for vf in list(entry.rglob("*.version"))[:8]:
                    data = read_json(vf)
                    v = data.get("VERSION", {})
                    if isinstance(v, dict) and v:
                        versions.append('.'.join(str(v[k]) for k in ("MAJOR", "MINOR", "PATCH", "BUILD") if k in v))
            unmanaged.append({"id": "unmanaged:" + entry.name, "name": entry.name, "version": versions[0] if versions else "Unknown", "path": str(entry.relative_to(root)), "managed": False, "symlink": entry.is_symlink()})
        return {"managed": result, "unmanaged": unmanaged}

    def bootstrap(self, identifier=None):
        profiles = []
        for p in self.store.all("profile"):
            if p.get("archived"): continue
            p = dict(p)
            try:
                if p.get("draft"): raise ManagerError("Not configured")
                _, detected = validate_game(p['path'])
                if detected != p['version']: raise ManagerError('Game version changed')
                inv = self.inventory(p)
                p.update(modCount=sum(not m.get("official") for m in inv["managed"]), unmanagedCount=len(inv["unmanaged"]), running=bool(running_in(p["path"])), available=True)
            except (OSError, ManagerError, ValueError): p.update(available=False, modCount=0, unmanagedCount=0, running=False)
            profiles.append(p)
        order = self.store.get("setting", "profileOrder", [])
        profiles.sort(key=lambda p: order.index(p["id"]) if p["id"] in order else len(order))
        active = identifier or self.store.get("setting", "active")
        p = next((p for p in profiles if p["id"] == active), profiles[0] if profiles else None)
        try:
            self.catalog.load(); catalog = {"total": len(self.catalog.modules), "updated": self.catalog.file.stat().st_mtime, "available": True}
        except (OSError, ValueError, ManagerError): catalog = {"total": 0, "available": False}
        catalog.update(self.catalog_startup)
        return {"name": "Vector", "version": "0.1.0", "profiles": profiles, "archivedProfiles": [{"id": q["id"], "name": q["name"], "version": q.get("version"), "managed": bool(q.get("managed")), "draft": bool(q.get("draft"))} for q in self.store.all("profile") if q.get("archived")], "active": p["id"] if p else None, "inventory": self.inventory(p) if p and p.get("available") else {"managed": [], "unmanaged": []}, "catalog": catalog, "ckan": {"available": bool(self.ckan.executable)}, "queue": self.store.get("queue", p["id"], []) if p else [], "freeBytes": shutil.disk_usage(self.home).free, "activeJob": next((j["id"] for j in self.store.all("job") if j["status"] in ("running", "queued")), None), "recentJobs": [j for j in reversed(self.store.all("job")) if p and (j.get("profile") == p["id"] or (isinstance(j.get("result"), dict) and j["result"].get("id") == p["id"]))][:8]}

    def switch(self, identifier):
        self.idle()
        self.profile_record(identifier)
        self.store.put("setting", "active", identifier)
        return self.bootstrap()

    def game_versions(self):
        library = self.games.status(self.store.all('game-base-delete'))
        for item in library['versions']:
            item['profiles'] = [{'name': p['name'], 'archived': bool(p.get('archived'))} for p in self.store.all('profile') if not p.get('draft') and p.get('version') == item['version']]
        return library

    def delete_game_version(self, version, request_id=None):
        with operation_lock(self.home):
            self.idle()
            if not isinstance(version, str) or not re.fullmatch(r'\d+\.\d+\.\d+', version):
                raise ManagerError('Choose an installed KSP version.')
            base = self.games.root / ('macos-' + version)
            previous = None
            if request_id is not None:
                if not isinstance(request_id, str) or not re.fullmatch(r'[A-Za-z0-9-]{16,80}', request_id):
                    raise ManagerError('Invalid deletion request identifier.')
                previous = self.store.get('game-base-delete', request_id)
                if previous:
                    if previous['version'] != version: raise ManagerError('That request belongs to another game version.')
                    if previous.get('result') is not None: return previous['result']
                    if base.exists() and list((base.lstat().st_dev, base.lstat().st_ino)) != previous['identity']:
                        raise ManagerError('The cached copy changed since this request. Reopen Settings before deleting.')
            for profile in self.store.all('profile'):
                if profile.get('path') and Path(profile['path']).resolve().is_relative_to(base.resolve()):
                    raise ManagerError('A profile points directly into this cache. Move it to an independent profile before deleting.')
            identity = list((base.lstat().st_dev, base.lstat().st_ino)) if base.exists() or base.is_symlink() else None
            pending = next((p for p in self.store.all('game-base-delete') if p.get('owned') and p.get('result') is None and p.get('version') == version and p.get('identity') == identity), None)
            self.games.deletion_target(version, pending['identity'] if pending else None)
            if request_id and not previous:
                previous = {'version': version, 'identity': identity, 'owned': True}
                self.store.put('game-base-delete', request_id, previous)
            result = self.games.delete_base(version, pending['identity'] if pending else None)
            if request_id:
                self.store.put('game-base-delete', request_id, {**previous, 'result': result})
            return result

    def add_game_source(self, path):
        root, version = validate_game(path)
        identifier = hashlib.sha256(str(root).encode()).hexdigest()[:20]
        self.store.put('game-source', identifier, {'path': str(root), 'version': version})
        return self.games.status()

    def prepare_game_profile(self, identifier, version, name=None, request_id=None):
        if request_id is not None:
            if not isinstance(request_id, str) or not re.fullmatch(r'[A-Za-z0-9-]{16,80}', request_id):
                raise ManagerError('Invalid setup request identifier.')
            prior = next((job for job in self.store.all('job') if job.get('requestId') == request_id), None)
            if prior:
                if (prior['profile'],prior.get('gameVersion'),prior.get('requestName')) != (identifier,version,name):
                    raise ManagerError('That setup request identifier belongs to another request.')
                return self.get_job(prior['id'])
        self.idle()
        source_profile = self.profile_record(identifier)
        target_id = identifier if source_profile.get('draft') else uid()
        target_name = source_profile['name'] if source_profile.get('draft') else self.profile_name(name or (source_profile['name'] + ' alternate')[:60])
        if version not in {item['version'] for item in self.games.status()['versions']}:
            raise ManagerError('Choose a listed KSP version.')
        destination = self.home / 'profiles' / target_id
        def work(report, cancelled, job):
            base = self.games.prepare(version, report, cancelled, job['id'])
            copy_profile(base, destination, 'clean', False,
                         lambda message: self.games.progress(message, report, cancelled))
            p = {'id': target_id, 'name': target_name, 'path': str(destination), 'version': version,
                 'managed': True, 'created': now(), 'description': 'Independent managed profile',
                 'needsRecovery': False, 'gameBase': str(base.name)}
            managed_root(p, self.home)
            self.store.put('profile', target_id, p)
            self.store.put('setting', 'active', target_id)
            return p
        return self.start('Configure profile' if source_profile.get('draft') else 'Create profile', identifier, work,
                          {'gameVersion': version, 'targetName': target_name, 'requestId':request_id, 'requestName':name})

    def validate_requests(self, identifier, items):
        p, _ = self.writable(identifier)
        if not isinstance(items, list) or len(items) > 40: raise ManagerError("A plan can contain up to 40 requested mods.")
        normalized = []
        installed = self.installed_metadata(p)
        for item in items:
            if not isinstance(item, dict): raise ManagerError("Invalid mod request.")
            if item.get("type") not in ("install", "remove"): raise ManagerError("Choose install or remove.")
            mod_id = item.get("id", "")
            if not isinstance(mod_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,150}", mod_id): raise ManagerError("Invalid mod identifier.")
            if item["type"] == "install":
                version = item.get("version")
                mod = self.catalog.metadata(mod_id, version=version, game=p["version"])
                if not mod or not compatible(mod, p["version"]): raise ManagerError("This release does not declare compatibility with the profile's KSP version.")
                if mod_id in installed: raise ManagerError("This mod is already installed. To change versions, remove it in a reviewed plan first, then install the desired release.")
                normalized.append({"id": mod_id, "version": str(mod["version"]), "type": "install", "name": mod.get("name", mod_id)})
            else:
                if mod_id not in installed or installed[mod_id].get("kind") == "dlc": raise ManagerError("Only CKAN-managed mods can be removed. Official DLC and unmanaged files are protected.")
                normalized.append({"id": mod_id, "type": "remove", "name": installed[mod_id].get("name", mod_id)})
        if len({(x["type"], x["id"]) for x in normalized}) != len(normalized): raise ManagerError("Remove duplicate requests from the queue.")
        return normalized

    def queue(self, identifier, items=None, expected=None):
        p = self.profile(identifier)
        if items is not None:
            if any(j["status"] in ("running", "queued") for j in self.store.all("job")):
                raise ManagerError("Wait for the current operation to finish before changing the queue.")
            self.writable(identifier)
            normalized = self.validate_requests(identifier, items)
            if expected is not None:
                if not isinstance(expected, list) or not self.store.compare_put("queue", identifier, expected, normalized):
                    raise ManagerError("Pending requests changed in another action. Reopen the queue before trying again.")
            else: self.store.put("queue", identifier, normalized)
        return self.store.get("queue", identifier, [])

    def start(self, label, identifier, work, context=None):
        if not self.job_lock.acquire(blocking=False): raise ManagerError("Another operation is running. Wait for it to finish.")
        identifier_job = uid(); cancel = threading.Event()
        job = {"id": identifier_job, "profile": identifier, "label": label, "status": "queued", "message": label, "created": now(), "log": "", "snapshot": None, "workerPid": os.getpid()}
        if context:
            job.update(context)
        self.store.put("job", identifier_job, job)
        self.active_job = identifier_job; self.cancel_events[identifier_job] = cancel
        def report(message, **values):
            job.update(message=message, **values)
            self.store.put("job", identifier_job, job)
        def run():
            try:
                with operation_lock(self.home):
                    report(label, status="running")
                    result = work(report, lambda: cancel.is_set() or bool(self.store.get("job-cancel", identifier_job)), job)
                    report("Completed", status="succeeded", result=result, ended=now())
            except Exception as error:
                report(str(error), status="cancelled" if cancel.is_set() or self.store.get("job-cancel", identifier_job) else "failed", ended=now())
            finally:
                self.active_job = None; self.cancel_events.pop(identifier_job, None); self.job_lock.release()
        threading.Thread(target=run, daemon=True, name="kerbal-operation").start()
        return job

    def get_job(self, identifier):
        job = self.store.get("job", identifier)
        if not job: raise ManagerError("That operation was not found.")
        auth = self.games.auth_for(identifier)
        return {**job, 'steamAuth': auth} if auth else job

    def cancel(self, identifier):
        job = self.get_job(identifier)
        if job["status"] in ("queued", "running"): self.store.put("job-cancel", identifier, True)
        event = self.cancel_events.get(identifier)
        if event: event.set()
        return self.get_job(identifier)

    def create_profile(self, name, source_id, mode="clean", include_saves=False, target_id=None):
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 60: raise ManagerError("Enter a profile name of 1–60 characters.")
        if mode not in ("clean", "clone"): raise ManagerError("Choose a clean profile or a clone.")
        source = self.profile(source_id)
        if mode == "clone" and running_in(source["path"]): raise ManagerError("Close the source game before cloning mods or saves. A clean profile can be created while it runs.")
        if include_saves and running_in(source["path"]): raise ManagerError("Close the source game before copying saves.")
        if target_id:
            target = self.profile_record(target_id)
            if not target.get("draft"): raise ManagerError("Only an unconfigured profile can be configured. Create an independent profile to try another game version.")
            name = target["name"]
        identifier = target_id or uid(); destination = self.home / "profiles" / identifier
        def work(report, cancelled, job):
            def progress(message):
                if cancelled(): raise ManagerError("Profile creation cancelled.")
                report(message)
            copy_profile(source["path"], destination, mode, include_saves, progress)
            p = {"id": identifier, "name": name.strip(), "path": str(destination), "version": source["version"], "managed": True, "created": now(), "description": "Independent managed profile", "needsRecovery": False}
            managed_root(p, self.home)
            self.store.put("profile", identifier, p)
            self.store.put("setting", "active", identifier)
            return p
        return self.start("Configure profile" if target_id else "Create profile", target_id or source_id, work)

    def plan(self, identifier, requests=None, context=None):
        p, root = self.writable(identifier)
        requests = self.queue(identifier) if requests is None else self.validate_requests(identifier, requests)
        if not requests: raise ManagerError("Queue at least one mod first.")
        if len({x["type"] for x in requests}) != 1: raise ManagerError("Review installations and removals separately. Apply one type before queuing the other.")
        action = requests[0]["type"]
        modules = [x["id"] + ("=" + x["version"] if action == "install" else "") for x in requests]
        def work(report, cancelled, job):
            self.writable(identifier)
            report("Checking dependencies with CKAN", progress={"phase": "resolve", "label": "Checking dependencies", "percent": None})
            output = self.ckan.preview(root, action, modules)
            if cancelled(): raise ManagerError("Planning cancelled.")
            changes = parse_changes(output, action, self.catalog, self.installed_metadata(p))
            self.check_recovery_coverage(p, changes)
            self.catalog.load()
            plan = {"id": uid(), "profile": identifier, "action": action, "requests": requests, "changes": changes, "catalog": self.catalog.fingerprint, "fingerprint": profile_fingerprint(root), "created": now(), "used": False, "output": output, "downloadBytes": sum(x["size"] for x in changes) if action == "install" else 0}
            if context and context.get("chatAction"): plan["chatAction"] = context["chatAction"]
            self.store.put("plan", plan["id"], plan)
            report("Plan ready for review", log=output)
            return plan
        return self.start("Resolve change plan", identifier, work, context=context)

    def review_plan(self, identifier):
        plan = self.store.get("plan", identifier)
        if not plan: raise ManagerError("That plan was not found. Resolve a fresh plan.")
        self.profile_record(plan["profile"])
        plan["expired"] = (datetime.now(timezone.utc) - datetime.fromisoformat(plan["created"])).total_seconds() > 1800
        return plan

    def check_recovery_coverage(self, p, changes):
        """Fail before CKAN writes anywhere our recovery points cannot restore."""
        registry = read_json(Path(p['path']) / 'CKAN/registry.json').get('installed_modules', {})
        for change in changes:
            entry = registry.get(change['id'], {})
            mod = self.catalog.metadata(change['id'], change['version']) if change['type'] == 'install' else entry.get('source_module')
            if not isinstance(mod, dict):
                raise ManagerError('Cannot establish recovery coverage for ' + change['id'] + '. Resolve a fresh plan.')
            directives = mod.get('install', [{'install_to': 'GameData'}])
            if not isinstance(directives, list) or any(not isinstance(d, dict) for d in directives):
                raise ManagerError('Invalid package recovery targets for ' + change['id'])
            for directive in directives:
                if 'as' in directive:
                    rename = directive['as']
                    if not isinstance(rename, str) or not rename.strip() or rename in ('.', '..') or any(c in rename for c in ('/', '\\', '\x00')):
                        raise ManagerError('Invalid package destination rename; recovery coverage cannot be guaranteed (' + change['id'] + ').')
                # CKAN defaults an omitted destination to GameData (e.g. ModuleManager).
                target = directive.get('install_to', 'GameData')
                parts = target.split('/') if isinstance(target, str) else []
                if not parts or parts[0] not in ('GameData', 'Ships', 'Missions', 'Tutorial', 'Scenarios') or any(part in ('', '.', '..') or '\\' in part for part in parts):
                    raise ManagerError('This package writes outside supported recovery locations (' + change['id'] + '). Game-root changes are not supported yet.')
            if change['type'] == 'remove':
                paths = entry.get('installed_files', {})
                if not isinstance(paths, (list, dict)):
                    raise ManagerError('Cannot establish recovery coverage for registered files.')
                for relative in paths:
                    parts = relative.replace('\\', '/').split('/') if isinstance(relative, str) else []
                    if not parts or parts[0] not in RECOVERY_ROOTS or any(part in ('', '.', '..') for part in parts) or (parts[0] in ('settings.cfg', 'PartDatabase.cfg') and len(parts) != 1):
                        raise ManagerError('This removal affects files outside supported recovery locations (' + change['id'] + ').')

    def snapshot(self, p, report=lambda _: None, reason="Before changes"):
        root = managed_root(p, self.home)
        check_space(self.home, sum(tree_bytes(root / name) for name in RECOVERY_ROOTS))
        identifier = uid(); destination = self.home / "snapshots" / identifier
        destination.mkdir()
        try:
            for name in RECOVERY_ROOTS:
                if (root / name).exists():
                    report("Saving recovery point: " + name)
                    independent_copy(root / name, destination / name)
            (destination / RECOVERY_MANIFEST).write_text(json.dumps({'version': 1, 'roots': list(RECOVERY_ROOTS)}))
            snap = {"id": identifier, "profile": p["id"], "created": now(), "reason": reason, "mods": sum(m.get("kind") != "dlc" for m in self.installed_metadata(p).values()), "path": str(destination)}
            self.store.put("snapshot", identifier, snap)
            return snap
        except BaseException:
            shutil.rmtree(destination)
            raise

    def apply(self, plan_id, context=None, authorize=None):
        plan = self.store.get("plan", plan_id)
        if not plan or plan.get("used"): raise ManagerError("That plan is missing or has already been applied. Resolve a fresh plan.")
        identifier = plan["profile"]
        chat_action = plan.get("chatAction")
        if chat_action and (not context or context.get("chatAction") != chat_action or not callable(authorize)):
            raise ManagerError("Use the conversation's permission request for this plan.")
        def check_authorization():
            if chat_action and authorize() is not True: raise ManagerError("This conversation action is no longer authorized.")
        check_authorization()
        p, _ = self.writable(identifier)
        self.check_recovery_coverage(p, plan.get('changes', []))
        def work(report, cancelled, job):
            p, root = self.writable(identifier)
            report("Checking profile and available space", progress={"phase": "preflight", "label": "Checking profile", "percent": None})
            check_authorization()
            if cancelled(): raise ManagerError("Operation cancelled before changes.")
            self.catalog.load()
            if plan["catalog"] != self.catalog.fingerprint or plan["fingerprint"] != profile_fingerprint(root):
                raise ManagerError("The profile or catalog changed after review. Resolve a new plan before applying.")
            if not chat_action and self.queue(identifier) != plan["requests"]: raise ManagerError("The queue changed after review. Resolve a new plan.")
            if (datetime.now(timezone.utc) - datetime.fromisoformat(plan["created"])).total_seconds() > 1800: raise ManagerError("This plan is over 30 minutes old. Resolve it again.")
            self.check_recovery_coverage(p, plan['changes'])
            # Downloads, expanded files, and rollback working space must fit.
            required = sum(max(x.get("installSize", 0), x.get("size", 0) * 4) + x.get("size", 0) for x in plan["changes"]) if plan["action"] == "install" else 0
            check_space(self.home, required + 2 * sum(tree_bytes(root / name) for name in RECOVERY_ROOTS))
            report("Saving recovery point", progress={"phase": "recovery", "label": "Saving recovery point", "percent": None})
            snap = self.snapshot(p, report, "Before " + plan["action"])
            report("Recovery point saved. Preparing CKAN.", snapshot=snap["id"], progress={"phase": "apply", "label": "Preparing CKAN", "percent": None})
            installed_before = self.installed_metadata(p)
            modules = [m["id"] + ("=" + m["version"] if plan["action"] == "install" else "") for m in plan["changes"]]
            def approve(output):
                check_authorization()
                actual = parse_changes(output, plan["action"], self.catalog, installed_before)
                if not same_changes(plan["changes"], actual): raise ManagerError("CKAN's proposed changes no longer match the reviewed plan. Operation declined.")
                self.check_recovery_coverage(p, actual)
                managed_root(p, self.home)
                if running_in(root): raise ManagerError("KSP started while the plan was resolving. Operation declined.")
            try:
                def ckan_report(output):
                    progress = operation_progress(output, job.get("progress"))
                    report(progress["label"], log=output, progress=progress)
                self.ckan.execute(root, plan["action"], modules, approve=approve, report=ckan_report, cancelled=cancelled)
                report("Verifying installed files", progress={"phase": "verify", "label": "Verifying installed files", "percent": None})
                installed = self.installed_metadata(p)
                for change in plan["changes"]:
                    if plan["action"] == "install" and (change["id"] not in installed or str(installed[change["id"]]["version"]) != change["version"]): raise ManagerError("Post-install verification did not find the expected mod version.")
                    if plan["action"] == "remove" and change["id"] in installed: raise ManagerError("Post-removal verification still found the removed mod.")
                expected = set(installed_before)
                if plan["action"] == "install": expected.update(m["id"] for m in plan["changes"])
                else: expected.difference_update(m["id"] for m in plan["changes"])
                unexpected = set(installed) - expected
                # On a fresh profile CKAN records owned expansion packs on its first commit.
                # DLC files are never part of an approved install/remove plan.
                if expected - set(installed) or any(installed[key].get("kind") != "dlc" for key in unexpected):
                    raise ManagerError("CKAN changed an unexpected installed module. Restoring the recovery point.")
                missing = self.missing_files(p)
                if missing: raise ManagerError("Post-install verification found missing tracked files: " + missing[0])
            except BaseException as error:
                if running_in(root):
                    p["needsRecovery"] = True; self.store.put("profile", p["id"], p)
                    raise ManagerError(str(error) + " KSP is running, so automatic restore was deferred. Close it and restore the saved recovery point.") from error
                try:
                    report("Operation did not complete; restoring the recovery point.", progress={"phase": "restore", "label": "Restoring previous setup", "percent": None})
                    stage_restore(root, snap["path"])
                except Exception as restore_error:
                    p["needsRecovery"] = True; self.store.put("profile", p["id"], p)
                    raise ManagerError(str(error) + " Recovery needs attention: " + str(restore_error)) from error
                raise ManagerError(str(error) + " The previous mod setup was restored.") from error
            plan["used"] = True; self.store.put("plan", plan_id, plan)
            if not chat_action: self.store.put("queue", identifier, [])
            return {"plan": plan_id, "changes": plan["changes"], "snapshot": snap["id"], "verified": True}
        return self.start("Apply reviewed changes", identifier, work, context=context)

    def snapshots(self, identifier):
        self.profile(identifier)
        return list(reversed([s for s in self.store.all("snapshot") if s["profile"] == identifier]))

    def restore(self, identifier, snapshot_id):
        snap = self.store.get("snapshot", snapshot_id)
        if not snap or snap["profile"] != identifier: raise ManagerError("That recovery point belongs to a different profile or no longer exists.")
        self.writable(identifier, allow_recovery=True)
        if Path(snap["path"]).resolve() != (self.home / "snapshots" / snapshot_id).resolve(): raise ManagerError("Invalid recovery path.")
        if Path(snap["path"]).is_symlink() or not Path(snap["path"]).resolve().is_relative_to((self.home / "snapshots").resolve()): raise ManagerError("Recovery point is outside the managed workspace.")
        def work(report, cancelled, job):
            p, root = self.writable(identifier, allow_recovery=True)
            check_space(self.home)
            previous = self.snapshot(p, report, "Before restoring recovery point")
            report("Restoring mod data and configuration", snapshot=previous["id"])
            if cancelled(): raise ManagerError("Restore cancelled before changing files.")
            stage_restore(root, snap["path"])
            p["needsRecovery"] = False; self.store.put("profile", identifier, p)
            self.store.put("queue", identifier, [])
            return {"restored": snapshot_id, "preserved": previous["id"]}
        return self.start("Restore recovery point", identifier, work)

    def initialize_catalog(self):
        """First-run metadata only: no profile or game mutation is needed."""
        if self.catalog.file.is_file():return
        if not self.catalog_startup_lock.acquire(blocking=False):return
        self.catalog_startup={'loading':True}
        def work():
            try:
                self.ckan.refresh_global();self.catalog.load()
                self.catalog_startup={'loading':False}
            except (ManagerError,OSError,ValueError,subprocess.TimeoutExpired):
                self.catalog_startup={'loading':False,'error':'Catalog download could not finish. Check your connection and refresh it in Configuration.'}
            finally:self.catalog_startup_lock.release()
        threading.Thread(target=work,daemon=True).start()

    def refresh(self, identifier):
        _, root = self.writable(identifier)
        def work(report, cancelled, job):
            self.ckan.execute(root, "update", [], report=lambda text: report("Refreshing the official CKAN catalog", log=text), cancelled=cancelled, timeout=600)
            self.catalog.load()
            return {"total": len(self.catalog.modules), "updated": self.catalog.file.stat().st_mtime}
        return self.start("Refresh catalog", identifier, work)

    def missing_files(self, p):
        root = Path(p["path"])
        registry = read_json(root / "CKAN/registry.json")
        result = []
        for item in registry.get("installed_modules", {}).values():
            for relative in item.get("installed_files", {}):
                file = root / str(relative).replace('\\', '/')
                if not file.resolve().is_relative_to(root.resolve()): result.append("Tracked path outside profile: " + str(relative))
                elif not file.exists(): result.append(str(relative))
        return result

    def diagnose(self, identifier):
        p = self.profile(identifier); root = Path(p["path"]); inv = self.inventory(p)
        missing = self.missing_files(p)
        checks = [{"name": "Game installation", "status": "pass", "description": "KSP " + p["version"] + " · installation markers verified"}, {"name": "Tracked mod files", "status": "review" if missing else "pass", "description": f"{len(missing)} missing or escaping tracked paths" if missing else "All CKAN-tracked files are present", "evidence": missing[:20]}, {"name": "Unmanaged mods", "status": "info" if inv["unmanaged"] else "pass", "description": f"{len(inv['unmanaged'])} entries were installed outside CKAN; they are preserved", "evidence": [m["path"] for m in inv["unmanaged"]]}]
        mm = list((root / "GameData").glob("ModuleManager*.dll"))
        checks.append({"name": "ModuleManager copies", "status": "review" if len(mm) > 1 else "pass", "description": f"{len(mm)} root-level ModuleManager DLLs found", "evidence": [str(m.relative_to(root)) for m in mm]})
        installed = self.installed_metadata(p)
        absent = []
        available = set(installed)
        for mod in installed.values(): available.update(mod.get("provides", []))
        for identifier_mod, mod in installed.items():
            for dependency in mod.get("depends", []):
                options = dependency.get("any_of", [dependency])
                if not any(d.get("name") in available for d in options): absent.append(identifier_mod + " requires " + " or ".join(d.get("name", "unknown") for d in options))
        checks.append({"name": "Declared dependencies", "status": "review" if absent else "pass", "description": f"{len(absent)} potentially missing requirements" if absent else "No missing named dependencies among CKAN records", "evidence": absent[:20]})
        log = root / "KSP.log"; evidence = []; timestamp = None
        if log.is_file():
            with open(log, "rb") as stream:
                stream.seek(max(0, log.stat().st_size - 2_000_000)); text = stream.read().decode("utf-8", "replace")
            for number, line in enumerate(text.splitlines()):
                if re.search(r"\[(?:ERR|EXC)\b|(?:NullReference|FileNotFound|TypeLoad)Exception", line): evidence.append(line[:500])
            timestamp = log.stat().st_mtime
        checks.append({"name": "Startup log", "status": "review" if evidence else "pass" if log.exists() else "info", "description": f"{len(evidence)} error/exception lines in the last 2 MB. Signatures are evidence, not a proven cause." if evidence else "No error signatures in the inspected log tail" if log.exists() else "No KSP.log yet. Launch this profile to produce a log.", "evidence": evidence[-25:], "timestamp": timestamp})
        return {"profile": p["id"], "checked": now(), "running": bool(running_in(root)), "checks": checks, "issues": sum(c["status"] == "review" for c in checks), "readOnly": not p["managed"]}

    def launch(self, identifier):
        p = self.profile(identifier); root = Path(p["path"])
        if any(j["status"] in ("running", "queued") for j in self.store.all("job")): raise ManagerError("Wait for the current operation to finish before launching KSP.")
        if p.get("needsRecovery"): raise ManagerError("Restore the interrupted profile before launching it.")
        if running_in(root): raise ManagerError("KSP is already running for this profile.")
        binary = root / "KSP.app/Contents/MacOS/KSP"
        if not binary.is_file(): raise ManagerError("The KSP executable could not be found in this profile.")
        log = open(self.home / ("launch-" + p["id"] + ".log"), "ab")
        try:
            process = subprocess.Popen([str(binary)], cwd=root, stdout=log, stderr=log, start_new_session=True)
        finally: log.close()
        return {"pid": process.pid, "profile": p["id"], "message": "KSP process started. Startup and gameplay are not yet verified."}
