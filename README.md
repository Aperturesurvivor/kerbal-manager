# Kerbal Manager

A local KSP 1 mod manager with a monochrome desktop interface, independent game profiles, reviewed CKAN change plans, recovery points, and actual file/log diagnostics. AI integration is intentionally deferred.

This is a working macOS alpha, not a public release. It uses the installed official CKAN client as its package engine. It does not bundle KSP, CKAN, a model, or credentials.

## Run

Requirements: macOS 14 or newer on Apple Silicon, Python 3.10+, Xcode Command Line Tools, an installed official CKAN client, and your own KSP 1 installation. The current verified game version is 1.12.5. No Python or JavaScript packages are required.

```sh
./script/build_and_run.sh
```

This builds and opens `dist/Kerbal Manager.app`. The app starts the local server if needed. The build records the current Python executable; Python must remain installed at that path. For development without the native window:

```sh
python3 -m kerbal --port 8908
```

Open `http://127.0.0.1:8908/` on the serving Mac. Loopback addresses work only on that Mac. The server stays running when the window closes so downloads and private browser sessions can finish. To update backend code, wait for jobs to finish, stop that server process, and reopen the rebuilt app. Builds reuse a running backend; they never interrupt a mod operation.

`script/build_and_run.sh` also accepts `--verify`, `--build`, `--debug`, `--logs`, and `--telemetry`. The Codex Run action uses this same script.

## Use

1. Add the KSP folder containing `GameData`, `readme.txt`, and `buildID.txt`. Steam's normal macOS installation is detected automatically. Existing installations are view-only.
2. Create an independent managed profile. **Clean** includes the stock game and owned DLC; **Clone** includes source mods and configuration. Copying saves is optional. Close the source game before cloning mods or saves.
3. Browse the real cached CKAN catalog. Search and filter, inspect a specific release, then queue installs or removals. Installations and removals use separate plans.
4. Resolve a plan. CKAN is explicitly answered **No** during this step, so resolving never approves downloads or mod-file changes. Required dependencies and cascading removals appear in the review.
5. Apply the reviewed plan. The manager saves a recovery point, pins the planned versions, verifies CKAN's actual confirmation again, applies changes, then checks the installed registry and tracked files. Unexpected changes, cancellation, or failure trigger recovery.
6. Use **Installed → Recovery points** to restore mods and configuration. Current saves remain in place. The state being replaced is preserved in another recovery point first.
7. Diagnose reads this profile's real files, dependency records, and a bounded tail of its own `KSP.log`. Log signatures are evidence, not a proven explanation. Launch starts the selected profile on the serving Mac.

Profiles and state live under `~/Library/Application Support/KerbalManager/`. APFS copies use independent copy-on-write files, never writable hard links. Copies on other filesystems require enough space for full contents. Operations reserve 5 GiB of free headroom. The app never deletes caches or user files to make room automatically.

The catalog comes from CKAN's existing `KSP-default` cache. Refresh invokes CKAN's official updater in the selected managed profile. Release compatibility is upstream metadata; CKAN performs the actual dependency resolution. Ambiguous provider choices or unrecognized confirmation output stop for review rather than guessing.

## Private browser access

The server binds only to `127.0.0.1`. Host validation, same-origin mutation checks, a session CSRF token, and the host owner's Tailscale identity protect the private control surface. Do not expose it through Funnel or a generic public reverse proxy. The intended mount is `/kerbal/`, including the trailing slash.

Example on a Mac already configured with Tailscale:

```sh
tailscale serve --bg --https=443 --set-path=/kerbal http://127.0.0.1:8908
```

The receiving device must use the same owner's authorized Tailscale identity. The serving Mac must be awake, connected, and running the manager. Other tailnet identities are denied. Native access uses loopback and needs no Tailscale account.

## Mod imagery and app icon

Discover now opens a curated **Popular 100** collection. The selector also exposes the complete CKAN catalog. Texture resolutions and related package variants share project pages, while the underlying install queue still uses exact CKAN identifiers and releases.

The collection has 113 reviewed publisher images across 64 projects, with original colors, galleries, visible credits, source links, and local caching. The remaining 36 projects have clearly labeled metadata cards rather than invented screenshots. Media is not tied to the selected release. The browser never contacts external image hosts directly. See [the media ledger](media/README.md) for coverage and provenance; `python3 script/cache_media.py` optionally prefetches everything for offline browsing.

The native app has a generated monochrome orbital icon, packaged at all standard macOS sizes and used as its browser favicon. The source and generation prompt are retained in `native/Assets/`.

## MCP foundation

A read-only MCP stdio adapter exposes profiles, inventory, catalog search, release details, diagnostics, and recovery-point listings. It reads the same running local manager; no model integration or key is needed. Filesystem changes remain in the app's review flow for this alpha.

```sh
python3 -m kerbal.mcp
```

For an MCP client, configure an absolute Python executable, arguments `-m kerbal.mcp`, and this repository as the working directory (or set `PYTHONPATH` to this repository). Start the app first. The adapter follows the [MCP stdio transport](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports) and [tool schema](https://modelcontextprotocol.io/specification/2025-11-25/server/tools); the smoke tests exercise JSON-RPC initialization, notifications, tools listing, and argument validation. An external AI client's end-to-end integration has not been exercised.

## Verification

```sh
python3 -m unittest discover -s tests -v
node --check web/app.js
node --test tests/test_workspace.cjs
./script/build_and_run.sh --verify
```

Meaningful coverage includes independent copies, source preservation, profile/symlink boundaries, negative-confirmation planning, non-newline prompts, full dependency/cascade review, stale-plan rejection, failed-install rollback preserving saves, interrupted-operation recovery, HTTP authorization/CSRF, and MCP stdio.

Live evidence on the development Mac: a clean independent 1.12.5 profile; actual Community Category Kit v112.0.1 download/install; removal; recovery restoring its registry and tracked files; original Steam registry checksum unchanged. The source installation's unmanaged mods were preserved. This establishes filesystem and package-manager behavior; it is not a gameplay compatibility test.

## Current limits

- Native packaging and game launch are macOS/Apple Silicon first. No portable, notarized, self-contained distribution is produced yet.
- In-place upgrades, automatic unmanaged-mod adoption, save backups, provider-choice dialogs, modpack import/export, and recovery-point deletion are not implemented. To change a managed mod's version, review removal and then install the desired release.
- Recovery points cover mods and configuration, not saves. An interrupted operation with a recovery point blocks further mutations until restored. A machine failure during the final directory swap may require manual recovery; this is not a crash-atomic filesystem transaction.
- Checking version bounds is for display/filtering. Package solving, conflict checks, checksums, and extraction belong to CKAN.
- No AI chat, remote model, telemetry, public release, or automatic game repair is connected. Mod imagery comes from credited publishers; the app icon is generated artwork.

## Open-source preparation

This source is kept in a standalone local Git repository. Final project name, license choice, public repository, and distribution signing remain decisions for the owner. No license grant or public publication is implied yet. See `THIRD_PARTY.md` for upstream attribution.
