#!/usr/bin/env python3
"""Draw the kit's block models without the game: a picture of a few blocks as their blockstates and models say
they are, for looking at a new model's shape before anyone starts a client.

    python3 scripts/render_models.py out.png [--from se|sw|ne|nw] [--below] [--scale 6] "x,y,z id[prop=value,...]" ...

(--below looks up from underneath: for what hangs from a ceiling.)

Each block is "x,y,z" (east, up, south, in blocks), then the block's id in this mod, then the properties its
blockstate file asks about, e.g.  "0,0,0 slate_tile_roof[facing=north,half=bottom,shape=straight]".

WHAT IT IS AND IS NOT. It reads the same files the game reads (blockstates, models, pictures; the game's own
pictures from the resources jar under build/moddev/artifacts) and applies what the game's source says it does: an
element's rotation about its origin (right-handed, as JOML's), a face's picture laid by its uv (or the default
FaceBakery.defaultFaceUV gives), a blockstate's x then y turn, see-through pixels cut out, part-clear pixels (a
pane of glass) laid over what is behind them by their alpha, faces seen from behind not drawn. It does NOT hide faces by cullface, light anything as the game does, or prove the game agrees: it is a
drawing made from a reading of the game's source, not the game. A model that looks right here has still NOT been
seen on a client.
"""
import glob
import io
import json
import os
import re
import sys
import zipfile

import numpy as np
from PIL import Image

MODID = "cityworld_citykit"
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ASSETS = os.path.join(ROOT, "src/main/resources/assets", MODID)
_JAR = None
_TEX = {}


def game_file(path):
    global _JAR
    if _JAR is None:
        jars = glob.glob(os.path.join(ROOT, "build/moddev/artifacts/*client-extra*.jar"))
        if not jars:
            raise SystemExit("render_models: no resources jar under build/moddev/artifacts (run a gradle build once)")
        _JAR = zipfile.ZipFile(jars[0])
    return _JAR.read(path)


def texture(ref):
    if ref not in _TEX:
        ns, path = ref.split(":", 1) if ":" in ref else ("minecraft", ref)
        if ns == MODID:
            img = Image.open(os.path.join(ASSETS, "textures", path + ".png"))
        else:
            img = Image.open(io.BytesIO(game_file(f"assets/{ns}/textures/{path}.png")))
        _TEX[ref] = np.asarray(img.convert("RGBA"))
    return _TEX[ref]


def cube(faces):
    return [{"from": [0, 0, 0], "to": [16, 16, 16], "faces": {f: {"texture": t} for f, t in faces.items()}}]


def model(ref):
    """(elements, textures) of a model, with the few parents of the game's that the kit uses built in."""
    ns, path = ref.split(":", 1)
    if ns != MODID:
        if path == "block/cube_all":
            return cube({f: "#all" for f in ("north", "south", "east", "west", "up", "down")}), {}
        if path == "block/cube":
            return cube({f: "#" + f for f in ("north", "south", "east", "west", "up", "down")}), {}
        if path == "block/cube_bottom_top":
            return cube(dict({f: "#side" for f in ("north", "south", "east", "west")}, up="#top", down="#bottom")), {}
        if path in ("block/slab", "block/slab_top"):
            y = 8 if path.endswith("top") else 0
            e = cube(dict({f: "#side" for f in ("north", "south", "east", "west")}, up="#top", down="#bottom"))
            e[0]["from"][1], e[0]["to"][1] = y, y + 8
            return e, {}
        return [], {}
    m = json.load(open(os.path.join(ASSETS, "models", path + ".json"), encoding="utf-8"))
    elements, textures = model(m["parent"]) if "parent" in m else ([], {})
    return m.get("elements", elements), dict(textures, **m.get("textures", {}))


def variants_of(bid, props):
    """The (model, x, y) a block's state shows. A plain whole block of the game's (a floor or a wall for a scene) is
    asked for as minecraft:<the name of its picture>."""
    if bid.startswith("minecraft:"):
        return [(bid, 0, 0)]
    state = json.load(open(os.path.join(ASSETS, "blockstates", bid + ".json"), encoding="utf-8"))
    out = []
    if "variants" in state:
        for key, v in state["variants"].items():
            want = dict(p.split("=") for p in key.split(",") if p)
            if all(props.get(k) == val for k, val in want.items()):
                # (several models for one state are dealt by where the block stands: the first, or the one
                # asked for with the made-up property pick=<n>)
                out.append(v[int(props.get("pick", 0)) % len(v)] if isinstance(v, list) else v)
                break
        else:
            raise SystemExit(f"render_models: {bid}{props} matches no variant")
    else:
        for case in state["multipart"]:
            when = case.get("when", {})  # (every one of these, or with "OR" any one of a list of such)
            if any(all(props.get(k) in val.split("|") for k, val in w.items()) for w in when.get("OR", [when])):
                v = case["apply"]
                out.append(v[int(props.get("pick", 0)) % len(v)] if isinstance(v, list) else v)
    return [(v["model"], v.get("x", 0), v.get("y", 0)) for v in out]


def rot(points, axis, degrees, origin):
    """Right-handed, about +axis through origin."""
    a = np.radians(degrees)
    c, s = np.cos(a), np.sin(a)
    m = {"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]],
         "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis]
    return (points - origin) @ np.array(m).T + origin


# a face: its normal, and its corner-to-picture rule as in FaceBakery.defaultFaceUV: (the axis across the picture,
# whether u runs with it; the axis down the picture, whether v runs with it; the axis the face is at an end of, and
# which end)
FACES = {
    "up": ((0, 1, 0), (0, True), (2, True), (1, 1)), "down": ((0, -1, 0), (0, True), (2, False), (1, 0)),
    "north": ((0, 0, -1), (0, False), (1, False), (2, 0)), "south": ((0, 0, 1), (0, True), (1, False), (2, 1)),
    "west": ((-1, 0, 0), (2, True), (1, False), (0, 0)), "east": ((1, 0, 0), (2, False), (1, False), (0, 1)),
}


def default_uv(face, lo, hi):
    return {"down": (lo[0], 16 - hi[2], hi[0], 16 - lo[2]), "up": (lo[0], lo[2], hi[0], hi[2]),
            "north": (16 - hi[0], 16 - hi[1], 16 - lo[0], 16 - lo[1]), "south": (lo[0], 16 - hi[1], hi[0], 16 - lo[1]),
            "west": (lo[2], 16 - hi[1], hi[2], 16 - lo[1]), "east": (16 - hi[2], 16 - hi[1], 16 - lo[2], 16 - lo[1])}[face]


def draw(blocks, out, view="se", scale=6, below=False):
    d = {"se": (-1, -0.9, -1), "sw": (1, -0.9, -1), "ne": (-1, -0.9, 1), "nw": (1, -0.9, 1)}[view]
    d = np.array(d, float) / np.linalg.norm(d)
    if below:
        d[1] = -d[1]
    right = np.cross(d, (0, 1, 0))
    right /= np.linalg.norm(right)
    up = np.cross(right, d)
    sun = np.array((0.4, 1.0, 0.6)) / np.linalg.norm((0.4, 1.0, 0.6))
    pts, cols, alphas, faces_of, face_no = [], [], [], [], 0
    for (bx, by, bz), bid, props in blocks:
        for ref, rx, ry in variants_of(bid, props):
            if bid.startswith("minecraft:"):
                elements, textures = cube({f: "#all" for f in FACES}), {"all": "minecraft:block/" + ref.split(":")[1]}
            else:
                elements, textures = model(ref)

            def tex(key):
                while key.startswith("#"):
                    key = textures[key[1:]]
                return texture(key)
            for e in elements:
                lo, hi = np.array(e["from"], float), np.array(e["to"], float)
                for face, spec in e["faces"].items():
                    normal, (ua, urun), (va, vrun), (fa, fend) = FACES[face]
                    u0, v0, u1, v1 = spec.get("uv", default_uv(face, lo, hi))
                    n = max(2, int(max(hi[ua] - lo[ua], hi[va] - lo[va], 1) * scale * 1.6))
                    s, t = np.meshgrid((np.arange(n) + 0.5) / n, (np.arange(n) + 0.5) / n)
                    p = np.zeros((n * n, 3))
                    p[:, ua] = (lo[ua] + (hi[ua] - lo[ua]) * (s if urun else 1 - s)).ravel()
                    p[:, va] = (lo[va] + (hi[va] - lo[va]) * (t if vrun else 1 - t)).ravel()
                    p[:, fa] = hi[fa] if fend else lo[fa]
                    nrm = np.array([normal], float)
                    if "rotation" in e:
                        r = e["rotation"]
                        for axis, deg in ([(r["axis"], r["angle"])] if "axis" in r else [(a, r[a]) for a in "xyz"]):
                            p, nrm = rot(p, axis, deg, np.array(r["origin"], float)), rot(nrm, axis, deg, np.zeros(3))
                    # the blockstate's turn: x first, then y. The game's y turns the model clockwise seen from
                    # above (north to east), which about +y is a negative angle
                    centre = np.array((8.0, 8.0, 8.0))
                    for axis, deg in (("x", -rx), ("y", -ry)):
                        if deg:
                            p, nrm = rot(p, axis, deg, centre), rot(nrm, axis, deg, np.zeros(3))
                    if float(nrm[0] @ d) > -1e-6:
                        continue  # seen from behind
                    if spec.get("rotation") == 90:  # the picture turned a quarter clockwise on the face
                        s, t = t, 1 - s
                    img = tex(spec["texture"])
                    size = img.shape[0]  # (a picture taller than wide is an animation: its first frame)
                    px = np.clip(((u0 + (u1 - u0) * s.ravel()) / 16 * img.shape[1]).astype(int), 0, img.shape[1] - 1)
                    py = np.clip(((v0 + (v1 - v0) * t.ravel()) / 16 * min(size, img.shape[1])).astype(int), 0, size - 1)
                    rgba = img[py, px]
                    keep = rgba[:, 3] > 24
                    light = 0.55 + 0.45 * max(0.0, float(nrm[0] @ sun))
                    p = p[keep] + np.array((bx, by, bz)) * 16.0
                    pts.append(p)
                    cols.append((rgba[keep, :3] * light).astype(np.uint8))
                    alphas.append(rgba[keep, 3])
                    face_no += 1
                    faces_of.append(np.full(int(keep.sum()), face_no))
    p = np.concatenate(pts)
    c = np.concatenate(cols)
    sx, sy, depth = p @ right * scale, -(p @ up) * scale, p @ d
    sx, sy = (sx - sx.min() + 8).astype(int), (sy - sy.min() + 8).astype(int)
    w, h = sx.max() + 9, sy.max() + 9
    a, face = np.concatenate(alphas), np.concatenate(faces_of)
    solid = a >= 250
    order = np.argsort(-depth[solid])  # the farthest first: the nearest is written last
    canvas = np.full((h, w, 3), (170, 200, 230), np.uint8)
    nearest = np.full((h, w), np.inf)
    canvas[sy[solid][order], sx[solid][order]] = c[solid][order]
    nearest[sy[solid][order], sx[solid][order]] = depth[solid][order]
    # what is part clear (glass): in front of the nearest solid thing there, each face once a pixel, the farthest
    # first, each laid over what is already there by its alpha
    clear = ~solid & (depth < nearest[sy, sx])
    cx, cy, cd, cc, ca = sx[clear], sy[clear], depth[clear], c[clear].astype(float), a[clear] / 255.0
    _, first = np.unique(np.stack([face[clear], cy, cx]), axis=1, return_index=True)
    first = first[np.argsort(-cd[first])]
    cx, cy, cc, ca = cx[first], cy[first], cc[first], ca[first]
    pixel = cy * w + cx
    while len(pixel):
        _, layer = np.unique(pixel, return_index=True)  # (the first of each pixel is its farthest left)
        under = canvas[cy[layer], cx[layer]].astype(float)
        canvas[cy[layer], cx[layer]] = (under * (1 - ca[layer, None]) + cc[layer] * ca[layer, None]).astype(np.uint8)
        rest = np.ones(len(pixel), bool)
        rest[layer] = False
        cx, cy, cc, ca, pixel = cx[rest], cy[rest], cc[rest], ca[rest], pixel[rest]
    Image.fromarray(canvas).save(out)
    print(f"{out}: {len(blocks)} blocks, {w}x{h}")


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    out, view, scale, blocks, below = argv[0], "se", 6, [], False
    args = argv[1:]
    while args:
        a = args.pop(0)
        if a == "--from":
            view = args.pop(0)
        elif a == "--below":
            below = True
        elif a == "--scale":
            scale = int(args.pop(0))
        else:
            m = re.fullmatch(r"(-?\d+),(-?\d+),(-?\d+) ((?:minecraft:)?\w+)(?:\[(.*)\])?", a)
            if not m:
                raise SystemExit(f"render_models: cannot read '{a}'")
            props = dict(p.split("=") for p in m.group(5).split(",")) if m.group(5) else {}
            blocks.append(((int(m.group(1)), int(m.group(2)), int(m.group(3))), m.group(4), props))
    draw(blocks, out, view, scale, below)


if __name__ == "__main__":
    main(sys.argv[1:])
