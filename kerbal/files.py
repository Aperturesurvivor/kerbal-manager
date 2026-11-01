"""Filesystem boundaries and independent copies, shared by every interface."""
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import uuid

RESERVE = 5 * 1024**3
STOCK = {"Squad", "SquadExpansion"}
VOLATILE = {"CKAN", "GameData", "saves", "thumbs", "SteamCache", "Screenshots", "Logs", "KSP.log", ".DS_Store"}
LEGACY_RECOVERY_ROOTS = ("GameData", "CKAN", "settings.cfg", "PartDatabase.cfg")
RECOVERY_ROOTS = LEGACY_RECOVERY_ROOTS + ("Ships", "Missions", "Tutorial", "Scenarios")
RECOVERY_MANIFEST = ".vector-recovery.json"


class ManagerError(Exception):
    pass


def read_json(file, default=None):
    try:
        return json.loads(Path(file).read_text())
    except (OSError, ValueError):
        return {} if default is None else default


def validate_game(root):
    root = Path(root).expanduser().resolve()
    if not (root / "GameData").is_dir() or not any((root / name).is_file() for name in ("buildID.txt", "buildID64.txt")):
        raise ManagerError("Choose the KSP folder containing GameData and buildID.txt.")
    text = (root / "readme.txt").read_text(errors="replace")[:20000] if (root / "readme.txt").is_file() else ""
    version = re.search(r"(?im)^\s*Version\s+(\d+\.\d+(?:\.\d+)?)", text)
    if not version:
        raise ManagerError("Could not determine the KSP version from readme.txt.")
    return root, version.group(1)


def inside(path, parent):
    return Path(path).resolve().is_relative_to(Path(parent).resolve())


def managed_root(profile, root):
    folder = Path(profile["path"])
    expected = Path(root) / "profiles" / profile["id"]
    if not profile.get("managed") or folder.is_symlink() or folder.resolve() != expected.resolve():
        raise ManagerError("This installation is view-only. Create a managed profile to make changes.")
    if not inside(folder, Path(root) / "profiles"):
        raise ManagerError("Profile directory is outside the managed workspace.")
    check_independent_trees(folder, RECOVERY_ROOTS)
    return folder


def check_independent_trees(folder, names):
    for name in names:
        tree = folder / name
        if tree.is_symlink():
            raise ManagerError(f"{name} is a symbolic link. Changes are blocked to preserve isolation.")
        if tree.exists():
            for entry in tree.rglob("*"):
                if entry.is_symlink():
                    raise ManagerError("Mod data contains a symbolic link. Replace it with independent files before making changes or recovery points.")


def running_in(root):
    try:
        result = subprocess.run(["/bin/ps", "-axo", "pid=,comm="], capture_output=True, text=True, timeout=5, check=True)
    except (OSError, subprocess.SubprocessError):
        raise ManagerError("Could not check running game processes; changes are blocked.")
    prefix = str(Path(root).resolve()) + os.sep
    return [line.strip().split(None, 1)[0] for line in result.stdout.splitlines() if len(line.strip().split(None, 1)) == 2 and line.strip().split(None, 1)[1].startswith(prefix)]


def check_space(root, required=0):
    free = shutil.disk_usage(root).free
    if free - required < RESERVE:
        raise ManagerError(f"Not enough free space. This operation needs its working space plus 5 GiB of free headroom ({free / 1024**3:.1f} GiB available).")
    return free


def tree_bytes(path):
    path = Path(path)
    if path.is_symlink():
        return 0
    if path.is_file():
        return path.stat().st_size
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file() and not p.is_symlink()) if path.exists() else 0


def independent_copy(source, destination):
    """APFS clones are independent inodes. Never use writable hard links."""
    source, destination = Path(source), Path(destination)
    if destination.exists() or destination.is_symlink():
        raise ManagerError("Copy destination already exists.")
    if source.is_symlink():
        raise ManagerError("Copying a symbolic-link root is not supported.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    if sys.platform == "darwin":
        result = subprocess.run(["/bin/cp", "-cR", str(source), str(destination)], capture_output=True, text=True)
        if result.returncode == 0:
            return "copy-on-write"
        if destination.exists():
            # Only the freshly created copy destination is ever removed here.
            if destination.is_dir():
                shutil.rmtree(destination)
            else:
                destination.unlink()
    check_space(destination.parent, tree_bytes(source))
    if source.is_dir():
        shutil.copytree(source, destination, symlinks=True)
    else:
        shutil.copy2(source, destination)
    return "copy"


def copy_profile(source, destination, mode="clean", include_saves=False, report=lambda _: None):
    source, destination = Path(source), Path(destination)
    if destination.exists() or inside(destination, source) or inside(source, destination):
        raise ManagerError("Profiles must be separate folders, outside the source installation.")
    check_space(destination.parent)
    destination.mkdir()
    try:
        for item in sorted(source.iterdir()):
            if item.name in VOLATILE or item.name.startswith("."):
                continue
            if item.is_symlink():
                raise ManagerError(f"The source contains a linked root entry ({item.name}); automatic cloning stopped.")
            report(f"Copying {item.name}")
            independent_copy(item, destination / item.name)
        report("Preparing isolated mod data")
        if mode == "clone":
            independent_copy(source / "GameData", destination / "GameData")
            if (source / "CKAN").is_dir():
                independent_copy(source / "CKAN", destination / "CKAN")
                (destination / "CKAN/registry.locked").unlink(missing_ok=True)
        else:
            (destination / "GameData").mkdir()
            for name in STOCK:
                if (source / "GameData" / name).is_dir():
                    independent_copy(source / "GameData" / name, destination / "GameData" / name)
        if include_saves and (source / "saves").is_dir():
            report("Copying saves into this profile")
            independent_copy(source / "saves", destination / "saves")
        else:
            (destination / "saves").mkdir()
        (destination / "Screenshots").mkdir(exist_ok=True)
        validate_game(destination)
    except BaseException:
        # The path was absent before this call and is entirely owned by it.
        shutil.rmtree(destination)
        raise


def profile_fingerprint(root):
    """Detect edits to files/registry between review and apply without reading GBs."""
    root = Path(root)
    digest = hashlib.sha256()
    for name in RECOVERY_ROOTS:
        tree = root / name
        if not tree.exists():
            continue
        for entry in [tree, *sorted(tree.rglob("*"))]:
            if entry.name in {"registry.locked", "GUIConfig.json", "playtime.json"}:
                continue
            stat = entry.lstat()
            digest.update(f"{entry.relative_to(root)}:{stat.st_mode}:{stat.st_size}:{stat.st_mtime_ns}\n".encode())
            if entry.is_symlink():
                digest.update(os.readlink(entry).encode())
    return digest.hexdigest()


@contextmanager
def operation_lock(root):
    with open(Path(root) / "operation.lock", "a+") as file:
        try:
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ManagerError("Another operation is already running. Wait for it to finish.")
        try:
            yield
        finally:
            fcntl.flock(file, fcntl.LOCK_UN)


def stage_restore(profile_root, snapshot_root):
    """Swap complete mod-data trees; keep previous trees until both swaps succeed."""
    profile_root, snapshot_root = Path(profile_root), Path(snapshot_root)
    token = uuid.uuid4().hex
    staged, previous, swapped = {}, {}, []
    manifest = snapshot_root / RECOVERY_MANIFEST
    names = LEGACY_RECOVERY_ROOTS
    if manifest.exists() or manifest.is_symlink():
        if manifest.is_symlink(): raise ManagerError("Invalid recovery coverage manifest.")
        data = read_json(manifest)
        if data != {"version": 1, "roots": list(RECOVERY_ROOTS)}:
            raise ManagerError("Invalid or unsupported recovery coverage manifest.")
        names = RECOVERY_ROOTS
    check_independent_trees(profile_root, names)
    check_independent_trees(snapshot_root, names)
    try:
        for name in names:
            if (snapshot_root / name).exists():
                staged[name] = profile_root / (".restore-" + token + "-" + name)
                independent_copy(snapshot_root / name, staged[name])
        for name in names:
            current = profile_root / name
            if current.exists():
                old = profile_root / (".before-restore-" + token + "-" + name)
                current.rename(old)
                previous[name] = old
            if name in staged:
                staged[name].rename(current)
            swapped.append(name)
    except BaseException:
        for name in reversed(swapped):
            current = profile_root / name
            if current.is_dir(): shutil.rmtree(current)
            elif current.exists(): current.unlink()
            if name in previous: previous.pop(name).rename(current)
        for name, old in previous.items():
            if not (profile_root / name).exists(): old.rename(profile_root / name)
        raise
    finally:
        for path in staged.values():
            if path.is_dir(): shutil.rmtree(path)
            elif path.exists(): path.unlink()
    for path in previous.values():
        if path.is_dir(): shutil.rmtree(path)
        elif path.exists(): path.unlink()
