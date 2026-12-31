# CityWorld: City Kit

Streets, homes, shops, offices and trains for [CityWorld ReForged](https://github.com/Sablednah/CityWorld-ReForged)
cities: almost 400 blocks and items, on the client and the server. CityWorld itself is server-only; it places these through its public
datapack hooks, so this mod is also a worked example of them. `CURSEFORGE.md` is what players read.

**Not released yet.** It needs CityWorld 8.2, which is not out either. This branch is Minecraft 26.1 on NeoForge (`main` is 1.21.11); the other
versions and Fabric follow. `PLAN.md` is the working record: what was asked for, what was built, and what was checked and how.

GPL-3.0-only, like CityWorld.

## Build

Java 25. On the author's machine `tools` is a link to CityWorld's JDKs (git-ignored); with a JDK 25 of your own, leave the two variables out.

```bash
python3 scripts/gen_kit.py        # everything under src/main/resources, KitBlocks.java, client/CarMeshes.java,
                                  # client/TrainMeshes.java
JAVA_HOME="$PWD/tools/jdk25" PATH="$PWD/tools/jdk25/bin:$PATH" ./gradlew build
# -> build/libs/cityworld_citykit-0.1.0+mc26.1.2.jar
```

## What is generated

`scripts/gen_kit.py` writes, from the tables at its top: the textures (drawn by code), blockstates, models, item
files, loot tables, `lang/en_us.json`, `KitBlocks.java`, the car's and the van's meshes (`client/CarMeshes.java`, from the
Blockbench export in `art/models/commuter`), the trains (`scripts/kit_trains.py`: `client/TrainMeshes.java`, their
skins, pictures, recipes and tags, and the two station markers), the data CityWorld reads (`data/cityworld/...` and
`data/cityworld_citykit/cityworld/...`) and the table in `PLAN.md`. It empties `src/main/resources/assets`,
`src/main/resources/data` and `src/main/resources/resourcepacks` first: nothing there is edited by hand. It ends
with a check (every model a blockstate names, every picture a model names, every block's files, every tag entry,
every spawn file's group, block and templates) and stops with an error if anything is missing, and then `scripts/dialect.py` puts
what was written in the form this branch's Minecraft reads (the tables keep `main`'s form on every branch).
`python3 scripts/gen_kit.py --check` runs only the check, over what is on disk.

**What comes from CityWorld: Cyberpunk** (same owner, same licence):
- `scripts/cyber/` is that mod's generator, byte for byte (`diff -r scripts/cyber ../CityWorld-Cyberpunk/scripts`
  shows drift; copied 2026-12-27 from its working tree, on top of its commit `53f4d6bd`). Never edit it here.
- `scripts/cyber_kit.py` runs it under this mod's id and takes what its `DECISIONS` table marks IN. That table is
  the include list: one row for every block of Cyberpunk's catalogue.
- `art/textures`, `art/weights.json` and `art/paintings` are copies of its delivered art for the blocks brought.
- `gen_kit.py`'s `THIN`, `DROP` and `GROUPS` decide how much of its street dressing a city gets and under which
  group (so that both mods installed do not hang two sets of cables). `GROUPS` is the same table as in Cyberpunk's
  `scripts/gen_data.py` and the two change together: the generator stops if they differ.

Everything else under `src/main/java` is written by hand. The blocks' classes (`block/`), the cable's renderer, the
seat and the car's body are copies of CityWorld: Cyberpunk's, with the package renamed. The trains
(`entity/TrainEntity.java`, `TrainItem`, `client/TrainRenderer`) are that mod's rail train with the kit's own
vehicles and an automatic mode added (`PLAN.md` section 6).
