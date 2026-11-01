# Vector

A local KSP 1 workspace with a monochrome desktop interface, independent game profiles, reviewed CKAN change plans, recovery points, and actual file/log diagnostics. The profile sidebar and Chat / Mods / Config workspace share the real manager engine. Optional OpenRouter or OpenAI chat uses that same catalog and request queue; applying changes remains explicit.

Vector is intended to grow into a modern KSP superapp. Josiah chose the name for its flight meaning and connection to the KSP Vector engine. A header matching the main panel groups the native window-control area, rocket, Vector name and sidebar toggle. Its lower-right curve joins the main panel like the selected-profile connection. The native control strip matches the 60-point tab header. Its 28-point app controls have 16 points above and below; AppKit’s traffic-light buttons share the same vertical center with a 16-point left inset. Collapsing hides the entire sidebar while retaining the header controls. Hidden sidebar controls leave the keyboard focus order; collapse state is remembered locally, and narrow browser windows retain the full overlay sidebar.

This is a working macOS alpha, not a public release. It uses the installed official CKAN client as its package engine. It does not bundle KSP, CKAN, a model, or credentials.

## Run

Requirements: macOS 14 or newer on Apple Silicon, Python 3.10+, Xcode Command Line Tools, an installed official CKAN client, and ownership of KSP 1. No Python or JavaScript packages are required. Automatic Steam downloads can use the separately installed, pinned DepotDownloader 3.4.0 helper; the Steam client route uses Steam itself.

```sh
./script/build_and_run.sh
```

This builds and opens `dist/Vector.app`. The app starts the local server if needed. The build records the current Python executable; Python must remain installed at that path. For development without the native window:

```sh
python3 -m kerbal --port 8908
```

Open `http://127.0.0.1:8908/` on the serving Mac. Loopback addresses work only on that Mac. The server stays running when the window closes so downloads and private browser sessions can finish. To update backend code, wait for jobs to finish, stop that server process, and reopen the rebuilt app. Builds reuse a running backend; they never interrupt a mod operation.

`script/build_and_run.sh` also accepts `--verify`, `--build`, `--debug`, `--logs`, and `--telemetry`. The Codex Run action uses this same script.

## Use

1. Create a named profile immediately. Choose its game version later in **Config**, or press Play to set it up.
2. Choose a KSP version. Vector discovers validated local copies using Steam library manifests, configured sources, Epic metadata and common game locations. It prepares one reusable clean base per version and independent profile folders. Game sources do not become new sidebar profiles. An advanced folder locator remains in Settings → Game versions.
3. Missing versions can be downloaded from pinned macOS Steam depots after mobile QR approval. Steam passwords/codes are never accepted by Vector. Alternatively, use Steam’s own client to sign in/select/install; Vector watches for that exact version and continues when Steam reports it fully installed. This fallback requires Steam’s installation controls. Trying another version creates a separate clean profile and retains the original mods/saves. Duplicate profile remains available for copying an existing setup.
4. In **Mods**, switch between **Installed** and **Browse** to search your setup or the real cached CKAN catalog. Search/filter, inspect releases and publisher galleries, then queue installs or removals. Each profile retains its own requests. Rename, reorder and duplicate from the sidebar. Removing a profile retains its files and records; restore it from Settings.
5. **Review changes → Resolve plan** shows the requested packages, required dependencies and cascading removals separately. CKAN is answered **No** while resolving: downloads and file changes are not approved.
6. **Apply changes** explicitly approves that resolved plan. The engine saves a recovery point, pins versions, verifies CKAN's confirmation again, applies changes and checks the registry/files. Failure/cancellation triggers recovery. Progress remains accessible after closing its dialog; reconnect observes the same job and never resubmits Apply.
7. **Configuration → Recovery points** restores mods/configuration, preserves current saves and clears that profile's pending requests. The current setup is preserved in another point first. Diagnostics reads real files and bounded startup evidence. Play launches on the serving Mac, after confirmation; process start is not gameplay verification.
8. Optional AI can search, inspect, open the normal pages, diagnose and queue requested changes. Its results use the same mod list and review flow. It has no Apply, restore, launch, shell or arbitrary-file tool.

Inside Mods, Browse and Installed rows expand details inline, one at a time. Click the same row or press Escape to collapse; Overview, Dependencies, Versions, publisher galleries and queue actions remain available. Height changes animate with reduced-motion support, without a mod-details overlay or a separate detail scroller. Installed row controls retain three columns at narrow widths.

**Chat** is the default tab and uses the full workspace for conversation, thinking status and review cards. **Mods** groups Installed and Browse, retaining inline details and search. **Config** contains game-version/setup, diagnostics, recovery and catalog controls. AI connection belongs to app Settings and applies to every profile. Play is available from every tab. Each profile retains its own conversation, draft and last Mods view during the session.

AI replies render Markdown: bold, italics, strikethrough, headings, nested lists, checklists, quotes, tables, links, and inline/fenced code. User messages stay literal. Model-provided HTML is escaped; only HTTP, HTTPS and email links can open, and images become links rather than loading remote content automatically. The renderer runs locally without new dependencies. Code blocks and wide tables scroll within the message.

Choosing change review from Mods opens its card in Chat. Resolve never approves installation; Apply remains a separate human action. The three-dot thinking indicator appears only in the requesting profile and clears on success or failure; reduced-motion preferences disable its movement.

Profiles and state live under `~/Library/Application Support/KerbalManager/`. APFS copies use independent copy-on-write files, never writable hard links. Copies on other filesystems require enough space for full contents. Operations reserve 5 GiB of free headroom. The app never deletes caches or user files to make room automatically.

The catalog comes from CKAN's existing `KSP-default` cache. Refresh invokes CKAN's official updater in the selected managed profile. Release compatibility is upstream metadata; CKAN performs the actual dependency resolution. Ambiguous provider choices or unrecognized confirmation output stop for review rather than guessing.

## Automatic game setup

Install the optional pinned helper explicitly with `python3 script/install_steam_helper.py`. This installs the Apple Silicon macOS 3.4.0 package under the app’s private data directory after archive and binary checksum verification. It adds no Python/JavaScript packages and is not bundled into Vector.

The initial catalog pins 21 macOS Steam branches/manifests checked on October 31, 2026 (`media/game-versions.json`). The selected version must match the actual downloaded game files before a base/profile is published. Helper downloads currently acquire the base game; detected local/Steam-client sources retain their installed DLC. Not every historical build is guaranteed to be accessible or compatible with current macOS. GOG/Epic sources can be detected locally; their authenticated download providers are not implemented.

Mobile approval authorizes the helper without entering a Steam password in Vector. Its reusable Steam session is stored privately outside the repository, never in job logs or API responses. QR data is ephemeral and cleared when the operation ends. Browser OpenID supplies identity rather than this content-download session, so no browser-only download authorization is claimed. The alternate Steam-client route uses Steam’s own sign-in and install UI.

Downloads/profile setup are serialized, cancellable and resumable. A cancelled helper download keeps its private partial cache for retry. Cancelling the Steam-client route stops Vector waiting; a Steam-owned download continues under Steam’s control. Existing profiles and source game files are not overwritten. Source imports and new profiles use independent APFS clones where available; fallback copying still enforces disk headroom.

Current verification (October 31, 2026): 71 Python tests and 34 Node checks pass. Installed build 17 automatically found a real local KSP 1.12.5 copy and configured an existing draft in place. A separate real Steam-client download of KSP 1.11.2 was detected after Steam finished, imported into a clean base, and used to create an independent alternate profile. Readme/executable hashes match the base with distinct inodes; owned DLC is retained. Native Config shows the resulting version, and both private HTTPS routes serve the exact current assets. The mobile route reached a real Steam QR challenge but was not approved, so helper download completion/session reuse are not live-verified. Gameplay and the other catalog versions remain unverified.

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

The sidebar and browser icon use the unboxed rocket-arrow mark in `web/icon.svg`. The native bundle uses the same design on a monochrome rounded tile at standard macOS sizes. Its generated source and prompt remain in `native/Assets/`; the in-app SVG is a clean reconstruction of that direction.

## AI connection

The server-side adapter supports OpenAI and [OpenRouter’s compatible Responses API](https://openrouter.ai/docs/api_reference/responses/overview), with strict function schemas, sequential calls, a bounded action/time budget and `store: false`. Default models are `gpt-6-luna` and `openai/gpt-6-luna`, respectively; choose a model with tool-calling support. No SDK or new dependency is required.

Open **Config → AI connection → Set up** (also available in Settings). Select OpenRouter or OpenAI, enter its model ID and API key, then **Save connection**. A blank key field preserves the current key when updating the same provider; changing provider requires its key. Reopen this dialog to replace or remove a saved key. Saving verifies the settings locally, not provider access; send a chat message to try it.

The backend writes `assistant.env` atomically with owner-only permissions under its private manager home, outside the project. It refuses symlink/hard-link targets and never returns a saved key in API responses or browser fields. No key enters browser storage or source control. Saved settings take precedence over an inherited `OPENAI_API_KEY` or `OPENROUTER_API_KEY`; `ASSISTANT_PROVIDER`, `OPENAI_MODEL` and `OPENROUTER_MODEL` support environment configuration. Removing saved settings can reveal an existing server environment configuration again. Provider URLs are fixed, not user-supplied. An unconfigured assistant is labeled as such and does not simulate replies. Live provider verification remains pending until the owner supplies a usable key.

Only the selected profile's name/version, your conversation and bounded mod/check summaries are sent to the selected provider automatically. Paths, saves, raw startup logs and diagnostic evidence stay on this Mac. Conversations/drafts are isolated per profile in the browser session and clear on refresh. Chat is always available as the primary tab. Removing a profile is reversible and does not reclaim its disk space.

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
node --test tests/test_markdown.cjs
./script/build_and_run.sh --verify
```

Meaningful coverage includes independent copies, source preservation, profile/symlink boundaries, negative-confirmation planning, non-newline prompts, full dependency/cascade review, stale-plan rejection, failed-install rollback preserving saves, interrupted-operation recovery, HTTP authorization/CSRF, and MCP stdio.

Live evidence on the development Mac: a clean independent 1.12.5 profile; actual Community Category Kit v112.0.1 download/install; removal; recovery restoring its registry and tracked files; original Steam registry checksum unchanged. The source installation's unmanaged mods were preserved. This establishes filesystem and package-manager behavior; it is not a gameplay compatibility test.

## Current limits

- Native packaging and game launch are macOS/Apple Silicon first. No portable, notarized, self-contained distribution is produced yet.
- In-place upgrades, automatic unmanaged-mod adoption, save backups, provider-choice dialogs, modpack import/export, and recovery-point deletion are not implemented. To change a managed mod's version, review removal and then install the desired release.
- Recovery points cover mods and configuration, not saves. An interrupted operation with a recovery point blocks further mutations until restored. A machine failure during the final directory swap may require manual recovery; this is not a crash-atomic filesystem transaction.
- Checking version bounds is for display/filtering. Package solving, conflict checks, checksums, and extraction belong to CKAN.
- Live AI access requires a saved key or server environment configuration; provider-free tool-loop tests are not live API verification. No telemetry, public release, or automatic game repair is connected. Mod imagery comes from credited publishers; the app icon is generated artwork.

## Integrated workspace verification

The new shell is tested against actual catalog/inventory and an existing TweakScale request, which resolved to ModuleManager, KSP Recall and TweakScale Redistributable without applying. Disposable fixture profiles exercise named drafts, detected version selection, copying, queue/dependency review, actual fixture-file installation, injected failure rollback, recovery, rename/order and reversible removal. The existing game installation and pending real request are retained.

The backend retains its 54-test baseline; all 22 UI regression tests pass. Coverage adds profile lifecycle/version-drift checks, stale queue-update rejection, cross-profile async responses, release-selection races, persisted review/results, game-exit refresh and assistant tool/privacy bounds. Desktop and 390×844 layouts were checked in light/dark modes with no horizontal overflow and no browser warnings/errors. Physical touch, phone keyboard behavior and gameplay remain unverified; the later Markdown check below verifies a live provider reply.

The Chat / Mods / Config workspace is installed in `~/Applications/Vector.app` and served by the existing private [Vector](https://josiahs-mac-mini.tail3242b3.ts.net/kerbal/) route through loopback port 8908. Native build 17 uses one theme-matched 60-point header around the tab picker and Play button, with blank header space available for window dragging. Installation, launch, signature verification, tab clicks and both themes were checked; existing profile records and saved AI configuration were preserved.

The separate integrated private beta is [Vector beta](https://josiahs-mac-mini.tail3242b3.ts.net/kerbal-next/), through loopback port 8912. Use the same owner’s Tailscale account; the serving Mac and relevant manager process must remain running. HTTPS assets and authenticated bootstrap were verified on this Mac, not on a physical remote device. The static `/kerbal-prototype/` remains a separate sample-data preview.

Markdown verification: 29 Node checks (22 workspace plus seven formatting/integration checks) and 54 Python tests pass. Build 12 is installed and signature-verified. A real OpenRouter reply rendered bold, italics, strikethrough, a heading, list, quote, table, code and a link in the native app, inspected in both themes. A 390px isolated browser sample using the same renderer and styles contains wide code in its own scroller without page overflow. Production and beta Markdown assets match source. No mod/setup operation was submitted.

## Open-source preparation

The source is kept in the private `kerbal-manager` repository. License choice, public repository, and distribution signing remain decisions for the owner. No license grant or public publication is implied yet. See `THIRD_PARTY.md` for upstream attribution.

The Vector rename preserves the existing application bundle identifier, Python module, private routes and `KerbalManager` data directory so profiles, history and saved credentials continue to use the same state.
