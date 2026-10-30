# Integrated Kerbal Workspace Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans to implement task by task in the current session. Steps use checkbox tracking.

**Goal:** Deliver the approved sidebar/drawer UI as a working local manager with Configuration, review/progress and integrated AI.
**Architecture:** Reuse the prototype shell/motion and existing Python engine/API. Add draft/lifecycle operations, then replace simulated UI data with real API adapters. AI calls the same narrow operations through the backend; Apply remains a human control.
**Tech Stack:** Python standard library, SQLite, existing CKAN CLI, vanilla JavaScript/CSS, existing AppKit/WebKit wrapper.
**Spec:** ../specs/2026-10-30-integrated-workspace-design.md

## Global Constraints

- No new dependencies. Preserve actual version detection, view-only sources, independent copies, 5 GiB headroom, CSRF/origin/owner guards and all existing game data.
- Preserve accepted sidebar, picker, resizable drawer and compact styles; no Image Gen or visual redesign needed.
- Do not replace the running production service until a separate development build is verified and the backend is idle.
- AI cannot Apply/restore/launch or read arbitrary files. Credentials stay server-side.

## Review Focus

- Unconfigured/unavailable/archived profiles must not become writable or lose their saved requests.
- Failed/cancelled copy keeps the original draft identity and never overwrites a target.
- Profile changes and async results must not cross-contaminate catalog, review or chat.
- Disconnected job polling retries observation of the same job without resubmitting mutations.
- Model tool requests are validated and bounded; provider errors do not masquerade as successful game operations.

### Task 1: Profile Configuration and lifecycle
Files: kerbal/engine.py, kerbal/server.py, tests/test_profiles.py.
- [x] Add tests for draft creation/configure success/failure, archive/restore, rename/order, busy-state restrictions.
- [x] Add draft_profile(name), profile_record(id), configure via create_profile(..., target_id=None), edit_profile, order_profiles, archive/restore.
- [x] Expose authenticated API routes and bootstrap configuration state without changing existing profile semantics.
- [x] Run the engine and HTTP suites, inspect diff, commit.

### Task 2: Integrated real interface
Files: web/index.html, web/styles.css, web/app.js, web/workspace.js, web/icon.svg, tests/test_workspace.cjs.
- [x] Port the approved shell and reusable motion/drag/drawer helpers.
- [x] Adapt real catalog/detail/gallery, installed/unmanaged, draft Configuration, queues/review, jobs/reconnect, diagnosis/recovery and launch to the same shell.
- [x] Keep profile views/drafts isolated and latest-operation progress reachable. Restore archived profiles in Settings.
- [x] Update meaningful renderer tests; run syntax, Python and Node suites; inspect browser desktop/mobile and light/dark.
- [x] Commit after all manual paths are functional.

### Task 3: Integrated AI
Files: kerbal/assistant.py, kerbal/server.py, web/app.js, tests/test_assistant.py, README.md.
- [ ] Complete secure OpenAI key provisioning and confirm local runtime destination.
- [x] Verify current official Responses API/model/tool contracts before coding the provider adapter.
- [x] Add bounded read/navigation/queue tools, per-profile context and explicit shared UI effects, with no model Apply capability.
- [x] Test injected/malformed tool arguments, provider failures, profile races and no arbitrary path/log disclosure using fixtures.
- [ ] Verify a real request only after key provisioning; do not claim otherwise.

### Task 4: Delivery
Files: README.md, source docs and retained runtime/package.
- [x] Verify separate development service against real read-only data and synthetic write fixtures, preserving the existing queue.
- [x] Build native app using existing build workflow and verify package/signature.
- [x] Update the private preview/integrated service only after checking no active operation; retain rollback copy.
- [x] Commit/push owned files, record project outcome, verify source clean/pushed and retain a runtime outside the temporary checkout.


## Execution evidence — October 30, 2026

- Completed profile engine/API, real workspace and bounded Responses adapter without new dependencies. Credential provisioning and a live provider call remain pending: the first secure picker did not return a confirmed selection; no key was created or written.
- Final checks: 49 Python tests, 10 Node UI regression tests, JavaScript syntax and diff checks pass. Native package built with the existing workflow and passed strict signature verification. It is retained outside the temporary source checkout; it was not installed/launched.
- Browser: real catalog/details/gallery, installed inventory, Configuration, completed operations and persisted review at the exact private `/kerbal-next/` URL. Desktop and 390×844 light/dark layouts show no horizontal overflow; fresh warning/error logs are empty. The light drawer has an inset one-pixel edge without a diffuse outer shadow.
- Synthetic writes: created/configured a named draft at detected 1.8.1, reviewed required ModuleManager versus requested Waterfall, installed fixture files, injected failure and verified rollback, restored recovery, renamed/reordered/archived/restored the profile. No real-game Apply was submitted. Exploration retains Community Category Kit and the existing TweakScale request; real CKAN resolved that request without approving installation.
- Delivery: private `/kerbal-next/` forwards to loopback 8912 from a retained runtime. Five static assets match exactly over HTTPS; bootstrap is authenticated. Comparing Serve JSON after removing only the new handler proves all other private routes unchanged. Production `/kerbal/` and the installed native app remain unchanged. The beta is the deliberate promotion boundary while live AI setup is pending.
- Validation limits: physical touch, phone keyboard, actual remote-device reachability, live OpenAI response and gameplay remain unverified.

## Independent final review and rulings

The required read-only reviewer found four Important issues and no Critical/Minor findings. All four were fixed in one pass with reproducing regressions: preserve assistant connection metadata on profile switch; stop old-profile assistant effects across awaited refresh/navigation; keep completed jobs and current used/expired plan reviews reachable after reload; refresh idle game state so Play re-enables after external exit. Additional tests cover queue-only AI effects and provider failure after a completed queue effect. Each reproducer failed before its fix and passed afterward. No finding remains deferred; key provisioning is a user credential-flow dependency rather than a claimed completed API test.


## In-app connection setup follow-up — October 30, 2026

At the owner’s request, added Settings → AI connection with an OpenRouter/OpenAI selector, model ID, masked key input, Save and Remove saved key. This replaces reliance on the Codex destination-confirmation form, which returned immediate declines without appearing to the owner. No connector-created key was produced. The owner supplies a key directly in the app; live provider verification remains pending.

The authenticated/CSRF-protected endpoint saves atomically outside the project with mode 0600, refuses symlink/hard-link targets, validates fixed providers/models/header-safe keys, and returns metadata only. Provider/model/key are frozen per assistant request, and changes are blocked during an active request. Blank-key updates retain the same-provider key; switching providers requires its key. The form clears after saving and never repopulates saved credentials.

Verification: 54 Python tests and the existing 10 UI regression tests pass. Browser fixture checks exercised save, blank-key model changes, provider switching and removal without a real provider request. The exact private beta URL shows the controls in light mode at desktop and 390×844 with no horizontal overflow, a reachable Save button and no warning/error logs; fixture dark mode was inspected. Runtime and retained native package were updated; package signature passes. Production and installed Applications copy remain unchanged. The real queue was preserved and no real key was present at deployment.
