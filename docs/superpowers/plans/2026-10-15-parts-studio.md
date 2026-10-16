# Parts Studio Implementation Plan

Status: deferred at Josiah’s request on October 15, 2026. Unfinished work is preserved on `parts-studio` at `b31d116`; this plan is not active.
> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build an integrated editor that opens, renders, creates, modifies, and safely saves real KSP craft using stock and installed mod parts.

**Architecture:** The Python service owns loss-preserving craft documents, profile-bound part/model indexes, drafts, commands, and saves. A locally bundled Three.js module renders and edits those drafts in the existing WebKit interface. Existing mod operations, authorization, and profile isolation remain authoritative.

**Tech Stack:** Python standard library; existing AppKit/WebKit shell; plain JavaScript modules; approved Three.js r180 (`0af9729d0c143a86a1d725d6e2c3ad83301f3f34`) with matching controls and MIT notice. No package-manager workflow is introduced.

**Spec:** `docs/superpowers/specs/2026-10-15-parts-studio-design.md`

## Global Constraints

- The interface retains the current monochrome light/dark theme. The existing profile selector determines which parts and ships are available. AI integration remains deferred.
- Original, non-managed installations remain read-only. Autosave writes app-owned drafts, never source craft files.
- A no-op import/export must reproduce the exact original bytes. Preserve unknown craft content instead of reducing it to editor-owned fields.
- Never run ModuleManager patches or arbitrary DLLs in the manager. Never stop the user's game automatically.
- No CDN requests, automatic updates, package-manager switch, or new Node build toolchain. Keep the Python backend standard-library-only.
- No game assets are committed or bundled. Generated mesh/texture caches belong in the private application-data directory, outside the signed bundle.
- Respect the user's existing request to skip browser testing; native UI QA remains the primary visual evidence unless that preference changes.
- Check free space before builds and retain the existing 5 GiB headroom policy. Do not delete unrelated caches or user files.

## Review Focus

1. A mod's unknown nodes and repeated keys must survive transform/resource edits and saving (Task 1).
2. A stale tab, profile switch, changed source craft, or changed mod index must never publish into the wrong profile or overwrite newer work (Tasks 3 and 6).
3. Mirrored/scaled parts and older MU versions must render with the same coordinate convention used for attachment calculations (Tasks 2, 4, and 5).
4. An unreadable/procedural/missing part must remain in an imported craft without being silently discarded or converted to a generic editable part (Tasks 1, 2, and 5).
5. A save failure, concurrent destination creation, symlink escape, running game, or active mod job must preserve original files and draft revisions (Task 3).

## File map

| File | Responsibility |
| --- | --- |
| `kerbal/studio/config.py` | Ordered ConfigNode reader, source spans, bounded parsing, preserving edits |
| `kerbal/studio/craft.py` | Craft instances, graph validation, metadata/transforms/settings, graph commands |
| `kerbal/studio/parts.py` | Profile GameData index, localization, model references, nodes, provenance and fidelity |
| `kerbal/studio/models.py` | Bounded MU decoding and renderer-neutral mesh/scene assets |
| `kerbal/studio/textures.py` | DDS/raster inspection, bounded texture conversion and private cache |
| `kerbal/studio/service.py` | Profile-bound drafts, revisions, undo/redo, indexed file access and atomic saves |
| `web/studio.js` | Workspace lifecycle, controls, command requests, selection, inspector and dialogs |
| `web/studio-view.js` | Three.js scene, camera, picking, transforms, attachment visualization and disposal |
| `web/studio.css` | Studio layout and responsive/light/dark behavior |
| `web/vendor/three/` | Pinned upstream modules, license and checksum manifest |
| `script/verify_studio.py` | Read-only local craft/model coverage and optional manager-owned save/export checks |
| `tests/test_studio_*.py` | Synthetic public-safe fixtures and filesystem/API behavior |
| `tests/studio_math.test.mjs` | Actual coordinate/attachment math with hand-derived expected values |

## Task 1: Preserve and edit craft documents

**Files:** Create `kerbal/studio/__init__.py`, `config.py`, `craft.py`, `tests/test_studio_craft.py`.

**Interfaces:**
- `ConfigDocument.parse(data: bytes) -> ConfigDocument`; `to_bytes() -> bytes`; ordered `Node`/`Value` entries with source spans; `Node.get(name, default=None)`, `values(name)`, `children(name)`.
- `CraftDocument(data: bytes)`; `summary() -> dict`; `validate() -> list[str]`; `apply(command: dict, parts: dict) -> bytes` returns validated new bytes without mutating its input.
- Summary fields: `name`, `description`, `facility`, `instances`, `issues`, `preservationOnly`; each instance has `id`, `part`, `position`, `rotation`, `mirror`, `parent`, `children`, `stage`, `resources`, `modules`.

- [ ] Write preservation tests using a handwritten craft with BOM/CRLF, comments, repeated links, nested unknown mod nodes, and two parts. Assert exact no-op bytes; renaming changes only the ship value; position/resource/stage edits preserve the unknown bytes; malformed braces, duplicate IDs, cycles, dangling references, NaN, excessive depth, and oversized input fail clearly. Limit craft input to 16 MiB, 10,000 parts, and nesting depth 128.
- [ ] Run `python3 -m unittest discover -s tests -p 'test_studio_craft.py' -v`; confirm the feature is missing before implementation.
- [ ] Implement ordered parsing and span-based edit serialization, then graph extraction/validation. Unsupported relationship-bearing fields produce preservation-only issues; they do not prevent exact export. Keep unknown scalar settings opaque rather than inventing semantics.
- [ ] Implement `rename`, `transform`, `stage`, `resource`, and explicitly supported `setting` commands; reject commands that alter unknown modules or unsupported graph state. Reparse and validate every result.
- [ ] Run the new tests and full existing suite. Commit only Task 1 files after they pass.

## Task 2: Index installed parts and their assets

**Files:** Create `parts.py`, `tests/test_studio_parts.py`.

**Interfaces:**
- `PartIndex(root: Path, ownership: dict)`; `scan() -> dict`; `parts: dict[str, dict]`; `signature: str`; `asset(asset_id: str) -> Path`.
- Part data: `id`, `title`, `description`, `category`, `source`, `sourceMod`, `mass`, `cost`, `models`, `nodes`, `resources`, `modules`, `variants`, `placementAllowed`, `fidelity`, `issues`.
- Model references contain only opaque asset IDs plus local transform/scale. Nodes carry name, local position/direction, size and stack/surface type. No frontend-supplied path is trusted.

- [ ] Write fixtures for legacy `mesh`, multiple MODEL references, localization, rescaleFactor, duplicate part names, absent/effective-cache provenance, missing assets, a custom procedural module, an escaping symlink, and a file that changes after indexing. Check exact transformed node coordinates and explicit placement/fidelity outcomes.
- [ ] Run the new test file and observe missing functionality.
- [ ] Implement bounded, profile-contained scanning using Task 1 parsing. Raw definitions remain labeled raw; unverified ModuleManager caches are never promoted to authoritative definitions. Include every referenced configuration/model/texture in freshness checks. Limit config files to 16 MiB and indexed parts to 30,000; report individual malformed files without aborting the full useful index.
- [ ] Derive CKAN source attribution from existing installed-file ownership when available. Unknown ownership keeps its GameData folder label. Static placement uses an explicit supported module/definition policy; dynamic definitions remain inspectable with reasons.
- [ ] Run part-index and full-suite tests. Commit the independently usable part index.

## Task 3: Drafts, revisions, secure export and safe saving

**Files:** Create `service.py`, `tests/test_studio_service.py`; modify `engine.py`, `server.py`; extend HTTP tests.

**Interfaces:**
- `StudioService(engine)`; `catalog(profile_id) -> dict`; `ships(profile_id) -> dict`; `open(profile_id, ship_id) -> dict`; `new(profile_id, facility) -> dict`; `draft(profile_id, draft_id) -> dict`.
- `command(profile_id, draft_id, revision, command) -> dict`; `export(profile_id, draft_id, revision) -> bytes`; `save(profile_id, draft_id, revision, destination_id, filename, overwrite_digest=None) -> dict`.
- Draft response: `id`, `profile`, `revision`, `source`, `sourceDigest`, `indexSignature`, `craft`, `canSave`, `issues`; immutable prior bytes support `undo`/`redo`. Retain at most 50 undo states per draft and use atomic draft persistence.
- GET routes under `/api/studio/`: `parts`, `ships`, `draft`, `model`, `texture`, `export`; POST routes: `open`, `new`, `command`, `save`. Every request carries the bound profile and opaque IDs; export stays a download.

- [ ] Write real temporary-directory tests for draft persistence/reopen, undo/redo, unchanged export, source conflict, changed parts, cross-profile draft IDs, revision mismatch, traversal/absolute names, symlinked ship/save folders, a concurrently created destination, and a failed write before publication. Assert original bytes remain intact.
- [ ] Write tests for unmanaged profile export-but-no-save, a running managed game, active job, recovery-blocked profile, operation-lock contention, and correct VAB/SPH/save destinations. Mock only process detection where necessary; filesystem and write behavior remain real.
- [ ] Run both new test groups and confirm missing behavior.
- [ ] Implement indexed ship/destination discovery and private app-data drafts. Ship listings include distributed examples, per-save VAB/SPH ships, and drafts; no arbitrary uploaded paths. Save acquires `engine.job_lock` nonblocking and `operation_lock(engine.home)`, reruns `engine.writable`, validates freshness under those locks, and uses no-clobber publication for new destinations or digest-checked atomic overwrite with a preserved prior revision.
- [ ] Add the bounded API through existing owner/CSRF checks. Keep normal request limits; commands are small, while craft bytes stay server-side. New draft is empty until a root is added. Add authorization, wrong-profile asset and malformed-command HTTP tests under both `/` and `/kerbal/`.
- [ ] Run full suite and commit the service/API. Do not modify real profile ships while testing this task.

## Task 4: Decode real models and textures

**Files:** Create `models.py`, `textures.py`, `tests/test_studio_models.py`, `tests/test_studio_textures.py`, `script/verify_studio.py`.

**Interfaces:**
- `decode_mu(data: bytes) -> dict` returns version, hierarchical nodes/transforms, meshes, materials, textures, and explicit warnings; vertices/normals/indices use typed binary payloads encoded for transport.
- `model_scene(index: PartIndex, part_id: str) -> dict` resolves the part's local model transforms and asset IDs without filesystem paths.
- `texture_image(data: bytes) -> tuple[bytes, str]` provides bounded PNG/RGBA output for DDS fallback; unsupported encodings report a readable issue. Geometry and texture caches use input-content/version hashes.

- [ ] Write synthetic MU fixtures with a hand-positioned asymmetric triangle and nested transform, plus one format-specific fixture for each observed version 0–5. Assert index order, material association, transforms and winding independently. Test corrupt lengths, truncated strings, huge counts, invalid versions and recursion/vertex limits. Use max 64 MiB MU input and two million vertices per request; skip unsupported payloads only when their length is known safely.
- [ ] Write tiny DDS fixtures for the formats found during read-only inventory, including DXT1/DXT5 and supported uncompressed RGBA; assert literal pixel output for transparency and edge blocks. Test dimensions/payload bounds (8,192 per side, 16 million decoded pixels) and truncated input. Verify raster signatures before serving.
- [ ] Run new tests and verify they fail before adding the decoders.
- [ ] Implement independently written bounded decoders; do not vendor GPL importer code. Convert Unity/KSP coordinates at one documented scene boundary with matching attachment math. Static hierarchy is preserved; unsupported shader/animation/procedural behavior is reported rather than faked.
- [ ] Add the read-only coverage command: enumerate original craft/model inputs, prove exact craft no-op bytes, report MU version success/failure and representative model bounds, and write only an ignored evidence report. Run against all 128 craft and 722 model files; investigate unexplained failures. Record actual support instead of weakening fixture assertions to fit output.
- [ ] Run full suite, inspect a small representative scene payload, and commit decoders plus verification tooling. Keep all local game files out of Git.

## Task 5: Build valid assemblies and symmetry operations

**Files:** Extend `craft.py`, `parts.py`; create `tests/test_studio_assembly.py`, `web/studio-math.js`, `tests/studio_math.test.mjs`.

**Interfaces:**
- Extend `CraftDocument.apply` commands with `add`, `attach`, `transform`, `duplicate`, `remove`, and `symmetry`; all require the current part index and explicit target instance IDs.
- Transform commands operate on a subtree and update known craft transform fields together. Reparenting rejects cycles; node placement records reciprocal attachment and child references. Clone IDs are new and all owned internal references are remapped.
- `studio-math.js` exports coordinate conversion, quaternion composition and node alignment for viewport hints; the service independently validates accepted results.

- [ ] Write assembly tests for a new root, stack and surface attachments, a rotated/scaled parent, subtree translation/rotation, occupied nodes, branch duplication/removal, reparent cycles, missing definitions, mirror pairs and radial groups. Assert unique IDs, exact parent/child/symmetry references, known expected positions, and preservation of unknown module bytes on surviving imported parts.
- [ ] Write JavaScript tests with hand-derived quaternion/node-alignment values and asymmetric mirror examples. Run Python tests and `node --test tests/studio_math.test.mjs` and observe missing functionality.
- [ ] Implement command validation and safe placement templates from supported installed definitions. Preserve module/resource state on duplication; reject new placement when initialization is unreliable. Keep unsupported relationship-bearing craft in preservation-only mode. Removal includes an explicit list/count of affected descendants for review.
- [ ] Implement mirrored/radial groups as consistent editable graph operations, not visual-only clones. Geometry moves and saved attachment coordinates must agree. Undo/redo remains the service's byte-preserving revision history.
- [ ] Run all Python and math tests; save/export/reopen synthetic assemblies and compare topology and untouched fields. Commit assembly editing.

## Task 6: Integrate the 3D workspace

**Files:** Create `web/studio.js`, `studio-view.js`, `studio.css`, `web/vendor/three/`; modify `app.js`, `index.html`, `server.py`, `THIRD_PARTY.md`; extend HTTP tests.

**Interfaces:**
- `mountStudio({element, api, profile, notify, onInspector}) -> Promise<{dispose, beforeLeave}>` owns one profile-bound workspace. Profile change or navigation disposes render resources and preserves the draft.
- `StudioView(element, {onSelect, onTransform})`; `setScene(craft, parts)`, `frameSelection()`, `setTool(mode)`, `dispose()`; selection uses instance IDs, never mesh positions as identity.
- UI actions submit revisioned service commands; responses replace draft state. Debounce and serialize numeric edits; reject stale responses after navigation/profile changes.

- [ ] Add HTTP tests for explicit static module routes and prefixed URLs; confirm private source files remain inaccessible. Add a dependency integrity check that verifies vendored SHA-256 digests and pinned revision, without testing Three.js internals. Run them red.
- [ ] Vendor only approved upstream files from commit `0af9729d0c143a86a1d725d6e2c3ad83301f3f34`, including required module imports, controls, DDS loader, license and manifest. Rewrite local import specifiers explicitly and record transformed file hashes; retain original hashes for provenance. No network dependency at runtime.
- [ ] Implement Studio navigation and three-pane layout within the existing shell. Use the existing inspector region for part settings and a docked parts/ships pane with virtual/lazy previews. On narrow windows, collapse panes into reachable tabs. Expose loading, unsupported parts, raw-index fidelity and save failures in user language.
- [ ] Implement real mesh/material/texture rendering, selection outline and assembly tree, orbit/pan/zoom/frame and orientation views, attachment visualization, move/rotate tools, part placement, deletion review, symmetry controls, stage/resource/settings editing, undo/redo, draft recovery, and open/new/save-copy/export dialogs. Unsupported geometry remains labeled and selectable. Create and revoke export URLs safely under the current CSP or use authenticated attachment downloads.
- [ ] Exercise native UI: open a stock VAB craft and SPH craft, inspect an installed mod part, edit and undo a transform, create a small supported assembly, add symmetry, alter a stage/resource, save a copy into a manager-owned idle profile, export, and reopen. Verify profile switching cannot mix assets/drafts and that leaving Studio releases its render loop.
- [ ] Inspect dark/light rendering at the default desktop size and minimum supported window size. Capture native screenshot evidence; do not retry the previously declined browser QA. Run full Python/math suites and syntax-check custom modules. Commit the integrated workspace only after observed controls work.

## Task 7: Verify, install, and document the delivered Studio

**Files:** Update `README.md`, `THIRD_PARTY.md`, build packaging if required, this plan's progress checkboxes, and the canonical private project record after validation. Keep screenshots and local coverage reports ignored.

- [ ] Review the full feature diff against the spec, including graph preservation, unsupported cases, identity/CSRF, path boundaries, concurrency, memory disposal, and all static import paths. Use the available code-review capability for independent review when possible; do not create user-owned chats or publish source.
- [ ] Fix material findings with regression tests watched red then green. Run `python3 -m unittest discover -s tests -v`, `node --test tests/studio_math.test.mjs`, custom JS syntax checks, vendor-integrity verification, read-only local coverage, and `git diff --check`. Record exact failures/limits rather than claiming all-mod support.
- [ ] Check disk space, build the native app through the existing script, verify no active mod job, and restart only the owned idle backend as needed. Install by staging/verifying the new bundle and retaining the previous installed copy. Verify code signature after launch and that no generated cache enters the bundle.
- [ ] Open the installed app and repeat the key Studio open/edit/save-copy/reopen flow with a disposable manager-owned test craft, preserving original craft and game state. Check the existing mod catalog/profile surfaces still render; no new mod install cycle is necessary unless mod-operation code changed.
- [ ] Report in-game validation separately. Do not close or commandeer a running KSP session. If the user is using KSP, leave game-load validation explicitly pending while delivering verified file/editor behavior.
- [ ] Commit the final owned source changes; record results and limitations in the canonical private project note using selective staging. Keep the existing private Tailscale route. No public release, license selection, automatic mod installation or broad MCP writes.

## Self-review and handoff

The task interfaces agree on profile IDs, immutable source bytes, draft revisions, opaque asset IDs and one coordinate-conversion boundary. Every spec feature maps to Tasks 1–7; the five Review Focus cases have tests in the named tasks. The existing repository is clean and already belongs to this chat. Execution should use a feature branch and reuse this checkout without resetting or stashing unrelated files.

Recommended execution: **Native**, in this chat. The parser, index, service, decoder and editor share tight data contracts, so one executor can carry those contracts through the native validation loop. Plan review is pending; no implementation or dependency files have been added yet.
