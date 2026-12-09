# Profile-sidebar clickable prototype

October 29, 2026. Josiah requested a localhost prototype of the profile-as-project sidebar before implementing the integrated AI experience. This extends the earlier standalone Kerbal design probe using its existing monochrome styles and sample flows. It does not replace the production `web/` interface.

## Run

```sh
python3 server.py
```

Open `http://127.0.0.1:8910/` on the Mac running the server. It binds only to loopback. On another device connected to Josiah’s Tailscale network, use the private preview at `/kerbal-prototype/` on the serving Mac's Tailscale hostname, with the trailing slash. Tailscale Serve proxies that path to port 8910; the Mac and preview server must remain running. This replaces the older prototype route to port 8907 and leaves production `/kerbal` unchanged. The server allows only preview files and never lists directories.

## What to click

- Select Exploration, Stock +, or Test range in the left sidebar. Selection is highlighted; the installed list, pending queue, configuration tools, and Play confirmation use that profile.
- Use the centered Installed, Browse, and Configuration tabs in the header. The assistant composer appears below every page. Settings → Chat shows or hides the assistant; this preference survives refresh. Configuration contains diagnostics and recovery. Each profile remembers its current view, searches, category, diagnosis state, and scroll position while switching during this session.
- New profile creates a browser-only sample setup and selects it immediately. Empty profiles offer Browse mods.
- Press and drag any profile row to reorder it; no drag handle is required. Neighboring rows slide into their prospective positions while the dragged row follows the pointer, then settles into its slot on release. No insertion line is used. The order is saved in this browser. Alt+Up/Down reorders a focused row; Escape or dropping outside the list cancels a drag.
- Right-click a profile, press Shift+F10, or use its options button to Duplicate, Rename, or Delete. Duplicates copy installed mods/configuration into an independent profile next to the source, with empty queues/history. Delete asks for confirmation and switches to a neighboring profile if needed. The last remaining profile cannot be deleted.
- Play remains available on every profile page and opens a profile-specific simulation dialog. The redundant profile heading and bottom status bar are removed; a Review changes button appears beside Play when the selected profile has queued changes.
- Browse, mod details, sample queues, recovery, settings, and theme controls are clickable. At narrow widths, Toggle profiles opens a drawer; choosing a profile or pressing Escape closes it.
- Profile selection, header navigation, Browse categories, and mod-detail tabs share a persistent sliding highlight. The profile pill and its curved connection move as one surface. Movement takes 360ms with an ease-out curve; reduced-motion preferences disable transitions, and resizing immediately realigns the highlight.

All sample versions, sizes, dependencies, diagnostics, and install/recovery outcomes are illustrative. Browser state uses a separate `kerbal-profile-sidebar-v1` localStorage key. No game folders, real manager API, mod downloads, model provider, or external network calls are connected. The assistant uses scripted replies and navigates the normal pages: asking for visual mods opens Browse filtered to Visuals, using the same catalog cards and actions as manual navigation. Conversations and drafts stay separate for each profile during the session and clear on refresh. Preview state is stored separately for each browser/origin, so localhost and Tailscale do not share sample profiles. There is no separate Chat page, side pane, or live model connection. This is a throwaway interaction prototype, not a claim that these simulated behaviors match every production backend constraint.

## Verification

JavaScript syntax passed. In-app-browser checks exercised profile selection, separate inventories/queues, returning to a profile's Browse state, profile-specific Play, creating a clean sample profile, empty state, demo reset, light/dark switching, and mobile drawer selection at 390×844 without horizontal overflow. The preview was also inspected at desktop width. No new dependencies or generated media are required.

The persistent local preview is a copy outside the temporary checkout; deleting the verified source checkout does not stop it. To stop a foreground run use Ctrl-C. The session's detached preview PID is recorded beside the runtime copy in `.server.pid`; check the process identity before stopping it.

Latest layout checks: centered desktop header, no repeated profile heading/footer, Configuration/diagnostics navigation, and mobile header at 390×844 with queued changes. Review remained accessible; test requests were removed afterward without applying them or resetting user-created sample profiles.


## Compact style pass

The workspace now uses an 800px maximum content width, including search, rather than stretching across the window. Dark mode uses softer charcoal surfaces, quiet dividers, rounded segmented navigation, capsule buttons, rounded fields/dialogs, and compact rows. An empty profile omits the unused search/table headers and offers one Browse action. Populated profiles retain search, mod details, versions, and removal actions. Recovery remains under Configuration.

The design adapts [Apple's rounded-control guidance](https://developer.apple.com/videos/play/wwdc2025/310/?time=931) and Josiah's request for an Apple/ChatGPT-like agent-workspace feel; it does not claim to reproduce native Liquid Glass or a current ChatGPT screen exactly. No AI integration was added in this pass.

Verified 800px list/search widths at 1920×1080, compact empty state at 1280×900, populated-list search, Browse/mod-details navigation, light/dark, and 390×844 mobile with no horizontal overflow. Console warnings/errors were empty. Existing sample profiles and queues were preserved; no install/apply actions were performed.

Selection-motion checks exercised profile switching, Installed/Browse/Configuration, Browse categories, and Overview/Dependencies/Versions. Browser inspection captured an intermediate transform followed by alignment with the selected control. At 390×844, the highlight followed a category onto the second row without horizontal overflow. Mod-detail tab focus stayed on the clicked control. Reduced-motion support was reviewed in CSS; system preference emulation was not available in this browser tool.

## Profile organization and icon

The sidebar now uses a simple rocket SVG without a surrounding tile, shared with the favicon. Settings omits the promotional subtitle and describes appearance as “Light or dark mode.”

Verified full-row pointer dragging, order after reload, active-profile/page preservation, keyboard reorder, out-of-list cancellation, right-click and keyboard menus, duplicate/rename, delete cancellation, and active-profile deletion using a disposable duplicate. Existing profiles were preserved and the test duplicate removed. At 390×844, the options menu stayed inside the viewport with no horizontal overflow. Touch pointer handling is implemented, but physical touch input was not available for testing. JavaScript syntax/diff checks passed; browser warnings/errors were empty. This remains a browser-only prototype; no game data changed.

Live sorting refinement: verified drag commits, selected-profile/page preservation, and cancellation outside the sidebar. Neighboring rows and the connected selection use the same 280ms easing; reduced motion disables transitions.

## Persistent assistant experiment

The assistant is visible by default and toggleable in Settings. It stays below Installed, Browse, Configuration, and Diagnostics; there is no separate Chat tab. The original fading overlay has been replaced by the bottom-drawer experiment below. No live model or network requests are connected. Play remains available.

Verified Chat navigation, typed messages and sample replies, separate per-profile threads/drafts, shared mod cards, hiding the active Chat page, and the saved visibility preference after reload. The four-tab picker and composer fit at 320×844 without horizontal overflow. The exact Tailscale URL loaded with its CSS, JavaScript, and icon, and Chat navigation worked there without browser warnings/errors. Only `/kerbal-prototype` changed in the existing Serve configuration. No physical remote device was available for testing.

Chat input refinement: the composer uses the sidebar surface color, with no border or focused outline. Send uses a rocket icon with the existing accessible button label. Verified color equality in both themes, focused outline removal, message submission, and clear browser logs through the Tailscale URL.

## Reload/layout regression

Selection geometry is rechecked after load, font readiness, and control/track size changes. Dynamically rendered selectors are observed too. Unchanged destinations leave in-flight selection animations alone, and drag previews retain control of their own movement.

To run the delayed-layout regression, start `python3 -m http.server 0 --bind 127.0.0.1 --directory prototypes/profile-sidebar` from the repository root, then open `/tests/selection-layout.html` on the printed local port. It loads the real prototype in an iframe and changes row/tab dimensions after startup without a window resize. Expected: **PASS**, with both highlights matching their selected controls within one pixel. The normal preview server does not expose this test file.

The fixture failed before the fix (26px profile and 19.68px navigation error) and passed afterward with zero error. The Tailscale page was inspected in native Safari after reload. Selection animation, dynamic Browse filters, and drag/reorder were checked in the in-app browser; browser warnings/errors were empty. Safari’s exact intermittent startup trigger was not isolated beyond the stale geometry shown in the reported and live page; the regression covers late layout changes that previously left those measurements stale.

## Bottom-drawer experiment — October 30, 2026

Replies and the composer share one rounded sidebar-colored surface. Sending opens the latest exchange; Collapse conversation returns to just the input, and its up-chevron reopens the exchange. Expand conversation reveals the full session history in the same drawer; Show latest exchange reduces it again. Escape from inside the assistant steps from expanded to latest to collapsed. Each profile remembers its drawer state during the session. Settings still hides the entire assistant.

The drawer reserves its height as a flex sibling of the page scroller. It has no message overlay, upper fade, wheel forwarding, or history modal. Its height animates over 280 ms (disabled for reduced motion). Conversation overflow scrolls inside the bounded panel, while Browse/Installed/Configuration scroll above it. The composer retains its outline-free field and rocket Send button. Asking for visual mods still navigates the normal Browse cards rather than duplicating results inside chat.

Verified through the exact private Tailscale URL at 1280×900 and 390×844: message submission, latest/full/collapsed states, keyboard Escape, profile-specific threads/drafts, page navigation, Settings visibility, light/dark appearance, no horizontal overflow, and composer remaining in the viewport. Browse scroll stayed at 481px through sending, collapse/reopen, expansion, and scrolling full history. Expanded history showed all six test messages, while latest showed only the newest pair. The page scroll boundary met the drawer boundary without overlap. The existing delayed-selection-layout regression passed with zero error. JavaScript syntax/diff checks passed and browser warnings/errors were empty.

Replies are still scripted. Physical touch scrolling and on-screen phone keyboards need user playtesting. Existing sample profiles and queues were preserved; no install/apply actions or game changes were made. The compact/expanded presets are an experiment for evaluating the interaction, not a finalized layout.

### Resizable drawer

Drag anywhere on the top edge or conversation header (outside its buttons) to change height. The drawer follows the pointer without easing lag; normal expand/collapse controls keep their animation. Manual resizing shows the full conversation and remembers the chosen height per profile for this session, including collapse/reopen and new messages. Preset expand/latest controls reset the manual size. Dragging almost closed collapses it. Escape, pointer cancellation, or window blur cancels a drag.

The top edge is also a focusable separator: Up/Down adjust by 32px, Home collapses, and End grows to the limit. Height is bounded to leave at least 120px of workspace below the header while keeping the composer visible; viewport changes clamp the displayed size.

Verified pointer dragging from the edge and header at 1280×900, 216→376→276px sizes, remembered size after collapse/reopen and profile switching, keyboard adjustment, maximum 567px with 121px of page area, and dragging open from collapsed to 300px. At 390×844 the existing large size clamped to 485px with 120px of page area, then dragged down to 245px without horizontal overflow. JavaScript syntax and diff checks passed; live browser warning/error logs were empty. Physical touch and phone keyboards remain untested.
