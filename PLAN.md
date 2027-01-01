# CityWorld: City Kit — the plan

The owner's brief (2026-12-26), word for word, is in CityWorld's memory note `cityworld-client-addon-city-stuff`:
CityWorld is server-only; this is the companion mod (client and server) of "all the furniture, building blocks, road
materials, signs and vehicles that make a city look more like a city. So one pack can do what we've used many packs
for. But should work alongside them too." GPL-3.0-only. Mod id `cityworld_citykit`.

## 1. The spike (2026-12-27): one slice of each family, end to end. NOTHING COMMITTED, one line (1.21.11 NeoForge)

Everything generated comes from `scripts/gen_kit.py` (blocks, models, textures, lang, loot, the CityWorld data,
`KitBlocks.java`, the car's mesh): change the script and run it, never its output. It ends with a check that every
model and texture a blockstate names exists. (Section 4 is what was added on top of the spike, the same day.)

| Slice | Ids | Real | Placeholder |
|---|---|---|---|
| Road | `asphalt`, `asphalt_line`, `asphalt_pothole`, `kerb` | CityWorld lays all four by data | the pothole is a model only (a whole block to walk on); the kerb is a lip, not a slab (it turns corners since that night: section 5) |
| Street dressing | `street_light`, `road_sign` | the lamp stacks to CityWorld's post height; the sign stands on pavements facing the road | the sign is scattered by a spawn file, not stood at junctions (hook 1 below) |
| Furniture | `office_chair`, `desk`, `pc`, `sofa`, `tv`, `toilet` | each joins its `furniture/<role>` pool and CityWorld furnishes with it | one colour each; static screens. The sofa turns corners (2026-12-27 evening, below) |
| Vehicle | entity and item `car` | driven by its rider on the ground, steers, climbs a kerb; CityWorld parks it at kerbs | wheels placed by numbers; no sound, fuel, damage; nothing keeps it on a bridge; the front wheels do not turn |
| ATM | `atm` | a screen with the Standards balance; `atm.withdraw` (on) sells one emerald for `atm.emeraldPrice` (100) | the cabinet's art |

Every texture is drawn by the script and is placeholder art, but the car's paint and glass (CityWorld: Cyberpunk's
Commuter). No recipes yet. Settings: `atm.withdraw`, `atm.emeraldPrice`, `car.topSpeed|acceleration|braking|steering`;
still constants: the car's `STEP`, `ROLL`, `REVERSE`, `BITE`, `CRASH` and the ATM's `REACH`.

**Checked** (seed 8675309, a Modern world):
- Headless (CityWorld master: 8.1.0 and its uncommitted 8.2 hooks), counted from a 29 by 29 chunk region (no
  `populateLots FAILED`): 37,123 asphalt, 3,196 centre lines, 2,286 kerbs, 12 potholes, 1,140 street light blocks,
  44 sign blocks, 2,481 office chairs, 1,228 desks, 430 computers, 1,674 sofas, 178 televisions, 15 toilets, 3 cash
  machines, 11 cars parked.
- On the dev client (NeoForge 1.21.11, the released CityWorld 8.1.0 jar; pictures in `run/screenshots/`): the road
  with its line, kerbs and lamps and a car at the kerb; the sign; a desk with its computer; sofas; a toilet; the
  cash machine on its pedestal. The car driven: 38 blocks in 80 ticks, a left turn, up a kerb.
- The ATM against Standards 1.13.4: "Balance: ₡100", the button takes the 100 and puts an emerald in the hotbar,
  a second press answers "Not enough money". Without Standards: "No bank here." and no button.
- The jar reads 0 for anything that can stop a server (`scripts/scan_jar.sh` of CityWorld, proved on a planted jar).

**The sofa turns corners (owner, 2026-12-27: "the sofas for citykit will need a corner piece as well and connecting
like stairs").** The kit's own `sofa` is `make="sofa"` in `scripts/gen_kit.py`: a `SofaBlock` (the class the three
sofas from Cyberpunk always had), four corner models beside the straight one, a blockstate of 20 states. All four
sofas carry `reconnect: true` in CityWorld's furniture data map, so a generated run has its shapes set; CityWorld's
8.2 test build also lays such a sofa as an L half the time. Counted headless with that build: 25 corner sofas in a
radius-5 region (kit's `sofa` 7, leather 4, black leather 5, worn 9), each with the sofa it turns toward. On
released CityWorld 8.1.0 a generated sofa run is straight (one row along a wall) and corners appear where a player
builds an L. NOT seen on a client by me: the corner models' look is unchecked.

**Not checked:** sitting (chair, sofa, toilet); the passenger seat; the car on a bridge, in water, with a second
player, on a dedicated server; items in the hand and the creative tab; the config screen; the worn-street road kind
on a map of its own (12 potholes were counted, not looked at); other road mods installed beside it (Ultimate Car
Mod's asphalt wins the road pool: the probe ran with it moved aside).

## 2. What CityWorld cannot be told by data yet (hooks to add there, documented, for any pack)

1. **Road signs by tag.** `Support/RoadKit.sign` finds signs only by Macaw's block names in the surface's namespace
   (`stop`, `dead_end`, `speedlimit_<n>`, `city_<n>_sign`, `roadsign_rod`); the line and the kerb have a tag
   fallback (`road_kit/<ns>/<surface>/...`), the signs do not. (Section 5: the kit now HAS blocks of those names,
   so it is found; a pack whose signs are named otherwise still is not.)
2. **A cash machine that needs no pedestal.** `Support/Atms` always stands the machine on a base block.
3. **"Prefer this road".** `#cityworld:fittings/road` is one pick a world among every road mod installed.
4. **A computer wants a pooled desk** (`Rooms/PlatRoom.drawDesk`): with no desk in `furniture/desk` no computer is
   placed. The kit ships a desk for that; a pack with a computer and no desk gets nothing, silently.
5. **A house's stairs apart from a stairwell's.** `#cityworld:fittings/stairs` is ONE pool for the staircase of a
   house (`StructureOnGroundProvider.drawStairRun`) and for every building's stairwell
   (`FinishedBuildingLot` 323: `MaterialTags.pick(FITTINGS_STAIRS, chunkOdds, null)`), and a pool with anything in
   it always supplies the pick. So the kit's wooden stairs, pooled for houses, are also every office tower's
   stairwell. There is no way to say "indoors of a house only", nor "this wood for this house".
   **Half answered (2026-12-28):** CityWorld's working tree (8.2, uncommitted there) reads
   `#cityworld:fittings/stairwell` for a building's stairwell before `fittings/stairs`
   (`FinishedBuildingLot` 325), and the kit fills it with `fire_escape_stairs` (`POOLS` in `gen_kit.py`; since
   2026-12-28 midday with three indoor stairs instead, section 7), so the wooden stairs are a house's again. On released 8.1.0 the tag is read by nothing. Not run with the tag filled.
6. **A banister by anything but the tread's name.** The railing, landing and landing rail are found only as
   `<tread minus _stairs>_railing|_platform|_balcony` in the tread's namespace (`MaterialTags.stairPart` 456), and
   only a house's stair run stands them: a stairwell stands the tread and the landing, never a banister.
7. **A roof for this house.** With anything in `#cityworld:fittings/roof`, every pitched roof is a pick from the
   pool unless a block is named `<the house's roof block>_roof` (`pickRoofBlock` 986): a pack cannot say "slate on
   stone houses, tiles on brick ones", and the kit's three roofs are dealt by the dice alone.
8. **A road kind's file can only be replaced whole.** To put the worn asphalt on CityWorld's industrial roads the
   kit ships its own copies of `industrial_road.json` and `industrial_yard_road.json` under CityWorld's names
   (section 5). A change CityWorld makes to its files is not followed until `gen_kit.py` is run again (it stops
   and says so where CityWorld is checked out beside this repo).
9. **A station a train can tell (section 6).** CityWorld lays a block under the rail at a stop (lapis) and a
   terminus (gold) only when Improvement Minecarts is installed (`Railway.marksStops(boolean)` 221), and the two
   blocks are constants (`Railway.STOP_BLOCK`, `TERMINUS_BLOCK` 197). The smallest hook: `marksStops` also true
   when a block tag names a marker, and the two constants become `stopBlock()` and `terminusBlock()`, the first
   block of `#cityworld:fittings/rail_stop_marker` and `#cityworld:fittings/rail_terminus_marker`, else lapis and
   gold. The three callers stay as they are (`Subway.stops` 1149, `CountryRailDrawing.trainMods` 1299,
   `RailwayDrawing` 280). The kit would then fill the two tags with `station_marker` and `terminus_marker`, and
   every station of every line, mainline and subway, stops an automatic train with no other mod installed.
   **BUILT 2026-12-28 in CityWorld's 8.2 working tree (uncommitted there; `Railway.stopBlock`, `terminusBlock`,
   `isStopMarker`, `MaterialTags.FITTINGS_RAIL_STOP_MARKER` / `_TERMINUS_MARKER`), and the kit fills both tags
   (`POOLS` in `gen_kit.py`).** A world on released CityWorld 8.1.0 has none of it.

## 3. Next (the owner's call on order and breadth)

Built since the spike: dangling cables and girders, fire escapes, ducting and air-conditioning boxes, paintings
(section 4); corner kerbs, a stop line, the worn road, three sloped roofs, indoor stairs and banisters in every
wood, 35 road signs (section 5); a metro and a mainline train with an automatic mode that waits at stations
(section 6: next for them, a way for a player to couple a carriage, sounds, real models, and CityWorld's hook 9).
The rest of the brief's list, none of it built: more road surfaces and tracks,
paths, vans, trucks and wrecks, book stacks, paper trays,
desk phones, baths, ceiling fans and lights, escalators, tills. Then the other five Minecraft lines and Fabric,
recipes, sounds, a CURSEFORGE.md.

## 5. The owner's first look, answered (2026-12-27 night). NOTHING COMMITTED; seen on a DEV client 2026-12-28, not in his game

Owner, 2026-12-27, from his screenshots: "need inner corner and outer corner kerbs"; "level crossing - could do
with a dedicated marking asphalt block for there"; "can the 'industrial' road style have its own lighter coloured
worn asphalt block. With pothole/crack blocks instead of the stone - and its own marking blocks"; "needs a few
'roof' blocks - for houses - to replace the stair roofs. Slate, red roof tiles and a wooden slat one. as well as the
stair and banisters for inside houses (like macaws, or like the fire exit). In a few styles, maybe if we can make
it so it adds a set for each wood type"; "if we can add more road signs too - the tunnel ones, dead end, give way
- the 30.50.60.70 speed signs for uk - and appropriate speeds for US."

150 blocks more (163 of the kit's own), all from `scripts/gen_kit.py`, pictures painted by it; the wooden pieces
and the roofs' undersides wear the game's own plank pictures by reference.

| Family | Blocks | What CityWorld does with it | What is placeholder |
|---|---|---|---|
| Kerb corners | `kerb` gained `shape` (a stair's five: `straight`, `inner_left/right`, `outer_left/right`; `facing` is the side the lip stands against) | CityWorld's 8.2 test build sets the shape itself (`RoadLot` 3052, 3098, 3108); among a player's kerbs it is derived as a stair's is | a corner CityWorld laid keeps its shape until its partner kerb goes; five box models |
| Stop line | `asphalt_stop_line`, `worn_asphalt_stop_line` (no facing: the whole top is paint) | found by name `<surface>_stop_line` (`RoadKit` 81, in the 8.2 test build) | |
| Worn road | `worn_asphalt`, `_crack`, `_pothole`, `_half_broken_line`, `_crosswalk`, `_manhole`, `_slab`, and the tag `road_kit/cityworld_citykit/worn_asphalt/kerb` (the kerb) | the kit REPLACES CityWorld's `industrial_road` and `industrial_yard_road` road kinds (10 worn : 1 pothole : 1 crack, every other field CityWorld's); the marks are found by name, the kerb by the tag | the centre line is the dashed one (as the asphalt's); the pothole is a model only |
| Roofs | `slate_tile`, `clay_tile`, `wood_slat` (whole blocks: the gable's wall), each with `_roof` (the slope) and `_top_roof` (the ridge cap) | the three slopes are in `fittings/roof`; the ridge and the gable are found by name from the slope (`ridgeFor` 1032, `gableWallFor` 1005) | the slope IS a vanilla stair (so CityWorld lays and joins it as one) wearing a true 45 degree plate: it still collides, outlines and hides its neighbours' faces as a stair does |
| Indoor stairs | for each of twelve woods, two styles (`open`: treads on two strings; `closed`: boxed): `<wood>_<style>_stairs`, `_railing` (the banister), `_platform` (the landing), `_balcony` (the landing's rail): 96 blocks | the 20 stairs of the ten overworld woods are in `fittings/stairs`; the other three pieces are found by name from the stair (`stairPart` 456) | two styles, not three; CityWorld's `style` (classic, harp, smooth) is not a property of these, so it is ignored; crimson and warped are built but not pooled |
| Road signs | `roadsign_rod`; `stop`, `give_way`, `dead_end`, `tunnel`, `steep_ascent`, `steep_descent`, `motorway`, `motorway_end`, `speedlimit_10` to `_120` (round, with an `end` face); and `speedlimit_<n>_us`, `give_way_us`, `dead_end_us`, `tunnel_us` | found by name (`RoadKit.sign` 222, `rod` 84): one block on top of its rods (`placeRoadSign` 3709), `facing` the way the picture looks | 32 pixel pictures in a five pixel font; the US speed signs have no `end` face; no city or route signs |

**Checked, and how:**
- `gen_kit.py` twice gives the same files (a hash of every file under `src/main/resources` and of `KitBlocks.java`);
  `--check` passes; `./gradlew build` passes; `scan_jar.sh` reads `halt/exit=0 Timings=0 debug=0`.
- Every new blockstate file keyed by state covers exactly its block's states (a one-off check, proved first on a
  kerb file with a shape planted and one withheld).
- The models DRAWN, not seen in the game: `scripts/render_models.py` reads the generated blockstates, models and
  pictures and draws a few blocks by what the game's source says it does with them (element rotation, uv, the
  blockstate's turn, cut-out pixels). Drawn and looked at: a hip roof and a gable roof of each covering, a valley
  (inner corners), the worn road with every mark and both kerb corners, a house's stair run as `drawStairRun` lays
  it in both styles, a flight railed by a player, five signs on their rods, and a sheet of every sign's picture.
  That is a drawing from a reading of the source: the game has not been asked.
- The two road kind files are compared with CityWorld's own at each run (every field but the surface equal).

**NOT checked (nobody has started a game with this jar):** that the mod loads; that CityWorld finds each block
(the names and tags were read from its source, lines above, not run); that the kit's road kind files win over
CityWorld's (the mods.toml template has `ordering="AFTER"` on the `cityworld` dependency: read, not measured);
the collision boxes; how the roof's plates meet in the game's light; the ridge cap reading its neighbours during
generation; what a stairwell of an office tower looks like in open wooden stairs.

**What follows from the pools, for the owner to see before calling it right:** with the kit in, EVERY pitched
house roof is one of the three roofs and EVERY staircase and stairwell is one of twenty wooden stairs (hooks 5 and
7 above are what would narrow that).

**The stairwell, since (2026-12-28):** a probe of the main session's counted 1,804 of the kit's wooden stairs in
tower stairwells. CityWorld's working tree now reads `#cityworld:fittings/stairwell` first for a building's
stairwell, and the kit ships that tag holding `fire_escape_stairs` (the metal flight of section 4), leaving the
wooden sets to houses. The tag is generated and in the jar; the count has not been taken again with it.

**Seen on a dev client, 2026-12-28 01:35 to 02:12** (the CityWorld session; CityWorld's dev client on 1.21.11 with
the kit jar and CityWorld's 8.2 working tree, the railway town of seed 8675309; pictures in
`~/.cache/cityworld-citykit/shots1`, `shots2`, `shots3`): kerbs with their corner pieces round a pavement that
juts out; a level crossing with the stop line across the road and its sign standing on the pavement; the worn
road of an industrial street with its potholes, its own centre line and kerbs, meeting the dark asphalt; a clay
tile roof and a wood slat roof on houses, ridge and gable ends; an oak closed staircase and a mangrove open-tread
one, each with its banister, in houses; a tower's stairwell in the steel fire-escape stair. Each looked right.
A fourth look at 03:10 on the owner's seed (`shots4`): a STOP sign and a US "SPEED LIMIT 30" plate on their posts,
read from the road; a slate roof; and his own screenshot spot (353, 386), where the crossing's sign now stands on
a stone block beside the lamp's base. **Not looked at on a client:** the UK signs (that world drives on the
right), the balcony and landing pieces close up, the L sofa.

**The "Failed to create block entity ... bin ... got air" log lines: cause found and fixed in CityWorld's 8.2
working tree, 2026-12-28.** CityWorld draws a railway, a station and a level crossing last and straight into the
chunk; a chunk still being made keeps a block's contents apart from the block, so the dumpster went and its record
stayed. Those drawings now take the record with the block (`worldgen/Drawn.set`). Measured on a Cyberpunk probe
(its dumpsters do the same): 4 such lines before, 0 after, the dumpster watched to the step that removes it. It
never changed a block; the kit needs nothing. In the owner's game the lines stop with the CityWorld test jar that
has the fix.

**An idea the lobby fit-out leaves for the kit (CityWorld 8.2, not built):** a letter-box block for
`#cityworld:furniture/mailbox` (CityWorld stands chiseled bookshelves in a lobby while the pool is empty), and
room files for `lobby/reception`, `lobby/mail`, `lobby/lounge`.

## 6. Trains (2026-12-28): a metro and a mainline train on ordinary rails, with an automatic mode. NOTHING COMMITTED

(Their size, shape, seats and collision box have changed since: section 9.)

The owner: "also need a metra train and mainline train for citykit", and from the brief: "Or own trains that run in
subway and mainline. Similar to cyber punk but running on regular rails (would be good if they had an auto mode tho -
there they drive and wait at stations - maybe detecting station blocks under the track)."

**Built.** The train is Cyberpunk's (`entity/RailTrainEntity`, its PLAN.md section 6p) carried into this mod as
`entity/TrainEntity`, `entity/TrainItem`, `client/TrainRenderer`, `client/TrainModel`: its own classes and ids, so
both mods can be installed. It needs no track of its own: it runs on any rail block (`BaseRailBlock`, so vanilla's
four and a mod's).

| Id (entity and item, `cityworld_citykit:`) | What | Recipe (in the recipe book once its first ingredient is held) |
|---|---|---|
| `metro_train` | the metro's driving car: pale body, teal band, a cab at the nose | `metro_car` + redstone block (shapeless) |
| `metro_car` | the metro's carriage | iron, glass pane, iron / iron, minecart, iron / three smooth stone slabs |
| `mainline_train` | the mainline locomotive: red body, pale band | `mainline_car` + redstone block + blast furnace (shapeless) |
| `mainline_car` | the mainline carriage | iron, glass pane, iron / iron, minecart, iron / three iron |

- **Driving** is as Cyberpunk's: whoever sits in a driving car drives with forward and back (read on the server),
  a carriage follows the vehicle named by its `cityworld.couple:<uuid>` tag (CityWorld's convention for a parked
  train). A vehicle broken drops its item; the items are on the kit's creative tab after the car.
- **Settings** (`cityworld_citykit-common.toml`, group `trains`; each is our default, none tried by the owner):
  `topSpeed` 0.6 blocks a tick, `acceleration` 0.01, `braking` 0.03, `couplingLength` 3.35, `automatic` true,
  `cruiseSpeed` 0.4, `stationDwell` 200 ticks; since: `edgeWait` 100 ticks (section 10).
- **Automatic mode.** The driver's jump key (sneak and use a driving car did it too until section 10: that is
  couplings only now): the action bar says "Automatic: on. It
  stops at stations and turns back at the end of the line." or "Automatic: off. The driver has the controls." It
  then runs at `cruiseSpeed` the way it was rolling (nose first from a stand), draws up by its brake's curve, waits
  `stationDwell`, and goes on. It stops at:
  - a **station**: a rail over a block of `#cityworld_citykit:station_stop` (the kit's `station_marker`, and a lapis
    block), or the middle rail of a run of straight level rails with a block of `#cityworld_citykit:platform_edge`
    (yellow concrete) beside them at rail height;
  - a **terminus**: a rail over a block of `#cityworld_citykit:station_terminus` (the kit's `terminus_marker`, and
    a gold block): it waits and goes back the way it came;
  - the **end of the track** (or a carriage it pushes reaching it, or something solid): it waits and goes back;
  - the **edge of what the server is running**: it stands there `edgeWait`, and goes back (since section 10's last
    point; at first it stood until the track ahead was running again).
  It keeps a coupling's length off any train ahead (the kit's, and by the entity tag `#cityworld_citykit:trains`
  Cyberpunk's and Choo Choo's). The mode, the way, the wait and the stop it has served are saved with the train.
- **Cost.** A train never loads a chunk: every block it reads is behind `Level.isLoaded` or in the chunk of a
  rail it has already found loaded (read in the code; not measured as a chunk count), it looks ahead only as far
  as it needs to stop (about five blocks at the default speeds, plus its own length when it pushes), and it does
  nothing unless its own chunk ticks. No time was taken of a tick with many trains.
- **Two blocks** a player lays UNDER a rail: `station_marker` ("Station Stop Marker": smooth stone + lapis lazuli)
  and `terminus_marker` ("Terminus Marker": smooth stone + gold ingot).

**What CityWorld is told, by data.** Four plain entity tags (not a look's copy, so a Cyberpunk world keeps
Cyberpunk's trains): `#cityworld:subway/locomotive` = `metro_train`, `#cityworld:subway/carriage` = `metro_car`,
`#cityworld:railway/locomotive` = `mainline_train`, `#cityworld:railway/carriage` = `mainline_car`.
- **Subway:** a Modern or Apocalypse world as shipped parks a metro train in half its subway halls
  (`subways.oddsOfTrain` 0.5, `subways.trainCarriages` 2). Nothing to switch on.
- **Mainline:** needs "Mainline railways" on (`roads.kinds.railways.enabled`: on by itself in a world made with CityWorld 8.2, off in an older one); a train then stands
  at a terminus track at `cities.railways.oddsOfTrain` 0.5, and at a through station only with
  `roads.kinds.railways.throughTrains` above 0 (CityWorld 8.2). The `railway/*` tags are read by CityWorld 8.2
  (uncommitted there): on 8.1.0 a railway parks the SUBWAY's pair, so the metro train.
- With Choo Choo also installed the plain pools hold both makes, and CityWorld draws the locomotive and the cars
  separately: a parked train can mix them.

**What automatic mode finds in a CityWorld world, read from CityWorld's source and NOT run:**
- a subway hall's platform edge is yellow concrete beside each track at rail height (`Support/Subway` `EDGE`), so a
  train should stop at the middle of each hall; a hall the track ends in is served at the track's end;
- with Improvement Minecarts installed CityWorld already lays a lapis block under the rail at a stop and a gold
  block at a terminus (`Railway.marksStops`, `STOP_BLOCK`, `TERMINUS_BLOCK`), which the two tags hold;
- **a mainline station without Improvement Minecarts has nothing a train can tell**: its platform edge is smooth
  stone, which is also every tunnel's wall. That needs hook 9 of section 2. Until then a train runs through a
  mainline station and turns back at the buffers.

**Run in a CityWorld world, 2026-12-28 02:00 to 02:12** (by the CityWorld session: its dev server and dev client
on 1.21.11, the kit's jar of 01:58, CityWorld's 8.2 working tree with hook 9, Improvement Minecarts taken out, a
pack with `cities.railways.oddsOfTrain`, `roads.kinds.railways.throughTrains` and `subways.oddsOfTrain` at 1; seed
8675309, the town at chunk 52,-156, radius 7):
- **CityWorld parks them:** read from the saved entities, 4 `mainline_train` with 8 `mainline_car` at two mainline
  stations (one on a viaduct) and 1 `metro_train` with 2 `metro_car` in a subway hall, each train its two
  carriages 3.35 apart. Seen on the dev client: the red trains at both stations, the metro train in its hall.
- **CityWorld marks the stops:** 6 `station_marker` blocks, each under a plain rail (2 at each mainline station, 2
  in the hall). No terminus was in the area, so `terminus_marker` laid by CityWorld was NOT seen.
- **Automatic at a CityWorld station** (dev client, the mode set by `data merge entity ... {Automatic:1b}`, not by
  a player's sneak-use): a parked train set off coupled at about 0.35 a tick and ran out of the station up the
  line; one sent the other way came to the marker 9 blocks off, stood over it (x 865.5, the marker at 865) for
  five samples 40 ticks apart, and went on.
- **Not looked at there:** the yellow platform edge alone stopping a train in a hall (the hall had markers), a
  terminus, the end of a line, two trains on one track, a player riding, how far a train runs out of ticking
  chunks. The marker's picture is loud (red, yellow, blue) and shows between the sleepers.

**Placeholder:** every model (boxes from `scripts/kit_trains.py`: a body, windows, doors, a roof, bogies, lamps),
both skins, the four item pictures, the two markers' pictures, the recipes. No sounds. No doors that open, no
lights, no interior beyond a bench. Riders sit in single file. A carriage a player places is NOT coupled to
anything: there is no coupling action yet (CityWorld's parked trains come coupled; `/tag` does it by hand). Only
the minecart-sized box at a vehicle's middle can be clicked.

**Checked headless** (the dev dedicated server of this repo on a flat world, port 25641, a temporary rig behind a
system property, removed afterwards; the rigs, their logs' lines and the pictures are in
`~/.cache/cityworld-citykit/trains/`). Defaults throughout; 2,600 ticks, every vehicle's place logged each tick:
- a metro train of three on 78 blocks of track: top speed 0.400; it stood on the rail over a `station_marker`
  (x 1050.500), at the middle of sixteen rails edged in yellow concrete (1068.500), at the edge of the ticking
  chunks (1087.500, for 101 ticks, until the chunks beyond were forced) and at the end of the track (1103.500),
  went back, served the two stations again, stood with its far carriage on the last rail of the other end, and set
  off again: ten stands, every wait at a station or an end 202 ticks (the last cut by the run's end). Coupling
  gaps 3.350 least and most; no speed change over 0.059 a tick;
- a mainline train of three between a `terminus_marker` and the track's end: eight stands of 202 ticks, alternately
  over the marker (1070.500) and at the end;
- a metro train of three round a corner, up a ramp of three and on to a marker and the track's end: ten stands
  (nine of 202 ticks, the last cut by the run's end), the same three places each lap; with both on one straight
  level piece the gap was 3.350 to 3.513, round the corner and over the ramp the straight-line distance fell to
  2.576 (the track's length between them was not measured there);
- a train behind a parked locomotive stopped 3.350 short of it (1057.150 behind 1060.500) and stood for the run;
- after stopping the server and starting it on the save: twelve of twelve vehicles read back with their mode and
  couplings, and the three automatic trains with a clear track went on with their runs;
- a carriage's item used on a rail stood one there and left the hand empty; used where there is no rail, nothing,
  and the item stayed in the hand (a fake player, the item's own code);
- a sneaking (fake) player's use switched a driving car to automatic (it ran) and did nothing to a carriage;
- an automatic train that reached the track's end with another automatic train behind it: the follower stopped
  3.35 short (its carriage closed to 3.21 for a moment as it did), and when the first was due to go back both
  stood, for the 530 ticks left of the run. One track takes one automatic train, or needs a loop.
- **Found and fixed by these runs:** a train pushing its carriages to the end of the track stood there for ever
  (the last rail in a ticking chunk was taken for the edge of the running world); a driver who boarded with the
  jump key down switched the mode by boarding.

**Seen on a client** (this repo's dev client on WSLg, muted, five short runs by the `cwshots` rig, each closed):
the four vehicles drawn on rails with their skins, from the side, the front and above; the four items on the
creative tab; both markers as blocks; a sneak-use on the driving car showing "Automatic: on..." on the action bar
and the train running to the marker and stopping over it (x 1052.50); the driver's jump key showing "Automatic:
off..." and the train then staying put for 300 ticks; forward and back keys driving it; boarding with jump held
switching nothing (60 ticks at 1046.50), and the next press switching it on.

**NOT checked:** a CityWorld world at all (no train of the kit has been seen parked by CityWorld, in a subway
hall or at a station; the four tags were read against CityWorld's source, and the 8.2 hooks that read `railway/*`
are uncommitted there); the yellow platform edge in a real hall; the lapis and gold blocks with Improvement
Minecarts; powered, detector and activator rails under a train; a slope or a corner INSIDE a platform; a second
player; a dedicated server with a real client; the recipes in a crafting table (they loaded without an error); the
settings screen; the chunk count with and without a train; Cyberpunk or Choo Choo installed beside it. On two of
the client runs the server saw the jump key down as the script's player boarded with no key held by the script:
why was not found (it is what showed the boarding fault).

## 7. Letter boxes, mailboxes, a picket fence and indoor stairwell stairs (2026-12-28 midday). NOTHING COMMITTED, NOT SEEN IN ANY GAME

The owner, 2026-12-28: "can we make a mailbox block for the lobby in city-kit - as well as mailboxes for the
streets outside house", "can we make a white picket fence block", and of the stairwells: "the metal fire escape
steps aren't quite right for interior - model wise ok - just the look - need some nicer stairs for indoors."

**Built** (all through `scripts/gen_kit.py`; one new class, `block/MailboxBlock`; eleven blocks, every picture
drawn by the generator, no name, figure or postal mark on any):

| Id (`cityworld_citykit:`) | Name | What | CityWorld pool it is in |
|---|---|---|---|
| `mailbox_bank` | Letter Boxes | a bank of eight letter-box doors on a cabinet 6 deep against the wall behind it, the whole width and height of its cell (`ClutterBlock`, box 0,0,10 to 16,16,16); `facing` is the way the doors face | `furniture/mailbox` (and so the furniture data map, `facingOffset` 0) |
| `mailbox`, `white_mailbox` | Mailbox, White Mailbox | a kerbside box with a round top on a post, galvanised on a wooden post or white on a white one, a red flag on the right of whoever stands at its door; `facing` is the way the door faces; two collision boxes (post, box) | `fittings/house_mailbox` (new) |
| `white_picket_fence` | White Picket Fence | the game's `FenceBlock` with models of its own: a capped post, an arm to each side it joins, five pointed pickets to a block, two rails | `fittings/garden_fence` (new; the fence only) |
| `white_picket_fence_gate` | White Picket Fence Gate | the game's `FenceGateBlock` (oak's sounds): two leaves of pickets between slim posts; `facing`/`open`/`in_wall` as the game's | found by name from the fence |
| `concrete_stairs`, `terrazzo_stairs`, `carpeted_stairs` | ... Stairs | the fire escape's stair (`RailStairBlock`, its shape element for element) in three indoor finishes: solid treads with a nosing, closed risers; a dark steel, brass or wooden handrail as its `left`/`right` state | `fittings/stairwell` |
| `concrete_platform`, `terrazzo_platform`, `carpeted_platform` | ... Landing | a whole block in the stair's finish, its top the landing's floor | found by name from the stair |

- **Tags of the game's:** `minecraft:fences` and `wooden_fences` (block and item) hold the fence, `fence_gates`
  (block and item) the gate: that is what makes the fence join other wooden fences, gates and solid faces
  (`FenceBlock.connectsTo` reads the tags). `minecraft:stairs` (block) gained the three stairs beside the fire
  escape's. Tools: an axe for the fence, the gate and the carpeted stair and landing; a pickaxe for the rest.
- **`fittings/stairwell` is now the three indoor stairs**, one pick a building; `fire_escape_stairs` left it and is
  in the district copy `district/industrial/fittings/stairwell` instead.
- **Not built:** a container in either mailbox (the bank could be a `StorageBlock`, which is the bin's 27 slots and
  loot, by changing its registration and giving its state an `open`; the kerbside one would need a `BinBlock` of
  its own shape); recipes (the kit's own blocks have none); fire catching the fence (the game sets that in
  `FireBlock`, not in a block's properties); a `_railing` or `_balcony` for the new stairs (a stairwell stands
  none); the `c:` fence tags.

**What CityWorld has to know.**
- Both mailboxes front the way `facing` says, as every piece of the kit does: the bank's doors face `facing` and
  its back is against the block behind (place it with `facing` = into the room); the kerbside box's door faces
  `facing` (toward the street).
- The fire escape has NO `_platform` (its landing is `fire_escape_grate`), so a stairwell of it keeps CityWorld's
  own landing block. The three new stairs each have one.
- **The handrails do not appear by themselves.** `left` and `right` are false in the stair's default state, and
  CityWorld stands a stair by its facing only (`BuildingLot.drawStairs`): a stairwell built by CityWorld has
  treads and landings and no handrail. A player adds one with a Fire Escape Railing (the class's own rule).
- **The industrial copy is probably not read for the tread.** `MaterialTags.resolve` reads a district's copy only
  while `Palettes.enterDistrict` is on the thread, which `PlatMap` does round `generateChunk` and
  `generateBlocks`; the stairwell's tread is picked in `FinishedBuildingLot.calculateOptions` (line 325), when
  the lot is made. Read in CityWorld's source, NOT run: if that is so, a factory's stairwell gets one of the
  three indoor stairs and the tag `district/industrial/fittings/stairwell` is read by nothing.
- The new stair's shape is the fire escape's, which Cyberpunk's generator writes out from the game's stair shape
  (`scripts/cyber/fire_escape.py` `VANILLA_SHAPES`); only the pictures and which face takes which are the kit's.

**Checked, 2026-12-28 11:30 to 12:15, without a game:**
- `python3 scripts/gen_kit.py` and `--check`: rc 0, "176 blocks of the kit's own and 118 from Cyberpunk, 996
  models, 62 tags, ... 2506 files under src/main/resources, nothing missing" (165 blocks, 968 models, 52 tags and
  2410 files before). Every file under `src/main/resources` compared with a listing taken before: none removed,
  six changed (the lang file, the furniture data map, the axe and pickaxe tags, `fittings/stairwell`,
  `minecraft:stairs`), 96 added, every one of them of these blocks.
- `./gradlew jar`: rc 0, `build/libs/cityworld_citykit-0.1.0+mc1.21.11.jar`, 1,429,863 bytes (it compiles against
  1.21.11's `FenceBlock`, `FenceGateBlock(WoodType, Properties)` and `StairBlock`, read in the NeoForge sources
  jar first). The new files read back out of the jar the same as the source.
- Bytecode: `javap -p -c` over all 82 classes of the jar, `System.exit` / `.halt:` 0 hits; the same grep on a class
  written to call both: 2.
- Pictures by `scripts/render_models.py` (a drawing from the model files, NOT the game: no culling, no game
  lighting), in `~/.cache/cityworld-citykit/renders-garden/`, each looked at: a bank three wide and two high
  reads as one bank, and turned south and east its doors face its `facing` with the wall behind; both mailboxes
  from three sides, the knob on the `facing` side in each of the four facings; a fence run with a corner, a lone
  post and a gate in line, the rails meeting across cells and at the gate; the gate shut, open and in a wall, and
  open in each facing (the leaves swing toward `facing`, as the game's blockstate table has it); the three stairs
  as a flight with two landings, with and without handrails, and in each facing (the nosing stays on each tread's
  low edge, the runner along the climb).
- **Seen wrong in the pictures and left:** on a corner stair (inner, outer) the carpet runner and the nosings do
  not turn the corner; the terrazzo's chips are loud at 16 pixels; a landing's carpet is wall to wall while the
  stair's is a runner; an open gate's rails end a little past its last picket.

**NOT checked:** anything in a game, client or server (it was daytime on a shared desktop: none was started). So
not: the blocks registering and the tags binding; the fence joining an oak fence, a wall or its gate; the gate
opening; the pickets' points (a box turned 45 degrees, its lower half inside the board, 0.02 thinner than it) for
flicker; the letter boxes' eight door plates up close; the models in the hand; any of it placed by CityWorld
(`furniture/mailbox`, `fittings/house_mailbox` and `fittings/garden_fence` are pools CityWorld's working tree may
not read yet); the three stairs in a stairwell.

**Placed by CityWorld since (the main session, 2026-12-28, headless probes of seed 8675309 with this jar; nothing
on a client):** a neighbourhood sweep stood 617 `white_picket_fence` (their sides joined: read back
`north=true,south=true` in a run), 4 `white_picket_fence_gate` found by name from the fence, 7 `mailbox` and 5
`white_mailbox` at garden gates with `facing` toward their street, and in the stairwells of the built district
beside it 1,732 `carpeted_stairs`, 868 `concrete_stairs`, 552 `terrazzo_stairs` with their `_platform` landings
(221, 42, 102); no `fire_escape_stairs` in a stairwell. The log had no error line. CityWorld's side (its working
tree, uncommitted): `Support/Gardens` reads `fittings/garden_fence` and `fittings/house_mailbox`; a stairwell's
tread is now picked in its district in a world made with 8.2 (it was picked when the lot was made, with no
district on the thread, so `district/industrial/fittings/stairwell` was read by nothing). **Not shown:** the
industrial copy in use (the industrial sweep had no lot with a stairwell: factories have none); `mailbox_bank`
in a lobby (no apartment lobby in these sweeps); handrails (CityWorld sets only a stair's facing).

## 8. A fuel pump, strip lights, zen garden tags, coupling by hand, trains that start on automatic, sofa corners (2026-12-28 afternoon). NOTHING COMMITTED, NOT SEEN IN ANY GAME

The owner, 2026-12-28: "can we use the raked sand and stepping stones in some parks and gardens.", "can we add a
gas pump for petrol starions.", "The trains both types - i can tconnect the carrages - is that in ? also can we
have then starting in stations in automatic mode", "And can we have a flouresant strip light - a good one and a
flickering broken one - we can use in office and shops - but mainly as a swap out for the end rods in the
subways.", and of a Black Leather Sofa where two rows meet: "couched dont quite connect on the corners".

**Built** (blocks and data through `scripts/gen_kit.py`; one new class, `block/StripLightBlock`; three blocks;
every picture drawn by the generator, no name, mark or company's colours on any):

| Id (`cityworld_citykit:`) | Name | What | State | Where CityWorld finds it |
|---|---|---|---|---|
| `gas_pump` | Fuel Pump | two blocks tall (`TallClutterBlock`, box 1,5 to 15,16: the cabinet stands at the back of its cell): a cream cabinet on a plinth, a lit display of green bars for figures, vents, a teal head with a pale band, and on the side clockwise of the display a dark bay with a hose and a green nozzle. It dispenses nothing and has no use. Light 5 | `facing` (the side the display faces), `half` (`lower`, `upper`) | the three fit-out files below |
| `strip_light` | Strip Light | a white tray 6 wide with two lit tubes, the length of its cell, 2.5 deep. Light 15 | `face` (`floor`, `ceiling`, `wall`), `facing`, `waterlogged` | `cityworld:light/strip` |
| `flickering_strip_light` | Flickering Strip Light | the same tray: one tube stuttering (an animated picture, mostly dim, short bright flashes, a dark gap), yellowed and cracked at one end, the other tube dead. Light 7, always: the block's state and light never change | the same | `cityworld:light/strip_broken` |

- **The pump's fit-outs:** `data/cityworld_citykit/cityworld/schematic_fitout/citykit_gas_stop.json`,
  `citykit_polar_gas.json`, `citykit_g45station.json` (schematics `gas_stop`, `polar_gas`, `G45station`): the
  cells and facings of CityWorld's own `ucm_*.json` exactly (16, 4 and 4 pumps, each two lines: `half=lower` at
  the cell and `half=upper` above it), and the same cells cleared to air (64, 8 and 4: the levers, buttons, signs
  and fence arms that stood for a pump's hose). The generator compares its table with CityWorld's files where
  CityWorld is checked out beside this repo, and stops if they differ.
- **They stand aside for a mod that has a pump of its own.** Each file carries `"neoforge:conditions"`: not
  `car` (Ultimate Car Mod), not `mts` (Immersive Vehicles): with either installed the kit's three files are not
  loaded. This was NOT asked for. The reason: CityWorld applies the fit-out files of one schematic in the order
  of their ids, and for a cell two files name the LATER one wins; `cityworld_citykit:...` sorts after
  `cityworld:...`, so without the condition the kit's decorative pump would replace UCM's and IV's working ones
  in every station. One line of the generator (`PUMP_STANDS_ASIDE_FOR = []`) takes the condition away.
- **The strip light's state** is a lever's: `face` and a horizontal `facing`. On a ceiling or a floor the tubes
  run along `facing`'s axis (`facing=north` and `south` look the same but for which end the broken one's stain
  is at); on a wall the light lies level against the wall BEHIND it, `facing` pointing out into the room (as a
  wall torch's does). By hand it mounts on the face clicked. No collision, a thin outline, stays where it is put
  whatever is behind it (as an end rod does), waterloggable. The flickering one has two models with different
  timings, dealt by position, so a row of them does not blink in step. With the client's "Steady lights" option
  on, the stutter is a still, dim tube (`resourcepacks/steady_lights`).
- **Zen garden tags (data only):** `data/cityworld/tags/block/palette/park/zen_ground.json` and `zen_rake.json`
  hold `cityworld_citykit:raked_sand`, `zen_step.json` holds `cityworld_citykit:stepping_stone` (`"replace":
  false`). Both blocks were in the kit already (from Cyberpunk; `raked_sand` has an `axis`).
- **Tags:** `data/cityworld/tags/block/light/strip.json` and `light/strip_broken.json`. A pickaxe digs all
  three new blocks. The pump drops one item whichever half is broken (its loot table asks for `half=lower`).

**Trains: coupling by hand** (`entity/TrainEntity`, the part headed "coupling by hand"; `entity/TrainItem`). Yes,
couplings were in (CityWorld's parked trains are coupled by tag), but a player had no way to make or break one.
- **Standing a vehicle on the rail** within `trains.couplingReach` (5 blocks, middle to middle) of the FREE END
  of a train on the same track couples it: the new one follows the one already there and is turned to face as
  it does, and the action bar says "Coupled to the <name>." One exception: a driving car stood before a
  carriage that follows nothing takes that carriage (and what follows it) as its train, nose away from them.
- **Sneak and use:** a vehicle that follows another lets go of it ("Uncoupled."; what follows it stays with
  it, so the train parts there); a driving car that follows nothing switched automatic mode (no longer: section 10); a
  carriage that follows nothing is coupled to the nearest free end in reach, or says there is none.
- **The rules a coupling by hand keeps:** only to an end with nothing coupled at it (never into the middle of a
  train); only where the track itself leads from one to the other within the reach (the rails are walked, so
  never across to the next track); never to a vehicle of its own train (no ring); of several, a train headed by
  a driving car before a loose carriage, then the nearest.
- **Not built:** coupling a driving car BEHIND a train by sneak-use (stand it from the item instead); a tool or
  a key of its own; any sound.

**Trains: starting on automatic** (`trains.startAutomatic`, default true). CityWorld writes a parked train into
the chunk as bare data (`Railway.parkTrain`: a heading, a place, its couplings) and nothing the game or this mod
writes when it saves an entity. So a driving car read with a heading, without the mod's mark (`KitSeen`, written
with every save from now on), without the game's `PortalCooldown`, with no `Automatic` key and no coupling ahead
of it is a parked train seen for the first time: it starts in automatic mode, waits one station's wait where it
stands and sets off nose first. CityWorld writes nothing kit-specific. Consequences, read from the code:
- A train a player stands from the item is never read from data: it stays manual. So does one summoned by hand
  without `ForwardX`/`ForwardZ`.
- **A world already in use:** a train that has been loaded once by an earlier jar was saved by the game (it has
  `PortalCooldown`): it keeps the mode it has. A train in a chunk that was generated but never loaded as a whole
  chunk starts automatic when it first is.
- **Two trains on one track** (`trains.blockedPatience`, 600 ticks, 0 for never): before this round an automatic
  train that came up behind another train stood there for good (section 6 measured that). Now a train held by
  another train's buffers for that long goes back the way it came. Two automatic trains nose to nose both turn
  back at about the same time and each shuttles on its own part of the line until they next meet: no deadlock,
  and no timetable either. It is longer than the station wait (200) so a train does not turn back from one that
  is only waiting at a platform.
- **The edge of what the server runs:** as before a train stops at the edge and waits. New: a train running nose
  first does not set off while the track three couplings behind it is not running (its carriages there would
  have no turns, it would pull away, and the coupling parts past 12 blocks), and a train pushing a carriage that
  has stopped having turns is held as at an edge.

**The sofas' corners** (`SOFA_SHAPES`, `sofa_parts`, `sofa_corners` in the generator; all four sofas: `sofa`,
`worn_sofa`, `leather_sofa`, `black_leather_sofa`). A sofa sits 2 in from its cell's front and 1 in from its
back, so the run that meets it at a corner, the same piece turned a quarter, lies 2 and 1 in from the SIDES of
its cell, and the corner pieces (the straight base with a back moved) met it nowhere. Measured on the old
models: 13 px of the arm's base and 3 px of its back meeting nothing at every one of the 16 corners, and the
corner standing 1 px (inner) or 2 px (outer) past the arm's side. Now:
- **inner corner:** base and seat carried forward to the cell's front edge over the arm's width; the side back
  on the arm's back (x 12..15 for `inner_left`) and run to that edge; the free end cut back a pixel to the arm's
  back plane, so the two backs are one L.
- **outer corner:** base carried back to the cell's back edge over the arm's width; the post is the end of this
  run's back turning into the arm's (x 0..4 then 1..4 to the edge for `outer_left`); the seat runs back to the
  arm's; the free end cut back two pixels to the arm's front plane.
- Each is drawn for the L it is the elbow of (its own run going on AWAY from the arm's back: the L CityWorld's
  `Furniture` lays, and the one round the outside of a pillar). Stood the other way about the cut end leaves a
  gap of one or two pixels: a state says only facing and shape, the model cannot know.
- The three sofas from Cyberpunk: `scripts/cyber/furniture.py` is kept byte for byte, so the kit lays its corner
  models over theirs after they are brought in (and stops if Cyberpunk's straight piece is no longer the one the
  corners are cut to). **Cyberpunk's own generator still has the fault.**
- `SofaBlock` has one box for every shape (0,0,2 to 16,8,15): the outline and collision are unchanged, so the
  two pixels a corner now reaches forward are drawn and not stood on.

**Checked, 2026-12-28 12:50 to 14:10, without a game:**
- `python3 scripts/gen_kit.py` and `--check`: rc 0, "179 blocks of the kit's own and 118 from Cyberpunk, 1002
  models, 67 tags, ... 2548 files under src/main/resources, nothing missing" (176, 996, 62 and 2506 before).
  The check proved first: with the three rows in the table and nothing written it listed 15 missing things; a
  fit-out line doctored to `half=uppr` gave "its blockstate file has no such state", rc 1. Every file under
  `src/main/resources` compared with a listing taken before: none removed; changed, the lang file and the
  pickaxe tag, and later the sixteen sofa corner models; 42 added, all of this round. A second full run gave
  the same 2548 files byte for byte.
- The fit-outs against CityWorld's `ucm_*.json`, cell by cell (a script apart from the generator's own
  comparison): 96, 16 and 12 cells, equal in place, in pump/top/air and in facing. Every pump cell, lower and
  upper, holds a block in the schematic (read from the three `.schematic` files), which a fit-out needs: it
  swaps only a block the schematic places.
- `./gradlew build --offline`: rc 0, `build/libs/cityworld_citykit-0.1.0+mc1.21.11.jar`, 1,460,557 bytes, 84
  classes. All 2548 resource files read back out of the jar the same as the source.
- `scripts/scan_jar.sh` (CityWorld's): `halt/exit=0 Timings=0 debug=0`; on a jar made to trip it,
  `halt/exit=2 Timings=1 debug=2`. No clock, logger or print call in the three classes this round touched
  (`javap -p -c`, 0 hits).
- The sofa joints by `~/.cache/cityworld-citykit/sofa_joint.py` (every box of every model turned to its facing,
  the shapes given by a copy of `SofaBlock.shapeOf`, the joint sampled each quarter pixel): 48 faults on the old
  models, 0 on the new, four sofas by four corners.
- Pictures by `scripts/render_models.py` (a drawing from the model files, NOT the game; it gained `--below`, a
  view from underneath, and takes the first of a state's several models), in
  `~/.cache/cityworld-citykit/renders-round3/`, each looked at: the pump from three sides, in each facing (the
  display on the `facing` side), and as `gas_stop`'s island of four back to back; both lights on a floor in each
  facing, on a ceiling from below (a run of three reads as one fitting; the four facings), and on each side of a
  block; the picture sheets (the stutter's four frames); for the sofas the old L (the gap and the step show) and
  the new: leather and cloth, both inner hands from in front and behind, both outer hands, the worn sofa's
  plinth, and the black one in the turn CityWorld lays (a run facing south, the arm facing east).
- **Seen wrong in the pictures and left:** the pump's hose is a straight black bar down the bay, not a loop; the
  dark bay shows on one side only, so an island's two pumps show it on opposite ends; the strip light's tubes
  draw greyer on a ceiling than on a floor (the drawing's shading; the model marks them full-bright); a
  sofa corner's seat is two boxes, so a seam shows where the old one had none.

**NOT checked, and why:** nothing was started (daytime on a shared desktop, and the train rig of section 6 needs
the kit's dev server). So not: the three blocks registering; `StripLightBlock` placed by hand on each face; the
animated picture and its two timings; the pump placed by a fit-out in a generated station, and the
`neoforge:conditions` lines read by a real load (the key and the two condition types were read in NeoForge
21.11.42's source, and CityWorld ships a file that uses `mod_loaded`); a strip light laid by CityWorld (its
working tree reads both tags in `Subway.rods` and `FinishedBuildingLot` as of 14:05 and sets `face=wall` with
`facing` out from the wall, or `face=ceiling` with `facing` along the line: the block's own meaning of the two,
read in both sources, not run together); and **all of the train changes at runtime**: coupling from the item and by sneak-use, the track walk on a bend or a slope, a
parked train starting itself, the patience turn-back, the wait for the tail. Each was read against the code it
calls and compiles; none has run. The sofas' corners in a game.

**Placeholder:** the pump's art and its light (5, a constant of the generator, not an option); the reach, the
patience and the three-coupling tail check are first guesses (the first two are options); the strip light has no
recipe (none of the kit's own blocks has).

**Run since, by the main session (2026-12-28 14:05, HEADLESS, a dev server driven over RCON, no client):**
`~/.cache/cityworld-citykit/traintest.sh metro` lays three tracks by command and summons trains with exactly the
data CityWorld's `parkTrain` writes (a heading; a couple tag on each carriage). Measured, sampling `Pos` every three
seconds: the parked driving car waits ten seconds, sets off with both carriages 3.35 behind it, stands over the stop
marker (x 30.50) for a dwell, goes on to the terminus marker (66.50), comes back, stops at the marker again, runs to
the end of the track and turns, and keeps shuttling, the carriages 3.35 apart both ways. The CONTROL, the same car
with `KitSeen`, never moved. Two driving cars nose to nose on a track with no markers both set off, stand 3.35
apart, and turn back after about twelve seconds (not the 600 ticks of `blockedPatience`), run to their ends and
meet again: no deadlock, no timetable. No error line in the log.
**Two repairs carried in from CityWorld: Cyberpunk's copy of this entity (15:33; its PLAN.md 6q found both by
running it):** room shorter than a hair is no room (`HAIR`: a train took another train for the end of the line,
which is the twelve seconds above), and a train pushing its carriages home looks on past a stop for the end of
the track (`look(..., train)`: the carriages ran into the buffers). The same run again at 15:38: the two trains
nose to nose now stand thirty seconds (600 ticks) before turning; the rest as before, couplings 3.35. The run has
no terminus marker near a track's end, so the second repair is NOT shown here (Cyberpunk's run showed it).
**Still never run:** coupling from the item and by sneak-use (both need a player), bends and slopes, a train that
CityWorld itself parked in a generated station, the tail wait at unloaded chunks.

## 9. Bathrooms, kitchens, shops, offices; trains that fit their platforms (2026-12-28 evening). NOTHING COMMITTED, NOT SEEN IN ANY GAME

The owner, 2026-12-28: "we need to flesh out kitchens and bathrooms next. a 2 block tall shower, sink and bath to use
in bathrooms. use shower if small room. bath for mid - and both if large. Towel racks, bathroom cabinet to go over
sink. Kitchns can get sinks, units lower and upper, fridge/freezers (with inventories), washers, dryers, ovens (great
if they work like a smaoker) - with optional oven hoods - and a bit of clutter of on units - toaster, kettle and other
mini appliances (e.g. nutra-bullit)- various jars, spice racks, knife racks, (to mix in with shelves on the wall)."

"Offices could do with a mix of open spaces with cubicals 'farms' or free desks and some offices for the few who get
their own space. ... meeting rooms with long desk and chairs."

"shops kinda have it but its a bit disorganised. Would be good to have a cleaer checkout with the cash register(s) ot
it - and rows of shelves with goods. yuushya does goods shelves well something laong those lines. So like rows of
clothing on rails - goods on peg shelves - and more gneral boex on shelving for grocery store style outlets. in summary
- so walking in makes you think "shop" right away."

And of Cyberpunk's trains, whose shape the kit's had: "its carrage clips into into the station platforms. Need the
bottom block to be 1 block wide - and only go outside 1 block wide above 1 block tall. the mainline trains are small in
general - those have alot more space - likewise the doors etc need to be level with platform."

**This is the kit's half**: the blocks, and the tags and data CityWorld reads. Which room gets which piece is
CityWorld's. The pools marked NEW are read by a CityWorld that knows them and by no other.

**Built.** 40 blocks, all from `scripts/kit_rooms.py` (called by `gen_kit.py`; tables, models, pictures, tags, the
furniture data map). `facing` is the way the front faces, out into the room, as CityWorld means it (`facingOffset` 0);
a piece hung on a wall has the wall BEHIND it. Every block has a lang name, a creative tab entry, a loot table and a
tool; none has a recipe (as the kit's other blocks). Pools are `#cityworld:furniture/...` unless written whole.

| Id (`cityworld_citykit:`) | What | States beside `facing` | Data map | Pool |
|---|---|---|---|---|
| `shower` | two tall, a glazed corner tray, walk in | `half` | `layout`, upper half `up: 1` | shower NEW |
| `basin` | on a pedestal | | | basin NEW |
| `bath` | two long; can be sat in | `type` = `bottom`, `head` | `parts: 2`: `head` one cell along `facing`, the taps at `bottom` | bath |
| `towel_rack` | wall; four looks | `style` 0..3 | `vary: style` | towel_rack NEW |
| `bathroom_cabinet` | wall, mirrored; 9 slots | | | bathroom_cabinet NEW |
| `kitchen_unit`, `oak_`, `dark_` | base unit, 9 slots | `shape` = `straight`, `inner_left`, `inner_right`, `outer_left`, `outer_right` | `reconnect` | counter |
| `kitchen_sink`, `oak_`, `dark_` | the unit with a sink; tap to y 19 | `shape` | `reconnect` | sink |
| `wall_unit`, `oak_`, `dark_` | wall; 9 slots | | | wall_unit NEW |
| `fridge_freezer` | two tall; 27 slots, one store for both halves | `half` | `layout`, `up: 1` | fridge |
| `washer`, `dryer` | under the same worktop as the units; 9 slots | `shape` | `reconnect` | washer; dryer NEW |
| `oven` | smokes food as a smoker does | `lit` | | stove |
| `oven_hood` | wall, over the oven | | | oven_hood NEW |
| `toaster`, `kettle`, `blender` | stand on a worktop | | | toaster; kettle, blender NEW |
| `jars` | on a worktop; four looks | `style` 0..3 | `vary: style` | jar NEW |
| `spice_rack`, `knife_rack` | wall | | | spice_rack, knife_rack NEW |
| `checkout` | a counter with its till, belt, lamp; bags on the rest of a run | `left`, `right` | `reconnect` | checkout NEW |
| `till` | a register alone, for any counter; `facing` = the clerk's side | | | `cityworld:shop/till` |
| `goods_shelf` | an aisle shelf stocked on both sides: tins, boxes, bottles, bread | `style` 0..3, `left`, `right` | `vary: style`, `reconnect` | goods_shelf NEW; `shop/wares`, greengrocer, newsagent, apothecary wares |
| `peg_shelf`, `tool_peg_shelf` | goods on hooks, against a wall; one stacks on another | the same | the same | peg_shelf NEW; newsagent; toolsmith, builders_merchant wares |
| `clothes_rail` | a floor rail two blocks high (since section 14), four mixes, joins into a long one | `half` lower/upper, else the same | `layout` of two cells, else the same | clothes_rail NEW; draper wares |
| `round_clothes_rail` | a round one, two blocks high, four mixes | `half`, `style` 0..3 | `vary: style`, `layout` of two cells | the same |
| `fridge_cabinet` | a glass-fronted chiller, two tall, 27 slots, light 7 | `half` | `layout`, `up: 1` | chiller NEW; butcher, fishmonger wares |
| `shop_basket_stack` | baskets by the door | | | none |
| `partition` | a cubicle's wall, A BLOCK AND A HALF HIGH in one block | no facing: `north`, `east`, `south`, `west`, `waterlogged` | `reconnect` | partition NEW |
| `meeting_table` | tables that touch are one table, legs at its corners | no facing: the four sides | `reconnect` | meeting_table NEW |
| `whiteboard` | wall; joins into a wide one; four things written | `style` 0..3, `left`, `right` | `vary: style`, `reconnect` | whiteboard NEW |
| `water_cooler` | two tall | `half` | `layout`, `up: 1` | water_cooler NEW |
| `photocopier` | one block | | | photocopier NEW |
| `filing_cabinet` | two drawers, 27 slots; one stacks on another | | | cabinet |

- `left` and `right` are the CUSTOMER'S, looking at the front: `left` is the cell clockwise of `facing`. A
  one-sided piece joins its own kind with the same `facing`; the two-sided (`goods_shelf`, `clothes_rail`) also one
  turned right about.
- **What wants a free cell above it:** a `partition` (24 px high), a `checkout` (its till to y 23, its lamp to y 30:
  put no `till` on it), a `kitchen_sink` (its tap, 19).
- **Hung pieces** are drawn for the cell ABOVE the floor's: cabinet over basin, wall unit and hood over the units.
- **The partition joins** its own kind, a solid whole block and glass; NOT furniture. (Its first rule was a pane's,
  any sturdy face; the server run below showed it reaching an arm out to every desk beside it.)
- **The oven** is the game's furnace with the smoker's recipes and menu; `rooms.ovenFuelShare` (0.5, a smoker's) is
  how long fuel lasts against a furnace's. `rooms.styleByHand` (on): an empty hand turns a piece's `style` over.
- New classes in `block/`: `CupboardBlock`, `KitchenUnitBlock`, `FridgeBlock`, `OvenBlock`, `ShowerBlock`,
  `BathBlock`, `VariantBlock`, `RunBlock`, `CheckoutBlock`, `TableBlock`, `PartitionBlock`, `WaterCoolerBlock`.

**The trains** (`scripts/kit_trains.py`; the rules are Cyberpunk's PLAN.md 6q, the look the kit's own). They were 20 px
wide from 3 px over the rail, so both lines' trains stood 2 px in a platform beside their track. Now: 15 px wide from
the rail to the platform's top (15), running gear and nothing else; floor and door steps at 16; above it the metro 22
wide and 45.75 high, the mainline 40 wide, 48 (locomotive) and 50 (carriage) high; 52 long. Seats: metro 3 and 4 in
single file, locomotive 1, mainline carriage 6 in pairs (it had 4). `entity/TrainSizes.java` is generated with the
model: seats 1.39 up, the box 0.98 by 2.5 (it was 1 high, all of it below the new floor), the reach of a click, the
name over the roof. `HAIR` and `look(..., train)` in `TrainEntity` are as they were. **The taller box has a price:** a
train coming DOWN a slope needs more than three blocks clear over the rail (measured below); CityWorld's least is four.

**Checked, and how** (all without a client):
- `gen_kit.py --check`: 219 blocks of the kit's own, 1116 models, 106 tags, 2912 files, nothing missing; the build;
  `scan_jar.sh`: `halt/exit=0 Timings=0 debug=0`.
- **Joints**, `~/.cache/cityworld-citykit/room_joint.py <repo>`: the faces two joined pieces show each other
  compared, and faces of different pictures on one plane (they flicker): 393 joints and 146 models, 0 faults.
  With `--planted` (a unit's worktop cut short, a plate laid on a plane) it reports 33 and 1.
- **On a headless server**, port 25644, `room_server.py`: thirteen scenes laid block by block and every cell's state
  compared with the state the pictures were drawn from: 408 cells, 0 faults (the run before had found the
  partition's); take either half of a shower, fridge, chiller, cooler or bath and the other goes; the slots above.
  `room_tags.py`: each of the 40 is in its pools, drops one of itself, has a tool.
- **The oven cooks:** 8 raw beef on coal were 8 cooked after 45 s, as in a vanilla smoker beside it, one coal each;
  an oven without fuel cooked none.
- **Pictures**, `~/.cache/cityworld-citykit/renders-round5/` (`room_scene.py`), looked at: a bathroom two ways, a
  kitchen in white and dark, a run with racks and an island, a shop, its pieces, a floor of cubicles, a meeting room.
- **The trains:** `python3 scripts/kit_trains.py --check` measures every box against what CityWorld leaves at each
  kind of place (`SECTIONS`; the generator stops on a fault): 0 faults. The OLD boxes in the same measure: 12, the
  platform among them. Drawn there by `--draw`. Headless: `traintest.py`, both lines: a parked train waits, stops
  over a marker, turns at the terminus, carriages 3.35 apart, the control stays, two nose to nose wait and go back.
  `trainslope.py`: under four blocks clear a train climbs and comes back; under three it climbs and STICKS at the top
  coming down; under two (the control) it never enters. Every seat's rider is where the model's seat is.

**Known, and left:** in a subway hall made before CityWorld 8.2 the pillars are whole blocks, and the metro passes 3 px
into them. **Placeholder:** all the art (boxes and generated pictures, nobody's marks); the washer, dryer and
photocopier do nothing but store or stand; the shower and taps run no water; goods cannot be taken from a shelf.

**Not seen, not tried:** anything on a client: the pictures are the generator's own drawing, not the game's (light,
the part-clear glass of the shower, blender and cooler, the menus, the door sounds, the trains in motion). Anything a
player's hand does: sitting in the bath, opening a cupboard, turning a style over, a click on a train's door. Any of it
placed by CityWorld in a generated world.

## 10. Trains: one key each, doors, and getting off on the platform (2026-12-28 night). NOTHING COMMITTED

The owner, 2026-12-28, after riding both mods' trains: "uncouple and autoamic for trains is same thing now...", "can
shift-exiting train put player on platform if possible instead of n tracks lol", "and - opening and lcosing doors at
station would be good too", "Can we also do the same train model size fixes to city kit - basicaly other than the
model shape - they should act same - doors, couplione - plaform clearance."

`entity/TrainEntity.java` is Cyberpunk's `RailTrainEntity.java` with this mod's names: ONE mechanism in two files, so
a change to one is a change to both.

- **Controls.** Sneak and use is couplings and nothing else: let go of the vehicle ahead, or couple to the nearest free
  end. Automatic is the driver's jump key and nothing else. Whoever takes the driving seat is told so on the action bar
  ("... : automatic on or off. Forward and back drive.").
- **Doors.** A train standing beside a platform opens the doors on that side, `DOOR_SETTLE` 8 ticks after it stops. An
  automatic one shuts them `DOOR_WARNING` 30 ticks before it leaves, one vehicle after another down the train; one with
  a driver shuts them as it moves off. The leaves slide over `DOOR_SLIDE` 12 ticks (`TrainMeshes.slide`), with the iron
  door's sound, quiet and high. **What counts as a platform:** a floor at the height of the top of the rail's own block,
  beginning no farther out than the train's side, at least TWO blocks deep and with two clear blocks over it, on a
  level straight rail. Two deep is what keeps a viaduct's parapet, one block thick, from being one. The metro and its
  carriage and the mainline carriage have doors (`kit_trains.py` `DOORS`); the mainline locomotive has a cab and none.
- **Getting off** (`getDismountLocationForPassenger`): the platform on the side the rider looks to, else the platform on
  the other, as near as can be to where they sat; with none, the ground on that side, off every rail and clear of the
  train, never higher than the rail; the game's own answer only when none of that is there.
- **Sizes** are section 9's, by the same measured spaces as Cyberpunk's.
- **They turn back at the edge of the running area** (2026-12-29). The owner: "subway and mainline trains looking great -
  tho i rarely see a placed one." What was wrong: an automatic train ran out of its station to the last track the server
  was running, and stood there for as long as no player came nearer, so sooner or later every train did (in his save 9
  trains of 14 stood in a tunnel at that edge, and 21 stations of 23 were empty; counted by the CityWorld session). Now it
  waits `trains.edgeWait` there (100 ticks; 0 is the old way) in case the edge moves on with a player, then goes back the
  way it came, so what is near a player runs to and fro through the stations there. One that pushed its carriages to the
  edge asks for no more track behind it than they stand on until it is clear, or it would have waited for the track past
  the edge. The same code as Cyberpunk's. **The edge was tested here too** (headless,
  `~/.cache/cityworld-citykit/trainedge.sh edge 110`, the jar of 01:16): a metro and a mainline train with two carriages
  each went from edge to edge (x 7.2 to 63.5) and turned six times in 110 s, no carriage lost, couplings 2.95 to 3.75 as
  read one after another over RCON while they moved; the control, a train a player has had, stood. The other headless train
  check was run after it, with the result it had before: section 12.

**Checked, headless** (`~/.cache/cityworld-cyberpunk/autotrain/doors.py`: Cyberpunk's dev server with this mod's jar
beside it, both mods' four trains): each train parked in four places, a platform three deep on one side, a parapet
one block thick on BOTH sides, open ground, and a second track with a platform beyond it. 89 claims, 0 wrong: only the
first opens doors, and only on its own side; they are shut in the sample before a train moves and as it goes; a
villager getting off lands on the platform whichever way it looks, on the ground on the side it looks to where there
is none, never on the parapet, never on the other rail.

## 11. Stair rails: no flicker, upright ends (2026-12-28 night). NOTHING COMMITTED

The owner, 2026-12-28 20:00, with three pictures of a boxed oak banister in a farmhouse: "stair rails are clipping  in the
top wall and very faint but with thenselves,  also the end is a triangle not staight endge."

- **In the wall:** a handrail stands a block and more over its tread, so it reaches into the cell ABOVE its own, and near the
  top of a flight that cell is the upper floor's wall. The boxed rail was the cell's full width, so its side lay exactly on
  the wall's face and the game drew one or the other. Now no part of a rail is on its cell's side: in a wall it is out of
  sight.
- **With itself:** the boxed style's balusters were exactly as wide as the rail they run into. Every piece (rail, string,
  baluster, board) has a width of its own now.
- **The triangle:** a model's box can be tipped but not sheared, so a tipped bar ends square to its slope: a point, and the
  boarded panel's reached 6 pixels past its cell. `bar()` (`scripts/cyber/fire_escape.py`, one function for the wooden
  banisters, the indoor stairwell's handrails and the fire escape's; the same file is Cyberpunk's `scripts/fire_escape.py`)
  lays a bar up in strips a pixel thick, each with its own row of the picture, and fills the half pixel left at each end
  with upright slices. The panel is upright boards. (The kit's own `bar` in `scripts/cyber_kit.py` stands in for it since
  section 12: the slices met the strips in points that the sky shone through.)
  The metal handrail reaches past two blocks high, and the game loads no model with a box past 32 before it is tipped (it
  showed both stairs as the purple missing block on a client, after every measure here had said all was well): that one is
  strips a quarter of a pixel thick with ends of their own. `model_planes.py` knows the limit now (LIMIT).
- **Found by the same measure, and mended:** two posts one in the other in each corner of a landing rail (now one post a
  corner, by the blockstate); boxed corner stairs with one riser inside the other; and a slot a pixel wide under each boxed
  riser, seen in his first picture, that looked down through the stair (a toe closes it).

**Measured** (`python3 scripts/model_planes.py [word]`: every state of every block, 1,014 of them, in 45 s): faces on one
plane that show different pictures, faces that would lie on the face of a block in the next cell, and tipped pieces past
their cell's side. The rails as they were: 15 and 83 square pixels and 6.15 pixels (the boxed banister), 25 and 179 (the
handrails), 467 and 486 (the landing rails' corners), 190 (a boxed corner stair). Now: 0 in all 170 states of the family.
Of the rest it lists 21 blocks, none above 23 square pixels of one picture over another; an open cabinet's door reaches the
side of the cell before it (it would fight a wall standing there). Not touched.

## 12. Offices again: desks joined by their screens, phones, a coffee machine, a washroom; a taller shower; the banister's last flicker (2026-12-29 night). NOTHING COMMITTED, NOT SEEN IN ANY GAME

The owner, 2026-12-28 23:05, having walked the new offices: "ok just seen new offices - amazing - love the photocopier
watercooler whiteboards and so on - all great. ... unconnected partitions - probablt need to replace the desk next to them
with one. If we're feeling extra clever - a partition could connect desk to desks next to it....  Can we add desk phones to
offices. - and those facncy ones they have on meating tables for conference calls. we can also add filing cabbinets - those
can be 2 hight (or stackable so they can be 1 or 2 high)   And i realised - theres no bathrooms.  Unisex bathroom stalls
mixed would be great. ... And the "brewing stand" in the kitchecn/coffe area.  Can that be a coffie machine.  Would be cool
is it worked like a brewing stand - but was just looking like a coffee machine."
23:23: "candles out of office pool i think - lol" (so: something else to stand on a desk). 23:26: "i forgot how tall steve
is!! - might need a 2.5 or 3 block tall shower!!" 23:49: "tinyest bit of banister flicker under the crosshairs".

**This is the kit's half**, as in section 9: the blocks, their tags and data. Where they stand is CityWorld's (in work there
the same night); pools marked NEW are read by a CityWorld that knows them and by no other.

**Built.** 15 new blocks and two changed ones, all from `scripts/kit_rooms.py`. `facing` is the way the front faces, out into
the room or toward whoever uses the thing, with the wall or the far edge of the desk behind it (`facingOffset` 0), but for
the door. Each has a lang name, a creative tab entry, a loot table, a tool; none has a recipe. Pools are
`#cityworld:furniture/...` unless written whole.

| Id (`cityworld_citykit:`) | What | States beside `facing` | Data map | Pool |
|---|---|---|---|---|
| `partition` (changed) | now also the piece of desk each side of itself | no facing: `north` `east` `south` `west` `waterlogged` as before; NEW `desk` = `none`, `north`, `east`, `south`, `west`, `x`, `z` (which sides have a desk), `worktop` = `laminate`, `steel`, `black` (whose top), `pane` (its arms run on to a pane of glass) | `reconnect` | partition |
| `shower` (changed) | 2.5 blocks high, was 2 | `half` | `layout`, `up: 1` | shower |
| `coffee_machine` | the game's brewing stand in all but looks | `style` 0 bean to cup, 1 pods; `has_bottle_0..2` = a mug under each spout | `vary: style` | coffee_machine NEW |
| `desk_phone` | handset, keys, a small screen, a cord | `style` 0..3 (black, white, beige, navy) | `vary: style` | desk_phone NEW |
| `conference_phone` | three lobes, a ring of keys, a lit screen | | | conference_phone NEW |
| `filing_cabinet`, `black_`, `beige_` | two drawers, 27 slots; one on another is one of four drawers | | | filing_cabinet NEW, and cabinet |
| `stall_panel`, `blue_stall_panel` | a cubicle's side, two tall; `facing` = the way OUT | `half`, `front` (it has the front plate too) | `layout`, `up: 1`, `reconnect` | stall_panel NEW |
| `stall_door`, `blue_stall_door` | a door of the game's own kind; `facing` INTO the cubicle; red bolt shut, green open | a door's: `half`, `hinge`, `open`, `powered` | `facingOffset` 180, `layout`, `up: 1` | stall_door NEW |
| `hand_dryer` | hung on a wall, 5 px deep | | | hand_dryer NEW |
| `paper_tray` | three wire trays of paper | | | `decor/desk` |
| `desk_organiser` | pens in a pot, clips, notes | | | `decor/desk` |
| `mug` | four colours | `style` 0..3 | `vary: style` | `decor/desk` |
| `folder_stack` | two lying, two of binders standing | `style` 0..3 | `vary: style` | `decor/desk` |
| `desk_lamp` | light 10, a hand turns it off and on | `lit` | | `decor/desk` |

**What CityWorld must know to stand them well:**
- **A partition in a row of desks** takes a desk's CELL: desk, partition, desk, its panel running on across the row (to the
  wall behind, to the next partition before the chairs). It takes a desk for a neighbour's when the desk is of one of three
  block tags of the kit's own, `#cityworld_citykit:worktop/laminate`, `/steel`, `/black` (`desk`, `metal_desk`,
  `executive_desk`; another pack may add its own of the same measures: 16, 14 and 14 deep), when the desk's front or back
  lies along the panel and not end on to it, and when the panel does not simply run on from the desk. With two looks beside
  it the west one's (or north one's) is worn on both sides. The states come by `reconnect` once the whole row stands.
- **A cubicle** is one wide and two deep, a column of `stall_panel` between each two and at each end (two cells of it, front
  and back, the same `facing`), the door in the front cell between two panels. Run `reconnect` over BOTH halves of every
  panel when the row stands: that is what gives the front ones their plate. The panel starts 3 px over the floor and ends 13
  px up its second block. A toilet in the back cell looks out (`facing` the same as the panels').
- **`hand_dryer`** is drawn for the cell ABOVE the floor's, as every hung piece is.
- **Phones and desk things** stand in the cell above the desk or table, on its top (y 0), `facing` whoever sits there.
- **`coffee_machine`** the same, on a kitchen unit's top. It is 14 high; 12 wide.
- **The shower wants three free cells:** its two blocks and half of the one over them (nothing is placed there; a ceiling
  two blocks up would cut it).

**How they are made, where it is not plain:**
- `CoffeeMachineBlock` extends the game's `BrewingStandBlock` and its block entity IS the brewing stand's: the game's type
  with this block added to it (`BlockEntityTypeAddBlocksEvent`, `CityKitMod`), so the brewing, fuel, hoppers, comparator and
  what falls out when it is broken are the game's own code. The menu says "Coffee Machine"; no bubbles, a wisp of steam over
  a full mug now and then. A plain use opens it, so its look is turned over with a sneak and an empty hand.
- `PartitionBlock` has 1,344 states (4 sides, water, pane, 7 desks, 3 looks). Its worktop is walked into as a desk's is.
- `minecraft:doors` holds the two stall doors.
- `gen_kit.pictures_inside()`: no face of any model asks for a picture beyond its edge now (19 models did: the game shows
  whatever lies beside it in the atlas). `~/.cache/cityworld-citykit/uv_scan.py <repo>` counts them.

**How tall things are, against a player** (1.8 blocks, eyes at 1.62; `look.py`'s `figure`): only the shower was too low and
was redrawn: the rose's underside 2.25 blocks up, the tap at 1.1 to 1.3, the glass and its rail to 2.5, and nothing over the tray
that a head meets. Left as they are: fridge-freezer and chiller 1.88, vending machine 1.88, water cooler 1.62, stall panel and door 1.81 (over
the eyes), the mirror over a basin about the eyes, the office partition 1.5 (a screen to look over).

### The banister's flicker

Two causes, both in the boxed banister of his pictures (`oak_closed_railing`), neither known to `model_planes.py`, which takes
a box without an end for a solid one.
1. **At the foot and the head of a flight** the end of the boarding, of the string and of the handrail lay on ONE plane (15.9
   and 0.1), and the boards' sides ran a tenth of a pixel out through it. The boards stop behind the other two now.
2. **Where one railing meets the next one up** the strips a bar is laid up of met its upright end slices in points, and the
   sky shone through. The kit's own `bar` (`scripts/cyber_kit.py`) stands in for `fire_escape.bar`: slices the whole height
   of the bar in two courses, with one piece behind them. Cyberpunk's fire escape has the old bar still.

**Measured** by two new tools in `scripts/`, both read from the generated files and both proved on the jar he has (20:27):
- `face_fights.py`: every pair of faces on one plane (within 0.02 px), the same way round, both seen (rays), whose pictures or
  glow differ; every state of every block, and the stairs laid as CityWorld's `drawStairRun` lays them (all woods, both
  styles, both sides, both toggles, between walls and in the open). Stairs, banisters and landing rails: **1,053 pairs in 120
  of 1,092 states and layouts in his jar; 0 now, of the same 1,092.** All other blocks: **175 pairs in 65 states; 0 now**: the meeting table's
  edge, the goods shelf's top, the round clothes rail's ring, the picket gate in a wall, and of Cyberpunk's the vending
  machines' lit front (0.01 px off the dark one), dumpster, garbage can, lifting magnet, yagi aerial. Those came from that
  mod's scripts, which are kept as they are here: `cyber_kit.APART` repairs what they make, and since 2026-12-29 that mod's own
  scripts have the repair too.
- `face_holes.py`: pixels that see the BACK of a face first, about the joint of three banisters: **636 of 4.7 million in his
  jar; 32 now**, single pixels at the joint's outermost corner.
- **Left:** pairs that show the same colours in the same light whichever is drawn (683 when all was measured), and those nobody
  can see (54). Faces back to back are no fault: the game draws none from behind.

**Laid by CityWorld, and seen on a client** (the CityWorld session, 2026-12-29, the jar of 01:16 with CityWorld's working tree on
the owner's seed): in 41 office floors 174 desk phones, 37 conference phones, 27 coffee machines, 96 cabinets on cabinets,
washrooms with panels, doors, basins and dryers, no fault counted (`scripts/office_shop_map.py` there; a dryer stood before a
stall's door in 38 and was moved by CityWorld). Photographed there: shower, stalls, coffee machine, both phones, cabinets.
Not tried by a hand: the coffee machine's screen, the lamp's switch, a stall's door.

**Checked, and how** (all without a client):
- `python3 scripts/gen_kit.py --check`: rc 0, nothing missing. The build; the scan of the jar: `halt/exit=0 Timings=0 debug=0`.
- **Joints**, `~/.cache/cityworld-citykit/room_joint.py <repo>`: 601 joints measured in the models (a worktop meets its desk and
  the panel in height, depth and thickness for three desks, four sides, one and both; panel against pane; cabinet on cabinet;
  panel, plate and shut door in one row, both hinges, both colours): 0 faults. `--planted`: 93 caught.
- **On a dev server** (`~/.cache/cityworld-citykit/kitserver.sh "<command>" ...`: this repo's own, port 25644, stopped after):
  - `room_server.py`: every scene of `room_scene.py` laid by command and the state of each of its 1,101 cells compared with what
    the pictures were drawn from: 0 faults, a planted one caught. Panels take their front plate when their neighbours are
    asked (as CityWorld's `reconnect` asks). Halves go together; three cabinets hold 27 slots.
  - `coffee_server.py`, **it brews**: both looks beside a vanilla brewing stand, each with three water bottles, nether wart and
    blaze powder: three awkward potions in each after the same 20.2 s; one mug for each bottle; the same comparator signal (9);
    fed by hoppers above and at the side, emptied by one below; broken, it drops itself, the bottles and the powder.
  - `room_tags.py`: 55 pieces are in their pools and drop themselves: 0 faults, the control fails.
  - `traintest.py`, both trains, after the edge turn: the parked train waits, stops over its marker, turns at the terminus,
    carriages 3.35 apart, the control stands, two nose to nose turn back: as before. (Run on this server and not by
    `traintest.sh`: the side build that uses was somebody else's that night.)
- **Pictures looked at**, `~/.cache/cityworld-citykit/renders-round7/` (`look.py`: at eye height, in perspective): six desks and two
  partitions from the chairs and from above, against a wall and against glass, with their clutter; one of each desk at a
  partition; the coffee machine with no, one, two and three mugs in both looks; both phones on their tables; cabinets one and
  two high in three finishes; three cubicles, one open, with basins opposite, in both colours, from the door, the basins and
  above; the shower from the front, below and within, and in a bathroom under a ceiling three up; the tall pieces beside a
  player; the banister's end and joint; the shelves and the meeting table after their repair.

**Known, and left:** a partition with a pane of glass on one side and a glass BLOCK on another shows a sliver of its arm in the
glass block. With a ceiling two blocks up the shower's top half block stands in it. The stall door makes a wooden door's sound.

**Placeholder:** all the art. The phones do not ring, the dryer does not blow, the lamp is the only desk thing that does
anything.

**Not seen, not tried:** anything on a client, so the pictures are the generator's own drawing, not the game's (the glass, the
steam, the menu and its title, whether the flicker is gone to the eye). Anything a player's hand does: opening the coffee
machine, turning a look over, the lamp's switch, a door. Any of it placed by CityWorld. A pack that adds a desk to a
`worktop` tag.

### 12b. Moving boxes and trains along the line (2026-12-29 morning). NOTHING COMMITTED

`cardboard_boxes` is in CityWorld's new pool `furniture/moving_box`: a building to let is empty now but for heaps of somebody's
move, and CityWorld throws how many boxes lie there and which way. Only that tag and the block's line in the furniture data map
changed in the jar (compared entry by entry with the one in his game). CityWorld also parks the kit's mainline trains at stations a
line runs on through: a line of eighty chunks with three stations generated with this jar has five trains of two carriages, on
five of its six tracks; the same line in a world stamped 78 has none.

## 13. Desk backs, frosted glass, cushions at their own scale (2026-12-29 afternoon). NOTHING COMMITTED

The owner, 2026-12-29: *"might need backs of desks to connect to dividers as well"* (15:17), *"it might be high up - but
probably need a bit of privacy for these bathrooms lol. Might need a frosted glass - and glass pane - for bathrooms"*
(15:30), *"sofa squished textures - and alignment off? theres a line one side and not the other"* (15:36).

- **A partition carries on the tops of desks whose BACKS face it**, as it did those at a desk's side: `desk` gained
  `back_north|east|south|west|x|z` (block/PartitionBlock.backAt), the models `partition_back_<look>_<half>`. A screen that
  stands in a desk's place in the row carries on along the backs of the row. The joints: `room_joint.py` (961, 0 faults;
  `--planted` proves it), the scene `desk-backs` of `room_scene.py`.
- **`frosted_glass`, `frosted_glass_pane`** (scripts/kit_rooms.py, `frosted`): milk white, nearly opaque, no edge line. They
  fill CityWorld's pools `fittings/frosted_glass` and `_pane`, which CityWorld 8.2 puts in the windows of bathrooms and
  washrooms, and `c:glass_blocks`, `c:glass_panes`.
- **No cushion squeezes its picture any more.** `box(whole=True)` laid the whole 16 by 16 picture on every face, so the
  front of a seat two pixels high was sixteen rows crushed into two; and the cloth had its seam on two of its four
  edges. Now a face shows the picture at its own scale (`middle_of`), a quilt about the point where its seams lie alike
  on both sides, and the cloth sofa has a picture of its cushions, a seam round every one (`cushion_sizes`, `sewn`). The
  kit's four sofas, both office chairs, the desk's edge and the partition worktops' edges. **The measure:**
  `~/.cache/cityworld-citykit/squash.py <repo> 1.6` lists every face drawn out of shape (sofas, chairs and desks: 25
  models before, 0 after; what it still lists is single-colour swatches, bins' rims, and small goods on a shelf).
  Cyberpunk's own leather sofas and chair, in its own repo, still have the squeezed picture. The office chair's
  leather has a brass button: it is in the middle of the seat and the back, and a cushion's thin edges show plain leather.
- **Seen on a client** (Vivo, 2026-12-29 16:16, jar of 16:10): the sofas in a row and alone, both chairs, the glass and its
  pane, a tower's bathrooms with them, and a generated office's rows of desks back to back on both sides of a partition.

## 14. Clothes rails two blocks high (2026-12-29 evening). NOTHING COMMITTED

The owner, 2026-12-29 20:07, of the rails in a shop: "cloths rails - have to bend down to pick off them lol - they should be
two blocks tall."

`clothes_rail` and `round_clothes_rail` are two halves now (`half`), the bar at 26.5 to 27.25 pixels (1.7 blocks: a player's
eye is at 1.62), the clothes hung from it at their own lengths. `block/TwoHigh` is what the two share (a half goes with the
other, and takes its `style`), `TallRunBlock` the row and `TallVariantBlock` the round one; `kit_rooms.py`'s `halves` cuts a
piece drawn whole at 16 pixels, so nothing is drawn twice at the seam. **CityWorld 8.2 must join a piece of several cells**
(`SupportBlocks.setFurniture`: each of its cells asks its neighbours once all of them stand) and lets a clothes rail, alone
of the tall racks, stand before a shop's window (`ShopFloor.shuts`). A rail that stood in a world before this is its lower
half alone: break it and set it again.

**Checked, from the generated files:** `room_joint.py` (977 joints, the rails' two halves among them, 0 faults), `face_fights.py`
(46 states of theirs, none that flickers), the picture of `render_models.py`.

## 15. A partition fills its cell at the end of a run (2026-12-30, night). NOTHING COMMITTED

The owner, 2026-12-29 23:21, of a desk with a partition behind it and at its side: "the partition to back and side is great -
but because they act like fences and go "half" they do this. Might need then to fill block width regardless."

A partition with one neighbour runs to the far edge of its cell, with a post there (`PartitionBlock.reaches`, model
`partition_end`). The model goes by the joins the block has anyway, so one that stands in a world already is put right too.
Between two, at a corner or alone it is as it was. Cyberpunk's has the same. **Checked:** the generators' own checks; jar
`kit-1229-round16.jar`. **On a client:** see CityWorld's `CLAUDE.md`, "Round 16".

## 16. Cells, cold cabinets, racks, a control room, a works' line, chemicals, block cars (2026-12-30). NOTHING COMMITTED, NOT SEEN IN ANY GAME

The owner's asks of 2026-12-30 (word for word in CityWorld's memory): cell bars with doors that match; chillers and freezers for
shops, *"butcher has alot of ice instead"*; better racking for warehouses and factories; control rooms; *"a new fluid
"checmicals" that can have a range of colours"* for vats and silos; *"can we swap put the blocky cars? and have wreacked/rusted
ones in apocalypse"*. Drawn by `scripts/kit_rooms.py`, `scripts/chemicals.py` and `scripts/car_blocks.py`; all our own drawing.

| Blocks | Pool of CityWorld's | States |
|---|---|---|
| `cell_bars` | `fittings/cell_bars` | `facing`, `shape` (the kerb's five: corners by themselves) |
| `cell_door` | `fittings/cell_door` | a vanilla door's: iron, so by redstone, in the plane of the bars |
| `drinks_cooler` | `furniture/chiller` | `facing`, `half`; a chest of 27 |
| `freezer_cabinet` | `furniture/freezer_cabinet` | `facing`, `half`; 27 |
| `chest_freezer` | `furniture/freezer_chest` | `facing`, `left`, `right` (a run is one cabinet); 27 |
| `serve_over` | `furniture/serve_over` | the same and `goods`: `meat`, `fish`, `dairy`; 27 |
| `rack_upright`, `rack_beam` | `fittings/rack_upright`, `fittings/rack_beam` | see `RackUprightBlock`; a beam is a shelf to stand things on |
| `pallet` | `furniture/pallet` | `facing` |
| `boxed_pallet`, `sack_pallet`, `drum_pallet` | `furniture/pallet_load` | `facing`; the look goes by the place |
| `control_desk`, `control_cabinet` | `furniture/control_desk`, `furniture/control_cabinet` | `facing`; the cabinet has `half` |
| `conveyor`, `factory_press` | `furniture/conveyor`, `furniture/factory_machine` | `facing` and its joins; `half` |
| `parked_car`, `parked_van` | `fittings/block_car` | `facing`, `part`: `front`, `back` |
| `wrecked_car`, `wrecked_van` | `fittings/block_car_wreck` | the same and `askew` (a crouching player's, about 20 degrees off its line) |
| `chemical_green`, `_yellow`, `_orange`, `_red`, `_pink`, `_purple`, `_blue`, `_cyan` | `build/chemicals` (blocks), `build/chemical_fluids` (fluids) | a source, `flowing_chemical_...`, a `chemical_..._bucket` |

**Chemicals.** They run three blocks, slowly, and make no new source; harmless; they put out a fire. Settings: `chemicals.flowDelay` (15
ticks a block, 1 to 200), `chemicals.flowLoss` (2 of 8 a block, 1 to 7), and on the client `chemicalSight` (8 blocks, 1 to 256).

**Cars.** Two blocks, four cells long, a little over two wide; the bonnet is 12 pixels high and the roof 29 (a van's 30), and
one stands on either. Eight parked looks and four of the van, by the place; six wrecks and four of the van: rusted, on three
wheels, a door or the bonnet gone, panes out or crazed, one burnt out. Breaking one half takes the other and drops one. The
car that is driven is as it was.
**Wrecks in the streets** of an Apocalypse or a Destroyed world: the spawn files `street_wreck_kerb`, `_kerb_far`, `_van`,
`_askew`, `_van_askew`, group `dressing/wreck`. `roadway` is a street between two junctions, so a wreck's own spot is never on a crossing.

**A fault found by generating a city, and mended:** the furniture map was written for pieces of the `furniture/`, `decor/` and
`shop/` pools only. The cars are fittings, so CityWorld knew no layout for them and stood the front half alone: 130 of 130. Every
piece that says something of itself in `kit_rooms.FURNITURE` is in the map now. The test on a flat world had missed it: it laid both halves
itself.

**Checked, from the files:** no two faces in one plane in any state of the new pieces and cars, no picture out of shape, both with planted
faults that were found; the generators twice the same; the jar holds nothing that stops a server.
**Checked headless** (a flat world, RCON): the joins of nine scenes against the pictures; pools, tools, drops and slots of the first
sixteen; the cars' halves, drops and heights; the chemicals in tanks, from a dispenser, against fire.
**Checked in generated cities** (24 by 24 chunks, CityWorld's 8.2 build of round 16, `~/.cache/cityworld-citykit/kitapoc17.sh` and
`wreckscan.py`): Apocalypse, 90 wrecks, all whole, 50 in car parks and 40 in streets; 2 of the 1,080 cells under and round them were a crossing's
(a wreck near a junction reaches over). Destroyed (30 wrecks, three parked cars, none in a wreck): 2 had a half buried by later rubble.

**Known, not mended:**
- `askew=true` in a spawn file needs CityWorld's `Spawns.keepNamed` (8.2, written the same day by its session): before it, `Spawns` read only the
  facing of the state a file names for a piece of several cells, and every wreck here stood straight, along the street or across it. The counts
  above are from before it. (A structure template keeps the state and was tried: it wants open air in every cell, and moss lies on nearly every street
  of a ruin. None stood.)
- A spawn file cannot say "not over a manhole": one was met under a wreck in an earlier run of the same area. Nor can it see a parked car, which in a
  Destroyed world may stand in the same lane.
- The rear edge of a van's roof does not hold a small animal: the game skips a shape that reaches out of its cell two ways at once.
- Older lines: the wrecks' models turn a part about any axis by any angle, which the game reads from 1.21.11 on.
- **Nothing of this was seen on a client**: how a chemical looks from inside, swimming in one, a player's hand on any of it.

### 16b. Broken cables, two old buildings refitted, askew wrecks (2026-12-30, the CityWorld session). NOTHING COMMITTED

- **Cables that have parted** (his words: *"for appocalypse can the cables)sometimes be broken"*, *"sometimes the frayed ends of the
  dangling cables get spark particles"*): CityWorld marks a bracket `cityworld_broken` (its setting `decay.cables`); `block/CableBreak`
  works out where the wire gave way and how each end hangs, from the place alone, so every player sees the same; `client/CableRenderer`
  draws both ends and their strands, and some spark now and then. A generated Apocalypse: 21 of 63 wires parted; Modern: none.
- **Midwich and the Condo take the kit's furniture**: `data/cityworld_citykit/cityworld/schematic_fitout/citykit_midwich.json` and
  `citykit_condo.json`, written by `scripts/gen_fitouts.py`, which checks each cell against the schematic before it writes (a piece
  off by one stops it). The school: desks, chairs, whiteboards, lockers, stalls, toilets and basins. The Condo: four kitchens,
  corner sofas, toilets. The pub and richards_house are left as built: wood suits them. The school seen on a client, 2026-12-30.
- **Askew wrecks**: CityWorld 8.2 now keeps what a spawn file says of a piece of several cells, so the two `_askew` files work: 4 of 10
  street wrecks in the place counted (0 before). It also stands a car in the bay beside a verge or a deck's rail.
- **A wreck lies on the corner whose wheel has gone** (his, on the checklist with a picture: *"floating in air instead of slumping n missing wheels"*). `WHEEL` in
  `scripts/car_blocks.py` had left and right the wrong way round: the wheel came off one side and the car was let down on the other, so the
  corner without a wheel stood 7 to 10 pixels in the air: 6 of the 10 looks. Now 0. Measured from the generator's own boxes and its own `rest()`:
  `~/.cache/cityworld-citykit/wreck_stance.py`. Cyberpunk's hover wrecks (pads named by place) were right.
- **Vans weigh 0.25** in `furniture.json` (a car 1): decks and car parks drew as many vans as cars. Counted after it: 4 cars in a car park,
  15 cars and 2 vans on the decks. Car parks, decks, wrecks, chillers, factory pieces and racks seen on a client, 2026-12-30.
- **Racks in a storey three blocks high** reach its ceiling (CityWorld's `DepotFitter`): posts one block high with no beam are gone (29 of them
  in one area, now three high with their beams).

## 4. From CityWorld: Cyberpunk (2026-12-27): what is not cyberpunk's alone. NOTHING COMMITTED, counted headless, NOT SEEN ON A CLIENT

Owner, 2026-12-27: "yes bring them over from cyberpunk, thinned out - and anything else thats not 'cyber' specific."
The fire escapes, air conditioners, ducting and cables first, then the rest of that mod's catalogue, sorted block by
block in the table at the end of this section.

**How it is brought.** Nothing is retyped. `scripts/cyber/` holds Cyberpunk's generator scripts byte for byte;
`scripts/cyber_kit.py` runs that mod's own `gen_blocks.main()` into a throwaway folder under this mod's id and takes
from it only what its `DECISIONS` table marks IN (blockstates, models, pictures, loot, names, tags, structure
templates). The block classes are copies in `block/` with the package renamed. Ids are Cyberpunk's, under
`cityworld_citykit`. A fix made in Cyberpunk comes over by copying the script again and running `gen_kit.py`.
The pictures: Cyberpunk's delivered art is copied into `art/textures` (79 files) and laid over the placeholders by
its own `art.py`; a block with no delivered picture wears the placeholder its script draws.

**What came** (13 blocks became 129, and one item, the cable spool):
- 116 blocks and the spool, registered as Cyberpunk registers them, in its creative tab's order after the spike's.
- 83 spawn files, each Cyberpunk's own file (same districts, same spot) for the seven city styles and never for
  `cyberpunk`, thinned by the `THIN` table at the top of `gen_kit.py`, each with the `group` Cyberpunk's file has.
  With the spike's `road_sign` that is 84.
- 9 structure templates: the fire escape's six, `wall/ac_riser`, `wall/ac_riser_tall`, `wall/fan_run`.
- 13 more of CityWorld's pools joined (`furniture/table|cabinet|drawer|wardrobe|crate`, `decor/desk|surface|wall`,
  `fittings/park_bench|site_fence|crane_hook|crane_line`, `light/warning`), and more pieces in four the spike was
  in already (`furniture/chair|desk|computer|sofa`). Un-scoped: every city, every style.
- 17 paintings (`art/paintings`, of Cyberpunk's 40 delivered: the ones that are not of its world), for players and
  for CityWorld through `minecraft:placeable`.
- The bins' loot (`chests/dumpster`, `chests/garbage_can`), the cable spool, the "steady lights" client option and
  its built-in pack (a warning lamp that does not blink).

**Thinning** (`THIN` in `gen_kit.py`; 1.0 is as much as Cyberpunk): cables 0.3, girders 0.3, festoon lights 0.3,
graffiti 0.3, everything else 0.5. Cyberpunk's own rule is used for the share: fewer at a time first, then less
often. Left out whole, not thinned (`DROP`): the slum's extra layer, the shopping squares', the market streets'.
Kept from the slum's: its lower wall pipes (as `wall_pipes`), the only file that hangs a pipe. Not placed at all:
banners. These numbers have not been seen in a city: they are a first guess to be tried.

**No doubling up with Cyberpunk installed** rests on CityWorld 8.2's `group` (uncommitted there): a kit file and a
Cyberpunk file of the same group, and the kit's stands aside in a world of Cyberpunk's look. `GROUPS` and
`group_of()` in `gen_kit.py` are copies of Cyberpunk's `scripts/gen_data.py`, and `gen_kit.py` stops if the two
differ. On CityWorld 8.1.0 the field is not read and the files load: a server on the released 8.1.0 jar starts
with this jar and logs no error.

**Would not come over cleanly:**
- (`wall_ac_run`, `wall_ac_pair` and `wall_vent_riser` had no group in Cyberpunk's table; the three words were
  added to both tables the same day and the three pieces came: 87 spawn files and 12 templates, not the 84 and 9
  counted above.)
- `light_truss` is written inside the billboard's generator, which the kit does not run.
- `asphalt_half_broken_line` (the dashed centre line) was held out at first, because CityWorld looks for it by
  name before anything else and lays it in place of the spike's solid `asphalt_line`. The owner, 2026-12-27: "use
  the dashed line for roads". It is IN.
- In Cyberpunk one exhaust fan in four is a slatted extractor, whose picture it copies from a third repo
  (Threadwork) when that is checked out beside it. The kit does not read that repo, so every fan here is the one kind.
- `server_rack`, `kiosk_stool`, `raked_sand`, `stepping_stone`, `banner_bracket`, the plain building blocks, the
  glass, the paving, the fences' clean makes and the gates are blocks only: nothing places them.

**A side effect to look at:** `asphalt_crosswalk`, `asphalt_manhole` and `asphalt_slab` now exist under the kit's
name, and CityWorld finds a road's pieces by name from its surface. So the kit's road should now get a crossing on
each junction arm, a manhole in one stretch in three and asphalt slabs where a drive crosses a slab pavement.

**Checked** (no game was run: the owner runs it):
- `python3 scripts/gen_kit.py` twice: the second run's output is byte for byte the first's (sha256 of every file
  under `src/main/resources`, `KitBlocks.java`, `CarMeshes.java` and this file).
- Its check passes, and was proved to fire (`gen_kit.py --check`, which checks what is on disk and writes nothing):
  a picture and a model taken away (one of the kit's own and one of Cyberpunk's each), a blockstate, a loot table, a
  template, a bin's loot; a spawn file with no group, with the style `cyberpunk`, with a block that is OUT, with
  odds of 1.5, with a field CityWorld does not read; a pool naming a block that is OUT. Each stopped the run.
- `./gradlew build` succeeds; the jar holds every file the spawn files name; CityWorld's `scripts/scan_jar.sh` on
  the jar reads 0 / 0 / 0.

**Counted headless** (seed 8675309, CityWorld master with its 8.2 hooks, from the saved chunks; no
`populateLots FAILED`, no error naming the kit):
- A Modern world, the kit alone, 29 by 29 chunks: 174 air conditioners, 683 wall ducts, 208 vent plates, 192 vent
  boxes, 68 exhaust fans, 46 junction boxes, 169 wall pipes; 453 fire escape grates, 44 stairs, 220 ladder blocks;
  379 cable brackets, 163 rusty and 74 steel trusses; 50 dumpsters, 57 bins, 108 rubbish bags, 63 cardboard boxes;
  68 dishes, 71 whip and 32 yagi aerials, 20 warning lights; 35 graffiti; 24 vending machines; 1,173 crosswalk
  blocks and 27 manholes on the kit's road; the furniture by the hundred. One festoon bracket and two power cables:
  those two families are all but absent at their thinning.
- A Cyberpunk world with both mods, 17 by 17 chunks: of the kit's dressing, NONE (no air conditioner, duct, vent,
  cable, truss, fire escape, bin, bag, aerial or graffiti of the kit's; Cyberpunk's own are there, 518 air
  conditioners, 1,356 cable brackets, 1,395 fire escape grates). What of the kit's does stand there comes through
  CityWorld's un-scoped pools, which a look shares unless it fills its own copy: 1,807 crate stacks, 310 wall
  screens, 247 televisions, computers, 4 cash machines, and the 44 road signs (Cyberpunk has no sign of that group).
  The same number of things, some of them the kit's copy of a block both mods have.

**Not checked:** anything on a client. How any of it looks, whether the thinning is right, the cable's drawing, the
bins' and cabinets' screens, the glass door, the paintings, the steady-lights option. Still constants: the cable
spool's `REACH` (32 blocks).

### The table: every block of Cyberpunk's catalogue

IN: brought. HAVE: the spike has the block already under its own id. OUT: Cyberpunk's alone, or held back (the
reason says which). Change a row in `DECISIONS` (`scripts/cyber_kit.py`) and run `python3 scripts/gen_kit.py`.

<!-- gen_kit: the table below is written by scripts/gen_kit.py from DECISIONS in scripts/cyber_kit.py -->
**Concrete, stone and tile** (9 in, 0 had already, 0 out)

| Block | | Why |
|---|---|---|
| `dark_concrete` | IN | a plain building block |
| `grimy_concrete` | IN | a plain building block |
| `stained_concrete` | IN | a plain building block |
| `grimy_tiles` | IN | a plain building block |
| `black_marble` | IN | a plain building block |
| `polished_black_marble` | IN | a plain building block |
| `white_marble` | IN | a plain building block |
| `polished_white_marble` | IN | a plain building block |
| `green_marble` | IN | a plain building block |

**Metal and panels** (10 in, 0 had already, 0 out)

| Block | | Why |
|---|---|---|
| `dark_metal_panel` | IN | a plain building block: sheet metal or cladding |
| `gunmetal_plating` | IN | a plain building block: sheet metal or cladding |
| `chrome_plating` | IN | a plain building block: sheet metal or cladding |
| `carbon_panel` | IN | a plain building block: sheet metal or cladding |
| `obsidian_panel` | IN | a plain building block: sheet metal or cladding |
| `white_composite_panel` | IN | a plain building block: sheet metal or cladding |
| `ribbed_steel` | IN | a plain building block: sheet metal or cladding |
| `patched_sheet_metal` | IN | a plain building block: sheet metal or cladding |
| `rusted_ribbed_steel` | IN | a plain building block: sheet metal or cladding |
| `rusted_panel` | IN | a plain building block: sheet metal or cladding |

**Glass** (7 in, 0 had already, 0 out)

| Block | | Why |
|---|---|---|
| `corporate_glass` | IN | window glass, tinted |
| `mirror_glass` | IN | window glass, tinted |
| `smoked_glass` | IN | window glass, tinted |
| `amber_glass` | IN | window glass, tinted |
| `seamless_glass` | IN | clear glass with no line between its blocks |
| `seamless_glass_pane` | IN | the same as a pane |
| `glass_door` | IN | a glass door in a metal frame |

**Streets** (12 in, 4 had already, 0 out)

| Block | | Why |
|---|---|---|
| `asphalt` | HAVE | the kit's own `asphalt` is this block |
| `asphalt_slab` | IN | road block: CityWorld lays a drive across a slab pavement in it, found by its name |
| `asphalt_half_line` | HAVE | the kit's `asphalt_line` is this block |
| `asphalt_half_broken_line` | IN | road block: the dashed centre line. By its name CityWorld lays it in place of the spike's solid `asphalt_line` (owner, 2026-12-27: "use the dashed line for roads") |
| `asphalt_crosswalk` | IN | road marking: CityWorld finds it by name and lays a crossing on every junction arm |
| `asphalt_manhole` | IN | road block: found by name, one stretch of road in three |
| `asphalt_slab_half_broken_line` | IN | road block: a bridge deck's centre line (nothing lays it: the kit names no deck) |
| `asphalt_slab_kerb` | IN | road block: a bridge deck's kerb (nothing lays it: the kit names no deck) |
| `sidewalk_step` | HAVE | the kit's `kerb` is this block |
| `paving_slabs` | IN | paving |
| `paving_slab` | IN | paving |
| `market_paving` | IN | paving |
| `market_paving_slab` | IN | paving |
| `street_light` | HAVE | the kit's own `street_light` is this block |
| `steel_post` | IN | a post for girders and fences |
| `rusty_post` | IN | a post for girders and fences |

**Trusses, ladders and fire escapes** (7 in, 0 had already, 1 out)

| Block | | Why |
|---|---|---|
| `steel_truss` | IN | a girder: spawn files run it across gaps and streets |
| `rusty_truss` | IN | a girder: spawn files run it across gaps and streets |
| `light_truss` | OUT | the frame behind a billboard, written inside the billboard's generator |
| `metal_ladder` | IN | a fire escape's ladder |
| `rusty_metal_ladder` | IN | a ladder |
| `fire_escape_grate` | IN | a fire escape's landing |
| `fire_escape_railing` | IN | a fire escape's rail |
| `fire_escape_stairs` | IN | a fire escape's stairs |

**Fences and gates** (18 in, 0 had already, 0 out)

| Block | | Why |
|---|---|---|
| `chainlink_fence` | IN | a metal fence that joins up like iron bars |
| `chainlink_fence_gate` | IN | its fence's gate |
| `worn_chainlink_fence` | IN | a metal fence that joins up like iron bars |
| `worn_chainlink_fence_gate` | IN | its fence's gate |
| `rusty_chainlink_fence` | IN | a metal fence that joins up like iron bars |
| `rusty_chainlink_fence_gate` | IN | its fence's gate |
| `corrugated_fence` | IN | a metal fence that joins up like iron bars |
| `corrugated_fence_gate` | IN | its fence's gate |
| `worn_corrugated_fence` | IN | a metal fence that joins up like iron bars |
| `worn_corrugated_fence_gate` | IN | its fence's gate |
| `rusty_corrugated_fence` | IN | a metal fence that joins up like iron bars |
| `rusty_corrugated_fence_gate` | IN | its fence's gate |
| `sheet_fence` | IN | a metal fence that joins up like iron bars |
| `sheet_fence_gate` | IN | its fence's gate |
| `worn_sheet_fence` | IN | a metal fence that joins up like iron bars |
| `worn_sheet_fence_gate` | IN | its fence's gate |
| `rusty_sheet_fence` | IN | a metal fence that joins up like iron bars |
| `rusty_sheet_fence_gate` | IN | its fence's gate |

**Neon** (0 in, 0 had already, 25 out)

| Block | | Why |
|---|---|---|
| `red_neon` | OUT | neon |
| `amber_neon` | OUT | neon |
| `green_neon` | OUT | neon |
| `cyan_neon` | OUT | neon |
| `blue_neon` | OUT | neon |
| `purple_neon` | OUT | neon |
| `pink_neon` | OUT | neon |
| `white_neon` | OUT | neon |
| `failing_amber_neon` | OUT | neon |
| `failing_green_neon` | OUT | neon |
| `failing_cyan_neon` | OUT | neon |
| `failing_blue_neon` | OUT | neon |
| `failing_purple_neon` | OUT | neon |
| `failing_pink_neon` | OUT | neon |
| `failing_white_neon` | OUT | neon |
| `red_neon_sign` | OUT | neon |
| `amber_neon_sign` | OUT | neon |
| `green_neon_sign` | OUT | neon |
| `cyan_neon_sign` | OUT | neon |
| `blue_neon_sign` | OUT | neon |
| `purple_neon_sign` | OUT | neon |
| `pink_neon_sign` | OUT | neon |
| `white_neon_sign` | OUT | neon |
| `neon_sign` | OUT | neon |
| `neon_hanging_sign` | OUT | neon |

**Lights** (1 in, 0 had already, 1 out)

| Block | | Why |
|---|---|---|
| `warning_light` | IN | the red lamp on a crane's head and a tall roof's mast |
| `searchlight` | OUT | a sky piece |

**Screens and holograms** (1 in, 0 had already, 3 out)

| Block | | Why |
|---|---|---|
| `billboard` | OUT | a video screen |
| `wall_screen` | IN | a flat television on a wall. JUDGEMENT: its picture is a sunset over a skyline, nothing more |
| `hologram` | OUT | a hologram |
| `holographic_plate` | OUT | what makes a hologram |

**Computers and machines** (8 in, 0 had already, 1 out)

| Block | | Why |
|---|---|---|
| `crt_terminal` | IN | an old green-screen terminal. JUDGEMENT: old, not science fiction |
| `desktop_computer` | IN | a computer for a desk |
| `laptop` | IN | a computer for a desk |
| `workstation` | IN | a computer for a desk |
| `server_rack` | IN | a rack of servers (a block only: no pool of every city's rooms suits it) |
| `old_tv` | IN | a small television for a table |
| `tv_stack` | OUT | a heap of televisions showing static. JUDGEMENT: cyberpunk's own street dressing |
| `vending_machine` | IN | a vending machine, two blocks high |
| `wall_vending_machine` | IN | a small vending machine on a wall |

**On the walls** (11 in, 0 had already, 0 out)

| Block | | Why |
|---|---|---|
| `air_conditioner` | IN | wall dressing: spawn files hang it on buildings |
| `exhaust_fan` | IN | wall dressing: spawn files hang it on buildings |
| `vent_box` | IN | wall dressing: spawn files hang it on buildings |
| `vent_grille` | IN | a plain building block: a wall of louvres |
| `vent_plate` | IN | wall dressing: spawn files hang it on buildings |
| `wall_duct` | IN | wall dressing: spawn files hang it on buildings |
| `wall_pipe` | IN | wall dressing: spawn files hang it on buildings |
| `junction_box` | IN | wall dressing: spawn files hang it on buildings |
| `satellite_dish` | IN | roof dressing |
| `whip_aerial` | IN | roof dressing |
| `yagi_aerial` | IN | roof dressing |

**Cables and cranes** (9 in, 0 had already, 4 out)

| Block | | Why |
|---|---|---|
| `cable_spool` | IN | a player's way to hang a cable between two brackets |
| `cable_bracket` | IN | the bracket a slung cable hangs from: spawn files string them |
| `power_cable` | IN | a taut cable across a gap |
| `festoon_bracket` | IN | a string of lights over a street |
| `maglev_rail` | OUT | the maglev and the monorail |
| `maglev_booster` | OUT | the maglev and the monorail |
| `monorail` | OUT | the maglev and the monorail |
| `monorail_booster` | OUT | the maglev and the monorail |
| `banner_bracket` | IN | a line of cloth banners over a street. JUDGEMENT: the block comes (the cable's code draws it already) but no spawn file places it |
| `crane_cable` | IN | hangs from a construction crane (CityWorld's crane pools) |
| `crane_hook` | IN | hangs from a construction crane (CityWorld's crane pools) |
| `crane_magnet` | IN | hangs from a construction crane (CityWorld's crane pools) |
| `crane_grab` | IN | hangs from a construction crane (CityWorld's crane pools) |

**Seats** (8 in, 1 had already, 0 out)

| Block | | Why |
|---|---|---|
| `leather_sofa` | IN | plain furniture: a seat |
| `black_leather_sofa` | IN | plain furniture: a seat |
| `worn_sofa` | IN | plain furniture: a seat |
| `office_chair` | HAVE | the kit's own `office_chair` is this block |
| `black_office_chair` | IN | plain furniture: a seat |
| `plastic_chair` | IN | plain furniture: a seat |
| `red_plastic_chair` | IN | plain furniture: a seat |
| `kiosk_stool` | IN | a plain stool, whatever its id says (a block only: nothing places it) |
| `metal_bench` | IN | a park bench |

**Tables and storage** (8 in, 0 had already, 0 out)

| Block | | Why |
|---|---|---|
| `executive_desk` | IN | plain furniture |
| `metal_desk` | IN | plain furniture |
| `glass_table` | IN | plain furniture |
| `folding_table` | IN | plain furniture |
| `sleek_cabinet` | IN | plain furniture: storage that opens |
| `grey_cabinet` | IN | plain furniture: storage that opens |
| `dark_cabinet` | IN | plain furniture: storage that opens |
| `metal_locker` | IN | plain furniture: storage that opens |

**Markets** (0 in, 0 had already, 11 out)

| Block | | Why |
|---|---|---|
| `market_stall` | OUT | the market: stalls and kiosks are cyberpunk's own |
| `market_stall_blue` | OUT | the market: stalls and kiosks are cyberpunk's own |
| `market_stall_green` | OUT | the market: stalls and kiosks are cyberpunk's own |
| `market_stall_yellow` | OUT | the market: stalls and kiosks are cyberpunk's own |
| `kiosk` | OUT | the market: stalls and kiosks are cyberpunk's own |
| `kiosk_tea` | OUT | the market: stalls and kiosks are cyberpunk's own |
| `kiosk_news` | OUT | the market: stalls and kiosks are cyberpunk's own |
| `kiosk_parts` | OUT | the market: stalls and kiosks are cyberpunk's own |
| `food_truck` | OUT | a market piece with a lit name board. JUDGEMENT: a city has food trucks, but this one is the market's, three blocks long with classes of its own |
| `food_truck_red` | OUT | as the food truck |
| `food_truck_white` | OUT | as the food truck |

**Rubbish and boxes** (7 in, 0 had already, 0 out)

| Block | | Why |
|---|---|---|
| `dumpster` | IN | rubbish: spawn files stand it in alleys and gaps |
| `garbage_can` | IN | rubbish: spawn files stand it in alleys and gaps |
| `rubbish_bags` | IN | rubbish: spawn files stand it in alleys and gaps |
| `cardboard_boxes` | IN | rubbish: spawn files stand it in alleys and gaps |
| `flattened_cardboard` | IN | rubbish: spawn files stand it in alleys and gaps |
| `graffiti` | IN | a tag sprayed on a wall, one of twelve. JUDGEMENT: the words are made-up tags (R4T, KOI, ZER0 ...) |
| `crate_stack` | IN | crates: CityWorld's warehouses and workshops stack them |

**Gardens and statues** (2 in, 0 had already, 2 out)

| Block | | Why |
|---|---|---|
| `raked_sand` | IN | garden ground. JUDGEMENT: a garden block, not a cyberpunk one (nothing places it) |
| `stepping_stone` | IN | garden paving. JUDGEMENT: as the raked sand (nothing places it) |
| `wet_roots` | OUT | a hydroponic tray, for a city that farms under glass |
| `statue_plinth` | OUT | the stand of a hologram statue |

**Rats and cars** (0 in, 0 had already, 11 out)

| Block | | Why |
|---|---|---|
| `rat_cage` | OUT | rats |
| `rat_bed` | OUT | rats |
| `rat_tube` | OUT | rats |
| `hover_car` | OUT | a hover car |
| `hover_car_executive` | OUT | a hover car |
| `hover_car_outrider` | OUT | a hover car |
| `maglev_train` | OUT | the maglev and the monorail |
| `maglev_car` | OUT | the maglev and the monorail |
| `metro_train` | OUT | the maglev and the monorail |
| `metro_car` | OUT | the maglev and the monorail |
| `rat_spawn_egg` | OUT | rats |
<!-- gen_kit: end of the table -->

## 18. Recipes and American limits (2026-12-30 evening). NOTHING COMMITTED

His words: "yah they should have. we can get away with stonecutter recopies where we can for things like cracked asphalt and potholes from regular asphalt."

- `scripts/recipes.py`: a few basics are crafted (ribbed steel, asphalt, the first of each family of furniture), the rest is cut from them in a stonecutter. 398
  recipes (84 shaped, 25 shapeless, 289 stonecutting; the trains' six are kit_trains.py's) for all 389 items. `gen_kit.py` stops if an item has none, if an
  ingredient does not exist or cannot be had, or if two recipes (ours or vanilla's) answer to one grid; proved on a planted case of each. The game loads them all.
  The amounts are first guesses, not played. A stonecutting recipe has no recipe-book page, as vanilla's.
- `speedlimit_<n>_us` now 10 to 75 in fives (80 to 120 `_us` are gone: no save but his test worlds has them). CityWorld shows 25, 35 and 65 unless told otherwise.
- `art/logo/badge.png` is the square logo; the mod list has icon and banner (`iconFile`, `bannerFile`), not yet seen in a client.
- Run the generator with `~/.cache/cityworld-citykit/fastgen.sh` (35 s), not on /mnt/d (over 8 minutes).

## 17. Launch: the banner (2026-12-30)

His words: "want to make a big thing about city city - so will also want a banner for curse forger page to let everyone know about it and that its recomended for non-vanilla citties."

- `art/logo/wordmark.png` (transparent; `wordmark-raw.png` is the image model's output, drawn from CityWorld's and Cyberpunk's wordmarks).
- The banner is CityWorld's `branding/city-kit-banner.jpg`; its generator is `~/.cache/cityworld-citykit/banner/` (`make.py` crops his own screenshots of 2026-12-29, `shoot.sh` renders on Vivo).
- CityWorld's `CURSEFORGE.md` has a section for it before "Three ways in" and a line in the furniture section. Both link to `mc-mods/cityworld-citykit`, the real address since 2026-12-31 (project 1921672). The picture is served from `master`, so it shows only once pushed. Do not paste the page before City Kit is live.

## 19. The van that drives (2026-12-30, 23:00)

His words, on the checklist's parked cars: "can we add drivable vans as well as cars - love the van model."

- `entity/VanEntity` (a `CarEntity`: it drives by the car's settings), two seats, the parked van's four paints. A new one's paint is dealt as the parked vans' are;
  one picked up keeps its own (`minecraft:entity_data` on its item). Item, recipe (a car and a chest); a parked van is now made of a van, as a parked car is of a car.
- **Its model is the parked van's boxes**, written as an entity's mesh by `car_blocks.entity_layer` (`client/CarMeshes`, `textures/entity/car/van_*.png`, `entity/VanPaints`, all generated): change `van()` in
  `scripts/car_blocks.py` and both change. A box is a whole number of pixels to the game, puffed to its real size, so its pictures lie on whole pixels.
  `~/.cache/cityworld-citykit/van_check.py` reads the generated mesh and sheets back against the boxes (`plant` shows it a fault): 42 boxes, 9,252 colours, 0 off.
- The seats of every van moved 11 pixels forward: the wall of the box went through them.
- CityWorld parks it (`cityworld/vehicle/van.json`, `weight` 0.25: CityWorld 8.2 reads it; before that vans and cars come evenly).
- **Seen on a client** (Vivo, muted): the four paints from every side beside the parked van's block, the driver at the wheel in the cab, from inside and out; driven forward and round a bend;
  a sand van broken gave an item that kept its sand. **Not seen:** that item put down again (the script's hand was empty; the game's code sets the paint after it is dealt). **Parked by CityWorld** in two Modern
  cities: 13 vans beside 75 cars (`~/.cache/cityworld-citykit/parked_count.py <entities dir>`).
- The car itself has one paint still (red); the same converter could give it the parked cars' eight.
- CityWorld: Cyberpunk holds a copy of `scripts/car_blocks.py` (`rooms.py --bring`) from before 19 and the wheel fix. Its hover cars use neither, so nothing is wrong there; bring it again with the next change to that mod.

## 20. Twelve branches (2026-12-31)

A branch a Minecraft version and loader, as CityWorld has: `main` is 1.21.11 NeoForge; `mc1.20.1` (Forge), `mc1.21.1`, `mc26.1`, `mc26.2`, `mc26.3`, and the same six with `-fabric`
(checked out in `../CityWorld-CityKit-worktrees/`). The record of each port, with what was measured against main: `~/.cache/cityworld-82port/kit-{old,26,fabric}.md`.

**To carry a change:** commit on main, then a branch at a time.
- What `scripts/gen_kit.py` writes is written again by **each NeoForge/Forge branch's own generator** (it knows that version's form through `scripts/dialect.py`: on 1.20.1 and 1.21.1 a model with a freely
  turned box holds `turned_elements` and the loader `cityworld_citykit:turned`), 21 seconds in a copy on the fast disk. On `/mnt/d` it takes over two minutes, and **a run that is cut off leaves files deleted**:
  34 were, once. A Fabric branch's generator also writes over files ported by hand there: take only the files the change is about, they are its NeoForge sibling's byte for byte.
- Everything else is a cherry-pick by sha.

**Faults that only a client on each version showed, and where their cure lives:**
- *Water, ice and glass vanished behind a vehicle's windows*, on every version. The windows were drawn with `entityTranslucent`, which writes depth, before the level's own see-through blocks. Now:
  1.21.11 `RenderTypes.entityNoOutline`, 26.x `RenderTypes.bannerPattern` (both see-through, lit, no depth; the second draws a pane from its outer side only, so from the van's seat the glass is clear), 1.20.1
  and 1.21.1 `RenderType.entityNoOutline` in `client/LateGlass`. With a shader pack in use the old versions still draw it the old way (not tried).
- *Light dashes between the van's back doors*: a dark strip behind the gap was half the cure, the doors' own inner edges had to be dark too.
- *The cash machine's screen left the world bright* on 1.20.1 only (that version's screens draw their own background).
- *A flat icon of a half-clear picture* (the two glass panes) was a white square on 1.21.11 and solid blue before it: its model has to say `render_type: translucent`. On 1.21.1 and 1.20.1 the item's OWN file
  has to say it (a parent's word is not read), and there the glass door needs it too; on 1.21.11 the door must not have it, or an item frame's leather is lost behind its panes. `scripts/dialect.py` sees to both.
- On Fabric a body stuck under an open trapdoor over a metal ladder.
- **Sodium on Fabric 1.20.1 needs Indium**, or car windows are solid and lit faces dull (read in the source, no crash; the page says it).

**Seen in real clients:** all twelve versions opened a Modern city with the kit; every block and item looked at on the six NeoForge/Forge ones. **Not in the old versions:** pale oak pieces (before 1.21.4), a
settings screen (1.20.1 and Fabric: the page says where the file is).

## 21. For 1.0.1 (2027-01-01): out of the car beside it, icons inside their slots

- *Getting out of a car or a van left you on its roof*: the vehicles are mobs, and a mob that says nothing puts its rider on top of itself. `CarEntity.getDismountLocationForPassenger` now looks for a place
  to stand beside their own door (the driver's is the right), then the other door, then behind and in front, where there is a floor, room, and nothing that hurts; boxed in on every side it is still the
  roof. Measured with a villager and the `/ride` command on a server, 22 cases (four headings, walls, lava, a kerb): 1.0.0 on the roof 22 times of 22, now only in the 2 where the vehicle is walled in. With two aboard
  each gets out on their own side. The test: `~/.cache/cityworld-citykit/getout/go.sh`. And by a
  player on a real 1.21.11 client, with the sneak key: a car and a van, each facing east and south, four times beside it on the ground. The other eleven versions have the same method in their jars (read in the
  bytecode under each loader's own name) and were not opened.
- *Icons cut at the slot's edge* (1.21.6 and later cut what reaches past it; older versions let it run over the next slot): 33 items reached past their slot, by up to 5 of its 16 pixels (server rack, checkout,
  dumpster, every stair rail). `scripts/icons.py`, called by the generator, gives each a model of its own for the item, the same picture a little smaller. Run alone it lists what reaches past. This was chosen over the
  game's `oversized_in_gui`, which would only let them cover their neighbours again.
