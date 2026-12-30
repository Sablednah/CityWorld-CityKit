#!/usr/bin/env python3
"""Is there a pinhole to see into (and so through) the kit's sloped bars by? Read from the generated files, no game.

    python3 scripts/face_holes.py [--assets <folder with cityworld_citykit in it>] [--every] [--fine 300]

A closed thing shows an eye the front of a face first, whatever way it is looked at. The game draws no face from behind: a
ray that meets the BACK of one first has gone in by a hole, and what is behind the thing shines through it, a pixel that
comes and goes with every step. A banister's bars are laid up of tipped strips and upright slices (scripts/cyber/
fire_escape.py's `bar`), whose corners met in points: in his game a sparkle where one block meets the next one up
(looked for after the owner's "tinyest bit of banister flicker", 2026-12-28).

A flight of three banisters is looked at from twelve places about its middle joint; a pixel counts where a back is met more
than half a pixel of the model before any front. Given: how many of those that met the thing at all.
"""
import argparse, os, sys
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")  # (many small products: a thread to each core makes them slower, and hogs the machine)
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import face_fights as ff  # noqa: E402
import render_models as rm  # noqa: E402

EYES = [(x, y, z) for x in (-22, -9, 9, 22) for y, z in ((14, 16), (3, 3), (22, -12))]


def holes(faces, at, fine, wide=26.0):
    N, D, O, A, B = (np.array([getattr(f, k) for f in faces]) for k in ("n", "d", "o", "a", "b"))
    AA, BB = (A * A).sum(1), (B * B).sum(1)
    met = leaks = 0
    where = []
    for eye in EYES:
        e = at + np.array(eye, float)
        fwd = at - e
        far = np.linalg.norm(fwd)
        fwd /= far
        right = np.cross(fwd, (0, 1, 0))
        right /= np.linalg.norm(right)
        up = np.cross(right, fwd)
        # (the grid a hair off every round number: a ray along an edge that two faces share is nobody's hole)
        g = (np.arange(fine) + 0.4137) / fine - 0.5
        xs, ys = np.meshgrid(g * wide, g * wide)
        d = fwd * far + xs[..., None] * right + ys[..., None] * up
        d = (d / np.linalg.norm(d, axis=2, keepdims=True)).reshape(-1, 3)
        front, back = np.full(len(d), np.inf), np.full(len(d), np.inf)
        for i, f in enumerate(faces):
            mid = f.q.mean(0) - e  # (only the rays that pass within its size of its middle)
            away = np.linalg.norm(mid)
            spread = np.linalg.norm(f.q[2] - f.q[0]) / 2
            if away > spread * 1.05:
                near = np.nonzero(d @ (mid / away) >= np.sqrt(1 - (spread / away) ** 2) - 1e-6)[0]
            else:
                near = np.arange(len(d))
            if not len(near):
                continue
            into = np.zeros(len(d))
            into[near] = d[near] @ N[i]
            with np.errstate(divide="ignore", invalid="ignore"):
                t = (D[i] - N[i] @ e) / into
            k = near[np.isfinite(t[near]) & (t[near] > 0.01)]
            r = e + t[k, None] * d[k] - O[i]
            a, b = r @ A[i] / AA[i], r @ B[i] / BB[i]
            k = k[(a >= -1e-5) & (a <= 1.00001) & (b >= -1e-5) & (b <= 1.00001)]  # (two faces that share an edge leave nothing between them but the arithmetic's last figure)
            f = k[into[k] < 0]
            front[f] = np.minimum(front[f], t[f])
            f = k[into[k] > 0]
            back[f] = np.minimum(back[f], t[f])
        bad = back < front - 0.5
        met += int(np.isfinite(front).sum())
        leaks += int(bad.sum())
        where += [tuple((e + back[k] * d[k]).round(2)) for k in np.nonzero(bad)[0][:3]]
    return leaks, met, where


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--assets", default=os.path.join(HERE, "../src/main/resources/assets"))
    p.add_argument("--every", action="store_true", help="all twelve woods, not oak for them")
    p.add_argument("--fine", type=int, default=300)
    o = p.parse_args()
    rm.ASSETS = os.path.join(os.path.abspath(o.assets), "cityworld_citykit")
    total = 0
    for wood in ff.WOODS if o.every else ["oak"]:
        for style in ("closed", "open"):
            stem = f"{wood}_{style}"
            for what, cells in {"banisters": {(0, k, -k): (stem + "_railing", {"facing": "north", "toggle": t}) for k in range(3) for t in ("true",)},
                                "banisters, other side": {(0, k, -k): (stem + "_railing", {"facing": "north", "toggle": "false"}) for k in range(3)},
                                "a flight and its rails": {(0, k, -k): (stem + "_stairs", {"facing": "north", "half": "bottom", "shape": "straight", "left": "true", "right": "true"}) for k in range(3)},
                                }.items():
                for name, y in (("the string", 16 + 8), ("the handrail", 32 + 6)):
                    x = 1 if what != "banisters, other side" else 15
                    leaks, met, where = holes(ff.scene(cells), np.array([x, y, 0.0]), o.fine)
                    total += leaks
                    print(f"{stem} {what}, about {name}: {leaks} holes in {met} pixels{'  e.g. ' + str([tuple(float(v) for v in w) for w in where[:3]]) if leaks else ''}")
    print(f"face_holes: {total} pixels see in")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
