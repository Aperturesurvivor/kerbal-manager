# macOS installer

## Latest artifact — build 35, November 3, 2026

`Vector-0.1.0-alpha.2-macos-arm64.dmg` contains source
`3c654d8` and the structured agent harness. Runs finish naturally by default;
Stop, per-request connection timeouts and deterministic validation remain.
The existing approved Python/CKAN runtime pins are unchanged.

Apple accepted submission `2503f9c3-60ad-4a48-8f38-cb093ae95ad6` with no issues.
The stapled DMG and contained app pass Gatekeeper as Notarized Developer ID;
nested strict signatures and the final copied checksum pass.

- Bytes: `81747442`.
- SHA-256: `cb0806617c7db9aced12e5216750bd8fb6e6fa462da37126c18b71c9c72ebb0f`.
- Local handoff: `Documents/ChatGPT/Vector/Releases/0.1.0-alpha.2/`.
- Qualification: 188 Python and 79 Node tests, natural completion after 30
  offline tool rounds, cancellation after the former total deadline, ten-step
  real-renderer completion/reload, and packaged stdio MCP discovery (13 tools).

Build 35 is installed locally with the existing manager data preserved. The
previous build 33 app and a private database backup are retained outside the
source checkout. A real Grok research request completed naturally after seven
tools and 120 seconds, rendering recommendations and mod cards without creating
jobs, queues or actions or changing profile records. No public release has been published. Second-Mac, macOS 14
hardware and Windows qualification remain pending.

## Previous artifact — build 34

Vector 0.1.0-alpha.1, native build 34, targets **Apple Silicon, macOS 14+**.
The local DMG is Developer ID signed with hardened runtime and notarized by
Apple. Its stapled ticket and Gatekeeper checks for both the DMG and packaged
app pass as of November 3, 2026. A quarantined download test on another Mac
remains pending. The source repository remains private; no public release has
been published.

Open the DMG and drag Vector to Applications. KSP is not included. Internet is
needed for the initial CKAN catalog, publisher images and uncached mod archives.
API chat needs the user's own connection. Grok subscription chat additionally
needs the official Grok Build 1.0.41 client; that optional client is not bundled.
ChatGPT subscription sign-in is unfinished. No automatic updater is included.

## Included runtimes

- CPython 3.14.10, Astral python-build-standalone 20261026, arm64 macOS.
- CKAN 1.36.4.26132 command-line client, including its .NET 10.0.5 runtime.
- Upstream copyright and license notices in `packaging/licenses/`, copied into
  `Vector.app/Contents/Resources/Licenses/`.

The full Python archive supplies license notices only. The smaller stripped
runtime is used in the app. Download URLs and SHA-256 hashes are pinned in
`script/release-inputs.json`. No Homebrew, pip install or system Python setup is
needed by the installed app. KSP, mods, profiles, API keys and Grok sessions are
excluded. The existing `KerbalManager` data location is preserved on upgrades.

## Build

At least 5 GiB free is required. Use an existing Python 3.11+ and Xcode command
line tools on the build machine. No additional JavaScript packages are needed.

```sh
./script/build_and_run.sh --build
python3 script/package_macos.py --identity '<Developer ID Application identity>' --notices packaging/licenses
```

The packager verifies cached downloads, uses fresh staging, signs runtime code
before the outer app, checks imports and CKAN with a system-only PATH, rejects
external library links/private state, and creates a signed DMG, SHA256SUMS and
release-manifest.json under `dist/release/`. Existing input caches are reused.
The app selects another loopback port if an older development backend occupies
its default; it leaves that service untouched. First-run catalog acquisition is
metadata-only and requires no game/profile. Existing archives remain shared via
CKAN's cache.

## Apple notarization

Run `script/notarize_macos.sh` in Terminal after building. If no saved profile is
available, the helper asks for the Apple Account associated with the signing
certificate and invokes Apple's secure password prompt. Create an app-specific
password at https://account.apple.com if necessary and enter it only in that
prompt. No password is passed in command-line arguments, printed, or stored in
Vector. Apple saves the credential profile in Keychain as `Vector-notarization`.
An existing profile can be selected with `VECTOR_NOTARY_PROFILE`.

The helper submits this signed DMG to Apple, requires Accepted status, staples
and validates the ticket, checks Gatekeeper, then updates its checksum and
manifest. A rejection/timeout exits without marking the artifact notarized;
review the submission with `xcrun notarytool log` before retrying.

## Verification and limits

168 Python and 73 Node tests pass. Native build 34 compiles. Signature and disk
image checksum checks pass, and bundled Python imports plus CKAN version execute
with a minimal PATH. A copy extracted from the DMG into a path containing spaces
launches its own bundled Python server, creates a disposable profile and renders
the real CKAN Browse catalog. It has no configured AI key or owner profiles.

This is same-Mac isolation, not a fresh physical machine: the global CKAN metadata
cache already exists. Empty-cache initialization/failure/retry-lock behavior is
covered by tests; the actual global metadata-update command was also exercised.
A second-Mac quarantined download, macOS 14 hardware run, game-install workflow
through this particular bundle, and broad gameplay compatibility remain pending.
Prior owner KSP launch success remains separate evidence. Test copies and data
are retained outside the source checkout; the owner app and live backends were
not replaced.

## Notarized artifact receipt — November 3, 2026

- Artifact: `Vector-0.1.0-alpha.1-macos-arm64.dmg` (build 34).
- App source: `ea9679c7656fc9cd8bca48a5c621020d74355380`.
- Apple submission: `9bc88e52-8b1d-47a7-929b-9beed8b3d7a4`, Accepted, status code 0, no issues.
- Ticket validation, nested code signatures, and Gatekeeper assessment of the
  DMG and the app mounted from it all pass (`Notarized Developer ID`).
- Final bytes: `81478511`.
- SHA-256: `03e32e3f353782f712f6719dd1e01ce001bc0fd0b72ca25f1d009738d9a828c4`.

The final DMG, receipt, Apple scan log, manifest and `SHA256SUMS` are retained in
`Documents/ChatGPT/Vector/Releases/0.1.0-alpha.1/`. The checksum changed when
Apple's ticket was stapled; use this final value. The owner configured the
credential directly in Apple's prompt; no credential is part of this receipt.
