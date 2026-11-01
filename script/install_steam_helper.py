#!/usr/bin/env python3
"""Explicitly install the approved, pinned Steam helper outside the app/repo."""
import hashlib
import io
from pathlib import Path
import platform
import shutil
import sys
from urllib.request import urlopen
import zipfile

VERSION = '3.4.0'
ARCHIVE_SHA256 = '60e80c7c496f3f9a079cd3c62036b35d088c27bc0149baf38f009eb57a52f6a5'
BINARY_SHA256 = 'e5588dff802b7395b22b308ee796dd57bacbbbb2decddb12fd94101cb4f40fa5'
URL = 'https://github.com/SteamRE/DepotDownloader/releases/download/DepotDownloader_3.4.0/DepotDownloader-macos-arm64.zip'


def install():
    if sys.platform != 'darwin' or platform.machine() != 'arm64':
        raise SystemExit('This pinned helper package supports Apple Silicon macOS.')
    home = Path.home() / 'Library/Application Support/KerbalManager'
    home.mkdir(parents=True, exist_ok=True, mode=0o700)
    if shutil.disk_usage(home).free < 5 * 1024**3:
        raise SystemExit('At least 5 GiB free space is required.')
    destination = home / 'tools' / ('DepotDownloader-' + VERSION)
    binary = destination / 'DepotDownloader'
    if binary.is_file() and hashlib.sha256(binary.read_bytes()).hexdigest() == BINARY_SHA256:
        print('Pinned Steam helper already installed.'); return
    with urlopen(URL, timeout=60) as response:
        archive = response.read(50*1024**2)
    if hashlib.sha256(archive).hexdigest() != ARCHIVE_SHA256:
        raise SystemExit('Steam helper archive checksum did not match. Nothing installed.')
    destination.mkdir(parents=True, exist_ok=True, mode=0o700)
    with zipfile.ZipFile(io.BytesIO(archive)) as bundle:
        for item in bundle.infolist():
            if not (destination / item.filename).resolve().is_relative_to(destination.resolve()):
                raise SystemExit('Invalid archive path.')
        bundle.extractall(destination)
    for file in destination.rglob('*'):
        if file.is_file():
            file.chmod(0o700 if file.name == 'DepotDownloader' else 0o600)
    if hashlib.sha256(binary.read_bytes()).hexdigest() != BINARY_SHA256:
        raise SystemExit('Steam helper binary checksum did not match.')
    print('Installed DepotDownloader ' + VERSION)


if __name__ == '__main__':
    install()
