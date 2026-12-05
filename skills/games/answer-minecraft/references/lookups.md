# Minecraft lookups

## Contents

- [Version manifest](#version-manifest)
- [minecraft.wiki](#minecraftwiki)
- [Data generator](#data-generator)

All examples were run on 2026-12-05 and returned the output shown.

## Version manifest

```sh
# Latest release and test build
curl -s https://piston-meta.mojang.com/mc/game/version_manifest_v2.json | jq -c .latest
# {"release":"26.3","snapshot":"26.4-rc-1"}

# Java runtime and release time of one version
curl -s https://piston-meta.mojang.com/mc/game/version_manifest_v2.json \
  | jq -r '.versions[] | select(.id=="26.3") | .url' | xargs curl -s \
  | jq -c '{javaVersion, releaseTime}'
# {"javaVersion":{"component":"java-runtime-epsilon","majorVersion":25},"releaseTime":"2026-09-15T11:23:02+00:00"}
```

`.versions[]` also lists every old release and snapshot with its `type` (`release`, `snapshot`,
`old_beta`, `old_alpha`).

## minecraft.wiki

Community documentation: label it. Send a `User-Agent`.

```sh
# Full-text search
curl -s -A 'kb-lookup/1.0' \
  "https://minecraft.wiki/api.php?action=query&list=search&srsearch=observer&format=json&srlimit=3" \
  | jq -c '[.query.search[].title]'
# ["Observer","Java Edition 16w44a","Java Edition 16w41a"]

# Page text as wikitext
curl -s -A 'kb-lookup/1.0' \
  "https://minecraft.wiki/api.php?action=parse&page=Commands&prop=wikitext&format=json" \
  | jq -r '.parse.wikitext["*"]' | head
```

## Data generator

For exact vanilla registries (block states, item IDs, recipes, loot tables), the server jar's
data generator is authoritative. The procedure is on
https://minecraft.wiki/w/Tutorial:Running_the_data_generator. It needs the Java version named in
the version JSON. It was not run while building this skill.
