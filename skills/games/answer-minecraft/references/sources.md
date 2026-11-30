# Source map: Minecraft and Create

## Contents

- [Admissibility](#admissibility)
- [Vanilla Minecraft](#vanilla-minecraft)
- [Create](#create)
- [Version facts and where they come from](#version-facts-and-where-they-come-from)
- [Rejected and pointer-only sources](#rejected-and-pointer-only-sources)

Every source here was read or fetched on 2026-11-29 unless another date is given.

## Admissibility

- **Primary.** Mojang/Microsoft publications and machine-readable endpoints; the Create team's
  wiki, release notes, repository data files and Modrinth listing; each mod loader's own docs.
- **Community, citable with a label.** minecraft.wiki. Its About page says it is "not affiliated
  with the developers of Minecraft (Mojang Studios and Microsoft)". It has been hosted by Weird
  Gloop since 2023-09-24. It is the practical reference for vanilla mechanics. Cross-check
  anything recent against the official changelog.
- **Pointer only, never evidence.** Fan wikis for Create, forums, Reddit, Discord transcripts,
  YouTube tutorials, AI summaries, and download portals used as documentation.
- **Outdated.** Any source older than the user's game or mod version, for behaviour that
  changed since. Create 0.5.x material describes a different mod generation than 6.x.

## Vanilla Minecraft

| Source | What it answers | Status |
|---|---|---|
| [minecraft.net articles](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-3), one per release, e.g. "Minecraft Java Edition 26.3" (2026-09-15) | What changed in a version | Primary |
| [version_manifest_v2.json](https://piston-meta.mojang.com/mc/game/version_manifest_v2.json) and the per-version JSON it links | Latest release/snapshot, release times, `javaVersion`, jar downloads | Primary, machine-readable |
| [New version numbering system](https://www.minecraft.net/en-us/article/minecraft-new-version-numbering-system) (2025-12-02) | Year-based versions from 2026; snapshot naming | Primary |
| [Removing obfuscation in Java Edition](https://www.minecraft.net/en-us/article/removing-obfuscation-in-java-edition) (2025-10-29) | No obfuscation after Mounts of Mayhem; no mappings in version JSONs | Primary |
| [minecraft.wiki](https://minecraft.wiki/): e.g. [Commands](https://minecraft.wiki/w/Commands), [Data pack](https://minecraft.wiki/w/Data_pack), [JE version history](https://minecraft.wiki/w/Java_Edition_version_history) | Mechanics, items, mobs, commands, formats, version index | Community, label it |
| [Microsoft Learn: Minecraft Creator](https://learn.microsoft.com/en-us/minecraft/creator/), [Mojang/bedrock-samples](https://github.com/Mojang/bedrock-samples) | Bedrock add-ons, scripting, sample assets | Primary |
| [NeoForge docs](https://docs.neoforged.net/), [Fabric docs](https://docs.fabricmc.net/), [Forge docs](https://docs.minecraftforge.net/) | Mod-loader APIs and porting | Primary per loader |
| [NeoForge 26.1 news](https://neoforged.net/news/26.1release/), [Fabric 26.1 news](https://fabricmc.net/2026/03/14/261.html) | Loader support for 26.1 | Primary, but **not read** while building this skill: read before relying on them |

## Create

| Source | What it answers | Status |
|---|---|---|
| [Creators-of-Create/Create](https://github.com/creators-of-create/create) | Repo: "[NeoForge Mod] Building Tools and Aesthetic Technology". README: Ponder "will guide you through all added mechanics and gadgets" | Primary |
| Repo generated data at a release tag (paths in `create-lookups.md`) | Ponder text, names, tooltips, recipes, block properties | Primary |
| [GitHub releases](https://github.com/Creators-of-Create/Create/releases), e.g. [mc1.21.1-6.0.10](https://github.com/Creators-of-Create/Create/releases/tag/mc1.21.1-6.0.10) (2026-04-21) | Changelog per version, with issue numbers | Primary |
| [Create Wiki](https://wiki.createmod.net/) | Hub: users, translators (Crowdin), developers | Primary |
| [Development status](https://wiki.createmod.net/users/development-status) | Support matrix per Minecraft version and loader | Primary |
| [Changelogs](https://wiki.createmod.net/users/changelogs/) | Every version from 0.0.x to 6.0.10 | Primary |
| [CC: Tweaked integration](https://wiki.createmod.net/users/cc-tweaked-integration/display-link) | Lua peripherals: Display Link, Creative Motor, Nixie Tube, Rotational Speed Controller, Sequenced Gearshift, Speedometer, Stressometer, Sticker, logistics blocks (Packager, Repackager, Postbox, Frogport, Stock Ticker, Redstone Requester, Table Cloth), trains (Station, Schedule, Signal, Observer) | Primary; the most detailed official wiki section |
| [Depend on Create: NeoForge 1.21.1](https://wiki.createmod.net/developers/depend-on-create/neoforge-1.21.1), [Forge 1.20.1](https://wiki.createmod.net/developers/depend-on-create/forge-1.20.1), [API docs](https://wiki.createmod.net/developers/api-docs/), [Tags](https://wiki.createmod.net/developers/tags) | Addon development | Primary |
| Modrinth API: [create](https://api.modrinth.com/v2/project/create/version), [create-fabric](https://api.modrinth.com/v2/project/create-fabric/version) | Version × Minecraft version × loader, publish dates | Primary, machine-readable |
| [Fabricators-of-Create/Create](https://github.com/Fabricators-of-Create/Create) | Fabric port; default branch `mc1.20.1/fabric/dev`, last push 2025-12-02 | Primary for Fabric |
| [Ponder](https://github.com/Creators-of-Create/Ponder), [Flywheel](https://github.com/Engine-Room/Flywheel) | Libraries Create depends on (in-game guide engine; renderer) | Primary |
| [GitHub issues](https://github.com/Creators-of-Create/Create/issues) | Known bugs | Reports, not confirmed behaviour, until a release note cites them as fixed |
| Repo `AGENTS.md` | Project policy: "strict 'no LLM contributions' policy" | Binding on how an agent uses the repo; see `SKILL.md` |

The official wiki's sitemap shows no per-block gameplay pages. Gameplay is documented in game
through Ponder, whose text the repo's `en_us.json` carries.

## Version facts and where they come from

| Fact (2026-11-29) | Source |
|---|---|
| Java latest release `26.3`, snapshot `26.4-pre-2` (2026-11-27) | Version manifest `latest` |
| 26.3 needs Java 25; its version JSON has no mappings download | 26.3 version JSON |
| Create latest `6.0.10` for 1.21.1, NeoForge, 2026-04-21 | GitHub release; Modrinth `6.0.10+mc1.21.1` |
| `mc1.21.1/dev` carries `mod_version = 6.0.11` (unreleased) | Repo `gradle.properties` |
| Support matrix: 26.1 In Progress; 1.21.2–1.21.11 Skipped; 1.21.1 Continued Support; 1.20.1 Available (6.0.8; Fabric 6.0.8.1); 1.19.2 and 1.18.2 Available (0.5.1); 1.16.5 (0.3.2); 1.15.2 (0.3.1); 1.14.4 (0.2.3) | Development status page |
| 1.20.1 builds run on Forge and NeoForge; 1.21.1 on NeoForge only; Fabric/Quilt on 1.20.1 only | Modrinth API |
| "We cannot give out ETA's for future releases" | Development status page |

## Rejected and pointer-only sources

| Source | Why |
|---|---|
| [createmodminecraft.miraheze.org](https://createmodminecraft.miraheze.org/wiki/Version_History) | Fan wiki; official changelogs supersede it |
| create.fandom wiki | Fan wiki, not maintained by the Create team |
| [de.minecraft.wiki: Modifikation/Create](https://de.minecraft.wiki/w/Modifikation/Create) | Community page about a mod, outside minecraft.wiki's vanilla scope |
| [CurseForge: Create](https://www.curseforge.com/minecraft/mc-mods/create) | Download page; refused automated fetch (403). Modrinth has the same metadata via API |
| [createmod.com/news](https://createmod.com/news) | Refused automated fetch (403); not read |
| feedback.minecraft.net release changelogs | Refused automated fetch (403); minecraft.net articles cover the same releases |
| Forums, Reddit, Discord logs, YouTube | Pointers only |
