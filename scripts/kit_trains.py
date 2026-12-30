"""The trains (owner, 2026-12-28: "also need a metra train and mainline train for citykit"; his brief: "Or own
trains that run in subway and mainline. Similar to cyber punk but running on regular rails (would be good if they had
an auto mode tho - there they drive and wait at stations - maybe detecting station blocks under the track)").

Four vehicles on the game's own rails: a metro unit's driving car and its carriage, a mainline locomotive and its
carriage. The mechanism is CityWorld: Cyberpunk's rail train (entity/TrainEntity.java here), with an automatic mode
of the kit's own. Called from gen_kit.py; this writes

  client/TrainMeshes.java                  each vehicle's boxes (GENERATED: change the boxes here)
  entity/TrainSizes.java                   what the entity takes from the boxes (GENERATED): the box the game
                                           collides, the seats, the reach of a click, the name's height
  textures/entity/train/<family>.png       one sheet a family, laid out by material from the same boxes
  textures/item, models/item, items        the four in the hand
  textures/block, models/block, blockstates the two markers a player lays under a rail (their rows are in
                                           gen_kit.py's BLOCKS, so their item, loot table, name and tool are its)
  data/<mod>/recipe, advancement/recipes   how each is made
  data/cityworld/tags/entity_type/...      the trains CityWorld parks (its PLAIN pools: every world, no look)
  data/<mod>/tags/...                      what a train in automatic mode stops for, and what it takes for a train

EVERYTHING DRAWN HERE IS A PLACEHOLDER: boxes and flat colours with a little grain, for an artist to replace. The
colours are nobody's livery: a pale metro unit with a teal band, a red mainline set with a pale grey one.

A box is (part, material, left, foot, front, wide, high, deep) in pixels, sixteen to a block: its left edge (0 is the
middle of the track), its foot's height over the rail, its front edge (the nose is toward -z), then its size. `part`
is how it is drawn (client/TrainRenderer): "body", "lights" (at full brightness) or "glass" (see-through, after
everything solid). A sheet is laid out by MATERIAL, not by box: every box of a material starts at that material's
patch, which is as big as the biggest box of it.

THE SPACE (owner, 2026-12-28, of Cyberpunk's trains, whose shape these had: "its carrage clips into into the station
platforms. Need the bottom block to be 1 block wide - and only go outside 1 block wide above 1 block tall. the
mainline trains are small in general - those have alot more space - likewise the doors etc need to be level with
platform."). A rail lies in its block and a train stands a pixel over that block's bottom, so in a box's own measure
the rail's block is from -1 to 15 up and from -8 to 8 across, and a platform's top is 15 up on both lines. SECTIONS
below is what CityWorld leaves round a train at each kind of place, and `python3 scripts/kit_trains.py --check`
measures every box against it: gen_kit.py stops on a train that does not fit. `python3 scripts/kit_trains.py --draw
<dir>` draws them there.
"""
import json
import math
import os
import random
import sys

from PIL import Image

MODID = "cityworld_citykit"
SHEET = 512
END = 26          # half a vehicle's length: its end walls are here
NUB = 0.75        # how far a coupling, or a buffer, reaches past an end wall
SKIRT = 7.5       # half its width from the rail up to the platform's top
PLATFORM = 15     # a platform's top, on both lines
UNDER = 15.25     # the underside of everything wider than that: a quarter of a pixel over the platform
FLOOR = 16        # the saloon floor's top, and a door's foot
BENCH = 22        # a seat's top
PROUD = 0.25      # how far a door's frame, a band or a lamp stands out of the wall it is on
# THE DOORS (owner, 2026-12-28: "opening and lcosing doors at station would be good too"; "other than the model shape -
# they should act same", of these trains and Cyberpunk's). A door is a doorway cut in the side and two leaves that
# part, each sliding along the train into the wall beside it: a leaf is thinner than the wall and stands inside its
# thickness, so it goes out of sight below the windows and is seen through the glass above them. A box of a leaf names
# its part "<part>/<leaf>"; the renderer slides the four leaves (TrainModel), the entity says which side's are open.
# The model's nose is toward -z, so its right is toward -x. A doorway wants its leaf's width of wall at each side of
# it, and no other door's leaf in that wall (doorways() says so). The locomotive's cab door is a picture: nobody but
# its driver goes in.
LEAVES = ("left_fore", "left_aft", "right_fore", "right_aft")
DOORS = {
    "metro_train": [(-12, -2), (10, 20)], "metro_car": [(-20, -10), (10, 20)],
    "mainline_train": [], "mainline_car": [(-21, -13), (13, 21)],
}
LEAF_IN, LEAF_THICK = 0.3, 0.4   # how far inside the wall's outer face a leaf stands, and how thick it is
HALF = {"metro": 11, "mainline": 20}  # half a vehicle's width above the platform (SECTIONS says how much there is)
EAVE = {"metro": 42, "mainline": 43}  # its roof's underside

# id -> (family, driven, the name in the hand)
KINDS = {
    "metro_train": ("metro", True, "Metro Train"),
    "metro_car": ("metro", False, "Metro Carriage"),
    "mainline_train": ("mainline", True, "Mainline Locomotive"),
    "mainline_car": ("mainline", False, "Mainline Carriage"),
}

# family -> material -> (red, green, blue, alpha, grain). The glass is see-through; lamp, tail and sign are drawn lit.
SKINS = {
    "metro": {
        "body": (214, 218, 222, 255, 4), "band": (0, 124, 138, 255, 3), "door": (26, 74, 92, 255, 4),
        "roof": (122, 126, 132, 255, 5), "under": (40, 42, 48, 255, 5), "glass": (96, 128, 146, 104, 0),
        "seat": (58, 84, 132, 255, 6), "trim": (24, 24, 28, 255, 4), "lamp": (255, 250, 225, 255, 0),
        "tail": (255, 48, 48, 255, 0), "sign": (255, 176, 40, 255, 0), "floor": (92, 96, 104, 255, 5),
    },
    "mainline": {
        "body": (142, 38, 42, 255, 5), "band": (214, 216, 220, 255, 3), "door": (104, 26, 30, 255, 4),
        "roof": (88, 90, 96, 255, 5), "under": (38, 38, 42, 255, 5), "glass": (110, 140, 150, 104, 0),
        "seat": (52, 78, 60, 255, 6), "trim": (22, 22, 26, 255, 4), "lamp": (255, 250, 225, 255, 0),
        "tail": (255, 48, 48, 255, 0), "sign": (255, 176, 40, 255, 0), "floor": (78, 74, 70, 255, 5),
    },
}


def running_gear(out, front):
    """All there is of a vehicle below the platform, no wider than the rail's own block: a sole bar under the floor,
    two bogies with their wheels on the rail, a case of equipment slung between."""
    out.append(("body", "under", -SKIRT, 11, front + 1, 2 * SKIRT, UNDER - 11, END - 1 - (front + 1)))
    for z in (-21, 7):
        out.append(("body", "under", -5.5, 2.5, z, 11, 5, 14))
        out.append(("body", "under", -4, 7.5, z + 4, 8, 3.5, 6))
        for side in (-7, 5.5):
            for wheel in (z + 1, z + 8):
                out.append(("body", "trim", side, 0, wheel, 1.5, 5, 5))
        for side in (-SKIRT, 6.5):  # the frame outside the wheels
            out.append(("body", "roof", side, 5, z + 0.5, 1, 2, 13))
    out.append(("body", "under", -6.5, 3, -5.5, 13, 8, 11))


def between(front, back, gaps):
    """[(z0, z1)]: what is left of front..back outside the gaps."""
    out, z = [], front
    for z0, z1 in sorted(gaps) + [(back, back)]:
        if z0 > z:
            out.append((z, z0))
        z = max(z, z1)
    return out


def doorways(front, back, doors):
    """Stops a build whose door leaves have no wall to slide into, or would slide into one another."""
    reach = [(z0 - (z1 - z0) / 2, z1 + (z1 - z0) / 2) for z0, z1 in sorted(doors)]
    if any(a < front + 1 or b > back - 1 for a, b in reach) or any(b > c for (_, b), (c, _) in zip(reach, reach[1:])):
        raise SystemExit(f"kit_trains: the doors {doors} have no wall to slide into between {front} and {back}")


def saloon(out, half, eave, front, window, posts, doors, band):
    """A saloon from `front` back to the tail: its floor a pixel over the platform, walls with a band of windows
    (`window`: their foot and head; `posts`: (where, how wide)) and a doorway at each of `doors` (from z to z, from the
    floor to the windows' head), its two leaves shut, a frame a little proud of the wall round it and a step at the
    floor's own height, which is the platform's; the livery's band along the sides between the doors (`band`: its foot
    and top), and the tail wall."""
    deep, (sill, head) = END - front, window
    doorways(front, END, doors)
    out.append(("body", "floor", -half, UNDER, front, 2 * half, FLOOR - UNDER, deep))
    for side in (-half, half - 1):
        out.append(("body", "body", side, head, front, 1, eave - head, deep))
        for z0, z1 in between(front, END, doors):
            out.append(("body", "body", side, FLOOR, z0, 1, sill - FLOOR, z1 - z0))
            # the panes stand inside the wall's thickness, so no pane's face lies in a post's
            out.append(("glass", "glass", side + 0.25, sill, z0, 0.5, head - sill, z1 - z0))
        for z, wide in posts:
            out.append(("body", "body", side, sill, z, 1, head - sill, wide))
        name, within = ("right", side + LEAF_IN) if side < 0 else ("left", side + 1 - LEAF_IN - LEAF_THICK)
        for z0, z1 in doors:
            wide = (z1 - z0) / 2
            for leaf, z in ((f"{name}_fore", z0), (f"{name}_aft", z0 + wide)):
                body, glass = "body/" + leaf, "glass/" + leaf
                out.append((body, "door", within, FLOOR, z, LEAF_THICK, sill - FLOOR, wide))
                out.append((body, "door", within, sill, z, LEAF_THICK, head - sill, 1))
                out.append((body, "door", within, sill, z + wide - 1, LEAF_THICK, head - sill, 1))
                out.append((body, "door", within, head - 1, z + 1, LEAF_THICK, 1, wide - 2))
                out.append((glass, "glass", within + 0.1, sill, z + 1, LEAF_THICK - 0.2, head - 1 - sill, wide - 2))
    for face in (-half - PROUD, half):
        for z0, z1 in doors:
            out.append(("body", "door", face, head, z0 - 1, PROUD, 1, z1 - z0 + 2))
            out.append(("body", "door", face, FLOOR, z0 - 1, PROUD, head - FLOOR, 1))
            out.append(("body", "door", face, FLOOR, z1, PROUD, head - FLOOR, 1))
            out.append(("body", "trim", face, UNDER, z0, PROUD, FLOOR - UNDER, z1 - z0))
        for z0, z1 in between(front, END, [(a - 1, b + 1) for a, b in doors]):
            out.append(("body", "band", face, band[0], z0, PROUD, band[1] - band[0], z1 - z0))
    end_wall(out, half, eave, 1)


def end_wall(out, half, eave, end):
    """The wall across a vehicle's tail (1) or a carriage's front (-1): a door through to the next, a coupling."""
    out.append(("body", "body", -half + 1, FLOOR, END - 1 if end > 0 else -END, 2 * half - 2, eave - FLOOR, 1))
    out.append(("body", "trim", -4, FLOOR, END if end > 0 else -END - PROUD, 8, 23, PROUD))
    coupling(out, end)


def coupling(out, end):
    out.append(("body", "trim", -1.5, 7.5, END - 1 if end > 0 else -END - NUB, 3, 3, 1 + NUB))


def tail_lamps(out, half):
    for left in (-half + 1.5, half - 3.5):
        out.append(("lights", "tail", left, 18, END, 2, 2, PROUD))


def seat(out, left, z, wide, back=True):
    """A seat whose rider sits over z: its cushion, and a back behind it."""
    out.append(("body", "seat", left, FLOOR, z - 5, wide, BENCH - FLOOR, 9.5))
    if back:
        out.append(("body", "seat", left, FLOOR, z + 4.5, wide, 18, 1.5))


def metro(driven):
    """A city metro unit of today, a block and three eighths wide above the platform: a flat-fronted cab with a wide
    windscreen and a lit destination board, two pairs of doors a side, a flat roof with two air-conditioning pods
    (their tops a pixel under the shoulder of a tunnel), a bench down the middle."""
    out, half, eave = [], HALF["metro"], EAVE["metro"]
    front = -22 if driven else -END
    doors = DOORS["metro_train" if driven else "metro_car"]
    posts = [(-22, 2), (-14, 2), (-2, 2), (8, 2), (20, 6)] if driven else [(-26, 6), (-10, 2), (-1, 2), (8, 2), (20, 6)]
    window = (27, 39)
    saloon(out, half, eave, front, window, posts, doors, (22, 24))
    out.append(("body", "roof", -half, eave, front, 2 * half, 2, END - front))
    for z in (-14, 6):
        out.append(("body", "roof", -6, eave + 2, z, 12, 1.5, 10))
        out.append(("body", "trim", -4, eave + 3.5, z + 2, 8, 0.25, 6))
    running_gear(out, -END)
    out.append(("body", "seat", -4, FLOOR, front + 2, 8, BENCH - FLOOR, END - 2 - (front + 2)))
    if not driven:
        end_wall(out, half, eave, -1)
        return out
    cab, (sill, head) = half - 2, window
    for left in (-half + 1, cab):  # what closes the saloon's front either side of the narrower cab
        out.append(("body", "body", left, FLOOR, front, 1, eave - FLOOR, 1))
    out.append(("body", "body", -cab, UNDER, -END, 2 * cab, sill - UNDER, 4))  # the cab's front, under the windscreen
    out.append(("body", "body", -cab, head, -END, 2 * cab, eave - head, 4))  # and over it
    for left in (-cab, cab - 1):  # its corner posts
        out.append(("body", "body", left, sill, -END, 1, head - sill, 4))
    out.append(("body", "roof", -cab, eave, -END, 2 * cab, 1.5, 4))
    out.append(("glass", "glass", -cab + 1, sill, -END + 0.25, 2 * cab - 2, head - sill, 0.5))
    out.append(("body", "band", -cab, 22, -END - PROUD, 2 * cab, 2, PROUD))  # the livery's band across the front
    for left in (-cab + 1, cab - 4):
        out.append(("lights", "lamp", left, 18, -END - PROUD, 3, 2, PROUD))
    out.append(("lights", "sign", -5, head + 0.5, -END - PROUD, 10, 2, PROUD))  # the destination board
    coupling(out, -1)
    tail_lamps(out, half)
    return out


def mainline(driven):
    """A mainline set of today, two blocks and a half wide above the platform. The carriage: smaller windows than a
    metro's, a pair of doors toward each end of each side opening on a lobby, three rows of seats two abreast, a roof that steps
    in to a raised middle. The locomotive (a diesel-electric, by its roof fans and its exhaust): a cab at the front
    with a split windscreen over a nose with a band across it, buffers and three lamps, its own door in the side;
    behind the cab the engine room, solid, with grilles in its sides."""
    out, half, eave = [], HALF["mainline"], EAVE["mainline"]
    if not driven:
        saloon(out, half, eave, -END, (28, 39), [(-26, 5), (-13, 2), (-1, 2), (11, 2), (21, 5)], DOORS["mainline_car"], (22, 25))
        out.append(("body", "roof", -half, eave, -END, 2 * half, 2, 2 * END))
        out.append(("body", "roof", -15, eave + 2, -END + 2, 30, 3, 2 * END - 4))
        out.append(("body", "roof", -7, eave + 5, -END + 5, 14, 2, 2 * END - 10))
        for ahead, aside in SEATS["mainline_car"]:
            seat(out, 16 * aside - 5, -16 * ahead, 10)
        running_gear(out, -END)
        end_wall(out, half, eave, -1)
        return out
    nose, rear, sill, head = -END + 1, -8, 28, 40  # its front wall stands back so its buffers are the end of it
    out.append(("body", "floor", -half, UNDER, nose, 2 * half, FLOOR - UNDER, END - nose))
    running_gear(out, nose - 0.5)
    # the cab, from the nose back to its rear wall
    for side in (-half, half - 1):
        out.append(("body", "body", side, FLOOR, nose + 2, 1, sill - FLOOR, rear - nose - 2))
        out.append(("body", "body", side, head, nose + 2, 1, eave - head, rear - nose - 2))
        out.append(("body", "body", side, sill, nose + 2, 1, head - sill, 2))
        out.append(("body", "body", side, sill, rear - 2, 1, head - sill, 2))
        out.append(("glass", "glass", side + 0.25, sill, nose + 4, 0.5, head - sill, rear - 2 - (nose + 4)))
    out.append(("body", "body", -half, FLOOR, nose, 2 * half, sill - FLOOR, 2))  # the nose, under the windscreen
    out.append(("body", "body", -half, head, nose, 2 * half, eave - head, 2))  # and over it
    for left in (-half, -1.5, half - 3):
        out.append(("body", "body", left, sill, nose, 3, head - sill, 2))
    out.append(("glass", "glass", -half + 3, sill, nose + 0.75, 2 * half - 6, head - sill, 0.5))
    out.append(("body", "band", -half, 21, nose - PROUD, 2 * half, 4, PROUD))
    for left in (-half + 3, half - 7):
        out.append(("lights", "lamp", left, 17.5, nose - PROUD, 4, 2.5, PROUD))
    out.append(("lights", "lamp", -2, head + 0.75, nose - PROUD, 4, 1.5, PROUD))
    out.append(("body", "under", -SKIRT, 6.5, nose, 2 * SKIRT, 4.5, 1.5))  # the buffer beam, its buffers and hook
    for left in (-SKIRT, SKIRT - 3):
        out.append(("body", "trim", left, 7, -END - NUB, 3, 3, 1 + NUB))
    out.append(("body", "trim", -1, 7.5, -END, 2, 2, 1))
    out.append(("body", "body", -half + 1, FLOOR, rear - 1, 2 * half - 2, eave - FLOOR, 1))  # the cab's rear wall
    out.append(("body", "roof", -half, eave, nose, 2 * half, 2, rear - nose))
    seat(out, -4, -16 * SEATS["mainline_train"][0][0], 8)  # the driver's
    # the engine room
    out.append(("body", "body", -half, FLOOR, rear, 2 * half, eave - 2 - FLOOR, END - rear))
    out.append(("body", "roof", -half + 2, eave - 2, rear, 2 * half - 4, 3, END - 1 - rear))
    for z in (4, 15):  # two roof fans
        out.append(("body", "trim", -8, eave + 1, z, 16, 1.5, 9))
    out.append(("body", "trim", -3, eave + 1, -5, 6, 4, 4))  # the exhaust
    door = (rear - 8, rear - 2)
    for face in (-half - PROUD, half):
        for z in (-3, 12):
            out.append(("body", "trim", face, 27, z, PROUD, 10, 11))  # the grilles
        for z0, z1 in between(nose, END, [door]):
            out.append(("body", "band", face, 21, z0, PROUD, 4, z1 - z0))
        out.append(("body", "door", face, FLOOR, door[0], PROUD, sill - FLOOR, door[1] - door[0]))  # the cab's door
        out.append(("body", "door", face, head, door[0], PROUD, eave - head, door[1] - door[0]))
        out.append(("body", "door", face, sill, door[0], PROUD, head - sill, 1))
        out.append(("body", "door", face, sill, door[1] - 1, PROUD, head - sill, 1))
        out.append(("body", "trim", face, UNDER, door[0], PROUD, FLOOR - UNDER, door[1] - door[0]))
    coupling(out, 1)
    tail_lamps(out, half)
    return out


# Where the riders sit, the driver first: (how far ahead of the vehicle's middle, how far to one side), in blocks. The
# metro's in single file on its one bench, a carriage of the mainline's two abreast.
SEATS = {
    "metro_train": [(0.9, 0), (0.1, 0), (-0.7, 0)],
    "metro_car": [(1.125, 0), (0.375, 0), (-0.375, 0), (-1.125, 0)],
    "mainline_train": [(0.95, 0)],
    "mainline_car": [(a, b) for a in (0.6875, 0, -0.6875) for b in (0.625, -0.625)],
}
# The box the game collides: a minecart's width, so a train never stands in the platform beside its rail, and two
# blocks and a half high (it was one, which is all below a floor that is level with the platform: a click on the
# doors found nothing). The height has a price: on a sloping rail the game lifts a minecart a block while it moves it
# along (OldMinecartBehavior.moveAlongTrack), so over a slope this box needs three blocks and a half clear, and four
# and a half where two slopes follow. CityWorld's lowest roof over a track is four (a railway's bore under another
# line, whose ramps are never two slopes together), the subway's, whose ramps are, five.
BOX_WIDE, BOX_HIGH = 0.98, 2.5


def boxes(kind):
    family, driven, _ = KINDS[kind]
    return metro(driven) if family == "metro" else mainline(driven)


def extent(kind):
    """(half its greatest width, its top), in pixels."""
    its = boxes(kind)
    return max(max(-b[2], b[2] + b[5]) for b in its), max(b[3] + b[6] for b in its)


def pick(kind):
    """How far past the box a click still finds the train: to the saloon's side."""
    return round(extent(kind)[0] / 16 - BOX_WIDE / 2, 4)


# ---- the space CityWorld leaves (its source under src/main/java/me/daddychurchill/CityWorld, 8.2 working tree, 2026-12-28;
# Cyberpunk's scripts/trains.py has the same table, and its PLAN.md 6q the account) ---------------------------------
# A section is what stands across the track at one kind of place: solid rectangles (x0, x1, y0, y1, what) in a box's own
# measure, the track's middle at x 0. `twin`: where the other track's middle is. `known`: what this section is known to
# fail, and why: said each time, and never silently.
def up(j0, j1=None):
    """The pixels of blocks j0..j1 up from the rail's own (0)."""
    return 16 * j0 - 1, 16 * (j0 if j1 is None else j1) + 15


def both_halves(middle, solids):
    """The solids, and their mirror image about x = middle."""
    return solids + [(2 * middle - x1, 2 * middle - x0, y0, y1, what) for x0, x1, y0, y1, what in solids]


# Support/Subway.java hall(): rails across on 6 and 9, the platform's blocks at the rail's own height on 1..5 and 10..14,
# the ceiling at floor + 7
HALL = both_halves(24, [(-88, -8, *up(0), "platform"), (-104, -88, *up(0, 5), "hall wall"), (-104, 24, *up(6), "ceiling")])
SECTIONS = {
    "metro": {
        # between the tracks (across 7 and 8) from 8.2: a plinth the height of the platform, over it a wall block's
        # column (fittings/subway_pillar), its post four in from the cell's sides, joined to its pair
        "subway hall": dict(twin=48, solids=HALL + [(8, 40, *up(0), "plinth"), (12, 36, *up(1, 5), "column")]),
        "subway hall of a world made before 8.2": dict(twin=48, solids=HALL + [(8, 40, *up(0, 5), "whole pillar")], known={
            "whole pillar": "the pillars there are whole blocks, 8 from the middle of each track: any saloon wider than "
                            "a block passes through them"}),
        # tunnel(), lo(), hi(): inside across 5..10 for the rail's block and two more, 6..9 for two more, then 7..8
        "subway tunnel": dict(twin=48, solids=both_halves(24, [
            (-40, -24, *up(0, 2), "tunnel wall"), (-40, -8, *up(3, 4), "tunnel wall"), (-40, 8, *up(5), "tunnel roof"),
            (-40, 24, *up(6), "tunnel roof"), (-18, -14, 37, 41, "rod of light")])),
    },
    "mainline": {
        # worldgen/StationDrawing.java: a station of a kind has its platform on rows 2..4 from the track, a flat canopy
        # over them, a pitched one over 1..5, its posts in the edge row
        "station of a kind": dict(twin=-64, solids=[
            (24, 72, *up(0), "platform"), (24, 40, *up(1, 3), "canopy post"), (8, 88, *up(4), "pitched canopy")]),
        # worldgen/CountryRailDrawing.java drawStation(): the plain platform's edge is the cell next to the track's, a
        # roof five over it, a lantern hung under that two cells from the track
        "plain platform": dict(twin=64, solids=both_halves(32, [
            (-72, -8, *up(0), "platform"), (-72, -8, *up(4), "platform roof"), (-40, -24, *up(3), "lantern")])),
        # deck(), arch(): a viaduct's parapets two cells from its tracks
        "viaduct": dict(twin=64, solids=[(-40, -24, *up(0), "parapet"), (88, 104, *up(0), "parapet")]),
        # bore(), two tracks: beside the track three blocks clear under an upturned stair, over it four, then five
        "bore for two tracks": dict(twin=64, solids=both_halves(32, [
            (-40, -24, *up(0, 6), "bore wall"), (-24, -16, 47, 63, "haunch"), (-24, -8, 55, 63, "haunch"),
            (-24, -8, *up(4, 6), "bore roof"), (-8, 0, 63, 79, "haunch"), (-8, 8, 71, 79, "haunch"),
            (-8, 32, *up(5, 6), "bore roof")])),
        # the same with one track and another line's floor right over it: the crown a block lower
        "low bore": dict(twin=None, solids=both_halves(0, [
            (-40, -24, *up(0, 5), "bore wall"), (-24, -16, 47, 63, "haunch"), (-24, -8, 55, 63, "haunch"),
            (-24, 0, *up(4, 5), "bore roof")])),
    },
}
COUPLED = 3.35 * 16  # CityWorld parks coupled vehicles so far apart, middle to middle (Support/Railway.java SPACING)


def measure(vehicles=None):
    """Every vehicle against every section of its line, on either track. Answers (faults, known faults)."""
    faults, known = [], []
    for kind, (family, _, _) in KINDS.items():
        its = vehicles[kind] if vehicles else boxes(kind)
        for name, section in SECTIONS[family].items():
            twin, found = section["twin"], {}
            for _, _, left, foot, _, wide, high, _ in its:
                for at in {0, twin or 0}:
                    for x0, x1, y0, y1, what in section["solids"]:
                        over = min(left + at + wide, x1) - max(left + at, x0)
                        if over > 0 and foot < y1 and foot + high > y0:
                            found.setdefault(what, []).append(over)
            half = max(max(-b[2], b[2] + b[5]) for b in its)
            if twin and 2 * half > abs(twin):
                found["other track's train"] = [2 * half - abs(twin)]
            for what, overs in sorted(found.items()):
                (known if what in section.get("known", {}) else faults).append(
                    f"{kind} in the {name}: {len(overs)} times a box in the {what}, up to {max(overs):g} px")
        reach = max(max(-b[4], b[4] + b[7]) for b in its)
        if 2 * reach > COUPLED:
            faults.append(f"{kind} is {2 * reach:g} long with its couplings: over the {COUPLED:g} CityWorld parks them apart")
        if family == "metro" and max(b[3] + b[6] for b in its) > 47:
            faults.append(f"{kind} is higher than a tunnel's shoulder (47)")
        wide_below = [b for b in its if b[3] < PLATFORM and max(-b[2], b[2] + b[5]) > 8]
        if wide_below:
            faults.append(f"{kind} has {len(wide_below)} boxes wider than a block below the platform's top")
    return faults, known


def patches(family):
    """{material: (left, top, wide, high)} on the family's sheet: each as big as the biggest box of it (a box
    of w, h, d unwraps 2(w + d) across and d + h down), set out in rows, tallest first, a pixel apart."""
    need = {}
    for kind, (its, _, _) in KINDS.items():
        if its != family:
            continue
        for _, material, _, _, _, wide, high, deep in boxes(kind):
            w, h = need.get(material, (0, 0))
            need[material] = (max(w, math.ceil(2 * (wide + deep))), max(h, math.ceil(deep + high)))
    out, x, y, row = {}, 0, 0, 0
    for material, (w, h) in sorted(need.items(), key=lambda item: (-item[1][1], item[0])):
        if x + w > SHEET:
            x, y, row = 0, y + row + 1, 0
        out[material] = (x, y, w, h)
        x, row = x + w + 1, max(row, h)
    if y + row > SHEET or any(w > SHEET for _, _, w, _ in out.values()):
        raise SystemExit(f"kit_trains: the {family}'s boxes do not fit a {SHEET} pixel sheet")
    return out


def skin(family):
    """The family's sheet: each material's patch filled with its colour, grained."""
    rnd = random.Random("kit train " + family)
    img = Image.new("RGBA", (SHEET, SHEET), (0, 0, 0, 0))
    for material, (x0, y0, w, h) in sorted(patches(family).items()):
        r, g, b, a, grain = SKINS[family][material]
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                d = rnd.randint(-grain, grain) if grain else 0
                img.putpixel((x, y), (max(0, min(255, r + d)), max(0, min(255, g + d)), max(0, min(255, b + d)), a))
    return img


def _f(n):
    return f"{float(n)}F"


def slide(kind):
    """How far each leaf of its doors goes to open: its own width (nothing, for one with no doors)."""
    return (DOORS[kind][0][1] - DOORS[kind][0][0]) / 2 if DOORS[kind] else 0


def java(path, write):
    """client/TrainMeshes.java: the four meshes, a part to each way of drawing."""
    methods = []
    for kind, (family, _, _) in KINDS.items():
        at = patches(family)
        lines = []
        for part, material, left, foot, front, wide, high, deep in boxes(kind):
            u, v = at[material][:2]
            if "/" in part:  # a door's leaf: "body/left_fore" is the first of the body's four
                part, leaf = part.split("/")
                part = f"{part}Leaves[{LEAVES.index(leaf)}]"
            lines.append(f"        {part}.texOffs({u}, {v}).addBox({_f(left)}, {_f(24 - foot - high)}, {_f(front)}, "
                         f"{_f(wide)}, {_f(high)}, {_f(deep)});")
        methods.append(f"""    private static LayerDefinition {kind}() {{
        CubeListBuilder body = CubeListBuilder.create(), lights = CubeListBuilder.create(), glass = CubeListBuilder.create();
        CubeListBuilder[] bodyLeaves = leaves(), glassLeaves = leaves();
{chr(10).join(lines)}
        return layer(body, lights, glass, bodyLeaves, glassLeaves);
    }}
""")
    cases = "\n".join(f'            case "{kind}" -> {kind}();' for kind in KINDS)
    slides = "\n".join(f'            case "{kind}" -> {_f(slide(kind))};' for kind in KINDS)
    write(path, f"""package com.sablednah.cityworldcitykit.client;

import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.model.geom.builders.CubeListBuilder;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;
import net.minecraft.client.model.geom.builders.PartDefinition;

/**
 * GENERATED by scripts/gen_kit.py (scripts/kit_trains.py): do not edit, change its boxes there and re-run. The trains'
 * meshes: PLACEHOLDERS, boxes until an artist draws them. A mesh has three parts, each drawn its own way
 * (TrainRenderer): the body, the lights (at full brightness) and the glass (see-through, after everything solid).
 * Its nose is toward -z and it stands on the rail's surface. Every box of a material starts at that material's patch
 * of the family's sheet (textures/entity/train/), which the same script paints.
 */
public final class TrainMeshes {{

    private TrainMeshes() {{
    }}

    /** The mesh of the vehicle of this id (TrainEntity.Kind's). */
    public static LayerDefinition mesh(String kind) {{
        return switch (kind) {{
{cases}
            default -> throw new IllegalArgumentException("no train is called " + kind);
        }};
    }}

    /** The door leaves that slide (TrainModel): the left side's and the right's, those that go toward the nose and the tail. */
    public static final String[] LEAVES = {{{", ".join(f'"{leaf}"' for leaf in LEAVES)}}};

    /** How far each leaf slides to open, in the model's pixels: its own width. */
    public static float slide(String kind) {{
        return switch (kind) {{
{slides}
            default -> throw new IllegalArgumentException("no train is called " + kind);
        }};
    }}

    private static CubeListBuilder[] leaves() {{
        CubeListBuilder[] out = new CubeListBuilder[LEAVES.length];
        for (int i = 0; i < out.length; i++)
            out[i] = CubeListBuilder.create();
        return out;
    }}

    private static LayerDefinition layer(CubeListBuilder body, CubeListBuilder lights, CubeListBuilder glass,
            CubeListBuilder[] bodyLeaves, CubeListBuilder[] glassLeaves) {{
        MeshDefinition mesh = new MeshDefinition();
        PartDefinition root = mesh.getRoot();
        PartDefinition solid = root.addOrReplaceChild("body", body, PartPose.ZERO);
        root.addOrReplaceChild("lights", lights, PartPose.ZERO);
        PartDefinition panes = root.addOrReplaceChild("glass", glass, PartPose.ZERO);
        for (int i = 0; i < LEAVES.length; i++) {{
            solid.addOrReplaceChild(LEAVES[i], bodyLeaves[i], PartPose.ZERO);
            panes.addOrReplaceChild(LEAVES[i], glassLeaves[i], PartPose.ZERO);
        }}
        return LayerDefinition.create(mesh, {SHEET}, {SHEET});
    }}

{chr(10).join(methods)}}}
""")


def sizes(path, write):
    """entity/TrainSizes.java: what the entity takes from the boxes."""
    cases = lambda value: "\n".join(f'            case "{kind}" -> {value(kind)};' for kind in KINDS)
    seats = lambda kind: "new double[][] {" + ", ".join(f"{{{a:g}, {b:g}}}" for a, b in SEATS[kind]) + "}"
    top = lambda kind: _f(extent(kind)[1] / 16)
    doors = lambda kind: "new double[] {" + ", ".join(str(-(z0 + z1) / 32) for z0, z1 in DOORS[kind]) + "}"
    write(path, f"""package com.sablednah.cityworldcitykit.entity;

/**
 * GENERATED by scripts/gen_kit.py (scripts/kit_trains.py): do not edit, change the boxes there and re-run. What a
 * train's entity takes from its model, in blocks: the box the game collides, how far past it a click finds the train,
 * where its riders sit and how high its roof is.
 */
public final class TrainSizes {{

    private TrainSizes() {{
    }}

    /** The box the game collides: a minecart's width, and high enough to be found from a platform (KitEntities). */
    public static final float BOX_WIDE = {_f(BOX_WIDE)}, BOX_HIGH = {_f(BOX_HIGH)};
    /** How high over the rail a rider's seat is (its cushion's top, in the model). */
    public static final double SEAT_HEIGHT = {BENCH / 16 + 0.0125};

    /** A seat to each rider, the driver's first: how far ahead of the vehicle's middle, and how far to one side. */
    public static double[][] seats(String kind) {{
        return switch (kind) {{
{cases(seats)}
            default -> throw new IllegalArgumentException("no train is called " + kind);
        }};
    }}

    /** Its doors, the same on both sides: how far ahead of the vehicle's middle each one's is. */
    public static double[] doors(String kind) {{
        return switch (kind) {{
{cases(doors)}
            default -> throw new IllegalArgumentException("no train is called " + kind);
        }};
    }}

    /** Half its greatest width. */
    public static float halfWide(String kind) {{
        return switch (kind) {{
{cases(lambda kind: _f(extent(kind)[0] / 16))}
            default -> throw new IllegalArgumentException("no train is called " + kind);
        }};
    }}

    /** Its top over the rail: its name is shown over it. */
    public static float top(String kind) {{
        return switch (kind) {{
{cases(top)}
            default -> throw new IllegalArgumentException("no train is called " + kind);
        }};
    }}

    /** How far past the box a click still finds it: to the saloon's side. */
    public static float pickRadius(String kind) {{
        return switch (kind) {{
{cases(lambda kind: _f(pick(kind)))}
            default -> throw new IllegalArgumentException("no train is called " + kind);
        }};
    }}
}}
""")


# The four in the hand: a side view sixteen pixels long, nose to the left. '#' body, 'b' the band, 'd' a door,
# 'r' the roof, 'g' glass, '=' what is under the floor, 'o' a wheel, 'h' a headlamp, 't' a tail lamp, 's' the board.
ICONS = {
    "metro_train": [
        "...rrrrrrrrrrrr.",
        ".s#############.",
        ".gg#gdg#g#gdg##.",
        ".gg#gdg#g#gdg##.",
        ".bbbbdbbbbbdbbb.",
        ".h###d#####d##t.",
        "..oo.==..==.oo..",
    ],
    "metro_car": [
        "..rrrrrrrrrrrr..",
        ".##############.",
        ".#g#gdg#g#gdg##.",
        ".#g#gdg#g#gdg##.",
        ".bbbbdbbbbbdbbb.",
        ".####d#####d###.",
        "..oo.==..==.oo..",
    ],
    "mainline_train": [
        "..rrrrrr=r==r=..",
        ".###############",
        ".gg############.",
        ".gg###==###==##.",
        ".bbbbbbbbbbbbbb.",
        "h#############t.",
        "o.oo.====..oo...",
    ],
    "mainline_car": [
        "...rrrrrrrrrr...",
        ".rrrrrrrrrrrrrr.",
        ".d#g#g#g#g#g#d#.",
        ".dbbbbbbbbbbbd#.",
        ".d###########d#.",
        ".d###########d#.",
        "..oo.==..==.oo..",
    ],
}
ICON_COLOUR = {"#": "body", "b": "band", "d": "door", "r": "roof", "g": "glass", "=": "under", "o": "trim",
               "h": "lamp", "t": "tail", "s": "sign"}


def icon(kind):
    colours = SKINS[KINDS[kind][0]]
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, row in enumerate(ICONS[kind]):
        for x, ch in enumerate(row):
            if ch == ".":
                continue
            r, g, b = colours[ICON_COLOUR[ch]][:3]
            if ch == "#":
                tone = 1.0 - 0.04 * y  # a little darker toward the ground
                r, g, b = int(r * tone), int(g * tone), int(b * tone)
            img.putpixel((x, y + 5), (r, g, b, 255))
    return img


# ---- the markers -------------------------------------------------------------------------------------------------
# Two plain blocks a player lays UNDER a rail: a train in automatic mode stops over one. Their rows are in
# gen_kit.py's BLOCKS (so they are registered, named, dropped and dug as its cubes are); their pictures are here.
MARKERS = {"station_marker": (40, 104, 204), "terminus_marker": (232, 160, 30)}


def marker_pictures(bid):
    """Its top (a ring and a spot of its colour on grey, seen round the rail that lies on it) and its side (a band)."""
    colour = MARKERS[bid]
    rnd = random.Random("kit " + bid)
    grey = lambda: tuple(150 + rnd.randint(-5, 5) for _ in range(3)) + (255,)
    top, side = Image.new("RGBA", (16, 16)), Image.new("RGBA", (16, 16))
    for y in range(16):
        for x in range(16):
            ring = max(abs(x - 7.5), abs(y - 7.5))
            top.putpixel((x, y), colour + (255,) if 5 < ring < 7 or ring < 2 else grey())
            side.putpixel((x, y), colour + (255,) if 6 <= y <= 9 else grey())
    return top, side


def markers(write, assets):
    for bid in MARKERS:
        top, side = marker_pictures(bid)
        os.makedirs(os.path.join(assets, "textures/block"), exist_ok=True)
        top.save(os.path.join(assets, f"textures/block/{bid}_top.png"))
        side.save(os.path.join(assets, f"textures/block/{bid}_side.png"))
        write(os.path.join(assets, f"models/block/{bid}.json"),
              {"parent": "minecraft:block/cube_bottom_top",
               "textures": {"top": f"{MODID}:block/{bid}_top", "bottom": f"{MODID}:block/{bid}_top",
                            "side": f"{MODID}:block/{bid}_side"}})
        write(os.path.join(assets, f"blockstates/{bid}.json"), {"variants": {"": {"model": f"{MODID}:block/{bid}"}}})


# ---- how each is made (placeholders, in the manner of Cyberpunk's: a carriage is a minecart glazed and walled in
# iron over a floor; a driving car is a carriage with something to drive it) ---------------------------------------
def _id(name):
    return f"{MODID}:{name[1:]}" if name.startswith("@") else f"minecraft:{name}"


def shaped(rows, key, count=1):
    return {"type": "minecraft:crafting_shaped", "category": "misc", "pattern": rows,
            "key": {letter: _id(item) for letter, item in key.items()}, "count": count}


def shapeless(items, count=1):
    return {"type": "minecraft:crafting_shapeless", "category": "misc", "ingredients": [_id(i) for i in items],
            "count": count}


RECIPES = {
    "metro_car": shaped(["IGI", "IMI", "SSS"], {"I": "iron_ingot", "G": "glass_pane", "M": "minecart",
                                                 "S": "smooth_stone_slab"}),
    "metro_train": shapeless(["@metro_car", "redstone_block"]),
    "mainline_car": shaped(["IGI", "IMI", "III"], {"I": "iron_ingot", "G": "glass_pane", "M": "minecart"}),
    "mainline_train": shapeless(["@mainline_car", "redstone_block", "blast_furnace"]),
    "station_marker": shapeless(["smooth_stone", "lapis_lazuli"]),
    "terminus_marker": shapeless(["smooth_stone", "gold_ingot"]),
}


def recipes(write, data):
    for item, recipe in RECIPES.items():
        recipe = dict(recipe)
        count = recipe.pop("count")
        recipe["result"] = {"id": f"{MODID}:{item}", "count": count}
        write(os.path.join(data, MODID, "recipe", item + ".json"), recipe)
        # the recipe book shows it once the player holds the first thing it is made of
        first = (list(recipe["key"].values()) if "key" in recipe else recipe["ingredients"])[0]
        have = "has_" + first.split(":")[1]
        write(os.path.join(data, MODID, "advancement/recipes", item + ".json"), {
            "parent": "minecraft:recipes/root",
            "criteria": {have: {"conditions": {"items": [{"items": first}]}, "trigger": "minecraft:inventory_changed"},
                         "has_the_recipe": {"conditions": {"recipe": f"{MODID}:{item}"},
                                            "trigger": "minecraft:recipe_unlocked"}},
            "requirements": [["has_the_recipe", have]],
            "rewards": {"recipes": [f"{MODID}:{item}"]}})


# ---- the data ----------------------------------------------------------------------------------------------------
# CityWorld parks a train from entity type tags (its Support/Railway.java): `subway/locomotive` and
# `subway/carriage` in a subway hall, and from 8.2 `railway/locomotive` and `railway/carriage` on a railway above
# ground (CityWorld 8.1 parks the subway's pair there too). The PLAIN tags, for every world: a look's own copy
# (Cyberpunk's) stands in for them in that look's worlds.
PARKED = {
    "subway/locomotive": ["metro_train"], "subway/carriage": ["metro_car"],
    "railway/locomotive": ["mainline_train"], "railway/carriage": ["mainline_car"],
}
# What a train of the kit takes for a train on its line (it stops a coupling's length short of one): its own four,
# and where they are installed Cyberpunk's and Choo Choo's.
OTHER_TRAINS = ["cityworld_cyberpunk:maglev_train", "cityworld_cyberpunk:maglev_car", "cityworld_cyberpunk:metro_train",
                "cityworld_cyberpunk:metro_car", "choochoo:locomotive", "choochoo:passenger_cart"]
# What a train in automatic mode stops for (entity/TrainEntity.java). Under its rail: a stop (it waits, and goes
# on) or a terminus (it waits, and goes back). The kit's markers, and the two blocks CityWorld lays under a
# platform's stop rail when Improvement Minecarts is installed (Support/Railway.java: STOP_BLOCK, TERMINUS_BLOCK).
# Beside its rail, at the rail's height: a platform's edge, of which it stops at the middle. The yellow line of a
# CityWorld subway hall (Support/Subway.java: EDGE); a railway's platform has smooth stone there, which is also a
# tunnel's wall and is not listed.
STOPS = {
    "station_stop": [f"{MODID}:station_marker", "minecraft:lapis_block"],
    "station_terminus": [f"{MODID}:terminus_marker", "minecraft:gold_block"],
    "platform_edge": ["minecraft:yellow_concrete"],
}


def tags(write, data):
    for tag, ids in PARKED.items():
        write(os.path.join(data, "cityworld/tags/entity_type", tag + ".json"),
              {"replace": False, "values": [f"{MODID}:{i}" for i in ids]})
    write(os.path.join(data, MODID, "tags/entity_type/trains.json"),
          {"replace": False, "values": [f"{MODID}:{k}" for k in KINDS] + [{"id": i, "required": False} for i in OTHER_TRAINS]})
    for tag, ids in STOPS.items():
        write(os.path.join(data, MODID, "tags/block", tag + ".json"), {"replace": False, "values": ids})


LANG = {
    f"{MODID}.configuration.trains": "Trains",
    f"{MODID}.configuration.trains.tooltip": "The metro and mainline trains: how fast, how hard they pull away and brake, how far apart they couple, and how one runs by itself.",
    f"{MODID}.configuration.trainTopSpeed": "Top speed",
    f"{MODID}.configuration.trainTopSpeed.tooltip": "A train's top speed with a driver, in blocks a tick. A minecart's is 0.4, which is 8 blocks a second.",
    f"{MODID}.configuration.trainAcceleration": "Acceleration",
    f"{MODID}.configuration.trainAcceleration.tooltip": "How much speed a tick of throttle adds, in blocks a tick.",
    f"{MODID}.configuration.trainBraking": "Braking",
    f"{MODID}.configuration.trainBraking.tooltip": "How much speed a tick of braking takes off, in blocks a tick: the driver's brake, a train nobody is driving, and a train in automatic mode coming to a stop.",
    f"{MODID}.configuration.trainCouplingLength": "Coupling length",
    f"{MODID}.configuration.trainCouplingLength.tooltip": "How far apart coupled vehicles ride, middle to middle, in blocks. CityWorld parks them 3.35 apart.",
    f"{MODID}.configuration.trainAutomatic": "Automatic mode",
    f"{MODID}.configuration.trainAutomatic.tooltip": "Whether a train can be switched to run by itself (the driver's jump key). Off: every train is driven by hand.",
    f"{MODID}.configuration.trainCruiseSpeed": "Automatic: cruise speed",
    f"{MODID}.configuration.trainCruiseSpeed.tooltip": "The speed a train in automatic mode runs at, in blocks a tick (never more than the top speed).",
    f"{MODID}.configuration.trainStationDwell": "Automatic: wait at a station",
    f"{MODID}.configuration.trainStationDwell.tooltip": "How long a train in automatic mode waits at a station and at the end of the line, in ticks (20 to a second).",
    f"message.{MODID}.train.driving": "%s: automatic on or off. Forward and back drive.",
    f"message.{MODID}.train.auto_on": "Automatic: on. It stops at stations and turns back at the end of the line.",
    f"message.{MODID}.train.auto_off": "Automatic: off. The driver has the controls.",
    f"message.{MODID}.train.auto_disabled": "Automatic mode is switched off on this server.",
    f"{MODID}.configuration.trainCouplingReach": "Coupling by hand: reach",
    f"{MODID}.configuration.trainCouplingReach.tooltip": "How near the free end of a train a vehicle must be to be coupled to it, in blocks, middle to middle. A train's item used on a rail this near the end of a train on the same track joins it; sneak and use a loose carriage to couple it, or a coupled vehicle to let it go.",
    f"{MODID}.configuration.trainStartAutomatic": "Parked trains start on automatic",
    f"{MODID}.configuration.trainStartAutomatic.tooltip": "A train CityWorld parked at a station or in a subway hall starts in automatic mode the first time it is loaded: it waits one station's wait and sets off. Off: it stands until someone drives or switches it. It changes nothing for a train that has been loaded before, nor for one a player stands.",
    f"{MODID}.configuration.trainBlockedPatience": "Automatic: patience behind a train",
    f"{MODID}.configuration.trainBlockedPatience.tooltip": "How long a train in automatic mode stands behind another train in its way before it goes back the way it came, in ticks (20 to a second). Keep it longer than the wait at a station. 0: it never turns back.",
    f"{MODID}.configuration.trainEdgeWait": "Automatic: wait at the edge of the running area",
    f"{MODID}.configuration.trainEdgeWait.tooltip": "How long a train in automatic mode stands at the edge of the area the server is running (the simulation distance round the players) before it goes back the way it came, in ticks (20 to a second). 0: it stays at the edge until a player comes nearer.",
    f"message.{MODID}.train.coupled": "Coupled to the %s.",
    f"message.{MODID}.train.coupled_ahead": "Coupled: the %s follows this one.",
    f"message.{MODID}.train.uncoupled": "Uncoupled.",
    f"message.{MODID}.train.nothing_to_couple": "Nothing to couple to: it joins the free end of a train within reach on its own track.",
}


def write_all(lang, write, assets, data, java_dir):
    os.makedirs(os.path.join(assets, "textures/entity/train"), exist_ok=True)
    os.makedirs(os.path.join(assets, "textures/item"), exist_ok=True)
    for family in SKINS:
        skin(family).save(os.path.join(assets, f"textures/entity/train/{family}.png"))
    for kind, (_, _, name) in KINDS.items():
        icon(kind).save(os.path.join(assets, f"textures/item/{kind}.png"))
        write(os.path.join(assets, f"models/item/{kind}.json"),
              {"parent": "minecraft:item/generated", "textures": {"layer0": f"{MODID}:item/{kind}"}})
        write(os.path.join(assets, f"items/{kind}.json"), {"model": {"type": "minecraft:model", "model": f"{MODID}:item/{kind}"}})
        lang[f"item.{MODID}.{kind}"] = name
        lang[f"entity.{MODID}.{kind}"] = name
    lang.update(LANG)
    markers(write, assets)
    recipes(write, data)
    tags(write, data)
    java(os.path.join(java_dir, "client/TrainMeshes.java"), write)
    sizes(os.path.join(java_dir, "entity/TrainSizes.java"), write)


def check(bad, lang, assets, data, known):
    """What gen_kit.py's check does not see of the trains: each one's picture, names and recipe, the two sheets,
    every box inside its material's patch, and the tags naming what there is."""
    bad.extend(measure()[0])
    for kind, (family, _, _) in KINDS.items():
        for what, file in (("picture", f"textures/item/{kind}.png"), ("skin", f"textures/entity/train/{family}.png")):
            if not os.path.exists(os.path.join(assets, file)):
                bad.append(f"the train {kind} has no {what} ({file})")
        for key in (f"item.{MODID}.{kind}", f"entity.{MODID}.{kind}"):
            if key not in lang:
                bad.append(f"the train {kind} has no name ({key})")
        at = patches(family)
        for _, material, _, _, _, wide, high, deep in boxes(kind):
            if math.ceil(2 * (wide + deep)) > at[material][2] or math.ceil(deep + high) > at[material][3]:
                bad.append(f"a box of the train {kind} is bigger than the patch of its {material}")
    for key in LANG:
        if key not in lang:
            bad.append(f"the trains' text {key} is not in the lang file")
    for item, recipe in RECIPES.items():
        file = os.path.join(data, MODID, "recipe", item + ".json")
        if not os.path.exists(file) or not os.path.exists(os.path.join(data, MODID, "advancement/recipes", item + ".json")):
            bad.append(f"{item} has no recipe, or no advancement that shows it")
            continue
        written = json.load(open(file, encoding="utf-8"))
        named = list(written.get("key", {}).values()) + written.get("ingredients", []) + [written["result"]["id"]]
        for ref in named:
            if ref.startswith(MODID + ":") and ref not in known:
                bad.append(f"the recipe of {item} names {ref}, which the mod does not have")
    for tag, ids in PARKED.items():
        file = os.path.join(data, "cityworld/tags/entity_type", tag + ".json")
        if not os.path.exists(file) or json.load(open(file, encoding="utf-8"))["values"] != [f"{MODID}:{i}" for i in ids]:
            bad.append(f"CityWorld's train pool {tag} does not hold {', '.join(ids)}")
    for tag in STOPS:
        if not os.path.exists(os.path.join(data, MODID, "tags/block", tag + ".json")):
            bad.append(f"the tag {tag} a train in automatic mode reads is not there")
    if not os.path.exists(os.path.join(data, MODID, "tags/entity_type/trains.json")):
        bad.append("the tag of what a train takes for a train is not there")


# ---- by itself: the measure, and pictures of it ----------------------------------------------------------------------
def draw(out, open_=False):
    """Each line's trains looking along the track at every kind of place (red: in a solid; green: the platform's top),
    from the side at a platform with a rider in each seat, and as a shaded shape. The generator's numbers, not the game."""
    from PIL import ImageDraw
    os.makedirs(out, exist_ok=True)
    S = 6
    for family in SKINS:
        kinds = [k for k, v in KINDS.items() if v[0] == family]
        tint = lambda material, tone=1.0: tuple(int(c * tone) for c in SKINS[family][material][:3])
        for name, section in SECTIONS[family].items():
            sides = [at + 24 * way for at in (0, section["twin"] or 0) for way in (-1, 1)]
            x0, x1 = (pick_(sides + [q[i] for q in section["solids"]]) + 4 * way for i, pick_, way in ((0, min, -1), (1, max, 1)))
            y0, y1 = -8, 116 if family == "metro" else 100
            img = Image.new("RGB", (int((x1 - x0) * S), int((y1 - y0) * S)), (206, 212, 220))
            d = ImageDraw.Draw(img)
            rect = lambda a, b, c, e, **kw: d.rectangle([(a - x0) * S, (y1 - e) * S, (b - x0) * S - 1, (y1 - c) * S - 1], **kw)
            rect(x0, x1, y0, -1, fill=(110, 106, 100))
            for a, b, c, e, what in section["solids"]:
                rect(a, b, c, e, fill=(158, 152, 140), outline=(120, 114, 104))
            for at in sorted({0, section["twin"] or 0}):
                kind = kinds[0] if at == 0 else kinds[1]
                its = sorted(boxes(kind), key=lambda b: -b[4])
                for part, material, left, foot, z, wide, high, deep in its:
                    rect(at + left, at + left + wide, foot, foot + high, fill=tint(material))
                for _, _, left, foot, _, wide, high, _ in its:
                    for a, b, c, e, _ in section["solids"]:
                        if min(at + left + wide, b) > max(at + left, a) and min(foot + high, e) > max(foot, c):
                            rect(max(at + left, a), min(at + left + wide, b), max(foot, c), min(foot + high, e), fill=(255, 0, 0))
                w = BOX_WIDE * 8
                rect(at - w, at + w, 0, BOX_HIGH * 16, outline=(255, 0, 255))
            d.line([0, (y1 - PLATFORM) * S, img.width, (y1 - PLATFORM) * S], fill=(0, 170, 60))
            d.text((6, 4), f"{family}: {name}", fill=(0, 0, 0))
            img.save(os.path.join(out, f"train-{family}-{name.replace(' ', '-').replace('.', '')}.png"))
        # from the side: the driving car and a carriage, coupled
        img = Image.new("RGB", (int(118 * S), int(80 * S)), (206, 212, 220))
        d = ImageDraw.Draw(img)
        for n, kind in enumerate(kinds):
            z0 = 30 + n * COUPLED
            rect = lambda a, b, c, e, **kw: d.rectangle([(z0 + a) * S, (70 - e) * S, (z0 + b) * S - 1, (70 - c) * S - 1], **kw)
            for part, material, left, foot, z, wide, high, deep in sorted(boxes(kind), key=lambda b: -b[2]):
                rect(z, z + deep, foot, foot + high, fill=tint(material))
            for ahead, _ in SEATS[kind]:  # a rider: the seat's height is where a player's seat is, the head 20 px over it
                rect(-ahead * 16 - 4, -ahead * 16 + 4, BENCH + 12, BENCH + 20, outline=(255, 0, 255))
                rect(-ahead * 16 - 2, -ahead * 16 + 2, BENCH, BENCH + 12, outline=(255, 0, 255))
        d.line([0, (70 - PLATFORM) * S, img.width, (70 - PLATFORM) * S], fill=(0, 170, 60))
        d.line([0, 70 * S, img.width, 70 * S], fill=(60, 60, 60))
        img.save(os.path.join(out, f"train-{family}-side.png"))
        # shaded, a depth to each pixel: from above, before and to one side of the nose
        k, W, H = 7.0, 900, 700
        img, depth = Image.new("RGB", (W, H), (150, 186, 222)), [[-1e9] * W for _ in range(H)]
        px = img.load()
        ca, sa, ce, se = math.cos(0.72), math.sin(0.72), math.cos(0.45), math.sin(0.45)
        for n, kind in enumerate(kinds):
            for part, material, left, foot, z, wide, high, deep in boxes(kind):
                part, _, leaf = part.partition("/")
                if leaf and open_:
                    z += slide(kind) * (-1 if leaf.endswith("fore") else 1)
                z += n * COUPLED - 27
                lo, hi = (left, foot, z), (left + wide, foot + high, z + deep)
                for axis, at, tone in ((1, hi[1], 1.0), (0, hi[0], 0.78), (2, lo[2], 0.6)):  # its top, its side, its front
                    u, v = [i for i in range(3) if i != axis]
                    nu, nv = int((hi[u] - lo[u]) * k * 1.3) + 1, int((hi[v] - lo[v]) * k * 1.3) + 1
                    colour = tint(material, tone)
                    for i in range(nu + 1):
                        for j in range(nv + 1):
                            p = [0, 0, 0]
                            p[axis], p[u], p[v] = at, lo[u] + (hi[u] - lo[u]) * i / nu, lo[v] + (hi[v] - lo[v]) * j / nv
                            sx, away = p[0] * ca + p[2] * sa, -p[0] * sa + p[2] * ca
                            x, y = int(W / 2 + sx * k), int(H / 2 + 120 - (p[1] * ce + away * se) * k)
                            near = p[1] * se - away * ce
                            if 0 <= x < W and 0 <= y < H and near > depth[y][x]:
                                if part == "glass" and (x + y) % 2:
                                    continue
                                depth[y][x], px[x, y] = near, colour
        img.save(os.path.join(out, f"train-{family}-shape{'-open' if open_ else ''}.png"))


if __name__ == "__main__":
    if "--draw" in sys.argv:
        for open_ in (False, True):  # (the doors shut, then open: only the shaded shapes differ)
            draw(sys.argv[sys.argv.index("--draw") + 1], open_)
    faults_, known_ = measure()
    for line in known_:
        print("  known:", line)
    for line in faults_:
        print("  FAULT", line)
    print(f"kit_trains: {len(faults_)} faults, {len(known_)} known")
    sys.exit(1 if faults_ else 0)
