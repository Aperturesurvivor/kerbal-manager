#!/bin/bash
# Run interactively in Terminal. Apple credentials never enter Vector or argv.
set -euo pipefail
RELEASE_DIR="${1:-$(cd "$(dirname "$0")/../dist/release" && pwd)}"
ARTIFACT=$(/usr/bin/python3 - "$RELEASE_DIR/release-manifest.json" <<'PYTHON'
import json,pathlib,re,sys
manifest=json.load(open(sys.argv[1]));name=manifest.get('artifact','Vector-'+manifest['version']+'-macos-arm64.dmg')
if pathlib.Path(name).name!=name or not re.fullmatch(r'[A-Za-z0-9._-]+\.dmg',name):raise SystemExit('Invalid installer filename.')
print(name)
PYTHON
)
DMG="$RELEASE_DIR/$ARTIFACT"
PROFILE="${VECTOR_NOTARY_PROFILE:-Vector-notarization}"
[[ -f "$DMG" ]] || { echo "Installer not found: $DMG" >&2; exit 1; }
/usr/bin/codesign --verify --strict "$DMG"
TEAM_ID=$(/usr/bin/codesign -dv "$DMG" 2>&1 | /usr/bin/sed -n 's/^TeamIdentifier=//p')
[[ -n "$TEAM_ID" && "$TEAM_ID" != "not set" ]] || { echo 'A Developer ID signed installer is required.' >&2; exit 1; }
if ! /usr/bin/xcrun notarytool history --keychain-profile "$PROFILE" >/dev/null 2>&1; then
    echo 'Use the Apple Account associated with your Developer ID certificate.'
    echo 'Create an app-specific password at https://account.apple.com if needed.'
    echo 'Enter that password only at the secure Apple tool prompt below.'
    read -r -p 'Apple Account email: ' APPLE_ACCOUNT
    /usr/bin/xcrun notarytool store-credentials "$PROFILE" --apple-id "$APPLE_ACCOUNT" --team-id "$TEAM_ID"
fi
echo "Submitting the signed installer to Apple. This can take several minutes…"
/usr/bin/xcrun notarytool submit "$DMG" --keychain-profile "$PROFILE" --wait --timeout 15m --output-format json > "$RELEASE_DIR/notarization.json"
/usr/bin/python3 - "$RELEASE_DIR/notarization.json" <<'PY'
import json,sys
result=json.load(open(sys.argv[1]))
if result.get('status')!='Accepted':
    raise SystemExit('Apple has not accepted this submission. See notarization.json before distributing.')
print('Apple accepted the installer.')
PY
/usr/bin/xcrun stapler staple "$DMG"
/usr/bin/xcrun stapler validate "$DMG"
/usr/sbin/spctl --assess --type open --context context:primary-signature --verbose=2 "$DMG"
/usr/bin/python3 - "$RELEASE_DIR" <<'PY'
import hashlib,json,pathlib,sys
folder=pathlib.Path(sys.argv[1]);manifest_path=folder/'release-manifest.json';manifest=json.loads(manifest_path.read_text())
dmg=folder/manifest.get('artifact','Vector-'+manifest['version']+'-macos-arm64.dmg')
hasher=hashlib.sha256()
with dmg.open('rb') as stream:
    for block in iter(lambda:stream.read(1024*1024),b''):hasher.update(block)
checksum=hasher.hexdigest()
manifest.update(notarized=True,sha256=checksum,bytes=dmg.stat().st_size)
manifest_path.write_text(json.dumps(manifest,indent=2)+'\n')
(folder/'SHA256SUMS').write_text(checksum+'  '+dmg.name+'\n')
print('Notarized installer and checksum are ready: '+str(dmg))
PY
