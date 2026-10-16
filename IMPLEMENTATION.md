# Implementation sequence

1. Inventory the installed CKAN client, cache schema, actual KSP root, running process, disk space, and upstream confirmation behavior.
2. Implement filesystem/profile boundaries, independent cloning/snapshots, SQLite state, and actual inventory/diagnostics, with meaningful temporary-directory tests.
3. Implement CKAN command execution, negative-confirmation plan parsing, version pinning, stale-plan rejection, live jobs, rollback, and postconditions.
4. Adapt the existing visual design to real API state. Remove scripted chat and sample data; use the right panel for a real selected-mod inspector or activity, preserving the same theme.
5. Exercise a real small-mod cycle in a manager-owned clean profile. Keep the current Steam installation read-only throughout.
6. Add a native macOS window, folder picker, single build/run script, and local app bundle. Add a thin MCP stdio entry point only after the manual flow works.
7. Verify browser/native behavior, private access controls, recovery, and exact Tailscale URLs. Preserve the original prototype, record evidence, and update the canonical project note.

No package-manager dependency changes are needed: Python standard library, the already installed CKAN client, and the installed Swift toolchain are sufficient.
