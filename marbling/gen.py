"""Make tasks from a known answer: pick random drops and comb strokes, then render."""

import random

from .sim import margin, render

INKS = "ABCDE"
SIZES = (2, 3, 4)
SHIFTS = (-4, -2, 2, 4)

# n: tray size in pixels.
LEVELS = {
    1: dict(n=12, drops=1, combs=0),
    2: dict(n=16, drops=2, combs=1),
    3: dict(n=20, drops=3, combs=2),
    4: dict(n=24, drops=4, combs=3),
    5: dict(n=24, drops=5, combs=4),
}


def same(a, b):
    """Share of pixels that are equal."""
    return sum(p == q for ra, rb in zip(a, b) for p, q in zip(ra, rb)) / len(a) ** 2


def _attempt(rng, n, drops, combs):
    kinds = ["drop"] * (drops - 1) + ["comb"] * combs
    rng.shuffle(kinds)
    kinds.insert(0, "drop")  # a comb on an empty tray does nothing
    inks = rng.sample(INKS, drops)
    ops = []
    for kind in kinds:
        if kind == "drop":
            ops.append({"drop": [rng.randint(3, n - 4), rng.randint(3, n - 4)], "r": rng.choice(SIZES), "ink": inks.pop()})
        else:
            ops.append({"comb": rng.choice("vh"), "at": rng.randint(2, n - 3), "shift": rng.choice(SHIFTS)})
    picture = render(n, ops)
    if margin(n, ops) < 1e-6:
        return None  # a pixel is on a drop edge: the picture could differ between machines
    flat = "".join(picture)
    if any(flat.count(op["ink"]) < 4 for op in ops if "drop" in op):
        return None
    for i in range(len(ops)):  # every op must change the picture
        if same(render(n, ops[:i] + ops[i + 1 :]), picture) > 0.97:
            return None
    return ops, picture


def make(seed, level):
    """One task. The same (seed, level) always gives the same task."""
    cfg = LEVELS[level]
    rng = random.Random(f"{seed}-{level}")
    for _ in range(10_000):  # a hard limit: a bad level config must fail, not hang
        got = _attempt(rng, **cfg)
        if got:
            ops, picture = got
            return {
                "id": f"L{level}-{seed}",
                "level": level,
                "n": cfg["n"],
                "max_ops": len(ops),
                "inks": INKS,
                "sizes": list(SIZES),
                "shifts": list(SHIFTS),
                "target": picture,
                "solution": ops,
            }
    raise RuntimeError(f"no task found for seed {seed}, level {level}")
