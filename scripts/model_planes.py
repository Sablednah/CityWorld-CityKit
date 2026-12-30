#!/usr/bin/env python3
"""Does anything in the kit's block models flicker, or stick out crooked? Read from the generated files, no game.

    python3 scripts/model_planes.py [a word the block's name has to hold] [--assets <folder>] [--all]

For each block, each state its blockstate file tells apart (the four facings are one, and so are the woods: oak stands
for them unless a word asks for another):

  ITSELF   two faces looking the same way, on one plane, over each other, that nothing hides: the game draws one or the
           other by the angle. In square pixels. (Two boxes of one picture laid by the game's own rule, no "uv" of their
           own, show the same thing in the same place whichever is drawn: not counted.)
  WALL     a face that stands outside the block's own cell exactly where a whole block in THAT cell would have its own
           face, looking the same way: a handrail over a stair, with an upper floor's wall in the cell it reaches into.
  LIMIT    a box past 32 or under -16 before it is tipped: the game does not load the model at all, and shows every state
           of the block that asks for it as missing (seen on a client, 2026-12-28, after this tool had said all was well).
  POINT    a tipped piece that reaches past its cell's side: its end is cut square to its slope, and at the end of a
           flight that is a point, not an upright edge. In pixels past the side.

(The owner's three, 2026-12-28, of the boxed banister: "stair rails are clipping in the top wall and very faint bit with
thenselves, also the end is a triangle not staight endge". The banister as it was then is this tool's known positive.)
"""
import argparse, collections, glob, itertools, json, math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WOODS = "spruce birch jungle acacia dark_oak mangrove cherry bamboo crimson warped pale_oak".split()
FACE = {"west": (0, 0), "east": (0, 1), "down": (1, 0), "up": (1, 1), "north": (2, 0), "south": (2, 1)}


def turn(p, axis, deg, about):
    """Right-handed about an axis through a point, as the game's (JOML's) is."""
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    i, j = {"x": (1, 2), "y": (2, 0), "z": (0, 1)}[axis]
    q = p - about; r = q.copy()
    r[..., i], r[..., j] = c * q[..., i] - s * q[..., j], s * q[..., i] + c * q[..., j]
    return r + about


class Assets:
    def __init__(self, root):
        self.root, self.kept = root, {}

    def elements(self, name):
        """[(corners low, corners high, rotation, faces)] of a model, its parents' if it has none of its own."""
        if name not in self.kept:
            space, path = name.split(":") if ":" in name else ("minecraft", name)
            f = os.path.join(self.root, space, "models", path + ".json")
            m = json.load(open(f)) if os.path.exists(f) else {}
            self.kept[name] = m["elements"] if "elements" in m else self.elements(m["parent"]) if m.get("parent") else []
        return self.kept[name]


def solid(e, yturn):
    """An element as what the tests need: its faces (normal, corners), and a function: is a point inside it?"""
    lo, hi = np.array(e["from"], float), np.array(e["to"], float)
    rot, mid = e.get("rotation"), np.array([8.0, 8.0, 8.0])

    def place(p):
        if rot:
            p = turn(p, rot["axis"], rot["angle"], np.array(rot["origin"], float))
        return turn(p, "y", -yturn, mid) if yturn else p

    def inside(p, by=0.004):
        p = turn(p, "y", yturn, mid) if yturn else p
        if rot:
            p = turn(p, rot["axis"], -rot["angle"], np.array(rot["origin"], float))
        return bool(np.all(p > lo + by) and np.all(p < hi - by))
    faces = []
    for name in e.get("faces", {}):
        ax, side = FACE[name]
        u, v = [k for k in range(3) if k != ax]
        q = np.zeros((4, 3))
        q[:, ax] = (hi if side else lo)[ax]
        q[:, u] = [lo[u], hi[u], hi[u], lo[u]]
        q[:, v] = [lo[v], lo[v], hi[v], hi[v]]
        n = np.zeros(3); n[ax] = 1 if side else -1
        spec = e["faces"][name]
        plain = None if rot or "uv" in spec or "rotation" in spec else spec["texture"]
        faces.append((name, place(n + mid) - place(mid), place(q), plain))
    return faces, inside, bool(rot and rot["angle"]), place


def clip(poly, other):
    """A convex polygon cut by another, both in the plane (Sutherland-Hodgman)."""
    area = lambda p: sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p))) / 2
    if area(other) < 0:
        other = other[::-1]
    out = [tuple(p) for p in poly]
    for i in range(len(other)):
        a, b = other[i], other[(i + 1) % len(other)]
        side = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        given, out = out, []
        for k in range(len(given)):
            p, q = given[k], given[(k + 1) % len(given)]
            sp, sq = side(p), side(q)
            if sp >= 0:
                out.append(p)
            if sp * sq < 0:
                t = sp / (sp - sq)
                out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
        if len(out) < 3:
            return [], 0.0
    return out, abs(area(out))


def states(blockstate):
    """[(what it is, [(model, y turn)])] for each state the file tells apart, facing north where it has a facing."""
    f = json.load(open(blockstate))
    one = lambda a: a[0] if isinstance(a, list) else a
    out = []
    if "variants" in f:
        for key, v in f["variants"].items():
            if "facing=" in key and "facing=north" not in key or one(v).get("x"):
                continue
            out.append((key, [(one(v)["model"], one(v).get("y", 0))]))
        return out
    asked = collections.defaultdict(set)

    def ask(w):
        for k, v in w.items():
            if k in ("OR", "AND"):
                for each in v:
                    ask(each)
            else:
                asked[k].update(str(v).split("|"))
    for case in f["multipart"]:
        ask(case.get("when", {}))

    def holds(w, s):
        if "OR" in w:
            return any(holds(each, s) for each in w["OR"])
        if "AND" in w:
            return all(holds(each, s) for each in w["AND"])
        return all(s[k] in str(v).split("|") for k, v in w.items())
    names = sorted(asked)
    choice = [["north"] if n == "facing" and "north" in asked[n] else sorted(asked[n] | ({"true", "false"} if asked[n] & {"true", "false"} else set()))
              for n in names]
    if math.prod(len(c) for c in choice) > 256:
        return out
    for picked in itertools.product(*choice):
        s = dict(zip(names, picked))
        shown = [one(c["apply"]) for c in f["multipart"] if holds(c.get("when", {}), s)]
        if shown and not any(a.get("x") for a in shown):
            out.append((",".join(f"{k}={v}" for k, v in s.items()), [(a["model"], a.get("y", 0)) for a in shown]))
    return out


def measure(assets, shown):
    parts = [solid(e, y) for model, y in shown for e in assets.elements(model)]
    parts_of = [(model, y) for model, y in shown for e in assets.elements(model)]
    itself = wall = point = 0.0
    planes = collections.defaultdict(list)
    for i, (faces, inside, tipped, place) in enumerate(parts):
        if tipped:
            for _, _, q, _ in faces:
                point = max(point, -q[:, [0, 2]].min(), q[:, [0, 2]].max() - 16)
        for name, n, q, plain in faces:
            planes[tuple(np.round(n, 3) + 0.0) + (round(float(n @ q[0]), 3) + 0.0,)].append((i, q, plain and (plain, parts_of[i])))
    hidden = lambda p, but: any(k not in but and parts[k][1](p) for k in range(len(parts)))
    for key, on in planes.items():
        n = np.array(key[:3]); ax = int(np.argmax(np.abs(n)))
        u = np.cross(n, [0, 1, 0]) if abs(n[1]) < 0.9 else np.array([1.0, 0, 0]); u /= np.linalg.norm(u)
        v = np.cross(n, u)
        flat = [(i, [(float(p @ u), float(p @ v)) for p in q], same) for i, q, same in on]
        back = lambda p: u * p[0] + v * p[1] + np.array(key[:3]) * key[3] / float(n @ n)
        for (i, a, one), (j, b, two) in itertools.combinations(flat, 2):
            if i == j or one and one == two:
                continue
            both, area = clip(a, b)
            if area < 0.02:
                continue
            mid = np.mean(both, axis=0)   # (seen at all? looked at just off the plane, at the middle and near each corner)
            spots = [mid] + [mid + 0.9 * (np.array(c) - mid) for c in both]
            seen = [s for s in spots if not hidden(back(s) + n * 0.02, ())]
            itself += area * len(seen) / len(spots)
        if abs(abs(n[ax]) - 1) < 1e-3 and abs(key[3] / 16 - round(key[3] / 16)) < 1e-4:
            for i, a, _ in flat:   # on a cell's side: how much of it is a side of ANOTHER cell, seen from outside that cell
                for cu, cv in itertools.product(range(-2, 3), repeat=2):
                    corner = lambda du, dv: sum(d * 16 * np.eye(3)[k] for d, k in zip((cu + du, cv + dv), [k for k in range(3) if k != ax]))
                    cell = [corner(0, 0), corner(1, 0), corner(1, 1), corner(0, 1)]
                    got, area = clip(a, [(float(p @ u), float(p @ v)) for p in cell])
                    if area < 0.02:
                        continue
                    into = (back(np.mean(got, axis=0)) - n * 0.02) // 16
                    if np.any(into != 0):
                        wall += area
    return itself, wall, max(point, 0.0)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("word", nargs="?", default="")
    p.add_argument("--assets", default=os.path.join(HERE, "../src/main/resources/assets"))
    p.add_argument("--all", action="store_true", help="every state, not each block's worst")
    o = p.parse_args()
    assets, looked, bad = Assets(o.assets), 0, 0
    for f in sorted(glob.glob(os.path.join(o.assets, "cityworld_*/models/**/*.json"), recursive=True)):
        if any(not -16 <= v <= 32 for e in json.load(open(f)).get("elements", []) for v in e["from"] + e["to"]):
            bad += 1
            print("LIMIT", os.path.relpath(f, o.assets))
    for f in sorted(glob.glob(os.path.join(o.assets, "cityworld_citykit/blockstates/*.json"))):
        bid = os.path.basename(f)[:-5]
        if o.word not in bid or any(bid.startswith(w + "_") and w not in o.word for w in WOODS):
            continue
        rows = [(measure(assets, shown), key) for key, shown in states(f)]
        looked += len(rows)
        for (itself, wall, point), key in rows if o.all else sorted(rows, key=lambda r: -sum(r[0]))[:1]:
            if itself > 0.05 or wall > 0.05 or point > 0.05:
                bad += 1
                print(f"{bid:34} itself {itself:6.2f}  wall {wall:6.2f}  point {point:5.2f}   {key[:80]}")
    print(f"{looked} states looked at, {bad} {'states' if o.all else 'blocks'} with something to see")
