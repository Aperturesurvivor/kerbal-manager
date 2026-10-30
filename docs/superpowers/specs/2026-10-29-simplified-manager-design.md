# Simplified Kerbal Manager

Status: single-workspace approach approved by Josiah on October 29, 2026; detailed UI decisions await the requested user-workflow map.

## Intent

Josiah asked to dramatically simplify the busy interface, strip it to bare essentials, and rearrange it for an excellent user experience. Continue the existing dependency-free Python/vanilla JavaScript/native Mac app. Preserve real CKAN planning, explicit apply review, profile isolation, recovery protections, and saved state.

## Approaches

- Recommended: one workspace with Browse and Installed tabs. Details open only on selection. This gives the primary task the whole window.
- Alternative: a persistent list/detail split. Faster inspection between mods, but retains more visible chrome. No selection has been recorded yet.

## Proposed design

One compact header contains the wordmark, profile selector, overflow menu, and Launch KSP. The workspace contains Browse/Installed tabs, search, a Filters disclosure, and a quiet Popular/All collection choice. Present mods as simple rows with name, one-line description, version, and a clearly labeled queue action. Keep publisher artwork and credits inside on-demand mod details.

Remove the permanent sidebar, hero banner, permanent inspector, repeated status labels/counts, and visible category-button row. Move profile management into the profile selector. Put diagnostics, recovery, catalog refresh, appearance, and activity behind the menu. Keep failures and unavailable profiles explicit when they affect the task.

Show a single contextual Review changes bar only when the active profile has queued changes or an operation needs attention. Queuing never applies changes. The dependency plan and Apply confirmation stay explicit; operation progress and cancellation remain accessible. Filter state, empty results, view-only profiles, unavailable installations, and keyboard/mobile use must remain understandable.

Use the existing monochrome light/dark palette, system fonts, modest borders, minimal icons, and ample space. The generated browse concept is illustrative: production names, versions, installed states, artwork, and queue counts must come from the actual API. No generated icons replace credited publisher artwork.

## Scope and verification

This is an interface simplification, with no new dependencies or CKAN behavior changes. AI, Parts Studio, upgrades, and public release remain deferred. Check browse/search/filter, details/version choice, queue/review, Installed/removal, profile switching, unavailable folders, and operation visibility. Verify the rendered desktop and narrow layout against the accepted concept before installing the redesign.

Concept: `/Users/josiahwilson/.codex/generated_images/01a18b4d-9ef0-7ad1-8d6b-07c384276d07/exec-7a9cbd45-bea9-43ab-b190-9a2e93286a80.png` (local preview, not a production asset).
