---
name: answer-create-mod
description: >-
  Answers questions about the Create mod for Minecraft (Creators-of-Create) from its
  authoritative sources, after pinning the Minecraft, Create and mod-loader versions. Covers
  Ponder how-tos, recipes, stress units, configs, block properties, trains, logistics,
  CC: Tweaked integration, version and loader compatibility, the Fabric port, which Create files
  may be copied, and where addon developers go. Adapts answers for a young player. Use for
  /answer-create-mod, or when a user asks how a Create block works, what a Create recipe or
  stress value is, which Create version fits which Minecraft version, or what changed in a
  Create release. Triggers: "create mod", "Create mod", "mechanical press", "stress units",
  "Ponder", "Create trains", "brass", "andesite alloy", "NeoForge". For vanilla Minecraft, use
  answer-minecraft.
compatibility: >-
  Subject: the Create mod (Creators-of-Create) for Minecraft Java Edition. Live lookups need
  network access; curl and jq make them scriptable. Version facts were checked on 2026-12-05
  and drift, so the skill re-checks them live.
---

# Answer Create mod questions

Create answers go wrong in three ways. The answer can be for the wrong Minecraft, Create or
loader version, come from a fan wiki instead of the mod's own data, or be pitched wrong for who
is asking. This skill fixes all three: pin the versions, read the source the routing table
names, and fit the answer to the reader.

Below, a bare file name means that file under `$SKILL_DIR/references/`. `$SKILL_DIR` is
notation for this skill's own directory, not an environment variable.

| File | What it holds | Read it |
|---|---|---|
| [`references/sources.md`](references/sources.md) | Source map by question type, with status, date, and rejected leads | Before answering anything the routing table does not cover, or to judge a new source |
| [`references/lookups.md`](references/lookups.md) | Exact repo paths, URL patterns and commands: version check, Ponder text, recipes and how to read them, block properties, configs, which files may be copied | Whenever an answer needs a concrete value |

## 1. Pin the versions first

Establish these four facts before answering. Take them from the user, their modpack or their
crash log. If none of those says, state the assumption you answer under.

1. **Edition.** Create exists only on Minecraft Java Edition with a mod loader. A Bedrock
   "Create" is a different, unofficial add-on and out of scope.
2. **Minecraft version.** Create lags the game: most players run it on an older Minecraft
   version than the latest.
3. **Create version and loader.** The main mod ships on NeoForge (1.21.1) and on Forge plus
   NeoForge (1.20.1). The Fabric port is a separate project that lags behind.
4. **Modpack or custom server config.** Packs override recipes, and servers change stress values
   and other config. Values from the sources are **defaults**: say so.

The version landscape moves, so re-check it live (`lookups.md` §Version check). As checked on
2026-12-05:

- Latest Create release **6.0.10, for Minecraft 1.21.1, NeoForge only** (2026-04-21).
- Create for 1.20.1 stopped at **6.0.8** (Fabric: 6.0.8.1) and is not actively fixed.
- **No Create build exists for 1.21.2+ or any 26.x.** The 26.1 port is "In Progress", with no
  ETA given.

Never tell a user that a Create version runs on a Minecraft version unless the Create wiki's
development-status page or the Modrinth listing says so today.

## 2. Route the question

| Question | Source of truth | Label in the answer |
|---|---|---|
| How a Create block works or is set up | Ponder scene text in Create's generated `en_us.json` (`create.ponder.<scene>.*`) | Official (in-game guide) |
| Create recipe for an item | Create's generated recipe JSON, read at the release tag | Official default; packs may override |
| Create block hardness, blast resistance, stack size | `.wiki/block_info/<block>.json` in the generated data | Official |
| Create stress impact or capacity | In game: the item tooltip ("Kinetic Stress Impact" / "Kinetic Stress Capacity"), Engineer's Goggles, or the server's Create config | Default unless the user's config says otherwise |
| What changed in Create version X; was bug Y fixed | GitHub release notes or Create wiki changelogs; issues by number | Official |
| Which Create version fits which Minecraft version or loader | Create wiki development status; Modrinth API | Official |
| ComputerCraft (CC: Tweaked) control of Create blocks | Create wiki `users/cc-tweaked-integration/*` | Official |
| Whether a Create file may be copied into something shipped | Repo `LICENSE.md` (`lookups.md` §Which files you may quote) | Official |
| Building a Create addon | Create wiki `developers/*` (depend-on-create, API docs, tags); Create Discord `#devchat` | Official |
| Vanilla Minecraft mechanics, versions, Java runtime | Out of scope: use answer-minecraft | — |

For anything else, read `sources.md`. A source it lists as rejected is at most a pointer to a
real source, never evidence.

## 3. Answer

- Cite the source and the version it describes, e.g. "Create 6.0.10 Ponder text for the
  Mechanical Press".
- When the user's version differs from the one the source describes, say what may differ, or
  read the source at the user's version (`lookups.md` §Pick the ref).
- When no acceptable source covers the question, say so and name what you checked. Do not fill
  the gap from memory or from fan wikis.
- Give odds as percentages, computed the way `lookups.md` §Recipes says: a processing
  `chance` is a fraction, a sequenced-assembly `chance` is a weight.

### When the asker is a child

Keep the sourcing rules; change the delivery:

- Reply in the child's language, in 2 to 5 short sentences, with at most 3 steps at a time.
  Explain a game word ("stress", "rotation") the first time. Praise effort; never correct
  spelling.
- Check the device first: Create runs only on a computer with Java Edition, never on a tablet,
  phone or console.
- Point to Ponder often: hovering a Create item shows "Hold [key] to Ponder" ("Maintenir [key]
  pour y réfléchir" in French), which plays an animated lesson.
- Teach rather than hand over: ask what the machine should do, suggest one idea, let them try.
- Never a guessed recipe or number: say you are not sure and point to Ponder or a parent.
- Leave to a parent: installing Create or a modpack (fake mod sites carry malware), servers,
  Discord, anything paid. Send no links; ask for no personal information.

For a full child-facing setup (system prompt, safety rules), answer-minecraft carries one in its
`young-player.md`.

## Create's policy on AI tools

The Create repository's `AGENTS.md` (read 2026-11-29) states a "strict 'no LLM contributions'
policy". It "discourages the use of LLM tools for even basic comprehension of the code", and it
tells AI assistants to decline work on that codebase. Respect it:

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
- **Compat recipes are not Create recipes.** Folders like `crushing/compat/` only load next to
  another mod.
- **The official Create wiki has no per-block gameplay pages.** Ponder text and the generated
  data are the official gameplay documentation.
- **Fabric is a separate codebase**, on 1.20.1 only. Behaviour and versions can differ from
  NeoForge Create.
- **Translations are not MIT.** Quote them, but don't bundle `src/main/resources/assets/`
  files into something you ship.
