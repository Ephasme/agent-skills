# Source map: the Create mod

## Contents

- [Admissibility](#admissibility)
- [Sources](#sources)
- [Version facts and where they come from](#version-facts-and-where-they-come-from)
- [Rejected and pointer-only sources](#rejected-and-pointer-only-sources)

Every source here was read or fetched on 2026-11-29 unless another date is given.

## Admissibility

- **Primary.** The Create team's wiki, release notes, repository data files and Modrinth
  listing; the Ponder library's repository; each mod loader's own docs.
- **Pointer only, never evidence.** Fan wikis for Create, forums, Reddit, Discord transcripts,
  YouTube tutorials, AI summaries, and download portals used as documentation.
- **Outdated.** Any source older than the user's Create version, for behaviour that changed
  since. Create 0.5.x material describes a different mod generation than 6.x.

## Sources

| Source | What it answers | Status |
|---|---|---|
| [Creators-of-Create/Create](https://github.com/creators-of-create/create) | Repo: "[NeoForge Mod] Building Tools and Aesthetic Technology". README: Ponder "will guide you through all added mechanics and gadgets" | Primary |
| Repo generated data at a release tag (paths in `lookups.md`) | Ponder text, names, tooltips, recipes, block properties | Primary; MIT-licensed (2026-12-05) |
| Repo `LICENSE.md` | `src/main/resources/assets/` All Rights Reserved; everything else MIT | Primary (2026-12-05) |
| [GitHub releases](https://github.com/Creators-of-Create/Create/releases), e.g. [mc1.21.1-6.0.10](https://github.com/Creators-of-Create/Create/releases/tag/mc1.21.1-6.0.10) (2026-04-21) | Changelog per version, with issue numbers | Primary |
| [Create Wiki](https://wiki.createmod.net/) | Hub: users, translators (Crowdin), developers | Primary |
| [Development status](https://wiki.createmod.net/users/development-status) | Support matrix per Minecraft version and loader | Primary (2026-12-05) |
| [Changelogs](https://wiki.createmod.net/users/changelogs/) | Every version from 0.0.x to 6.0.10 | Primary |
| [CC: Tweaked integration](https://wiki.createmod.net/users/cc-tweaked-integration/display-link) | Lua peripherals: Display Link, Creative Motor, Nixie Tube, Rotational Speed Controller, Sequenced Gearshift, Speedometer, Stressometer, Sticker, logistics blocks (Packager, Repackager, Postbox, Frogport, Stock Ticker, Redstone Requester, Table Cloth), trains (Station, Schedule, Signal, Observer) | Primary; the most detailed official wiki section |
| [Depend on Create: NeoForge 1.21.1](https://wiki.createmod.net/developers/depend-on-create/neoforge-1.21.1), [Forge 1.20.1](https://wiki.createmod.net/developers/depend-on-create/forge-1.20.1), [API docs](https://wiki.createmod.net/developers/api-docs/), [Tags](https://wiki.createmod.net/developers/tags) | Addon development | Primary |
| Modrinth API: [create](https://api.modrinth.com/v2/project/create/version), [create-fabric](https://api.modrinth.com/v2/project/create-fabric/version) | Version × Minecraft version × loader, publish dates | Primary, machine-readable (2026-12-05) |
| [Fabricators-of-Create/Create](https://github.com/Fabricators-of-Create/Create) | Fabric port; default branch `mc1.20.1/fabric/dev`, last push 2025-12-02 | Primary for Fabric |
| [Ponder](https://github.com/Creators-of-Create/Ponder) (MIT), [Flywheel](https://github.com/Engine-Room/Flywheel) | Libraries Create depends on (in-game guide engine and its UI strings; renderer) | Primary |
| [GitHub issues](https://github.com/Creators-of-Create/Create/issues) | Known bugs | Reports, not confirmed behaviour, until a release note cites them as fixed |
| Repo `AGENTS.md` | Project policy: "strict 'no LLM contributions' policy" | Binding on how an agent uses the repo; see `SKILL.md` |

The official wiki's sitemap shows no per-block gameplay pages. Gameplay is documented in game
through Ponder, whose text the repo's `en_us.json` carries.

## Version facts and where they come from

| Fact | Checked | Source |
|---|---|---|
| Create latest `6.0.10` for 1.21.1, NeoForge, 2026-04-21 | 2026-12-05 | GitHub release; Modrinth `6.0.10+mc1.21.1` |
| `mc1.21.1/dev` carries `mod_version = 6.0.11` (unreleased) | 2026-11-29 | Repo `gradle.properties` |
| Support matrix: 26.1 In Progress; 1.21.2–1.21.11 Skipped; 1.21.1 Continued Support; 1.20.1 Available (6.0.8; Fabric 6.0.8.1); 1.19.2 and 1.18.2 Available (0.5.1); 1.16.5 (0.3.2); 1.15.2 (0.3.1); 1.14.4 (0.2.3) | 2026-12-05 | Development status page |
| 1.20.1 builds run on Forge and NeoForge; 1.21.1 on NeoForge only; Fabric/Quilt on 1.20.1 only | 2026-12-05 | Modrinth API |
| "We cannot give out ETA's for future releases" | 2026-12-05 | Development status page |

## Rejected and pointer-only sources

| Source | Why |
|---|---|
| [createmodminecraft.miraheze.org](https://createmodminecraft.miraheze.org/wiki/Version_History) | Fan wiki; official changelogs supersede it |
| create.fandom wiki | Fan wiki, not maintained by the Create team |
| [de.minecraft.wiki: Modifikation/Create](https://de.minecraft.wiki/w/Modifikation/Create) | Community page about a mod, outside minecraft.wiki's vanilla scope |
| [CurseForge: Create](https://www.curseforge.com/minecraft/mc-mods/create) | Download page; refused automated fetch (403). Modrinth has the same metadata via API |
| [createmod.com/news](https://createmod.com/news) | Refused automated fetch (403); not read |
| Forums, Reddit, Discord logs, YouTube | Pointers only |
