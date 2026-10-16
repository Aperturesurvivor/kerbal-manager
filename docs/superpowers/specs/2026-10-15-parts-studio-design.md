# Parts Studio design

Date: October 15, 2026. Status: deferred at Josiah’s request. Unfinished implementation is preserved on the `parts-studio` branch (checkpoint `b31d116`); the working mod manager excludes Studio.

## Intended result

Josiah wants a VAB-style workspace inside Kerbal Manager. Users browse stock and installed mod parts, open existing ships, create ships, modify their assemblies and settings, and save KSP `.craft` files. The interface retains the current monochrome light/dark theme. The existing profile selector determines which parts and ships are available. AI integration remains deferred.

Success means a usable assembly editor working with actual local game assets and craft files, rather than illustrative models or an editor that only changes text. Flight simulation remains in KSP. Runtime behavior of arbitrary mod plugins is outside the standalone editor's guarantees.

## Evidence from this installation

Read-only inspection found 722 `.mu` files, 785 configuration files, 1,061 DDS textures, and 862 PNG images under the original installation's GameData. The 722 model headers use format versions 0 through 5. There are 56 distributed craft and 72 craft under saves. These counts are an inspection snapshot, not a statement that every asset is a placeable part.

The original installation has a ModuleManager effective-configuration cache. The independent Exploration profile does not currently have one. The studio must work without that cache, distinguish raw definitions from verified effective definitions, and never claim that parsing source configuration reproduces all ModuleManager patches or plugin-generated geometry.

The application already has profile/path checks, an authenticated local HTTP service, a native WebKit window, and a private Tailscale route. No Parts Studio, craft parser, model decoder, or 3D dependency currently exists in this repository. Current mod-management acceptance remains unchanged.

## Approaches considered

1. **Embedded standalone studio — recommended.** Decode local assets in the Python service and render/edit in the existing WebKit frontend. It fits both the native window and private browser, can work offline, and does not require launching the game. It needs careful format, attachment, and preservation work; unsupported plugin behavior must remain explicit.
2. **In-game editor bridge.** Add a KSP plugin and use the game's actual editor. This offers the strongest runtime fidelity but requires KSP to run, adds plugin deployment and lifecycle management, and does not satisfy the convenience of an independent editor as directly. A later bridge could validate craft and expose dynamic parts.
3. **External Blender workflow.** Existing community importers demonstrate the formats, but requiring a second large editing application changes the product and introduces a different editing workflow. Do not make Blender a runtime requirement.

## Interface and workflow

Add **Parts Studio** to the existing navigation. Its top bar shows the selected profile, craft name, VAB/SPH orientation, save state, and Open/New/Save a copy/Export actions. The center is a 3D assembly viewport with orbit, pan, zoom, frame-selection, orientation views, selection outline, floor grid, attachment markers, and transform controls. Show precise numbers in the inspector for users who prefer them.

The left pane switches between Parts and Ships. Parts support search, category, stock/mod source filters, real model previews, and mass/cost/attachment information. Ships distinguish distributed examples from profile save ships and studio drafts. The right pane shows the selected part, parent/children, position/rotation, attachment options, supported settings, resources, and stage. A compact assembly tree provides a reliable selection method for hidden or overlapping components.

Opening a craft creates a draft. Missing parts appear as labeled selectable placeholders at their stored transforms and remain in the document. The user can save a preservation-only copy with missing parts; structural changes that require their attachment data are blocked. Discarding a missing part is an explicit edit with undo.

New ships begin with a root part. Adding parts uses matching stack attachment nodes or an explicit surface-attachment mode. Move/rotate/reparent/duplicate/remove operations update the part graph; deleting a branch shows its extent. Provide mirror and radial placement as explicit linked operations with consistent IDs and relationships. Undo/redo covers assembly changes, settings, names, staging, and resources. Autosave writes app-owned drafts, never source craft files.

Save a copy is the default. Users choose a managed profile destination under its VAB/SPH ship folders or a selected save's ship folder. Existing files require an explicit overwrite action and a preserved prior revision. Export downloads a `.craft` copy without modifying the profile. Original, non-managed installations remain read-only. Unsaved changes survive navigation as drafts or trigger a keep/discard choice.

## Data architecture

Keep Studio independent of mod operations through a `kerbal/studio/` package and a frontend Studio module. The Python side owns file discovery, parsing, validation, model conversion, drafts, and atomic saves. The frontend owns viewport state, interaction, and an editable draft command history. Engine methods resolve profiles and acquire the existing operation lock before profile writes.

### Loss-preserving craft documents

Implement a bounded ConfigNode reader that retains ordered repeated keys, nested nodes, comments, encoding/BOM, newline style, and source spans. A no-op import/export must reproduce the exact original bytes. Supported edits replace only their owned spans; insertions preserve unrelated content. Do not reconstruct an imported craft from a reduced JSON summary.

Separate part instance IDs from part definition names. Preserve unknown top-level nodes, module data, resources, actions, events, variants, symmetry data, and extension fields. Use explicit graph validation for unique IDs, root ownership, child links, attachment references, symmetry references, and cycles. Apply structural edits only where relationships are understood. Unsupported relationship-bearing content switches that craft to preservation-only mode with a reason.

Each draft records source file digest, source profile, part-index signature, original bytes, and commands. Save rejects a source conflict or a changed parts index until reloaded/reviewed. Validate finite transforms, sane numeric ranges, resource limits, and graph integrity before writing. A new craft uses real installed part definitions and minimal required instance state; configuration and module values that cannot be initialized reliably block editable placement of that definition.

### Installed part index

Index only files under the selected registered profile. Resolve names, localized titles/descriptions, model references, MODEL transforms, scale/rescaleFactor, attachment nodes, category, mass, cost, resources, and module/variant declarations. Report duplicate definitions and ambiguous names instead of silently choosing.

Prefer effective ModuleManager definitions only when their provenance and freshness can be verified for that profile. Initially, caches without provable freshness are labeled unverified and raw part definitions remain available with a clear warning. Never run ModuleManager patches or arbitrary DLLs in the manager. Invalidate the index after mod operations or relevant file changes. Source folders and CKAN ownership can identify known installed mod provenance; an unmapped part remains labeled with its local source rather than an invented catalog match.

### Models and textures

Decode the locally encountered MU format versions with bounded reads/counts/depth, preserving object transforms and mesh/material associations. The service returns a renderer-neutral scene description with binary mesh payloads and opaque asset IDs. Support the static mesh/material subset, MODEL transforms, scale, multiple meshes, and PNG/JPEG/DDS textures required by representative stock and modded fixtures. Handle the coordinate-system conversion once at a documented boundary and test asymmetric examples.

Textures are read lazily from the selected profile, decoded or uploaded using supported formats, and cached outside the signed app. DDS support must account for the compression formats actually encountered, with a CPU fallback where the WebGL device lacks a required compressed-texture extension. Do not silently show a generic mesh for an unsupported part. Missing textures get a diagnostic material; unsupported geometry receives an explicit placeholder and a reason.

Animation, custom shaders, procedural geometry, fairing generation, robotics, drag cubes, variant replacement, and plugin-controlled meshes need separate fidelity checks. Preserve their craft state even where appearance is approximate. Initially permit only inspected static definitions for new placement; support can grow through adapters with explicit tests. Existing craft round-trip is not contingent on rendering every part.

## Rendering dependency requiring approval

Use locally vendored **Three.js r180 / 0.180.0** and the matching OrbitControls/TransformControls/DDSLoader modules from the same upstream revision. Josiah approved this dependency with the design. The resolved upstream commit is `0af9729d0c143a86a1d725d6e2c3ad83301f3f34`.

Pin the upstream commit and record SHA-256 digests for each vendored file and the MIT license in a manifest. No CDN requests, automatic updates, package-manager switch, or new Node build toolchain. Serve the checked-in files through explicit static routes under the existing same-origin policy. Keep the Python backend standard-library-only. Implement the format reader independently; do not incorporate the GPL community importer into a project whose license is still undecided.

## API and file boundaries

Add explicit endpoints for Studio part search/details, ship listing/opening, draft creation/edit/export, validated model assets, and save. Use opaque document and asset IDs bound to a profile and draft revision. Requests never grant arbitrary filesystem paths. Keep source craft bytes and transformed document graphs on the service side; send bounded structured commands rather than accepting a replacement arbitrary file path/text pair.

Reads reject symlink escapes and impose file, vertex, texture, document, and node limits. Assets are restricted to indexed GameData references and known raster/model payloads; DLLs, logs, save-state files, and arbitrary source files are never served. Model parsing never executes embedded data. Existing owner identity, Host, same-origin, and CSRF rules apply. Larger craft payloads, if needed, get a dedicated bounded endpoint rather than lifting all API limits.

Writes require the managed profile, no active game for that profile, no mod job/recovery block, and the same operation lock as existing mutations. Save via a temporary file in the destination directory, validate it, preserve an existing revision, and atomically replace. Check expected digests again under the lock. Creation must refuse a destination that appeared concurrently. Drafts live under the manager's application-data directory and can be edited while KSP is running; publishing into a profile must wait until it closes. Never stop the user's game automatically.

## Delivery sequence and acceptance

The following are increments of one Studio; each produces retained code only after the reviewed implementation plan is approved.

1. **Document foundation:** parse all 128 locally available craft without altering originals; exact no-op byte preservation; editing supported values preserves unknown module/action data; invalid IDs/graphs/limits and path escapes fail clearly. Draft storage, export, conflict checks, atomic managed-profile saves, and prior revisions pass fixture tests.
2. **Real asset viewport:** browse the selected profile's real parts and open representative VAB and SPH assemblies with correct orientation, hierarchy, scale, material assignment, and framing. Verify the six observed MU versions against representative local files. Record supported/unsupported model coverage instead of claiming every mod renders. Test DDS and fallback materials. No game assets are committed or bundled.
3. **Assembly editing:** new root, stack/surface attach, subtree transforms, rotation, duplicate, reparent, remove, symmetry, staging, supported settings/resources, undo/redo, autosave, Save a copy, and export. Open saved output again and compare its graph and untouched fields. Demonstrate a simple newly built craft and an edited existing craft in the native app.
4. **Integration and handoff:** existing mod-manager tests still pass, profile switching cannot mix documents/assets, model resources are released when switching craft, light/dark layout works, and native packaging/signature remain valid. Install the updated app and preserve the private route. Respect the user's existing request to skip browser testing; native UI QA remains the primary visual evidence unless that preference changes.

Actual KSP loading is a distinct validation. Only claim in-game compatibility after the user-authorized test craft is opened in KSP and checked; do not interfere with an existing game session. If that test is unavailable, report filesystem/round-trip/native-editor results and leave gameplay compatibility unverified.

## Deferred capabilities

Flight physics, delta-v/thrust simulation, arbitrary plugin execution, editing part meshes or authoring new mod packages, full shader fidelity, runtime procedural parts, multiplayer/cloud sharing, automatic mod installation from an untrusted craft, AI ship building, and broad MCP write access are separate work. Missing-part mod candidates may link to the existing manual review flow when provenance is known.

## Primary references

- [Community MU format implementation](https://raw.githubusercontent.com/taniwha/io_object_mu/master/mu.py) — format reference, GPL-2.0-or-later; not permission to incorporate its source into this project.
- [Community craft importer](https://raw.githubusercontent.com/taniwha/io_object_mu/master/import_craft/import_craft.py) — demonstrates part database lookup and craft transforms.
- [Three.js installation](https://threejs.org/manual/pages/installation.html) — module-based rendering integration.
- [Three.js r180 release](https://github.com/mrdoob/three.js/releases/tag/r180) — the proposed pinned renderer version.

## Review check

The design covers open/create/modify/save, real stock/mod assets, profile integration, preservation, unsupported content, dependency approval, and observable validation. Josiah approved the design and renderer dependency; implementation is not claimed. The recommended execution method is native execution in this chat, with incremental commits and no public release. The detailed implementation plan is the next review artifact.
