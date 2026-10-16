# Kerbal Manager — working mod manager

## Scope

Turn the existing monochrome interface into a working, local-first KSP 1 mod manager. The user explicitly deferred AI integration. Preserve the agreed desktop interface with one light/dark theme. Keep the original static prototype intact. Prepare open-source source code locally; no public repository, release, or signing identity is configured by this task.

## Architecture

- Dependency-free Python 3 core and HTTP application. SQLite stores profiles, pending requests, reviewed plans, jobs, snapshots, and audit history.
- Reuse the installed official CKAN executable for dependency resolution, verified downloads, install rules, and removals. Never implement an alternative package resolver or extract arbitrary mod archives ourselves.
- Read the actual CKAN repository cache for catalog metadata, with manual refresh and visible source/freshness. The live catalog replaces all sample mod/version data.
- Native macOS AppKit/WebKit window hosts the same frontend. A project-local build/run script creates an app bundle and launches it. Browser access remains available through private Tailscale Serve.
- An MCP stdio adapter can expose the same non-AI core without coupling it to a model provider. The manual manager is the first verification priority.

## Profiles and preservation

Detect the existing Steam installation read-only; it is currently running and contains unmanaged mods. Default mutable profiles are independent directories owned by Kerbal Manager. Creating a clean profile preserves stock content and game binaries, excluding old logs, caches, saves, and unmanaged mods; cloning copies mods/configurations, with saves an explicit option. macOS APFS copy-on-write clones save disk space without sharing writable inodes. Fallback copying must check free space. Retain at least 5 GiB headroom; never delete user caches or data automatically.

Refuse writes to non-managed installations, active/running profile directories, escaping symlinks in mod data, or a busy profile. User-selected paths are validated and never interpolated into a shell. Do not stop or restart the running KSP process. Launch uses the selected profile's actual executable with its correct working directory.

## Install and removal flow

Browse/search/filter the real catalog; inspect versions, dependencies, licensing metadata, and source links. Queue versioned install/removal requests. CKAN's interactive resolver is run with negative confirmation to obtain its complete proposed changes; no downloads/installs happen while generating the plan. Preserve its output and dependency choices. Ambiguous provider choices or unsupported output fail closed with a readable explanation.

Applying requires an explicit reviewed plan tied to a profile state and catalog fingerprint. Use pinned package identifiers/versions, never arbitrary command options. Create a recovery point before applying. Serialize jobs. Capture real progress and command outcomes. Verify the resulting registry and files; on failure restore the profile's pre-operation mod/config state and retain failure evidence. No silent optional recommendations. Mixed install/removal requests may be separated into explicitly reviewed operations in the first release.

## Recovery and diagnostics

Recovery points preserve mod data, CKAN registry, and relevant configuration without changing saves unexpectedly. Restores preserve a recovery point of the state being replaced. Diagnostics distinguish CKAN-managed modules from unmanaged files; report missing tracked files, multiple ModuleManager DLLs, obvious dependency gaps, symlink escapes, running status, and bounded actual startup log error evidence. Do not automatically delete suspected conflicts or claim that an error signature proves root cause. No simulated diagnoses remain.

## Local access

Bind HTTP to loopback. Validate Host and same-origin mutation requests, use a CSRF token, and restrict private Serve control access to the host owner's Tailscale identity. Never expose the working manager through Funnel. Preserve the existing private prototype under its own route before switching `/kerbal` to the verified app. Serve only frontend assets and intended API endpoints; never expose profiles, saves, logs, SQLite, or source files as static downloads.

## Acceptance

1. Real catalog and real installed/unmanaged inventory load in the browser.
2. A clean managed profile is created with actual game binaries and independent mod files while the original installation remains unchanged.
3. A small real mod is resolved, reviewed, downloaded, installed, verified, removed, and restored in that managed profile.
4. Unit/integration tests cover path boundaries, stale plans, negative-confirmation planning, recovery independence, dependency/cascade handling, and HTTP origin/identity enforcement.
5. Desktop app builds and opens the real interface. Browser and private Serve paths are checked, with light/dark and mobile usability retained.
6. Document platform limitations and distinguish filesystem/registry verification from an actual in-game boot test, which cannot disrupt the currently running game.
