# Kerbal Manager: user actions and journeys

October 29, 2026. Working map for UI decisions, grounded in the current implementation. The single-workspace concept is provisional until these journeys have informed the layout. No product UI was rebuilt for this mapping pass.

**Scope:** user-facing goals, their meaningful step orders, alternate routes, decisions, failure recovery, and unmet needs. Arbitrary permutations of independent filters/settings are not separate journeys. “Supported” means implemented, not proven compatible in gameplay. Suggested prominence is a design hypothesis, not measured usage.

## 1. The overall journey

```mermaid
flowchart TD
    A[Open manager] --> B{Usable installation selected?}
    B -->|No installation| C[Locate or add KSP]
    B -->|Unavailable folder| D[Switch to available profile or locate KSP]
    C --> E{User's goal}
    D --> E
    B -->|Yes| E
    E -->|Play current setup| P[Confirm launch → Play]
    E -->|Explore| F[Browse or search → Inspect mod]
    E -->|Change setup| G{Independent managed profile?}
    F --> G
    G -->|No| H[Create clean profile or clone → Select it]
    G -->|Yes| I[Queue installs OR removals]
    H --> I
    I --> J[Resolve dependencies → Review complete plan]
    J -->|Revise| I
    J -->|Apply| K[Automatic recovery point → Apply → Verify]
    K -->|Success| P
    K -->|Failure or cancellation| L[Check rollback or recovery needed]
    E -->|Something is wrong| M[Diagnose → Read evidence]
    M --> I
    M --> N[Choose recovery point → Confirm restore]
    L --> N
    N --> P
```

This describes allowed routes, not a forced wizard. People can inspect mods without installing, launch without browsing, diagnose without making changes, and leave a queue for later. A registered external installation is view-only for mod changes but can still be inspected, diagnosed, and launched.

## 2. Action inventory

These are the distinct actions a person can currently perform; grouping does not prescribe screens or menus.

| Area | Supported actions | Important limits / effects |
|---|---|---|
| Open / resume | Open desktop app; reload interface; use private browser interface; reopen current job/activity | Desktop app starts backend. Closing its window leaves backend running. Another device acts on the serving Mac. |
| Connect KSP | Use detected Steam installation; select a folder in native picker; enter a serving-Mac folder path in browser; add another installation | Requires valid KSP markers/version. Existing installation is registered view-only, not converted to writable. |
| Profiles | List profiles; see selected/available/running/recovery state; switch profile | UI blocks switching while an operation runs. Selection determines browsing compatibility, inventory, queue, launch, diagnosis, and recovery. |
| Create setup | Name profile; choose source; choose Clean or Clone; choose whether to copy saves; start creation; view progress; cancel | Clean copies stock game/owned DLC; Clone includes mods/configuration. Independent copies. Source retained. Completion selects new profile. |
| Browse | Choose Popular 100 or All mods; search; category filter; compatible-only toggle; next/previous page; refresh cached catalog | Popular groups upstream projects. All mods exposes individual packages. Refresh currently requires a writable managed profile. |
| Understand a mod | Open details; select release; read compatibility/version/size/license/dependencies; see installed version; view publisher gallery; previous/next image; follow credits/homepage/source/manual/issue links | Release compatibility is metadata, not a gameplay guarantee. Publisher imagery is illustrative, not release-specific. External links leave the app. |
| Inspect current setup | List managed mods and versions; inspect a managed mod; list unmanaged entries and paths | Unmanaged entries are informational and preserved. Official DLC is protected. |
| Prepare changes | Queue install (quick action or selected release); queue managed-mod removal; inspect queue; remove a request | Each profile has its own persisted queue. Installs and removals require separate plans. Queueing changes no mod files. |
| Review changes | Resolve queued requests; watch resolution; inspect dependencies/cascading removals; view sizes/free space and CKAN output; close review; revise queue | Resolving declines CKAN's install prompt. Downloads/mod-file changes are not approved until Apply. |
| Execute changes | Explicitly Apply reviewed plan; view progress/log; cancel safely; view success/failure | Automatic recovery point first; pinned versions; reviewed plan checked again; postconditions checked. One operation at a time. |
| Diagnose | Run/rerun checks; read missing-file, unmanaged, dependency, ModuleManager and startup-log evidence | Read-only. No automatic deletion/repair. A clean report does not establish gameplay compatibility. |
| Recover | List profile recovery points; choose one; inspect restore warning; confirm restore; view progress; cancel before restore changes files | Current mod/config state preserved in another point first. Saves preserved. Successful restore clears that profile's queue and recovery-required flag. |
| Play | Launch selected profile; read warning about unapplied queued changes; confirm launch | Runs on serving Mac. Blocks if job active, already running, executable missing, or recovery required. Starting process is not proof of successful gameplay. |
| Preferences / activity | Change light/dark appearance; see CKAN availability, free space, selected path; view latest/recent activity exposed by current interface | Full activity browsing, detailed connection recovery, and job history controls need further design. |
| Optional agent access | Configure existing read-only MCP adapter; read status, inventory, catalog, mod details, diagnosis, recovery list | No AI chat integration or write/apply tools. Manual client configuration; external-client end-to-end verification pending. Secondary integration route. |

## 3. Ordered journeys

### A. Get started or return

| ID / intent | Typical order | Branches and desired endpoint |
|---|---|---|
| A1 — First visit, play existing KSP | Open → detect/add installation → verify selected setup → Launch → confirm | No managed profile required merely to play. If absent, locate/install KSP outside manager, then add folder. |
| A2 — First visit, use mods safely | Open → add source → create managed profile → choose Clean/Clone and saves option → wait → browse → queue → review/apply | Explain read-only source at the moment modification is attempted. Do not require browsing before profile creation. |
| A3 — Returning user, play immediately | Open → confirm selected profile → Launch → confirm | Pending queue can remain unapplied. A running job or recovery-required state takes precedence over launch. |
| A4 — Use a different setup | Open/profile selector → compare profiles → select available profile → inspect or launch | Queue/inventory/compatibility must visibly follow selection. Do not transfer requests between profiles. |
| A5 — KSP moved or disappeared | Open → unavailable-installation message → switch to available profile OR add new folder → resume goal | Keep old record and requests. Restoring original folder makes old record usable again. In-place relinking is not implemented. |
| A6 — No server / unreachable Mac | Open → connection failure → start desktop app or restore serving-Mac/network availability → reload | Localhost works only on serving Mac; remote use needs authorized private route. Retry/reconnect UX is incomplete. |

### B. Find and understand a mod

| ID / intent | Typical order | Branches and desired endpoint |
|---|---|---|
| B1 — Know the mod's name | Search → matching result → details → check selected version/compatibility/dependencies → queue OR leave | Search currently applies within chosen Popular/All collection. No results may mean switch to All mods, not that mod does not exist. |
| B2 — Explore possibilities | Popular list → optional category → inspect candidate → gallery/details → back to results → inspect next | Multiple independent inspection loops are legitimate; installing is optional. Search/filter/position should survive dismissal (UX requirement to assess). |
| B3 — Need a particular release | Search → details → release selector → inspect release-specific metadata → compatible release → queue | Incompatible metadata may be browsed, but queueing incompatible installs is blocked. Existing installed versions take the change-version route. |
| B4 — Check whether it is suitable | Find mod → compatibility → required dependencies → size/license → screenshots → publisher docs/source/issues → return | These checks can be taken in any order before queue/apply. External documentation is a branch, not a compulsory step. |
| B5 — Explore different KSP compatibility | Switch profile → browse/search → inspect release | Optional include-incompatible filter explores metadata; it does not override install guards. |
| B6 — Get newer catalog data | Choose managed profile → Refresh catalog → watch completion → repeat search | Close KSP for that profile. A view-only installation is redirected toward profile creation today; identify this friction before deciding refresh placement. |

### C. Change a setup

| ID / intent | Typical order | Branches and desired endpoint |
|---|---|---|
| C1 — Install one mod | Select managed profile → find mod → queue → resolve → review mod plus dependencies → Apply → watch → verified result | Quick queue may skip opening details. No automatic apply after queue or resolve. |
| C2 — Build a group of mods | Queue A → continue browsing → queue B/C → review requests → resolve once → review expanded plan → Apply → result | Add/retract requests before resolving. Dependencies belong in final plan even when absent from initial queue. |
| C3 — Change mind before applying | Open queue → remove request → continue browsing OR resolve remaining requests | From a resolved review, leave it → change queue → resolve again. No apply of a plan whose requests no longer match. |
| C4 — Remove a managed mod | Installed → choose removal → queue → resolve → review mod plus cascading removals → Apply → verify | Alternative entry: installed mod's details. Unmanaged files and DLC are not eligible. |
| C5 — Remove some, install others | Queue removals → resolve/review/apply → queue installs → resolve/review/apply | Or reverse order if appropriate. Mixed plans are unsupported; sequencing can affect dependencies. Do not silently split a mixed queue. |
| C6 — Change / update / downgrade version | Inspect installed version → reviewed removal → find desired compatible release → reviewed installation → verify | Current workaround, not true upgrade support. Removal can cascade to dependent mods. A direct update/downgrade workflow is an unmet need. |
| C7 — Return to changes left earlier | Reopen/select same profile → inspect persisted requests → resolve a fresh plan → review → Apply | Do not assume previous approval persists. Plans expire after 30 minutes or become stale if profile/catalog/queue changes. |
| C8 — Stale or rejected plan | Read rejection → check current setup/queue → resolve again → review changed plan → decide Apply | Provider ambiguity, conflict, or unsupported CKAN output requires correction/review, not a guessed choice. Provider-choice UI is missing. |
| C9 — Stop a running operation | Open active operation → Cancel safely → wait for final state → read result | Apply may need rollback after cancellation. Restore cancellation is checked before file changes. “Cancel requested” is not “cancelled.” |
| C10 — Insufficient space or game running | Attempt change → read blocker → close profile's KSP OR free space outside manager → retry/resume review | Reserve 5 GiB plus working space. No automatic deletion. Other managed profiles may still be running independently. |

### D. Separate experiments from a known-good setup

| ID / intent | Typical order | Branches and desired endpoint |
|---|---|---|
| D1 — Make a fresh mod setup | Profiles → New → source → name → Clean → choose saves option → create/wait → selected new profile → queue mods | Stock game and owned DLC retained; source mods omitted. Saves copied only if chosen. |
| D2 — Experiment with current setup | Close source KSP → New profile → source → name → Clone → choose saves option → create/wait → change clone → play | Source files remain independent. Clone of unmanaged mods preserves them; does not turn them into CKAN-managed packages. |
| D3 — Use existing saves in another setup | Close source game → create Clean/Clone with Copy saves → wait → launch new profile | Copying into existing profile, later save sync, and save backup/restore are unsupported. Different mod setups may not support copied saves. |
| D4 — Cancel profile creation | Create → watch → Cancel → await cleanup/final result → return to existing setup | Incomplete creation is not a usable profile. Source remains retained. |

### E. Understand or undo a problem

| ID / intent | Typical order | Branches and desired endpoint |
|---|---|---|
| E1 — Game starts badly / crashes | Select affected profile → Diagnose → inspect relevant evidence → decide whether to change mods, restore, or consult publisher → retest | If game is still running, diagnosis is readable but changes/recovery require closing it. Error signatures are clues, not proven causes. |
| E2 — Inspect unknown files | Installed → unmanaged entries → compare diagnostic evidence → decide manual investigation outside manager | No automatic adoption/removal. UI must distinguish unmanaged from missing or broken. |
| E3 — Undo a successful change | Select same profile → Recovery points → choose before-change point → review saves/current-state warning → confirm → wait → inspect/launch | Existing mod/config state saved first; saves unchanged. Restoring clears pending queue. This side effect must be visible at confirmation. |
| E4 — Change fails / is cancelled | View final operation result → determine automatic rollback succeeded OR recovery needed → inspect/restore if needed → retry a fresh plan | Do not show a generic failure without saying which mod state remains. Keep failure and rollback outcome together. |
| E5 — App / machine interrupted | Reopen → inspect interrupted job/recovery-required state → close KSP → restore associated point → resolve fresh requests | Recovery-required flag is set for interrupted jobs with a recovery point. Interrupted operations without a point still need a clear outcome. Never auto-resume applying changes. |
| E6 — Need to undo a restore | Recovery points → choose point saved immediately before restore → confirm → wait → inspect | Return path applies to mods/configuration, not previous save contents. |

### F. Supporting actions

| ID / intent | Typical order | Branches and desired endpoint |
|---|---|---|
| F1 — Check status after leaving | Return/reopen → inspect active operation or latest activity → read completion/error → return to intended task | Frontend polling currently stops after a request error; reconnect/retry is a reliability gap. Job progress must remain reachable when details are dismissed. |
| F2 — Adjust appearance / inspect environment | Settings → change theme OR read CKAN availability/free space/selected folder → return | Independent of primary journey; should not lose current task. |
| F3 — Use another device | Open private manager route → choose serving-Mac profile → browse/review/diagnose or launch there | Browser path input addresses serving Mac, not phone. No game streaming or remote-local file upload feature. |
| F4 — Use an external AI client read-only | Start manager → configure MCP adapter → ask client to inspect/search/diagnose → use app for proposed file changes | Foundation only; integrated chat and autonomous modifications are deferred. |

## 4. State rules that change the available actions

| State | Can still do | Must block / clarify |
|---|---|---|
| No installation | Add an installation; preferences | Profile-specific browsing, inventory, diagnosis, launch need a valid installation today. |
| Unavailable selected folder | Choose available profile; add folder; retain records | No launch/change/diagnosis against absent files. Explain folder problem rather than catalog failure. |
| View-only external installation | Browse, inspect inventory, diagnose, launch; create independent profile | Install/remove/restore/refresh require managed profile. |
| Managed + idle | Browse, queue, resolve/apply, refresh, diagnose, recover, launch | Still enforce compatibility, space, isolation, and game-running checks. |
| Running KSP in target profile | Browse/read/diagnose; create Clean profile without saves from a running source | Mod writes, clone, copying saves, restore; duplicate launch. |
| Active manager job | Read active progress/logs, request cancellation, browse read-only | Concurrent operation; queue edits; launch. UI also blocks profile switching. |
| Pending queue | Browse, edit requests, resolve, launch old setup after warning | Queued does not mean installed. Do not hide a queue merely because user navigates away. |
| Resolved plan | Inspect full changes and evidence; explicitly Apply; leave/revise | Re-resolve after queue/profile/catalog changes or 30-minute expiry. |
| Recovery required | Read evidence/activity; select recovery point and restore | Ordinary mutation and launch; never silently clear the flag. |
| Connection lost | Understand last known state; reconnect/reload | No suggestion that operation is cancelled or completed just because UI disconnected. |

## 5. Ordering rules versus flexible order

**Required dependencies**

1. Select an installation/profile before interpreting its inventory, compatibility, queue, diagnosis, recovery, or launch.
2. Create an independent managed profile before modifying a registered external installation.
3. Queue requests → resolve → review complete dependency/cascade plan → explicitly Apply. Keep these distinct states even if they share one surface.
4. Save recovery point → execute changes → verify → declare success. Failure branches must report whether rollback restored the prior setup.
5. Choose recovery point → explain scope and queue clearing → confirm → preserve current state → restore.
6. Close target KSP and satisfy operation/storage/isolation guards before writes. Recovery required takes priority over launch.

**Flexible order and loops**

- Search, categories, collection, pagination, and compatibility filters can be combined and revisited.
- A user may queue directly from results or inspect releases/gallery/docs first.
- Inspect → back → inspect another mod should preserve exploration context.
- Users can start in Installed to understand or remove a mod; Browse is not always the start.
- Diagnosis can lead to recovery, a reviewed queue, an external publisher issue, or no change.
- Playing is an independent route, not the last step of a compulsory browse/install flow.
- Profile choice may precede exploration or be triggered by an attempt to change a view-only setup. If profile changes mid-discovery, compatibility must be recalculated and stale selections handled.

## 6. Expected actions that are missing

These are reasonable user intents to discuss, not approved features or promises.

| Intent | Current situation | UI implication to decide |
|---|---|---|
| Update one/all mods; downgrade directly | Remove then reinstall in separate reviewed plans | Never label a remove/install workaround as safe in-place upgrading. |
| Enable/disable a mod temporarily | Unsupported | Do not offer a toggle implying files remain installed and simply inactive. |
| Rename, duplicate with one click, archive/delete, relocate a profile | Creation/clone supported; lifecycle controls not implemented | Profile menu scope needs an explicit decision. |
| Relink a moved installation and preserve its identity | Add new folder or restore old folder; no relink operation | Recovery screen needs an eventual relink route if prioritized. |
| Browse before installing KSP | Current catalog endpoints require registered valid profile/version | Decide whether discovery should work without onboarding first. |
| Install a modpack / export or share setup | Unsupported | No import/export/share controls yet. |
| Manage manual mods | Read-only inventory only | Provide honest explanation, not a misleading remove action. |
| Back up saves / move saves / restore saves | Only optional copy at profile creation | Recovery wording must consistently distinguish mod setup from saves. |
| Clean old recovery points/cache; see storage breakdown | Unsupported | Free-space blocker currently requires action elsewhere. |
| Compare profiles or see changes since last launch | No comparison/diff view | Decide whether comparison is needed before adding dashboard content. |
| Pick among dependency providers | Resolver stops for ambiguous choices | Missing choice flow can interrupt otherwise simple installs. |
| Reliable reconnect and resumable review | Job state persisted; frontend polling/review resumption incomplete | Distinguish observing an existing job from restarting it. |
| Share logs / export diagnostic report | Evidence visible; no report-export workflow | Could help support without requiring permanent diagnostic navigation. |
| Launch flags, game streaming, flight control, Parts Studio, AI chat | Outside implemented manual manager; Studio/AI deferred | Keep these out of present navigation. |

## 7. What this tells us before choosing the UI

These are proposals to test against the journeys, not final layout decisions:

- The three main intentions are **play this setup**, **change this setup**, and **understand/undo a problem**. “Browse” and “Installed” are views within those intentions.
- Profile context is global and cannot become hard to find: it changes the meaning and destination of almost every action.
- Queue/review/progress is one continuous journey across browsing, installed mods, and recovery states. It should remain reachable without occupying permanent empty space.
- Details deserve on-demand space; compatibility, release, dependencies, and publisher evidence are useful during evaluation but do not all belong in every row.
- Diagnostics and recovery may be secondary in ordinary use, but become primary during a failure. A generic overflow menu alone is insufficient when recovery is required.
- Empty/no-installation/unavailable/running/recovery/connection states need purposeful screens or contextual guidance, rather than more permanent status widgets.
- The current restore confirmation omits that it clears the queue; the current failed-poll behavior can hide continuing work. These are action-sequence issues to resolve during the next pass.

## Evidence and validation limits

Mapped against `README.md`, `web/app.js`, `web/index.html`, `kerbal/engine.py`, `kerbal/server.py`, `kerbal/files.py`, `kerbal/mcp.py`, and `native/KerbalManager.swift` at the current source checkpoint. In this session, unavailable-installation recovery, profile switching, and catalog browsing were exercised in the interface; all 32 Python tests and the existing UI regression passed. This mapping is code inspection, not a usability study or fresh exercise of every listed journey. No queued mod changes were applied for the mapping task.
