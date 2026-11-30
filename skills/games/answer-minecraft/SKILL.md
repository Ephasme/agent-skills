---
name: answer-minecraft
description: >-
  Answers Minecraft and Create mod questions from the authoritative source, after pinning the
  game, mod and loader versions. Covers vanilla Java and Bedrock mechanics, changelogs,
  commands, data packs and mod loaders, and the Create mod (Creators-of-Create): Ponder how-tos,
  recipes, stress units, configs, block properties, trains, logistics, CC: Tweaked integration,
  version and loader compatibility, the Fabric port, addon development. Adapts answers for a
  young player, and advises parents on which AI apps a child may use. Use for /answer-minecraft,
  or when a user asks how something works in Minecraft or the Create mod, which versions go
  together, what a recipe or stress value is, or what changed in a release. Triggers:
  "Minecraft", "create mod", "Create mod", "mechanical press", "stress units", "Ponder",
  "Create trains", "NeoForge", "Fabric", "1.21.1", "26.x". Prefer cite-or-refuse for sourcing
  discipline on unrelated topics.
compatibility: >-
  Subject: Minecraft (Mojang) and the Create mod (Creators-of-Create). Live lookups need network
  access; curl and jq make them scriptable. Version and app facts were checked on 2026-11-29
  and drift, so the skill re-checks them live.
---

# Answer Minecraft and Create mod questions

Minecraft and Create mod answers go wrong in three ways. The answer can be for the wrong
version, come from a fan page instead of the source of truth, or be pitched wrong for who is
asking. This skill fixes all three: pin the versions, read the source the routing table names,
and fit the answer to the reader.

Below, a bare file name means that file under `$SKILL_DIR/references/`. `$SKILL_DIR` is
notation for this skill's own directory, not an environment variable.

| File | What it holds | Read it |
|---|---|---|
| [`references/sources.md`](references/sources.md) | Source map: every Minecraft and Create mod source by question type, with status (primary or community), date, and rejected leads | Before answering anything the routing table does not cover, or to judge a new source |
| [`references/create-lookups.md`](references/create-lookups.md) | Exact repo paths, URL patterns and commands for Create mod data: Ponder text, recipes, block properties, configs, version checks | Whenever a Create answer needs a concrete value |
| [`references/young-player.md`](references/young-player.md) | How to answer a child, and a ready system prompt for a child-facing assistant | When the asker is a child, or a parent wants a child-facing setup |
| [`references/kids-ai-apps.md`](references/kids-ai-apps.md) | Which AI apps a child may use (age rules, parental controls) and the build-your-own option | When a parent asks where a child can use an AI assistant |

## 1. Pin the versions first

Establish these four facts before answering. Take them from the user, their modpack or their
crash log. If none of those says, state the assumption you answer under.

1. **Edition.** Java or Bedrock. The Create mod exists only on Java mod loaders; a Bedrock
   "Create" is a different, unofficial add-on and out of scope.
2. **Minecraft version.** Since 2026, Java versions are year-based (`26.1`, `26.3`), and
   snapshots are named `26.4-snapshot-N` and `26.4-pre-N`. Before that, versions ran 1.x
   (`1.21.1`).
3. **Create version and loader.** The main mod ships on NeoForge (1.21.1) and on Forge plus
   NeoForge (1.20.1). The Fabric port is a separate project that lags behind.
4. **Modpack or custom server config.** Packs override recipes, and servers change stress values
   and other config. Values from the sources are **defaults**: say so.

The version landscape moves, so re-check it live instead of trusting this file. Commands are
in `create-lookups.md` §Version check. As checked on 2026-11-29:

- Latest Java release **26.3**; 26.4 was in pre-release.
- Latest Create release **6.0.10, for 1.21.1, NeoForge only** (2026-04-21).
- Create for 1.20.1 stopped at **6.0.8** (Fabric: 6.0.8.1) and is not actively fixed.
- **No Create build exists for 1.21.2+ or any 26.x.** The 26.1 port is "In Progress", with no
  ETA given.

Never tell a user that a Create version runs on a Minecraft version unless the Create wiki's
development-status page or the Modrinth listing says so today.

## 2. Route the question

| Question | Source of truth | Label in the answer |
|---|---|---|
| What changed in Minecraft version X | minecraft.net article for X; Mojang version manifest | Official |
| Current Minecraft version, Java runtime needed | Mojang `version_manifest_v2.json`, then the per-version JSON's `javaVersion` | Official |
| How a vanilla block, mob, command or data-pack format works | minecraft.wiki (MediaWiki search API available) | Community wiki: cross-check recent changes against the changelog |
| Bedrock add-ons and scripting | Microsoft Learn Minecraft Creator docs; `Mojang/bedrock-samples` | Official |
| Mod-loader APIs | NeoForge, Fabric or Forge docs, whichever matches the user's loader | Official per loader |
| How a Create block works or is set up | Ponder scene text in Create's `en_us.json` (`create.ponder.<block>.*`) | Official (in-game guide) |
| Create recipe for an item | Create's generated recipe JSON, read at the release tag | Official default; packs may override |
| Create block hardness, blast resistance, stack size | `.wiki/block_info/<block>.json` in the generated data | Official |
| Create stress impact or capacity | In game: Engineer's Goggles tooltip ("Kinetic Stress Impact" / "Kinetic Stress Capacity") or the server's Create config | Default unless the user's config says otherwise |
| What changed in Create version X; was bug Y fixed | GitHub release notes or Create wiki changelogs; issues by number | Official |
| Which Create version fits which Minecraft version or loader | Create wiki development status; Modrinth API | Official |
| ComputerCraft (CC: Tweaked) control of Create blocks | Create wiki `users/cc-tweaked-integration/*` | Official |
| Building a Create addon | Create wiki `developers/*` (depend-on-create, API docs, tags); Create Discord `#devchat` | Official |
| Which AI app a child can use | `kids-ai-apps.md` | Vendor help pages; re-check, they change |

For anything else, read `sources.md`. A source it lists as rejected is at most a pointer to a
real source, never evidence.

## 3. Answer

- Cite the source and the version it describes, e.g. "Create 6.0.10 Ponder text for the
  Mechanical Press".
- Label minecraft.wiki as community documentation. It is "not affiliated with" Mojang.
- When the user's version differs from the one the source describes, say what may differ, or
  read the source at the user's version (`create-lookups.md` §Pick the ref).
- When no acceptable source covers the question, say so and name what you checked. Do not
  fill the gap from memory or from fan wikis.
- When the asker is a child, keep the sourcing rules but follow `young-player.md` for length,
  wording and safety: short, plain, encouraging, and never a guessed recipe.

## Create's policy on AI tools

The Create repository's `AGENTS.md` (read 2026-11-29) states a "strict 'no LLM contributions'
policy". It "discourages the use of LLM tools for even basic comprehension of the code", and
it tells AI assistants to decline work on that codebase. Respect it:

- Answer from the wiki, release notes, Ponder text and generated data files: player-facing
  content the mod ships. Do not read, explain or summarize Create's Java source.
- Never write code, patches, issues or pull requests for the Create repository.
- Point addon-development questions to the developer wiki and the Create Discord `#devchat`
  channel.
- When a value exists only in Java source, say so. Give the in-game way to read it instead.

## Pitfalls

- **Dev branch is not a release.** `mc1.21.1/dev` holds unreleased work (6.0.11 on
  2026-11-29). Read files at the release tag (`mc1.21.1-6.0.10`).
- **Paths differ by Minecraft version.** Recipes are under `data/create/recipe/` on 1.21.1 but
  `data/create/recipes/` on 1.20.1.
- **The official Create wiki has no per-block gameplay pages.** Ponder text and the generated
  data are the official gameplay documentation.
- **Fabric is a separate codebase**, on 1.20.1 only. Behaviour and versions can differ from
  NeoForge Create.
- **Snapshots are not releases.** Do not describe a pre-release feature as shipped.
- **Consumer AI apps have age floors.** Do not tell a parent to put a child under 13 on a
  general assistant without checking `kids-ai-apps.md`.
