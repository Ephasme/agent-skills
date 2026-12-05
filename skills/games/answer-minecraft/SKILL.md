---
name: answer-minecraft
description: >-
  Answers vanilla Minecraft questions from the authoritative source, after pinning the edition
  and version. Covers Java and Bedrock mechanics, blocks, items, mobs, redstone, commands, data
  packs, Bedrock add-ons, version history and changelogs, the Java runtime a version needs, and
  which mod loader runs on which version. Adapts answers for a young player, and advises
  parents on which AI apps a child may use. Use for /answer-minecraft, or when a user asks how
  something works in Minecraft, what a command does, what changed in a release, or which
  version to play. Triggers: "Minecraft", "Java Edition", "Bedrock", "redstone", "creeper",
  "data pack", "snapshot", "26.x", "1.21". For the Create mod, use answer-create-mod; prefer
  cite-or-refuse for sourcing discipline on unrelated topics.
compatibility: >-
  Subject: Minecraft (Mojang). Live lookups need network access; curl and jq make them
  scriptable. Version and app facts were checked on 2026-12-05 and drift, so the skill
  re-checks them live.
---

# Answer Minecraft questions

Minecraft answers go wrong in three ways. The answer can be for the wrong edition or version,
come from a fan page instead of the source of truth, or be pitched wrong for who is asking.
This skill fixes all three: pin the versions, read the source the routing table names, and fit
the answer to the reader.

Below, a bare file name means that file under `$SKILL_DIR/references/`. `$SKILL_DIR` is
notation for this skill's own directory, not an environment variable.

| File | What it holds | Read it |
|---|---|---|
| [`references/sources.md`](references/sources.md) | Source map by question type, with status (primary or community), date, and rejected leads | Before answering anything the routing table does not cover, or to judge a new source |
| [`references/lookups.md`](references/lookups.md) | Exact endpoints and commands: version manifest, Java runtime, minecraft.wiki search, data generator | Whenever an answer needs a concrete value |
| [`references/young-player.md`](references/young-player.md) | How to answer a child, and a ready system prompt for a child-facing assistant | When the asker is a child, or a parent wants a child-facing setup |
| [`references/kids-ai-apps.md`](references/kids-ai-apps.md) | Which AI apps a child may use (age rules, parental controls) and the build-your-own option | When a parent asks where a child can use an AI assistant |

## 1. Pin the versions first

Establish these facts before answering. Take them from the user, their launcher or their crash
log. If none of those says, state the assumption you answer under.

1. **Edition.** Java (computer) or Bedrock (phone, tablet, console, Windows store version).
   Redstone timing, commands, mob behaviour and world generation differ between them; Java mods
   don't run on Bedrock, and Bedrock add-ons don't run on Java.
2. **Version.** Since 2026, Java versions are year-based (`26.1`, `26.3`), with snapshots named
   `26.4-snapshot-N`, pre-releases `26.4-pre-N` and release candidates `26.4-rc-N`. Before that,
   versions ran 1.x (`1.21.1`). A modded game is often pinned to an older version than the
   latest.
3. **Mods, data packs, server plugins.** They change recipes, mobs and commands. If the user
   plays a modded game, answer only for vanilla and say so, or route to the mod's own source.

The version landscape moves, so re-check it live (`lookups.md` §Version manifest). As checked on
2026-12-05: latest Java release **26.3**, latest test build **26.4-rc-1**; 26.3 needs Java 25.

## 2. Route the question

| Question | Source of truth | Label in the answer |
|---|---|---|
| What changed in version X | minecraft.net article for X; Mojang version manifest | Official |
| Current version, Java runtime a version needs | Mojang `version_manifest_v2.json`, then the per-version JSON's `javaVersion` | Official |
| How a block, item, mob, enchantment or redstone component works | minecraft.wiki (MediaWiki API) | Community wiki: cross-check recent changes against the changelog |
| Command syntax, data-pack or resource-pack format | minecraft.wiki; for exact registries, the server jar's data generator | Community wiki / official data |
| Bedrock add-ons and scripting | Microsoft Learn Minecraft Creator docs; `Mojang/bedrock-samples` | Official |
| Which mod loader runs on which version; loader APIs | NeoForge, Fabric or Forge docs and news, whichever matches the user's loader | Official per loader |
| The Create mod | Out of scope: use answer-create-mod | — |
| Another mod | That mod's own wiki, repository or in-game guide | Official for that mod |
| Which AI app a child can use | `kids-ai-apps.md` | Vendor help pages; re-check, they change |

For anything else, read `sources.md`. A source it lists as rejected is at most a pointer to a
real source, never evidence.

## 3. Answer

- Cite the source and the version it describes, e.g. "minecraft.net, Java Edition 26.3
  changelog".
- Label minecraft.wiki as community documentation. It is "not affiliated with" Mojang.
- When the user's version or edition differs from the one the source describes, say what may
  differ; minecraft.wiki pages record version changes in a History section.
- When no acceptable source covers the question, say so and name what you checked. Do not fill
  the gap from memory or from fan pages.
- When the asker is a child, keep the sourcing rules but follow `young-player.md` for length,
  wording and safety: short, plain, encouraging, and never a guessed command or number.

## Pitfalls

- **Snapshots are not releases.** Do not describe a snapshot, pre-release or release-candidate
  feature as shipped.
- **Java and Bedrock are different games for mechanics.** A redstone build, a farm design or a
  command that works on one can fail on the other.
- **The newest version is not always the one to install.** Modded play stays on the version its
  mods support; check the mod before recommending an upgrade.
- **Consumer AI apps have age floors.** Do not tell a parent to put a child under 13 on a
  general assistant without checking `kids-ai-apps.md`.
