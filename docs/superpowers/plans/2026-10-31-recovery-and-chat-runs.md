# Recovery coverage and durable chat runs implementation plan

> **For agentic workers:** Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Close unsafe recovery gaps, then make profile conversations and assistant activity survive reloads with safe cancellation and duplicate-request handling.

**Architecture:** Extend the Python stdlib manager and SQLite store. Version recovery coverage explicitly and reject unprotected CKAN targets before execution. A durable conversation/run service wraps the existing bounded assistant, while the vanilla JS interface polls run events and retains per-profile drafts.

**Tech Stack:** Python 3.10+ stdlib, SQLite, vanilla JavaScript, existing macOS WebKit wrapper; no dependencies.

**Spec:** [Approved capability sketch](../../agent-harness-capabilities.md), with the user's subsequent request to proceed. This plan covers its first two increments; automatic runtime/gameplay tests remain opt-in future work.

## Global constraints

- CKAN remains the resolver and installer; the agent cannot Apply, restore, launch, access arbitrary files or credentials.
- Preserve source installations, existing profiles/saves, API settings and historical recovery points.
- Reserve 5 GiB of free disk headroom; no automatic cache deletion.
- Steam authentication stays in Steam. AI connection remains application-wide in Settings.
- No new dependencies, SDK, framework, public exposure or changed private routes.
- New follow-up requirement: future Chat mod references hydrate shared cards from exact CKAN identifiers; context uses live tools plus bounded conversation, with later sourced summaries and editable preferences. This increment persists history but does not fabricate a summarizer.

## Review focus

- CKAN targets beyond recovery coverage must fail before downloads/writes; absent new roots and legacy snapshots must restore differently.
- A changed Ships/config file, malicious path or nested symlink must not evade preflight or escape a recovery operation.
- Repeated POSTs, reconnects and backend restart must not duplicate messages, tool effects or model runs.
- Stop during a blocked provider request must prevent any later tool dispatch and retain already-completed effects.
- Late responses and persisted context must remain tied to the original profile; unconfigured/offline submissions must preserve drafts.

### Task 1: Cover recoverable CKAN destinations and reject the rest

**Files:** `kerbal/files.py`, `kerbal/engine.py`, `tests/test_recovery.py`, `tests/test_manager.py`.

**Interfaces:** Extend recovery roots to GameData, CKAN, settings.cfg, PartDatabase.cfg, Ships, Missions, Tutorial and Scenarios. Write `.vector-recovery.json` with schema version 1 and exact covered roots. `stage_restore(profile_root, snapshot_root)` reads that manifest; legacy snapshots retain four-root behavior. `Engine.check_recovery_coverage(profile, changes)` checks exact release install directives and removed packages' registered paths. Reject GameRoot/unknown/traversal targets before Apply; repeat inside the execution approval callback. Extend `profile_fingerprint(root)` and isolation checks to all covered roots.

- [x] Write regressions for restored Ships content/new Missions removal, preserved saves, legacy extended-root preservation, symlinks, fingerprint drift and unsafe install/removal targets. Run focused tests and observe failures.
- [x] Implement versioned coverage, bounded path checks, disk accounting and complete rollback for those roots.
- [x] Run all Python tests; inspect results and commit this independently useful recovery change.

### Task 2: Durable profile chat and bounded observable runs

**Files:** Create `kerbal/conversations.py`; modify `kerbal/assistant.py`, `kerbal/server.py`, `web/app.js`, `web/workspace.js`, `web/index.html`, `web/styles.css`; add `tests/test_conversations.py` and relevant HTTP/UI regressions.

**Interfaces:** `Conversations(engine, assistant)` exposes `thread(profile)`, `start(profile,text,request_id)`, `get(run_id)` and `cancel(run_id)`. Runs persist status/activity/effects and associated messages in the existing Store. Atomic request creation binds the request ID to its parameter digest; repeats return the same run, mismatches fail. Workers serialize assistant calls across backend processes; no mutation replay after restart. `Assistant.run(..., progress=callback, cancelled=callback)` checks cancellation before/after provider requests and before each tool, returning completed effects on cancellation/partial failure. Keep legacy synchronous endpoint for compatibility.

HTTP: authorized GET `assistant/thread?profile=…`, GET `assistant/runs/<id>`; CSRF-protected POST `assistant/runs` with profile/text/requestId; POST `assistant/cancel` with run. No client-submitted system/tool history. Render local persisted history, public activity and Stop; reconnect observes the existing run. Drafts persist locally and clear only after accepted submission. Send last 16 messages, each at most 4000 chars, to provider. Retain full local history; expose a bounded display window with older-message count.

- [x] Write failing behavior tests for durable history, idempotency, concurrent callers, cancellation, completed effects, invalid provider output, restart reconciliation, profile isolation and request authorization.
- [x] Implement server run service and activity/cancellation in the existing assistant loop.
- [x] Write failing UI regressions for reconnect, late-profile effects and draft preservation; implement the polling/Stop flow.
- [x] Run all Python and Node tests; commit the complete chat increment.

### Task 3: Browse cards and consistent controls

**Files:** `web/app.js`, `web/controls.js`, `web/index.html`, `web/styles.css`, `kerbal/server.py`, `tests/test_workspace.cjs`, `tests/test_controls.cjs`, `tests/test_http.py`.

**Interfaces:** `catalogCard(mod)` renders one reusable card using a same-origin manifest image, publisher credit, title, description, release and existing Add/Installed/Queued state. Cards retain inline expandable details in the catalog grid. Search keeps its keyboard shortcut but removes the visible ⌘K hint. Installed inventory remains compact, with removal controls aligned. Later user steering adds a stationary side filter rail/search, compatibility toggle switch, and custom in-app select popups/checkbox styling throughout forms. At narrow widths a Filters button opens the rail as a popover.

- [x] Add behavior checks for cards with/without artwork, installed/queued actions, expanded detail identity and search hint removal; observe the missing behavior.
- [x] Implement a responsive rounded grid with consistent image frames, credited real artwork and a restrained fallback; preserve existing catalog filters, paging and detail interactions.
- [x] Run all Node checks and validate desktop/mobile rendered interaction; commit the card change independently.

### Task 4: Review, installed app verification and handoff

**Files:** README, capability sketch, build number and retained runtime documentation.

- [x] Run Python/Node suites, JS syntax, diff hygiene and dependency/credential boundary review; perform one independent final code review using executing-plans review instructions.
- [x] Check free space, build and signature-verify the native app. Preserve current installed bundle and local state; deploy only while manager jobs and assistant runs are idle. Update retained beta runtime and installed app without altering other routes.
- [x] Exercise Chat history/reload, activity/Stop, profile isolation and ordinary Mods/Config in the rendered interface with disposable fixtures; avoid real mod changes and unrequested provider spending.
- [x] Update current docs and private project context, commit/push exact owned changes, verify clean/pushed branches and preserve generated/local-only artifacts before checkout cleanup.

### Task 5: Publisher images, horizontal cards and filter layout (later user steering)

**Files:** `media/catalog.json`, `media/curseforge-main-images.json`, `media/README.md`, `web/app.js`, `web/styles.css`, build number and README.

- [x] Use the user-requested smaller research sub-agent to verify and download exact-project CurseForge main images, preserving credits/evidence and excluding mismatched legacy projects/placeholders.
- [x] Validate 28 main-image raster assets, source keys and content hashes, store them separately from the unchanged 113-image gallery, and retain partial-coverage notes. No artwork is bundled into source.
- [x] Put the Mods view picker in the title row, remove unnecessary subtitle/stacked-row space, tighten card text, and use contain framing so whole images remain visible. Browser geometry confirms roughly 90px less top space at 1280px without horizontal overflow.
- [x] Replace the interim grid with equal-height horizontal cards, contained square thumbnails, short summaries and theme-aware Add emphasis. Use CurseForge category labels mapped from CKAN metadata, a compatibility toggle, and an outer workspace scroller with pinned heading/search/filters. Omit the separately proposed version filter after user correction.
- [x] Verify and install builds 21 and 22 with idle operations, preserved records/settings and exact private-route asset parity; record final tests and handoff.

## Execution ledger

Pre-flight: Task 1 and Task 2 share Engine/Store but use distinct record kinds; Task 2 does not call Apply or alter recovery state. Task 3 consumes both and must not restart active operations.

Ruling: Reject GameRoot writes initially rather than backing up the entire game or risking saves — complete coverage for known CKAN directory targets is practical; arbitrary game-root recovery needs a later touched-file journal. Cost: some CKAN packages remain blocked with an explicit explanation.

Ruling: Use durable activity polling in this increment rather than provider token streaming — this proves reconnect/cancellation with the current Responses adapter and no new dependency. Cost: final answer text appears when the model turn completes; public tool activity is live.

Ruling: Start with persisted history and a bounded recent provider window; sourced conversation summaries and shared mod-reference cards remain the next increment. Cost: older discussion is saved but is not automatically recalled by the model yet.


## Final verification and follow-up

- Build 20 installed and strict-signature verified. Native launch, card browser and custom menu observed. Both private routes serve source-matching HTML/JS/CSS and authorized chat endpoints after an idle backend restart; all five stored profile records (three active) and all other records matched, as did AI configuration metadata.
- 92 Python and 49 Node tests pass. Independent review identified three Important findings: unsafe `as` destination components, missing second recovery staging reserve, and stale chat/cancel responses. Each was reproduced RED, fixed, and verified GREEN. No Critical or Minor findings remain from that review.
- Desktop 1280×900 and mobile 390×844 fixtures verify history/draft persistence, reload followed by Stop, profile isolation, custom popup keyboard/focus behavior, light/dark cards and stationary filters/search. At the normal 721px browser width, a compact Filters control keeps cards 388px wide without horizontal overflow. Real beta browser warning/error log is empty.
- No real provider request, CKAN package change, malicious archive install or KSP launch was submitted. Actual backend restart/native/deployed checks are complete; physical mobile, screen reader and gameplay qualification remain unperformed.
- Follow-up requirements: hydrate shared cards from exact mod references in Chat; add sourced context summaries/retrieval and editable preferences. Save/craft transfer between profiles stays post-MVP, with copies, conflicts and compatibility checks protecting originals.


Build 22 final UI: 97 Python and 50 Node checks pass. Desktop 1280px cards measure 142px each with 112px square thumbnails; at 390×844 they measure 104px with 64px thumbnails and no horizontal overflow. Wheel input at x=1260 advances the outer main scroller by 720px while filters/search remain at y=165/166. Category selection changes Popular100 results to 32 Parts Pack matches; Clear all resets categories, compatibility and collection. Actual private-route 390px popover, inline expansion, light Add emphasis and clean browser console observed. Installed build22 strict signature and record/config preservation pass; source assets match both private routes.

Ruling: Use CurseForge category labels with a disclosed local CKAN-tag/description mapping — CKAN has no authoritative CurseForge category assignments. Cost: category membership may differ from CurseForge; never claim exact imported classifications.
Ruling: Final user steering replaces the interim square grid with horizontal cards and removes game-version search — retain square thumbnails, compatible-only switch, equal heights and outer scrolling. The temporary version-filter implementation was removed before shipping.

Final polish: removed closed-card outlines and gave the sticky heading/search continuous opaque backing, including top-padding and rounded-corner gaps. Verified an expanded EVE card scrolling799px underneath with no content leak-through; closed-card border0px. This is a static-asset patch to build22, with signatures refreshed and no backend restart.
