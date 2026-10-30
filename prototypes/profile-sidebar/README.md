# Profile-sidebar clickable prototype

October 29, 2026. Josiah requested a localhost prototype of the profile-as-project sidebar before implementing the integrated AI experience. This extends the earlier standalone Kerbal design probe using its existing monochrome styles and sample flows. It does not replace the production `web/` interface.

## Run

```sh
python3 server.py
```

Open `http://127.0.0.1:8910/` on the Mac running the server. It binds only to loopback. Localhost does not work from another device; no LAN or Tailscale route was added. The server allows only the preview files and never lists directories.

## What to click

- Select Exploration, Stock +, or Test range in the left sidebar. Selection is highlighted; the header, installed list, pending queue, diagnosis, and Play confirmation use that profile.
- Use Installed, Browse, or Diagnose above the main content. Each profile remembers its current view, searches, category, diagnosis state, and scroll position while switching during this session.
- New profile creates a browser-only sample setup and selects it immediately. Empty profiles offer Browse mods.
- Play remains available on every profile page and opens a profile-specific simulation dialog.
- Browse, mod details, sample queues, recovery, settings, and theme controls are clickable. At narrow widths, Toggle profiles opens a drawer; choosing a profile or pressing Escape closes it.

All sample versions, sizes, dependencies, diagnostics, and install/recovery outcomes are illustrative. Browser state uses a separate `kerbal-profile-sidebar-v1` localStorage key. No game folders, real manager API, mod downloads, model provider, or external network calls are connected. There is no separate assistant pane; the integrated AI input is a later design step. This is a throwaway interaction prototype, not a claim that these simulated behaviors match every production backend constraint.

## Verification

JavaScript syntax passed. In-app-browser checks exercised profile selection, separate inventories/queues, returning to a profile's Browse state, profile-specific Play, creating a clean sample profile, empty state, demo reset, light/dark switching, and mobile drawer selection at 390×844 without horizontal overflow. The preview was also inspected at desktop width. No new dependencies or generated media are required.

The persistent local preview is a copy outside the temporary checkout; deleting the verified source checkout does not stop it. To stop a foreground run use Ctrl-C. The session's detached preview PID is recorded beside the runtime copy in `.server.pid`; check the process identity before stopping it.
