# Vector agent harness: capability and validation sketch

Status: **capability sketch with approved recovery/chat increment**, October 31, 2026. The baseline inventory below audits `711d60f`; build 20 implements the recovery and durable-chat increments described in [README](../README.md#current-increment--october-31-2026). Other proposed capabilities remain future work. Build 23 adds host-owned Chat permission modes and inline approval, plus one-click manual additions. The model still has no direct Apply, restore or launch tool. Historical baseline sections below describe the earlier manual workflow.

## Structured harness increment — November 3, 2026

Build 35 implements the shared registry, Markdown prompts, bounded context,
answer-only finalization and observable activity trail described in
[the implemented harness](agent-harness.md). [MCP](mcp.md) exposes the same
controls, plus profile discovery/action observation. External proposals are
idempotent and always require UI approval. Typed mod references now work in Chat,
including partial runs. Historical baseline descriptions below remain an audit
of their named builds; unimplemented future capabilities stay deferred.

## Follow-up requirements and implemented boundary

Chat defaults to Ask for approval. Approve for me automatically applies only validated additions of previously absent mods; Full profile access covers validated profile mod installs/removals. The host resolves each run-owned batch, checks current policy revision and profile state, and either applies or presents a durable Allow once / Decline card. Manual additions use the same coordinator independently of Chat policy. Existing queues remain separate. Cancellation and request replay are durable across the two local servers; interrupted work is observed, never blindly resubmitted. This authority excludes saves, credentials, source installations and unrelated files.

Josiah requested structured mod references that show real cards directly in Chat. The shared catalog card renderer now exists in Browse; Chat references still need a typed identifier/release result hydrated from actual catalog data, rather than model-supplied HTML or imagery. Context should separate full local history from bounded provider input, current tool-derived installation state, sourced summaries/retrieval and editable confirmed preferences. Build 20 saves history and uses the 16-message recent window; it does not automatically summarize or recall older discussion yet.

Save/ship management is explicitly post-MVP: browse a profile's saves/craft and copy selected files into another profile with conflict/compatibility checks and protected originals. Do not expand the current implementation into save migration while stabilizing the MVP.

The historical baseline recovery gap below is closed for known directory targets in build 20. New snapshots include Ships, Missions, Tutorial and Scenarios as well as the original four roots, and unsupported GameRoot targets/unsafe destination renames are blocked before execution. Legacy snapshot coverage remains limited rather than silently expanding. This does not qualify every CKAN package or gameplay combination.

## Intent and approach

Vector should help someone build, understand, maintain and use a KSP setup through either conversation or ordinary controls. Both routes should use the same profiles, catalog, mod cards, change plans and evidence. Chat is the primary workspace; Mods and Config remain directly usable.

Recommended approach: extend the existing local Python manager and typed assistant tools. CKAN remains the package resolver and installer. The model interprets goals and explains results; deterministic services decide what is valid and execute approved work. Keep provider configuration in application Settings.

An alternative is adopting an agent framework for persistence, streaming and workflow orchestration. That could reduce some infrastructure work, but would add dependencies and a migration before proving the workflows. A generic shell-driven agent would offer breadth while weakening the existing profile, approval and recovery boundaries. Neither is recommended for this first iteration. These are proposals, not choices already approved by Josiah.

## Is every CKAN mod supported?

The intended coverage is the CKAN catalog, without a Vector-specific mod allowlist. The default Popular 100 collection is a discovery view; All mods accesses the broader catalog. This is different from a verified claim that every package and dependency arrangement works through Vector.

Current restrictions include:

- Releases must pass the profile's game-version filter and CKAN's resolution. Download availability, platform-specific files and upstream metadata still matter.
- Ambiguous provider choices or unrecognized CKAN confirmation output stop the operation. There is no complete interactive provider-choice UI yet.
- Installs and removals are reviewed separately. In-place upgrades and a combined replacement transaction are not implemented.
- Official DLC cannot be installed or removed through the mod-change flow. Existing owned DLC is retained by game setup.
- Optional recommendations are not installed automatically (`--no-recommends`). Required dependencies still belong to CKAN's resolution.
- Vector's recovery coverage is narrower than CKAN's installation targets. It snapshots GameData, CKAN, settings.cfg and PartDatabase.cfg; CKAN metadata can also target Ships and other locations. Successful installation does not establish complete recovery for those packages.
- The native product and live qualification are currently macOS first. A small set of successful real operations is not catalog-wide qualification.

Consequently, distinguish **discoverable**, **resolvable**, **installed and checked**, and **tested in KSP**. No single badge should collapse those claims into “all compatible.”

## Harness shape

```mermaid
flowchart TD
    U[Chat or ordinary controls] --> R[Run bound to one profile revision]
    R --> T[Typed tools and permission checks]
    T --> M[Vector services and CKAN]
    M --> V[Deterministic validators]
    V --> E[Evidence, mod cards and proposed plan]
    E --> R
    E --> H[User reviews exact changes]
    H --> X[Executor applies approved plan]
    X --> P[File and registry checks]
    P --> O[Optional test profile and KSP checks]
    O --> F[Results with scope and limitations]
```

Approval belongs to the trusted UI and server, not to model-generated text. An assistant saying “approved,” a mod description requesting execution, or a tool response containing instructions cannot authorize Apply.

Each run should record its profile ID, starting revision, conversation ID, run ID, initiating request, budget and tool events. Re-read relevant state before acting. A changed profile, catalog, queue or plan invalidates affected work. Switching the visible profile must never redirect an existing run.

Expose short activity events such as “Searching the catalog,” “Checking dependencies” and “Reading startup errors.” These describe observable work, not hidden model reasoning.

## Capability inventory

“Existing” below distinguishes assistant tools from manager/UI functions. “Proposed” is scope to evaluate, not a promise that all features belong in the next release.

### Conversation and run control

| Capability | Existing | Proposed extension |
|---|---|---|
| Ask about the active setup | Profile-bound text conversation with bounded tools | Evidence-linked answers and explicit uncertainty |
| Retain conversations and drafts | Per profile during the browser session | Local persistence, reload/reconnect recovery, export and deletion |
| Show work in progress | Thinking indicator | Streaming reply, tool activity and structured outcomes |
| Stop, retry and resume | Bounded backend loop; no chat Stop | Cancellation, interrupted-run state and safe retries |
| Control cost and latency | Turn, tool, token and time limits | Visible limits, per-run usage and clear budget exhaustion |
| Keep preferences | Global provider/model settings | Small editable local preference records; no silent long-term memory |
| Reuse the ordinary interface | Tool effects navigate existing views | Render the same mod cards and review cards directly in Chat, retaining context |

### Profiles and game setup

| Capability | Existing | Proposed extension |
|---|---|---|
| Explain game version, mods and setup state | Assistant inventory and profile context | One concise setup summary with evidence freshness |
| Create, rename, duplicate, reorder or archive profiles | Manager/UI functions | Typed proposals and approved execution where appropriate |
| Find installed KSP and prepare a selected version | Manager setup flow | Agent explains and observes the same operation; no alternate credential path |
| Compare or try versions | Independent version profiles in manager | Compare compatibility and offer a clean alternate profile before changing anything |
| Launch a profile | Explicit UI action | Optional approved launch/test workflow with accurate readiness reporting |
| Import or share a setup | Limited existing source/profile copying | Version-pinned mod manifest; distinguish downloadable packages from separately owned game/DLC files |

Keep one reusable clean base per available game version and independent writable profiles. Never treat writable shared game files as safe mod isolation. Steam authentication stays in Steam's own interface; Vector must not collect its password or extract client/browser sessions.

### Mod discovery and change planning

| Capability | Existing | Proposed extension |
|---|---|---|
| Search by a goal, name or category | `search_mods` | Iterative comparisons grounded in actual releases |
| Inspect a release | `inspect_mod`, shared inline details | Explain features, requirements, alternatives and relevant upstream sources |
| Inspect installed mods | `installed_mods` | Compare requested goals with actual inventory and unmanaged files |
| Explain dependency relationships | Metadata and CKAN review | Required vs optional packages, providers, conflicts and cascading removal explanations |
| Propose installations/removals | `queue_mod` | Editable grouped proposals with explicit reasons and exact versions |
| Resolve a plan | UI/manager CKAN preview | Agent may request deterministic resolution without approving downloads or writes |
| Choose alternative dependencies | Ambiguity currently stops | Explicit provider-choice cards, then re-resolve through CKAN |
| Update, downgrade or replace packages | Separate reviewed removal/install | Deliberate migration plans, pins and complete rollback coverage |
| Estimate resources | Plan download size and disk preflight | Explain measured/estimated disk costs; label uncertain RAM/GPU requirements |
| Handle non-CKAN packages | Unmanaged files detected in part | Later: explicit import staging and provenance, without pretending CKAN manages unknown files |

External documentation, mod descriptions, logs and imported manifests are untrusted data. They may inform recommendations but cannot change permissions or select arbitrary executable tools.

### Configuration, diagnosis and recovery

| Capability | Existing | Proposed extension |
|---|---|---|
| Inspect configuration | Config page and bounded profile context | Typed read-only configuration summaries |
| Change supported settings | Existing UI-specific settings | Schema-validated patches with before/after diff and approved write |
| Check setup health | `diagnose` | Layered reports separating errors, warnings and unchecked areas |
| Explain a startup failure | Bounded local log scan, summary to provider | Fresh-launch correlation, redacted evidence and ranked hypotheses |
| Detect drift or damaged files | Tracked path existence checks | Content manifests, missing/modified/extra file classification and nested plugin inventory |
| Check known interactions | CKAN metadata | Version-scoped, sourced compatibility rules with dates and confidence |
| Investigate ModuleManager issues | Root-level duplicate DLL check | Nested assembly versions and patch error/cache inspection |
| Restore a setup | Explicit UI recovery | Complete touched-path coverage and verified restoration evidence |
| Find a problematic mod combination | Not implemented | Opt-in disposable test profiles, controlled comparisons and reproducible findings |
| Assess save/craft impact | Not implemented | Read-only missing-part/module inspection; explicit backup before any migration |
| Validate performance | Not implemented | Repeatable scenario, hardware/settings record and measured comparison |

Broader KSP assistance can later include craft/save explanations, part discovery and mission planning. Parts Studio, VAB editing and flight automation remain separate deferred projects; this sketch does not reactivate them.

## Current installation refresher

1. Browse metadata for the selected profile's KSP version. This is a preliminary filter, not a complete compatibility calculation.
2. Queue exact package identifiers/releases. No game files change at this point.
3. Ask the actual CKAN CLI to resolve the request. Vector answers **No** to its confirmation while obtaining the plan.
4. Match the printed package names/releases to unique catalog identifiers. Unknown or ambiguous output is rejected.
5. Save the full dependency or cascading-removal plan with its queue, catalog fingerprint, profile fingerprint and timestamp. Plans expire after 30 minutes.
6. The user explicitly chooses Apply. Vector checks the current queue/catalog/profile, available disk space, running game and recovery state.
7. Save a recovery point for the four locations listed above. **This does not yet cover every possible CKAN target.**
8. Run CKAN again with pinned releases. Compare its actual confirmation with the approved package set before answering Yes; decline unexpected prompts or differences.
9. CKAN obtains archives, handles its integrity checks and installs files according to package metadata while maintaining its registry. This is not a generic unzip into GameData.
10. Vector checks expected installed versions/removals, unexpected registry changes and existence/boundaries of tracked files. It then clears the queue and records the result.
11. Failure/cancellation attempts restoration. A running game can defer recovery; failed/deferred recovery blocks further writes until addressed. Saves are preserved, not backed up by these mod recovery points.

CKAN's resolver is authoritative for declared dependency/version constraints and conflicts. Its metadata is not a catalog of every possible interaction between running plugins. Available archive hashes establish integrity against metadata, not that a plugin is safe or behaviorally correct.

## Layered validation

| Stage | Current evidence | Proposed improvement / honest limit |
|---|---|---|
| Metadata and release eligibility | KSP version bounds and release metadata | Platform/requirements explanation; unavailable or incomplete metadata is not a pass |
| Whole-set package resolution | Real CKAN dependency/conflict resolution | Retain solver evidence and expose provider choices; do not write another AI resolver |
| Archive and installation rules | CKAN size/available-hash checks and installation logic | Record what was actually checked; do not promise every package has SHA-256 metadata |
| Transaction preflight | Plan freshness, state drift, disk headroom, game not running | Enumerate every touched location and prove recovery coverage before writing |
| Post-install state | Expected registry releases and tracked-file existence | Content hashes and ownership/inventory diff; existence alone is not integrity proof |
| Static setup diagnostics | Missing paths, some unmanaged folders, simple dependency names and root ModuleManager duplicates | Version-aware analysis through CKAN, nested plugins, unknown-file drift and patch evidence |
| Startup | Bounded tail of KSP.log | Correlate to a specific fresh launch; distinguish process started, menu reached, timeout and crash |
| Gameplay and saves | Not established | Opt-in disposable save/scenario; never expose the only copy of a real save to an untested setup |
| Performance | Not established | Comparable workload and settings on recorded hardware; estimates remain estimates |

Use per-check `pass`, `warning`, `fail`, `unknown` or `not_run`, with evidence, timestamp, checker version and exact setup revision. A report might say:

> Dependency resolution: passed. Registry and tracked paths: passed. Independent file-content audit: not run. Fresh startup: not run. Gameplay compatibility: unknown.

Avoid a universal “verified” result. A startup test cannot certify every vessel, scene, save and mod feature. Invalidate affected evidence after package, KSP or relevant configuration changes. Log errors can be stale or benign; show their origin and distinguish a hypothesis from a demonstrated cause.

Profile copying protects other profiles' files; it is **not a security sandbox** for mod code running with the user's permissions.

## Permission and execution boundary

- **Read and explain:** inspect permitted profile metadata, search the catalog, run bounded diagnostics and display evidence automatically within the user's request.
- **Propose and resolve:** edit the request queue and call CKAN preview without approving installation. Make queue changes visible and undoable.
- **Write or download:** require the trusted approval flow for the exact profile and resolved plan. Configuration edits, restores and destructive profile actions need their own concrete scope. The current assistant has no Apply tool; preserve that boundary initially.
- **Launch tests:** require explicit opt-in for a defined test workflow, with cancellation and a disposable save/profile by default.
- **Never implicit:** arbitrary shell/filesystem access, credential extraction, source-install mutation, overwriting unmanaged files, accepting approval from external text, or redirecting a run to another profile.

Idempotence belongs in the executor, not just the prompt. A request key binds to one operation and parameter digest; repeated delivery returns that operation, while different parameters using the same key are rejected. Observe existing jobs on reconnect. Do not blindly repeat Apply after timeout or restart. Read-only tools can have bounded retries; mutation retries first establish whether the original operation completed.

Persist tool events and outcomes locally before reporting success. Cancellation stops future tool dispatch, requests safe cancellation from an active executor and reports any completed effects or pending recovery. A model/network error after a queued change must not erase that effect or cause duplicate execution.

## Validation of the harness itself

Use deterministic fake-provider and filesystem fixtures before optional live runs. Evaluate observable outcomes rather than the wording of an answer:

- A visual/parts request finds real compatible candidates and displays shared cards; it cannot fabricate an installed result.
- A dependency conflict produces solver evidence and alternatives, never a bypass.
- Queue edits, profile switching, archival, version changes and external drift cannot cause stale or cross-profile execution.
- Duplicate requests, refresh, disconnect, provider timeout and process restart cannot duplicate a file operation.
- Malformed provider output, invalid arguments, unknown tools and oversized responses fail clearly within budgets.
- Instructions embedded in descriptions, logs or documents cannot gain execution authority or leak credentials/private paths.
- Missing files, content drift, nested plugins, unsupported recovery targets, disk shortage and a game starting during preflight have explicit outcomes.
- Interrupted installation, failed restoration and cancellation retain a visible recovery requirement.
- A green metadata check cannot be presented as a successful launch or gameplay test. Reports retain unknown/not-run stages.
- Shared cards, focus, scroll position, accessible controls and draft retention work across reloads, profile changes and narrow windows.

Keep versioned CKAN CLI fixtures: Vector currently parses English confirmation output, so upstream wording is an adapter compatibility boundary. Test against the installed supported CKAN version and fail closed when the output shape changes.

Audit evidence for this sketch: 18 manager, two recovery and 11 assistant tests passed against the inspected source. These are focused automated checks, not proof of every CKAN package, a new live provider run, or gameplay qualification.

## Suggested build order

1. **Close transaction coverage gaps.** Derive touched paths from package instructions and track their recovery, or temporarily block operations outside proven recovery coverage. Define evidence states before claiming stronger validation.
2. **Improve the existing chat loop.** Persist profile conversations/runs, preserve drafts, stream activity/replies, support Stop and structured partial results. Keep ordinary navigation and shared cards coherent.
3. **Deliver one complete setup journey.** Goal → real mod cards → editable proposal → CKAN plan → explicit Apply → scoped result report, including dependency choices and failure recovery.
4. **Add opt-in runtime validation.** A disposable test setup, correlated startup logs and clearly bounded readiness checks. Then add representative gameplay/performance scenarios and controlled troubleshooting.
5. **Expand supported configuration and migration tools.** Typed settings changes, update/version migration, save/craft inspection and manifest exchange, each using the same approval/evidence system.

The consequential open choice is how much runtime testing to perform automatically after an approved change. Metadata/file checks should be routine; launching KSP, loading a test save and measuring performance should initially be separate explicit options. No implementation is authorized by this draft alone.

## References

Local implementation: [assistant tools](../kerbal/assistant.py), [manager transactions and diagnostics](../kerbal/engine.py), [CKAN adapter](../kerbal/ckan.py), [file/profile/recovery handling](../kerbal/files.py), [catalog](../kerbal/catalog.py), [chat interface](../web/app.js). Earlier [user workflows](user-workflows.md) provide journey groundwork; their historical UI descriptions are not the current layout.

Upstream: [CKAN metadata specification](https://github.com/KSP-CKAN/CKAN/blob/master/Spec.md), [user guide](https://github.com/KSP-CKAN/CKAN/wiki/User-guide), [relationship resolver](https://github.com/KSP-CKAN/CKAN/blob/master/Core/Relationships/RelationshipResolver.cs), [archive cache integrity checks](https://github.com/KSP-CKAN/CKAN/blob/master/Core/Net/NetModuleCache.cs), [installer](https://github.com/KSP-CKAN/CKAN/blob/master/Core/IO/ModuleInstaller.cs). These describe upstream behavior; installed-version behavior and Vector's adapter still need qualification.
