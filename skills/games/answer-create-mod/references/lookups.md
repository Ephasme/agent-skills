# Create lookups

## Contents

- [Version check](#version-check)
- [Pick the ref](#pick-the-ref)
- [Which files you may quote](#which-files-you-may-quote)
- [Ponder text, names, tooltips](#ponder-text-names-tooltips)
- [Recipes](#recipes)
- [Block properties](#block-properties)
- [Stress and config](#stress-and-config)

Examples were run on 2026-12-05 (version check, recipes, licence) or 2026-11-29 (the rest) and
returned the output shown. Repo files are read from
`https://raw.githubusercontent.com/Creators-of-Create/Create/<ref>/<path>`, abbreviated `$RAW`
below:

```sh
RAW=https://raw.githubusercontent.com/Creators-of-Create/Create/mc1.21.1-6.0.10
```

## Version check

```sh
# Create (NeoForge/Forge) and Create Fabric: version, game versions, loaders, date
curl -s https://api.modrinth.com/v2/project/create/version \
  | jq '[.[:6][] | {version_number, game_versions, loaders, date_published}]'
curl -s https://api.modrinth.com/v2/project/create-fabric/version \
  | jq '[.[:3][] | {version_number, game_versions, loaders, date_published}]'
```

On 2026-12-05: Create `6.0.10+mc1.21.1` [neoforge] (2026-04-21); `mc1.20.1-6.0.8` [forge,
neoforge]; Fabric `6.0.8.1+build.1744-mc1.20.1` [fabric, quilt].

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

## Which files you may quote

The repo's `LICENSE.md` splits it in two:

- `src/main/resources/assets/` is **All Rights Reserved**. That includes the hand-made
  translations, e.g. `src/main/resources/assets/create/lang/fr_fr.json`.
- Everything else is **MIT**, including all of `src/generated/` (`en_us.json`, recipes, block
  info).

Quoting a line in an answer is fine either way. Copying a file, or a large extract of one, into
something you ship (a skill, a document, an app) is only clear for the MIT files, with the MIT
notice alongside.

The "Hold [W] to Ponder" tooltip comes from the separate Ponder library
(https://github.com/Creators-of-Create/Ponder, MIT), not Create: key `ponder.ui.hold_to_ponder`
in `common/src/main/resources/assets/ponder/lang/en_us.json` ("Hold [%1$s] to Ponder"; French:
"Maintenir [%1$s] pour y réfléchir").

## Ponder text, names, tooltips

Path (same on 1.20.1 and 1.21.1): `src/generated/resources/assets/create/lang/en_us.json`.

| Key prefix | Holds |
|---|---|
| `create.ponder.<scene>.header`, `.text_N` | The in-game Ponder guide, step by step (167 scenes, 1052 keys on `mc1.21.1-6.0.10`) |
| `create.ponder.tag.*` | Ponder index categories and their descriptions |
| `block.create.*`, `item.create.*` | Display names |
| `create.tooltip.*`, `create.gui.*` | Tooltip and screen text |

```sh
curl -s $RAW/src/generated/resources/assets/create/lang/en_us.json \
  | jq -r 'to_entries[] | select(.key | startswith("create.ponder.mechanical_press.")) | "\(.key) = \(.value)"'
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
curl -s $RAW/src/generated/resources/data/create/recipe/mixing/brass_ingot.json | jq -c '{heat_requirement, ingredients, results}'
# {"heat_requirement":"heated","ingredients":[{"tag":"c:ingots/copper"},{"tag":"c:ingots/zinc"}],"results":[{"count":2,"id":"create:brass_ingot"}]}
```

To find the recipe that **produces** an item, list the directory with the GitHub tree API and
search the results:

```sh
curl -s "https://api.github.com/repos/Creators-of-Create/Create/git/trees/mc1.21.1-6.0.10?recursive=1" \
  | jq -r '.tree[].path | select(startswith("src/generated/resources/data/create/recipe/"))' \
  | grep -i sheet
```

Reading the files:

- **Crafting recipes** sit in `crafting/<group>/` (`kinetics`, `logistics`, `materials`,
  `appliances`, `copper`, `curiosities`, `schematics`, `palettes`). Files at the top of
  `recipe/` are decorative stonecutting and window recipes.
- **Other mods' recipes** sit one level deeper (`crushing/compat/`, `splashing/mekanism/`, …)
  and carry a `neoforge:conditions` entry of type `neoforge:mod_loaded`: they exist only when
  that mod is installed. Leave them out of a vanilla-plus-Create answer.
- **`chance`** on a processing result is a fraction (`0.75` = 75 %). On a `sequenced_assembly`
  result it is a **weight**: the odds are weight ÷ sum of weights, with a missing chance
  counting as 1. `precision_mechanism` gives 120 / 150 = 80 %.
- `heat_requirement` is `heated` or `superheated` (Blaze Burner under the Basin).
- `create:item_copying` and `create:toolbox_dyeing` have no ingredients in data: the rule lives
  in code.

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
