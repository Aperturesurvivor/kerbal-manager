# Simplified Manager Implementation Plan

Status: paused before UI implementation to map user actions and sequences at Josiah’s request.

**Goal:** Replace the busy three-column interface with the approved single workspace.
**Architecture:** Keep the Python API and vanilla JavaScript operation flows. Replace the HTML shell, list rendering, and CSS; expose secondary tools through disclosures/dialogs.
**Tech stack:** Existing Python standard library, JavaScript, CSS, AppKit/WebKit. No dependency changes.
**Spec:** `docs/superpowers/specs/2026-10-29-simplified-manager-design.md`

## Constraints and review focus

Preserve queued requests, explicit dependency review/apply, recovery, publisher credits, and light/dark modes. Verify unavailable installations, view-only installations, queued rows, completed/failed operations, and narrow screens. Keep Parts Studio and AI deferred. Implement in this chat as authorized; no delegation.

## Tasks

- [ ] Add a failing real-renderer test for list rows and a queued mod's disabled queue control. Run `node --test tests/test_workspace.cjs` and confirm the new assertion fails.
- [ ] Replace `web/index.html` with compact header, two-tab navigation, main workspace, on-demand details, and contextual review bar. Update `chrome`, `discover`, `renderCatalog`, `card`, and secondary menus in `web/app.js`; retain existing API endpoints and operation review.
- [ ] Replace `web/styles.css` with shared monochrome tokens, compact controls, open list rows, responsive details/dialogs, and accessible keyboard focus states. The reference is the approved generated concept; real catalog content and publisher artwork take precedence over its illustrative content.
- [ ] Run Python suite, Node rendering tests, JS syntax check, native build/signature. Inspect desktop and narrow interface, search, details/gallery/version, queue review, profiles, settings, and diagnostics without applying queued mods. Compare screenshot against the concept.
- [ ] Install verified bundle with idle-backend check, commit/push, update project record, verify clean/no unpushed work, and remove the temporary checkout after preserving any necessary local artifacts.
