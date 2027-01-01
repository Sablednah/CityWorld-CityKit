#!/usr/bin/env python3
"""Generate everything generated in CityWorld: City Kit, from the tables below: the textures (drawn here, seeded,
so a re-run gives the same pixels), blockstates, block and item models, loot tables, the lang file, the Java
registry (KitBlocks.java), the car's meshes (client/CarMeshes.java, from the Blockbench export in
art/models/commuter), the trains (scripts/kit_trains.py: client/TrainMeshes.java, their skins, recipes and tags)
and the data CityWorld reads. Run from anywhere:  python3 scripts/gen_kit.py

EVERYTHING under src/main/resources is written by this script, and those folders are emptied first: a file put
there by hand is lost at the next run. Change the tables, or the code that writes a file, and run it again.

The textures are placeholders drawn by code, in the manner of CityWorld: Cyberpunk's generators (whose drawing
functions and models most of this is taken from): readable shapes and the right colours, so the kit can be judged
in a city before anyone paints. The script ends with a check that every model a blockstate names and every picture
a model names is there (a missing one is a purple-and-black block in game), and stops with an error if not.

Two kinds of block. The kit's own (BLOCKS below: the spike's road, lamp, sign, furniture and cash machine) are drawn
and written here. The rest are CityWorld: Cyberpunk's, the ones that are not cyberpunk's alone: its generator scripts
sit unedited in scripts/cyber/ and scripts/cyber_kit.py runs them and takes what its DECISIONS table marks IN. Where
those stand in a city, and how many, is decided here (THIN, DROP, POOLS).
"""
import glob
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile

from PIL import Image

sys.dont_write_bytecode = True  # no __pycache__ beside scripts that are copied between two repos
import cyber_kit  # noqa: E402  (scripts/cyber_kit.py: what comes from CityWorld: Cyberpunk)
import dialect  # noqa: E402  (scripts/dialect.py: what this Minecraft line's game reads differently)
import kit_trains  # noqa: E402  (scripts/kit_trains.py: the metro and mainline trains, and the station markers)
import car_blocks  # noqa: E402  (scripts/car_blocks.py: the car as blocks, parked and wrecked)
import chemicals  # noqa: E402  (scripts/chemicals.py: the coloured liquids for vats and silos)
import recipes  # noqa: E402  (scripts/recipes.py: how everything is made)
import kit_rooms  # noqa: E402  (scripts/kit_rooms.py: what a kitchen, a bathroom, a shop and an office are fitted out with)
import icons  # noqa: E402  (scripts/icons.py: what is bigger than a block, made to fit its slot)

MODID = "cityworld_citykit"
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = os.path.join(ROOT, "src/main/resources")
ASSETS = os.path.join(RES, "assets", MODID)
DATA = os.path.join(RES, "data")
JAVA = os.path.join(ROOT, "src/main/java/com/sablednah/cityworldcitykit")
CAR_ART = os.path.join(ROOT, "art/models/commuter")

FACINGS = (("north", 0), ("east", 90), ("south", 180), ("west", 270))
S6 = ("north", "south", "west", "east", "up", "down")

# ---- how much street dressing ----------------------------------------------------------------------------------
# The kit dresses EVERY CityWorld city, so it places a share of what CityWorld: Cyberpunk places in its own (owner,
# 2026-12-26: "the dangling cables (but less than cyberpunk has) and girders - again less"). Each spawn file is
# Cyberpunk's own (same districts, same spot, same block) at this share of its strength, by family: the family is
# the file's group (GROUPS below). 1.0 is as much as Cyberpunk; a family not named takes THIN_DEFAULT. A share is
# taken as Cyberpunk takes its own: fewer at a time first, then less often (gen_data._level).
THIN = {
    "cable": 0.3, "girder": 0.3, "festoon": 0.3, "graffiti": 0.3,
    "air_conditioner": 0.5, "duct": 0.5, "vent": 0.5, "junction_box": 0.5, "pipe": 0.5, "fire_escape": 0.5,
    "aerial": 0.5, "warning_light": 0.5, "rubbish": 0.5, "vending": 0.5,
}
THIN_DEFAULT = 0.5
# Cyberpunk's densest files are left out whole, not thinned: the slum's and the shopping squares' extra layers, and
# everything of its market streets (a file by any of these beginnings of its name).
DROP = ("slum_", "square_", "market_", "round_market_")
# ...but one: nothing else of Cyberpunk's hangs a pipe on a wall, so its lower pipes come under a plainer name.
KEEP = {"slum_pipes": "wall_pipes"}
# Families the kit does not place at all: banners (the block comes, see cyber_kit.DECISIONS) and the market.
NOT_PLACED = ("banner", "market")

# What kind of thing a spawn file stands, for CityWorld 8.2's "group": where a world has a look (Cyberpunk's) and a
# file of a group names that look, the group's other files stand aside there, so with both mods installed a
# cyberpunk city gets Cyberpunk's cables and not the kit's as well. That only works while both mods give the same
# thing the same group: THIS TABLE AND group_of() ARE COPIED FROM CityWorld: Cyberpunk's scripts/gen_data.py, WHICH
# HOLDS THE SAME TABLE, AND THE TWO CHANGE TOGETHER. (spawn_files() checks it against the copy in scripts/cyber/.)
GROUPS = [
    ("wall_vending_machine", "vending"), ("vending_machine", "vending"),
    ("air_conditioner", "air_conditioner"), ("ac_riser", "air_conditioner"), ("ac_run", "air_conditioner"),
    ("ac_pair", "air_conditioner"),
    ("wall_duct", "duct"), ("vent_plate", "vent"), ("vent_box", "vent"), ("vent_riser", "vent"),
    ("exhaust_fan", "vent"), ("fan_run", "vent"),
    ("junction_box", "junction_box"), ("cable_bracket", "cable"), ("power_cable", "cable"),
    ("rusty_truss", "girder"), ("steel_truss", "girder"), ("steel_post", "girder"), ("rusty_post", "girder"),
    ("wall_pipe", "pipe"), ("fire_escape", "fire_escape"), ("metal_ladder", "fire_escape"),
    ("satellite_dish", "aerial"), ("yagi_aerial", "aerial"), ("whip_aerial", "aerial"), ("lightning_rod", "aerial"),
    ("warning_light", "warning_light"),
    ("dumpster", "rubbish"), ("garbage_can", "rubbish"), ("rubbish_bags", "rubbish"), ("cardboard_boxes", "rubbish"),
    ("flattened_cardboard", "rubbish"), ("crate_stack", "rubbish"), ("barrel", "rubbish"),
    ("festoon_bracket", "festoon"), ("banner_bracket", "banner"), ("graffiti", "graffiti"),
    ("market_stall", "market"), ("kiosk", "market"), ("smoker", "market"), ("stall", "market"),
]


def group_of(data):
    what = data.get("block") or data.get("structure") or ""
    for word, group in GROUPS:
        if word in what:
            return "dressing/" + group
    return None


# ---- the kit's own blocks --------------------------------------------------------------------------------------
# One row a block, in the creative tab's order (what comes from Cyberpunk follows them, in its own tab's order). make: which Java block it is and which models it gets.
#   cube     a plain full block                      mark   a road block with a facing (block/RoadMarkBlock)
#   piece    a box with a front (block/ClutterBlock) seat   the same, sat on by using it (block/SeatBlock)
#   lamp     the street light (block/LampPostBlock)  sign   the two-high road sign (block/RoadSignBlock)
#   atm      the cash machine (block/AtmBlock)    kerb   the kerb, which turns corners (block/KerbBlock)
#   slab     a road slab                             own    one of a family written by a loop further down (the
#                                                           signs, the roofs, the indoor stairs): its row carries
#                                                           its own Java statement, and its family writes its files
# box: the collision and outline box of the piece facing north (its front toward -z). feel: what it is made of
# (its map colour and its sound). light: the block light it gives. seat: how high a sitter sits, in sixteenths.
BLOCKS = [
    # -- the road: CityWorld finds the line and the kerb from the asphalt (the road_kit tags below)
    dict(id="asphalt", name="Asphalt", make="cube"),
    dict(id="asphalt_line", name="Asphalt Centre Line", make="mark"),
    dict(id="asphalt_pothole", name="Potholed Asphalt", make="cube"),
    # (the kerb turns corners as a stair does: owner, 2026-12-27, "need inner corner and outer corner kerbs")
    dict(id="kerb", name="Kerb", make="kerb"),
    # a stop line, for a level crossing: the whole top white. CityWorld finds it by name, <surface>_stop_line
    dict(id="asphalt_stop_line", name="Asphalt Stop Line", make="cube"),
    # the worn road of an industrial district (owner, 2026-12-27: "its own lighter coloured worn asphalt block.
    # With pothole/crack blocks instead of the stone - and its own marking blocks"): found by name from the surface
    dict(id="worn_asphalt", name="Worn Asphalt", make="cube"),
    dict(id="worn_asphalt_crack", name="Cracked Worn Asphalt", make="cube"),
    dict(id="worn_asphalt_pothole", name="Potholed Worn Asphalt", make="cube"),
    dict(id="worn_asphalt_half_broken_line", name="Worn Asphalt Half Dashed Line", make="mark"),
    dict(id="worn_asphalt_crosswalk", name="Worn Asphalt Crossing", make="mark"),
    dict(id="worn_asphalt_stop_line", name="Worn Asphalt Stop Line", make="cube"),
    dict(id="worn_asphalt_manhole", name="Worn Asphalt Manhole", make="cube"),
    dict(id="worn_asphalt_slab", name="Worn Asphalt Slab", make="slab"),
    # -- street dressing
    dict(id="street_light", name="Street Light", make="lamp"),
    dict(id="road_sign", name="Tall Give Way Sign", make="sign"),
    # -- office and home
    dict(id="office_chair", name="Office Chair", make="seat", box=(3.5, 0, 3.5, 12.5, 9, 12.5), seat=9, feel="metal"),
    # the desk is here because CityWorld stands a computer only on a desk from the furniture pool: without one
    # its offices keep their fence-and-plate tables and no computer is placed at all (Rooms/PlatRoom.drawDesk)
    dict(id="desk", name="Office Desk", make="piece", box=(0, 0, 0, 16, 16, 16), feel="wood"),
    dict(id="pc", name="Desktop Computer", make="piece", box=(2, 0, 1.5, 14, 10, 14), light=5, feel="metal"),
    # (a sofa turns corners as a stair does: owner, 2026-12-27, "will need a corner piece as well and connecting
    # like stairs". Cyberpunk's block/SofaBlock, which the three sofas brought from there have always had.)
    dict(id="sofa", name="Sofa", make="sofa", box=(0, 0, 2, 16, 8, 15), seat=8, feel="cloth"),
    dict(id="tv", name="Television", make="piece", box=(0.5, 0, 6.5, 15.5, 12.5, 10.5), light=7, feel="metal"),
    dict(id="toilet", name="Toilet", make="seat", box=(3.5, 0, 2.5, 12.5, 15, 15), seat=8, feel="stone"),
    # -- the cash machine
    dict(id="atm", name="Cash Machine", make="atm", box=(1, 0, 3, 15, 16, 16), light=6, feel="metal"),
    # -- the letter boxes on the wall of an apartment block's lobby (owner, 2026-12-28: "a mailbox block for the
    # lobby"): against the wall behind it, six pixels deep and the whole width and height of its cell, so a run of
    # them, and a second row on top, is one bank. Its facing is the way its doors face: into the room.
    dict(id="mailbox_bank", name="Letter Boxes", make="piece", box=(0, 0, 10, 16, 16, 16), feel="metal"),
    # -- what a train in automatic mode stops over, laid under a rail (scripts/kit_trains.py draws them and lists
    # them in the tags the train reads): a stop, where it waits and goes on, and a terminus, where it turns back
    dict(id="station_marker", name="Station Stop Marker", make="cube"),
    dict(id="terminus_marker", name="Terminus Marker", make="cube"),
]

FEEL = {"wood": ("WOOD", "WOOD"), "stone": ("STONE", "STONE"), "metal": ("METAL", "METAL"), "cloth": ("WOOL", "WOOL")}

# What is not a block's name: the car, the tab, the cash machine's screen, the settings screen.
LANG = {
    f"itemGroup.{MODID}": "CityWorld: City Kit",
    f"item.{MODID}.car": "Car",
    f"entity.{MODID}.car": "Car",
    f"item.{MODID}.van": "Van",
    f"entity.{MODID}.van": "Van",
    f"entity.{MODID}.seat": "Seat",
    f"screen.{MODID}.atm": "Cash Machine",
    f"screen.{MODID}.atm.balance": "Balance: %s",
    f"screen.{MODID}.atm.no_bank": "No bank here.",
    f"screen.{MODID}.atm.withdraw": "Buy an emerald for %s",
    f"screen.{MODID}.atm.paid": "Paid %s for an emerald.",
    f"screen.{MODID}.atm.too_poor": "Not enough money: an emerald costs %s.",
    f"screen.{MODID}.atm.refused": "The bank said no.",
    f"{MODID}.configuration.title": "CityWorld: City Kit",
    f"{MODID}.configuration.atm": "Cash machine",
    f"{MODID}.configuration.atm.tooltip": "What a cash machine does. It needs SableCraft Standards, or an economy registered with it, to do anything.",
    f"{MODID}.configuration.atmWithdraw": "Withdraw",
    f"{MODID}.configuration.atmWithdraw.tooltip": "A cash machine sells an emerald for money from the player's balance. Off: it only shows the balance.",
    f"{MODID}.configuration.atmEmeraldPrice": "Emerald price",
    f"{MODID}.configuration.atmEmeraldPrice.tooltip": "What one emerald costs at a cash machine.",
    f"{MODID}.configuration.car": "Car and van",
    f"{MODID}.configuration.car.tooltip": "How the car and the van drive: how fast, how hard it pulls away and brakes, how sharply it turns.",
    f"{MODID}.configuration.carTopSpeed": "Top speed",
    f"{MODID}.configuration.carTopSpeed.tooltip": "A car's top speed, in blocks a tick. 0.6 is 12 blocks a second.",
    f"{MODID}.configuration.carAcceleration": "Acceleration",
    f"{MODID}.configuration.carAcceleration.tooltip": "How much speed a tick of throttle adds, in blocks a tick.",
    f"{MODID}.configuration.carBraking": "Braking",
    f"{MODID}.configuration.carBraking.tooltip": "How much speed a tick of braking takes off, in blocks a tick.",
    f"{MODID}.configuration.carSteering": "Steering",
    f"{MODID}.configuration.carSteering.tooltip": "How far a car turns in a tick with the wheel hard over, in degrees, once it is moving.",
    f"{MODID}.configuration.steadyLights": "Steady lights",
    f"{MODID}.configuration.steadyLights.tooltip": "No blinking warning lamps and no stuttering strings of lights, for anyone a flashing light troubles. Changing it reloads the game's resources.",
}


def write(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        if isinstance(obj, str):
            f.write(obj)
        else:
            json.dump(obj, f, indent=2)
            f.write("\n")


# ---- textures --------------------------------------------------------------------------------------------------

def clamp(v):
    return max(0, min(255, int(v)))


def shade(c, d):
    return tuple(clamp(x + d) for x in c)


def mix(a, b, t):
    return tuple(clamp(a[i] * (1 - t) + b[i] * t) for i in range(3))


ASPHALT = (30, 31, 34)
WORN_ASPHALT = (98, 99, 97)  # an old road: the tar gone grey, between the new road's black and a concrete's pale
WHITE_PAINT = (226, 226, 218)


def texture(kind):
    """One 16x16 picture by name. Seeded by the name: the same pixels every run."""
    rnd = random.Random("kit-" + kind)
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))

    def put(x, y, c, a=255):
        if 0 <= x < 16 and 0 <= y < 16:
            img.putpixel((x, y), tuple(c[:3]) + (a,))

    def at(x, y):
        return img.getpixel((x, y))[:3]

    def fill(c, j=5):
        for y in range(16):
            for x in range(16):
                put(x, y, shade(c, rnd.randint(-j, j)))

    def frame(c, box=(0, 0, 16, 16)):
        x0, y0, x1, y1 = box
        for x in range(x0, x1):
            put(x, y0, c)
            put(x, y1 - 1, c)
        for y in range(y0, y1):
            put(x0, y, c)
            put(x1 - 1, y, c)

    def specks(n, c, t=0.5):
        for _ in range(n):
            x, y = rnd.randrange(16), rnd.randrange(16)
            put(x, y, mix(at(x, y), c, t))

    def tar():
        fill(ASPHALT, 5)
        for _ in range(30):  # stones in the tar
            x, y = rnd.randrange(16), rnd.randrange(16)
            put(x, y, shade(ASPHALT, rnd.choice((14, 20, -8))))

    def worn_tar():
        # patchy: slow swells of lighter and darker (they repeat every block, so they are kept faint), the
        # stones standing pale out of the worn binder, a few dark spots where it was patched
        for y in range(16):
            for x in range(16):
                swell = 6 * math.sin(math.pi * (x + 3) / 8) * math.cos(math.pi * (y + 5) / 8) \
                    + 4 * math.sin(math.pi * (x + y) / 8)
                put(x, y, shade(WORN_ASPHALT, swell + rnd.randint(-4, 4)))
        specks(22, (140, 140, 134), 0.4)
        specks(8, (62, 62, 64), 0.45)

    def crack(x, y, dx, dy, n, c=(40, 40, 42)):
        for _ in range(n):  # (a crack wanders a little across the way it runs)
            put(x, y, c)
            x += dx if dx else rnd.choice((0, 0, 1, -1))
            y += dy if dy else rnd.choice((0, 0, 1, -1))

    def paint(on, fade=0.0, rim=0.0):
        """Road paint where on(x, y). `fade`: how far it has worn (thinned so far toward the road, and a third
        as much of it gone through altogether); `rim`: how much of it is gone on the block's outermost pixels."""
        for y in range(16):
            for x in range(16):
                if on(x, y) and rnd.random() >= (rim if min(x, y, 15 - x, 15 - y) == 0 else fade / 3):
                    put(x, y, mix(shade(WHITE_PAINT, rnd.randint(-10, 4)), at(x, y), fade))

    def iron_lid():
        for y in range(16):
            for x in range(16):
                d = math.hypot(x - 7.5, y - 7.5)
                if d <= 6.6:
                    ring = d > 5.4 or (x + y) % 4 == 0 or (x - y) % 4 == 0
                    put(x, y, shade((70, 66, 62) if ring else (104, 98, 92), rnd.randint(-5, 5)))

    # -- the road (the asphalt is CityWorld: Cyberpunk's)
    if kind == "asphalt":
        tar()
    elif kind == "asphalt_stop_line":  # the whole top painted, a little worn at the block's edges
        tar()
        paint(lambda x, y: True, 0.03, 0.3)
    elif kind == "worn_asphalt":
        worn_tar()
    elif kind == "worn_asphalt_crack":  # one crack from side to side and a branch off it
        worn_tar()
        crack(0, 6, 1, 0, 16)
        crack(7, 7, 0, 1, 9)
        crack(11, 5, 0, -1, 4, (52, 52, 54))
    elif kind == "worn_asphalt_worn":  # round a pothole: paler still, cracks running out from the hole
        worn_tar()
        specks(50, (160, 158, 150), 0.45)
        for x, y, dx, dy in ((4, 4, -1, -1), (11, 4, 1, -1), (4, 11, -1, 1), (11, 11, 1, 1), (8, 3, 0, -1), (12, 8, 1, 0)):
            crack(x, y, dx, dy, 4)
    elif kind == "worn_asphalt_half_broken_line":  # half a dashed centre line (the stripe on the north edge), faded
        worn_tar()
        paint(lambda x, y: y < 4 and x < 8, 0.3, 0.5)
    elif kind == "worn_asphalt_crosswalk":  # a crossing's stripes, running north-south (along the facing), faded
        worn_tar()
        paint(lambda x, y: x % 8 in (2, 3, 4, 5), 0.3, 0.5)
    elif kind == "worn_asphalt_stop_line":
        worn_tar()
        paint(lambda x, y: True, 0.3, 0.6)
    elif kind == "worn_asphalt_manhole":
        worn_tar()
        iron_lid()
    elif kind == "asphalt_line":  # half a centre line: a quarter of the block on the north edge, solid
        tar()
        for y in range(4):
            for x in range(16):
                put(x, y, shade(WHITE_PAINT, rnd.randint(-10, 4)))
    elif kind == "asphalt_worn":  # round a pothole: the tar gone pale, cracks running out from the hole
        tar()
        specks(60, (74, 74, 72), 0.45)
        for x, y, dx, dy in ((4, 4, -1, -1), (11, 4, 1, -1), (4, 11, -1, 1), (11, 11, 1, 1), (8, 3, 0, -1), (12, 8, 1, 0)):
            for _ in range(4):  # (a crack wanders a little across the way it runs)
                put(x, y, (14, 14, 16))
                x += dx if dx else rnd.choice((0, 0, 1, -1))
                y += dy if dy else rnd.choice((0, 0, 1, -1))
    elif kind == "pothole":  # the hole's floor and sides: the stone under the road, wet in the middle
        fill((58, 52, 46), 9)
        specks(24, (96, 88, 76), 0.6)
        for x in range(6, 10):
            for y in range(6, 10):
                put(x, y, mix(at(x, y), (22, 26, 34), 0.6))
    elif kind in ("kerb", "kerb_top"):
        fill((150, 150, 146), 7)
        for x in range(16):
            put(x, 0, shade((150, 150, 146), 22))
        if kind == "kerb":
            for x in range(0, 16, 8):  # the joints between kerb stones
                for y in range(16):
                    put(x, y, (96, 96, 94))
    # -- street dressing
    elif kind == "lamp_pole":
        for y in range(16):
            for x in range(16):
                put(x, y, shade((52, 56, 64), (10, 2, -8, 0)[x % 4] + rnd.randint(-3, 3)))
    elif kind == "lamp_glow":
        for y in range(16):
            for x in range(16):
                put(x, y, (90, 96, 110) if x in (0, 15) or y in (0, 15) else (236, 244, 255))
    elif kind in ("give_way", "give_way_back"):
        # a give-way plate: a triangle point down, white with a red border; its back the bare metal. Everything
        # outside the triangle is see-through (the model is drawn cut out).
        for y in range(1, 14):
            inset = (y - 1) * 0.5
            for x in range(16):
                if 1 + inset <= x + 0.5 <= 15 - inset:
                    edge = y <= 2 or x + 0.5 - (1 + inset) < 2 or (15 - inset) - (x + 0.5) < 2
                    if kind == "give_way":
                        put(x, y, (198, 34, 34) if edge else (236, 236, 230))
                    else:
                        put(x, y, shade((124, 128, 134), rnd.randint(-5, 5)))
    # -- furniture (these are CityWorld: Cyberpunk's, scripts/furniture.py)
    elif kind == "leather":
        fill((34, 28, 26), 3)
        for y in (5, 11):
            for x in range(16):
                put(x, y, (14, 12, 12))
        for x in (5, 11):
            for y in range(16):
                put(x, y, (22, 18, 18))
        for x, y in ((2, 2), (8, 8), (13, 3), (3, 13), (13, 13)):  # buttons
            put(x, y, (120, 100, 80))
    elif kind == "chrome":
        for y in range(16):
            for x in range(16):
                v = 150 + int(70 * abs(((x + y) % 8) - 4) / 4) + rnd.randint(-4, 4)
                put(x, y, (v, v, min(255, v + 8)))
    elif kind == "black_gloss":
        fill((18, 18, 22), 2)
        for i in range(16):  # one faint streak of reflection
            put(i, max(0, 15 - i - 1), (27, 28, 34))
        frame((8, 8, 10))
    elif kind == "desk_top":  # a laminate top: a pale wood print, a dark edging strip
        for y in range(16):
            for x in range(16):
                put(x, y, shade((176, 150, 112), (4 if (x + (y // 5) * 3) % 7 == 0 else 0) + rnd.randint(-3, 3)))
        frame((92, 78, 60))
    elif kind == "beige":  # a machine's plastic case, yellowed
        fill((192, 182, 150), 4)
        frame((142, 132, 104))
        for y in (12, 13):
            for x in range(3, 13, 2):
                put(x, y, (120, 112, 90))
    elif kind == "crt_screen":  # green text on black, behind a thick bezel
        fill((192, 182, 150), 3)
        for y in range(2, 14):
            for x in range(2, 14):
                put(x, y, (6, 18, 10))
        for y in range(3, 13, 2):
            n = rnd.randint(3, 9)
            for x in range(3, 3 + n):
                if rnd.random() < 0.8:
                    put(x, y, (70, 255, 120))
        put(7, 11, (200, 255, 210))
    elif kind == "keyboard":
        fill((44, 44, 48), 3)
        for y in range(1, 15, 2):
            for x in range(1, 15, 2):
                put(x, y, (96, 98, 104))
    elif kind == "screen_tv":  # what is on: a sunset over a skyline
        for y in range(16):
            for x in range(16):
                put(x, y, mix((250, 150, 90), (60, 40, 110), y / 15))
        for dx in range(-3, 4):
            for dy in range(-3, 4):
                if dx * dx + dy * dy <= 9:
                    put(8 + dx, 6 + dy, (255, 226, 130))
        for x, h in ((0, 5), (2, 7), (4, 4), (6, 6), (9, 5), (11, 8), (13, 5), (15, 6)):
            for dy in range(h):
                put(x, 15 - dy, (16, 12, 30))
                put(x + 1, 15 - dy, (16, 12, 30))
    # -- new for the kit
    elif kind == "sofa_fabric":  # a woven cloth; a cushion's seams are SOFA_CUSHIONS', on every side of it or on none
        fill((86, 104, 122), 5)
        for y in range(16):
            for x in range(16):
                if (x + y) % 2:
                    put(x, y, shade(at(x, y), -7))
    elif kind == "porcelain":
        fill((236, 238, 240), 2)
        frame((206, 210, 216))
    elif kind == "toilet_top":  # the bowl from above: the rim, and the water in it
        fill((236, 238, 240), 2)
        for y in range(16):
            for x in range(16):
                d = ((x - 7.5) / 2.6) ** 2 + ((y - 6.5) / 3.4) ** 2
                if d <= 1:
                    put(x, y, mix((120, 170, 200), (70, 120, 160), d))
                elif d <= 1.5:
                    put(x, y, (198, 204, 212))
    elif kind == "atm_side":
        fill((84, 92, 104), 4)
        frame((54, 60, 70))
    elif kind == "atm_front":
        # the same left and right, so it reads the same whichever way a face lays it: a lit band along the top,
        # the dark the screen sits in, the card slot, the cash drawer at the bottom. No name and no mark on it.
        fill((84, 92, 104), 4)
        frame((54, 60, 70))
        for x in range(2, 14):
            put(x, 1, (70, 190, 120))
        for y in range(2, 8):
            for x in range(3, 13):
                put(x, y, (12, 14, 20))
        for x in range(6, 10):
            put(x, 9, (16, 16, 20))
        for x in range(3, 13):
            put(x, 13, (16, 16, 20))
            put(x, 14, (150, 156, 166))
    elif kind == "atm_screen":  # the lit screen: a heading's bar, lines of figures, a green one for the balance
        for y in range(16):
            for x in range(16):
                put(x, y, mix((20, 60, 130), (10, 30, 80), y / 15))
        for x in range(1, 15):
            put(x, 1, (220, 232, 255))
            put(x, 2, (220, 232, 255))
        for y, n, c in ((5, 9, (200, 214, 240)), (8, 6, (200, 214, 240)), (11, 11, (110, 240, 150))):
            for x in range(2, 2 + n):
                put(x, y, c)
    elif kind == "atm_keys":
        fill((40, 42, 48), 3)
        for y in range(1, 15, 3):
            for x in range(1, 15, 3):
                put(x, y, (150, 154, 160))
                put(x + 1, y, (150, 154, 160))
                put(x, y + 1, (120, 124, 130))
                put(x + 1, y + 1, (120, 124, 130))
    # -- letter boxes, a house's mailbox, a picket fence (2026-12-28). No name, figure or mark of any post on them.
    elif kind == "mailbox_bank_case":  # the cabinet the doors are set in: dark steel
        fill((92, 98, 108), 4)
        frame((62, 66, 74))
    elif kind == "mailbox_bank_doors":
        # eight doors, two across and four up, each a letter wide: brushed metal, lit along its top edge and dark
        # along its bottom, a slot under the top edge, a brass plate for a number and a lock beside it
        for row in range(4):
            for col in range(2):
                x0, y0 = col * 8, row * 4
                for y in range(4):
                    for x in range(8):
                        c = {0: (216, 220, 226), 3: (146, 150, 158)}.get(y, (188, 192, 198))
                        put(x0 + x, y0 + y, shade(c, (-34 if x in (0, 7) else 0) + rnd.randint(-3, 3)))
                for x in range(2, 6):
                    put(x0 + x, y0 + 1, (24, 26, 30))
                for x in (2, 3):
                    put(x0 + x, y0 + 2, (206, 176, 96))
                put(x0 + 5, y0 + 2, (58, 60, 66))
    elif kind in ("mailbox_body", "white_mailbox_body", "mailbox_door", "white_mailbox_door"):
        # a house's mailbox: pressed steel, galvanised or painted white, a seam every few pixels along it; its
        # door (and its back) the same a shade darker, inside a rim
        base = (236, 236, 230) if kind.startswith("white") else (158, 164, 172)
        if kind.endswith("door"):
            fill(shade(base, -22), 3)
            for y in range(16):
                for x in (5, 10):
                    put(x, y, shade(base, -52))
        else:
            for y in range(16):
                for x in range(16):
                    put(x, y, shade(base, (-16 if x % 5 == 2 else 0) + rnd.randint(-3, 3)))
    elif kind == "mailbox_flag":  # the flag a postman puts up: red
        fill((198, 40, 36), 5)
    elif kind == "mailbox_post":  # a sawn post, weathered
        for y in range(16):
            for x in range(16):
                put(x, y, shade((122, 94, 64), (-14 if x % 4 == 1 else 0) + rnd.randint(-6, 6)))
    elif kind in ("white_paint", "white_paint_rail"):
        # painted boards: off-white, the grain showing faintly down them; a fence's rails the same in the shade
        # of its pickets, so that they read as behind them
        base = (240, 240, 234) if kind == "white_paint" else (214, 216, 212)
        for y in range(16):
            for x in range(16):
                put(x, y, shade(base, (-7 if x % 5 == 3 else 0) + rnd.randint(-3, 3)))
    # -- a stairwell's stairs (2026-12-28): concrete, terrazzo, a carpet runner on dark wood. Five pictures a
    # finish. A tread's is laid with the climb from left to right (the stair's model climbs east), so its nosing
    # is the column at the low edge of each of the two steps (x 0 and x 8) and a runner lies along its middle rows;
    # a riser's is seen from the foot of the stair, so the runner is its middle columns.
    elif kind.split("_", 1)[0] in ("concrete", "terrazzo", "carpeted") \
            and kind.split("_", 1)[-1] in ("tread", "riser", "side", "landing", "handrail"):
        finish, what = kind.split("_", 1)
        runner = range(4, 12)
        if finish == "concrete":
            if what == "handrail":  # a steel rail painted dark
                for y in range(16):
                    for x in range(16):
                        put(x, y, shade((42, 46, 54), (12 if x % 2 == 0 else 0) + rnd.randint(-3, 3)))
            else:  # smooth and pale, the risers and the sides a shade darker, a dark strip let into each nosing
                fill({"tread": (182, 182, 178), "landing": (182, 182, 178)}.get(what, (164, 164, 160)), 3)
                specks(12, (146, 146, 142), 0.45)
                if what == "tread":
                    for y in range(16):
                        for x in (0, 1, 8, 9):
                            put(x, y, shade((66, 68, 72), (10 if y % 2 else 0) + rnd.randint(-3, 3)))
        elif finish == "terrazzo":
            if what == "handrail":  # brass
                for y in range(16):
                    for x in range(16):
                        put(x, y, shade((204, 168, 84), (22 if x % 2 == 0 else -8) + rnd.randint(-4, 4)))
            else:  # pale stone full of chips of other stones, ground flat; a brass strip in each nosing
                fill((226, 222, 212) if what in ("tread", "landing") else (208, 204, 194), 3)
                for chip, n in (((176, 166, 152), 26), ((196, 132, 112), 12), ((124, 132, 142), 12), ((244, 242, 236), 16)):
                    specks(n, chip, 0.75)
                if what == "tread":
                    for y in range(16):
                        for x in (0, 8):
                            put(x, y, shade((198, 162, 82), rnd.randint(-8, 8)))
        else:
            wood, pile, edge = (74, 50, 34), (134, 30, 40), (186, 152, 80)

            def boards():  # dark boards, the grain along them
                for y in range(16):
                    for x in range(16):
                        put(x, y, shade(wood, (-10 if (x * 3 + y) % 7 == 0 else 0) + rnd.randint(-4, 4)))

            def carpet(x, y, border):  # a woven pile, a gold line along each edge of a runner
                put(x, y, shade(edge, rnd.randint(-6, 6)) if border else shade(pile, (-12 if (x + y) % 2 else 0) + rnd.randint(-4, 4)))
            if what == "handrail":
                for y in range(16):
                    for x in range(16):
                        put(x, y, shade((124, 86, 54), (14 if x % 2 == 0 else -6) + rnd.randint(-4, 4)))
            elif what == "side":
                boards()
            elif what == "landing":  # a landing is carpeted from wall to wall
                for y in range(16):
                    for x in range(16):
                        carpet(x, y, False)
                        if x % 4 == 1 and y % 4 == 1:
                            put(x, y, shade(edge, -30))
            else:
                boards()
                for a in runner:
                    for b in range(16):
                        x, y = (b, a) if what == "tread" else (a, b)
                        carpet(x, y, a in (runner[0], runner[-1]))
                if what == "tread":  # the nosing: a lighter edge to the board, a fold in the carpet
                    for y in range(16):
                        for x in (0, 8):
                            put(x, y, shade(at(x, y), -26) if y in runner else shade(wood, 30))
    elif kind == "van_icon":  # the van in the hand: seen from its side, its nose to the left
        body, glass, tyre = (222, 224, 226), (120, 160, 180), (24, 24, 26)
        for x in range(1, 15):
            for y in range(9 if x < 4 else 3, 12):
                put(x, y, shade(body, -34 if y == 11 else -16 if y == 8 or x == 7 else 0))
        for x, y in ((3, 8), (3, 7), (4, 6), (4, 5), (4, 4)):  # (the windscreen's slope)
            put(x, y, glass)
        put(4, 3, (0, 0, 0, 0))
        for x in (5, 6):
            for y in range(5, 8):
                put(x, y, glass)
        put(1, 9, (250, 240, 170))
        put(14, 9, (170, 20, 20))
        for cx in (4, 11):
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1)):
                put(cx + dx, 12 + dy, tyre)
            put(cx, 12, (150, 152, 156))
    elif kind == "car_icon":  # the car in the hand: seen from its side, its nose to the left
        body, glass, tyre = (196, 40, 36), (150, 200, 220), (24, 24, 26)
        for x in range(1, 15):
            for y in range(8, 12):
                put(x, y, shade(body, -18 if y == 11 else 0))
        for x in range(5, 12):
            for y in range(5, 8):
                put(x, y, body if y == 5 or x in (5, 8, 11) else glass)
        put(1, 9, (250, 240, 170))
        put(14, 9, (170, 20, 20))
        for cx in (4, 11):
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1)):
                put(cx + dx, 12 + dy, tyre)
            put(cx, 12, (150, 152, 156))
    else:
        raise SystemExit(f"gen_kit: no picture is drawn for '{kind}'")
    return img


def block_texture(kind):
    """Draws a block picture (once) and answers its id for a model."""
    path = os.path.join(ASSETS, "textures/block", kind + ".png")
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        texture(kind).save(path)
    return f"{MODID}:block/{kind}"


# ---- models ----------------------------------------------------------------------------------------------------

def across(f, lo, hi):
    """How wide and how high the face `f` of a box is, as its picture lies on it."""
    d = [hi[i] - lo[i] for i in range(3)]
    return (d[0], d[2]) if f in ("up", "down") else (d[0], d[1]) if f in ("north", "south") else (d[2], d[1])


def middle_of(size, about=(8, 8)):
    """The part of a picture a face shows at the picture's own scale, about the point `about` of it: never the whole of it
    squeezed on to the face, which on the front of a cushion two pixels high is eight rows crushed into one (owner,
    2026-12-29, of the sofa: "squished textures - and alignment off?  theres a line one side and not the other")."""
    if about == QUILT and min(size) < 4:  # (a cushion's edge: beside the button in the middle of it, on plain leather)
        about = (about[0], 10) if size[0] > size[1] else (10, about[1])
    lo = [min(max(a - n / 2, 0), 16 - n) for a, n in zip(about, size)]
    return [lo[0], lo[1], lo[0] + size[0], lo[1] + size[1]]


def box(b, tex, faces=S6, about=None, **named):
    """An element with one texture on every face (or on `faces`), and others by face name: up="#top".
    `about`: every face shows the middle of the picture, that point of it (a quilt's seams then lie alike on both sides),
    else the part that lies where the face lies in the cell."""
    out = {f: dict({"texture": tex}, **({"uv": middle_of(across(f, b[:3], b[3:]), about)} if about else {})) for f in faces}
    for f, t in named.items():
        out[f] = {"texture": t}
    return {"from": list(b[:3]), "to": list(b[3:]), "faces": out}


def screen(b, tex, uv=(0, 0, 16, 16)):
    """A lit picture on the north face of a thin plate: full-bright, whatever the room's light."""
    return {"from": list(b[:3]), "to": list(b[3:]), "light_emission": 15, "shade": False,
            "faces": {"north": {"texture": tex, "uv": list(uv)}}}


def model(name, kinds, elements, layer=None):
    """A block model of boxes: `kinds` are the pictures it uses (the first is its breaking particle)."""
    m = {"parent": "minecraft:block/block",
         "textures": dict({k: block_texture(k) for k in kinds}, particle=block_texture(kinds[0])),
         "elements": elements}
    if layer:
        m["render_type"] = layer
    write(os.path.join(ASSETS, "models/block", name + ".json"), m)


# where the seams of the quilted leather's picture lie alike on both sides (they are its columns and rows 5 and 11), and
# of the two Cyberpunk drew (one seam, down its middle)
QUILT, CYBER_QUILT = (8.5, 8.5), (7.5, 8)


def piece_models():
    """The models of the pieces with a front, each drawn facing north: its front toward -z. That is CityWorld's
    own meaning for a piece's facing, so none needs a facingOffset in the furniture data map."""
    # the kerb: a lip on the north side of its cell, half a block high (CityWorld: Cyberpunk's sidewalk_step)
    # and round a corner, as a stair turns (block/KerbBlock): an inner corner has a second lip along the side
    # counter-clockwise ("left": west, for this north-facing model) or clockwise of the facing; an outer corner is
    # only a post in the corner between the facing and that side
    lip = lambda b: box(b, "#kerb", up="#kerb_top", down="#kerb_top")
    for shape, boxes in (("", [(0, 0, 0, 16, 8, 5)]),
                         ("_inner_left", [(0, 0, 0, 16, 8, 5), (0, 0, 5, 5, 8, 16)]),
                         ("_inner_right", [(0, 0, 0, 16, 8, 5), (11, 0, 5, 16, 8, 16)]),
                         ("_outer_left", [(0, 0, 0, 5, 8, 5)]),
                         ("_outer_right", [(11, 0, 0, 16, 8, 5)])):
        model("kerb" + shape, ["kerb", "kerb_top"], [lip(b) for b in boxes])
    # the office chair (Cyberpunk's): a star foot, a gas strut, a seat, a back on a bracket, two arms
    model("office_chair", ["leather", "chrome", "black_gloss"],
          [box((3, 0, 7.5, 13, 1, 8.5), "#black_gloss"), box((7.5, 0, 3, 8.5, 1, 13), "#black_gloss"),
           box((7.25, 1, 7.25, 8.75, 7, 8.75), "#chrome"), box((3.5, 7, 3.5, 12.5, 9, 12.5), "#leather", about=QUILT),
           box((4, 9.5, 11.5, 12, 19, 13), "#leather", about=QUILT), box((7.5, 9, 12.2, 8.5, 10, 13.2), "#chrome"),
           box((2.5, 9, 5, 3.5, 12, 11), "#black_gloss"), box((12.5, 9, 5, 13.5, 12, 11), "#black_gloss")])
    # (its top's edges show two rows of the picture's middle, wood with the dark strip at the corners: at its own scale)
    desk_top = box((0, 14, 0, 16, 16, 16), "#desk_top")
    for f in ("north", "south", "west", "east"):
        desk_top["faces"][f]["uv"] = [0, 7, 16, 9]
    # the desk (new): a top a whole block high, so what CityWorld stands on it stands on it; two panel legs and
    # a modesty panel at the far side from whoever sits at it
    model("desk", ["desk_top", "black_gloss"],
          [desk_top, box((0, 0, 1, 1, 14, 15), "#black_gloss"),
           box((15, 0, 1, 16, 14, 15), "#black_gloss"), box((1, 5, 13, 15, 14, 14), "#black_gloss")])
    # the desktop computer (Cyberpunk's): a case lying flat, a tube monitor on it, a keyboard in front
    model("pc", ["beige", "crt_screen", "keyboard"],
          [box((2, 0, 6, 14, 3, 14), "#beige"), box((4, 3, 7, 12, 10, 13.5), "#beige"),
           screen((4.5, 3.5, 6.9, 11.5, 9.5, 7), "#crt_screen", (1, 1, 15, 15)),
           box((3, 0, 1.5, 13, 0.7, 4.5), "#beige", up="#keyboard")])
    # the sofa (Cyberpunk's straight piece, in cloth): feet, a base, a seat cushion, a back
    # and turning a corner, as Cyberpunk's do (scripts/cyber/furniture.py): "left" is the side the front turns to
    # clockwise (east, for this north-facing model). An inner corner has a second back along that side; an outer
    # corner no back but a post at the far one.
    # (the corner shapes are sofa_parts' below: where each box lies so that two runs meet)
    for shape in ("", "_inner_left", "_inner_right", "_outer_left", "_outer_right"):
        parts = sofa_parts(shape, "#sofa_fabric", "#chrome", feet=True, high=14)
        seams = sewn(parts)
        model("sofa" + shape, ["sofa_fabric", "chrome"] + (["sofa_cushions"] if seams else []), parts)
    # the television: a flat screen on a foot
    model("tv", ["black_gloss", "screen_tv"],
          [box((5, 0, 6.5, 11, 0.6, 10.5), "#black_gloss"), box((7.2, 0.6, 8, 8.8, 2.5, 9), "#black_gloss"),
           box((0.5, 2.5, 8, 15.5, 12.5, 9), "#black_gloss"),
           screen((1, 3, 7.9, 15, 12, 8), "#screen_tv", (0, 2, 16, 14))])
    # the toilet: a pedestal, the bowl (its top the rim and the water), the cistern behind, the lid up against it
    model("toilet", ["porcelain", "toilet_top", "chrome"],
          [box((5.5, 0, 5, 10.5, 5, 11), "#porcelain"), box((4, 5, 2.5, 12, 8, 11.5), "#porcelain", up="#toilet_top"),
           box((3.5, 5, 11.5, 12.5, 15, 15), "#porcelain"), box((4.5, 8, 10.5, 11.5, 15, 11.5), "#porcelain"),
           box((7, 15, 12.5, 9, 15.4, 13.5), "#chrome")])
    # the cash machine: a cabinet against the wall behind it, a lit screen, a shelf of keys under the screen
    model("atm", ["atm_side", "atm_front", "atm_screen", "atm_keys"],
          [box((1, 0, 5, 15, 16, 16), "#atm_side", north="#atm_front"),
           screen((4, 9, 4.9, 12, 14, 5), "#atm_screen"),
           box((3, 5.5, 3, 13, 6.5, 5), "#atm_side", up="#atm_keys")])
    # the letter boxes: a cabinet against the wall behind it, as wide and as high as its cell (so the next one and
    # the one above carry the bank on), and eight doors standing a little proud of it, two across and four up.
    # Each door shows its own part of one picture, which the face lays by where the door is.
    doors = [box((x + 0.25, y + 0.25, 10, x + 7.75, y + 3.75, 10.5), "#mailbox_bank_case", north="#mailbox_bank_doors")
             for y in (0, 4, 8, 12) for x in (0, 8)]
    model("mailbox_bank", ["mailbox_bank_case", "mailbox_bank_doors"],
          [box((0, 0, 10.5, 16, 16, 16), "#mailbox_bank_case")] + doors)


# ---- a sofa's shapes ---------------------------------------------------------------------------------------------
# Owner, 2026-12-28, of two rows of Black Leather Sofa meeting: "couched dont quite connect on the corners".
#
# A sofa is drawn facing north (its front toward -z) and sits 2 in from its cell's front edge and 1 in from the
# back: base z 2..15, back z 12..15, seat cushion z 2..12. The run that meets it at a corner is the same piece
# turned a quarter, so ITS base lies 2 and 1 in from the sides of its cell, and the corner piece as first drawn
# (the straight piece's base with a back moved) met it nowhere: floor showed along the joint, and the two backs
# stood a pixel out of line.
#
# Which neighbour is where is block/SofaBlock.shapeOf's, and "left" is the side the front turns to clockwise
# (east, for this model). Each corner is drawn for the L it is the elbow of:
#
#   inner_left   the sofa AHEAD (north) faces west, its back on its east side: base x 2..15, back x 12..15, seat
#                x 2..12, all the length of its cell. The corner's own run goes on to the WEST. (This is the L
#                CityWorld lays: Furniture, a run along a wall and one more down the next wall.) So the corner's
#                base and seat are carried forward to the cell's front edge over the arm's width, its side back
#                lies on the arm's back and runs to that edge too, and its east end is cut back a pixel to the
#                arm's back plane: the two backs are one L with one outer corner.
#   outer_left   the sofa BEHIND (south) faces east, its back on its west side: base x 1..14, back x 1..4, seat
#                x 4..14. The corner's own run goes on to the WEST (the two run round the outside of something,
#                their backs to it). So the base is carried back to the cell's back edge over the arm's width,
#                the post is the end of this run's back turning into the arm's, the seat runs back to the arm's,
#                and the east end is cut back two pixels to the arm's front plane.
#   the right-hand ones are these in a mirror.
#
# A corner stood the other way about (its own run going on to the EAST) is no L anyone builds, and there the cut
# end leaves a gap of one or two pixels: the model cannot know, a state says only facing and shape.
# The boxes are (x0, z0, x1, z1[, "small"]); a small one is a strip joining two runs and takes its picture cut to
# its faces, never a whole quilted picture squeezed on to it.
SOFA_SHAPES = {
    "": dict(base=[(0, 2, 16, 15)], back=[(0, 12, 16, 15)], seat=[(0.5, 2, 15.5, 12)],
             feet=[(1, 3), (14, 3), (1, 13), (14, 13)]),
    "_inner_left": dict(base=[(0, 2, 15, 15), (2, 0, 15, 2, "small")],
                        back=[(0, 12, 15, 15), (12, 0, 15, 12)],
                        seat=[(2, 0.5, 12, 12), (0.5, 2, 2, 12, "small")],
                        feet=[(1, 3), (13, 3), (1, 13), (13, 13)]),
    "_outer_left": dict(base=[(0, 2, 14, 15), (1, 15, 14, 16, "small")],
                        back=[(0, 12, 4, 15), (1, 15, 4, 16, "small")],
                        seat=[(0.5, 2, 14, 12), (4, 12, 14, 15.5, "small")],
                        feet=[(1, 3), (12, 3), (1, 13), (12, 13)]),
}
for _hand in ("inner", "outer"):  # (the right hand: the left in a mirror, x for 16 - x)
    SOFA_SHAPES[f"_{_hand}_right"] = {
        part: [(16 - b[2], b[1], 16 - b[0], b[3]) + tuple(b[4:]) if len(b) > 2 else (15 - b[0], b[1]) for b in boxes]
        for part, boxes in SOFA_SHAPES[f"_{_hand}_left"].items()}


def sofa_parts(shape, cloth, under, feet, high, about=None, about_base=None):
    """The boxes of a sofa's model in one of its shapes ("" straight, "_inner_left", ...). `under` is the picture
    of what it stands on: four feet, or with `feet` false a plinth the shape of its base. `high`: the top of
    its back. `about`: the point of a quilted picture that is the middle of every cushion; `about_base`: of the base."""
    lay = SOFA_SHAPES[shape]
    def part(b, y0, y1, middle):
        e = box((b[0], y0, b[1], b[2], y1, b[3]), cloth, about=middle if len(b) == 4 else None)
        if len(b) == 4 and y0 == 6:
            e["cushion"] = True  # (sewn() and quilted ones read it and take it out)
        return e
    parts = ([box((x, 0, z, x + 1, 2, z + 1), under) for x, z in lay["feet"]] if feet
             else [box((b[0], 0, b[1], b[2], 2, b[3]), under) for b in lay["base"]])
    parts += [part(b, 2, 6, about_base) for b in lay["base"]]
    parts += [part(b, 6, 8, about) for b in lay["seat"]]
    parts += [part(b, 6, high, about) for b in lay["back"]]
    return parts


# The cloth sofa's cushions, each face of each with a seam all round it: one picture of 64 by 64 with a place for every
# size of face the five shapes have (a face two or three pixels high is plain: the seam of the face over it is its edge).
SEAM, SHEET = (66, 82, 99), 64
SOFA_CUSHIONS = {}  # (wide, high) in whole pixels: (its place in the picture)


def cushion_sizes():
    """Every size of cushion face, and where in the picture it lies: rows, the highest first."""
    if not SOFA_CUSHIONS:
        sizes = set()
        for shape in SOFA_SHAPES:
            for e in sofa_parts(shape, "", "", True, 14):
                if e.get("cushion"):
                    sizes |= {tuple(math.ceil(n) for n in across(f, e["from"], e["to"])) for f in e["faces"]}
        x = y = row = 0
        for w, h in sorted((s for s in sizes if min(s) > 3), key=lambda s: (-s[1], -s[0])):
            if x + w > SHEET:
                x, y, row = 0, y + row, 0
            SOFA_CUSHIONS[w, h] = (x, y)
            x, row = x + w, max(row, h)
        assert y + row <= SHEET, "the cushions do not fit their picture"
        cloth = Image.open(os.path.join(ASSETS, "textures/block/sofa_fabric.png")).convert("RGB") if block_texture("sofa_fabric") else None

        def draw(put, rnd):
            for (w, h), (x0, y0) in SOFA_CUSHIONS.items():
                for i in range(w):
                    for j in range(h):
                        put(x0 + i, y0 + j, SEAM if i in (0, w - 1) or j in (0, h - 1) else cloth.getpixel((i % 16, j % 16)))
        picture("sofa_cushions", draw, (SHEET, SHEET))
    return SOFA_CUSHIONS


def sewn(parts):
    """Gives every face of the cushions among these boxes its place in the picture of cushions; whether there was one."""
    places, any_ = cushion_sizes(), False
    for e in parts:
        if not e.pop("cushion", False):
            continue
        for f, spec in e["faces"].items():
            size = tuple(math.ceil(n) for n in across(f, e["from"], e["to"]))
            if size in places:
                x, y = places[size]
                spec.update(texture="#sofa_cushions", uv=[n * 16 / SHEET for n in (x, y, x + size[0], y + size[1])])
                any_ = True
            else:
                spec["uv"] = middle_of(across(f, e["from"], e["to"]))
    return any_


# The three sofas from Cyberpunk: its generator (scripts/cyber/furniture.py, kept byte for byte) draws their
# corner pieces as the kit's were first drawn, and squeezes the whole of the leather's picture on to every face of a
# cushion, so the kit lays its own shapes over them once they are brought in. id: what it stands on, feet or a
# plinth, the back's top, quilted cushions.
CYBER_SOFAS = {"worn_sofa": ("#crate_dark", False, 15, False), "leather_sofa": ("#chrome", True, 14, True),
               "black_leather_sofa": ("#chrome", True, 14, True)}


def sofa_corners():
    """Lays the kit's shapes over the three sofas brought from Cyberpunk (so this runs after
    from_cyberpunk). Each keeps its own pictures: the model's header is read from the piece as it was brought."""
    folder = os.path.join(ASSETS, "models/block")
    for bid, (under, feet, high, quilt) in CYBER_SOFAS.items():
        straight = json.load(open(os.path.join(folder, bid + ".json"), encoding="utf-8"))
        cloth = straight["elements"][-1]["faces"]["north"]["texture"]  # (its back: the cloth)
        middle = CYBER_QUILT if quilt else None
        parts = lambda shape: [{k: v for k, v in e.items() if k != "cushion"}
                               for e in sofa_parts(shape, cloth, under, feet, high, middle, middle)]
        if [(e["from"], e["to"]) for e in straight["elements"]] != [(e["from"], e["to"]) for e in parts("")]:
            # (the straight piece is the measure the corners are cut to: if Cyberpunk's has moved, say so)
            raise SystemExit(f"gen_kit: {bid}'s straight model is not the one the kit's corner shapes are cut to")
        for shape in SOFA_SHAPES:
            write(os.path.join(folder, bid + shape + ".json"), dict(straight, elements=parts(shape)))
    # its black office chair has the same squeezed leather on its seat and back
    path = os.path.join(folder, "black_office_chair.json")
    chair, faces = json.load(open(path, encoding="utf-8")), 0
    for e in chair["elements"]:
        for f, spec in e["faces"].items():
            if spec.get("uv") == [0, 0, 16, 16]:
                spec["uv"], faces = middle_of(across(f, e["from"], e["to"]), CYBER_QUILT), faces + 1
    if faces != 12:
        raise SystemExit(f"gen_kit: the black office chair has {faces} squeezed faces, not the 12 this was written for")
    write(path, chair)


def sofa_state(bid):
    """A sofa's states: a model for each way it turns a corner, turned to its facing."""
    variants = {}
    for facing, rot in FACINGS:
        for shape in ("straight", "inner_left", "inner_right", "outer_left", "outer_right"):
            v = {"model": f"{MODID}:block/{bid}" + ("" if shape == "straight" else "_" + shape)}
            if rot:
                v["y"] = rot
            variants[f"facing={facing},shape={shape}"] = v
    write(os.path.join(ASSETS, "blockstates", bid + ".json"), {"variants": variants})


def piece_state(bid):
    variants = {}
    for facing, rot in FACINGS:
        v = {"model": f"{MODID}:block/{bid}"}
        if rot:
            v["y"] = rot
        variants[f"facing={facing}"] = v
    write(os.path.join(ASSETS, "blockstates", bid + ".json"), {"variants": variants})


def road():
    """The road: the asphalt, half a centre line with a facing, and the asphalt with a pothole in it."""
    t = block_texture
    write(os.path.join(ASSETS, "models/block/asphalt.json"),
          {"parent": "minecraft:block/cube_all", "textures": {"all": t("asphalt")}})
    write(os.path.join(ASSETS, "blockstates/asphalt.json"), {"variants": {"": {"model": f"{MODID}:block/asphalt"}}})
    # the stripe lies on the edge the facing names; two facing each other make the line down a road's middle
    write(os.path.join(ASSETS, "models/block/asphalt_line.json"),
          {"parent": "minecraft:block/cube_bottom_top",
           "textures": {"top": t("asphalt_line"), "bottom": t("asphalt"), "side": t("asphalt")}})
    piece_state("asphalt_line")
    # The pothole: the block's top two pixels are a ring of worn tar round a hole eight across, the stone under
    # the road showing at its bottom. Only how it is drawn: the block is a whole block to walk and drive on.
    side = lambda f: {"texture": "#side", "cullface": f}
    lip = lambda f: {"texture": "#side", "uv": [0, 0, 16, 2], "cullface": f}
    top = {"texture": "#top", "cullface": "up"}
    hole = {"texture": "#hole"}
    for bid, surface in (("asphalt_pothole", "asphalt"), ("worn_asphalt_pothole", "worn_asphalt")):
        write(os.path.join(ASSETS, "models/block", bid + ".json"), {
            "parent": "minecraft:block/block",
            "textures": {"side": t(surface), "top": t(surface + "_worn"), "hole": t("pothole"), "particle": t(surface)},
            "elements": [
                {"from": [0, 0, 0], "to": [16, 14, 16],
                 "faces": {"down": side("down"), "north": side("north"), "south": side("south"), "west": side("west"),
                           "east": side("east"), "up": hole}},
                {"from": [0, 14, 0], "to": [16, 16, 4],
                 "faces": {"up": top, "north": lip("north"), "west": lip("west"), "east": lip("east"), "south": hole}},
                {"from": [0, 14, 12], "to": [16, 16, 16],
                 "faces": {"up": top, "south": lip("south"), "west": lip("west"), "east": lip("east"), "north": hole}},
                {"from": [0, 14, 4], "to": [4, 16, 12], "faces": {"up": top, "west": lip("west"), "east": hole}},
                {"from": [12, 14, 4], "to": [16, 16, 12], "faces": {"up": top, "east": lip("east"), "west": hole}},
            ]})
        write(os.path.join(ASSETS, "blockstates", bid + ".json"), {"variants": {"": {"model": f"{MODID}:block/{bid}"}}})
    # The worn road (an industrial district's): the surface; the same with a crack or a manhole's lid on top; its
    # markings in faded paint, each the surface with the marking on top: half a dashed centre line and a
    # crossing's stripes, which have a facing as the asphalt's have (the stripe on the edge the facing names; the
    # stripes along it), and a stop line, which has none. And the asphalt's own stop line.
    write(os.path.join(ASSETS, "models/block/worn_asphalt.json"),
          {"parent": "minecraft:block/cube_all", "textures": {"all": t("worn_asphalt")}})
    write(os.path.join(ASSETS, "blockstates/worn_asphalt.json"), {"variants": {"": {"model": f"{MODID}:block/worn_asphalt"}}})
    for bid, surface, turns in (("asphalt_stop_line", "asphalt", False), ("worn_asphalt_stop_line", "worn_asphalt", False),
                                ("worn_asphalt_crack", "worn_asphalt", False), ("worn_asphalt_manhole", "worn_asphalt", False),
                                ("worn_asphalt_half_broken_line", "worn_asphalt", True),
                                ("worn_asphalt_crosswalk", "worn_asphalt", True)):
        write(os.path.join(ASSETS, "models/block", bid + ".json"),
              {"parent": "minecraft:block/cube_bottom_top",
               "textures": {"top": t(bid), "bottom": t(surface), "side": t(surface)}})
        if turns:
            piece_state(bid)
        else:
            write(os.path.join(ASSETS, "blockstates", bid + ".json"), {"variants": {"": {"model": f"{MODID}:block/{bid}"}}})
    # its slab: a drive across a slab pavement is laid in it (CityWorld finds <surface>_slab by name)
    bid, full = "worn_asphalt_slab", t("worn_asphalt")
    for name, parent in ((bid, "slab"), (bid + "_top", "slab_top")):
        write(os.path.join(ASSETS, "models/block", name + ".json"),
              {"parent": "minecraft:block/" + parent, "textures": {"bottom": full, "top": full, "side": full}})
    write(os.path.join(ASSETS, "blockstates", bid + ".json"), {"variants": {
        "type=bottom": {"model": f"{MODID}:block/{bid}"}, "type=top": {"model": f"{MODID}:block/{bid}_top"},
        "type=double": {"model": f"{MODID}:block/worn_asphalt"}}})


def street_light():
    """The street light (Cyberpunk's): one block, three shapes by where it is in its stack (LampPostBlock)."""
    bid = "street_light"

    def part(b, tex="#lamp_pole", emit=False, faces=S6):
        e = box(b, tex, faces=faces)
        if emit:
            e["light_emission"] = 15
            e["shade"] = False
        return e

    parts = {
        "base": [part((4, 0, 4, 12, 3, 12)), part((6, 3, 6, 10, 16, 10))],
        "pole": [part((6, 0, 6, 10, 16, 10))],
        # the head: the pole carries up into a flat cap whose underside is the light
        "head": [part((6, 0, 6, 10, 10, 10)), part((2, 10, 2, 14, 13, 14)),
                 part((3, 9.9, 3, 13, 10, 13), "#lamp_glow", True, ("down",))],
    }
    for name, elements in parts.items():
        model(f"{bid}_{name}", ["lamp_pole", "lamp_glow"], elements)
    write(os.path.join(ASSETS, "blockstates", bid + ".json"),
          {"variants": {f"part={name}": {"model": f"{MODID}:block/{bid}_{name}"} for name in parts}})


def road_sign():
    """The road sign: a post two blocks high, a give-way plate on its upper half, its picture toward -z."""
    bid = "road_sign"
    model(bid + "_lower", ["lamp_pole"], [box((7, 0, 7, 9, 16, 9), "#lamp_pole")])
    plate = {"from": [1, 1, 6.5], "to": [15, 14, 7],
             "faces": {"north": {"texture": "#give_way", "uv": [1, 1, 15, 14]},
                       "south": {"texture": "#give_way_back", "uv": [1, 1, 15, 14]}}}
    model(bid + "_upper", ["lamp_pole", "give_way", "give_way_back"], [box((7, 0, 7, 9, 13, 9), "#lamp_pole"), plate],
          layer="minecraft:cutout")
    variants = {}
    for facing, rot in FACINGS:
        for half in ("lower", "upper"):
            v = {"model": f"{MODID}:block/{bid}_{half}"}
            if rot:
                v["y"] = rot
            variants[f"facing={facing},half={half}"] = v
    write(os.path.join(ASSETS, "blockstates", bid + ".json"), {"variants": variants})


# what a block is in the hand, where that is not the model of its own name
ITEM_MODEL = {"street_light": "street_light_head", "road_sign": "road_sign_upper"}


def items_loot_lang(lang):
    for b in BLOCKS:
        bid = b["id"]
        write(os.path.join(ASSETS, "items", bid + ".json"),
              {"model": {"type": "minecraft:model", "model": f"{MODID}:block/{ITEM_MODEL.get(bid, bid)}"}})
        pool = {"rolls": 1, "entries": [{"type": "minecraft:item", "name": f"{MODID}:{bid}"}],
                "conditions": [{"condition": "minecraft:survives_explosion"}]}
        if b["make"] == "sign" or b.get("loot") == "lower":  # a two-high block drops from its lower half only, as a door does
            pool["conditions"].append({"condition": "minecraft:block_state_property", "block": f"{MODID}:{bid}",
                                       "properties": {"half": "lower"}})
        elif b.get("loot_when"):  # (a piece of two blocks by another property: a bath's type, as a bed's part)
            pool["conditions"].append({"condition": "minecraft:block_state_property", "block": f"{MODID}:{bid}",
                                       "properties": b["loot_when"]})
        elif b["make"] == "slab":  # a double slab drops two
            pool["entries"][0]["functions"] = [{"function": "minecraft:set_count", "add": False, "count": 2, "conditions": [{
                "condition": "minecraft:block_state_property", "block": f"{MODID}:{bid}", "properties": {"type": "double"}}]}]
        elif b.get("loot") == "edges":  # a landing rail drops one for each edge it rails (as a vine's faces do)
            pool["entries"][0]["functions"] = [{"function": "minecraft:set_count", "add": True, "count": 1, "conditions": [{
                "condition": "minecraft:block_state_property", "block": f"{MODID}:{bid}", "properties": {side: "true"}}]}
                for side in SIDES] + [{"function": "minecraft:set_count", "add": True, "count": -1}]
        write(os.path.join(DATA, MODID, "loot_table/blocks", bid + ".json"), {"type": "minecraft:block", "pools": [pool]})
        lang[f"block.{MODID}.{bid}"] = b["name"]
    # the car and the van in the hand: flat pictures
    os.makedirs(os.path.join(ASSETS, "textures/item"), exist_ok=True)
    for one in DRIVEN:
        texture(one + "_icon").save(os.path.join(ASSETS, f"textures/item/{one}.png"))
        write(os.path.join(ASSETS, f"models/item/{one}.json"),
              {"parent": "minecraft:item/generated", "textures": {"layer0": f"{MODID}:item/{one}"}})
        write(os.path.join(ASSETS, f"items/{one}.json"), {"model": {"type": "minecraft:model", "model": f"{MODID}:item/{one}"}})


# ---- the families written by loops (2026-12-27 night): road signs, roofs, indoor stairs ------------------------
# Each family adds its rows to BLOCKS (make "own": the row carries its Java statement) and has a function, called
# from main(), that writes its blockstates, models and pictures. Their names matter: CityWorld finds a road kit's
# signs, a roof's ridge and gable, and a staircase's banister, landing and landing rail BY NAME from the block it
# has in hand (Support/RoadKit.sign, Plugins/StructureOnGroundProvider.ridgeFor and gableWallFor,
# Support/MaterialTags.stairPart).

B_ = "com.sablednah.cityworldcitykit.block."
SQ = 8 * math.sqrt(2)  # half the length of a plate laid corner to corner of a cell, tipped 45 degrees
SHAPES = ("straight", "inner_left", "inner_right", "outer_left", "outer_right")
SWAP = {"straight": "straight", "inner_left": "inner_right", "inner_right": "inner_left",
        "outer_left": "outer_right", "outer_right": "outer_left"}


def model2(name, textures, elements, layer=None, display=None):
    """A block model of elements whose pictures are given by id ({key: "namespace:block/name"}): the game's own
    by reference, or ones a family has drawn. The first is its breaking particle. `display`: how it is held and
    shown in a slot, where a block's usual way does not fit it (a piece two blocks high)."""
    m = {"parent": "minecraft:block/block", "textures": dict(textures, particle=next(iter(textures.values()))),
         "elements": elements}
    if layer:
        m["render_type"] = layer
    if display:
        m["display"] = display
    write(os.path.join(ASSETS, "models/block", name + ".json"), m)


def part(b, tex, **named):
    """A box whose every face shows the corner of its picture that is the face's own size, so a box that stands
    outside its cell (a handrail over a stair) never asks for a picture beyond the picture's edge."""
    x0, y0, z0, x1, y1, z1 = b
    w, h, d = min(16, x1 - x0), min(16, y1 - y0), min(16, z1 - z0)
    size = {"north": (w, h), "south": (w, h), "west": (d, h), "east": (d, h), "up": (w, d), "down": (w, d)}
    faces = {f: {"texture": named.get(f, tex), "uv": [0, 0, size[f][0], size[f][1]]} for f in S6}
    return {"from": [x0, y0, z0], "to": [x1, y1, z1], "faces": faces}


def sloped(x0, x1, y0, y1, tex, about):
    """A bar up a stair's slope (a block up in a block along, rising toward the north) with upright ends, as a list of
    elements: x0..x1, and y0..y1 where it crosses the cell's middle if it lay flat at height `about` (the fire
    escape's `bar`, scripts/cyber/fire_escape.py, which says why it is more than one box)."""
    cyber_kit.modules()
    return sys.modules["fire_escape"].bar(x0, x1, y0 - about, y1 - about, about, tex, climbs="north")


def stair_variants(bid):
    """{(facing, half, shape): a blockstate variant} for a stair-shaped block whose five models are drawn facing
    north (high on the north side; "left" is the west, as the game's stairs have it). Upside down is the model of
    the mirrored corner turned over (x 180, which also turns it end for end: so half a turn more about y)."""
    name = lambda shape: f"{MODID}:block/{bid}" + ("" if shape == "straight" else "_" + shape)
    out = {}
    for facing, rot in FACINGS:
        for shape in SHAPES:
            v = {"model": name(shape)}
            if rot:
                v["y"] = rot
            out[(facing, "bottom", shape)] = v
            v = {"model": name(SWAP[shape]), "x": 180}
            if (rot + 180) % 360:
                v["y"] = (rot + 180) % 360
            out[(facing, "top", shape)] = v
    return out


# ---- road signs -------------------------------------------------------------------------------------------------
# One block each, for the top of a post of roadsign_rod: CityWorld's road kit stands a sign on two rods, turned to
# face the traffic it is for (Plats/RoadLot.placeRoadSign: rods at y+1 and y+2, the sign at y+3 with its `facing`
# the way its picture faces, and `end` true on the far face of a speed limit). It asks for them by Macaw's names in
# the surface's namespace: roadsign_rod, stop, dead_end, speedlimit_<10..120>; and from 8.2 for give_way, tunnel,
# steep_ascent, steep_descent, motorway, motorway_end, and for <name>_us first in a world that drives on the right
# (its limits in fives: with a speedlimit_35_us a limit nobody set is 25, 35 or 65).
# The pictures are plain traffic-sign shapes drawn here, 32 pixels square, cut out round the plate.

SPEEDS = list(range(10, 130, 10))
SPEEDS_US = list(range(10, 80, 5))  # American limits go up in fives, and signs to 75
FONT3 = {  # three by five
    "0": ("111", "101", "101", "101", "111"), "1": ("010", "110", "010", "010", "111"),
    "2": ("111", "001", "111", "100", "111"), "3": ("111", "001", "111", "001", "111"),
    "4": ("101", "101", "111", "001", "001"), "5": ("111", "100", "111", "001", "111"),
    "6": ("111", "100", "111", "101", "111"), "7": ("111", "001", "001", "001", "001"),
    "8": ("111", "101", "111", "101", "111"), "9": ("111", "101", "111", "001", "111"),
    "|": ("1", "1", "1", "1", "1"),  # a one in a number of three figures
    "S": ("111", "100", "111", "001", "111"), "P": ("111", "101", "111", "100", "100"),
    "E": ("111", "100", "111", "100", "111"), "D": ("110", "101", "101", "101", "110"),
    "L": ("100", "100", "100", "100", "111"), "I": ("111", "010", "010", "010", "111"),
    "M": ("101", "111", "111", "101", "101"), "T": ("111", "010", "010", "010", "010"),
    "Y": ("101", "101", "010", "010", "010"), "A": ("010", "101", "111", "101", "101"),
    "N": ("110", "101", "101", "101", "101"),
}
FONT5 = {  # five by seven: STOP
    "S": (" ### ", "#   #", "#    ", " ### ", "    #", "#   #", " ### "),
    "T": ("#####", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "  #  "),
    "O": (" ### ", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "),
    "P": ("#### ", "#   #", "#   #", "#### ", "#    ", "#    ", "#    "),
}
SIGN_RED, SIGN_WHITE, SIGN_BLACK = (196, 30, 34), (240, 240, 236), (20, 20, 22)
SIGN_BLUE, SIGN_YELLOW, SIGN_GREY = (24, 84, 168), (244, 196, 30), (124, 128, 134)

# id, name, the plate's shape (which also names its back's picture), whether it has an `end` face
SIGNS = ([("stop", "Stop Sign", "octagon", False), ("dead_end", "No Through Road Sign", "square", False),
          ("give_way", "Give Way Sign", "triangle_down", False), ("tunnel", "Tunnel Warning Sign", "triangle", False),
          ("steep_ascent", "Steep Hill Upwards Sign", "triangle", False),
          ("steep_descent", "Steep Hill Downwards Sign", "triangle", False),
          ("motorway", "Motorway Sign", "square", False), ("motorway_end", "End of Motorway Sign", "square", False)]
         + [(f"speedlimit_{n}", f"Speed Limit Sign ({n})", "disc", True) for n in SPEEDS]
         + [(f"speedlimit_{n}_us", f"Speed Limit Sign ({n}, US)", "tall", False) for n in SPEEDS_US]
         + [("give_way_us", "Yield Sign", "triangle_down", False), ("dead_end_us", "Dead End Sign", "diamond", False),
            ("tunnel_us", "Tunnel Warning Sign (Diamond)", "diamond", False)])
SIGN_BOX = "1, 0, 6, 15, 16, 9"


def sign_rows():
    metal = "p -> piece(p, MapColor.METAL, SoundType.METAL, 0)"
    rows = [dict(id="roadsign_rod", name="Road Sign Post", make="own",
                 java=f'add("roadsign_rod", {B_}PostBlock::new, {metal});')]
    for bid, name, _, end in SIGNS:
        cls = "EndSignBlock" if end else "ClutterBlock"
        rows.append(dict(id=bid, name=name, make="own",
                         java=f'add("{bid}", p -> new {B_}{cls}(p, {SIGN_BOX}), {metal});'))
    return rows


def _triangle(a, b, c):
    side = lambda p, q, x, y: (q[0] - p[0]) * (y - p[1]) - (q[1] - p[1]) * (x - p[0])

    def inside(x, y):
        d = (side(a, b, x, y), side(b, c, x, y), side(c, a, x, y))
        return all(v >= 0 for v in d) or all(v <= 0 for v in d)
    return inside


SIGN_SHAPES = {  # where the plate is, over a picture 32 across (x to the right, y down)
    "disc": lambda x, y: (x - 16) ** 2 + (y - 16) ** 2 <= 15 ** 2,
    "octagon": lambda x, y: max(abs(x - 16), abs(y - 16)) <= 14.5 and abs(x - 16) + abs(y - 16) <= 14.5 * 1.4143,
    "square": lambda x, y: max(abs(x - 16), abs(y - 16)) <= 13,
    "tall": lambda x, y: abs(x - 16) <= 13 and abs(y - 16) <= 14.5,
    "diamond": lambda x, y: abs(x - 16) + abs(y - 16) <= 15.2,
    "triangle": _triangle((16, 1.5), (0.5, 29.5), (31.5, 29.5)),
    "triangle_down": _triangle((0.5, 2.5), (31.5, 2.5), (16, 30.5)),
}
_RING = [(1, 0), (-1, 0), (0, 1), (0, -1), (0.7, 0.7), (-0.7, 0.7), (0.7, -0.7), (-0.7, -0.7)]


def sign_picture(bid, shape, end=False):
    """A sign's face, 32 by 32, see-through outside its plate."""
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    plate = SIGN_SHAPES[shape]
    rim = lambda x, y, w: not all(plate(x + dx * w, y + dy * w) for dx, dy in _RING)  # within w of the plate's edge

    def put(x, y, c):
        if 0 <= x < 32 and 0 <= y < 32 and img.getpixel((x, y))[3]:  # never outside the plate
            img.putpixel((x, y), tuple(c) + (255,))

    def flood(field, border=None, width=0.0, edge=None):
        """The plate in `field`, a band of `border` so wide inside its edge, and a hairline of `edge` outside that."""
        for y in range(32):
            for x in range(32):
                cx, cy = x + 0.5, y + 0.5
                if plate(cx, cy):
                    c = edge if edge and rim(cx, cy, 1.0) else border if border and rim(cx, cy, width) else field
                    img.putpixel((x, y), tuple(c) + (255,))

    def text(words, y, colour, font=FONT3, sx=1, sy=1, gap=1):
        glyphs = [font[ch] for ch in words]
        wide = sum(len(g[0]) for g in glyphs) * sx + gap * (len(glyphs) - 1)
        x = (32 - wide) // 2
        for g in glyphs:
            for gy, row in enumerate(g):
                for gx, on in enumerate(row):
                    if on not in " 0":
                        for dy in range(sy):
                            for dx in range(sx):
                                put(x + gx * sx + dx, y + gy * sy + dy, colour)
            x += len(g[0]) * sx + gap

    def number(n, y, colour):  # figures twice the font's size; in a number of three, the ones are a single stroke
        words = str(n) if n < 100 else str(n).replace("1", "|")
        text(words, y, colour, FONT3, 2, 2, 2)

    def where(test, colour):
        for y in range(32):
            for x in range(32):
                if test(x + 0.5, y + 0.5):
                    put(x, y, colour)

    def tunnel_mouth(cy):  # a black portal with a pale opening
        arch = lambda r, cx=16: lambda x, y: (y <= cy and (x - cx) ** 2 + (y - cy) ** 2 <= r * r) or (cy < y <= cy + 5 and abs(x - cx) <= r)
        where(arch(6.2), SIGN_BLACK)
        where(arch(3.4), (232, 232, 224))

    speed = re.fullmatch(r"speedlimit_(\d+)(_us)?", bid)
    if bid == "stop":
        flood(SIGN_RED, SIGN_WHITE, 1.6)
        text("STOP", 12, SIGN_WHITE, FONT5)
    elif bid == "dead_end":  # no through road: a white road up the plate, stopped by a red bar
        flood(SIGN_BLUE, SIGN_WHITE, 1.2)
        where(lambda x, y: abs(x - 16) <= 2.5 and 11 <= y <= 26, SIGN_WHITE)
        where(lambda x, y: abs(x - 16) <= 8 and 6 <= y <= 11, SIGN_RED)
    elif bid == "give_way":
        flood(SIGN_WHITE, SIGN_RED, 3.4)
    elif bid == "give_way_us":  # the same triangle, its band wider, the word across the top of it
        flood(SIGN_WHITE, SIGN_RED, 4.6)
        where(lambda x, y: 3 <= y <= 10 and plate(x, y), SIGN_RED)
        text("YIELD", 5, SIGN_WHITE)
    elif bid in ("tunnel", "steep_ascent", "steep_descent"):
        flood(SIGN_WHITE, SIGN_RED, 3.2)
        if bid == "tunnel":
            tunnel_mouth(21)
        else:  # a wedge of hill, climbing or falling as it is read from left to right
            up = bid == "steep_ascent"
            where(_triangle((10, 26), (22, 26), (22, 19) if up else (10, 19)), SIGN_BLACK)
    elif bid in ("motorway", "motorway_end"):  # two carriageways under a bridge
        flood(SIGN_BLUE, SIGN_WHITE, 1.2)
        where(lambda x, y: (abs(x - 12.5) <= 1.5 or abs(x - 19.5) <= 1.5) and 7 <= y <= 26, SIGN_WHITE)
        where(lambda x, y: abs(x - 16) <= 9 and 11 <= y <= 14, SIGN_WHITE)
        if bid == "motorway_end":
            where(lambda x, y: abs((x - 16) + (y - 16)) <= 2.2 and max(abs(x - 16), abs(y - 16)) <= 11.5, SIGN_RED)
    elif bid == "dead_end_us":
        flood(SIGN_YELLOW, SIGN_BLACK, 1.9, SIGN_YELLOW)
        text("DEAD", 11, SIGN_BLACK)
        text("END", 18, SIGN_BLACK)
    elif bid == "tunnel_us":
        flood(SIGN_YELLOW, SIGN_BLACK, 1.9, SIGN_YELLOW)
        tunnel_mouth(17)
    elif speed and speed.group(2):  # a white board, a black line round it, the two words and the figure
        flood(SIGN_WHITE, SIGN_BLACK, 1.9, SIGN_WHITE)
        text("SPEED", 5, SIGN_BLACK)
        text("LIMIT", 11, SIGN_BLACK)
        number(int(speed.group(1)), 18, SIGN_BLACK)
    elif speed and not end:  # a white disc in a red ring, the figure in black
        flood(SIGN_WHITE, SIGN_RED, 3.2)
        number(int(speed.group(1)), 11, SIGN_BLACK)
    elif speed:  # the end of it: no ring, the figure in grey, struck through
        flood(SIGN_WHITE, SIGN_BLACK, 0, SIGN_GREY)
        number(int(speed.group(1)), 11, (130, 130, 130))
        where(lambda x, y: abs((x - 16) + (y - 16)) <= 2.0 and (x - 16) ** 2 + (y - 16) ** 2 <= 13.5 ** 2, SIGN_BLACK)
    else:
        raise SystemExit(f"gen_kit: no sign is drawn for '{bid}'")
    return img


def road_signs():
    """The post and every sign: a plate at the front of its cell (its picture toward -z, the way its facing says)
    on the top of the post that carries on up into it."""
    tex = os.path.join(ASSETS, "textures/block")
    os.makedirs(tex, exist_ok=True)
    pole = block_texture("lamp_pole")
    model2("roadsign_rod", {"pole": pole}, [part((7, 0, 7, 9, 16, 9), "#pole")])
    write(os.path.join(ASSETS, "blockstates/roadsign_rod.json"), {"variants": {"": {"model": f"{MODID}:block/roadsign_rod"}}})
    backs = set()
    for bid, _, shape, has_end in SIGNS:
        if shape not in backs:  # the plate's back: bare metal, the same outline
            backs.add(shape)
            rnd = random.Random("kit-sign-back-" + shape)
            back = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
            for y in range(32):
                for x in range(32):
                    if SIGN_SHAPES[shape](x + 0.5, y + 0.5):
                        back.putpixel((x, y), shade(SIGN_GREY, rnd.randint(-5, 5)) + (255,))
            back.save(os.path.join(tex, f"sign_back_{shape}.png"))
        for end in ([False, True] if has_end else [False]):
            name = bid + ("_end" if end else "")
            sign_picture(bid, shape, end).save(os.path.join(tex, f"sign_{name}.png"))
            plate = {"from": [0, 0, 6.5], "to": [16, 16, 7],
                     "faces": {"north": {"texture": "#face", "uv": [0, 0, 16, 16]},
                               "south": {"texture": "#back", "uv": [0, 0, 16, 16]}}}
            model2(name, {"face": f"{MODID}:block/sign_{name}", "back": f"{MODID}:block/sign_back_{shape}", "pole": pole},
                   [part((7, 0, 7, 9, 12, 9), "#pole"), plate], layer="minecraft:cutout")
        variants = {}
        for facing, rot in FACINGS:
            for end in ([False, True] if has_end else [None]):
                v = {"model": f"{MODID}:block/{bid}" + ("_end" if end else "")}
                if rot:
                    v["y"] = rot
                variants[f"facing={facing}" + ("" if end is None else f",end={str(end).lower()}")] = v
        write(os.path.join(ASSETS, "blockstates", bid + ".json"), {"variants": variants})


# ---- roofs ------------------------------------------------------------------------------------------------------
# For houses, in place of roofs of stairs (owner, 2026-12-27: "a few 'roof' blocks - for houses - to replace the
# stair roofs. Slate, red roof tiles and a wooden slat one"). Three blocks a roof, named as CityWorld's pitched
# roofs look for them (PALETTES.md "Roofs are matched by name"; Plugins/StructureOnGroundProvider.slopeRoof):
#   <stem>_roof      the slope. A STAIR in every way but its looks (the game's own StairBlock: facing, half, shape,
#                    the high side its facing), so CityWorld lays it as it lays stairs and its corners shape
#                    themselves. In the pool cityworld:fittings/roof.
#   <stem>_top_roof  the ridge's cap, found by name from the slope (block/RoofTopBlock).
#   <stem>           a whole block of the same tiles: a gable's end wall, found by name from the slope.
# The slope is a true one: a plate tipped 45 degrees for each plane of the roof, cut to its part of the cell by
# its picture (cut-out pictures: a plate's unwanted half is see-through), over a wedge's flat back, bottom and ends.

ROOFS = [
    # stem, the three names, the timber seen from inside (a picture id), the block a stair of it is "made of", its
    # Java properties, its tool
    dict(stem="slate_tile", names=("Slate Tiles", "Slate Roof", "Slate Roof Ridge"), under="minecraft:block/spruce_planks",
         base="Blocks.DEEPSLATE_TILES", tool="pickaxe",
         props="p -> p.mapColor(MapColor.DEEPSLATE).strength(2.0F, 6.0F).sound(SoundType.DEEPSLATE_TILES).requiresCorrectToolForDrops()"),
    dict(stem="clay_tile", names=("Red Roof Tiles", "Red Tile Roof", "Red Tile Roof Ridge"), under="minecraft:block/spruce_planks",
         base="Blocks.BRICKS", tool="pickaxe",
         props="p -> p.mapColor(MapColor.TERRACOTTA_RED).strength(2.0F, 6.0F).sound(SoundType.DECORATED_POT).requiresCorrectToolForDrops()"),
    dict(stem="wood_slat", names=("Wooden Slats", "Wooden Slat Roof", "Wooden Slat Roof Ridge"), under="minecraft:block/spruce_planks",
         base="Blocks.SPRUCE_PLANKS", tool="axe",
         props="p -> p.mapColor(MapColor.WOOD).strength(2.0F, 3.0F).sound(SoundType.WOOD)"),
]
SIDES = ("north", "south", "east", "west")


def roof_rows():
    rows = []
    for r in ROOFS:
        stem, (full, slope, ridge) = r["stem"], r["names"]
        rows += [dict(id=stem, name=full, make="own", tool=r["tool"], java=f'add("{stem}", Block::new, {r["props"]});'),
                 dict(id=stem + "_roof", name=slope, make="own", tool=r["tool"],
                      java=f'add("{stem}_roof", p -> new net.minecraft.world.level.block.StairBlock({r["base"]}.defaultBlockState(), p), {r["props"]});'),
                 dict(id=stem + "_top_roof", name=ridge, make="own", tool=r["tool"],
                      java=f'add("{stem}_top_roof", {B_}RoofTopBlock::new, {r["props"]});')]
    return rows


def roof_tiles(stem):
    """A roof's covering, 16 by 16 as [down the slope][along the course]: row 0 is under the ridge."""
    rnd = random.Random("kit-roof-" + stem)
    out = [[None] * 16 for _ in range(16)]
    tint = {}
    for down in range(16):
        for along in range(16):
            if stem == "slate_tile":  # slates four deep and eight wide, each course half a slate across from the last
                course, row = divmod(down, 4)
                col = (along + (4 if course % 2 else 0)) % 16
                t = tint.setdefault((course, col // 8), rnd.randint(-9, 9))
                c = shade((74, 80, 94), t + rnd.randint(-3, 3) + (-24 if row == 0 else 7 if row == 3 else 0)
                          + (-14 if col % 8 == 0 else 0))
            elif stem == "clay_tile":  # pantiles: rolls four across, courses eight deep
                course, row = divmod(down, 8)
                t = tint.setdefault((course, along // 4), rnd.randint(-8, 8))
                c = shade((180, 84, 56), t + rnd.randint(-4, 4) + (16, 2, -14, -30)[along % 4]
                          + (-26 if row == 0 else 9 if row == 7 else 0))
            else:  # wooden slats four deep, lapped, a butt joint here and there
                course, row = divmod(down, 4)
                t = tint.setdefault(course, rnd.randint(-8, 8))
                c = shade((134, 100, 64), t + rnd.randint(-5, 5) + (-28 if row == 0 else 8 if row == 3 else 0)
                          + (-20 if (along + course * 5) % 16 == 0 else 0))
            out[down][along] = c
    return out


# A plane of roof over a whole cell, by its high side: its height at (x, z); the plate that draws it (the axis it
# is tipped about, and how far); and where a pixel of its picture (x across, z down: the plate seen from above)
# lies on the covering, as (along the course, down the slope).
PLANES = {
    "n": (lambda x, z: 16 - z, "x", 45, lambda px, pz: (px, pz)),
    "s": (lambda x, z: z, "x", -45, lambda px, pz: (px, 15 - pz)),
    "e": (lambda x, z: x, "z", 45, lambda px, pz: (pz, 15 - px)),
    "w": (lambda x, z: 16 - x, "z", -45, lambda px, pz: (pz, px)),
}
# a stair's five shapes, the model facing north: the planes it is the lowest ("min") or the highest ("max") of
ROOF_SHAPES = {"straight": ("min", "n"), "inner_left": ("max", "nw"), "inner_right": ("max", "ne"),
               "outer_left": ("min", "nw"), "outer_right": ("min", "ne")}
# a ridge cap slopes DOWN toward a side: the plane whose high side is the other one
FALLS = {"north": "s", "south": "n", "east": "w", "west": "e"}


class RoofPictures:
    """A roof's cut pictures, each drawn once: the same cut of the same covering is one file."""

    def __init__(self, stem):
        self.stem, self.tiles, self.seen = stem, roof_tiles(stem), {}
        os.makedirs(os.path.join(ASSETS, "textures/block"), exist_ok=True)
        # the covering uncut, as the whole block wears it: the first picture, under the stem's own name
        self.uncut = self.save([[self.tiles[y][x] for x in range(16)] for y in range(16)])

    def save(self, pixels):
        """`pixels`: 16 rows of 16, a colour or None (see-through). Answers the picture's id."""
        key = tuple(tuple(row) for row in pixels)
        if key not in self.seen:
            img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
            for y, row in enumerate(pixels):
                for x, c in enumerate(row):
                    if c is not None:
                        img.putpixel((x, y), tuple(c) + (255,))
            name = f"{self.stem}_roof_{len(self.seen)}" if self.seen else self.stem
            img.save(os.path.join(ASSETS, "textures/block", name + ".png"))
            self.seen[key] = f"{MODID}:block/{name}"
        return self.seen[key]

    def whole(self):
        return self.uncut


def roof_model(name, pictures, under, mode, planes, cap=None):
    """A roof piece: the lowest (mode "min") or the highest ("max") of the planes named, and never higher than
    `cap`. Each plane is a plate tipped 45 degrees whose picture is see-through wherever another plane (or the
    flat cap) is the roof there; where two meet, both keep the pixels on the line, so no gap opens between them.
    Under them a wedge's flat faces: the bottom, and each side as high as the roof is along it."""
    pick = min if mode == "min" else max

    def height(x, z):
        h = pick(PLANES[p][0](x, z) for p in planes) if planes else 16
        return min(h, cap) if cap is not None else h

    textures, elements = {}, []
    for p in planes:
        at, axis, angle, lay = PLANES[p]
        pixels = [[None] * 16 for _ in range(16)]
        for pz in range(16):
            for px in range(16):
                if abs(at(px + 0.5, pz + 0.5) - height(px + 0.5, pz + 0.5)) < 1e-6:
                    along, down = lay(px, pz)
                    pixels[pz][px] = pictures.tiles[down][along]
        if not any(c for row in pixels for c in row):
            continue
        textures["plane_" + p] = pictures.save(pixels)
        plate = {"from": [0, 8, 8 - SQ] if axis == "x" else [8 - SQ, 8, 0],
                 "to": [16, 8, 8 + SQ] if axis == "x" else [8 + SQ, 8, 16],
                 "rotation": {"origin": [8, 8, 8], "axis": axis, "angle": angle},
                 "faces": {"up": {"texture": "#plane_" + p, "uv": [0, 0, 16, 16]}}}
        elements.append(plate)
    if cap is not None:  # the flat top, where every plane is higher than the cap
        pixels = [[pictures.tiles[pz][px] if abs(cap - height(px + 0.5, pz + 0.5)) < 1e-6 else None
                   for px in range(16)] for pz in range(16)]
        if any(c for row in pixels for c in row):
            textures["flat"] = pictures.save(pixels)
            elements.append({"from": [0, cap, 0], "to": [16, cap, 16],
                             "faces": {"up": {"texture": "#flat", "uv": [0, 0, 16, 16]}}})
    # the flat faces. A side's picture is seen from outside: across it runs from the viewer's left
    edge = {"north": lambda u: (16 - u, 0), "south": lambda u: (u, 16), "west": lambda u: (0, u), "east": lambda u: (16, 16 - u)}
    textures["under"] = under
    faces = {"down": {"texture": "#under", "uv": [0, 0, 16, 16], "cullface": "down"}}
    for side in SIDES:
        tops = [height(*edge[side](u + 0.5)) for u in range(16)]
        if max(tops) < 1e-6:
            continue  # the roof comes down to nothing along this side
        if min(tops) > 16 - 1e-6:  # a whole face: the back of the slope, seen from the attic
            faces[side] = {"texture": "#under", "uv": [0, 0, 16, 16], "cullface": side}
            continue
        pixels = [[pictures.tiles[v][u] if 15.5 - v <= tops[u] + 1e-6 else None for u in range(16)] for v in range(16)]
        textures["end_" + side] = pictures.save(pixels)
        faces[side] = {"texture": "#end_" + side, "uv": [0, 0, 16, 16], "cullface": side}
    elements.append({"from": [0, 0, 0], "to": [16, 16, 16], "faces": faces})
    # (the covering first: it is the model's breaking particle)
    model2(name, dict({"tiles": pictures.whole()}, **textures), elements, layer="minecraft:cutout")


def roofs():
    for r in ROOFS:
        stem = r["stem"]
        pictures = RoofPictures(stem)
        # the whole block
        write(os.path.join(ASSETS, "models/block", stem + ".json"),
              {"parent": "minecraft:block/cube_all", "textures": {"all": pictures.whole()}})
        write(os.path.join(ASSETS, "blockstates", stem + ".json"), {"variants": {"": {"model": f"{MODID}:block/{stem}"}}})
        # the slope: a stair's five shapes
        bid = stem + "_roof"
        for shape, (mode, planes) in ROOF_SHAPES.items():
            roof_model(bid + ("" if shape == "straight" else "_" + shape), pictures, r["under"], mode, planes)
        write(os.path.join(ASSETS, "blockstates", bid + ".json"),
              {"variants": {f"facing={f},half={h},shape={s}": v for (f, h, s), v in stair_variants(bid).items()}})
        # the ridge cap: sixteen, one for each set of sides it falls away to
        bid = stem + "_top_roof"
        variants = {}
        for n in range(16):
            falls = [side for i, side in enumerate(SIDES) if n >> i & 1]
            name = bid + "_" + ("".join(side[0] for side in falls) or "flat")
            roof_model(name, pictures, r["under"], "min", "".join(FALLS[side] for side in falls), cap=8)
            variants[",".join(f"{side}={str(side in falls).lower()}" for side in sorted(SIDES))] = {"model": f"{MODID}:block/{name}"}
        write(os.path.join(ASSETS, "blockstates", bid + ".json"), {"variants": variants})


# ---- indoor stairs ----------------------------------------------------------------------------------------------
# Wooden staircases for inside houses (owner, 2026-12-27: "the stair and banisters for inside houses ... In a few
# styles, maybe if we can make it so it adds a set for each wood type"). A set for every wood of the game in each
# style, each set four blocks named as CityWorld's house stairs find a staircase's kit from its tread
# (Support/MaterialTags.stairPart: <stem>_stairs to <stem>_railing, <stem>_platform, <stem>_balcony):
#   <wood>_<style>_stairs    the stair (block/BanisterStairBlock: a stair that can carry a rail on either side). In
#                            the pool cityworld:fittings/stairs.
#   <wood>_<style>_railing   the banister, in the cell beside the stair (block/BanisterBlock: facing, toggle)
#   <wood>_<style>_platform  a landing (block/ClutterBlock)
#   <wood>_<style>_balcony   the rail along a landing's or an upper floor's edge (block/LandingRailBlock)
# Styles: "open" (treads on two strings, nothing between them; slim square balusters) and "closed" (boxed in:
# risers, a panelled landing, a boarded rail; stouter balusters). Every picture is the wood's own planks, the
# game's, by reference.

WOODS = ["oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry", "bamboo", "crimson",
         "warped", "pale_oak"]
# the woods CityWorld may pick for a house or a stairwell: not the two of the Nether (their blocks are for players)
POOL_WOODS = [w for w in WOODS if w not in ("crimson", "warped")]
STAIR_STYLES = [("open", "Open"), ("closed", "Boxed")]
STAIR_PARTS = [("stairs", "Stairs"), ("railing", "Banister"), ("platform", "Landing"), ("balcony", "Landing Rail")]


def stair_rows():
    rows = []
    for wood in WOODS:
        title = wood.replace("_", " ").title()
        for style, word in STAIR_STYLES:
            stem = f"{wood}_{style}"
            java = {
                "stairs": f"p -> new {B_}BanisterStairBlock(Blocks.{wood.upper()}_PLANKS.defaultBlockState(), p)",
                "railing": f"{B_}BanisterBlock::new",
                # (an open landing is a deck at the top of its cell; a boxed one fills it)
                "platform": f"p -> new {B_}ClutterBlock(p, 0, {10 if style == 'open' else 0}, 0, 16, 16, 16)",
                "balcony": f"{B_}LandingRailBlock::new",
            }
            for kind, noun in STAIR_PARTS:
                rows.append(dict(id=f"{stem}_{kind}", name=f"{title} {word} {noun}", make="own", tool="axe",
                                 loot="edges" if kind == "balcony" else None,
                                 java=f'add("{stem}_{kind}", {java[kind]}, KitBlocks::joinery);'))
    return rows


def indoor_stairs():
    for wood in WOODS:
        tex = {"planks": f"minecraft:block/{wood}_planks"}
        P = "#planks"
        for style, _ in STAIR_STYLES:
            stem, closed = f"{wood}_{style}", style == "closed"

            # -- the stair, facing north (it climbs northward: the low tread to the south). What stands under a
            # tread: nothing (open), or a riser set back under its nosing (closed)
            low, high = 8, 16

            def step(x0, z0, x1, z1, top, foot=0):
                out = [part((x0, top - 2, z0, x1, top, z1), P)]
                if closed:  # (the riser a pixel back under the tread's nosing, which is its south edge)
                    out.append(part((x0, foot, z0, x1, top - 2, z1 - 1), P))
                    if z1 == 16 and not foot:  # and a toe under it: else there is a slot to see down the stair by
                        out.append(part((x0, 0, z1 - 1, x1, 0.5, z1), P))
                    if top == high and z1 < 16 and not foot:  # and nothing to be seen through between it and the step below
                        out.append(part((x0, 0, z1 - 1, x1, low - 2, z1), P))
                return out
            bodies = {
                "straight": step(0, 8, 16, 16, low) + step(0, 0, 16, 8, high),
                "inner_left": step(8, 8, 16, 16, low) + step(0, 0, 16, 8, high) + step(0, 8, 8, 16, high),
                "inner_right": step(0, 8, 8, 16, low) + step(0, 0, 16, 8, high) + step(8, 8, 16, 16, high),
                "outer_left": step(0, 0, 16, 16, low) + step(0, 0, 8, 8, high, low),
                "outer_right": step(0, 0, 16, 16, low) + step(8, 0, 16, 8, high, low),
            }
            if not closed:  # the two strings the treads sit on, up the slope under their nosings
                bodies["straight"] += sloped(1, 2.5, 5, 7.95, P, 8) + sloped(13.5, 15, 5, 7.95, P, 8)  # (a hair under the tread's top)
            bid = stem + "_stairs"
            for shape, elements in bodies.items():
                model2(bid + ("" if shape == "straight" else "_" + shape), tex, elements)

            # -- a banister up one side of a stair that climbs northward, on the west edge (x 0 to 2) or the east:
            # the handrail a block and three quarters above the nosings, balusters under it. On the stair itself
            # they stand on the treads; in the cell beside (the railing block) on a string board up the slope.
            # Every piece has a width of its own, and none is the cell's: two of one width lie on one plane where they
            # meet, and one as wide as the cell lies on the face of a wall in the cell above, which the handrail
            # reaches into (owner, 2026-12-28: "clipping in the top wall and very faint bit with thenselves"). The open
            # one's balusters are a hair under a pixel: a landing's rail over it has some of a pixel in the same place.
            def banister(x0, own_cell):
                mid, rail, string, stick = x0 + 1, (0.85 if closed else 0.75), (0.75 if closed else 0.65), (0.65 if closed else 0.44)
                out = sloped(mid - rail, mid + rail, *((20.75, 23.25) if closed else (21, 23)), P, 22)
                if own_cell:
                    out += sloped(mid - string, mid + string, 4, 9, P, 8)
                for z in ((13, 8, 3) if own_cell else (12, 4)):
                    foot = 16 - z if own_cell else (low if z >= 8 else high) - 0.1
                    out.append(part((mid - stick, foot, z - stick, mid + stick, 14 + 16 - z - 0.5, z + stick), P))
                if closed and own_cell:  # boarded in between the string and the rail: upright boards, their ends behind both.
                    # Where the rail and the string end, the boards end a fifth of a pixel short of the cell: their end lay
                    # on the plane of those two's, and their sides ran on through it, a hair's line down the rail's end
                    # ("tinyest bit of banister flicker under the crosshairs", owner, 2026-12-28; scripts/face_fights.py
                    # finds such a pair of planes). Between the two they run on to the next cell's.
                    def board(z0, z1, y0, y1, plank, foot):
                        """A stretch of the board `plank` to plank + 2, whose foot is at `foot`."""
                        up = (round(y0 - foot, 2), round(y1 - foot, 2))
                        rows = {"west": (z0, z1), "east": (2 * plank + 2 - z1, 2 * plank + 2 - z0)}  # (each side's picture runs its own way)
                        return {"from": [mid - 0.25, y0, z0], "to": [mid + 0.25, y1, z1],
                                "faces": {f: {"texture": P, "uv": [up[0], round(a, 2), up[1], round(b, 2)], "rotation": 90} for f, (a, b) in rows.items()}}
                    out += [board(max(0.2, z), min(15.8, z + 2), 14 - z, 29 - z, z, 14 - z) for z in range(0, 16, 2)]
                    out += [board(15.8, 16, 1.6, 12.25, 14, 0), board(0, 0.2, 17.4, 28.05, 0, 14)]
                    out += [{"from": [mid - 0.25, y0, z], "to": [mid + 0.25, y1, z],
                             "faces": {f: {"texture": P, "uv": [0, 0, 0.5, round(y1 - y0, 2)]}}}
                            for f, z, y0, y1 in (("south", 15.8, 0, 15), ("north", 0.2, 14, 29), ("south", 15.9, 1.6, 12.25), ("north", 0.1, 17.4, 28.05))]
                return out
            model2(bid + "_rail_left", tex, banister(0, False))
            model2(bid + "_rail_right", tex, banister(14, False))
            parts = [{"when": {"facing": f, "half": h, "shape": s}, "apply": v}
                     for (f, h, s), v in stair_variants(bid).items()]
            for facing, rot in FACINGS:
                for side in ("left", "right"):
                    v = {"model": f"{MODID}:block/{bid}_rail_{side}"}
                    if rot:
                        v["y"] = rot
                    parts.append({"when": {"facing": facing, "half": "bottom", "shape": "straight", side: "true"}, "apply": v})
            write(os.path.join(ASSETS, "blockstates", bid + ".json"), {"multipart": parts})

            # -- the railing block: toggle true is the left edge (west, facing north), false the right
            bid = stem + "_railing"
            model2(bid, tex, banister(14, True))
            model2(bid + "_left", tex, banister(0, True))
            variants = {}
            for facing, rot in FACINGS:
                for toggle in (False, True):
                    v = {"model": f"{MODID}:block/{bid}" + ("_left" if toggle else "")}
                    if rot:
                        v["y"] = rot
                    variants[f"facing={facing},toggle={str(toggle).lower()}"] = v
            write(os.path.join(ASSETS, "blockstates", bid + ".json"), {"variants": variants})

            # -- the landing: boards on two joists and four legs (open), or boxed in to the floor (closed)
            bid = stem + "_platform"
            deck = [part((0, 13, 0, 16, 16, 16), P)]
            if closed:
                deck += [part((0, 0, 0, 16, 13, 1), P), part((0, 0, 15, 16, 13, 16), P),
                         part((0, 0, 1, 1, 13, 15), P), part((15, 0, 1, 16, 13, 15), P)]
            else:
                deck += [part((1, 10, 0, 3, 13, 16), P), part((13, 10, 0, 15, 13, 16), P)]
                deck += [part((x, 0, z, x + 2, 10, z + 2), P) for x in (1, 13) for z in (0, 14)]
            model2(bid, tex, deck)
            piece_state(bid)

            # -- the landing rail: along the north edge of its cell between two posts, one in each corner; the
            # blockstate turns it to each edge set, and stands ONE post in a corner two edges share (it stood two,
            # one in the other)
            bid = stem + "_balcony"
            posts = [part((0, 0, 0, 2, 16, 2), P), part((14, 0, 0, 16, 16, 2), P)]
            if closed:
                side = [part((2, 14, 0.1, 14, 15.9, 1.9), P), part((2, 1, 0.5, 14, 14, 1.5), P)]
            else:
                side = [part((2, 14, 0.25, 14, 15.9, 1.75), P), part((2, 1, 0.5, 14, 2, 1.5), P)]
                side += [part((x, 2, 0.5, x + 1, 14, 1.5), P) for x in (4.5, 7.5, 10.5)]
            model2(bid + "_post", tex, posts[:1])
            model2(bid + "_run", tex, side)
            model2(bid + "_side", tex, posts + side)  # (in the hand)
            turned = lambda what, rot: dict({"model": f"{MODID}:block/{bid}_{what}"}, **({"y": rot} if rot else {}))
            before = {"north": "west", "east": "north", "south": "east", "west": "south"}
            write(os.path.join(ASSETS, "blockstates", bid + ".json"),
                  {"multipart": [{"when": {f: "true"}, "apply": turned("run", rot)} for f, rot in FACINGS]
                   + [{"when": {"OR": [{f: "true"}, {before[f]: "true"}]}, "apply": turned("post", rot)} for f, rot in FACINGS]})


# ---- the garden (2026-12-28): a house's mailbox at the kerb, a white picket fence and its gate -------------------
# Owner: "mailboxes for the streets outside house", "a white picket fence block". CityWorld stands a mailbox from
# its pool #cityworld:fittings/house_mailbox, its facing the way its door faces (toward the street), and fences a
# garden from #cityworld:fittings/garden_fence, finding the fence's gate BY NAME: the fence's id and "_gate".

# a mailbox's two boxes, facing north (its door toward -z): the post, and the box on it (block/MailboxBlock has
# them from here, so what is drawn is what is walked into)
MAILBOX_POST = (7, 0, 7, 9, 9.5, 9)
MAILBOX_HEAD = (5, 9.5, 3, 11, 15.25, 13)
# id, name, its pictures' first word, its post's picture
MAILBOXES = [("mailbox", "Mailbox", "mailbox", "mailbox_post"),
             ("white_mailbox", "White Mailbox", "white_mailbox", "white_paint")]
PICKET = "white_picket_fence"
# The fence, by the numbers: a picket is a board 1.5 wide and 2 thick with a point on it, one every 3.2 along the
# fence from the post at a cell's middle (so five to a block and the spacing carries on over a cell's edge with no
# board cut in two); two rails, thinner than the boards, seen between them.
PICKET_STEP, PICKET_WIDE, PICKET_TOP = 3.2, 1.5, 13
RAILS = ((3, 5), (9.5, 11.5))


def garden_rows():
    numbers = lambda b: "new double[] {" + ", ".join(str(n) for n in b) + "}"
    rows = [dict(id=bid, name=name, make="own",
                 java=f'add("{bid}", p -> new {B_}MailboxBlock(p, {numbers(MAILBOX_POST)}, {numbers(MAILBOX_HEAD)}),\n'
                      f'                p -> piece(p, MapColor.METAL, SoundType.METAL, 0));')
            for bid, name, _, _ in MAILBOXES]
    # the game's own fence and gate classes, with the game's wooden fence's properties: they join each other,
    # every wooden fence and gate, and a solid face, by the tags below (FenceBlock.connectsTo reads the tags)
    rows += [dict(id=PICKET, name="White Picket Fence", make="own", tool="axe",
                  java=f'add("{PICKET}", FenceBlock::new, KitBlocks::paling);'),
             dict(id=PICKET + "_gate", name="White Picket Fence Gate", make="own", tool="axe",
                  java=f'add("{PICKET}_gate", p -> new FenceGateBlock(WoodType.OAK, p), KitBlocks::paling);')]
    return rows


def plank(a0, a1, y0, y1, thick, along, mid=8.0, tex="#paint"):
    """A board of the fence: a0..a1 along the fence's line (the axis `along`, "x" or "z"), so thick across it
    about `mid`."""
    lo, hi = mid - thick / 2, mid + thick / 2
    return part((lo, y0, a0, hi, y1, a1) if along == "z" else (a0, y0, lo, a1, y1, hi), tex)


def picket(at, top, along, mid=8.0, bottom=0.5):
    """A picket centred at `at` along the fence's line: the board, and its point: a square bar laid through the
    board's top edge and turned 45 degrees, so that half of it stands above the board as a point as wide as the
    board (its other half is inside the board, a hair thinner than it so the two never share a face)."""
    side = PICKET_WIDE / math.sqrt(2)
    tip = plank(at - side / 2, at + side / 2, top - side / 2, top + side / 2, 1.96, along, mid)
    tip["rotation"] = {"origin": [mid if along == "z" else at, top, at if along == "z" else mid],
                       "axis": "x" if along == "z" else "z", "angle": 45}
    return [plank(at - PICKET_WIDE / 2, at + PICKET_WIDE / 2, bottom, top, 2, along, mid), tip]


def fence_run(a0, a1, at, along, mid=8.0, drop=0, tops=None):
    """A length of fence a0..a1 along its line: the two rails, and a picket at each of `at` (each as high as
    `tops` says, or PICKET_TOP). `drop`: so much lower, for a gate set in a wall (nothing goes under the ground)."""
    out = [plank(a0, a1, max(0.1, y0 - drop), y1 - drop, 1, along, mid, "#rail") for y0, y1 in RAILS]  # (a hair over the pickets' feet)
    for i, a in enumerate(at):
        out += picket(a, (tops[i] if tops else PICKET_TOP) - drop, along, mid, max(0, 0.5 - drop))
    return out


def garden():
    # -- the mailbox, facing north: a post, a cradle on it, the box (a tunnel: its top stepped in to a round),
    # the door's knob, and the flag up on its west side: the right hand of whoever stands at its door
    for bid, _, look, post in MAILBOXES:
        x0, y0, z0, x1, y1, z1 = MAILBOX_HEAD
        body, door, flag = f"#{look}_body", f"#{look}_door", "#mailbox_flag"
        shell = lambda b: box(b, body, north=door, south=door)
        model(bid, [look + "_body", look + "_door", post, "mailbox_flag", "black_gloss"],
              [box(MAILBOX_POST[:4] + (y0 - 0.5,) + MAILBOX_POST[5:], "#" + post),
               box((x0 + 1, y0 - 0.5, z0 + 1, x1 - 1, y0, z1 - 1), "#" + post),
               shell((x0, y0, z0, x1, y0 + 4, z1)), shell((x0 + 0.5, y0 + 4, z0, x1 - 0.5, y0 + 5, z1)),
               shell((x0 + 1.5, y0 + 5, z0, x1 - 1.5, y1, z1)),
               box((7.5, y0 + 3.75, z0 - 0.5, 8.5, y0 + 4.5, z0), "#black_gloss"),
               box((x0 - 0.5, y0 + 1.5, z0 + 2.5, x0, y0 + 5.5, z0 + 3.5), flag),
               box((x0 - 0.5, y0 + 4.5, z0 + 0.5, x0, y0 + 6.5, z0 + 3.5), flag)])
        piece_state(bid)

    # -- the fence: a post at the cell's middle, with a cap, and an arm to each side it joins (drawn to the north)
    tex = {"paint": block_texture("white_paint"), "rail": block_texture("white_paint_rail")}
    post = [plank(6.5, 9.5, 0, 15, 3, "z"), plank(6, 10, 15, 15.5, 4, "z"), plank(7, 9, 15.5, 16, 2, "z")]
    near = [8 - 2 * PICKET_STEP, 8 - PICKET_STEP]  # the two pickets between a cell's edge and its post
    far = [16 - a for a in near]
    model2(PICKET + "_post", tex, post)
    model2(PICKET + "_side", tex, fence_run(0, 6.5, near, "z"))
    # in the hand: a post and its two arms, east and west
    model2(PICKET + "_inventory", tex, post + fence_run(0, 6.5, near, "x") + fence_run(9.5, 16, far, "x"))
    parts = [{"apply": {"model": f"{MODID}:block/{PICKET}_post"}}]
    for facing, rot in FACINGS:
        parts.append({"when": {facing: "true"},
                      "apply": dict({"model": f"{MODID}:block/{PICKET}_side"}, **({"y": rot} if rot else {}))})
    write(os.path.join(ASSETS, "blockstates", PICKET + ".json"), {"multipart": parts})

    # -- the gate, drawn facing south as the game's are (it lies east-west, and opens to the south): a slim post
    # with a cap at each end, and two leaves of the fence's own pickets, the pair by the middle the taller; open,
    # each leaf stands back along its post. Set in a wall it hangs three pixels lower, as the game's.
    gid = PICKET + "_gate"
    hung, leaf = [1.6, 4.4], 5.6  # a leaf's two pickets, so far from its hinge, and how long its rails are
    for wall, drop in (("", 0), ("_wall", 3)):
        posts = [e for a in (0, 14) for e in (plank(a, a + 2, 0, 14.5 - drop, 2, "x"),
                                              plank(a + 0.5, a + 1.5, 14.5 - drop, 15 - drop, 1, "x"))]
        tops = [PICKET_TOP - 0.75, PICKET_TOP + 0.5]
        shut = (fence_run(2, 2 + leaf, [2 + h for h in hung], "x", drop=drop, tops=tops)
                + fence_run(14 - leaf, 14, [14 - h for h in hung], "x", drop=drop, tops=tops))
        back = (fence_run(9.5, 9.5 + leaf, [9.5 + h for h in hung], "z", mid=1, drop=drop, tops=tops)
                + fence_run(9.5, 9.5 + leaf, [9.5 + h for h in hung], "z", mid=15, drop=drop, tops=tops))
        model2(gid + wall, tex, posts + shut)
        model2(gid + wall + "_open", tex, posts + back)
    variants = {}
    for facing, rot in (("south", 0), ("west", 90), ("north", 180), ("east", 270)):
        for wall in ("false", "true"):
            for is_open in ("false", "true"):
                v = {"model": f"{MODID}:block/{gid}" + ("_wall" if wall == "true" else "") + ("_open" if is_open == "true" else "")}
                if rot:
                    v["y"] = rot
                variants[f"facing={facing},in_wall={wall},open={is_open}"] = v
    write(os.path.join(ASSETS, "blockstates", gid + ".json"), {"variants": variants})


def garden_tags():
    """The game's own fence tags, for blocks and for items as the game has them: what makes the picket fence a
    wooden fence (it joins the others, and they it) and its gate a gate. Written after what came from Cyberpunk,
    whose generator writes tags of the game's too: a file of the same name there would be lost, so that stops."""
    for kind in ("block", "item"):
        for tag, ids in (("fences", [PICKET]), ("wooden_fences", [PICKET]), ("fence_gates", [PICKET + "_gate"])):
            path = os.path.join(DATA, f"minecraft/tags/{kind}", tag + ".json")
            if os.path.exists(path):
                raise SystemExit(f"gen_kit: the tag minecraft:{kind}/{tag} is already written: add the fence to it there")
            write(path, ours(*ids))


def room_tags():
    """The tags kit_rooms asks for beside CityWorld's pools (what a partition takes for a desk, the game's doors), each
    joined to the file of its name if Cyberpunk's generator or the kit has written one."""
    for path, ids in kit_rooms.TAGS.items():
        file = os.path.join(DATA, path + ".json")
        tag = json.load(open(file, encoding="utf-8")) if os.path.exists(file) else ours()
        write(file, dict(tag, values=tag["values"] + [v for v in ours(*ids)["values"] if v not in tag["values"]]))


# ---- a stairwell's stairs (2026-12-28) --------------------------------------------------------------------------
# Owner: "the metal fire escape steps aren't quite right for interior - model wise ok - just the look - need some
# nicer stairs for indoors." So these are the fire escape's stair again in three indoor finishes: its block class
# (block/RailStairBlock) and its shape, which is a whole stair (the grating's holes were only its picture), with
# pictures of the kit's own: the treads solid, the risers closed. CityWorld stands a tread and, BY NAME, its
# landing (<tread minus _stairs>_platform, Support/MaterialTags.stairPart): each has one, a whole block in its
# finish, the landing's floor its top. The handrails are the stair's own state (left, right), as the fire
# escape's: CityWorld stands a stair without them; a player gives it one with a Fire Escape Railing.
# stem, its name, the block the game's stair code takes its hardness from, its properties in KitBlocks, its tool
STAIRWELLS = [
    ("concrete", "Concrete", "SMOOTH_STONE", "road", None),    # the plain stairwell of an office or a block of flats
    ("terrazzo", "Terrazzo", "CALCITE", "road", None),         # a smarter lobby's
    ("carpeted", "Carpeted", "DARK_OAK_PLANKS", "timber", "axe"),  # flats: dark wood, a runner down the middle
]


def stairwell_rows():
    rows = []
    for stem, name, base, properties, tool in STAIRWELLS:
        rows += [dict(id=stem + "_stairs", name=name + " Stairs", make="own", tool=tool,
                      java=f'add("{stem}_stairs",\n                p -> new {B_}RailStairBlock('
                           f'Blocks.{base}.defaultBlockState(), p), KitBlocks::{properties});'),
                 dict(id=stem + "_platform", name=name + " Landing", make="own", tool=tool,
                      java=f'add("{stem}_platform", Block::new, KitBlocks::{properties});')]
    return rows


def stairwell_stairs():
    cyber_kit.modules()
    fe = sys.modules["fire_escape"]  # (Cyberpunk's scripts/cyber/fire_escape.py: the stair's shape and its states)
    t = block_texture
    for stem, _, _, _, _ in STAIRWELLS:
        bid = stem + "_stairs"
        textures = {"top": t(stem + "_tread"), "side": t(stem + "_side"), "bottom": t(stem + "_side"),
                    "riser": t(stem + "_riser"), "particle": t(stem + "_side")}
        for kind in ("", "_inner", "_outer"):
            # the fire escape's model, element for element, with a picture of its own on the faces that are risers:
            # the front of the low step, and what faces down the stair on the high one (a corner's too)
            m = json.loads(json.dumps(fe.own_shape("stairs" if not kind else kind[1:] + "_stairs", textures)))
            for i, element in enumerate(m["elements"]):
                for name, face in element["faces"].items():
                    if (name == "west" and i == 0) or (i and name in ("west", "north") and "cullface" not in face):
                        face["texture"] = "#riser"
            write(os.path.join(ASSETS, "models/block", bid + kind + ".json"), m)
        # the handrails: the fire escape's two models in this finish's rail
        for side in ("left", "right"):
            rail = t(stem + "_handrail")
            write(os.path.join(ASSETS, "models/block", f"{bid}_rail_{side}.json"),
                  {"parent": f"{MODID}:block/fire_escape_stairs_rail_{side}", "textures": {"i": rail, "particle": rail}})
        # the fire escape's states, but its pictures turn with the stair (no uvlock): a nosing has to stay a nosing
        parts = [{"when": dict(kv.split("=") for kv in key.split(",")),
                  "apply": {k: v for k, v in variant.items() if k != "uvlock"}}
                 for key, variant in fe.stairs_variants(f"{MODID}:block/{bid}").items()]
        for facing, y in (("east", 0), ("south", 90), ("west", 180), ("north", 270)):
            for side in ("left", "right"):
                parts.append({"when": {"facing": facing, "half": "bottom", "shape": "straight", side: "true"},
                              "apply": dict({"model": f"{MODID}:block/{bid}_rail_{side}"}, **({"y": y} if y else {}))})
        write(os.path.join(ASSETS, "blockstates", bid + ".json"), {"multipart": parts})
        # the landing: a whole block, its top the landing's floor
        bid = stem + "_platform"
        write(os.path.join(ASSETS, "models/block", bid + ".json"),
              {"parent": "minecraft:block/cube_bottom_top",
               "textures": {"top": t(stem + "_landing"), "bottom": t(stem + "_side"), "side": t(stem + "_side")}})
        write(os.path.join(ASSETS, "blockstates", bid + ".json"), {"variants": {"": {"model": f"{MODID}:block/{bid}"}}})


def stairwell_tags():
    """The new stairs join the game's stairs, as the fire escape's are in it: added to the file that came from
    Cyberpunk's generator (so this runs after from_cyberpunk)."""
    path = os.path.join(DATA, "minecraft/tags/block/stairs.json")
    tag = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {"replace": False, "values": []}
    tag["values"] += [f"{MODID}:{stem}_stairs" for stem, _, _, _, _ in STAIRWELLS if f"{MODID}:{stem}_stairs" not in tag["values"]]
    write(path, tag)


# ---- round three (2026-12-28 afternoon): a fuel pump and the strip lights ----------------------------------------
# The pictures of this round are drawn here, each by a function of its own, not in texture()'s long chain.

def picture(name, draw, size=(16, 16), folder=None):
    """Draws a block picture: draw(put, rnd) paints it, put(x, y, colour). Seeded by its name. Answers its id."""
    path = os.path.join(folder or os.path.join(ASSETS, "textures/block"), name + ".png")
    img = Image.new("RGBA", size, (0, 0, 0, 0))

    def put(x, y, c, a=255):
        if 0 <= x < size[0] and 0 <= y < size[1]:
            img.putpixel((int(x), int(y)), tuple(clamp(v) for v in c[:3]) + (a,))

    draw(put, random.Random("kit-" + name))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path)
    return f"{MODID}:block/{name}"


def pictures_inside():
    """Every model on disk, once all are written: a face that names no part of its picture shows the part that lies
    where the face lies in the cell, and a box that stands outside its cell (a sink's tap, a lamp over a checkout, the
    upper half of a two-high piece in the hand) then asks for what is beyond the picture's edge, which in the game is
    whatever picture lies beside it in the atlas. Such a face is given the part the next cell would show."""
    for folder, _, files in os.walk(os.path.join(ASSETS, "models")):
        for name in sorted(files):
            path = os.path.join(folder, name)
            m, changed = json.load(open(path, encoding="utf-8")), False
            for e in m.get("elements", []):
                for face, spec in e["faces"].items():
                    uv = list(spec.get("uv") or kit_rooms.face_uv(face, e["from"], e["to"]))
                    if min(uv) >= 0 and max(uv) <= 16:
                        continue
                    for a, b in ((0, 2), (1, 3)):
                        lo, hi = uv[a], uv[b]
                        if hi - lo > 16:
                            raise SystemExit(f"gen_kit: the model {name} has a {face} face longer than its picture: cut it in two")
                        by = 0 if lo >= 0 and hi <= 16 else 16 if hi <= 0 else -16 if lo >= 16 else -lo if lo < 0 else 16 - hi
                        uv[a], uv[b] = lo + by, hi + by
                    spec["uv"], changed = [round(v, 4) for v in uv], True
            if changed:
                write(path, m)


# ---- the fuel pump ----------------------------------------------------------------------------------------------
# Owner: "can we add a gas pump for petrol starions." A forecourt pump two blocks high (block/TallClutterBlock, as
# the vending machine from Cyberpunk is: a lower and an upper half, either broken takes both, placed only where
# two cells are free). It stands at the BACK of its cell, so two back to back on an island are one cabinet. Its
# facing is the side its display and its nozzle face. It dispenses nothing. No name, no mark, no company's colours
# with a name on them: a cream cabinet, a teal head with a pale band, figures made of plain bars.
PUMP = "gas_pump"
PUMP_BOX = (1, 5, 15, 16)  # x0, z0, x1, z1 of its box facing north, each half (TallClutterBlock's numbers)
PUMP_LIGHT = 5             # a forecourt's pump shows at night: about a computer's glow
# CityWorld's three gas station schematics, fitted out with it (data/<ns>/cityworld/schematic_fitout): where a pump
# stands (x, z, the way it faces; its lower half at y 1) and the cells cleared round it, all in the schematic's own
# coordinates. COPIED FROM CityWorld's own fit-outs for Ultimate Car Mod (ucm_gas_stop, ucm_polar_gas,
# ucm_g45station: a pump of two halves, as this is), and pump_fitouts() checks them against those files where
# CityWorld is checked out beside this repo. What is cleared, read from the schematics (2026-12-28):
#   gas_stop    each island is two columns of light grey wool three high (wool, wool, a slab) with a lever, a button
#               and a wall sign hung on each outer side: the wool becomes the pumps, the slab and what hung go
#   polar_gas   each pump is a fence post two high with a fence arm to either side of its top: the arms go
#   G45station  each island is nether brick with brick stairs on it and a lever on each outer side: the levers go
_STOP_ROWS = (6, 7, 11, 12, 19, 20, 24, 25)
PUMP_SITES = {
    "gas_stop": dict(
        schematic="gas_stop",
        pumps=[(x, z, facing) for z in _STOP_ROWS for x, facing in ((7, "west"), (8, "east"))],
        clear=[(x, y, z) for z in _STOP_ROWS for x, ys in ((6, (1, 2, 3)), (9, (1, 2, 3)), (7, (3,)), (8, (3,))) for y in ys]),
    "polar_gas": dict(
        schematic="polar_gas",
        pumps=[(1, 3, "east"), (1, 12, "east"), (7, 3, "west"), (7, 12, "east")],
        clear=[(x, 2, z) for x in (1, 7) for z in (2, 4, 11, 13)]),
    "g45station": dict(
        schematic="G45station",
        pumps=[(6, 7, "west"), (7, 7, "east"), (6, 8, "west"), (7, 8, "east")],
        clear=[(5, 1, 7), (8, 1, 7), (5, 1, 8), (8, 1, 8)]),
}
# Two files for one schematic: CityWorld applies fit-out files in the order of their ids and the later one wins a
# cell both name (worldgen/SchematicFitOuts.bind), and "cityworld_citykit:..." sorts after "cityworld:...". So with
# Ultimate Car Mod or Immersive Vehicles installed the kit's pump, which pumps nothing, would stand in place of
# theirs, which work. The kit's files therefore stand aside when a mod named here is loaded (NeoForge's own
# "neoforge:conditions", which it reads on every datapack registry file: CityWorld's fit-outs for those two mods
# are keyed on "car" and "mts"). Empty this list and the kit's pump wins everywhere.
PUMP_STANDS_ASIDE_FOR = ["car", "mts"]


def pump_rows():
    box_ = ", ".join(str(n) for n in PUMP_BOX)
    return [dict(id=PUMP, name="Fuel Pump", make="own", loot="lower",
                 java=f'add("{PUMP}", p -> new {B_}TallClutterBlock(p, {box_}),\n'
                      f'                p -> piece(p, MapColor.METAL, SoundType.METAL, {PUMP_LIGHT}));')]


def pump_pictures():
    cream, teal, dark = (224, 220, 204), (38, 132, 140), (38, 40, 44)

    def panel(colour, lines=()):
        def draw(put, rnd):
            for y in range(16):
                for x in range(16):
                    edge = x in (0, 15) or y in (0, 15)
                    put(x, y, shade(colour, (-22 if edge else 0) + rnd.randint(-3, 3)))
            for y in lines:
                for x in range(2, 14):
                    put(x, y, shade(colour, -34))
        return draw

    def front_lower(put, rnd):
        panel(cream)(put, rnd)
        for y in (3, 5, 7):  # a grille of three slots
            for x in range(4, 12):
                put(x, y, shade(cream, -70))
        for x in range(3, 13):  # the service door's seam, and its lock
            put(x, 10, shade(cream, -30))
        put(11, 12, (60, 60, 64))
        for x in range(16):  # a kick plate
            for y in (14, 15):
                put(x, y, (92, 94, 98))

    def front_upper(put, rnd):
        panel(cream)(put, rnd)
        for y in range(2, 13):  # the dark surround the display sits in
            for x in range(2, 14):
                put(x, y, shade(dark, 14 if x in (2, 13) or y in (2, 12) else 0))

    def display(put, rnd):
        # two rows of figures, each figure a block of plain bars (no number can be read: nothing is being sold),
        # a small square after each row where a unit would be, a dim row of three grade lamps under them
        for y in range(16):
            for x in range(16):
                put(x, y, (12, 16, 14))
        lit, dim = (150, 255, 170), (40, 86, 52)
        bars = {0: ((0, 0), (1, 0), (0, 1), (0, 2), (1, 2), (0, 3), (0, 4), (1, 4)),
                1: ((1, 0), (1, 1), (1, 2), (1, 3), (1, 4)),
                2: ((0, 0), (1, 0), (1, 1), (0, 2), (1, 2), (0, 3), (0, 4), (1, 4)),
                3: ((0, 0), (1, 0), (0, 1), (1, 1), (0, 2), (1, 2), (1, 3), (0, 4), (1, 4))}
        for row, y0 in enumerate((1, 8)):
            for n in range(4):
                for dx, dy in bars[(n * 3 + row * 2 + rnd.randrange(4)) % 4]:
                    put(1 + n * 3 + dx, y0 + dy, lit)
            put(14, y0 + 4, dim)
        for i, c in enumerate(((210, 60, 50), (230, 190, 60), (70, 190, 90))):
            put(3 + i * 4, 14, c)
            put(4 + i * 4, 14, c)

    def head(put, rnd):
        panel(teal)(put, rnd)
        for y in (4, 5):  # a pale band, no word on it (the head is five high: its sides show rows 2 to 7)
            for x in range(1, 15):
                put(x, y, shade((232, 236, 232), rnd.randint(-3, 3)))

    def flat(colour, jitter=4):
        def draw(put, rnd):
            for y in range(16):
                for x in range(16):
                    put(x, y, shade(colour, rnd.randint(-jitter, jitter)))
        return draw

    def nozzle(put, rnd):
        flat((36, 110, 60), 5)(put, rnd)  # a green grip
        for x in range(16):
            for y in (0, 1, 14, 15):
                put(x, y, (30, 30, 32))

    def hose(put, rnd):
        flat((24, 24, 26), 3)(put, rnd)
        for i in range(0, 16, 4):  # the hose's ribs, both ways (it is seen along and across)
            for j in range(16):
                put(i, j, (44, 44, 48))
                put(j, i, (44, 44, 48))

    return {"body": picture("gas_pump_body", panel(cream)), "front_lower": picture("gas_pump_front_lower", front_lower),
            "front_upper": picture("gas_pump_front_upper", front_upper), "display": picture("gas_pump_display", display),
            "head": picture("gas_pump_head", head), "bay": picture("gas_pump_bay", panel((112, 116, 122), (4, 8, 12))),
            "plinth": picture("gas_pump_plinth", flat((150, 150, 146), 7)), "nozzle": picture("gas_pump_nozzle", nozzle),
            "spout": picture("gas_pump_spout", flat((168, 172, 178), 5)), "hose": picture("gas_pump_hose", hose)}


def pump():
    """The pump's two halves, each drawn facing north (its display and its nozzle toward -z, its back at +z), and
    the two together for the hand."""
    tex = pump_pictures()
    x0, z0, x1, z1 = PUMP_BOX
    # the cabinet (its front a picture of its own), and beside it on the east the bay the nozzle hangs in
    lower = [box((x0, 0, z0, x1, 2, z1), "#plinth"),
             box((2, 2, 7, 12, 16, 16), "#body", north="#front_lower"),
             box((12, 2, 9, 14.5, 16, 16), "#bay"),
             # the nozzle, hung spout up in the bay's front, and the hose: down from its grip, round, and up the side
             box((12.5, 7, 7.5, 14, 12, 9), "#nozzle"), box((12.75, 12, 8, 13.75, 15, 9), "#spout"),
             box((13, 3, 8, 13.5, 7, 8.5), "#hose"), box((13.5, 3, 8, 15, 3.5, 8.5), "#hose"),
             box((14.5, 3, 8.5, 15, 3.5, 12), "#hose"), box((14.5, 3.5, 11.5, 15, 16, 12), "#hose")]
    upper = [box((2, 0, 7, 12, 9, 16), "#body", north="#front_upper"),
             box((12, 0, 9, 14.5, 9, 16), "#bay"),
             screen((3.5, 2.5, 6.9, 10.5, 8, 7), "#display", (0, 0, 16, 16)),
             # the head: a coloured panel a little wider than the cabinet, the pale band round it
             box((1.5, 9, 6, 15, 14, 16), "#head", up="#body", down="#body"),
             box((14.5, 0, 11.5, 15, 6.5, 12), "#hose"), box((14.5, 6.5, 11.5, 15, 7, 12), "#hose")]
    model2(PUMP + "_lower", tex, lower)
    model2(PUMP + "_upper", tex, upper)
    # in the hand: the two halves as one, small enough to be seen whole (a model may reach to 32)
    lifted = json.loads(json.dumps(upper))
    for element in lifted:
        element["from"][1] += 16
        element["to"][1] += 16
    small = lambda scale, rotation, shift: {"rotation": rotation, "translation": shift, "scale": [scale] * 3}
    model2(PUMP + "_inventory", tex, lower + lifted, display={
        "gui": small(0.37, [30, 225, 0], [0, -3.25, 0]), "ground": small(0.2, [0, 0, 0], [0, 2, 0]),
        "fixed": small(0.3, [0, 0, 0], [0, -4, 0]), "thirdperson_righthand": small(0.25, [75, 45, 0], [0, 2.5, 0]),
        "firstperson_righthand": small(0.3, [0, 45, 0], [0, 0, 0]), "firstperson_lefthand": small(0.3, [0, 225, 0], [0, 0, 0])})
    variants = {}
    for facing, rot in FACINGS:
        for half in ("lower", "upper"):
            variants[f"facing={facing},half={half}"] = dict({"model": f"{MODID}:block/{PUMP}_{half}"}, **({"y": rot} if rot else {}))
    write(os.path.join(ASSETS, "blockstates", PUMP + ".json"), {"variants": variants})


def pump_fitouts():
    """The three fit-out files, and where CityWorld is checked out beside this repo a check that each still says
    what CityWorld's own file for Ultimate Car Mod says (the same cells, the same facings)."""
    theirs = os.path.join(ROOT, "..", "CityWorld-ReForged", "src/main/resources/data/cityworld/cityworld/schematic_fitout")
    for name, site in PUMP_SITES.items():
        pumps = {(x, z): facing for x, z, facing in site["pumps"]}
        if os.path.isdir(theirs):
            its = json.load(open(os.path.join(theirs, f"ucm_{name}.json"), encoding="utf-8"))
            found, cleared = {}, set()
            for line in its["blocks"]:
                x, y, z = line["pos"]
                state = re.fullmatch(r"car:gas_station(_top)?\[facing=(\w+)\](\{.*\})?", line["block"])
                if state:
                    found[(x, y, z)] = state.group(2)
                elif line["block"] == "minecraft:air":
                    cleared.add((x, y, z))
                else:
                    raise SystemExit(f"gen_kit: CityWorld's ucm_{name} has a line this does not know: {line['block']}")
            mine = {(x, y, z): facing for (x, z), facing in pumps.items() for y in (1, 2)}
            if its["schematic"] != site["schematic"] or found != mine or cleared != set(site["clear"]):
                raise SystemExit(f"gen_kit: CityWorld's fit-out ucm_{name} is no longer what PUMP_SITES was copied from: "
                                 f"bring the copy up to date")
        blocks = []
        for (x, z), facing in pumps.items():
            for y, half in ((1, "lower"), (2, "upper")):
                blocks.append({"pos": [x, y, z], "block": f"{MODID}:{PUMP}[facing={facing},half={half}]"})
        blocks += [{"pos": list(cell), "block": "minecraft:air"} for cell in site["clear"]]
        out = {"schematic": site["schematic"]}
        if PUMP_STANDS_ASIDE_FOR:
            out["neoforge:conditions"] = [{"type": "neoforge:not", "value": {"type": "neoforge:mod_loaded", "modid": mod}}
                                          for mod in PUMP_STANDS_ASIDE_FOR]
        out["blocks"] = blocks
        write(os.path.join(DATA, MODID, "cityworld/schematic_fitout", f"citykit_{name}.json"), out)


# ---- the strip lights -------------------------------------------------------------------------------------------
# Owner: "can we have a flouresant strip light - a good one and a flickering broken one - we can use in office and
# shops - but mainly as a swap out for the end rods in the subways." One block class (block/StripLightBlock), two
# blocks: a tray the length of its cell with twin tubes, flat against a ceiling, a floor or a wall. The broken
# one's flicker is a moving PICTURE (its tube's .png.mcmeta): the block's state and its light never change, so the
# server ticks nothing and relights nothing. One of its tubes is dead, the other yellowed and cracked at one end.
# It comes in two timings, dealt by where it stands (two models in its blockstate), so a row of them does not
# blink as one. With "steady lights" on, its tube holds still (the still pictures written by strip_stills()).
STRIP, STRIP_BROKEN = "strip_light", "flickering_strip_light"
STRIP_LIGHT, STRIP_BROKEN_LIGHT = 15, 7
# the frames of a failing tube: 0 dim, 1 bright, 2 dark, 3 between; and how long each of a cycle lasts, in ticks:
# mostly dim, short bright flashes, a dark gap now and then. Two cycles of different lengths.
FLICKER = {
    "": [(0, 23), (1, 2), (0, 4), (1, 1), (2, 7), (0, 17), (3, 2), (1, 3), (0, 2), (2, 3), (1, 1), (0, 31), (2, 11),
         (3, 1), (1, 2), (0, 9)],
    "_b": [(0, 11), (2, 4), (1, 1), (0, 29), (1, 2), (3, 1), (0, 6), (1, 1), (2, 13), (0, 19), (1, 3), (0, 3), (1, 1),
           (0, 37), (2, 2), (3, 2)],
}


def strip_rows():
    return [dict(id=bid, name=name, make="own",
                 java=f'add("{bid}", {B_}StripLightBlock::new, p -> strip(p, {light}));')
            for bid, name, light in ((STRIP, "Strip Light", STRIP_LIGHT),
                                     (STRIP_BROKEN, "Flickering Strip Light", STRIP_BROKEN_LIGHT))]


def _tube(put, y0, glass, ends, yellow=None, crack=False):
    """One frame of a tube's picture at row y0: the same down every row (a face shows whichever rows it likes),
    its length along x: `glass` its colour, `ends` the dark of its two caps, `yellow` the stain toward its east
    end, `crack` a break in the glass there."""
    for y in range(16):
        for x in range(16):
            c = glass
            if yellow and x >= 10:
                c = mix(glass, yellow, (x - 9) / 6.0)
            if x in (0, 15):
                c = ends
            elif x in (1, 14):
                c = mix(c, ends, 0.45)
            if crack and (x, y % 4) in ((12, 0), (12, 1), (13, 1), (13, 2), (12, 3)):
                c = (22, 20, 18)
            put(x, y0 + y, c)


# a failing tube's four frames: its glass, and the stain at its end, in each
_FAILING = [((150, 146, 122), (118, 96, 44)), ((255, 250, 226), (236, 200, 110)), ((62, 60, 54), (52, 44, 28)),
            ((206, 200, 170), (176, 146, 74))]


def strip_pictures():
    def tray(put, rnd):
        for y in range(16):
            for x in range(16):
                put(x, y, shade((186, 188, 192), (-20 if x in (0, 15) or y in (0, 15) else 0) + rnd.randint(-3, 3)))

    def lit(put, rnd):
        _tube(put, 0, (250, 252, 255), (176, 178, 184))

    def dead(put, rnd):
        _tube(put, 0, (112, 114, 116), (40, 38, 36), yellow=(58, 54, 46))

    def failing(put, rnd):
        for i, (glass, stain) in enumerate(_FAILING):
            _tube(put, i * 16, glass, (48, 44, 38), yellow=stain, crack=True)

    out = {"tray": picture("strip_tray", tray), "tube": picture("strip_tube", lit), "dead": picture("strip_tube_dead", dead)}
    for timing, frames in FLICKER.items():
        name = "flickering_strip_tube" + timing
        out["failing" + timing] = picture(name, failing, size=(16, 16 * len(_FAILING)))
        write(os.path.join(ASSETS, "textures/block", name + ".png.mcmeta"),
              {"animation": {"frames": [{"index": index, "time": time} for index, time in frames]}})
    return out


def strip_stills():
    """For the steady-lights choice (client/ClientOptions): the failing tube's picture as one still frame, its dim
    one, in the resource pack that is laid over the mod's while the choice is on. A picture there has no
    animation of its own, so the tube holds still. (Written after what came from Cyberpunk, whose pack this is.)"""
    pack = os.path.join(RES, "resourcepacks/steady_lights")
    if not os.path.exists(os.path.join(pack, "pack.mcmeta")):
        raise SystemExit("gen_kit: the steady-lights pack is not there for the strip light's still picture")
    glass, stain = _FAILING[0]
    for timing in FLICKER:
        picture("flickering_strip_tube" + timing, lambda put, rnd: _tube(put, 0, glass, (48, 44, 38), yellow=stain, crack=True),
                folder=os.path.join(pack, "assets", MODID, "textures/block"))


def strip_lights():
    """The fitting drawn ON A FLOOR with its tubes along x (east-west), its east end the failing tube's stained
    one; the blockstate lays it by face and facing. On a floor or a ceiling the tube runs along the facing's axis,
    its east end toward the facing; on a wall it lies level, the wall behind it (the side the facing points from)."""
    tex = strip_pictures()

    def tube(z0, picture_key, glows):
        b = (0.75, 1, z0, 15.25, 2.5, z0 + 1.5)
        # (every long face shows the picture's columns where they are along the tube: the north face, which the
        # game lays mirrored, is given its picture the other way round)
        along, back = [b[0], 0, b[3], 1.5], [b[3], 0, b[0], 1.5]
        e = {"from": list(b[:3]), "to": list(b[3:]),
             "faces": {"up": {"texture": picture_key, "uv": along}, "down": {"texture": picture_key, "uv": along},
                       "south": {"texture": picture_key, "uv": along}, "north": {"texture": picture_key, "uv": back}}}
        if glows:  # full-bright whatever the light about it, as the kit's screens and the street light's lens are
            e["light_emission"] = 15
            e["shade"] = False
        return e

    fitting = [box((0, 0, 5, 16, 0.75, 11), "#tray"),                                   # the tray, on what it is fixed to
               box((0, 0.75, 5.5, 0.75, 2.5, 10.5), "#tray"), box((15.25, 0.75, 5.5, 16, 2.5, 10.5), "#tray"),  # the two lamp holders
               box((0.75, 0.75, 7.5, 15.25, 1.5, 8.5), "#tray")]                        # the ballast's cover, between the tubes
    model2(STRIP, {"tray": tex["tray"], "tube": tex["tube"]}, fitting + [tube(5.75, "#tube", True), tube(8.75, "#tube", True)])
    for timing in FLICKER:
        model2(STRIP_BROKEN + timing, {"tray": tex["tray"], "tube": tex["failing" + timing], "dead": tex["dead"]},
               fitting + [tube(5.75, "#tube", True), tube(8.75, "#dead", False)])
    head = {"east": 0, "south": 90, "west": 180, "north": 270}  # the turn that lays the model's east end that way
    for bid, models in ((STRIP, [STRIP]), (STRIP_BROKEN, [STRIP_BROKEN + timing for timing in FLICKER])):
        variants = {}
        for face, x in (("floor", 0), ("ceiling", 180), ("wall", 90)):
            for facing, rot in FACINGS:
                # (a floor fitting turned a quarter over about x stands against the wall to the south, so out of
                # it to the north: a wall's own turn is the facing's, as a button's)
                y = rot if face == "wall" else head[facing]
                turn = dict(**({"x": x} if x else {}), **({"y": y} if y else {}))
                each = [dict({"model": f"{MODID}:block/{m}"}, **turn) for m in models]
                variants[f"face={face},facing={facing}"] = each[0] if len(each) == 1 else each
        write(os.path.join(ASSETS, "blockstates", bid + ".json"), {"variants": variants})


# the families' rows, in the creative tab: the road signs after the spike's sign, the roofs and the stairs after
# the kit's own furniture (and before what came from Cyberpunk), the garden's and the stairwells' after them,
# then the fuel pump and the strip lights
_after = [b["id"] for b in BLOCKS].index("road_sign") + 1
BLOCKS[_after:_after] = sign_rows()
BLOCKS += roof_rows() + stair_rows() + garden_rows() + stairwell_rows() + pump_rows() + strip_rows()
BLOCKS += kit_rooms.ROWS  # (kitchens, bathrooms, shops, offices: scripts/kit_rooms.py)
ITEM_MODEL.update(kit_rooms.ITEM_MODELS)
ITEM_MODEL[PICKET] = PICKET + "_inventory"
ITEM_MODEL[PUMP] = PUMP + "_inventory"
# (what two of them are in the hand)
ITEM_MODEL.update({r["stem"] + "_top_roof": r["stem"] + "_top_roof_ns" for r in ROOFS})  # a ridge, running east-west
ITEM_MODEL.update({b["id"]: b["id"] + "_side" for b in BLOCKS if b["id"].endswith("_balcony")})  # one edge's rail


# ---- which tool digs what --------------------------------------------------------------------------------------
# A pickaxe digs everything (metal, stone, glass, and the kit's own furniture as the spike had it) but what is
# listed here: an axe for wood, cardboard and a sofa's frame, a shovel for sand, and a bag of rubbish has no right
# tool. (Cyberpunk tags every block of its own for the pickaxe.)
AXE = (["crate_stack", "cardboard_boxes", "flattened_cardboard", "worn_sofa", "leather_sofa", "black_leather_sofa"]
       + [b["id"] for b in BLOCKS if b.get("tool") == "axe"])  # (and the kit's own woodwork: its rows say so)
SHOVEL = ["raked_sand"]
BY_HAND = ["rubbish_bags"]


def tool_tags(blocks):
    tools = {"pickaxe": [], "axe": [], "shovel": []}
    for bid in blocks:
        if bid not in BY_HAND:
            tools["axe" if bid in AXE else "shovel" if bid in SHOVEL else "pickaxe"].append(bid)
    for tool, ids in tools.items():
        if ids:
            write(os.path.join(DATA, f"minecraft/tags/block/mineable/{tool}.json"), ours(*ids))


# the sofas, the kit's own and Cyberpunk's: CityWorld re-derives each one's shape once a run of them stands
SOFAS = ("sofa", "worn_sofa", "leather_sofa", "black_leather_sofa")

# ---- the Java registry -----------------------------------------------------------------------------------------

def java_line(b):
    bid, make = b["id"], b["make"]
    if "java" in b:  # (a family's row: its own statement)
        return "        " + b["java"]
    if make == "kerb":
        return (f'        add("{bid}", com.sablednah.cityworldcitykit.block.KerbBlock::new,\n'
                f'                p -> piece(p, MapColor.STONE, SoundType.STONE, 0));')
    if make == "slab":
        return f'        add("{bid}", SlabBlock::new, KitBlocks::road);'
    if make == "cube":
        return f'        add("{bid}", Block::new, KitBlocks::road);'
    if make == "mark":
        return f'        add("{bid}", com.sablednah.cityworldcitykit.block.RoadMarkBlock::new, KitBlocks::road);'
    if make == "lamp":
        return (f'        add("{bid}", com.sablednah.cityworldcitykit.block.LampPostBlock::new,\n'
                f'                p -> piece(p, MapColor.METAL, SoundType.METAL, 0)\n'
                f'                        .lightLevel(com.sablednah.cityworldcitykit.block.LampPostBlock::light));')
    if make == "sign":
        return (f'        add("{bid}", com.sablednah.cityworldcitykit.block.RoadSignBlock::new,\n'
                f'                p -> piece(p, MapColor.METAL, SoundType.METAL, 0));')
    if make == "sofa":
        return f'        sofa("{bid}", {b.get("light", 0)}, {b["seat"]}, {", ".join(str(n) for n in b["box"])});'
    colour, sound = FEEL[b["feel"]]
    numbers = ", ".join(str(n) for n in b["box"])
    cls = {"piece": "ClutterBlock", "seat": "SeatBlock", "atm": "AtmBlock"}[make]
    if make == "seat":
        numbers += f", {b['seat']}"
    return (f'        add("{bid}", p -> new com.sablednah.cityworldcitykit.block.{cls}(p, {numbers}),\n'
            f'                p -> piece(p, MapColor.{colour}, SoundType.{sound}, {b.get("light", 0)}));')


def java_blocks(brought):
    """KitBlocks.java: the kit's own blocks, then what came from Cyberpunk ({id: its statement}, in tab order)."""
    lines = "\n".join(java_line(b) for b in BLOCKS)
    lines += "\n        // ---- from CityWorld: Cyberpunk (scripts/cyber_kit.py), in its creative tab's order\n"
    lines += "\n".join("        " + statement for statement in brought.values())
    write(os.path.join(JAVA, "KitBlocks.java"), f'''package com.sablednah.cityworldcitykit;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Function;
import java.util.function.Supplier;
import java.util.function.UnaryOperator;

import net.minecraft.world.item.DoubleHighBlockItem;
import net.minecraft.world.level.ItemLike;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.FenceBlock;
import net.minecraft.world.level.block.FenceGateBlock;
import net.minecraft.world.level.block.IronBarsBlock;
import net.minecraft.world.level.block.SlabBlock;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.TransparentBlock;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.properties.BlockSetType;
import net.minecraft.world.level.block.state.properties.NoteBlockInstrument;
import net.minecraft.world.level.block.state.properties.WoodType;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * GENERATED by scripts/gen_kit.py: do not edit, change its tables and re-run. Every block of the mod, each with its
 * item: the kit's own (the script's BLOCKS table), then the ones that came from CityWorld: Cyberpunk (the DECISIONS
 * table of scripts/cyber_kit.py, registered as that mod registers them). Which block goes where in a city is the
 * datapack's business (data/cityworld/tags/block/..., the spawn files), not this class's.
 */
public final class KitBlocks {{

    private KitBlocks() {{
    }}

    public static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(CityKitMod.MODID);
    public static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(CityKitMod.MODID);
    /** Every block, in registration order. */
    public static final List<DeferredBlock<? extends Block>> ALL = new ArrayList<>();
    /** Everything with an item, in the creative tab's order (the blocks, and the cable spool among them). */
    public static final List<Supplier<? extends ItemLike>> TAB = new ArrayList<>();
    /** Storage pieces (cabinets, lockers): the bin's block entity takes them as its own (CityKitMod). */
    public static final List<DeferredBlock<? extends Block>> STORAGE = new ArrayList<>();
    /** The brackets a slung cable, a string of lights and a line of banners hang from (their block entity type). */
    public static DeferredBlock<com.sablednah.cityworldcitykit.block.CableBracketBlock> CABLE_BRACKET, FESTOON_BRACKET,
            BANNER_BRACKET;
    /** The bins: their block entity type names them. */
    public static DeferredBlock<com.sablednah.cityworldcitykit.block.DumpsterBlock> DUMPSTER;
    public static DeferredBlock<com.sablednah.cityworldcitykit.block.BinBlock> GARBAGE_CAN;
    /** The fire escape's rail: a grate takes one on its edge (block/GrateBlock). */
    public static DeferredBlock<IronBarsBlock> FIRE_ESCAPE_RAILING;

    private static <B extends Block> DeferredBlock<B> add(String id, Function<BlockBehaviour.Properties, B> make,
            UnaryOperator<BlockBehaviour.Properties> properties) {{
        DeferredBlock<B> block = BLOCKS.registerBlock(id, make, properties);
        ITEMS.registerSimpleBlockItem(id, block);
        ALL.add(block);
        TAB.add(block);
        return block;
    }}

    /** A piece of street clutter with a front (block/ClutterBlock), its box given facing north. */
    private static void clutter(String id, int light, double x0, double y0, double z0, double x1, double y1, double z1) {{
        add(id, p -> new com.sablednah.cityworldcitykit.block.ClutterBlock(p, x0, y0, z0, x1, y1, z1),
                p -> piece(p, MapColor.METAL, SoundType.METAL, light));
    }}

    /** A chair or a stool: a piece with a front, sat on by using it, `seat` sixteenths up. */
    private static void seat(String id, int light, double seat, double x0, double y0, double z0, double x1, double y1, double z1) {{
        add(id, p -> new com.sablednah.cityworldcitykit.block.SeatBlock(p, x0, y0, z0, x1, y1, z1, seat),
                p -> piece(p, MapColor.METAL, SoundType.METAL, 0));
    }}

    /** A sofa: a seat that joins its neighbours and turns a corner. */
    private static void sofa(String id, int light, double seat, double x0, double y0, double z0, double x1, double y1, double z1) {{
        add(id, p -> new com.sablednah.cityworldcitykit.block.SofaBlock(p, x0, y0, z0, x1, y1, z1, seat),
                p -> p.mapColor(MapColor.WOOL).strength(1.0F, 2.0F).sound(SoundType.WOOL).noOcclusion());
    }}

    /** A cabinet or a locker: it opens, and holds what a bin holds. */
    private static void storage(String id, int light, double x0, double y0, double z0, double x1, double y1, double z1) {{
        STORAGE.add(add(id, p -> new com.sablednah.cityworldcitykit.block.StorageBlock(p, x0, y0, z0, x1, y1, z1),
                p -> p.mapColor(MapColor.METAL).strength(2.0F, 5.0F).sound(SoundType.METAL).noOcclusion()));
    }}

    /** A door of glass in a metal frame, opened by hand (a copper door's set: it is no iron door). Its item stands both halves. */
    private static void door(String id) {{
        DeferredBlock<DoorBlock> block = BLOCKS.registerBlock(id, p -> new DoorBlock(BlockSetType.COPPER, p),
                p -> p.mapColor(MapColor.NONE).strength(1.5F).sound(SoundType.GLASS).noOcclusion()
                        .pushReaction(PushReaction.DESTROY));
        TAB.add(ITEMS.registerItem(id, p -> new DoubleHighBlockItem(block.get(), p.useBlockDescriptionPrefix())));
        ALL.add(block);
    }}

    /** A toilet cubicle's door: the game's door, of a kind a hand opens (a wooden door's set). Its item stands both halves. */
    private static void stallDoor(String id, MapColor colour) {{
        DeferredBlock<DoorBlock> block = BLOCKS.registerBlock(id, p -> new DoorBlock(BlockSetType.BIRCH, p),
                p -> p.mapColor(colour).strength(1.5F).noOcclusion().pushReaction(PushReaction.DESTROY));
        TAB.add(ITEMS.registerItem(id, p -> new DoubleHighBlockItem(block.get(), p.useBlockDescriptionPrefix())));
        ALL.add(block);
    }}

    /** A cell's door of bars: the game's iron door in all but its look, so only a signal opens it. Its item stands both halves. */
    private static void cellDoor(String id) {{
        DeferredBlock<DoorBlock> block = BLOCKS.registerBlock(id, p -> new DoorBlock(BlockSetType.IRON, p),
                p -> p.mapColor(MapColor.METAL).strength(5.0F).requiresCorrectToolForDrops().noOcclusion().pushReaction(PushReaction.DESTROY));
        TAB.add(ITEMS.registerItem(id, p -> new DoubleHighBlockItem(block.get(), p.useBlockDescriptionPrefix())));
        ALL.add(block);
    }}

    /** Ironwork that is not a whole block: a fire escape's parts, a metal fence. It wants a pickaxe. */
    private static BlockBehaviour.Properties iron(BlockBehaviour.Properties p) {{
        return p.mapColor(MapColor.METAL).strength(3.0F, 6.0F).sound(SoundType.METAL).noOcclusion().requiresCorrectToolForDrops();
    }}

    /** A ladder: it comes away when a piston pushes it, as the game's does. */
    private static BlockBehaviour.Properties ladder(BlockBehaviour.Properties p) {{
        return p.mapColor(MapColor.METAL).strength(1.5F).sound(SoundType.METAL).noOcclusion().pushReaction(PushReaction.DESTROY);
    }}

    /** A road block: as hard as stone, and it wants a pickaxe. */
    private static BlockBehaviour.Properties road(BlockBehaviour.Properties p) {{
        return p.mapColor(MapColor.STONE).strength(1.8F, 6.0F).sound(SoundType.STONE).requiresCorrectToolForDrops();
    }}

    /** Indoor woodwork that is not a whole block (stairs, banisters, landings): an axe's. */
    private static BlockBehaviour.Properties joinery(BlockBehaviour.Properties p) {{
        return p.mapColor(MapColor.WOOD).strength(2.0F, 3.0F).sound(SoundType.WOOD).noOcclusion();
    }}

    /** Woodwork that is a stair or a whole block (a carpeted stair and its landing): an axe's. */
    private static BlockBehaviour.Properties timber(BlockBehaviour.Properties p) {{
        return p.mapColor(MapColor.WOOD).strength(2.0F, 3.0F).sound(SoundType.WOOD);
    }}

    /** A painted wooden fence and its gate: what the game gives its own wooden fences. */
    private static BlockBehaviour.Properties paling(BlockBehaviour.Properties p) {{
        return p.mapColor(MapColor.SNOW).forceSolidOn().instrument(NoteBlockInstrument.BASS).strength(2.0F, 3.0F)
                .sound(SoundType.WOOD).ignitedByLava();
    }}

    /** A strip light: a slim fitting that is walked through and comes away at a touch, giving so much light. */
    private static BlockBehaviour.Properties strip(BlockBehaviour.Properties p, int light) {{
        return p.mapColor(MapColor.METAL).strength(0.3F).sound(SoundType.GLASS).noCollision().noOcclusion()
                .lightLevel(s -> light).pushReaction(PushReaction.DESTROY);
    }}

    /** A piece that is not a whole block (it hides nothing behind it), giving so much light. */
    private static BlockBehaviour.Properties piece(BlockBehaviour.Properties p, MapColor colour, SoundType sound, int light) {{
        return p.mapColor(colour).strength(1.5F, 4.0F).sound(sound).noOcclusion().lightLevel(s -> light);
    }}

    static {{
{lines}
    }}
}}
''')


# ---- the car ---------------------------------------------------------------------------------------------------
# The body is CityWorld: Cyberpunk's Commuter hover car as it was delivered (art/models/commuter: a Blockbench
# project and its Java export for the body and for the glass, and a paint). This reads the two exports' mesh (the
# statements of createBodyLayer, nothing else of the class), checks every statement is one model part and its
# boxes and nothing more, takes off the four lift pads, sets apart the faces that lie on one plane, and adds four
# wheels. The reading and the setting apart are Cyberpunk's scripts/cars.py.

NUM = r"-?\d+(?:\.\d+)?F"
BOX = rf"\.texOffs\(\d+, \d+\)(?:\.mirror\(\))?\.addBox\({NUM}, {NUM}, {NUM}, {NUM}, {NUM}, {NUM}, new CubeDeformation\({NUM}\)\)(?:\.mirror\(false\))?"
POSE = rf"PartPose\.(?:ZERO|offset\({NUM}, {NUM}, {NUM}\)|offsetAndRotation\({NUM}, {NUM}, {NUM}, {NUM}, {NUM}, {NUM}\))"
PART = re.compile(rf'PartDefinition \w+ = \w+\.addOrReplaceChild\("\w+", CubeListBuilder\.create\(\)(?:{BOX})+, {POSE}\);')
# a lift pad: the hover car's four feet, where the wheels go
PAD = re.compile(rf"\.texOffs\(202, 62\)\.addBox\({NUM}, -4\.0F, {NUM}, 6\.0F, 3\.0F, 12\.0F, new CubeDeformation\(0\.0F\)\)")


def mesh(path):
    """The statements between the root and the return of an export's createBodyLayer, and its texture's size."""
    text = open(path, encoding="utf-8").read()
    m = re.search(r"PartDefinition partdefinition = meshdefinition\.getRoot\(\);(.*?)return LayerDefinition\.create\(meshdefinition, (\d+), (\d+)\);", text, re.S)
    if not m:
        raise SystemExit(f"{path}: no createBodyLayer body found")
    parts = [re.sub(r"\s+\.", ".", " ".join(s.split())) + ";" for s in m.group(1).split(";") if s.strip()]
    for part in parts:
        if not PART.fullmatch(part):
            raise SystemExit(f"{path}: not a plain model part, refused:\n  {part[:200]}")
    return parts, int(m.group(2)), int(m.group(3))


# Two boxes that end on the same plane, facing the same way, where one overlaps the other: the game cannot tell
# which is in front, and the place flickers. Every such pair is found, body and glass together since both are
# drawn, and the boxes are given levels so that no two of a pair share one; a box's level is how far it is puffed
# out all round (a model box's own "deformation", which moves its faces and not its picture). The biggest boxes
# stay as drawn: it is the trim laid on them that comes forward.

STEP = 0.08
BOXES = re.compile(rf"\.addBox\(({NUM}), ({NUM}), ({NUM}), ({NUM}), ({NUM}), ({NUM}), new CubeDeformation\(({NUM})\)\)")
HEAD = re.compile(r'PartDefinition (\w+) = (\w+)\.addOrReplaceChild\(')
POSED = re.compile(rf"PartPose\.(ZERO|offset|offsetAndRotation)(?:\(([^)]*)\))?\);$")


def _f(text):
    return float(text.rstrip("F"))


def _rot(v, rx, ry, rz):
    """A part's turn as the game makes it: about x, then y, then z."""
    x, y, z = v
    y, z = y * math.cos(rx) - z * math.sin(rx), y * math.sin(rx) + z * math.cos(rx)
    x, z = x * math.cos(ry) + z * math.sin(ry), -x * math.sin(ry) + z * math.cos(ry)
    x, y = x * math.cos(rz) - y * math.sin(rz), x * math.sin(rz) + y * math.cos(rz)
    return (x, y, z)


def _faces(parts):
    """Every box of a layer's statements, as (statement, which box of it, its volume, its six faces in the model's
    own space): a face is its outward way and its four corners."""
    poses, out = {"partdefinition": ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0), None)}, []
    for n, part in enumerate(parts):
        name, parent = HEAD.match(part).groups()
        kind, args = POSED.search(part).groups()
        nums = [_f(a) for a in args.split(", ")] if args else []
        poses[name] = (tuple(nums[:3]) if nums else (0.0, 0.0, 0.0), tuple(nums[3:6]) if len(nums) > 3 else (0.0, 0.0, 0.0), parent)

        def placed(v, part_name=name):
            while part_name is not None:
                off, rot, up = poses[part_name]
                v = tuple(a + b for a, b in zip(_rot(v, *rot), off))
                part_name = up
            return v

        def way(v, part_name=name):
            while part_name is not None:
                _, rot, up = poses[part_name]
                v = _rot(v, *rot)
                part_name = up
            return v

        for k, m in enumerate(BOXES.finditer(part)):
            x, y, z, w, h, d = (_f(g) for g in m.groups()[:6])
            lo, hi = (x, y, z), (x + w, y + h, z + d)
            faces = []
            for axis in range(3):
                for sign, at in ((-1, lo[axis]), (1, hi[axis])):
                    u, v = [a for a in range(3) if a != axis]
                    corners = []
                    for cu, cv in ((lo[u], lo[v]), (hi[u], lo[v]), (hi[u], hi[v]), (lo[u], hi[v])):
                        p = [0.0, 0.0, 0.0]
                        p[axis], p[u], p[v] = at, cu, cv
                        corners.append(placed(tuple(p)))
                    normal = [0.0, 0.0, 0.0]
                    normal[axis] = sign
                    faces.append((way(tuple(normal)), corners))
            out.append((n, k, w * h * d, faces))
    return out


def _overlap(a, b, normal):
    """The area two flat four-cornered faces on one plane share (the one clipped by the other's edges)."""
    drop = max(range(3), key=lambda i: abs(normal[i]))
    flat = lambda pts: [tuple(p[i] for i in range(3) if i != drop) for p in pts]
    poly, clip = flat(a), flat(b)
    area = lambda pts: sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts))) / 2
    if area(clip) < 0:
        clip = clip[::-1]
    for i in range(len(clip)):
        (x0, y0), (x1, y1) = clip[i], clip[(i + 1) % len(clip)]
        inside = lambda p: (x1 - x0) * (p[1] - y0) - (y1 - y0) * (p[0] - x0) >= -1e-9
        cut = []
        for j in range(len(poly)):
            p, q = poly[j], poly[(j + 1) % len(poly)]
            if inside(p) != inside(q):
                t = ((x1 - x0) * (p[1] - y0) - (y1 - y0) * (p[0] - x0)) / (((y1 - y0) * (q[0] - p[0]) - (x1 - x0) * (q[1] - p[1])) or 1e-12)
                cut.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
            if inside(q):
                cut.append(q)
        poly = cut
        if len(poly) < 3:
            return 0.0
    return abs(area(poly))


def apart(layers):
    """The layers' statements with their boxes puffed apart, and how many pairs were on one plane."""
    boxes = [(li, n, k, vol, faces) for li, parts in enumerate(layers) for n, k, vol, faces in _faces(parts)]
    clash = {i: set() for i in range(len(boxes))}
    pairs = 0
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            hit = False
            for na, ca in boxes[i][4]:
                for nb, cb in boxes[j][4]:
                    if sum(x * y for x, y in zip(na, nb)) < 0.9999:
                        continue  # not facing the same way
                    if abs(sum(n * (p - q) for n, p, q in zip(na, ca[0], cb[0]))) > 0.002:
                        continue  # not on one plane
                    if _overlap(ca, cb, na) > 0.01:
                        hit = True
            if hit:
                clash[i].add(j)
                clash[j].add(i)
                pairs += 1
    level = {}
    for i in sorted(clash, key=lambda i: -boxes[i][3]):  # the biggest first: they keep the lowest levels
        taken = {level[j] for j in clash[i] if j in level}
        level[i] = next(l for l in range(len(boxes)) if l not in taken)
    out = [list(parts) for parts in layers]
    for i, (li, n, k, vol, faces) in enumerate(boxes):
        if level[i]:
            seen = [-1]

            def puff(m, k=k, lvl=level[i], seen=seen):
                seen[0] += 1
                return m.group(0) if seen[0] != k else m.group(0)[:m.group(0).rindex("new CubeDeformation(")] + f"new CubeDeformation({lvl * STEP:.2f}F))"
            out[li][n] = BOXES.sub(puff, out[li][n])
    return out, pairs, max(level.values(), default=0)


# The wheels. Each is a part of its own at its axle, so the model turns it (client/CarModel finds them by these
# names): four slabs through the axle, an eighth of a turn apart, which together are an eight-sided wheel four
# pixels from axle to flat. In model pixels, the car's nose toward -z and y downward from 24 at the ground: the
# axle is a little over four pixels up, so a corner of the wheel just clears the road as it comes round.
WHEELS = {"wheel_front_left": (15.5, -22.0), "wheel_front_right": (-15.5, -22.0),
          "wheel_rear_left": (15.5, 26.0), "wheel_rear_right": (-15.5, 26.0)}
WHEEL_AXLE_UP = 4.4
# what is driven: an entity, and an item that stands one
DRIVEN = ("car", "van")
# where the wheel's picture is put in the body's: a patch its layout leaves free (the delivered README: "The
# reserved patch is unused by all body geometry", 128 by 64 at 128, 192)
WHEEL_UV = (128, 192)


def wheel_parts(at=WHEEL_UV):
    out = []
    u, v = at
    for name, (x, z) in WHEELS.items():
        slabs = []
        for i in range(4):
            # (each slab a hair bigger than the last: their side faces lie on one plane, and would flicker)
            slab = (f'CubeListBuilder.create().texOffs({u}, {v}).addBox(-2.0F, -1.65F, -4.0F, 4.0F, 3.3F, 8.0F, '
                    f'new CubeDeformation({i * 0.02:.2f}F))')
            if i == 0:
                out.append(f'PartDefinition {name} = partdefinition.addOrReplaceChild("{name}", {slab}, '
                           f'PartPose.offset({x}F, {24 - WHEEL_AXLE_UP}F, {z}F));')
            else:
                slabs.append(f'PartDefinition {name}_{i} = {name}.addOrReplaceChild("slab_{i}", {slab}, '
                             f'PartPose.offsetAndRotation(0.0F, 0.0F, 0.0F, {i * math.pi / 4:.4f}F, 0.0F, 0.0F));')
        out += slabs
    return out


def wheel_texture():
    """A slab's picture, laid out as the game unwraps a box 4 wide, 3.3 high and 8 long: the two long sides are
    the wheel's faces (a pale hub in the middle of each), everything else is tread."""
    rnd = random.Random("kit-wheel")
    img = Image.new("RGBA", (24, 12), (0, 0, 0, 255))
    for y in range(12):
        for x in range(24):
            img.putpixel((x, y), shade((26, 26, 28), rnd.randint(-4, 4) - (6 if (x + y) % 3 == 0 else 0)) + (255,))
    for side in (0, 12):  # the two faces: at 0 and at 12 across, 8 down
        for y in range(8, 12):
            for x in range(2, 6):
                img.putpixel((side + x, y), ((176, 178, 184) if x in (3, 4) else (120, 122, 128)) + (255,))
    return img


def car():
    body, bw, bh = mesh(os.path.join(CAR_ART, "HoverEverydayModel.java"))
    glass, gw, gh = mesh(os.path.join(CAR_ART, "HoverEverydayGlassModel.java"))
    body[0], pads = PAD.subn("", body[0])
    if pads != 4:
        raise SystemExit(f"gen_kit: the car's body has {pads} lift pads to take off, not 4: the export has changed")
    (body, glass), pairs, levels = apart([body, glass])
    body += wheel_parts()
    out = ['package com.sablednah.cityworldcitykit.client;', '',
           'import net.minecraft.client.model.geom.PartPose;',
           'import net.minecraft.client.model.geom.builders.CubeDeformation;',
           'import net.minecraft.client.model.geom.builders.CubeListBuilder;',
           'import net.minecraft.client.model.geom.builders.LayerDefinition;',
           'import net.minecraft.client.model.geom.builders.MeshDefinition;',
           'import net.minecraft.client.model.geom.builders.PartDefinition;', '',
           '/**',
           ' * GENERATED by scripts/gen_kit.py from the Blockbench exports in art/models/commuter: do not edit. The car\'s',
           ' * meshes: its body (the hover car\'s, its lift pads off and four wheels on) and its glass; and the van\'s, which',
           ' * are the parked van\'s boxes (scripts/car_blocks.py) with the same wheels.',
           ' */', '@SuppressWarnings("unused")', 'public final class CarMeshes {', '',
           '    private CarMeshes() {', '    }']
    # (the van: the parked one's boxes, so the two are one van; its paints are sheets laid out alike)
    skin = Image.open(os.path.join(CAR_ART, "hover_everyday_red.png")).convert("RGBA")
    skin.paste(wheel_texture(), WHEEL_UV)
    clear = Image.open(os.path.join(CAR_ART, "hover_everyday_glass.png")).convert("RGBA")
    shell = (car_blocks.from_mesh(body, skin, sys.modules[__name__]) + car_blocks.from_mesh(glass, clear, sys.modules[__name__], True))
    vans = car_blocks.van(shell)[0]
    van, (vw, vh), painted, (wheel_at,) = car_blocks.entity_layer(vans, False, [wheel_texture().size])
    panes, (pw, ph), paned, _ = car_blocks.entity_layer(vans[:1], True)
    van += wheel_parts(wheel_at)
    for name, parts, w, h in (("body", body, bw, bh), ("glass", glass, gw, gh), ("vanBody", van, vw, vh), ("vanGlass", panes, pw, ph)):
        out += ['', f'    public static LayerDefinition {name}() {{', '        MeshDefinition meshdefinition = new MeshDefinition();',
                '        PartDefinition partdefinition = meshdefinition.getRoot();']
        out += ['        ' + p for p in parts]
        out += [f'        return LayerDefinition.create(meshdefinition, {w}, {h});', '    }']
    out += ['}', '']
    write(os.path.join(JAVA, "client/CarMeshes.java"), "\n".join(out))
    # the pictures: the paint with the wheel's laid into its free patch, and the glass as it is
    tex = os.path.join(ASSETS, "textures/entity/car")
    os.makedirs(tex, exist_ok=True)
    paint = Image.open(os.path.join(CAR_ART, "hover_everyday_red.png")).convert("RGBA")
    if paint.size != (bw, bh):
        raise SystemExit(f"gen_kit: the car's paint is {paint.size}, its mesh is drawn for {(bw, bh)}")
    paint.paste(wheel_texture(), WHEEL_UV)
    paint.save(os.path.join(tex, "commuter_red.png"))
    shutil.copyfile(os.path.join(CAR_ART, "hover_everyday_glass.png"), os.path.join(tex, "commuter_glass.png"))
    for name, sheet in painted.items():
        sheet.paste(wheel_texture(), wheel_at)
        sheet.save(os.path.join(tex, f"van_{name}.png"))
    paned[vans[0].name].save(os.path.join(tex, "van_glass.png"))
    write(os.path.join(JAVA, "entity/VanPaints.java"), "\n".join([
        'package com.sablednah.cityworldcitykit.entity;', '', 'import java.util.List;', '', '/**',
        ' * GENERATED by scripts/gen_kit.py (VAN_PAINTS in scripts/car_blocks.py): do not edit. The paints a van comes in, the',
        ' * parked van\'s, each its picture at textures/entity/car/van_&lt;paint&gt;.png, and how often each is dealt.', ' */',
        'final class VanPaints {', '', '    private VanPaints() {', '    }', '',
        '    static final List<String> NAMES = List.of(' + ", ".join(f'"{look.name}"' for look in vans) + ');',
        '    static final int[] WEIGHTS = { ' + ", ".join(str(look.weight) for look in vans) + ' };', '}', '']))
    print(f"van: {len(vans)} paints, sheets {vw}x{vh} and {pw}x{ph}")
    # ...and the same mesh as blocks: parked, and wrecked (scripts/car_blocks.py)
    for name, make in (("car", car_blocks.everyday), ("van", car_blocks.van)):
        whole, wrecks = make(shell)
        car_blocks.write_block(write, ASSETS, MODID, "parked_" + name, whole)
        car_blocks.write_block(write, ASSETS, MODID, "wrecked_" + name, wrecks, askew=car_blocks.ASKEW)
    boxes = sum(p.count(".addBox(") for p in body + glass)
    print(f"car: {boxes} boxes ({len(WHEELS)} wheels of 4), {pairs} pairs of faces on one plane set apart over {levels} levels")


# ---- what CityWorld reads --------------------------------------------------------------------------------------
# All of it for every CityWorld world: the kit is no world type and has no look, so nothing here is under a look's
# name. A pool file adds to the pool ("replace": false) and names only this mod's own blocks, which are always
# there when this mod is.

def ours(*ids):
    return {"replace": False, "values": [f"{MODID}:{i}" for i in ids]}


# CityWorld's block pools (data/cityworld/tags/block/<pool>.json) and what of ours joins each
POOLS = {
    # The road. One pick of this pool is a world's road surface, in every style and in worlds of any age, and the
    # road kit finds a surface's pieces from it. That is why the asphalt goes here and not in a road kind: a kind
    # is for one district or tier of worlds made with CityWorld 8.0 or later, and the kit's road is for all of them.
    "fittings/road": ["asphalt"],
    # The road kit looks for a surface's pieces by name first (asphalt_half_line, sidewalk_step: Macaw's names)
    # and then in these tags, the surface's id in their path. Ours are named for what they are, so they are tagged.
    f"road_kit/{MODID}/asphalt/half_line": ["asphalt_line"],
    f"road_kit/{MODID}/asphalt/kerb": ["kerb"],
    # (the worn road's line, crossing, manhole, stop line and slab are found by their names; its kerb is the kerb)
    f"road_kit/{MODID}/worn_asphalt/kerb": ["kerb"],
    "light/street_lamp": ["street_light"],
    # Rooms. The first of each is the spike's; the rest are Cyberpunk's two tiers of furniture, which that mod deals
    # by district (worn in the sprawl, sleek in the towers) through pools of its own look. The kit has no look, so
    # here they are all one pool for every city, beside whatever other furniture mods are installed.
    "furniture/chair": ["office_chair", "black_office_chair", "plastic_chair", "red_plastic_chair"],
    "furniture/desk": ["desk", "metal_desk", "executive_desk"],
    "furniture/computer": ["pc", "crt_terminal", "desktop_computer", "workstation", "laptop"],
    "furniture/sofa": ["sofa", "worn_sofa", "leather_sofa", "black_leather_sofa"],
    "furniture/tv": ["tv"],
    "furniture/toilet": ["toilet"],
    "furniture/table": ["folding_table", "glass_table"],
    "furniture/cabinet": ["metal_locker", "sleek_cabinet", "grey_cabinet", "dark_cabinet"],
    "furniture/drawer": ["sleek_cabinet", "grey_cabinet", "dark_cabinet"],
    "furniture/wardrobe": ["metal_locker", "sleek_cabinet", "grey_cabinet", "dark_cabinet"],
    "furniture/crate": ["crate_stack"],
    # (8.2) what somebody packed in a building to let: CityWorld throws how many boxes and which way they lie
    "furniture/moving_box": ["cardboard_boxes"],
    # what sits on a desk that got no computer, on a table, on a wall. (Cyberpunk also stands its server rack and
    # crates on the floors of its offices; in every city's every room that is a server rack in a kitchen: left out)
    "decor/desk": ["crt_terminal", "desktop_computer", "workstation", "laptop"],
    "decor/surface": ["old_tv", "laptop"],
    "decor/wall": ["wall_screen"],
    "fittings/atm": ["atm"],
    # The letter boxes on a lobby's wall (CityWorld's 8.2 test build): a piece of furniture, turned to face the
    # room as the rest are (it is in the furniture data map below, by its pool's name).
    "furniture/mailbox": ["mailbox_bank"],
    # A house's mailbox at the kerb, its door toward the street, and the fence round a house's garden (the fence
    # only: CityWorld finds its gate by name, <fence>_gate).
    "fittings/house_mailbox": [bid for bid, _, _, _ in MAILBOXES],
    "fittings/garden_fence": [PICKET],
    # Outdoors, where CityWorld's own pool ships empty or is the fence of a building site: a park's benches, the
    # fence round a construction site or a factory yard, what hangs from a crane, the lamp on its head and on a mast.
    # (Not the garden, farm and zoo fences Cyberpunk also fills: chain link round every city's gardens is its look.)
    "fittings/park_bench": ["metal_bench"],
    "fittings/site_fence": ["rusty_chainlink_fence", "worn_chainlink_fence", "rusty_corrugated_fence",
                            "worn_corrugated_fence", "rusty_sheet_fence"],
    "fittings/crane_hook": ["crane_hook", "crane_magnet", "crane_grab"],
    "fittings/crane_line": ["crane_cable"],
    "light/warning": ["warning_light"],
    # A house's pitched roof: with anything in this pool EVERY pitched roof of a Modern house is one of these (a
    # roof named for the house's roof block first, which none of the kit's is, so one of the three by the dice),
    # its ridge and gable found by name from the slope picked.
    "fittings/roof": [r["stem"] + "_roof" for r in ROOFS],
    # A staircase: the stair of a Modern house AND of every building's stairwell, one pick each. The stair brings
    # its banister, landing and landing rail by name.
    "fittings/stairs": [f"{wood}_{style}_stairs" for wood in POOL_WOODS for style, _ in STAIR_STYLES],
    # A building's stairwell, which CityWorld (its 8.2 test build) reads BEFORE fittings/stairs: so the wooden sets
    # above stay in houses. (Asked for by the CityWorld session, 2026-12-28: a probe counted 1,804 of the kit's
    # wooden stairs in tower stairwells.) It was the fire escape's steel stair; the owner the same day: "the metal
    # fire escape steps aren't quite right for interior", so now the three indoor finishes, one pick a building...
    "fittings/stairwell": [stem + "_stairs" for stem, _, _, _, _ in STAIRWELLS],
    # ...and the steel one where it belongs: CityWorld reads a district's copy of a pool
    # (#cityworld:district/<district>/<pool>) before the pool itself while a chunk of that district is drawn
    "district/industrial/fittings/stairwell": ["fire_escape_stairs"],
    # The block under a station's stop rail and a terminus's (CityWorld's 8.2 test build, Railway.stopBlock): with
    # a marker named here a station's stop is marked without Improvement Minecarts, and the kit's trains on
    # automatic stop over it (#cityworld_citykit:station_stop / station_terminus hold these two as well).
    "fittings/rail_stop_marker": ["station_marker"],
    "fittings/rail_terminus_marker": ["terminus_marker"],
    # A park's zen garden (owner, 2026-12-28: "can we use the raked sand and stepping stones in some parks and
    # gardens"): CityWorld draws one from three palette parts, each a pool that ships empty (sand, smooth sandstone
    # and smooth stone then). The raked sand is both the ground and the rake's lines (it has an axis, which
    # CityWorld turns the way the rake ran); the stepping stone is a thin piece, so it is laid on the sand.
    "palette/park/zen_ground": ["raked_sand"],
    "palette/park/zen_rake": ["raked_sand"],
    "palette/park/zen_step": ["stepping_stone"],
    # The strip lights (two pools new on 2026-12-28, read by CityWorld's 8.2 test build: a subway's ceiling lights
    # in place of its end rods, the broken one among them).
    "light/strip": [STRIP],
    "light/strip_broken": [STRIP_BROKEN],
}

# what a kitchen, a bathroom, a shop and an office are fitted out with (scripts/kit_rooms.py has its own table)
for _pool, _ids in kit_rooms.POOLS.items():
    POOLS[_pool] = POOLS.get(_pool, []) + _ids

# the styles CityWorld's own road kinds are for: the kit's worn street joins them
ROAD_STYLES = ["modern", "apocalypse", "classic", "flooded", "metro", "sparse", "destroyed"]
# CityWorld's two industrial road kinds (its data/cityworld/cityworld/road/industrial_road.json and
# industrial_yard_road.json, 8.1.0), every field but the surface, which there is light grey concrete with a
# little andesite: cityworld_data() ships them again with the kit's worn asphalt.
INDUSTRIAL_KINDS = {
    "industrial_road": {"where": {"tiers": ["main"], "districts": ["industrial"], "styles": ROAD_STYLES}},
    "industrial_yard_road": {"where": {"tiers": ["side"], "districts": ["industrial"], "styles": ROAD_STYLES},
                             "markings": False},
}
INDUSTRIAL_STONE = {"minecraft:light_gray_concrete", "minecraft:andesite", "minecraft:polished_andesite"}


def registered():
    """Every id the mod registers with an item: the kit's own blocks, then what came from Cyberpunk."""
    return [b["id"] for b in BLOCKS] + cyber_kit.brought()


def pooled():
    """{pool: [ids]}: POOLS without what the DECISIONS table has since marked OUT (a pool left with nothing is not
    written). An id that is no block of either table is a slip of the pen, and stops the run."""
    have, known = set(registered()), {bid for bid, _, _ in cyber_kit.DECISIONS}
    out = {}
    for pool, ids in POOLS.items():
        strangers = [i for i in ids if i not in have and i not in known]
        if strangers:
            raise SystemExit(f"gen_kit: the pool {pool} names {', '.join(strangers)}, which is no block of the kit")
        if [i for i in ids if i in have]:
            out[pool] = [i for i in ids if i in have]
    return out


# ---- the spawn files --------------------------------------------------------------------------------------------
# What CityWorld reads of a spawn file (worldgen/Spawns.java's codec, 8.2), and the most each number may be: a file
# with a number out of range is thrown out whole when the world loads.
SPAWN_FIELDS = {"requires_mod", "entity", "vehicle", "block", "lots", "schematics", "districts", "styles", "places",
                "environments", "land", "at", "odds", "count", "count_max", "persistent", "row", "stack", "lift", "run",
                "structure", "structure_bottom", "structure_top", "every", "fan", "spread", "per", "whole", "windows",
                "view", "grounded", "pad", "trail", "group"}
SPAWN_RANGES = {"odds": (0, 1), "count": (0, 64), "count_max": (0, 64), "row": (1, 24), "stack": (1, 16), "lift": (0, 64),
                "every": (0, 64), "fan": (1, 8), "spread": (0, 12), "per": (0, 256), "view": (0, 16), "pad": (0, 2)}
STRUCTURE_KEYS = ("structure", "structure_bottom", "structure_top")
AN_ID = re.compile(r"[a-z0-9_.-]+:[a-z0-9_/.-]+")


def spawn_files():
    """{file name: its data}: Cyberpunk's spawn table for the families the kit places, thinned, for every city
    style and never for Cyberpunk's own look, each with its group. And the names of the files left out because
    their block is not in the kit."""
    gd = cyber_kit.modules().gen_data
    if gd.GROUPS != GROUPS:
        raise SystemExit("gen_kit: GROUPS here and in scripts/cyber/gen_data.py differ: the two mods must hold the same table")
    have = {f"{MODID}:{i}" for i in registered()}
    out, left = {}, []
    for name, theirs in gd.SPAWNS.items():
        group = group_of(theirs)
        if group is None:  # nothing the two mods agree a name for (and among them all of Cyberpunk's own: signs, the sky)
            continue
        family = group.split("/", 1)[1]
        if family in NOT_PLACED or (name.startswith(DROP) and name not in KEEP):
            continue
        data = json.loads(json.dumps(theirs).replace(cyber_kit.THEIRS + ":", MODID + ":"))
        block = AN_ID.match(data.get("block", ""))
        if block and block.group(0).startswith(MODID + ":") and block.group(0) not in have:
            left.append(name)
            continue
        data = gd._level(data, THIN.get(family, THIN_DEFAULT))
        data["styles"] = list(ROAD_STYLES)
        data["group"] = group
        out[KEEP.get(name, name)] = data
    for name, data in WRECK_SPAWNS.items():
        out[name] = dict(data, lots=["road"], styles=list(RUINED), count=1, group="dressing/wreck")
    # (The spike's tall give-way sign stood on one road chunk in six, turned to the road, as dressing. CityWorld's road
    # kit stands the kit's real signs now, a give way at a T for the traffic of its stem, so a second one that meant
    # nothing read as a sign put up the wrong way round: owner, 2026-12-29. The block stays, for building with.)
    return out, left


# What was left in the streets of a ruined city (owner, 2026-12-30: "wreacked/rusted ones in apocalypse"): along either kerb,
# and now and then one askew in the carriageway. `roadway` is a street between two junctions, so none stands on a crossing
# (those are painted on the junctions' own chunks), and a car needs three cells by three of free road round it.
RUINED = ["apocalypse", "destroyed"]
WRECK_SPAWNS = {
    "street_wreck_kerb": {"block": f"{MODID}:wrecked_car", "at": "roadway:4-4", "odds": 0.2},
    "street_wreck_kerb_far": {"block": f"{MODID}:wrecked_car", "at": "roadway:11-11", "odds": 0.2},
    "street_wreck_van": {"block": f"{MODID}:wrecked_van", "at": "roadway:4-4", "odds": 0.06},
    # (CityWorld lays a piece of several cells by its layout, any way round it fits: these stand across the street too. Of the
    # state a file names it reads the facing alone as yet, so `askew` waits for that: straight ones until then)
    "street_wreck_askew": {"block": f"{MODID}:wrecked_car[askew=true,facing=*]", "at": "roadway:6-9", "odds": 0.08},
    "street_wreck_van_askew": {"block": f"{MODID}:wrecked_van[askew=true,facing=*]", "at": "roadway:6-9", "odds": 0.02},
}


def nbt_blocks(path):
    """The block ids a structure template names (its palette), read from the file as it is: gzipped NBT, in which
    every string stands plain."""
    import gzip
    raw = gzip.open(path).read()
    return sorted({m.decode() for m in re.findall(rb"[a-z0-9_]+:[a-z0-9_]+(?=[\x00-\x1f\[]|$)", raw)
                   if m.split(b":")[0] in (b"minecraft", MODID.encode())})


def paintings(lang):
    """The paintings in art/paintings (painting_<name>_<wide>x<high>.png at 32 pixels a block, titles in titles.txt
    as "file | title"): the ones of Cyberpunk's that are not of its world. Each is a painting of the game, hung by
    players and by CityWorld among the game's own (the tag minecraft:placeable). They do NOT join CityWorld's own
    painting tag (cityworld:paintings): a pack that fills that tag has its pictures hung in place of the game's
    in every city, which is a look's business and not the kit's."""
    folder = os.path.join(ROOT, "art", "paintings")
    titles = {}
    for line in open(os.path.join(folder, "titles.txt"), encoding="utf-8-sig"):
        if "|" in line:
            file, title = line.split("|", 1)
            titles[file.strip()] = title.strip()
    ids = []
    for file in sorted(os.listdir(folder)):
        if not (file.startswith("painting_") and file.endswith(".png")):
            continue
        name = file[len("painting_"):-4]
        img = Image.open(os.path.join(folder, file))
        out = os.path.join(ASSETS, "textures/painting", name + ".png")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        shutil.copyfile(os.path.join(folder, file), out)
        write(os.path.join(DATA, MODID, "painting_variant", name + ".json"),
              {"asset_id": f"{MODID}:{name}", "width": img.width // 32, "height": img.height // 32,
               "title": {"text": titles.get(file, name.replace("_", " ").title()), "color": "yellow"},
               "author": {"text": "CityWorld: City Kit", "color": "gray"}})
        ids.append(f"{MODID}:{name}")
    write(os.path.join(DATA, "minecraft/tags/painting_variant/placeable.json"), {"replace": False, "values": ids})
    return ids


def from_cyberpunk(lang, spawns):
    """Runs Cyberpunk's generator into a folder of its own and takes from it what the kit brings: the blocks marked
    IN, the tags they are in, the structure templates the spawn files name, the bins' loot and the still pictures
    for steady lights. Returns {id: Java statement} and the spawn files of Cyberpunk's that could not be brought
    for want of a group."""
    have = {f"{MODID}:{i}" for i in registered()}
    with tempfile.TemporaryDirectory() as folder:
        assets, data = cyber_kit.stage(folder)
        cyber_kit.keep_apart(assets)
        lang.update(cyber_kit.harvest(assets, data))
        java = cyber_kit.java_lines(folder)
        cyber_kit.take_tags(data, have)
        for spawn in spawns.values():
            for key in STRUCTURE_KEYS:
                if key in spawn:
                    cyber_kit.take_structure(data, spawn[key].split(":", 1)[1])
        cyber_kit.take_steady_lights(folder)
        # a file of Cyberpunk's that stands a piece made only of blocks the kit has, and has no group: the kit
        # cannot write it (it would double up in a cyberpunk city), so it is named in the run's last line
        ungrouped = []
        for name, theirs in cyber_kit.modules().gen_data.SPAWNS.items():
            if group_of(theirs) is None and "structure" in theirs and not name.startswith(DROP):
                template = os.path.join(data, MODID, "structure", theirs["structure"].split(":", 1)[1] + ".nbt")
                if os.path.exists(template) and all(b in have or b.startswith("minecraft:") for b in nbt_blocks(template)):
                    ungrouped.append(name)
    # what a bin holds when CityWorld stands one (the spawn files name these tables): Cyberpunk's rubbish
    for kind, table in cyber_kit.modules().gen_data.LOOT.items():
        if f"{MODID}:{kind}" in have:
            write(os.path.join(DATA, MODID, "loot_table/chests", kind + ".json"),
                  json.loads(json.dumps(table).replace(cyber_kit.THEIRS + ":", MODID + ":")))
    return java, ungrouped


def cityworld_data(spawns):
    pools = pooled()
    for pool, ids in pools.items():
        write(os.path.join(DATA, "cityworld/tags/block", pool + ".json"), ours(*ids))
    # the pieces CityWorld turns to face a room, each once: every one fronts the way its facing says (the kit's
    # are drawn so, see piece_models; Cyberpunk's too, scripts/cyber/furniture.py)
    furniture = []
    for pool, ids in pools.items():
        if pool.startswith(("furniture/", "decor/", "shop/")):  # (a shop's wares and its till are placed as furniture)
            furniture += [i for i in ids if i not in furniture]
    # ...and whatever says something of itself there, in any pool: a car of two blocks is a fitting, and without its layout
    # here CityWorld stood its front half alone (130 of 130 in a generated city, 2026-12-30)
    furniture += [i for i in kit_rooms.FURNITURE if i not in furniture]
    write(os.path.join(DATA, "cityworld/data_maps/block/furniture.json"),
          {"replace": False, "values": {f"{MODID}:{i}": dict({"facingOffset": 0},
                                                              **({"reconnect": True} if i in SOFAS else {}),
                                                              **kit_rooms.FURNITURE.get(i, {}))
                                        for i in furniture}})
    # Worn streets (the brief's "Damaged roads potholes ... worn down poorer sections"): a road kind, because a
    # mix of blocks laid cell by cell is something only a kind's surface can say. The side streets of the lowrise
    # and midrise districts, which CityWorld's own kinds leave as the world's road: the kit's asphalt with a
    # pothole in about one cell in eighty. The asphalt is most of the mix, so the road kit still marks the road
    # from it (the line and the kerb above).
    write(os.path.join(DATA, MODID, "cityworld/road/worn_street.json"), {
        "where": {"tiers": ["side"], "districts": ["lowrise", "midrise"], "styles": ROAD_STYLES},
        "surface": {f"{MODID}:asphalt": 80, f"{MODID}:asphalt_pothole": 1}})
    # The worn road for CityWorld's two industrial road kinds (owner, 2026-12-27: "can the 'industrial' road style
    # have its own lighter coloured worn asphalt block. With pothole/crack blocks instead of the stone"). These are
    # CityWorld's own two files under CityWorld's own names, so the kit's REPLACE them (this mod's pack is sorted
    # after CityWorld's: ordering="AFTER" in the mods.toml template): every field as CityWorld ships it, but the
    # surface. The worn asphalt is most of the mix, so the road kit marks the road from it.
    theirs = os.path.join(ROOT, "..", "CityWorld-ReForged", "src/main/resources/data/cityworld/cityworld/road")
    for name, kind in INDUSTRIAL_KINDS.items():
        if os.path.isdir(theirs):  # (where CityWorld is checked out beside this repo: the copy here must be its file)
            its = json.load(open(os.path.join(theirs, name + ".json"), encoding="utf-8"))
            if set(its["surface"]) != INDUSTRIAL_STONE or {k: v for k, v in its.items() if k != "surface"} != kind:
                raise SystemExit(f"gen_kit: CityWorld's road kind {name} is no longer what INDUSTRIAL_KINDS was copied "
                                 f"from: bring the copy up to date")
        write(os.path.join(DATA, "cityworld/cityworld/road", name + ".json"), dict(kind, surface={
            f"{MODID}:worn_asphalt": 10, f"{MODID}:worn_asphalt_pothole": 1, f"{MODID}:worn_asphalt_crack": 1}))
    # the car, parked wherever CityWorld parks a car (car parks, the kerb): the entity itself, kept for good
    write(os.path.join(DATA, MODID, "cityworld/vehicle/car.json"),
          {"vehicle": f"{MODID}:car", "kind": "car", "data": "{PersistenceRequired:1b}"})
    # (and the van, as rare beside it as the van of blocks is beside the car of blocks)
    write(os.path.join(DATA, MODID, "cityworld/vehicle/van.json"),
          {"vehicle": f"{MODID}:van", "kind": "car", "weight": kit_rooms.CAR_SAYS["van"]["weight"],
           "paints": [name for name, _, weight in car_blocks.VAN_PAINTS for _ in range(weight)],
           "data": "{PersistenceRequired:1b,Paint:\"{paint}\"}"})
    for name, data in spawns.items():
        write(os.path.join(DATA, MODID, "cityworld/spawn", name + ".json"), data)
    pump_fitouts()


# ---- the old builds refitted --------------------------------------------------------------------------------------
# scripts/gen_fitouts.py refits CityWorld's hand-built schematics (a school) with the kit's pieces. It reads the
# schematics themselves, so it needs CityWorld's repo beside this one, or CITYWORLD=<its folder>. Where that is not to
# be had, the files it wrote last are kept as they are: this script empties the folder they lie in.
FITOUTS = os.path.join(DATA, MODID, "cityworld/schematic_fitout")


def fitouts_there():
    """{name: its text} of the fit-outs on disk that pump_fitouts() does not write itself."""
    pumps = {f"citykit_{name}.json" for name in PUMP_SITES}
    names = sorted(os.listdir(FITOUTS)) if os.path.isdir(FITOUTS) else []
    return {n: open(os.path.join(FITOUTS, n), encoding="utf-8").read() for n in names if n not in pumps}


def refit(kept):
    city = os.environ.get("CITYWORLD", os.path.join(ROOT, "..", "CityWorld-ReForged"))
    if os.path.isdir(os.path.join(city, "src/main/resources/cityworld/schematics")):
        subprocess.run([sys.executable, os.path.join(ROOT, "scripts/gen_fitouts.py"), "--write"], check=True, env=dict(os.environ, CITYWORLD=city))
        return
    for name, text in kept.items():
        write(os.path.join(FITOUTS, name), text)
    print(f"gen_kit: CityWorld is not beside this repo: the {len(kept)} refitted schematics are kept as they were")


def state_known(state, bid, named):
    """Whether a block's own blockstate file (or kit_rooms' table of its states) knows a state written `a=b,c=d`. A file of
    variants must have one that says the same of all that is named; a file of parts must ask of each property and value."""
    pairs = dict(p.split("=", 1) for p in named.split(",")) if named else {}
    table = kit_rooms.STATES.get(bid)
    if table is not None:
        return all(v in [str(x).lower() for x in table.get(k, [])] for k, v in pairs.items())
    data = json.load(open(state, encoding="utf-8"))
    if "variants" in data:
        return any(all(dict(p.split("=", 1) for p in key.split(",") if p).get(k) == v for k, v in pairs.items()) for key in data["variants"])
    asked = {}

    def ask(when):
        for k, v in when.items():
            if k in ("OR", "AND"):
                for each in v:
                    ask(each)
            else:
                asked.setdefault(k, set()).update(str(v).split("|"))
    for part in data["multipart"]:
        ask(part.get("when", {}))
    # (a yes or no that is asked of only one way has the other all the same)
    return all(k in asked and (v in asked[k] or v in ("true", "false") and asked[k] <= {"true", "false"}) for k, v in pairs.items())


# ---- PLAN.md's table --------------------------------------------------------------------------------------------
# PLAN.md shows cyber_kit's DECISIONS table between these two lines, and this writes it there, so the page the
# owner reads is the table the generator works from.
PLAN_BEGIN = "<!-- gen_kit: the table below is written by scripts/gen_kit.py from DECISIONS in scripts/cyber_kit.py -->"
PLAN_END = "<!-- gen_kit: end of the table -->"


def plan_table():
    path = os.path.join(ROOT, "PLAN.md")
    text = open(path, encoding="utf-8").read()
    if text.count(PLAN_BEGIN) != 1 or text.count(PLAN_END) != 1:
        raise SystemExit("gen_kit: PLAN.md has lost the two lines its table is written between")
    before, rest = text.split(PLAN_BEGIN)
    after = rest.split(PLAN_END)[1]
    with open(path, "w", encoding="utf-8") as f:
        f.write(before + PLAN_BEGIN + "\n" + cyber_kit.plan_table() + "\n" + PLAN_END + after)


# ---- the check -------------------------------------------------------------------------------------------------

def check(lang, ungrouped, left):
    """Every model a blockstate or an item names, every parent and every picture a model names; for every block its
    state, item, loot table, name and tool; every tag naming only what the mod has; every spawn file whole (a
    group, a style that is not Cyberpunk's, a block or templates that are there, fields CityWorld reads): all
    there, or the run fails."""
    bad = []
    ours_id = lambda ref: ref.startswith(MODID + ":")
    path_of = lambda ref: ref.split(":", 1)[1]

    def models_in(node):
        if isinstance(node, dict):
            for key, value in node.items():
                if key == "model" and isinstance(value, str):
                    yield value
                else:
                    yield from models_in(value)
        elif isinstance(node, list):
            for value in node:
                yield from models_in(value)

    seen_models = set()

    def need_model(ref, by):
        if not ours_id(ref):
            return
        file = os.path.join(ASSETS, "models", path_of(ref) + ".json")
        if not os.path.exists(file):
            bad.append(f"{by} names the model {ref}, which is not there")
            return
        if ref in seen_models:
            return
        seen_models.add(ref)
        m = json.load(open(file, encoding="utf-8"))
        if "parent" in m:
            need_model(m["parent"], ref)
        for value in m.get("textures", {}).values():
            if not value.startswith("#") and ours_id(value) \
                    and not os.path.exists(os.path.join(ASSETS, "textures", path_of(value) + ".png")):
                bad.append(f"the model {ref} names the picture {value}, which is not there")
        named = {"#" + k for k in m.get("textures", {})}
        if "parent" in m and ours_id(m["parent"]):  # (a model that only re-dresses another of ours: its faces are the parent's)
            return
        for element in m.get("elements", []):
            for face in element["faces"].values():
                if face["texture"] not in named:
                    bad.append(f"the model {ref} has a face of {face['texture']}, which it does not name")

    for folder in ("blockstates", "items"):
        for name in sorted(os.listdir(os.path.join(ASSETS, folder))):
            for ref in models_in(json.load(open(os.path.join(ASSETS, folder, name), encoding="utf-8"))):
                need_model(ref, f"{folder}/{name}")
    ids = registered()
    trains = list(kit_trains.KINDS)  # (items and entities, not blocks: kit_trains.check below looks at them)
    blocks = [i for i in ids if i not in cyber_kit.ITEMS]
    tooled = set(BY_HAND)
    for tool in ("pickaxe", "axe", "shovel"):
        file = os.path.join(DATA, f"minecraft/tags/block/mineable/{tool}.json")
        if os.path.exists(file):
            tooled |= {path_of(v) for v in json.load(open(file, encoding="utf-8"))["values"]}
    for bid in ids:
        needs = [("item", os.path.join(ASSETS, "items", bid + ".json"))]
        if bid in blocks:
            needs += [("blockstate", os.path.join(ASSETS, "blockstates", bid + ".json")),
                      ("loot table", os.path.join(DATA, MODID, "loot_table/blocks", bid + ".json"))]
        for what, file in needs:
            if not os.path.exists(file):
                bad.append(f"{bid} has no {what}")
        if f"{'block' if bid in blocks else 'item'}.{MODID}.{bid}" not in lang:
            bad.append(f"{bid} has no name")
        if bid in blocks and bid not in tooled:
            bad.append(f"{bid} is in no tool's tag")
    # nothing is there that the tables do not account for: a state or an item file is a registered id's
    for folder in ("blockstates", "items"):
        for name in sorted(os.listdir(os.path.join(ASSETS, folder))):
            if name[:-5] not in ids and name[:-5] not in DRIVEN and not (folder == "items" and name[:-5] in trains) \
                    and name[:-5] not in (chemicals.IDS if folder == "blockstates" else chemicals.BUCKETS):
                bad.append(f"{folder}/{name} is the file of nothing the mod registers")
    # the data names only what there is (a tag with one unknown entry is thrown away whole)
    known = {f"{MODID}:{i}" for i in ids + trains + chemicals.IDS}
    variants = os.path.join(DATA, MODID, "painting_variant")
    pictures = {f"{MODID}:{f[:-5]}" for f in os.listdir(variants)} if os.path.isdir(variants) else set()
    tags = 0
    for folder, _, files in os.walk(DATA):
        where = os.path.relpath(folder, DATA).replace(os.sep, "/")
        if "/tags/" not in where + "/":
            continue
        for name in sorted(files):
            tags += 1
            for value in json.load(open(os.path.join(folder, name), encoding="utf-8"))["values"]:
                if isinstance(value, str) and ours_id(value) and value not in (pictures if "painting_variant" in where else known):
                    bad.append(f"the tag {where}/{name} names {value}, which the mod does not have")
                elif where.startswith("cityworld/") and not (isinstance(value, str) and ours_id(value)):
                    bad.append(f"the pool {where}/{name} names {value}: a pool file of the kit names only the kit's own")
    for value in pictures:
        if not os.path.exists(os.path.join(ASSETS, "textures/painting", path_of(value) + ".png")):
            bad.append(f"the painting {value} has no picture")
    # the spawn files
    spawn_dir = os.path.join(DATA, MODID, "cityworld/spawn")
    by_group, templates = {}, set()
    for name in sorted(os.listdir(spawn_dir)):
        spawn = json.load(open(os.path.join(spawn_dir, name), encoding="utf-8"))
        who = f"the spawn file {name}"
        group = spawn.get("group", "")
        if not group.startswith("dressing/") or len(group) <= len("dressing/"):
            bad.append(f"{who} has no group")
        by_group[group] = by_group.get(group, 0) + 1
        styles = spawn.get("styles", [])
        if not styles or any(style not in ROAD_STYLES for style in styles):
            bad.append(f"{who} is for the styles {styles}: it must name city styles of {ROAD_STYLES} and no look")
        for field in spawn:
            if field not in SPAWN_FIELDS:
                bad.append(f"{who} has the field {field}, which CityWorld does not read")
        for field, (least, most) in SPAWN_RANGES.items():
            if field in spawn and not least <= spawn[field] <= most:
                bad.append(f"{who} has {field} {spawn[field]}: CityWorld takes {least} to {most}")
        if sum(1 for k in ("block", "structure", "entity", "vehicle") if k in spawn) != 1:
            bad.append(f"{who} must name one of a block, a structure, an entity or a vehicle")
        for value in AN_ID.findall(spawn.get("block", "")):
            # the block itself, and a loot table its data names: each is the mod's and there, or the game's
            if not ours_id(value):
                if not value.startswith("minecraft:"):
                    bad.append(f"{who} names {value}, which is neither the kit's nor the game's")
            elif value not in known and not os.path.exists(os.path.join(DATA, MODID, "loot_table", path_of(value) + ".json")):
                bad.append(f"{who} names {value}, which the mod does not have")
        for key in STRUCTURE_KEYS:
            if key in spawn:
                template = os.path.join(DATA, MODID, "structure", path_of(spawn[key]) + ".nbt")
                if not ours_id(spawn[key]) or not os.path.exists(template):
                    bad.append(f"{who} names the template {spawn[key]}, which is not there")
                else:
                    templates.add(template)
    for folder, _, files in os.walk(os.path.join(DATA, MODID, "structure")):
        for name in sorted(files):
            template = os.path.join(folder, name)
            if template not in templates:
                bad.append(f"the template {name} is named by no spawn file")
            for block in nbt_blocks(template):
                if ours_id(block) and block not in known:
                    bad.append(f"the template {name} is built of {block}, which the mod does not have")
    # the fit-outs: each names a schematic, and every block of the kit's in it is one the mod has, in a state the
    # block's own blockstate file knows (a line that does not parse is skipped by CityWorld, with a warning)
    fitouts = os.path.join(DATA, MODID, "cityworld/schematic_fitout")
    for name in sorted(os.listdir(fitouts)) if os.path.isdir(fitouts) else []:
        fitout = json.load(open(os.path.join(fitouts, name), encoding="utf-8"))
        if not fitout.get("schematic") or not fitout.get("blocks"):
            bad.append(f"the fit-out {name} names no schematic, or no blocks")
        for line in fitout.get("blocks", []):
            got = re.fullmatch(r"([a-z0-9_]+:[a-z0-9_]+)(?:\[(.*)\])?", line["block"])
            if not got:
                bad.append(f"the fit-out {name} has the line {line['block']}, which is no block state")
            elif ours_id(got.group(1)):
                state = os.path.join(ASSETS, "blockstates", path_of(got.group(1)) + ".json")
                if got.group(1) not in known or not os.path.exists(state):
                    bad.append(f"the fit-out {name} names {got.group(1)}, which the mod does not have")
                elif not state_known(state, path_of(got.group(1)), got.group(2)):
                    bad.append(f"the fit-out {name} names {line['block']}: its blockstate file has no such state")
    kit_trains.check(bad, lang, ASSETS, DATA, known)
    kit_rooms.check(bad, ASSETS)
    chemicals.check(bad, ASSETS, JAVA)
    recipes.check(bad, ASSETS, DATA, MODID)
    for line in bad:
        print("MISSING: " + line)
    if bad:
        raise SystemExit(f"gen_kit: {len(bad)} things are missing")
    files = sum(len(f) for _, _, f in os.walk(RES))
    print(f"check: {len(BLOCKS)} blocks of the kit's own and {len(ids) - len(BLOCKS)} from Cyberpunk, {len(seen_models)} models, "
          f"{tags} tags, {len(templates)} templates, {len(pictures)} paintings, {files} files under src/main/resources, "
          "nothing missing")
    print("spawn files: " + ", ".join(f"{n} {g.split('/', 1)[1]}" for g, n in sorted(by_group.items())))
    if ungrouped:
        print("not brought, for want of a group in GROUPS (Cyberpunk's table has no word for them): " + ", ".join(ungrouped))
    if left:
        print("not brought, their block being OUT: " + ", ".join(left))


def main():
    if sys.argv[1:] == ["--check"]:
        # only the check, over what is on disk now and writing nothing: for proving the check itself (take a
        # picture or a model away and it must say so), which a full run cannot do because it writes them all first
        cyber_kit.check_decisions()
        check(json.load(open(os.path.join(ASSETS, "lang/en_us.json"), encoding="utf-8")), [], [])
        return
    refitted = fitouts_there()
    # (the other languages are translated by hand, gen_lang.py: put back as they were)
    spoken = {p: open(p, encoding="utf-8", newline="").read() for p in glob.glob(os.path.join(ASSETS, "lang", "*.json"))
              if not p.endswith("en_us.json")}
    # everything under these is this script's: a block taken out of the table leaves nothing behind
    for folder in (os.path.join(RES, "assets"), DATA, os.path.join(RES, "resourcepacks")):
        if os.path.isdir(folder):
            shutil.rmtree(folder)
    os.makedirs(os.path.join(ASSETS, "lang"), exist_ok=True)
    for path, text in spoken.items():
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
    cyber_kit.check_decisions()
    lang = dict(LANG, **kit_rooms.LANG, **chemicals.lang(MODID))
    # the kit's own first: where Cyberpunk's generator writes a file of the same name, the kit's is the one kept
    road()
    piece_models()
    for b in BLOCKS:
        if b["make"] in ("piece", "seat", "atm"):
            piece_state(b["id"])
        elif b["make"] in ("sofa", "kerb"):  # (the kerb's states are a sofa's: a facing, and a stair's shape)
            sofa_state(b["id"])
    street_light()
    road_sign()
    road_signs()
    roofs()
    indoor_stairs()
    garden()
    stairwell_stairs()
    pump()
    strip_lights()
    kit_rooms.write_all(sys.modules[__name__])
    chemicals.write_all(write, ASSETS, DATA, JAVA, MODID, "com.sablednah.cityworldcitykit", "KitOptions", main_class="CityKitMod")
    items_loot_lang(lang)
    spawns, left = spawn_files()
    brought, ungrouped = from_cyberpunk(lang, spawns)
    sofa_corners()
    garden_tags()
    stairwell_tags()
    room_tags()
    strip_stills()
    tool_tags([i for i in registered() if i not in cyber_kit.ITEMS])
    java_blocks(brought)
    car()
    kit_trains.write_all(lang, write, ASSETS, DATA, JAVA)
    recipes.write_all(write, DATA, MODID, [bid for bid, *_ in SIGNS if bid != "stop"] + ["road_sign"])
    paintings(lang)
    pictures_inside()
    cityworld_data(spawns)
    refit(refitted)
    icons.fit(ASSETS, write)
    write(os.path.join(ASSETS, "lang/en_us.json"), dict(sorted(lang.items())))
    plan_table()
    check(lang, ungrouped, left)
    dialect.port_tree(ROOT)


if __name__ == "__main__":
    sys.exit(main())
