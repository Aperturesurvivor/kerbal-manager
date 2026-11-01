# Publisher media collection

The Popular 100 collection is a frozen selection of 100 upstream projects for KSP 1.12.5, ranked by CKAN’s recorded download counts on October 15, 2026. Counts are upstream estimates, not unique players; counts for package variants are not added together. Related releases, texture resolutions, and patches share their project media.

`catalog.json` contains the reviewed sources, credits, dimensions, content checksums, and exact package mapping. `projects.json` preserves the selection and upstream metadata used for discovery. Images are downloaded to the user’s private application-data cache, not checked into this source repository or bundled for redistribution. A model is never used to invent a mod screenshot.

Current coverage: **65 projects with 141 distinct publisher image assets**. The other 35 projects retain useful metadata and a clearly labeled text card; no unrelated scenery or private author portraits are substituted. Some projects are libraries without published artwork; others have missing or inaccessible upstream media. Screenshots and promotional artwork are project-level examples and may show optional companion mods or older releases.

CurseForge main-image pass (October 31, 2026): **28 verified project-card images** are preferred as main covers, stored separately from the original **113 gallery images**. Source pages, CDN URLs, credits and evidence are retained in [curseforge-main-images.json](curseforge-main-images.json); [the project status ledger](curseforge-project-statuses.json) records the first pass over all 100 projects against five CurseForge listing pages and referenced project pages. Of those projects, 28 have a verified main image, two checked pages show placeholders, four matches were excluded for identity/lineage differences, and 66 have no exact main image verified in the checked sources. This does not establish that those images do not exist elsewhere. Existing publisher gallery art is retained as the card fallback.

Additional artwork for referenced mods (October 31, 2026) is recorded in [additional-projects.json](additional-projects.json), separately from the frozen Popular 100. Verified publisher images cover `VABOrganizer-Munk`, `JetSoundsContinued`, `TweakScaleCompanion` (SpaceDock) and `SkyhawkScienceSystem` (the author's repository). The exact `APPLE` repository has no suitable project image in the checked sources, so its card uses a clearly labeled APPLE monogram. Other missing/offline art uses name initials rather than the same generic box. These sources are not verified CurseForge matches. Source URLs, credit, original dimensions and content checksums accompany all four assets; the normal shared cache serves them in Chat and Browse without duplicate downloads. Full images remain uncropped and open in the inline publisher gallery.

Original gallery imagery remains unchanged; a project-card main image may itself be a screenshot or render. The selection follows the site's actual project card, rather than assuming that every main asset is a graphic logo.

Cards use `object-fit: contain` to display complete images, including square logos and text, rather than cropping them to the frame. Framing may leave neutral space around a different aspect ratio.

Discovery and cache tools:

```sh
python3 script/curate_media.py  # discover candidates from the frozen project list
python3 script/cache_media.py   # fetch only already-reviewed manifest assets
```

Candidate discovery writes under `.local/` and never replaces the reviewed manifest automatically. Review candidates for identity, quality, duplicates, missing-image notices, UI atlases, and useful crops before promoting an image. The current manifest includes additional manually verified publisher forum posts and linked albums. Source pages are recorded beside each asset so those choices remain reviewable.

The runtime accepts only manifest keys, approved public HTTPS image hosts, bounded raster payloads, and verified content. It rejects SVG/HTML, private-address destinations, unknown assets, escaping cache paths, and modified images. Failed or offline images fall back to the project’s labeled card. No browser-side third-party image requests are made.

Publisher artwork retains its original ownership. Attribution and a public source link are always available in the gallery; a mod’s code license is not treated as a blanket grant covering every image. A future public distribution should keep this fetch-on-demand model or obtain the needed redistribution rights.

| Rank | Project | Gallery images |
| --- | --- | --- |
| 1 | Environmental Visual Enhancements Redux | 1 |
| 2 | EVE - Stock Planet Configs | 1 |
| 3 | Scatterer | 2 |
| 4 | Community Resource Pack | 0 |
| 5 | Parallax (OLD) | 1 |
| 6 | RasterPropMonitor | 1 |
| 7 | B9 Part Switch | 0 |
| 8 | ClickThrough Blocker | 0 |
| 9 | Parallax Continued | 2 |
| 10 | Kerbal Engineer Redux | 1 |
| 11 | ReStock | 1 |
| 12 | Toolbar Controller | 0 |
| 13 | Firespitter | 0 |
| 14 | Astronomer's Visual Pack | 1 |
| 15 | TweakScale - Rescale Everything! | 3 |
| 16 | Community Tech Tree | 2 |
| 17 | Contract Configurator | 0 |
| 18 | Near Future Solar | 2 |
| 19 | SCANsat | 4 |
| 20 | Near Future Electrical | 2 |
| 21 | Near Future Propulsion | 2 |
| 22 | Kerbal Joint Reinforcement Continued | 0 |
| 23 | Kopernicus Planetary System Modifier | 1 |
| 24 | Advanced PQS Tools | 0 |
| 25 | KSP Interstellar Extended | 1 |
| 26 | Community Category Kit | 0 |
| 27 | Near Future Spacecraft | 1 |
| 28 | Kerbal Alarm Clock Updated | 1 |
| 29 | Real Solar System | 2 |
| 30 | Waterfall Core | 2 |
| 31 | KSPBurst Compiler | 0 |
| 32 | Near Future Construction | 2 |
| 33 | Procedural Fairings | 0 |
| 34 | Filter Extensions - Plugin | 1 |
| 35 | Trajectories | 0 |
| 36 | Real Plume | 4 |
| 37 | KSP Community Fixes | 4 |
| 38 | Procedural Parts | 1 |
| 39 | TweakScale Rescaled | 1 |
| 40 | Toolbar | 0 |
| 41 | Ferram Aerospace Research Continued | 0 |
| 42 | WaypointManager | 0 |
| 43 | Harmony 2 | 0 |
| 44 | Realism Overhaul | 1 |
| 45 | Stockalike Station Parts Expansion Redux | 1 |
| 46 | RealChute Parachute Systems | 0 |
| 47 | BDArmory Plus | 1 |
| 48 | Near Future IVA Props | 0 |
| 49 | Hangar Extender | 1 |
| 50 | Kerbal Planetary Base Systems | 2 |
| 51 | Kerbal Atomics | 1 |
| 52 | Textures Unlimited | 0 |
| 53 | SpaceTux Library | 0 |
| 54 | Solver Engines plugin | 0 |
| 55 | Dynamic Battery Storage | 0 |
| 56 | Chatterer | 3 |
| 57 | Near Future Launch Vehicles | 1 |
| 58 | Distant Object Enhancement /L | 3 |
| 59 | Docking Port Alignment Indicator | 1 |
| 60 | Stock Visual Enhancements-Low Resolution Textures | 0 |
| 61 | TAC Life Support (TACLS) | 2 |
| 62 | Cryogenic Engines | 2 |
| 63 | BetterTimeWarpContinued | 1 |
| 64 | Real Fuels | 0 |
| 65 | USI Tools | 2 |
| 66 | Kerbal Joint Reinforcement - Next | 3 |
| 67 | PlanetShine | 0 |
| 68 | Cryo Tanks | 0 |
| 69 | Deployable Engines Plugin | 0 |
| 70 | KSP Recall | 1 |
| 71 | Kerbal Reusability Expansion | 1 |
| 72 | USI Core | 2 |
| 73 | Kerbalism | 2 |
| 74 | Real Plume - Stock Configs | 0 |
| 75 | Kerbal Konstructs | 1 |
| 76 | The Janitor's Closet | 1 |
| 77 | FreeIva | 1 |
| 78 | Alternate Resource Panel | 1 |
| 79 | Contract Pack: Bases and Stations Reborn | 1 |
| 80 | Heat Control | 1 |
| 81 | System Heat | 4 |
| 82 | RealHeat | 0 |
| 83 | KSP Texture Loader | 0 |
| 84 | TUFX | 3 |
| 85 | Transfer Window Planner - Fork | 4 |
| 86 | Ven's Stock Part Revamp | 1 |
| 87 | Patch Manager | 0 |
| 88 | Kerbal Attachment System | 2 |
| 89 | RP-1 Legacy Version | 1 |
| 90 | Shabby | 0 |
| 91 | KSP AVC | 1 |
| 92 | USI Life Support | 4 |
| 93 | Kerbal Inventory System | 2 |
| 94 | Hide Empty Tech Tree Nodes | 0 |
| 95 | BahamutoD Animation Modules | 0 |
| 96 | BD Armory Continued | 1 |
| 97 | Outer Planets Mod | 4 |
| 98 | SASS-OPM | 0 |
| 99 | KSC Switcher | 0 |
| 100 | Deferred | 2 |
