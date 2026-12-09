# KSP forum post draft (not posted)

- Subforum: Add-ons → Kerbal Space Program 1 → **Tools and Applications**
- Status: **DRAFT — needs Josiah's approval and his forum account to post.**

---

**Title:** [MAC] Vector — KSP manager

**Body:**

**Vector** is a free, open-source desktop app for macOS that manages Kerbal Space Program 1 installs and mods.

**License: MIT** — the full license text is included with the download (`LICENSE.txt` on the release) and in the source repository.

**Download:** https://github.com/Aperturesurvivor/kerbal-manager/releases/tag/v0.1.0-alpha.2
**Website:** https://aperturesurvivor.github.io/kerbal-manager/
**Source:** https://github.com/Aperturesurvivor/kerbal-manager

**What it does**

- **Profiles** — create and manage separate KSP installs, choose the game version for each, and launch with Play.
- **Mods through CKAN** — CKAN 1.36.4 is built in. Install and remove mods per profile, with dependency checks, validation and recovery.
- **Optional AI assistant** — a chat that can change a profile's mods. You choose the approval mode: install and remove automatically, install new mods only, or ask before every change. It uses your own AI provider connection; when you use a hosted provider, recent chat, selected profile details and relevant tool results are sent to that provider.

**Game support:** KSP 1, versions 1.0.5 to 1.12.5. KSP 2 is not supported.

**Requirements**

- Mac with Apple silicon, macOS 14 or later (no Intel build yet).
- Your own copy of KSP 1.
- Internet for the CKAN catalog and mod downloads.
- Python 3.14 and CKAN are bundled; no Homebrew, Python or Mono setup needed.

**Install**

1. Download `Vector-0.1.0-alpha.2-macos-arm64.dmg` from the release page.
2. Open it and drag Vector into Applications.
3. Open Vector and confirm the first launch.
4. Select your KSP installation and create a profile.

The app is signed with a Developer ID and notarized by Apple. SHA-256 sums are attached to every release.

**Status:** 0.1.0-alpha.2 (build 35) is an early alpha. Back up saves you care about. There is no automatic updater yet. Bug reports are welcome on GitHub Issues.

**What's next:** a deterministic ship-building optimizer, to be compared against learned-model approaches using short in-game flight tests. (Planned, not yet built.)

Vector is not affiliated with Squad, Private Division or Take-Two Interactive. Bundled components (CKAN, Python, .NET runtime) keep their own licenses; notices are inside the app.
