# Profile-sidebar clickable prototype

October 29, 2026. Josiah requested a localhost prototype of the profile-as-project sidebar before implementing the integrated AI experience. This extends the earlier standalone Kerbal design probe using its existing monochrome styles and sample flows. It does not replace the production `web/` interface.

## Run

```sh
python3 server.py
```

Open `http://127.0.0.1:8910/` on the Mac running the server. It binds only to loopback. Localhost does not work from another device; no LAN or Tailscale route was added. The server allows only the preview files and never lists directories.

## What to click

- Select Exploration, Stock +, or Test range in the left sidebar. Selection is highlighted; the installed list, pending queue, configuration tools, and Play confirmation use that profile.
- Use the centered Installed, Browse, and Configuration tabs in the header. Configuration contains diagnostics and recovery. Each profile remembers its current view, searches, category, diagnosis state, and scroll position while switching during this session.
- New profile creates a browser-only sample setup and selects it immediately. Empty profiles offer Browse mods.
- Play remains available on every profile page and opens a profile-specific simulation dialog. The redundant profile heading and bottom status bar are removed; a Review changes button appears beside Play when the selected profile has queued changes.
- Browse, mod details, sample queues, recovery, settings, and theme controls are clickable. At narrow widths, Toggle profiles opens a drawer; choosing a profile or pressing Escape closes it.
- Profile selection, header navigation, Browse categories, and mod-detail tabs share a persistent sliding highlight. The profile pill and its curved connection move as one surface. Movement takes 360ms with an ease-out curve; reduced-motion preferences disable transitions, and resizing immediately realigns the highlight.

All sample versions, sizes, dependencies, diagnostics, and install/recovery outcomes are illustrative. Browser state uses a separate `kerbal-profile-sidebar-v1` localStorage key. No game folders, real manager API, mod downloads, model provider, or external network calls are connected. There is no separate assistant pane; the integrated AI input is a later design step. This is a throwaway interaction prototype, not a claim that these simulated behaviors match every production backend constraint.

## Verification

JavaScript syntax passed. In-app-browser checks exercised profile selection, separate inventories/queues, returning to a profile's Browse state, profile-specific Play, creating a clean sample profile, empty state, demo reset, light/dark switching, and mobile drawer selection at 390×844 without horizontal overflow. The preview was also inspected at desktop width. No new dependencies or generated media are required.

The persistent local preview is a copy outside the temporary checkout; deleting the verified source checkout does not stop it. To stop a foreground run use Ctrl-C. The session's detached preview PID is recorded beside the runtime copy in `.server.pid`; check the process identity before stopping it.

Latest layout checks: centered desktop header, no repeated profile heading/footer, Configuration/diagnostics navigation, and mobile header at 390×844 with queued changes. Review remained accessible; test requests were removed afterward without applying them or resetting user-created sample profiles.


## Compact style pass

The workspace now uses an 800px maximum content width, including search, rather than stretching across the window. Dark mode uses softer charcoal surfaces, quiet dividers, rounded segmented navigation, capsule buttons, rounded fields/dialogs, and compact rows. An empty profile omits the unused search/table headers and offers one Browse action. Populated profiles retain search, mod details, versions, and removal actions. Recovery remains under Configuration.

The design adapts [Apple's rounded-control guidance](https://developer.apple.com/videos/play/wwdc2025/310/?time=931) and Josiah's request for an Apple/ChatGPT-like agent-workspace feel; it does not claim to reproduce native Liquid Glass or a current ChatGPT screen exactly. No AI integration was added in this pass.

Verified 800px list/search widths at 1920×1080, compact empty state at 1280×900, populated-list search, Browse/mod-details navigation, light/dark, and 390×844 mobile with no horizontal overflow. Console warnings/errors were empty. Existing sample profiles and queues were preserved; no install/apply actions were performed.

Selection-motion checks exercised profile switching, Installed/Browse/Configuration, Browse categories, and Overview/Dependencies/Versions. Browser inspection captured an intermediate transform followed by alignment with the selected control. At 390×844, the highlight followed a category onto the second row without horizontal overflow. Mod-detail tab focus stayed on the clicked control. Reduced-motion support was reviewed in CSS; system preference emulation was not available in this browser tool.
