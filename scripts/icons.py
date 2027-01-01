#!/usr/bin/env python3
"""The icon in a slot, for what is bigger than a block. Since 1.21.6 the game cuts an item's picture off at the edge of its
slot, and before that it ran over its neighbours'. Whatever reaches past the slot is made small enough to fit it, with the
turn it is shown at left as it was: a model of its own for the item (models/item/<id>.json) whose parent is the block's.

    python3 scripts/icons.py            what every item's picture takes of the slot's 16 pixels, and which reach past it
"""
import glob
import json
import math
import os
import sys

MODID = "cityworld_citykit"
HALF = 8.0   # of the slot, in its pixels
NEAR = 0.05  # past the edge by less than this is not past it
# the game's own block/block, for a model that says nothing (and for the game's own shapes: a cube fits)
BLOCK = {"rotation": [30, 225, 0], "translation": [0, 0, 0], "scale": [0.625, 0.625, 0.625]}


def model_of(assets, ref):
    """(boxes, how it is shown in a slot) of one of our models, its parents asked as the game asks them."""
    boxes = gui = None
    while ref.startswith(MODID + ":"):
        m = json.load(open(os.path.join(assets, "models", ref.split(":", 1)[1] + ".json"), encoding="utf-8"))
        boxes = boxes or m.get("elements")
        gui = gui or m.get("display", {}).get("gui")
        ref = m.get("parent", "")
    return boxes, {**{"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [1, 1, 1]}, **(gui or BLOCK)}


def turn(p, axis, degrees):
    a = math.radians(degrees)
    i, j = {"x": (1, 2), "y": (2, 0), "z": (0, 1)}[axis]
    p = list(p)
    p[i], p[j] = p[i] * math.cos(a) - p[j] * math.sin(a), p[i] * math.sin(a) + p[j] * math.cos(a)
    return p


def corners(box):
    """A box's eight corners, turned as the box is."""
    for n in range(8):
        p = [box["to" if n >> i & 1 else "from"][i] for i in range(3)]
        r = box.get("rotation")
        if r:
            about = r.get("origin", [8, 8, 8])
            p = [p[i] - about[i] for i in range(3)]
            turns = [(r["axis"], r["angle"])] if "axis" in r else [(a, r.get(a, 0)) for a in "xyz"]
            for axis, degrees in turns:  # (x, then y, then z, as the game's own reader multiplies them)
                p = turn(p, axis, degrees)
            if r.get("rescale") and "axis" in r:
                wide = 1 / math.cos(math.radians(r["angle"]))
                p = [p[i] * (1 if "xyz"[i] == r["axis"] else wide) for i in range(3)]
            p = [p[i] + about[i] for i in range(3)]
        yield p


def taken(boxes, gui):
    """Left, bottom, right, top of the picture in the slot's pixels, from the slot's middle, before it is moved."""
    xs, ys = [], []
    for box in boxes:
        for p in corners(box):
            p = [(p[i] - 8) * gui["scale"][i] for i in range(3)]
            for axis, degrees in zip("zyx", reversed(gui["rotation"])):
                p = turn(p, axis, degrees)
            xs.append(p[0])
            ys.append(p[1])
    return min(xs), min(ys), max(xs), max(ys)


def past(bounds, at):
    return max(-HALF - bounds[0] - at[0], -HALF - bounds[1] - at[1], bounds[2] + at[0] - HALF, bounds[3] + at[1] - HALF)


def worn(definition):
    """The models an item's definition shows, where it shows plain models."""
    m = definition["model"]
    if m["type"] == "minecraft:composite":
        return m["models"]
    return [m] if m["type"] == "minecraft:model" else []


def measure(assets):
    """id -> (the definition, its models' (boxes, gui), the picture's bounds, how far past the slot it reaches)."""
    for path in sorted(glob.glob(os.path.join(assets, "items", "*.json"))):
        definition = json.load(open(path, encoding="utf-8"))
        shown = [model_of(assets, one["model"]) for one in worn(definition)]
        shown = [(boxes, gui) for boxes, gui in shown if boxes]
        if not shown:
            continue  # a flat picture, or the game's own shape
        all_of = [taken(boxes, gui) for boxes, gui in shown]
        bounds = [min(b[0] for b in all_of), min(b[1] for b in all_of), max(b[2] for b in all_of), max(b[3] for b in all_of)]
        if len({json.dumps(gui) for _, gui in shown}) > 1:
            raise SystemExit(f"icons: {path}: two models shown two ways")
        yield os.path.basename(path)[:-5], definition, shown[0][1], bounds, past(bounds, shown[0][1]["translation"])


def fit(assets, write):
    made = 0
    for bid, definition, gui, bounds, over in list(measure(assets)):
        if over <= NEAR:
            continue
        less = min(1.0, 2 * HALF / (bounds[2] - bounds[0]), 2 * HALF / (bounds[3] - bounds[1]))
        less = math.floor(less * 1000) / 1000
        at = list(gui["translation"])
        for i in (0, 1):  # as near to where it was as leaves it whole
            at[i] = round(min(HALF - bounds[2 + i] * less, max(-HALF - bounds[i] * less, at[i])), 3)
        new = {"rotation": gui["rotation"], "translation": at, "scale": [round(s * less, 4) for s in gui["scale"]]}
        models = worn(definition)
        for n, one in enumerate(models):
            name = bid if len(models) == 1 else f"{bid}_{n}"
            path = os.path.join(assets, "models/item", name + ".json")
            if os.path.exists(path):
                raise SystemExit(f"icons: {path} is there already")
            write(path, {"parent": one["model"], "display": {"gui": new}})
            one["model"] = f"{MODID}:item/{name}"
        write(os.path.join(assets, "items", bid + ".json"), definition)
        made += 1
    left = [(bid, round(over, 2)) for bid, _, _, _, over in measure(assets) if over > NEAR]
    if left:
        raise SystemExit(f"icons: still past the slot: {left}")
    print(f"icons: {made} made to fit their slot")


if __name__ == "__main__":
    all_ = list(measure(sys.argv[1] if len(sys.argv) > 1 else
                        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src/main/resources/assets", MODID)))
    reach = sorted(((round(over, 2), bid) for bid, _, _, _, over in all_ if over > NEAR), reverse=True)
    print(f"{len(all_)} items measured, {len(reach)} reach past the slot")
    for over, bid in reach:
        print(f"  {bid}: {over} pixels")
