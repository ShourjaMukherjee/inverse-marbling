"""SVG pictures of trays, solutions and attempts."""

import json

from .score import score
from .sim import BLANK, render, trace

PAPER = "#f3ead7"
PALETTE = {"A": "#27466b", "B": "#b5503a", "C": "#d69f3c", "D": "#4d7d6b", "E": "#77496a", BLANK: PAPER}
PAGE = "#fbf8f1"
TEXT = "#2e2a24"
WRONG = "#161310"


def _svg(w, h, body):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'font-family="Helvetica, Arial, sans-serif" fill="{TEXT}">{body}</svg>'
    )


def place(svg, x, y):
    return svg.replace("<svg ", f'<svg x="{x}" y="{y}" ', 1)


def page(w, h, body):
    return _svg(w, h, f'<rect width="{w}" height="{h}" fill="{PAGE}"/>{body}')


def text(x, y, s, size=12, anchor="middle", extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" {extra}>{s}</text>'


def _runs(rows):
    """One path per ink. Equal runs on consecutive rows merge into one rectangle."""
    open_, done = {}, []
    for y, row in enumerate([*rows, ""]):
        now, x = {}, 0
        while x < len(row):
            end = x + 1
            while end < len(row) and row[end] == row[x]:
                end += 1
            if row[x] != BLANK:
                key = (row[x], x, end - x)
                now[key] = open_.pop(key, y)
            x = end
        done += [(ink, x, top, w, y - top) for (ink, x, w), top in open_.items()]
        open_ = now
    paths = {}
    for ink, x, y, w, h in done:
        paths.setdefault(ink, []).append(f"M{x} {y}h{w}v{h}h-{w}z")
    return "".join(f'<path fill="{PALETTE[i]}" d="{"".join(d)}"/>' for i, d in sorted(paths.items()))


def _tray(rows, size, extra=""):
    """A square picture of `size` pixels with a thin frame."""
    k = len(rows)
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 {k} {k}">'
        f'<rect width="{k}" height="{k}" fill="{PAPER}"/>{_runs(rows)}{extra}</svg>'
        f'<rect width="{size}" height="{size}" fill="none" stroke="#b9ad95"/>'
    )


def _fine(n, ops, scale):
    at = [(i + 0.5) / scale - 0.5 for i in range(n * scale)]
    return ["".join(trace(x, y, ops)[0] for x in at) for y in at]


def _grid(rows, cell):
    n = len(rows)
    lines = "".join(f"M{i} 0v{n}M0 {i}h{n}" for i in range(1, n))
    return _tray(rows, n * cell, f'<path d="{lines}" stroke="{PAPER}" stroke-width="{1 / cell:.3f}" opacity=".5"/>')


def picture_svg(rows, cell=12):
    size = len(rows) * cell
    return _svg(size, size, _grid(rows, cell))


def smooth_svg(n, ops, scale=8):
    return _svg(n * scale, n * scale, _tray(_fine(n, ops, scale), n * scale))


def _label(op):
    if "drop" in op:
        return f'drop {op["ink"]} r{op["r"]}'
    axis = "x" if op["comb"] == "v" else "y"
    return f'comb {op["comb"]} {axis}={op["at"]} {op["shift"]:+d}'


def _mark(n, op, size):
    """The op drawn over a panel: a dark line on a light halo."""
    k = size / n
    if "drop" in op:
        cx, cy = ((c + 0.5) * k for c in op["drop"])
        shape = f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{(op["r"] + 0.5) * k:.1f}"/>'
        dashed = shape
        head = ""
    else:
        a = (op["at"] + 0.5) * k
        d = 1 if op["shift"] > 0 else -1
        tip = size / 2 + d * size * 0.32
        back = tip - d * 9
        if op["comb"] == "v":
            dashed = f'<path d="M{a:.1f} 0V{size}"/>'
            head = f"M{a - 6:.1f} {back:.1f}L{a:.1f} {tip:.1f}L{a + 6:.1f} {back:.1f}"
        else:
            dashed = f'<path d="M0 {a:.1f}H{size}"/>'
            head = f"M{back:.1f} {a - 6:.1f}L{tip:.1f} {a:.1f}L{back:.1f} {a + 6:.1f}"
        head = f'<path d="{head}"/>'
    return f'<svg width="{size}" height="{size}" fill="none">' + "".join(
        f'<g stroke="{c}" stroke-width="{w}"><g stroke-dasharray="5 3">{dashed}</g>{head}</g>'
        for c, w in (("#fffaf0", 4), (WRONG, 1.6))
    ) + "</svg>"


def steps_svg(n, ops, size=118, gap=9):
    scale = -(-size // n)
    body = ""
    for i, op in enumerate(ops):
        panel = _tray(_fine(n, ops[: i + 1], scale), size) + _mark(n, op, size)
        body += f'<g transform="translate({i * (size + gap) + 1},1)">{panel}'
        body += text(size / 2, size + 17, f"{i + 1}. {_label(op)}") + "</g>"
    return _svg(len(ops) * (size + gap) - gap + 2, size + 24, body)


def compare_svg(task, answer_ops, cell=11, gap=24):
    n, target = task["n"], task["target"]
    got = render(n, answer_ops)
    result = score(task, json.dumps(answer_ops))
    size = n * cell
    wrong = "".join(
        f"M{x} {y}h1v1h-1z" for y in range(n) for x in range(n) if got[y][x] != target[y][x]
    )
    faded = (
        f'<rect width="{n}" height="{n}" fill="{PAPER}" opacity=".72"/>'
        f'<path fill="{WRONG}" d="{wrong}" stroke="{PAPER}" stroke-width=".08"/>'
    )
    panels = [("target", _grid(target, cell)), ("attempt", _grid(got, cell)), ("wrong pixels", _tray(target, size, faded))]
    body = ""
    for i, (name, panel) in enumerate(panels):
        body += f'<g transform="translate({i * (size + gap) + 1},22)">{text(size / 2, -8, name, 13)}{panel}</g>'
    w = 3 * size + 2 * gap + 2
    caption = f'reward {result["reward"]:.2f} (mean ink IoU), exact: {"yes" if result["exact"] else "no"}, pixels right: {result["pixels"]:.0%}'
    body += text(w / 2, size + 45, caption, 13)
    return _svg(w, size + 54, body)
