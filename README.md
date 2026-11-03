# Vector

Build 35 separates editable prompt files, bounded context, a shared tool registry and the provider-independent runner. Chat shows real activity stages, elapsed time and a durable recent-step trail; runs finish naturally without default round/call/time caps and condense older tool rounds while retaining verified mod cards. External MCP clients use the same registered controls, with idempotent proposals that require approval in Vector. See [the harness](docs/agent-harness.md) and [MCP setup](docs/mcp.md). The installed build and notarized `0.1.0-alpha.2` installer are build 35; the earlier alpha.1 artifact is preserved.


Build 34 adds a relocatable, Developer ID signed Apple Silicon installer with pinned Python and CKAN runtimes. See [installer build and verification](docs/macos-installer.md). Apple accepted and the stapled DMG and packaged app pass Gatekeeper as of November 3, 2026. Windows packaging and filesystem/launch qualification are not implemented.

A local KSP 1 workspace with a monochrome desktop interface, independent game profiles, reviewed CKAN change plans, recovery points, and actual file/log diagnostics. The profile sidebar and Chat / Mods / Config workspace share the real manager engine. Optional multi-provider AI chat uses that same catalog and CKAN executor, with profile-scoped permission modes.

Vector is intended to grow into a modern KSP superapp. Josiah chose the name for its flight meaning and connection to the KSP Vector engine. A header matching the main panel groups the native window-control area, rocket, Vector name and sidebar toggle. Its lower-right curve joins the main panel like the selected-profile connection. The native control strip matches the 60-point tab header. Its 28-point app controls have 16 points above and below; AppKit’s traffic-light buttons share the same vertical center with a 16-point left inset. Collapsing hides the entire sidebar while retaining the header controls. Hidden sidebar controls leave the keyboard focus order; collapse state is remembered locally, and narrow browser windows retain the full overlay sidebar.

This is a working macOS alpha, not a public release. The release installer bundles the official CKAN command-line client and Python. Development builds can discover an installed CKAN client. KSP, models, user profiles and credentials are not included.

## November 2 release preparation

Build 31 adds install-stage feedback (dependency checks, recovery, CKAN byte progress, verification), compact bounded CKAN output, additional API providers, explicit archive/permanent deletion, and absolute native traffic-light positioning. CKAN’s percentage covers its own byte work; it is not a fabricated percentage for the whole operation. Stages without a measurable total use an indeterminate bar. No dependency checks, recovery steps or shared archive caching were removed.

Archived profiles retain real files. Settings distinguishes Restore from permanent deletion of Vector-owned profile files, saves, chat history and recovery points; external installations can only be forgotten. Deletion uses a durable, profile-bound request and filesystem identities, supports interrupted retries, and preserves other profiles, game bases and shared mod archives.

Build 32 adds a separate **Grok subscription** connection in Settings → AI connection. Install the official Grok Build 1.0.41 client on the serving Mac, select Grok subscription, choose Connect Grok and complete xAI's browser authorization on that same Mac. Then save the connection. Vector isolates the client's session from your normal Grok configuration, never reads or exports its token files, and retains its own typed tools, validation and permissions. Cancel/Disconnect are available in Settings. The local client handles token refresh; account eligibility and usage limits remain xAI's. New client versions fail closed until qualified. Build 33 verified owner browser authorization, cached-session reuse, a live Grok 4.6 reply, and a read-only catalog search rendering a Scatterer card in Chat. No install/action/queue changes occurred. Access-token expiry/refresh, remote revocation and provider-side usage metering remain unverified; offline tests do not establish them.

See [first-release readiness and subscription integration](docs/release-readiness.md). ChatGPT subscription sign-in remains unfinished. The repository remains private and no public release has been published.

## Current increment — October 31, 2026

Build 27 places Settings inside the main workspace, retaining the existing profile sidebar, selection, collapse preference and top navigation. General, AI connection and Game versions use an in-workspace section picker. Back restores the mounted profile content; selecting a profile or Chat/Mods/Config exits Settings. The native Settings menu and ⌘, now show this same view without opening a separate window. This supersedes the build25 separate-window design below.

Build 26 fixes recovery preflight for CKAN install descriptors that omit `install_to`: CKAN defaults these to `GameData`, including ModuleManager 4.2.3. Explicit null/empty targets, GameRoot writes and unsafe renames still fail preflight. A real installed CKAN preview resolved TweakScale v2.4.8.9 with ModuleManager, KSP Recall and TweakScale Redistributable in a disposable profile; confirmation was answered No and nothing was installed.

Build 25 moves Settings out of the overlay into a dedicated full-page view with General, AI connection and Game versions navigation. The macOS app opens a separate reusable Settings window from the sidebar or ⌘,; the browser keeps the profile workspace mounted behind its own Settings page and restores it on return. Text editing and profile context actions remain available while the native webview’s Reload context command is removed. Windows is not currently supported: packaging is Cocoa/WebKit, and the backend still relies on POSIX locks/process checks.

Build 24 adds **Settings → Installed game versions**, showing cached version file sizes and profile references, with explicit deletion confirmation. Deletion removes only Vector-owned cached bases under the shared operation lock. Independent profiles, saves, recovery points and external Steam/source games are preserved. Incomplete caches remain visible after interrupted deletion; durable ownership and filesystem identity let a later cleanup finish safely. Retries reuse a durable deletion identifier, so a lost response cannot delete a subsequently recreated cache. Listed file size is not promised reclaimable disk space because APFS files can share storage.

Mod archives already use CKAN’s global download cache across profiles. A real CKAN 1.36.4 fixture installed the same package into two independent profiles: the loopback archive server received **one total download**, and the cache retained one archive. The second installation used the cache, and changing a file in profile one left profile two intact. Different mod releases still require their corresponding archives; an evicted or corrupt archive may need downloading again. No user game or global CKAN configuration was changed for the test.

Build 23 adds a Chat composer permission picker: **Ask for approval** (default), **Approve for me** (validated new additions), and **Full profile access** (validated installs/removals). Requests resolve through CKAN automatically. A compact persistent card asks Allow once / Decline when needed; authority comes from the host policy, never model text. Ordinary Mods installs take one click, including required dependencies; removals or existing-mod changes ask beside the mod. The top Review changes button is removed. Prior queued requests remain preserved and can be explicitly cleared in Settings. Request identifiers prevent duplicate submission, approvals are claimed atomically, and revoked grants cannot be revived by regranting them. Saves, credentials and unrelated files remain outside Chat authority.

Build 22 adds equal-height borderless horizontal mod cards with square, uncropped thumbnails, short summaries, and theme-aware Add button hover/focus states. The whole Mods workspace scrolls at the window edge while its heading, search and filters stay pinned on opaque backgrounds. CurseForge-style category checkboxes, Show all, active-filter counts and Clear all use CKAN tags and descriptions; these are inferred categories, not imported CurseForge classifications. Compatibility remains one profile-version toggle, with no separate version search picker. The view picker shares the compact Mods title row. Twenty-eight verified CurseForge project main images are preferred as covers; other publisher art remains where no exact match has been verified. See the [image provenance and coverage](media/README.md).

Build 20 adds durable profile conversations and assistant runs, public tool activity, Stop, safe request replay and reload/reconnect recovery. Conversations live in the private local SQLite store; drafts remain in that browser's local storage. The model receives at most 16 recent messages, each capped at 4000 characters, and bounded live profile tools. The UI displays the latest 200 messages while retaining earlier history locally. Automatic summaries/retrieval of older discussion are not implemented yet. A stopped provider request may take up to its existing network timeout to return; its later tool calls are not dispatched. Completed effects remain visible.

Browse uses responsive, reusable horizontal cards with credited publisher imagery and a fallback when artwork is absent or unavailable. Search and filters stay stationary while the outer workspace scrolls. Narrow windows use a Filters popover. The Installed/Browse picker fits its two buttons, the search hint is removed, and custom in-app dropdowns replace native select popups throughout forms. Segmented pickers and custom dropdown options share the top navigation’s 360 ms sliding highlight. Installed/Browse retains its visible highlight through page redraws; resize and reduced-motion behavior place it directly when appropriate. Compatibility uses a toggle switch. Appearance is only in Settings; the sidebar no longer shows a mode button or “Local manager.” Installed inventory retains compact rows and inline details.

New recovery points explicitly cover GameData, CKAN, settings.cfg, PartDatabase.cfg, Ships, Missions, Tutorial and Scenarios. Legacy points keep their original four-root restore behavior; they do not remove newer, uncovered directories. Unsupported GameRoot/unknown targets, unsafe destination renames and paths outside coverage are refused before execution. Apply reserves space for both the snapshot and staged restoration plus working space and the 5 GiB headroom. Saves remain independent and are preserved by mod recovery; this is not a save-backup system or a crash-atomic filesystem transaction.

Verification through build 24: 125 Python tests and 66 Node checks pass. An independent review identified long-resolution liveness, reload completion and cross-server cancellation-status bugs; each was reproduced and fixed with regressions. Disposable rendered fixtures verified pending approval across reload, Allow once, Decline, automatic Full changes, profile isolation, keyboard mode selection and one-click Mods installation. Strict bundle signing, private-route parity and preservation of stored records/settings are deployment checks. This increment uses fixture CKAN/provider adapters; no real model request, user game mutation or KSP launch was submitted. Physical-device and screen-reader behavior remain unverified.

Next harness work: structured mod references in Chat should hydrate this same card renderer using validated CKAN identifiers/releases. Context work should add sourced summaries/retrieval and editable confirmed preferences, keeping current installation state authoritative through tools. Save/ship management is a post-MVP feature: inspect profile saves/craft, copy selected items between profiles, handle name conflicts and compatibility, and protect originals. It is not part of the current implementation.

## Run

Requirements: macOS 14 or newer on Apple Silicon, Python 3.10+, Xcode Command Line Tools, an installed official CKAN client, and ownership of KSP 1. No Python or JavaScript packages are required. Missing Steam versions use the official Steam client for sign-in and installation. Vector does not request Steam passwords or import Steam sessions.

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
3. For a missing version, Vector opens a handoff with links to Steam’s own version and installation controls. Steam handles sign-in and download; Vector watches for that exact version and continues when Steam reports it fully installed. Steam passwords/codes are never accepted by Vector. This currently requires Steam’s installation controls; a fully delegated one-click download authorization is not implemented. Trying another version creates a separate clean profile and retains the original mods/saves. Duplicate profile remains available for copying an existing setup.
4. In **Mods**, switch between **Installed** and **Browse** to search your setup or the real cached CKAN catalog. Search/filter, inspect releases and publisher galleries, then click Install. Required dependencies are resolved and installed automatically; exceptional changes and removals ask inline. Each profile retains its own actions. Rename, reorder and duplicate from the sidebar. Removing a profile retains its files and records; restore it from Settings.
5. CKAN resolves the exact package set before applying. Dependency/conflict failures remain visible beside the mod; unsupported provider choices stop rather than guessing.
6. The engine saves a recovery point, pins versions, verifies CKAN's confirmation again, applies changes and checks the registry/files. Failure/cancellation triggers recovery. Reload observes the same operation without replaying it.
7. **Configuration → Recovery points** restores mods/configuration, preserves current saves and clears that profile's pending requests. The current setup is preserved in another point first. Diagnostics reads real files and bounded startup evidence. Play launches on the serving Mac, after confirmation; process start is not gameplay verification.
8. Optional AI can search, inspect, navigate, diagnose and propose changes. The host resolves and applies those requests according to the composer permission setting, or asks Allow once. The model has no direct Apply, restore, launch, shell or arbitrary-file tool.

Inside Mods, Browse and Installed rows expand details inline, one at a time. Click the same row or press Escape to collapse; Overview, Dependencies, Versions, publisher galleries and install/removal actions remain available. Height changes animate with reduced-motion support, without a mod-details overlay or a separate detail scroller. Installed row controls retain three columns at narrow widths.

**Chat** is the default tab and uses the full workspace for conversation, thinking status and review cards. **Mods** groups Installed and Browse, retaining inline details and search. **Config** contains game-version/setup, diagnostics, recovery and catalog controls. AI connection belongs to app Settings and applies to every profile. Play is available from every tab. Conversations persist locally per profile; drafts persist in that browser. Each profile retains its last Mods view during the session.

AI replies render Markdown: bold, italics, strikethrough, headings, nested lists, checklists, quotes, tables, links, and inline/fenced code. User messages stay literal. Model-provided HTML is escaped; only HTTP, HTTPS and email links can open, and images become links rather than loading remote content automatically. The renderer runs locally without new dependencies. Code blocks and wide tables scroll within the message.

Chat approval cards stay in the originating conversation. Manual Mods actions stay beside their mod; no separate Resolve/Apply workflow is required. The three-dot thinking indicator appears only in the requesting profile and clears on success or failure; reduced-motion preferences disable its movement.

Profiles and state live under `~/Library/Application Support/KerbalManager/`. APFS copies use independent copy-on-write files, never writable hard links. Copies on other filesystems require enough space for full contents. Operations reserve 5 GiB of free headroom. The app never deletes caches or user files to make room automatically.

Storage audit on October 31: summing profile/base/recovery directories reported roughly 51 GB, but clone-aware macOS attributes estimated **12.2 GB decimal**: about 12 GB in shared clone families and 220 MB in private allocations. Two cached game versions account for most of it. This estimate groups clone IDs and is not exact reclaimable space; divergent extents and filesystem metadata limit precision. No profile, recovery point or cache was deleted. APFS sharing avoids storing each unchanged profile as a full separate game, while modified files and recovery history still add storage.

The catalog comes from CKAN's existing `KSP-default` cache. Refresh invokes CKAN's official updater in the selected managed profile. Release compatibility is upstream metadata; CKAN performs the actual dependency resolution. Ambiguous provider choices or unrecognized confirmation output stop for review rather than guessing.

## Automatic game setup

Choose a game version in Config. Existing validated files are reused automatically. Missing versions are handled by the Steam client, then imported automatically into Vector. Steam’s own UI handles the account, version branch and installation. A prepared base can serve further independent profiles without another Steam installation.

The initial catalog records 21 macOS Steam branches/manifests checked on October 31, 2026 (`media/game-versions.json`). Actual imported game versions are checked before publishing a base/profile. Imported local sources retain installed DLC. Availability and compatibility of every historical version are not guaranteed. GOG/Epic sources can be detected locally; their authenticated download providers are not implemented.

Vector has no Steam password form, does not extract Steam cookies/tokens, and rejects credential-bearing requests. A temporary native credential flow was superseded before real sign-in and is absent from the installed final build. Browser OpenID supplies identity rather than a content-download session; no browser-only automatic-download authorization is claimed. The previously approved DepotDownloader helper remains installed separately, but the current app does not execute it or use its saved sessions.

Profile setup is serialized and cancellable. Cancelling the Steam handoff stops Vector waiting; a Steam-owned download continues under Steam’s control. Each UI setup request carries an idempotency identifier: replaying it returns the original operation/result, while reuse for different parameters is rejected. Prepared version bases are reused. Existing profiles/source games are preserved. Independent APFS clones are preferred; copying enforces free-space headroom.

Current verification (October 31, 2026): 72 Python tests and 34 Node checks pass. Build 19 retains real local KSP 1.12.5 setup and the earlier Steam-client KSP 1.11.2 download/import. Readme/executable hashes match each base with distinct inodes; owned DLC is retained. Native first-party handoff and credential rejection are checked without another game download. Gameplay and the remaining catalog versions remain unverified.

## Private browser access

The server binds only to `127.0.0.1`. Host validation, same-origin mutation checks, a session CSRF token, and the host owner's Tailscale identity protect the private control surface. Do not expose it through Funnel or a generic public reverse proxy. The intended mount is `/kerbal/`, including the trailing slash.

Example on a Mac already configured with Tailscale:

```sh
tailscale serve --bg --https=443 --set-path=/kerbal http://127.0.0.1:8908
```

The receiving device must use the same owner's authorized Tailscale identity. The serving Mac must be awake, connected, and running the manager. Other tailnet identities are denied. Native access uses loopback and needs no Tailscale account.

## Mod imagery and app icon

Discover now opens a curated **Popular 100** collection. The selector also exposes the complete CKAN catalog. Texture resolutions and related package variants share project pages, while actions still use exact CKAN identifiers and releases.

The collection has 141 reviewed publisher image assets across 65 projects, with original colors, galleries, visible credits, source links, and local caching. The remaining 35 projects have clearly labeled metadata cards rather than invented screenshots. Media is not tied to the selected release. The browser never contacts external image hosts directly. See [the media ledger](media/README.md) for coverage and provenance; `python3 script/cache_media.py` optionally prefetches everything for offline browsing.

The sidebar and browser icon use the unboxed rocket-arrow mark in `web/icon.svg`. The native bundle uses the same design on a monochrome rounded tile at standard macOS sizes. Its generated source and prompt remain in `native/Assets/`; the in-app SVG is a clean reconstruction of that direction.

## AI connection

The server supports OpenAI and OpenRouter (Responses), Anthropic (native Messages), and Google Gemini, xAI/Grok, DeepSeek, Mistral, Groq, Together AI, Fireworks AI and Cerebras (Chat Completions). Custom OpenAI-compatible endpoints also support hosted services and local servers such as Ollama/LM Studio. Choose an exact model ID with text/tool-calling support; provider access and model compatibility vary. All adapters use the same bounded host tool loop and profile permission checks. No SDK or new dependency was added.

Open **Settings → AI connection → Set up**. Select a provider, enter its model ID and API key, then **Save connection**. Keys and model settings are retained separately for each provider. A blank field retains that provider’s saved key; a custom endpoint change requires a new key. Custom connections take an API base URL: HTTPS is required except for loopback HTTP, where the key can be omitted. Redirects are rejected to prevent credential forwarding. Removing saved connections clears all saved keys. Reopen this dialog to replace or remove a saved key. Saving verifies the settings locally, not provider access; send a chat message to try it.

The backend writes `assistant.env` atomically with owner-only permissions under its private manager home, outside the project. It refuses symlink/hard-link targets and never returns a saved key in API responses or browser fields. No key enters browser storage or source control. Saved settings take precedence over an inherited `OPENAI_API_KEY` or `OPENROUTER_API_KEY`; `ASSISTANT_PROVIDER`, `OPENAI_MODEL` and `OPENROUTER_MODEL` support environment configuration. Removing saved settings can reveal an existing server environment configuration again. Provider URLs are fixed, not user-supplied. An unconfigured assistant is labeled as such and does not simulate replies. Live provider verification remains pending until the owner supplies a usable key.

Only the selected profile's name/version, your conversation and bounded mod/check summaries are sent to the selected provider automatically. Paths, saves, raw startup logs and diagnostic evidence stay on this Mac. Conversations are stored locally per profile; drafts persist in that browser across refresh. Chat is always available as the primary tab. Removing a profile is reversible and does not reclaim its disk space.

## MCP foundation

The [agent capability and validation sketch](docs/agent-harness-capabilities.md) inventories current tools, proposed workflows, CKAN coverage limits and validation stages. It is a discussion draft, not an implemented expansion of agent permissions.

The MCP stdio adapter exposes the shared `vector_*` controls and legacy `ksp_*` readers over the running local manager. No Vector model connection or key is needed. External mod proposals are validated by the same coordinator and always require approval in Vector. See [the MCP guide](docs/mcp.md).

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

- The signed release installer targets macOS 14+ on Apple Silicon. Apple notarization and ticket/Gatekeeper checks pass; a quarantined download test on another Mac remains pending. Intel Mac and Windows installers are not produced.
- In-place upgrades, automatic unmanaged-mod adoption, save backups, provider-choice dialogs, modpack import/export, and recovery-point deletion are not implemented. To change a managed mod's version, review removal and then install the desired release.
- Recovery points cover mods and configuration, not saves. An interrupted operation with a recovery point blocks further mutations until restored. A machine failure during the final directory swap may require manual recovery; this is not a crash-atomic filesystem transaction.
- Checking version bounds is for display/filtering. Package solving, conflict checks, checksums, and extraction belong to CKAN.
- Live AI access requires a saved key or server environment configuration; provider-free tool-loop tests are not live API verification. No telemetry, public release, or automatic game repair is connected. Mod imagery comes from credited publishers; the app icon is generated artwork.

## Integrated workspace verification

The new shell is tested against actual catalog/inventory and an existing TweakScale request, which resolved to ModuleManager, KSP Recall and TweakScale Redistributable without applying. Disposable fixture profiles exercise named drafts, detected version selection, copying, queue/dependency review, actual fixture-file installation, injected failure rollback, recovery, rename/order and reversible removal. The existing game installation and pending real request are retained.

The backend retains its 54-test baseline; all 22 UI regression tests pass. Coverage adds profile lifecycle/version-drift checks, stale queue-update rejection, cross-profile async responses, release-selection races, persisted review/results, game-exit refresh and assistant tool/privacy bounds. Desktop and 390×844 layouts were checked in light/dark modes with no horizontal overflow and no browser warnings/errors. Physical touch, phone keyboard behavior and gameplay remain unverified; the later Markdown check below verifies a live provider reply.

The Chat / Mods / Config workspace is installed in `~/Applications/Vector.app` and served by the existing private [Vector](https://josiahs-mac-mini.tail3242b3.ts.net/kerbal/) route through loopback port 8908. Native build 27 uses one theme-matched 60-point header around the tab picker and Play button, with blank header space available for window dragging. Installation, launch, signature verification, tab clicks and both themes were checked; existing profile records and saved AI configuration were preserved.

The separate integrated private beta is [Vector beta](https://josiahs-mac-mini.tail3242b3.ts.net/kerbal-next/), through loopback port 8912. Use the same owner’s Tailscale account; the serving Mac and relevant manager process must remain running. HTTPS assets and authenticated bootstrap were verified on this Mac, not on a physical remote device. The static `/kerbal-prototype/` remains a separate sample-data preview.

Markdown verification: 29 Node checks (22 workspace plus seven formatting/integration checks) and 54 Python tests pass. Build 12 is installed and signature-verified. A real OpenRouter reply rendered bold, italics, strikethrough, a heading, list, quote, table, code and a link in the native app, inspected in both themes. A 390px isolated browser sample using the same renderer and styles contains wide code in its own scroller without page overflow. Production and beta Markdown assets match source. No mod/setup operation was submitted.

## Open-source preparation

The source is kept in the private `kerbal-manager` repository. License choice and public publication remain decisions for the owner. The local release installer uses Developer ID signing and completed Apple notarization on November 3, 2026. No license grant or public publication is implied yet. See `THIRD_PARTY.md` for upstream attribution.

The Vector rename preserves the existing application bundle identifier, Python module, private routes and `KerbalManager` data directory so profiles, history and saved credentials continue to use the same state.
