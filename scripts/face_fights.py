#!/usr/bin/env python3
"""Which faces of the kit's block models fight for one place? Two faces on one plane that look the same way and lie over
each other are drawn one or the other by the angle: a flicker. Read from the generated files, no game.

    python3 scripts/face_fights.py [--assets <folder with cityworld_citykit in it>] [--stairs | --word <in a block's name>] [--list]

(owner, 2026-12-28: "tinyest bit of banister flicker under the crosshairs", after scripts/model_planes.py had said all was
well. That tool takes a box for solid, and a banister's end is drawn by plates of no thickness a tenth of a pixel inside
boxes that are open at that end. This one asks the eye: see SEEN.)

A PAIR is two faces, of one model or of two blocks that stand together, whose planes are within 0.02 of a pixel, whose
overlap is 0.02 of a square pixel or more, that are both drawn (a face the game culls against a whole block is not). It is

  FIGHT   the same way round, SEEN, and their pictures differ there, or one glows and the other does not: what flickers;
  same    the same way round and seen, but both show the same colours there: it can only show where the light on the two
          differs (the game lights a face by its corners);
  hidden  the same way round, and nobody can see it;
  back    back to back. The game draws no face from behind, so only ever one of them: counted, and no fault.

SEEN: from points all over the overlap a ray is sent out in 61 directions; it is stopped by a face that looks its way (the
side of it that is drawn), and one that gets away is an eye that sees the place. Holes and glass stop nothing.

What is looked at: every state of every block by itself, its four facings one (a turn moves all of it); and for the stairs
(--stairs: only those) the blocks as CityWorld lays them (Plugins/StructureOnGroundProvider.drawStairRun: a corner landing,
a first step onto it, a flight of three, a banister beside each, the rail round the opening above, the floors and walls),
the same with a banister on every step, a flight with its own rails on both sides, between walls and in the open.
"""
import argparse, collections, itertools, json, os, sys
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import model_planes as mp  # noqa: E402  (its turn, its clip and its list of faces)
import render_models as rm  # noqa: E402  (its reading of a model with its pictures)

NEAR, LEAST = 0.02, 0.02
SIDES = {"north": (0, -1), "east": (1, 0), "south": (0, 1), "west": (-1, 0)}
WOODS = ["oak"] + mp.WOODS
# a face: the axis it looks along and which end; its picture's first corner, the way along its rows, the way down them
CORNERS = {"up": ((0, 1, 0), (1, 1, 0), (0, 1, 1)), "down": ((0, 0, 1), (1, 0, 1), (0, 0, 0)), "north": ((1, 1, 0), (0, 1, 0), (1, 0, 0)),
           "south": ((0, 1, 1), (1, 1, 1), (0, 0, 1)), "west": ((0, 1, 0), (0, 1, 1), (0, 0, 0)), "east": ((1, 1, 1), (1, 1, 0), (1, 0, 1))}
_rays = [np.array((np.cos(a) * np.cos(b), np.sin(b), np.sin(a) * np.cos(b))) for b in np.radians((8, 25, 45, 65)) for a in np.radians(np.arange(b * 7, 360 + b * 7, 24))] + [np.array((0.0, 1.0, 0.0))]


def states(path):
    """[(what it is, ((model, x turn, y turn), ...))] of a blockstate file: each different thing it shows, once, facing north
    where it has a facing. (model_planes.states gives up without a word where the file tells more than 256 apart.)"""
    f, out, had = json.load(open(path)), [], set()
    pick = lambda a: a if isinstance(a, list) else [a]
    entry = lambda a: (a["model"], a.get("x", 0), a.get("y", 0))

    def add(key, shown):
        if shown and shown not in had:
            had.add(shown)
            out.append((key, shown))
    if "variants" in f:
        for key, v in f["variants"].items():
            if "facing=" not in key or "facing=north" in key:
                for a in pick(v):
                    add(key, (entry(a),))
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
    holds = lambda w, s: any(holds(e, s) for e in w["OR"]) if "OR" in w else all(holds(e, s) for e in w["AND"]) if "AND" in w else all(s[k] in str(v).split("|") for k, v in w.items())
    choice = [["north"] if n == "facing" and "north" in v else ["true", "false"] if v & {"true", "false"} else sorted(v) + ["(another)"] for n, v in sorted(asked.items())]
    many = 1
    for c in choice:
        many *= len(c)
    if many > 20000:
        raise SystemExit(f"face_fights: {path} tells {many} states apart: teach me")
    for picked in itertools.product(*choice):
        s = dict(zip(sorted(asked), picked))
        add(",".join(f"{k}={v}" for k, v in s.items()), tuple(entry(pick(c["apply"])[0]) for c in f["multipart"] if holds(c.get("when", {}), s)))
    return out


def cullers(bid):
    return bid.startswith("minecraft:")


class Face:
    __slots__ = ("n", "d", "q", "o", "a", "b", "uv", "img", "who", "opaque", "glow")

    def texel(self, p):
        r = p - self.o
        s, t = np.clip(r @ self.a / (self.a @ self.a), 0, 0.99999), np.clip(r @ self.b / (self.b @ self.b), 0, 0.99999)
        u0, v0, u1, v1 = self.uv
        wide, high = self.img.shape[1], min(self.img.shape[0], self.img.shape[1])
        return self.img[min(high - 1, int((v0 + (v1 - v0) * t) / 16 * high)), min(wide - 1, int((u0 + (u1 - u0) * s) / 16 * wide))].astype(int)


def faces_of(shown, cell, who, beside=None):
    """The faces a block draws: shown is [(model, x turn, y turn)], beside a function: is a whole block there?"""
    out, mid = [], np.array([8.0, 8.0, 8.0])
    for ref, rx, ry in shown:
        elements, textures = (rm.cube({f: "#all" for f in CORNERS}), {"all": "minecraft:block/" + ref.split(":")[1]}) if ref.startswith("minecraft:") else rm.model(ref)
        for e in elements:
            lo, hi, r = np.array(e["from"], float), np.array(e["to"], float), e.get("rotation")

            def place(p):
                if r and "axis" in r:
                    p = mp.turn(p, r["axis"], r["angle"], np.array(r["origin"], float))
                elif r:  # (1.21.11: about x, then y, then z)
                    for axis in "xyz":
                        p = mp.turn(p, axis, r[axis], np.array(r["origin"], float))
                if rx:
                    p = mp.turn(p, "x", -rx, mid)
                return mp.turn(p, "y", -ry, mid) if ry else p
            for name, spec in e["faces"].items():
                f = Face()
                f.o, a, b = (place(lo + (hi - lo) * np.array(c, float)) for c in CORNERS[name])
                if min(np.linalg.norm(a - f.o), np.linalg.norm(b - f.o)) < 1e-6:
                    continue  # (the edge of a plate of no thickness)
                ax, end = mp.FACE[name]
                n = np.zeros(3)
                n[ax] = 1 if end else -1
                n = place(n + mid) - place(mid)
                uv = list(spec.get("uv") or rm.default_uv(name, e["from"], e["to"]))
                if beside and spec.get("cullface"):
                    c = np.zeros(3)
                    cax, cend = mp.FACE[spec["cullface"]]
                    c[cax] = 1 if cend else -1
                    c = mp.turn(mp.turn(c, "x", -rx, np.zeros(3)), "y", -ry, np.zeros(3))
                    if beside(tuple(int(round(v)) for v in c)):
                        continue
                key = spec["texture"]
                while key.startswith("#"):
                    key = textures[key[1:]]
                f.img, f.uv, f.who, f.glow = rm.texture(key), uv, who, (e.get("light_emission", 0), e.get("shade", True))
                f.a, f.b = a - f.o, b - f.o
                if spec.get("rotation") == 90:   # (the picture's rows run up the face: its first corner is the foot)
                    f.o, f.a, f.b = b, f.o - b, a - f.o
                elif spec.get("rotation"):
                    raise SystemExit(f"face_fights: {ref} turns a picture by {spec['rotation']}: teach me")
                shift = np.array(cell, float) * 16
                f.o = f.o + shift
                f.n, f.d = n, float(n @ f.o)
                f.q = np.array([f.o, f.o + f.a, f.o + f.a + f.b, f.o + f.b])
                f.opaque = bool((f.img[..., 3] > 250).all())
                out.append(f)
    return out


def fights(faces):
    """{kind: [(square pixels, face, face, where)]}"""
    out = collections.defaultdict(list)
    if not faces:  # (a state that shows nothing)
        return out
    N, D = np.array([f.n for f in faces]), np.array([f.d for f in faces])
    O, A, B = (np.array([getattr(f, k) for f in faces]) for k in "oab")
    AA, BB = (A * A).sum(1), (B * B).sum(1)
    stops = np.array([f.opaque for f in faces])
    low, high = np.array([f.q.min(0) for f in faces]), np.array([f.q.max(0) for f in faces])
    for i, f in enumerate(faces):
        dot = N[i + 1:] @ f.n
        near = (np.abs(np.abs(dot) - 1) < 1e-4) & (np.abs(D[i + 1:] - np.sign(dot) * f.d) <= NEAR) & (low[i + 1:] < high[i] + 0.03).all(1) & (high[i + 1:] > low[i] - 0.03).all(1)
        for j in np.nonzero(near)[0] + i + 1:
            g = faces[j]
            u = f.a / np.linalg.norm(f.a)
            v = np.cross(f.n, u)
            flat = lambda q: [(float((p - f.o) @ u), float((p - f.o) @ v)) for p in q]
            poly, area = mp.clip(flat(f.q), flat(g.q))
            if area < LEAST:
                continue
            if N[j] @ f.n < 0:
                out["back"].append((area, f, g, f.o))
                continue
            c = np.mean(poly, axis=0)
            spots = [c] + [c + k * (np.array(p) - c) for p in poly for k in (0.35, 0.7, 0.95)]
            spots += [np.array(poly[k]) * w + np.array(poly[(k + 1) % len(poly)]) * (0.92 - w) + c * 0.08 for k in range(len(poly)) for w in (0.2, 0.46, 0.7)]
            seen, differ, where = 0, 0, None
            for s in spots:
                p = f.o + u * s[0] + v * s[1]
                x, y = f.texel(p), g.texel(p)
                if x[3] < 5 or y[3] < 5:
                    continue
                frame = np.stack([u, f.n, v])
                for ray in _rays:
                    d = ray @ frame
                    facing = N @ d
                    with np.errstate(divide="ignore", invalid="ignore"):
                        t = (D - N @ p) / facing
                    hit = stops & (facing > 1e-6) & (t > NEAR * 1.5)
                    if hit.any():
                        k = np.nonzero(hit)[0]
                        rel = p + t[k, None] * d - O[k]
                        a, b = (rel * A[k]).sum(1) / AA[k], (rel * B[k]).sum(1) / BB[k]
                        if ((a > -1e-6) & (a < 1 + 1e-6) & (b > -1e-6) & (b < 1 + 1e-6)).any():
                            continue
                    seen += 1
                    if np.abs(x - y).max() > 6 or f.glow != g.glow:
                        differ += 1
                        where = p if where is None else where
                    break
            kind = "FIGHT" if differ else "same" if seen else "hidden"
            out[kind].append((area * (differ or seen or len(spots)) / len(spots), f, g, where if where is not None else f.o + u * c[0] + v * c[1]))
    return out


def scene(cells):
    """The faces of blocks that stand together: {(x, y, z): (id, props)}."""
    whole = lambda c: c in cells and cullers(cells[c][0])
    out = []
    for c, (bid, props) in cells.items():
        around = lambda way: whole(tuple(a + b for a, b in zip(c, way)))
        got = faces_of(rm.variants_of(bid, props), c, f"{bid}{sorted(props.items()) if props else ''}@{c}", around)
        if cullers(bid):  # a whole block: the sides that meet another whole block are not drawn
            got = [f for f in got if not around(tuple(int(round(v)) for v in f.n))]
        out += got
    return out


def house(stem, side, every):
    """drawStairRun, climbing north, its open side to the east (1) or the west (-1). every: a banister beside the top
    tread too, no floor there. In a corner of a room of planks, the floor above round the opening."""
    c, wall = {}, ("minecraft:bricks", {})
    to, back = ("east", "west") if side > 0 else ("west", "east")
    right = {"north": "east", "east": "south", "south": "west", "west": "north"}
    for x in range(-1, 4):
        for z in range(-6, 2):
            c[(x * side, 0, z)] = wall
            for y in range(1, 8):
                if x == -1 or z in (1, -6):
                    c[(x * side, y, z)] = wall
            if (x > 1 or z < -3) and (x * side, 4, z) not in c:
                c[(x * side, 4, z)] = wall
    if not every:
        c[(side, 4, -3)] = wall
    rail = lambda way, on: (stem + "_railing", {"facing": way, "toggle": str(right[way] == on).lower()})
    c[(0, 1, 0)] = (stem + "_platform", {"facing": "north"})
    tread = lambda way: (stem + "_stairs", {"facing": way, "half": "bottom", "shape": "straight", "left": "false", "right": "false"})
    c[(side, 1, 0)], c[(side, 1, -1)] = tread(back), rail(back, "north")
    for k in (1, 2, 3):
        c[(0, 1 + k, -k)] = tread("north")
        if (side, 1 + k, -k) not in c:
            c[(side, 1 + k, -k)] = rail("north", to)
    for k in range(4):
        if (side, 5, -k) not in c:
            c[(side, 5, -k)] = (stem + "_balcony", {**dict.fromkeys(SIDES, "false"), back: "true"})
    c[(0, 4, -4)] = (stem + "_platform", {"facing": "north"})
    return c


def flight(stem, left, right, walls, beside=False):
    """Three steps climbing north with their own rails, or a banister block on each side; between walls or in the open."""
    c = {}
    for k in range(3):
        c[(0, k, -k)] = (stem + "_stairs", {"facing": "north", "half": "bottom", "shape": "straight", "left": left, "right": right})
        if beside:
            c[(1, k, -k)] = (stem + "_railing", {"facing": "north", "toggle": "true"})
            c[(-1, k, -k)] = (stem + "_railing", {"facing": "north", "toggle": "false"})
    c[(0, 2, -3)] = (stem + "_platform", {"facing": "north"})
    if walls:
        for y in range(5):
            for z in range(-4, 2):
                for x in ((2, -2) if beside else (1, -1)):
                    c[(x, y, z)] = ("minecraft:bricks", {})
        for x in (-1, 0, 1):   # and a wall over the top step, which its rail runs into
            for y in (3, 4):
                c.setdefault((x, y, -3), ("minecraft:bricks", {}))
    return c


def edges(stem):
    """A landing's rail round a corner and along a run, over the landing's boards."""
    c = {}
    off = dict.fromkeys(SIDES, "false")
    for (x, z), on in {(0, 0): ("north", "west"), (1, 0): ("north",), (2, 0): ("north", "east"), (0, 1): ("west", "south"), (2, 1): ("east",)}.items():
        c[(x, 0, z)] = (stem + "_platform", {"facing": "north"})
        c[(x, 1, z)] = (stem + "_balcony", {**off, **dict.fromkeys(on, "true")})
    return c


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--assets", default=os.path.join(HERE, "../src/main/resources/assets"))
    p.add_argument("--stairs", action="store_true")
    p.add_argument("--word", default="")
    p.add_argument("--blocks", action="store_true", help="no layouts of stairs")
    p.add_argument("--list", action="store_true", help="every pair that is seen, not each place's worst three")
    o = p.parse_args()
    rm.ASSETS = os.path.join(os.path.abspath(o.assets), "cityworld_citykit")
    has = lambda bid: os.path.exists(os.path.join(rm.ASSETS, "blockstates", bid + ".json"))
    total, places = collections.Counter(), collections.Counter()

    def tell(what, found):
        places["looked"] += 1
        for kind, pairs in found.items():
            total[kind] += len(pairs)
        for kind in ("FIGHT", "same"):
            if found.get(kind):
                places[kind] += 1
                rows = sorted(found[kind], key=lambda r: -r[0])
                print(f"{kind} {what}: {len(rows)} pairs, {sum(r[0] for r in rows):.2f} square px")
                for area, f, g, at in rows if o.list else rows[:3]:
                    print(f"      {area:7.3f} at ({', '.join(f'{v:.2f}' for v in at)}) looking ({', '.join(f'{v:.2f}' for v in f.n)})  {f.who if f.who == g.who else f.who + '  AND  ' + g.who}")
    stairs = [f"{w}_{s}" for w in WOODS for s in ("closed", "open")]
    for name in sorted(os.listdir(os.path.join(rm.ASSETS, "blockstates"))):
        bid = name[:-5]
        ours = any(bid.startswith(s + "_") for s in stairs) or bid.endswith("_stairs") or "railing" in bid or "balcony" in bid
        if o.stairs and not ours or o.word not in bid:
            continue
        for key, shown in states(os.path.join(rm.ASSETS, "blockstates", name)):
            try:
                tell(f"{bid}[{key}]", fights(faces_of(shown, (0, 0, 0), bid)))
            except (KeyError, FileNotFoundError) as e:   # (a model of the game's own that render_models does not build)
                places["not read"] += 1
                print(f"not read {bid}[{key}]: {type(e).__name__} {e}")
    if not o.word and not o.blocks:
        layouts = {}
        for stem in stairs + ["concrete", "terrazzo", "carpeted", "fire_escape"]:
            if not has(stem + "_stairs"):
                continue
            for on, walls in itertools.product(("true", "false"), (False, True)):
                layouts[f"{stem}: a flight, rails {on}, {'walls' if walls else 'open'}"] = flight(stem, on, on, walls)
            if has(stem + "_railing") and has(stem + "_balcony"):
                for side, every in itertools.product((1, -1), (False, True)):
                    layouts[f"{stem}: a house's stairs, open to the {'east' if side > 0 else 'west'}{', a banister on every step' if every else ''}"] = house(stem, side, every)
                for walls in (False, True):
                    layouts[f"{stem}: a flight between banisters, {'walls' if walls else 'open'}"] = flight(stem, "false", "false", walls, True)
                layouts[f"{stem}: a landing's edges"] = edges(stem)
        for what, cells in layouts.items():
            cells = {c: b for c, b in cells.items() if cullers(b[0]) or has(b[0])}
            tell(what, fights(scene(cells)))
    print(f"face_fights: {places['looked']} states and layouts looked at; {total['FIGHT']} pairs that flicker in {places['FIGHT']} of them; "
          f"{total['same']} seen pairs of the same colours in {places['same']}; {total['hidden']} pairs nobody can see; {total['back']} back to back; {places['not read']} not read")
    return 1 if total["FIGHT"] else 0


if __name__ == "__main__":
    sys.exit(main())
