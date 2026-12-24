"""Paper marbling on a pixel grid.

Ops are dicts, applied in sequence:
  {"drop": [cx, cy], "r": r, "ink": "A"}   a disc of ink with radius r + 0.5; older ink moves outward
  {"comb": "v" or "h", "at": k, "shift": z}  a tine pulled along the line x = k or y = k
The maps are from Aubrey Jaffer's "Mathematical Marbling".
"""

import math

FADE = 0.5  # a comb moves a point at distance d from its line by shift * FADE**d
BLANK = "."


def trace(x, y, ops):
    """Follow the point (x, y) back through the ops. Return (ink, margin).

    margin is the smallest distance (in squared units) to a drop edge seen on the way.
    A tiny margin means that float rounding can change the ink.
    """
    margin = math.inf
    for op in reversed(ops):
        if "drop" in op:
            cx, cy = op["drop"]
            r2 = (op["r"] + 0.5) ** 2
            d2 = (x - cx) ** 2 + (y - cy) ** 2
            margin = min(margin, abs(d2 - r2))
            if d2 < r2:
                return op["ink"], margin
            s = math.sqrt(1 - r2 / d2)
            x, y = cx + (x - cx) * s, cy + (y - cy) * s
        elif op["comb"] == "v":
            y -= op["shift"] * FADE ** abs(x - op["at"])
        else:
            x -= op["shift"] * FADE ** abs(y - op["at"])
    return BLANK, margin


def render(n, ops):
    """The picture as n strings: the ink at each pixel centre (x, y), y from the top."""
    return ["".join(trace(x, y, ops)[0] for x in range(n)) for y in range(n)]


def margin(n, ops):
    return min(trace(x, y, ops)[1] for y in range(n) for x in range(n))
