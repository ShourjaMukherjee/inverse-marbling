"""Draw the explanatory diagrams into docs/."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from marbling import draw, gen  # noqa: E402
from marbling.score import blobs, score  # noqa: E402
from marbling.sim import render  # noqa: E402

DOCS = Path(__file__).resolve().parent.parent / "docs"
W = 900
HARD = (96, 4)  # (seed, level)
REWARD = (17, 3)
ANSWER = (0, 1)
BOLD = 'font-weight="bold"'
BLUE, ORANGE, GREY = "#0072B2", "#E69F00", "#777777"


def page(h, body):
    return draw._svg(W, h, f'<rect width="{W}" height="{h}" fill="#ffffff"/>{body}')


def text(x, y, s, size=14, anchor="middle", extra=""):
    return draw.text(x, y, s, size, anchor, extra)


def rect(x, y, w, h, fill, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" {extra}/>'


def arrow(x1, x2, y):
    return f'<path d="M{x1} {y}H{x2 - 7}" stroke="{GREY}" stroke-width="2"/><path d="M{x2} {y}l-9 -5v10z" fill="{GREY}"/>'


def tray(x, y, n, ops, size, mark=None):
    """A smooth render: sim.trace sampled finer than one point per pixel."""
    scale = -(-size // n)
    over = draw._mark(n, mark, size) if mark else ""
    return f'<g transform="translate({x},{y})">{draw._tray(draw._fine(n, ops, scale), size)}{over}</g>'


def pixels(x, y, rows, size):
    """The exact pixel picture that the model sees and the verifier compares."""
    return f'<g transform="translate({x},{y})">{draw._tray(rows, size)}</g>'


def how_it_works():
    n = 20
    old = [{"drop": [9, 10], "r": 4, "ink": "A"}, {"drop": [10, 10], "r": 3, "ink": "B"}]
    new = {"drop": [10, 10], "r": 3, "ink": "C"}
    rings = old + [new, {"drop": [10, 10], "r": 2, "ink": "D"}]
    comb = {"comb": "v", "at": 10, "shift": 4}

    body = text(20, 28, "(a) Drop: put a disc of ink on the tray", 17, "start", BOLD)
    body += tray(20, 42, n, old, 180) + arrow(212, 262, 132) + tray(274, 42, n, old + [new], 180, new)
    body += text(110, 244, "Before") + text(364, 244, "After a new drop")
    for i, line in enumerate(["The new ink takes the centre.", "The old ink moves outward.", "It becomes a ring."]):
        body += text(490, 108 + i * 24, line, 15, "start")

    body += text(20, 290, "(b) Comb: pull one tine through the ink", 17, "start", BOLD)
    body += tray(20, 304, n, rings, 180, comb) + arrow(212, 262, 394) + tray(274, 304, n, rings + [comb], 180)
    body += text(110, 506, "Before (dashed: comb line)") + text(364, 506, "After one pull down")
    for i, line in enumerate(["Ink near the line moves far.", "Ink far from the line moves little.",
                              "This makes a sharp feather point."]):
        body += text(490, 370 + i * 24, line, 15, "start")

    body += text(20, 554, "(c) The loop", 17, "start", BOLD)
    steps = [("Generator", "knows an answer"), ("Picture", "written as text"), ("Model writes", "a JSON list"),
             ("Verifier", "replays the list"), ("Compare", "the pictures"), ("Reward", "from 0 to 1")]
    for i, (a, b) in enumerate(steps):
        x = 16 + i * 148
        body += rect(x, 570, 128, 58, "#eef3f8", 'stroke="#6f8aa5" rx="6"')
        body += text(x + 64, 595, a, 14, extra=BOLD) + text(x + 64, 615, b, 13)
        if i:
            body += arrow(x - 19, x - 1, 599)

    task = gen.make(*ANSWER)
    rows = task["target"]
    body += text(20, 664, "A real level 1 example", 15, "start", BOLD)
    body += text(80, 690, "Picture as text", 13)
    for i, row in enumerate(rows):
        body += text(80, 710 + i * 15, row, 13, extra='font-family="monospace" letter-spacing="1"')
    body += text(230, 690, "The same picture", 13) + pixels(170, 700, rows, 120)
    body += text(340, 752, "A correct answer:", 14, "start")
    body += rect(340, 764, 300, 34, "#f2f2f2", 'rx="4"')
    body += text(352, 786, json.dumps(task["solution"]), 14, "start")
    body += text(340, 822, "The letter B is one ink. A dot is an empty pixel.", 13, "start")
    return page(900, body)


def caption(i, op):
    if "drop" in op:
        return f'{i}. Drop ink {op["ink"]}, radius {op["r"]}'
    way = {"v": ("up", "down"), "h": ("left", "right")}[op["comb"]][op["shift"] > 0]
    axis = "x" if op["comb"] == "v" else "y"
    return f'{i}. Comb {way} by {abs(op["shift"])} at {axis}={op["at"]}'


def why_hard():
    task = gen.make(*HARD)
    n, ops = task["n"], task["solution"]
    first, last = ops[0]["ink"], ops[-1]["ink"]
    body = text(20, 30, f'Why undoing is hard: one real level {task["level"]} task, step by step', 18, "start", BOLD)
    for i, op in enumerate(ops):
        x, y = 16 + (i % 4) * 223, 50 + (i // 4) * 270
        body += tray(x, y, n, ops[: i + 1], 200, op) + text(x + 100, y + 222, caption(i + 1, op), 14)
        note = ""
        if i == 0:
            note = f"Ink {first} starts as a clean disc."
        elif i == len(ops) - 1:
            note = f"Last drop {last}: still a clean disc."
        body += text(x + 100, y + 243, note, 13, extra=BOLD) if note else ""
    # The free eighth cell holds the end state note.
    x = 16 + 3 * 223
    for i, line in enumerate(["At the end, the first", f"drop (ink {first}) is", "strongly bent.", "",
                              "Dashed marks show", "the operation just done."]):
        body += text(x + 100, 385 + i * 22, line, 15) if line else ""
    for i, line in enumerate([
        "Each operation moves all the ink that is already there.",
        "The amounts are not whole numbers (square roots, powers of 0.5).",
        "The model must undo the steps from last to first, and small errors add up.",
    ]):
        body += text(450, 608 + i * 24, line, 15)
    return page(672, body)


def results():
    data = [(1, 1, 12, 12, 12), (2, 3, 12, 12, 11), (3, 5, 12, 11, 1), (4, 7, 12, 2, 0), (5, 9, 12, 0, 0)]
    base, height = 390, 280
    body = text(450, 32, "More operations, fewer exact answers", 20, extra=BOLD)
    body += rect(360, 50, 16, 16, BLUE) + text(384, 63, "Opus", 14, "start")
    body += rect(470, 50, 16, 16, ORANGE) + text(494, 63, "Sonnet", 14, "start")
    for pct in (0, 25, 50, 75, 100):
        y = base - height * pct / 100
        body += f'<path d="M80 {y}H870" stroke="#dddddd"/>' + text(70, y + 5, f"{pct}%", 13, "end")
    body += text(20, 86, "Share of tasks solved exactly", 13, "start")
    for i, (level, ops, total, opus, sonnet) in enumerate(data):
        mid = 159 + i * 158
        for x, k, colour in ((mid - 60, opus, BLUE), (mid + 4, sonnet, ORANGE)):
            h = height * k / total
            body += rect(x, base - h, 56, h, colour) + text(x + 28, base - h - 7, f"{k} of {total}", 13)
        body += text(mid, 414, f"Level {level}", 15, extra=BOLD)
        body += text(mid, 434, f'{ops} operation{"s" if ops > 1 else ""}', 13)
        body += text(mid, 453, f"{total} tasks", 13)
    body += text(450, 490, "60 tasks per model. One run per task. No code tool: the models reason only.", 14)
    return page(510, body)


def reward():
    task = gen.make(*REWARD)
    n, size = task["n"], 240
    answers = [
        ("Target picture", None),
        ("Cheap answer: one disc per ink", blobs(task)),
        ("True drops, no combs", [op for op in task["solution"] if "drop" in op]),
    ]
    body = text(20, 30, f'Why the reward is rescaled: one real level {task["level"]} task', 18, "start", BOLD)
    for i, (name, ops) in enumerate(answers):
        x = 40 + i * 290
        body += text(x + 120, 62, name, 15, extra=BOLD)
        body += pixels(x, 74, render(n, ops) if ops else task["target"], size)
        if ops:
            got = score(task, json.dumps(ops))
            body += text(x + 120, 338, f'mean ink IoU {got["iou"]:.2f}', 15)
            body += text(x + 120, 360, f'reward {got["reward"]:.2f}', 15, extra=BOLD)
        else:
            body += text(x + 120, 338, "The answer must match this.", 14)
    body += text(450, 388, "Mean ink IoU: for each ink, shared pixels / covered pixels. Then take the mean.", 13)

    body += text(20, 428, "Averages for levels 2 to 5 (dev split)", 16, "start", BOLD)
    left, unit = 330, 440  # pixel of 0 and pixels per 1.0
    body += rect(520, 415, 16, 14, GREY) + text(544, 427, "lowest level", 13, "start")
    body += rect(660, 415, 16, 14, GREY, 'opacity=".4"') + text(684, 427, "up to highest level", 13, "start")
    groups = [("Cheap answer", (0.51, 0.67), (0.0, 0.0)), ("True drops, no combs", (0.65, 0.77), (0.19, 0.35))]
    for g, (name, iou, gain) in enumerate(groups):
        top = 450 + g * 80
        body += text(20, top + 36, name, 15, "start", BOLD)
        for j, (label, (lo, hi), colour) in enumerate((("mean ink IoU", iou, BLUE), ("reward", gain, ORANGE))):
            y = top + j * 30
            body += text(left - 12, y + 17, label, 13, "end")
            body += rect(left, y, unit * lo, 22, colour) + rect(left + unit * lo, y, unit * (hi - lo), 22, colour, 'opacity=".4"')
            value = f"{lo:.2f} to {hi:.2f}" if hi else "0.00"
            body += text(left + unit * hi + 10, y + 16, value, 13, "start")
    body += f'<path d="M{left} 444V590" stroke="#333333"/>' + text(left, 608, "0", 13)
    body += f'<path d="M{left + unit} 444V590" stroke="#bbbbbb"/>' + text(left + unit, 608, "1", 13)
    body += text(450, 642, "A guess with no reasoning gets about 0.6 on the raw score.", 15, extra=BOLD)
    body += text(450, 666, "The reward counts only what is above that guess.", 15, extra=BOLD)
    return page(690, body)


def rl():
    """The level 1 RL run: dev score by training step, from results/rl-level1/log.jsonl."""
    rows = [json.loads(line) for line in open(DOCS.parent / "results" / "rl-level1" / "log.jsonl")]
    evals = [(int(r["eval"].split()[1]), r["L1"]["iou"], r["L1"]["exact"], r["L1"]["tasks"]) for r in rows if "eval" in r]
    fixed = 0.405  # the best single answer for all 20 dev tasks, by a full search
    x0, x1, y0, y1 = 90, 840, 390, 90

    def px(step):
        return x0 + (x1 - x0) * step / evals[-1][0]

    def py(v):
        return y0 - (y0 - y1) * v

    body = text(450, 32, "A small model learns from the reward alone", 20, extra=BOLD)
    body += text(450, 56, "Qwen3 4B with LoRA, level 1 (one drop), 20 dev tasks, no example answers", 14)
    for v in (0, 0.25, 0.5, 0.75, 1):
        body += f'<path d="M{x0} {py(v)}H{x1}" stroke="#dddddd"/>' + text(x0 - 10, py(v) + 5, f"{v:.2f}", 13, "end")
    body += f'<path d="M{x0} {py(fixed)}H{x1}" stroke="{GREY}" stroke-width="2" stroke-dasharray="7 5"/>'
    body += text(x1, py(fixed) + 20, "best possible fixed answer: 0.41, 0 exact", 13, "end")
    line = " ".join(f"{px(s):.1f},{py(v):.1f}" for s, v, _, _ in evals)
    body += f'<polyline points="{line}" fill="none" stroke="{BLUE}" stroke-width="3"/>'
    for s, v, k, n in evals:
        body += f'<circle cx="{px(s):.1f}" cy="{py(v):.1f}" r="5" fill="{BLUE}"/>'
        body += text(px(s), py(v) - 14, f"{v:.2f}", 13)
        body += rect(px(s) - 24, y0 + 44, 48, 24, ORANGE if k else "#eeeeee") + text(px(s), y0 + 61, f"{k} of {n}", 13)
        body += text(px(s), y0 + 22, str(s), 13)
    body += text(x0 - 60, y1 - 18, "Overlap with the target (mean ink IoU)", 13, "start")
    body += text(x0 - 12, y0 + 22, "step", 13, "end") + text(x0 - 34, y0 + 61, "exact", 13, "end")
    body += text(450, y0 + 100, "One run on a free Colab T4. The dev shapes were in training with other inks,", 14)
    body += text(450, y0 + 120, "so this shows learning, not yet generalisation to new shapes.", 14)
    return page(530, body)


def main():
    DOCS.mkdir(exist_ok=True)
    for name, make in (("how-it-works", how_it_works), ("why-hard", why_hard), ("results", results), ("reward", reward), ("rl", rl)):
        path = DOCS / f"{name}.svg"
        path.write_text(make() + "\n")
        print(path, f"{path.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
