# Third-party components and attribution

- [CKAN](https://github.com/KSP-CKAN/CKAN) is the external package manager and dependency resolver. It is discovered on the user's system and invoked as a separate process; no CKAN binary or source is bundled here. CKAN has its own license.
- [CKAN metadata](https://github.com/KSP-CKAN/CKAN-meta) supplies upstream mod identifiers, names, releases, compatibility declarations, authors, dependency declarations, download locations, and license metadata. This app reads the user's existing CKAN cache; mod licenses remain upstream-owned and are shown in the inspector.
- Kerbal Space Program, its binaries, expansions, and assets are not part of this source repository or application bundle. Profiles are local copies of the user's installation. No game files are redistributed.
- Mod screenshots, promotional art, and project icons are publisher-sourced. The reviewed URLs, credits, and content checksums are in `media/catalog.json`; images are fetched to the user’s local cache, not redistributed in the app bundle. Original rights remain with the respective creators.
- The application icon was generated for this project. Its source and prompt are retained in `native/Assets/`. The earlier generic prototype artwork has been removed from the working app; the separate design prototype remains intact.
- No affiliation with the KSP rights holders, CKAN maintainers, mod authors, Omarchy, SpaceX, or xAI is claimed.

- [DepotDownloader 3.4.0](https://github.com/SteamRE/DepotDownloader/releases/tag/DepotDownloader_3.4.0) is an optional external Steam content downloader (GPL-2.0). The local installer pins its macOS arm64 archive and binary SHA-256; no helper binary is committed or bundled into Vector. It is not executed by the current app. Steam account authorization and game ownership remain with Steam.
- The checked Steam version/manifest snapshot in `media/game-versions.json` was obtained from the public [SteamCMD API](https://api.steamcmd.net/v1/info/220200). This metadata service receives no account credentials and is not needed for runtime authentication/downloads. Actual file versions are validated after acquisition.
