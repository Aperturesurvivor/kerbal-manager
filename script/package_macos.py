#!/usr/bin/env python3
"""Build a signed, relocatable Apple Silicon DMG from approved, pinned inputs.

No owner configuration, profiles, games, credentials or local CKAN cache enters
the staging directory. Run the regular development build first. Notarization is
separate so no credentials are embedded in the build or its manifest.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import shutil
import subprocess
import tarfile
from urllib.request import urlopen

ROOT=Path(__file__).resolve().parent.parent
MACHO={b'\xcf\xfa\xed\xfe',b'\xce\xfa\xed\xfe',b'\xfe\xed\xfa\xcf',b'\xca\xfe\xba\xbe',b'\xbe\xba\xfe\xca'}


def run(args,**kwargs):
    return subprocess.run([str(a) for a in args],check=True,**kwargs)


def digest(file):
    with file.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def acquire(item,name):
    folder=ROOT/'.build/downloads';folder.mkdir(parents=True,exist_ok=True)
    target=folder/name
    if not target.exists() or digest(target)!=item['sha256']:
        temporary=target.with_suffix(target.suffix+'.partial')
        try:
            with urlopen(item['url'],timeout=60) as response,temporary.open('wb') as output:
                shutil.copyfileobj(response,output)
            if digest(temporary)!=item['sha256']:raise RuntimeError('Release input checksum mismatch: '+name)
            temporary.replace(target)
        finally:temporary.unlink(missing_ok=True)
    return target


def is_macho(file):
    if file.is_symlink() or not file.is_file():return False
    with file.open('rb') as stream:return stream.read(4) in MACHO


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--release-version',default='0.1.0-alpha.2',help='Unique prerelease version used in the artifact name')
    parser.add_argument('--identity',required=True,help='Developer ID Application certificate hash or name')
    parser.add_argument('--notices',type=Path,required=True,help='Prepared redistribution notices folder')
    args=parser.parse_args()
    if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+(?:-[a-z0-9.]+)?',args.release_version):raise SystemExit('Choose a semantic release version.')
    if shutil.disk_usage(ROOT).free<5*1024**3:raise SystemExit('Packaging needs at least 5 GiB free.')
    if os.uname().machine!='arm64':raise SystemExit('This release target is Apple Silicon only.')
    inputs=json.loads((ROOT/'script/release-inputs.json').read_text())
    python=acquire(inputs['python'],'python-3.14.10-20261026-arm64.tar.gz')
    ckan=acquire(inputs['ckan'],'CKAN-1.36.4.dmg')
    source=ROOT/'dist/Vector.app'
    if not source.is_dir():raise SystemExit('Run script/build_and_run.sh --build first.')
    info=plistlib.loads((source/'Contents/Info.plist').read_bytes())
    output=ROOT/'dist/release';output.mkdir(parents=True,exist_ok=True)
    staging=ROOT/'.build/release-staging'
    if staging.exists():shutil.rmtree(staging)
    staging.mkdir();bundle=staging/'Vector.app';shutil.copytree(source,bundle,symlinks=True)
    resources=bundle/'Contents/Resources'
    runtime=resources/'runtime';runtime.mkdir()
    with tarfile.open(python) as archive:archive.extractall(runtime,filter='data')
    # pip, development headers and static build artifacts aren't application runtime.
    for folder in (runtime/'python/include',runtime/'python/share',runtime/'python/lib/python3.14/site-packages'):
        if folder.exists():shutil.rmtree(folder)
    for file in (runtime/'python/bin').iterdir():
        if file.name not in ('python3.14','python3','python'):file.unlink()
    for file in (runtime/'python/lib').rglob('*.a'):file.unlink()
    for cache in sorted(runtime.rglob('__pycache__'),key=lambda p:len(p.parts),reverse=True):
        if cache.exists():shutil.rmtree(cache)
    with (resources/'runtime.plist').open('wb') as file:
        plistlib.dump({'PythonRelative':'runtime/python/bin/python3.14','PythonVersion':inputs['python']['version']},file)
    mount=ROOT/'.build/ckan-release-mount';mount.mkdir(exist_ok=True)
    run(['/usr/bin/hdiutil','attach','-readonly','-nobrowse','-mountpoint',mount,ckan],stdout=subprocess.DEVNULL)
    try:
        applications=list(mount.glob('*.app'))
        if len(applications)!=1:raise RuntimeError('Unexpected CKAN disk-image layout')
        target=resources/'CKAN';target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copytree(applications[0]/'Contents/MacOS/arm64',target,symlinks=True)
    finally:run(['/usr/bin/hdiutil','detach',mount],stdout=subprocess.DEVNULL)
    licenses=resources/'Licenses';shutil.copytree(args.notices,licenses)
    if not (licenses/'CKAN-MIT.txt').is_file() or not (licenses/'python/LICENSE.cpython.txt').is_file():raise RuntimeError('Redistribution notices are missing')
    shutil.copy2(ROOT/'THIRD_PARTY.md',licenses/'THIRD_PARTY.md')
    shutil.copy2(ROOT/'LICENSE',licenses/'Vector-LICENSE.txt')
    # Signing cannot include generated caches, state, credentials or development data.
    forbidden=[]
    for file in bundle.rglob('*'):
        if file.is_symlink():
            if not file.resolve().is_relative_to(bundle.resolve()):raise RuntimeError('A bundled symlink escapes the app: '+str(file.relative_to(bundle)))
            continue
        if file.name in ('assistant.env','auth.json','state.sqlite3','runtime.plist.partial') or file.suffix in ('.sqlite3','.pyc') or '__pycache__' in file.parts:
            forbidden.append(str(file.relative_to(bundle)))
    if forbidden:raise RuntimeError('Unexpected private/generated files in bundle: '+', '.join(forbidden[:8]))
    executables=[p for p in resources.rglob('*') if is_macho(p)]
    def sign(file):
        command=['/usr/bin/codesign','--force','--timestamp','--options','runtime','--sign',args.identity]
        if file.name=='CKAN-CmdLine':command+=['--entitlements',ROOT/'script/ckan-entitlements.plist']
        run([*command,file],stdout=subprocess.DEVNULL,stderr=None)
    with ThreadPoolExecutor(max_workers=4) as workers:list(workers.map(sign,executables))
    run(['/usr/bin/codesign','--force','--timestamp','--options','runtime','--sign',args.identity,bundle])
    run(['/usr/bin/codesign','--verify','--deep','--strict',bundle])
    # Verify imports and CKAN with no Homebrew tools or user Python packages.
    minimal={'PATH':'/usr/bin:/bin:/usr/sbin:/sbin','HOME':str(Path.home()),'LANG':'en_US.UTF-8'}
    run([runtime/'python/bin/python3.14','-I','-B','-c','import ssl,sqlite3,ctypes,fcntl,tomllib; print("Bundled Python imports verified")'],env=minimal)
    result=run([resources/'CKAN/CKAN-CmdLine','version'],env=minimal,capture_output=True,text=True)
    if inputs['ckan']['version'] not in result.stdout:raise RuntimeError('Unexpected bundled CKAN version')
    for file in executables:
        linked='\n'.join(subprocess.check_output(['/usr/bin/otool','-L',file],text=True).splitlines()[1:])
        if '/opt/homebrew/' in linked or '/Users/' in linked:raise RuntimeError('An executable links to the build machine: '+str(file.relative_to(bundle)))
    (staging/'Applications').symlink_to('/Applications')
    shutil.copy2(ROOT/'LICENSE',staging/'LICENSE.txt')
    (staging/'Install Vector.txt').write_text('Vector '+args.release_version+' — Apple Silicon, macOS 14 or later\n\nDrag Vector into Applications, then open it from Applications.\nKSP is not included; Vector finds your own installation.\nPython and CKAN are included. The catalog downloads on first launch.\nAI is optional. API providers need a key; Grok subscription sign-in additionally needs the official Grok Build 1.0.41 client.\n\nThis alpha does not include an automatic updater. Finish any running operation before replacing an older copy.\n\nLicense: MIT. See LICENSE.txt in this disk image for the full text.\nBundled Python, CKAN and .NET notices are in Vector.app/Contents/Resources/Licenses/.\n')
    dmg=output/('Vector-'+args.release_version+'-macos-arm64.dmg')
    if dmg.exists():dmg.unlink()
    run(['/usr/bin/hdiutil','create','-volname','Vector','-srcfolder',staging,'-format','UDZO','-ov',dmg],stdout=subprocess.DEVNULL)
    run(['/usr/bin/codesign','--force','--timestamp','--sign',args.identity,dmg])
    run(['/usr/bin/hdiutil','verify',dmg],stdout=subprocess.DEVNULL)
    manifest={'version':args.release_version,'artifact':dmg.name,'build':int(info['CFBundleVersion']),'architecture':'arm64','minimumMacOS':'14.0','source':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'python':inputs['python'],'ckan':inputs['ckan'],'machOFilesSigned':len(executables),'bundledPython':True,'bundledCKAN':True,'ownerDataIncluded':False,'notarized':False,'sha256':digest(dmg),'bytes':dmg.stat().st_size}
    (output/'release-manifest.json').write_text(json.dumps(manifest,indent=2))
    (output/'SHA256SUMS').write_text(manifest['sha256']+'  '+dmg.name+'\n')
    shutil.copy2(ROOT/'script/notarize_macos.sh',output/'notarize_macos.sh')
    finish=output/'Finish Apple notarization.command'
    finish.write_text('#!/bin/bash\nset -euo pipefail\nRELEASE_DIR="$(cd "$(dirname "$0")" && pwd)"\nexec /bin/bash "$RELEASE_DIR/notarize_macos.sh" "$RELEASE_DIR"\n')
    finish.chmod(0o755)
    print(json.dumps({'dmg':str(dmg),'megabytes':round(dmg.stat().st_size/1024**2,1),'nativeFilesSigned':len(executables),'notarized':False}))


if __name__=='__main__':main()
