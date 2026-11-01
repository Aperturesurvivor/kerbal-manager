# Chat permissions implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement task-by-task.

**Goal:** Composer permissions and durable inline approvals that control real validated profile mod changes.
**Architecture:** Run-owned typed requests → existing CKAN plan job → host policy/inline approval → existing apply/recovery job. Persist policy/actions in the existing Store; do not expand the model's filesystem authority.
**Tech Stack:** Existing Python stdlib, SQLite, vanilla JS/CSS and Swift wrapper; no dependencies.
**Spec:** docs/superpowers/specs/2026-10-31-chat-permissions-design.md

## Global constraints

- Default Ask; existing profiles are never automatically opted in.
- Full access is scoped to validated profile mod changes; all CKAN/recovery checks remain.
- Chat batches never adopt or clear the manual queue.
- Exact profile/action binding, atomic approval claims and no mutation replay after interruption.
- No credentials/log contents in cards/provider history; no real provider or game mutation for QA.

## Review focus

- Concurrent repeated approval across both servers cannot start two installs.
- Revocation during planning/queued application cannot grant automatic access.
- Existing manual requests and another profile remain untouched.
- Interrupted workers/jobs are reconciled without automatic replay.
- Long CKAN jobs, rejected metadata and stale plans show truthful terminal states.

### Task 1: Durable policies/actions and explicit-batch engine integration
**Files:** new kerbal/permissions.py and tests/test_permissions.py; modify kerbal/engine.py.
**Interfaces:** ChatActions.policy(profile), set_policy(profile,mode), begin(profile,requests,run,policy), get(id), list(profile), decide(profile,id,decision). Engine.validate_requests; plan(identifier,requests=None,context=None); apply(plan_id,context=None,authorize=None). Job context carries chatAction; chat plans bypass only the manual queue comparison/clearing and require coordinator authorization.
- [x] Write failing fixtures for policy defaults/idempotency, new additions/full/removal gates, exact approval/profile binding, concurrent replay, revoked grants, stale plans, isolated queues and interrupted work.
- [x] Implement policy/action state machine, job reconciliation and engine boundaries; run focused and full Python tests; commit.

### Task 2: Conversation-owned requests and HTTP contracts
**Files:** kerbal/assistant.py, kerbal/conversations.py, kerbal/server.py; tests/test_conversations.py and tests/test_http.py.
**Interfaces:** Assistant.run optional trusted request_change callback; Conversations captures policy and requests, starts an action after a successful turn, and returns policy/actions with thread. CSRF POST assistant/permission {profile,mode}; assistant/decision {profile,action,decision}. No model permission-setting tool.
- [x] Reproduce missing behavior with provider fixtures and HTTP authorization tests.
- [x] Integrate run-owned batches, cancellation and action state without legacy queue effects; verify restart/history/profile behavior and commit.

### Task 3: Composer picker and persistent transcript cards
**Files:** web/index.html, web/app.js, web/workspace.js, web/controls.js, web/styles.css; tests/test_workspace.cjs and relevant UI tests.
**Interfaces:** Composer profile-bound permissions; trusted action cards attached to their originating run. Poll active actions independently of provider runs; refresh inventory after terminal jobs. Existing custom menu gains option descriptions. Manual Install calls the same coordinator once; normal additions apply automatically, exceptional changes prompt beside the mod. Remove the top Review changes affordance while preserving old queued data.
- [x] Write failing renderer/interaction tests for permission defaults, card states/actions, no legacy Chat queue jumps and stale-profile responses.
- [x] Implement compact mode picker, details/Allow once/Decline cards and action polling; run Node checks, rendered keyboard/scroll/reload checks and commit.

### Task 4: Review, deploy and record
- [x] Run full suites, syntax and diff checks; one independent whole-change review required by executing-plans.
- [x] Verify fixture automatic apply/approval/decline/reload/duplicate/revocation; no real provider call or user game mutation.
- [x] Check free disk, build/sign native update, deploy idle without changing user policies/settings/profile data, verify exact private routes and native UI.
- [x] Record evidence/limits and project context, push, verify clean/unpushed state and preserve local artifacts before checkout cleanup.

### Task 5: Installed game version storage management (user steering)
Extend Settings → Installed game versions with cached version logical sizes, profile references, external-source labels and explicit deletion confirmation. Delete only validated Vector-owned bases under the cross-server operation lock; preserve independent profiles/saves/source games, reject unsafe paths, and make repeated deletion a no-op. Verify with owned fixtures, never delete user game data for QA.
