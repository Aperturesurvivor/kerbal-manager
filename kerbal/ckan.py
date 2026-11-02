"""Use CKAN's resolver interactively; never auto-approve unexpected prompts."""
import codecs
import os
from pathlib import Path
import platform
import re
import selectors
import shutil
import subprocess
import time

from .files import ManagerError

PROMPT = re.compile(r"\[[Yy]/[Nn]\]\s*$")
ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
REPLACED_PROGRESS = re.compile(r"\r[^\r\n]*(?=\r)")


def operation_progress(output, previous=None):
    """Expose CKAN's own byte-weighted percentage, not an invented total ETA."""
    progress = dict(previous or {"phase": "apply", "label": "Preparing CKAN", "percent": None})
    lines = [line.strip() for line in ANSI.sub("", output).replace("\r", "\n").splitlines() if line.strip()]
    for line in lines:
        if line.startswith("Downloading "):
            progress.update(phase="download", label="Downloading mods", detail="")
        elif line.startswith(("Installing ", "Removing ", "Finished installing ")):
            progress.update(phase="install", label="Installing mods" if "install" in line.lower() else "Removing mods", detail=line[:180])
        elif line in ("Updating registry", "Committing filesystem changes", "Done!"):
            progress.update(phase="commit", label="Finishing CKAN changes", detail=line, percent=None)
        percent = re.fullmatch(r"(.+?\bleft)\s*-\s*(\d{1,3})%", line)
        if percent and 0 <= int(percent[2]) <= 100:
            progress.update(percent=int(percent[2]), detail=percent[1][:180])
    return progress


def discover_ckan():
    configured = os.environ.get("KERBAL_CKAN")
    arch = "arm64" if platform.machine() in ("arm64", "aarch64") else "x86_64"
    bundled = Path(__file__).resolve().parents[1] / 'CKAN/CKAN-CmdLine'
    choices = [configured, str(bundled), shutil.which("ckan")]
    choices += [str(root / f"CKAN.app/Contents/MacOS/{arch}/CKAN-CmdLine") for root in (Path.home() / "Applications", Path("/Applications"))]
    return next((str(Path(p).resolve()) for p in choices if p and Path(p).is_file() and os.access(p, os.X_OK)), None)


def parse_changes(output, action, catalog, installed=None):
    """Match CKAN display rows to unique metadata, instead of guessing identifiers."""
    output = ANSI.sub("", output)
    header = "About to install:" if action == "install" else "About to remove:"
    if header not in output or not re.search(r"Continue\?\s*\[[Yy]/[Nn]\]", output):
        raise ManagerError("CKAN did not produce a reviewable plan. " + output.strip()[-2200:])
    section = output.split(header, 1)[1].split("Continue?", 1)[0]
    rows = re.findall(r"(?m)^\s*\*\s+(.+?)\s*$", section)
    lookup = {}
    catalog.load()
    source = [m for versions in catalog.modules.values() for m in versions] if action == "install" else list((installed or {}).values())
    for mod in source:
        label = f'{mod.get("name", mod["identifier"])} {mod["version"]}'
        lookup.setdefault(label, {})[mod["identifier"]] = mod
    result = []
    for row in rows:
        matches = [label for label in lookup if row == label or row.startswith(label + " (")]
        if not matches:
            raise ManagerError("Could not match a CKAN plan row to catalog metadata: " + row)
        label = max(matches, key=len)
        candidates = lookup[label]
        if len(candidates) != 1:
            raise ManagerError("CKAN reported an ambiguous package name. Add a specific dependency choice and try again: " + label)
        mod = next(iter(candidates.values()))
        if mod.get("kind") == "dlc":
            raise ManagerError("Changing official DLC is not supported.")
        result.append({"id": mod["identifier"], "name": mod.get("name", mod["identifier"]), "version": str(mod["version"]), "type": action, "size": mod.get("download_size", 0), "installSize": mod.get("install_size", 0)})
    if not result:
        raise ManagerError("CKAN proposed no package changes.")
    return result


def same_changes(left, right):
    return sorted((m["type"], m["id"], m["version"]) for m in left) == sorted((m["type"], m["id"], m["version"]) for m in right)


class CKAN:
    def __init__(self, executable=None):
        self.executable = executable or discover_ckan()

    def refresh_global(self):
        if not self.executable:raise ManagerError('The bundled CKAN client is unavailable. Reinstall Vector.')
        result=subprocess.run([self.executable,'update','--game','KSP','--headless'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=600)
        if result.returncode:raise ManagerError('The catalog download could not finish. Check your connection and retry in Configuration.')

    def arguments(self, root, action, modules):
        if not self.executable:
            raise ManagerError("CKAN was not found. Install the official CKAN client or set KERBAL_CKAN to its executable.")
        args = [self.executable, action, "--gamedir", str(root)]
        if action == "install": args += ["--no-recommends"]
        return args + modules

    def preview(self, root, action, modules):
        result = subprocess.run(self.arguments(root, action, modules), input="N\n", stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=100, cwd=root, env={**os.environ, "LANG": "en_US.UTF-8", "LC_ALL": "en_US.UTF-8"})
        output = ANSI.sub("", result.stdout)
        if result.returncode not in (0, 1):
            raise ManagerError("CKAN could not resolve this request. " + output.strip()[-2500:])
        return output

    def execute(self, root, action, modules, approve=None, report=lambda _: None, cancelled=lambda: False, timeout=1200):
        process = subprocess.Popen(self.arguments(root, action, modules), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=root, env={**os.environ, "LANG": "en_US.UTF-8", "LC_ALL": "en_US.UTF-8"})
        selector = selectors.DefaultSelector()
        selector.register(process.stdout, selectors.EVENT_READ)
        decoder = codecs.getincrementaldecoder("utf-8")("replace")
        output, approved, rejected, last_report = "", False, False, 0
        start = time.monotonic()
        try:
            while True:
                if cancelled():
                    raise ManagerError("Operation cancelled. Restoring the recovery point.")
                if time.monotonic() - start > timeout:
                    raise ManagerError("CKAN timed out. Restoring the recovery point.")
                events = selector.select(.2)
                for key, _ in events:
                    chunk = os.read(key.fileobj.fileno(), 16384)
                    if not chunk:
                        selector.unregister(key.fileobj)
                        continue
                    # CKAN rewrites its terminal line for every file/byte event.
                    # Collapse replaced lines and bound the transcript after approval
                    # so large mods do not trigger quadratic scanning or huge logs.
                    output = REPLACED_PROGRESS.sub("", ANSI.sub("", output + decoder.decode(chunk)))
                    if approved: output = output[-64000:]
                    if len(output) > 2_000_000:
                        raise ManagerError("CKAN produced unexpectedly large output; operation stopped.")
                    clean = ANSI.sub("", output)
                    if PROMPT.search(clean):
                        if not approved and not rejected and approve is not None:
                            try:
                                approve(clean)
                            except Exception:
                                process.stdin.write(b"N\n"); process.stdin.flush()
                                raise
                            process.stdin.write(b"Y\n"); process.stdin.flush()
                            approved = True
                        else:
                            process.stdin.write(b"N\n"); process.stdin.flush()
                            rejected = True
                        # Avoid answering the same prompt again on a partial chunk.
                        output += "\n[Vector: confirmation handled]\n"
                    if time.monotonic() - last_report > .35:
                        report(clean[-18000:])
                        last_report = time.monotonic()
                if process.poll() is not None and not selector.get_map(): break
            code = process.wait(timeout=5)
            clean = ANSI.sub("", output)
            report(clean[-18000:])
            if code != 0 or rejected or (approve is not None and not approved):
                raise ManagerError("CKAN did not complete the approved operation. " + clean.strip()[-2600:])
            return clean
        finally:
            selector.close()
            if process.poll() is None:
                process.terminate()
                try: process.wait(timeout=5)
                except subprocess.TimeoutExpired: process.kill(); process.wait()
            process.stdin.close()
            process.stdout.close()
