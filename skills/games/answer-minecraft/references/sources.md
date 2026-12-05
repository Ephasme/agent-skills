# Source map: vanilla Minecraft

## Contents

- [Admissibility](#admissibility)
- [Sources](#sources)
- [Version facts and where they come from](#version-facts-and-where-they-come-from)
- [Rejected and pointer-only sources](#rejected-and-pointer-only-sources)

Every source here was read or fetched on 2026-11-29 unless another date is given.

## Admissibility

- **Primary.** Mojang and Microsoft publications and machine-readable endpoints; each mod
  loader's own docs and news.
- **Community, citable with a label.** minecraft.wiki. Its About page says it is "not affiliated
  with the developers of Minecraft (Mojang Studios and Microsoft)". It has been hosted by Weird
  Gloop since 2023-09-24. It is the practical reference for vanilla mechanics. Cross-check
  anything recent against the official changelog.
- **Pointer only, never evidence.** Fan wikis, forums, Reddit, Discord transcripts, YouTube
  tutorials, AI summaries, and download portals used as documentation.
- **Outdated.** Any source older than the user's version, for behaviour that changed since.

## Sources

| Source | What it answers | Status |
|---|---|---|
| [minecraft.net articles](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-3), one per release, e.g. "Minecraft Java Edition 26.3" (2026-09-15) | What changed in a version | Primary |
| [version_manifest_v2.json](https://piston-meta.mojang.com/mc/game/version_manifest_v2.json) and the per-version JSON it links | Latest release and test build, release times, `javaVersion`, jar downloads | Primary, machine-readable |
| [New version numbering system](https://www.minecraft.net/en-us/article/minecraft-new-version-numbering-system) (2025-12-02) | Year-based versions from 2026; snapshot naming | Primary |
| [Removing obfuscation in Java Edition](https://www.minecraft.net/en-us/article/removing-obfuscation-in-java-edition) (2025-10-29) | No obfuscation after Mounts of Mayhem; no mappings in version JSONs | Primary |
| [minecraft.wiki](https://minecraft.wiki/): e.g. [Commands](https://minecraft.wiki/w/Commands), [Data pack](https://minecraft.wiki/w/Data_pack), [JE version history](https://minecraft.wiki/w/Java_Edition_version_history) | Mechanics, items, mobs, commands, formats, version index | Community, label it |
| [Running the data generator](https://minecraft.wiki/w/Tutorial:Running_the_data_generator) | Exact registries (block states, item IDs, recipes) from the server jar | Community procedure over official output |
| [Microsoft Learn: Minecraft Creator](https://learn.microsoft.com/en-us/minecraft/creator/), [Mojang/bedrock-samples](https://github.com/Mojang/bedrock-samples) | Bedrock add-ons, scripting, sample assets | Primary |
| [NeoForge docs](https://docs.neoforged.net/), [Fabric docs](https://docs.fabricmc.net/), [Forge docs](https://docs.minecraftforge.net/) | Mod-loader APIs and porting | Primary per loader |
| [NeoForge 26.1 news](https://neoforged.net/news/26.1release/), [Fabric 26.1 news](https://fabricmc.net/2026/03/14/261.html) | Loader support for 26.1 | Primary, but **not read** while building this skill: read before relying on them |

## Version facts and where they come from

| Fact | Checked | Source |
|---|---|---|
| Latest Java release `26.3` (released 2026-09-15); latest test build `26.4-rc-1` | 2026-12-05 | Version manifest `latest`; 26.3 version JSON `releaseTime` |
| 26.3 needs Java 25 (`java-runtime-epsilon`); its version JSON has no mappings download | 2026-12-05 | 26.3 version JSON |

## Rejected and pointer-only sources

| Source | Why |
|---|---|
| feedback.minecraft.net release changelogs | Refused automated fetch (403); minecraft.net articles cover the same releases |
| Forums, Reddit, Discord logs, YouTube | Pointers only |
