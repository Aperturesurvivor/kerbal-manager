# Integrated Kerbal workspace

Josiah authorized implementing Configuration, review/progress, the real manager connection, and real AI on October 30, 2026. This supersedes the October 29 layout: retain the approved profile sidebar, centered Installed/Browse/Configuration picker, persistent resizable conversation drawer, rounded monochrome styling, and always-reachable Play. Existing static prototype remains separately available.

## Behavior

Create a named profile immediately, without choosing a game version. An unconfigured profile guides the user to Configuration. Configuration lists owned registered installations with detected KSP versions; configuring copies a clean or cloned installation into the profile using existing independent-copy rules. Adding another installed version is supported through the folder picker/path form. A configured setup's version is pinned to its actual installation. Trying another version creates an independent profile from that version's source, preserving the original; no game download, invented version label, or automatic mod/save migration.

The real UI uses actual profiles, inventories, publisher galleries, catalog releases, queues, CKAN plans, jobs, diagnostics, recovery points and launch. Preserve profile-specific navigation/drafts/queues and smooth sorting/selection. Profile rename/order are persisted. Removing a profile archives its record and retains files; Settings can restore it. Duplication uses the existing independent clone job.

Requests, resolved plans, Apply, progress, cancellation and rollback outcome remain distinct. Requested vs dependency/cascade changes are labeled. Recovery confirmations explain scope and queue clearing. Reconnect keeps observing the same job and never repeats Apply. Selected profile context is explicit in review/progress/launch. UI never claims game launch proves gameplay.

AI uses the same catalog/navigation/queue/diagnosis tools and shared result components. It may propose/queue changes, but cannot Apply, restore, launch, manipulate paths, or create credentials. Those actions remain explicit UI controls. Provider credentials stay server-side; user prompts, profile name/version, mod metadata and necessary tool outputs may be sent to the chosen provider, excluding filesystem paths, saves and raw logs. Key provisioning awaits the secure picker; no plaintext key in output, browser storage or source.

## Constraints and alternatives

Use the current Python standard library and vanilla JavaScript workflow; no dependency changes. Keep external installations view-only, actual detected versions, profile/file isolation, 5 GiB headroom, same-origin/CSRF and tailnet-owner authorization. Keep the working production service intact during development; verify the integrated build separately before switching it. Existing queue and game files must remain preserved.

Approaches considered: extend the old UI with another permanent inspector (conflicts with the chosen design); turn the static probe into a fake backend (does not meet real-manager goal); reuse its shell/motion while adapting the existing real API (selected direction).

## Validation

Engine tests cover draft creation/configuration, failed configuration retaining the draft, archive/restore, rename/order and busy-state restrictions. Existing CKAN/recovery/HTTP suites must pass. Browser QA covers live catalog/inventory, detail/version/gallery, isolated profile views, queue/resolve review without applying real mods, Configuration, job/reconnect states, drawer/sorting, light/dark, desktop and mobile. Actual writes are exercised on synthetic disposable fixtures. Live AI needs a securely provisioned key and a real request before being described as verified.
