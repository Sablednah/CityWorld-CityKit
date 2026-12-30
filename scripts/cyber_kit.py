#!/usr/bin/env python3
"""What the kit takes from CityWorld: Cyberpunk, and how it is taken. Called by gen_kit.py; nothing is run from here.

**The scripts.** scripts/cyber/ holds that mod's generator BYTE FOR BYTE: gen_blocks.py and the modules it calls
(fire_escape, wall_kit, street_kit, furniture, graffiti, garden, hologram, art), gen_data.py for its spawn table and
catalogue.py for the list of everything it makes. They are not edited here: a fix made in Cyberpunk is carried over
by copying the file again (`diff -r scripts/cyber ../CityWorld-Cyberpunk/scripts` shows what has drifted).

**How they are driven.** stage() runs Cyberpunk's own gen_blocks.main() into a throwaway folder, with this mod's id
in place of its own and with the generators of what the kit leaves out (neon signs, billboards, trains, rats, the
sky) stood in for by empty ones. Then harvest() copies into the kit, for each block marked IN in DECISIONS below,
its blockstate, item, loot table and name, and every model and picture those name, and nothing else. So the include
list is the DECISIONS table: flip a word there and run gen_kit.py.

**The pictures.** art/textures/ is laid over the placeholders by Cyberpunk's art.py, exactly as there: a picture
delivered for Cyberpunk and copied into the kit's art/ is used; a block with none wears the placeholder its script
draws.
"""
import contextlib
import io
import json
import math
import os
import re
import shutil
import sys
import types

MODID = "cityworld_citykit"
THEIRS = "cityworld_cyberpunk"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
CYBER = os.path.join(HERE, "cyber")
RES = os.path.join(ROOT, "src/main/resources")

# ---- the decisions ---------------------------------------------------------------------------------------------
# Every item of Cyberpunk's catalogue (scripts/cyber/catalogue.py: its creative tab, section by section), each IN,
# OUT or HAVE. The rule (owner, 2026-12-27: "bring them over from cyberpunk, thinned out - and anything else thats
# not 'cyber' specific"): IN is what a present-day city has; OUT is cyberpunk's own (neon, holograms, screens, the
# sky, hover cars, the maglev, rats, the market) and anything doubtful. HAVE is a block the kit's spike made already
# under the id its reason names: nothing is brought, so the spike's block stays the one CityWorld lays.
# gen_kit.py writes this table into PLAN.md and refuses to run if a catalogue item has no row here.
IN, OUT, HAVE = "IN", "OUT", "HAVE"

PLAIN = "a plain building block"
PANEL = "a plain building block: sheet metal or cladding"
GLASS = "window glass, tinted"
PAVING = "paving"
FENCE = "a metal fence that joins up like iron bars"
GATE = "its fence's gate"
NEON = "neon"
MARKET = "the market: stalls and kiosks are cyberpunk's own"
RAIL = "the maglev and the monorail"
WALL = "wall dressing: spawn files hang it on buildings"
CRANE = "hangs from a construction crane (CityWorld's crane pools)"
SEAT = "plain furniture: a seat"
TABLE = "plain furniture"
STORE = "plain furniture: storage that opens"
COMPUTER = "a computer for a desk"
RUBBISH = "rubbish: spawn files stand it in alleys and gaps"

DECISIONS = [
    # -- Concrete, stone and tile
    ("dark_concrete", IN, PLAIN), ("grimy_concrete", IN, PLAIN), ("stained_concrete", IN, PLAIN),
    ("grimy_tiles", IN, PLAIN), ("black_marble", IN, PLAIN), ("polished_black_marble", IN, PLAIN),
    ("white_marble", IN, PLAIN), ("polished_white_marble", IN, PLAIN), ("green_marble", IN, PLAIN),
    # -- Metal and panels
    ("dark_metal_panel", IN, PANEL), ("gunmetal_plating", IN, PANEL), ("chrome_plating", IN, PANEL),
    ("carbon_panel", IN, PANEL), ("obsidian_panel", IN, PANEL), ("white_composite_panel", IN, PANEL),
    ("ribbed_steel", IN, PANEL), ("patched_sheet_metal", IN, PANEL), ("rusted_ribbed_steel", IN, PANEL),
    ("rusted_panel", IN, PANEL),
    # -- Glass
    ("corporate_glass", IN, GLASS), ("mirror_glass", IN, GLASS), ("smoked_glass", IN, GLASS), ("amber_glass", IN, GLASS),
    ("seamless_glass", IN, "clear glass with no line between its blocks"),
    ("seamless_glass_pane", IN, "the same as a pane"),
    ("glass_door", IN, "a glass door in a metal frame"),
    # -- Streets
    ("asphalt", HAVE, "the kit's own `asphalt` is this block"),
    ("asphalt_slab", IN, "road block: CityWorld lays a drive across a slab pavement in it, found by its name"),
    ("asphalt_half_line", HAVE, "the kit's `asphalt_line` is this block"),
    ("asphalt_half_broken_line", IN, "road block: the dashed centre line. By its name CityWorld lays it in place of the "
     "spike's solid `asphalt_line` (owner, 2026-12-27: \"use the dashed line for roads\")"),
    ("asphalt_crosswalk", IN, "road marking: CityWorld finds it by name and lays a crossing on every junction arm"),
    ("asphalt_manhole", IN, "road block: found by name, one stretch of road in three"),
    ("asphalt_slab_half_broken_line", IN, "road block: a bridge deck's centre line (nothing lays it: the kit names no deck)"),
    ("asphalt_slab_kerb", IN, "road block: a bridge deck's kerb (nothing lays it: the kit names no deck)"),
    ("sidewalk_step", HAVE, "the kit's `kerb` is this block"),
    ("paving_slabs", IN, PAVING), ("paving_slab", IN, PAVING), ("market_paving", IN, PAVING),
    ("market_paving_slab", IN, PAVING),
    ("street_light", HAVE, "the kit's own `street_light` is this block"),
    ("steel_post", IN, "a post for girders and fences"), ("rusty_post", IN, "a post for girders and fences"),
    # -- Trusses, ladders and fire escapes
    ("steel_truss", IN, "a girder: spawn files run it across gaps and streets"),
    ("rusty_truss", IN, "a girder: spawn files run it across gaps and streets"),
    ("light_truss", OUT, "the frame behind a billboard, written inside the billboard's generator"),
    ("metal_ladder", IN, "a fire escape's ladder"), ("rusty_metal_ladder", IN, "a ladder"),
    ("fire_escape_grate", IN, "a fire escape's landing"), ("fire_escape_railing", IN, "a fire escape's rail"),
    ("fire_escape_stairs", IN, "a fire escape's stairs"),
    # -- Fences and gates
    ("chainlink_fence", IN, FENCE), ("chainlink_fence_gate", IN, GATE),
    ("worn_chainlink_fence", IN, FENCE), ("worn_chainlink_fence_gate", IN, GATE),
    ("rusty_chainlink_fence", IN, FENCE), ("rusty_chainlink_fence_gate", IN, GATE),
    ("corrugated_fence", IN, FENCE), ("corrugated_fence_gate", IN, GATE),
    ("worn_corrugated_fence", IN, FENCE), ("worn_corrugated_fence_gate", IN, GATE),
    ("rusty_corrugated_fence", IN, FENCE), ("rusty_corrugated_fence_gate", IN, GATE),
    ("sheet_fence", IN, FENCE), ("sheet_fence_gate", IN, GATE),
    ("worn_sheet_fence", IN, FENCE), ("worn_sheet_fence_gate", IN, GATE),
    ("rusty_sheet_fence", IN, FENCE), ("rusty_sheet_fence_gate", IN, GATE),
    # -- Neon
    ("red_neon", OUT, NEON), ("amber_neon", OUT, NEON), ("green_neon", OUT, NEON), ("cyan_neon", OUT, NEON),
    ("blue_neon", OUT, NEON), ("purple_neon", OUT, NEON), ("pink_neon", OUT, NEON), ("white_neon", OUT, NEON),
    ("failing_amber_neon", OUT, NEON), ("failing_green_neon", OUT, NEON), ("failing_cyan_neon", OUT, NEON),
    ("failing_blue_neon", OUT, NEON), ("failing_purple_neon", OUT, NEON), ("failing_pink_neon", OUT, NEON),
    ("failing_white_neon", OUT, NEON),
    ("red_neon_sign", OUT, NEON), ("amber_neon_sign", OUT, NEON), ("green_neon_sign", OUT, NEON),
    ("cyan_neon_sign", OUT, NEON), ("blue_neon_sign", OUT, NEON), ("purple_neon_sign", OUT, NEON),
    ("pink_neon_sign", OUT, NEON), ("white_neon_sign", OUT, NEON), ("neon_sign", OUT, NEON),
    ("neon_hanging_sign", OUT, NEON),
    # -- Lights
    ("warning_light", IN, "the red lamp on a crane's head and a tall roof's mast"),
    ("searchlight", OUT, "a sky piece"),
    # -- Screens and holograms
    ("billboard", OUT, "a video screen"),
    ("wall_screen", IN, "a flat television on a wall. JUDGEMENT: its picture is a sunset over a skyline, nothing more"),
    ("hologram", OUT, "a hologram"), ("holographic_plate", OUT, "what makes a hologram"),
    # -- Computers and machines
    ("crt_terminal", IN, "an old green-screen terminal. JUDGEMENT: old, not science fiction"),
    ("desktop_computer", IN, COMPUTER), ("laptop", IN, COMPUTER), ("workstation", IN, COMPUTER),
    ("server_rack", IN, "a rack of servers (a block only: no pool of every city's rooms suits it)"),
    ("old_tv", IN, "a small television for a table"),
    ("tv_stack", OUT, "a heap of televisions showing static. JUDGEMENT: cyberpunk's own street dressing"),
    ("vending_machine", IN, "a vending machine, two blocks high"),
    ("wall_vending_machine", IN, "a small vending machine on a wall"),
    # -- On the walls
    ("air_conditioner", IN, WALL), ("exhaust_fan", IN, WALL), ("vent_box", IN, WALL),
    ("vent_grille", IN, "a plain building block: a wall of louvres"), ("vent_plate", IN, WALL), ("wall_duct", IN, WALL),
    ("wall_pipe", IN, WALL), ("junction_box", IN, WALL),
    ("satellite_dish", IN, "roof dressing"), ("whip_aerial", IN, "roof dressing"), ("yagi_aerial", IN, "roof dressing"),
    # -- Cables and cranes
    ("cable_spool", IN, "a player's way to hang a cable between two brackets"),
    ("cable_bracket", IN, "the bracket a slung cable hangs from: spawn files string them"),
    ("power_cable", IN, "a taut cable across a gap"),
    ("festoon_bracket", IN, "a string of lights over a street"),
    ("maglev_rail", OUT, RAIL), ("maglev_booster", OUT, RAIL), ("monorail", OUT, RAIL), ("monorail_booster", OUT, RAIL),
    ("banner_bracket", IN, "a line of cloth banners over a street. JUDGEMENT: the block comes (the cable's code draws "
     "it already) but no spawn file places it"),
    ("crane_cable", IN, CRANE), ("crane_hook", IN, CRANE), ("crane_magnet", IN, CRANE), ("crane_grab", IN, CRANE),
    # -- Seats
    ("leather_sofa", IN, SEAT), ("black_leather_sofa", IN, SEAT), ("worn_sofa", IN, SEAT),
    ("office_chair", HAVE, "the kit's own `office_chair` is this block"),
    ("black_office_chair", IN, SEAT), ("plastic_chair", IN, SEAT), ("red_plastic_chair", IN, SEAT),
    ("kiosk_stool", IN, "a plain stool, whatever its id says (a block only: nothing places it)"),
    ("metal_bench", IN, "a park bench"),
    # -- Tables and storage
    ("executive_desk", IN, TABLE), ("metal_desk", IN, TABLE), ("glass_table", IN, TABLE), ("folding_table", IN, TABLE),
    ("sleek_cabinet", IN, STORE), ("grey_cabinet", IN, STORE), ("dark_cabinet", IN, STORE), ("metal_locker", IN, STORE),
    # -- Markets
    ("market_stall", OUT, MARKET), ("market_stall_blue", OUT, MARKET), ("market_stall_green", OUT, MARKET),
    ("market_stall_yellow", OUT, MARKET), ("kiosk", OUT, MARKET), ("kiosk_tea", OUT, MARKET), ("kiosk_news", OUT, MARKET),
    ("kiosk_parts", OUT, MARKET),
    ("food_truck", OUT, "a market piece with a lit name board. JUDGEMENT: a city has food trucks, but this one is the "
     "market's, three blocks long with classes of its own"),
    ("food_truck_red", OUT, "as the food truck"), ("food_truck_white", OUT, "as the food truck"),
    # -- Rubbish and boxes
    ("dumpster", IN, RUBBISH), ("garbage_can", IN, RUBBISH), ("rubbish_bags", IN, RUBBISH), ("cardboard_boxes", IN, RUBBISH),
    ("flattened_cardboard", IN, RUBBISH),
    ("graffiti", IN, "a tag sprayed on a wall, one of twelve. JUDGEMENT: the words are made-up tags (R4T, KOI, ZER0 ...)"),
    ("crate_stack", IN, "crates: CityWorld's warehouses and workshops stack them"),
    # -- Gardens and statues
    ("raked_sand", IN, "garden ground. JUDGEMENT: a garden block, not a cyberpunk one (nothing places it)"),
    ("stepping_stone", IN, "garden paving. JUDGEMENT: as the raked sand (nothing places it)"),
    ("wet_roots", OUT, "a hydroponic tray, for a city that farms under glass"),
    ("statue_plinth", OUT, "the stand of a hologram statue"),
    # -- Rats and cars
    ("rat_cage", OUT, "rats"), ("rat_bed", OUT, "rats"), ("rat_tube", OUT, "rats"),
    ("hover_car", OUT, "a hover car"), ("hover_car_executive", OUT, "a hover car"), ("hover_car_outrider", OUT, "a hover car"),
    ("maglev_train", OUT, RAIL), ("maglev_car", OUT, RAIL), ("metro_train", OUT, RAIL), ("metro_car", OUT, RAIL),
    ("rat_spawn_egg", OUT, "rats"),
]

VERDICT = {bid: verdict for bid, verdict, _ in DECISIONS}

# What the kit's hand-written Java names by its field in KitBlocks (a block entity type, the cable's renderer, the
# grate that takes a rail): none of these can be flipped OUT without taking that code out first.
NAMED_IN_JAVA = ["cable_bracket", "festoon_bracket", "banner_bracket", "dumpster", "garbage_can", "fire_escape_railing"]

# Items that are no block (nothing to place, so no blockstate and no loot table).
ITEMS = ["cable_spool"]

# A file the kit's own table has written already, which a harvested model names too: the kit's stays. Any other
# clash stops the run, since one of the two would be silently lost.
SHARED = ["assets/" + MODID + "/textures/block/asphalt.png"]

# ---- the Java of each block -------------------------------------------------------------------------------------
# One statement a block for KitBlocks.java's static block, as Cyberpunk registers it. Its plain cubes and its
# clutter rows are read from the CyberBlocks.java its generator writes (java_lines below); the rest it registers
# by hand, in the class each group here names, and those are written out again here.
B = "com.sablednah.cityworldcitykit.block."
THIN_METAL = "p -> p.mapColor(MapColor.METAL).strength(1.5F, 4.0F).sound(SoundType.METAL).noOcclusion()"
ROAD_MARK = ("p -> p.mapColor(MapColor.COLOR_BLACK).strength(1.8F, 6.0F).sound(SoundType.STONE)"
             ".requiresCorrectToolForDrops()")
POST = "p -> p.mapColor(MapColor.METAL).strength(2.0F, 6.0F).sound(SoundType.METAL).noOcclusion()"

JAVA = {
    # FireEscapeBlocks.java
    "metal_ladder": f'add("metal_ladder", {B}MetalLadderBlock::new, KitBlocks::ladder);',
    "rusty_metal_ladder": f'add("rusty_metal_ladder", {B}MetalLadderBlock::new, KitBlocks::ladder);',
    "fire_escape_grate": f'add("fire_escape_grate", {B}GrateBlock::new, KitBlocks::iron);',
    "fire_escape_stairs": (f'add("fire_escape_stairs",\n                p -> new {B}RailStairBlock('
                           'Blocks.IRON_BLOCK.defaultBlockState(), p), KitBlocks::iron);'),
    "fire_escape_railing": 'FIRE_ESCAPE_RAILING = add("fire_escape_railing", IronBarsBlock::new, KitBlocks::iron);',
    "vent_plate": f'add("vent_plate", {B}VentPlateBlock::new,\n                {THIN_METAL});',
    # CyberBlocks.java, the part of its template written by hand
    "dumpster": (f'DUMPSTER = add("dumpster", {B}DumpsterBlock::new,\n                p -> p.mapColor('
                 'MapColor.COLOR_GREEN).strength(3.0F, 6.0F).sound(SoundType.METAL).noOcclusion());'),
    "garbage_can": f'GARBAGE_CAN = add("garbage_can", {B}BinBlock::new,\n                {THIN_METAL});',
    "vending_machine": (f'add("vending_machine", p -> new {B}TallClutterBlock(p, 1, 5, 15, 16),\n                '
                        'p -> p.mapColor(MapColor.COLOR_BLACK).strength(3.0F, 6.0F).sound(SoundType.METAL).noOcclusion()\n'
                        '                        .lightLevel(s -> 9));'),
    "rubbish_bags": (f'add("rubbish_bags", {B}BagsBlock::new,\n                p -> p.mapColor(MapColor.COLOR_BLACK)'
                     '.strength(0.3F).sound(SoundType.WOOL).noOcclusion());'),
    "wall_duct": (f'add("wall_duct", {B}DuctBlock::new,\n                p -> p.mapColor(MapColor.METAL)'
                  '.strength(2.0F, 4.0F).sound(SoundType.METAL).noOcclusion());'),
    "cable_bracket": f'CABLE_BRACKET = add("cable_bracket", {B}CableBracketBlock::new,\n                {THIN_METAL});',
    "paving_slab": 'add("paving_slab", SlabBlock::new, KitBlocks::road);',
    "market_paving_slab": 'add("market_paving_slab", SlabBlock::new, KitBlocks::road);',
    "asphalt_slab": 'add("asphalt_slab", SlabBlock::new, KitBlocks::road);',
    "cardboard_boxes": (f'add("cardboard_boxes", {B}CardboardBlock::new,\n                p -> p.mapColor(MapColor.WOOD)'
                        '.strength(0.4F).sound(SoundType.WOOL).noOcclusion());'),
    "asphalt_half_broken_line": f'add("asphalt_half_broken_line", {B}RoadMarkBlock::new,\n                {ROAD_MARK});',
    "asphalt_crosswalk": f'add("asphalt_crosswalk", {B}RoadMarkBlock::new,\n                {ROAD_MARK});',
    "steel_post": f'add("steel_post", {B}PostBlock::new,\n                {POST});',
    "rusty_post": f'add("rusty_post", {B}PostBlock::new,\n                {POST});',
    # StreetKitBlocks.java
    "festoon_bracket": (f'FESTOON_BRACKET = add("festoon_bracket", {B}CableBracketBlock::new,\n                '
                        f'{THIN_METAL}.lightLevel(s -> 9));'),
    "banner_bracket": f'BANNER_BRACKET = add("banner_bracket", {B}CableBracketBlock::new,\n                {THIN_METAL});',
    "asphalt_slab_half_broken_line": (f'add("asphalt_slab_half_broken_line", {B}RoadMarkSlabBlock::new,\n'
                                      f'                {ROAD_MARK});'),
    "asphalt_slab_kerb": f'add("asphalt_slab_kerb", {B}KerbSlabBlock::new,\n                {ROAD_MARK});',
    # GardenBlocks.java
    "glass_door": 'door("glass_door");',
    "raked_sand": (f'add("raked_sand", {B}RakedSandBlock::new,\n                p -> p.mapColor(MapColor.SAND)'
                   '.strength(0.5F).sound(SoundType.SAND));'),
    "stepping_stone": (f'add("stepping_stone", {B}SteppingStoneBlock::new,\n                p -> p.mapColor('
                       'MapColor.STONE).strength(1.5F, 6.0F).sound(SoundType.STONE).noOcclusion());'),
    # HoloBlocks.java
    "seamless_glass_pane": ('add("seamless_glass_pane", IronBarsBlock::new,\n                p -> p.mapColor('
                            'MapColor.NONE).strength(0.3F).sound(SoundType.GLASS).noOcclusion());'),
    "metal_bench": (f'add("metal_bench",\n                p -> new {B}BenchBlock(Blocks.IRON_BLOCK.defaultBlockState(), p),\n'
                    f'                {POST});'),
    "cable_spool": f'TAB.add(ITEMS.registerItem("cable_spool", {B}CableSpoolItem::new));',
}
for _make in ("chainlink", "sheet", "corrugated"):
    for _cond in ("", "worn_", "rusty_"):
        _id = f"{_cond}{_make}_fence"
        JAVA[_id] = f'add("{_id}", {B}MetalFenceBlock::new, KitBlocks::iron);'
        JAVA[_id + "_gate"] = f'add("{_id}_gate", {B}MetalGateBlock::new, KitBlocks::iron);'

# the one-line registrations Cyberpunk's generator writes into its CyberBlocks.java: a cube, or a clutter row
ONE_LINE = re.compile(r'^        (?:add|clutter|seat|sofa|storage)\("(\w+)", .*\);$')


# ---- loading and running Cyberpunk's scripts --------------------------------------------------------------------

# The generators gen_blocks.py imports for what the kit leaves out. Its file is here unedited, so each needs a
# module of its name to import; an empty one whose entry point makes nothing lets its main() run to the end.
LEFT_OUT = ("rail_kit", "trains", "billboards", "text_signs", "creatures", "sky", "paintings")

_mods = None


def bar(e0, e1, v0, v1, about, picture, climbs="east"):
    """fire_escape.bar, with ends that let nothing through; it stands in for that one (modules(), below), and is written
    against its text: what a bar is, and why it is laid up of strips, is said there.

    There the half pixel left between a strip's square end and the cell's side is filled strip by strip, by slices whose
    corners just touch the strip's: a point, which an eye at a slant sees in by, and the sky behind it (scripts/face_holes.py
    counts such pixels). Here the slices stand the whole height of the bar, in two courses with one piece behind them."""
    fe = sys.modules["fire_escape"]
    root2, c = math.sqrt(2), math.sqrt(0.5)
    line = lambda v, x: about + root2 * v + x - 8
    out = fe.bar_as_theirs(e0, e1, v0, v1, about, picture)
    if line(v1, 16) > 32:  # (laid up in thin strips with ends of their own: it has no slices)
        return [fe.toward_north(e) for e in out] if climbs == "north" else out
    out = [e for e in out if "rotation" in e]
    deep = c * (v1 - v0) / len(out)  # (how far in from the cell's side a strip's end reaches)
    n, thick = 4, v1 - v0
    side, edge = {"uv": [4, 0.02, 5, round(thick - 0.02, 3)]}, {"uv": [4, 0, 5, round(min(16, e1 - e0), 3)]}

    def slice_(x0, x1, foot, head, inset, faces):
        out.append({"from": [x0, foot, e0 + inset], "to": [x1, head, e1 - inset],
                    "faces": {f: dict({"texture": picture}, **uv) for f, uv in dict(faces, north=side, south=side).items()}})
    for i in range(2 * n):  # (two courses, the second half a slice on: its middles stand behind the first one's seams)
        a = deep * (i if i < n else i - n + 0.5) / n
        b, inset = a + deep / n, 0.03 if i < n else 0.06
        slice_(a, b, line(v0, a), line(v1, a), inset, {"down": edge, "east": side})
        slice_(16 - b, 16 - a, line(v0, 16 - a), line(v1, 16 - a), inset, {"up": edge, "west": side})
    # and behind all of those, inside the bar, one that has no seam: what is seen by a seam is this
    slice_(0.02, deep + 0.6, line(v0, deep + 0.6), line(v1, 0.02), 0.09, {})
    slice_(16 - deep - 0.6, 15.98, line(v0, 15.98), line(v1, 16 - deep - 0.6), 0.09, {})
    for x, name in ((0.1, "west"), (15.9, "east")):  # (the end itself, as there)
        out.append({"from": [x, line(v0, x), e0 + 0.03], "to": [x, line(v1, x), e1 - 0.03],
                    "faces": {name: {"texture": picture, "uv": [4, 0, round(4 + e1 - e0, 3), round(min(2.9, root2 * thick), 3)]}}})
    return [fe.toward_north(e) for e in out] if climbs == "north" else out


def modules():
    """Cyberpunk's scripts, loaded once, this mod's id in place of theirs."""
    global _mods
    if _mods is None:
        sys.path.insert(0, CYBER)
        for name in LEFT_OUT:
            empty = types.ModuleType(name)
            setattr(empty, name, lambda lang, write, assets, data: [])
            sys.modules[name] = empty
        import art
        import catalogue
        import fire_escape
        import furniture
        import garden
        import gen_blocks
        import gen_data
        import graffiti
        import hologram
        import street_kit
        import wall_kit
        # (gen_data keeps its own id: its tables are built as it loads, and gen_kit renames what it takes)
        for mod in (art, catalogue, fire_escape, furniture, garden, gen_blocks, graffiti, hologram, street_kit, wall_kit):
            mod.MODID = MODID
        fire_escape.bar_as_theirs, fire_escape.bar = fire_escape.bar, bar
        # its last step writes recipes and checks them against the game's jar: the kit has no recipes yet
        catalogue.main = lambda: None
        _mods = types.SimpleNamespace(art=art, catalogue=catalogue, gen_blocks=gen_blocks, gen_data=gen_data,
                                      wall_kit=wall_kit)
    return _mods


def catalogue_order():
    """[(section, [item ...]) ...]: Cyberpunk's creative tab."""
    return [(section, [item for item, _ in items]) for section, items in modules().catalogue.CATALOGUE]


def check_decisions():
    """Every catalogue item has one row, and every row is a catalogue item."""
    listed = [item for _, items in catalogue_order() for item in items]
    rows = [bid for bid, _, _ in DECISIONS]
    bad = ([f"{i} is in Cyberpunk's catalogue and has no row in DECISIONS" for i in listed if i not in VERDICT]
           + [f"{i} has a row in DECISIONS and is not in Cyberpunk's catalogue" for i in rows if i not in listed]
           + [f"{i} has two rows in DECISIONS" for i in sorted(set(rows)) if rows.count(i) > 1]
           + [f"{i} is {VERDICT[i]} in DECISIONS, and the kit's Java names it" for i in NAMED_IN_JAVA if VERDICT.get(i) != IN])
    if bad:
        raise SystemExit("cyber_kit: " + "; ".join(bad))


def brought():
    """The ids marked IN, in the catalogue's order."""
    return [item for _, items in catalogue_order() for item in items if VERDICT[item] == IN]


def stage(folder):
    """Cyberpunk's whole generator run into `folder` (laid out as its repo is), under this mod's id."""
    m = modules()
    gb = m.gen_blocks
    gb.ROOT = folder
    gb.ASSETS = os.path.join(folder, "src/main/resources/assets", MODID)
    gb.DATA = os.path.join(folder, "src/main/resources/data")
    # (wall_kit copies one picture from a third repo, Threadwork, when it finds it beside its own: pointed at the
    # stage it finds nothing, so the kit's output does not depend on what else is checked out on the machine)
    m.wall_kit.ROOT = folder
    m.art.ROOT = folder
    m.art.ASSETS = gb.ASSETS
    m.art.ART = os.path.join(ROOT, "art", "textures")
    weights = os.path.join(ROOT, "art", "weights.json")
    m.art.WEIGHTS = json.load(open(weights, encoding="utf-8")) if os.path.exists(weights) else {}
    said = io.StringIO()
    with contextlib.redirect_stdout(said):  # its own counts are of things the kit mostly leaves behind
        gb.main()
    return gb.ASSETS, gb.DATA


def java_lines(folder):
    """{id: its registration}, for every block brought: read from the staged CyberBlocks.java, or from JAVA above."""
    found = {}
    path = os.path.join(folder, "src/main/java/com/sablednah/cityworldcyberpunk/CyberBlocks.java")
    for line in open(path, encoding="utf-8").read().split("\n"):
        hit = ONE_LINE.match(line)
        if hit:
            found[hit.group(1)] = line.strip()
    out, bad = {}, []
    for bid in brought():
        if bid in JAVA:
            out[bid] = JAVA[bid]
        elif bid in found:
            out[bid] = found[bid]
        else:
            bad.append(bid)
    if bad:
        raise SystemExit("cyber_kit: no Java registration known for " + ", ".join(bad))
    return out


# ---- taking what is IN -----------------------------------------------------------------------------------------

def _models_in(node):
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "model" and isinstance(value, str):
                yield value
            else:
                yield from _models_in(value)
    elif isinstance(node, list):
        for value in node:
            yield from _models_in(value)


def harvest(assets, data):
    """Copy into the kit everything the blocks marked IN need, and return {lang key: name} for them. A file the kit
    has already is left alone if it is the same, or if SHARED names it; any other clash stops the run."""
    ours = MODID + ":"
    clashes, missing = [], []

    def take(src, rel):
        dst = os.path.join(RES, rel)
        if not os.path.exists(src):
            missing.append(rel)
            return
        if os.path.exists(dst):
            if open(src, "rb").read() != open(dst, "rb").read() and rel not in SHARED:
                clashes.append(rel)
            return
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)

    a = "assets/" + MODID + "/"
    seen = set()

    def take_model(ref):
        if not ref.startswith(ours) or ref in seen:
            return
        seen.add(ref)
        rel = "models/" + ref.split(":", 1)[1] + ".json"
        take(os.path.join(assets, rel), a + rel)
        if not os.path.exists(os.path.join(assets, rel)):
            return
        model = json.load(open(os.path.join(assets, rel), encoding="utf-8"))
        take_model(model.get("parent", ""))
        for value in model.get("textures", {}).values():
            if value.startswith(ours):
                picture = "textures/" + value.split(":", 1)[1] + ".png"
                take(os.path.join(assets, picture), a + picture)
                if os.path.exists(os.path.join(assets, picture + ".mcmeta")):  # (its animation, if it moves)
                    take(os.path.join(assets, picture + ".mcmeta"), a + picture + ".mcmeta")

    def take_models_of(rel):
        take(os.path.join(assets, rel), a + rel)
        if os.path.exists(os.path.join(assets, rel)):
            for ref in _models_in(json.load(open(os.path.join(assets, rel), encoding="utf-8"))):
                take_model(ref)

    theirs = json.load(open(os.path.join(assets, "lang/en_us.json"), encoding="utf-8"))
    lang = {}
    for bid in brought():
        take_models_of(f"items/{bid}.json")
        if bid in ITEMS:
            names = {k: v for k, v in theirs.items() if k == f"item.{MODID}.{bid}" or k.startswith(f"item.{MODID}.{bid}.")}
        else:
            take_models_of(f"blockstates/{bid}.json")
            loot = f"{MODID}/loot_table/blocks/{bid}.json"
            take(os.path.join(data, loot), "data/" + loot)
            names = {k: v for k, v in theirs.items() if k == f"block.{MODID}.{bid}"}
        if not names:
            missing.append(f"a name for {bid}")
        lang.update(names)
    if missing or clashes:
        raise SystemExit("cyber_kit: " + "; ".join([f"Cyberpunk's generator did not write {m}" for m in missing]
                                                   + [f"{c} is written by the kit's own table and differently by "
                                                      "Cyberpunk's generator" for c in clashes]))
    return lang


def take_tags(data, registered):
    """The block and item tags Cyberpunk's generator writes for its blocks (climbable ladders, stairs, doors, what a
    duct joins ...), cut down to the blocks the kit has. Not the pickaxe tag: gen_kit writes the tool tags."""
    ours = MODID + ":"
    for folder, _, files in sorted(os.walk(data)):
        rel = os.path.relpath(folder, data).replace(os.sep, "/")
        if "/tags/" not in rel + "/" or rel.endswith("tags/block/mineable"):
            continue
        for name in sorted(files):
            tag = json.load(open(os.path.join(folder, name), encoding="utf-8"))
            kept = [v for v in tag["values"] if not (isinstance(v, str) and v.startswith(ours)) or v in registered]
            if any(isinstance(v, str) and v.startswith(ours) for v in kept):
                out = os.path.join(RES, "data", rel, name)
                os.makedirs(os.path.dirname(out), exist_ok=True)
                with open(out, "w", encoding="utf-8") as f:
                    json.dump(dict(tag, values=kept), f, indent=2)
                    f.write("\n")


def take_structure(data, path):
    """One structure template (the id's path, e.g. fire_escape/middle) from the stage into the kit."""
    rel = f"{MODID}/structure/{path}.nbt"
    src, dst = os.path.join(data, rel), os.path.join(RES, "data", rel)
    if not os.path.exists(src):
        raise SystemExit(f"cyber_kit: Cyberpunk's generator did not write the structure {path}")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)


def take_steady_lights(folder):
    """The still pictures of what blinks, for the steady-lights choice (client/ClientOptions): of the pack Cyberpunk's
    generator makes, the pictures whose blinking original the kit has."""
    pack = os.path.join(folder, "src/main/resources/resourcepacks/steady_lights")
    out = os.path.join(RES, "resourcepacks/steady_lights")
    meta = json.load(open(os.path.join(pack, "pack.mcmeta"), encoding="utf-8"))
    meta["pack"]["description"] = "CityWorld: City Kit - steady lights"
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "pack.mcmeta"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
        f.write("\n")
    stills = os.path.join(pack, "assets", MODID, "textures")
    taken = 0
    for base, _, files in sorted(os.walk(stills)):
        for name in sorted(files):
            rel = os.path.relpath(os.path.join(base, name), stills).replace(os.sep, "/")
            if os.path.exists(os.path.join(RES, "assets", MODID, "textures", rel)):
                dst = os.path.join(out, "assets", MODID, "textures", rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(os.path.join(base, name), dst)
                taken += 1
    return taken


# Boxes of the brought models that lay on one plane and fought for it (scripts/face_fights.py, 2026-12-28), as the copies in
# scripts/cyber/ have them and as the kit draws them: {model: [(from, to, from here, to here)]}. Cyberpunk's own scripts have
# had the same repair since 2026-12-29: when they are copied over again a row here finds nothing, says so, and goes.
APART = {
    # (the magnet's two bars across lay in the top of its ring and in the heads of its four chains)
    "crane_magnet": [((3, 11.5, 7.5), (13, 12, 8.5), (3, 11.25, 7.5), (13, 11.75, 8.5)), ((7.5, 11.5, 3), (8.5, 12, 13), (7.5, 11.2, 3), (8.5, 11.7, 13))]
    + [((x, 8, z), (x + 1, 12, z + 1), (x, 8, z), (x + 1, 11.2, z + 1)) for x, z in ((3, 7.5), (12, 7.5), (7.5, 3), (7.5, 12))],
    # (the mast's ends lay in its foot's and in the boom)
    "yagi_aerial": [((7.5, 0, 12), (8.5, 12, 13), (7.5, 1, 12), (8.5, 11, 13))],
}
# (the lining of a bin's sides ran on under the lining of its front and back)
for bin_, x0, x1, z0, z1, y0, y1, sides in (("dumpster_single", 1, 15, 2, 15, 16, 20, "we"), ("dumpster_left", 1, 16, 2, 15, 16, 20, "w"),
                                            ("dumpster_right", 0, 15, 2, 15, 16, 20, "e"), ("garbage_can", 3.5, 12.5, 3.5, 12.5, 9, 12, "we")):
    for opened in ("", "_open"):
        APART[bin_ + opened] = [((x, y0, z0), (x + 1, y1, z1), (x, y0, z0 + 1), (x + 1, y1, z1 - 1))
                                for x in ([x0] if "w" in sides else []) + ([x1 - 1] if "e" in sides else [])]


def keep_apart(assets):
    """In what Cyberpunk's generator has just made, before the kit takes from it: lays APART's boxes, and stands every lit front off the face it lights: Cyberpunk stands it a hundredth of a pixel
    off, which the game cannot tell from none across a street, and the front flickers between lit and dark."""
    models = os.path.join(assets, "models/block")

    def put(path, m):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(m, f, indent=2)
            f.write("\n")
    for name, rows in APART.items():
        path = os.path.join(models, name + ".json")
        m = json.load(open(path))
        for was0, was1, now0, now1 in rows:
            hit = [e for e in m["elements"] if tuple(e["from"]) == tuple(was0) and tuple(e["to"]) == tuple(was1)]
            if len(hit) != 1:
                raise SystemExit(f"cyber_kit: {name} has {len(hit)} boxes {was0} to {was1}: repaired in Cyberpunk's scripts? Then drop its row in APART")
            hit[0]["from"], hit[0]["to"] = list(now0), list(now1)
        put(path, m)
    for path in sorted(os.path.join(at, f) for at, _, files in os.walk(models) for f in files):
        m, changed = json.load(open(path)), False
        for e in m.get("elements", ()):
            if e.get("light_emission") and abs(e["to"][2] - e["from"][2] - 0.01) < 1e-6 and list(e["faces"]) == ["north"]:
                e["from"][2] = round(e["to"][2] - 0.06, 3)
                changed = True
        if changed:
            put(path, m)


def plan_table():
    """The DECISIONS table as PLAN.md shows it."""
    reason = {bid: why for bid, _, why in DECISIONS}
    lines = []
    for section, items in catalogue_order():
        counts = {v: sum(1 for i in items if VERDICT[i] == v) for v in (IN, HAVE, OUT)}
        lines += ["", f"**{section}** ({counts[IN]} in, {counts[HAVE]} had already, {counts[OUT]} out)", "",
                  "| Block | | Why |", "|---|---|---|"]
        lines += [f"| `{i}` | {VERDICT[i]} | {reason[i]} |" for i in items]
    return "\n".join(lines[1:])
