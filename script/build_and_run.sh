#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
MODE="${1:-run}"
PYTHON="${KERBAL_PYTHON:-$(command -v python3)}"
"$PYTHON" -c 'import shutil,sys; free=shutil.disk_usage(".").free; print(f"Free space: {free/1024**3:.2f} GiB"); sys.exit(0 if free>=5*1024**3 else "Build requires at least 5 GiB free.")'
APP_BUNDLE="$ROOT_DIR/dist/Vector.app"
mkdir -p "$APP_BUNDLE/Contents/MacOS" "$APP_BUNDLE/Contents/Resources" .build/module-cache
# Only terminate this project's previous desktop window; keep the local server and jobs alive.
/usr/bin/pkill -f "^$APP_BUNDLE/Contents/MacOS/KerbalManager$" || true
/usr/bin/xcrun swiftc native/KerbalManager.swift -o "$APP_BUNDLE/Contents/MacOS/KerbalManager" -framework Cocoa -framework WebKit -module-cache-path "$ROOT_DIR/.build/module-cache" -target "$(/usr/bin/uname -m)-apple-macosx14.0"
"$PYTHON" script/build_icon.py
"$PYTHON" - "$APP_BUNDLE" "$PYTHON" <<'PY'
import pathlib,plistlib,shutil,sys
bundle=pathlib.Path(sys.argv[1]); resources=bundle/'Contents/Resources'
for name in ('kerbal','web','media'):
 target=resources/name
 if target.exists():shutil.rmtree(target)
 shutil.copytree(name,target,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
shutil.copy2('.build/AppIcon.icns',resources/'AppIcon.icns')
shutil.copy2('native/bootstrap.py',resources/'bootstrap.py')
with (bundle/'Contents/Info.plist').open('wb') as f:
 plistlib.dump({'CFBundleExecutable':'KerbalManager','CFBundleIdentifier':'dev.kerbal.manager','CFBundleName':'Vector','CFBundleDisplayName':'Vector','CFBundleShortVersionString':'0.1.0','CFBundleVersion':'35','CFBundleIconFile':'AppIcon','CFBundlePackageType':'APPL','LSMinimumSystemVersion':'14.0','NSPrincipalClass':'NSApplication','NSAppTransportSecurity':{'NSAllowsLocalNetworking':True}},f)
with (resources/'runtime.plist').open('wb') as f:plistlib.dump({'Python':sys.argv[2]},f)
PY
/usr/bin/codesign --force --deep --sign - "$APP_BUNDLE"
case "$MODE" in
 run) /usr/bin/open -n "$APP_BUNDLE";;
 --verify) /usr/bin/open -n "$APP_BUNDLE"; sleep 2; /usr/bin/pgrep -f "^$APP_BUNDLE/Contents/MacOS/KerbalManager$";;
 --debug) /usr/bin/lldb -- "$APP_BUNDLE/Contents/MacOS/KerbalManager";;
 --logs|--telemetry) /usr/bin/open -n "$APP_BUNDLE"; /usr/bin/log stream --info --style compact --predicate 'process == "KerbalManager"';;
 --build) echo "$APP_BUNDLE";;
 *) echo 'Usage: script/build_and_run.sh [--verify|--debug|--logs|--telemetry|--build]' >&2; exit 2;;
esac
