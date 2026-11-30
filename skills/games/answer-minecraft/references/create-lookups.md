# Create and Minecraft lookups

## Contents

- [Version check](#version-check)
- [Pick the ref](#pick-the-ref)
- [Ponder text, names, tooltips](#ponder-text-names-tooltips)
- [Recipes](#recipes)
- [Block properties](#block-properties)
- [Stress and config](#stress-and-config)
- [Vanilla lookups](#vanilla-lookups)

All examples were run on 2026-11-29 and returned the output shown. Repo files are read from
`https://raw.githubusercontent.com/Creators-of-Create/Create/<ref>/<path>`, abbreviated `$RAW`
below:

```sh
RAW=https://raw.githubusercontent.com/Creators-of-Create/Create/mc1.21.1-6.0.10
```

## Version check

```sh
# Minecraft: latest release and snapshot, then the Java runtime a version needs
curl -s https://piston-meta.mojang.com/mc/game/version_manifest_v2.json | jq .latest
curl -s https://piston-meta.mojang.com/mc/game/version_manifest_v2.json \
  | jq -r '.versions[] | select(.id=="26.3") | .url' | xargs curl -s | jq .javaVersion

# Create (NeoForge/Forge) and Create Fabric: version, game versions, loaders, date
curl -s https://api.modrinth.com/v2/project/create/version \
  | jq '[.[:6][] | {version_number, game_versions, loaders, date_published}]'
curl -s https://api.modrinth.com/v2/project/create-fabric/version \
  | jq '[.[:3][] | {version_number, game_versions, loaders, date_published}]'
```

On 2026-11-29: latest `26.3`, snapshot `26.4-pre-2`; 26.3 needs Java `25`. Create
`6.0.10+mc1.21.1` [neoforge]; `mc1.20.1-6.0.8` [forge, neoforge]; Fabric
`6.0.8.1+build.1744-mc1.20.1` [fabric, quilt].

Also read the human support matrix on https://wiki.createmod.net/users/development-status. It
says which versions are "Continued Support", "Available", "Skipped" or "In Progress".

## Pick the ref

| Need | Ref |
|---|---|
| A released Create version | Tag `mc<MC>-<create>`, e.g. `mc1.21.1-6.0.10`, `mc1.20.1-6.0.8` (list: https://github.com/Creators-of-Create/Create/tags) |
| Unreleased fixes | Branch `mc1.21.1/dev` (default branch); say the content is unreleased |
| Older lines | Branches `mc1.20.1/dev`, `mc1.19/dev`, `mc1.18/dev`, `mc1.16/dev`, … |
| Fabric port | https://github.com/Fabricators-of-Create/Create, branch `mc1.20.1/fabric/dev` |

Check the ref is the one you think it is:

```sh
curl -s $RAW/gradle.properties | grep -E '^(mod_version|minecraft_version)'
# mod_version = 6.0.10
# minecraft_version = 1.21.1
```

## Ponder text, names, tooltips

Path (same on 1.20.1 and 1.21.1): `src/generated/resources/assets/create/lang/en_us.json`.

| Key prefix | Holds |
|---|---|
| `create.ponder.<scene>.header`, `.text_N` | The in-game Ponder guide, step by step (1052 keys on `mc1.21.1/dev`) |
| `block.create.*`, `item.create.*` | Display names |
| `create.tooltip.*`, `create.gui.*` | Tooltip and screen text |

```sh
curl -s $RAW/src/generated/resources/assets/create/lang/en_us.json \
  | jq -r 'to_entries[] | select(.key | startswith("create.ponder.mechanical_press")) | "\(.key) = \(.value)"'
# create.ponder.mechanical_press.header = Processing Items with the Mechanical Press
# create.ponder.mechanical_press.text_1 = The Mechanical Press can process items provided beneath it
```

Scene keys usually match the block ID, but not always. If a prefix returns nothing, search the
values (`select(.value | test("Press"; "i"))`).

## Recipes

| Minecraft | Directory |
|---|---|
| 1.21.1 | `src/generated/resources/data/create/recipe/<type>/` |
| 1.20.1 | `src/generated/resources/data/create/recipes/<type>/` (plural; the singular path returns 404) |

Types on 1.21.1: blasting, campfire_cooking, compacting, crafting, crushing, cutting,
deploying, emptying, filling, haunting, item_application, mechanical_crafting, milling, mixing,
pressing, sandpaper_polishing, sequenced_assembly, smelting, smoking, splashing.

```sh
curl -s $RAW/src/generated/resources/data/create/recipe/pressing/iron_ingot.json
# {"type": "create:pressing", "ingredients": [{"tag": "c:ingots/iron"}], "results": [{"id": "create:iron_sheet"}]}
```

To find the recipe that **produces** an item, list the directory with the GitHub tree API and
search the results:

```sh
curl -s "https://api.github.com/repos/Creators-of-Create/Create/git/trees/mc1.21.1-6.0.10?recursive=1" \
  | jq -r '.tree[].path | select(startswith("src/generated/resources/data/create/recipe/"))' \
  | grep -i sheet
```

The unauthenticated API is rate-limited. If it refuses, use an authenticated client or browse
the directory on github.com. Modpacks (KubeJS, CraftTweaker, data packs) can replace any
recipe: ask before asserting.

## Block properties

`src/generated/resources/data/create/.wiki/block_info/<block>.json` (643 files on
`mc1.21.1/dev`):

```sh
curl -s $RAW/src/generated/resources/data/create/.wiki/block_info/adjustable_chain_gearshift.json
# {"blast_resistance": 6.0, "flammable": false, "hardness": 1.5, "ignited_by_lava": false,
#  "luminous": false, "stackable": 64, "waterloggable": false}
```

## Stress and config

Stress impact and capacity defaults are not in a data file. They are registered in Java
source, which Create's AI policy covers (see the policy section in `SKILL.md`). Use instead:

- **In game.** Create's tooltips label them "Kinetic Stress Impact:" and "Kinetic Stress
  Capacity:" (`create.tooltip.stressImpact`, `create.tooltip.capacityProvided` in
  `en_us.json`). Ponder says Engineer's Goggles give more detailed information from gauges.
  Which item shows which tooltip was not verified.
- **Server config.** Create registers CLIENT, COMMON and SERVER configs; stress values are a
  configurable section, so a server can change them. The file names and folders follow the
  mod loader's convention and were not verified. Ask the user for their config rather than
  guessing a path.

Config areas, by name: kinetics, stress, trains, logistics, fluids, recipes, schematics, world
generation, equipment.

## Vanilla lookups

```sh
# minecraft.wiki full-text search (MediaWiki API); send a User-Agent
curl -s -A 'kb-lookup/1.0' \
  "https://minecraft.wiki/api.php?action=query&list=search&srsearch=mechanical%20piston&format=json&srlimit=5" \
  | jq '[.query.search[].title]'
# Page text as wikitext
curl -s -A 'kb-lookup/1.0' \
  "https://minecraft.wiki/api.php?action=parse&page=Commands&prop=wikitext&format=json" \
  | jq -r '.parse.wikitext["*"]' | head
```

For exact vanilla registries (block states, item IDs, recipes), the server jar's data
generator is authoritative. The procedure is on
https://minecraft.wiki/w/Tutorial:Running_the_data_generator. It needs the Java version named
in the version JSON. It was not run while building this skill.
