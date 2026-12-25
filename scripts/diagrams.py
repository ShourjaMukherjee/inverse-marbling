"""Draw the picture story and the two charts into docs/."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from marbling import draw, gen  # noqa: E402
from marbling.score import blobs, score  # noqa: E402
from marbling.sim import render  # noqa: E402

DOCS = ROOT / "docs"
W = 900
BOLD = 'font-weight="bold"'
BLUE, ORANGE, GREY = "#0072B2", "#E69F00", draw.GREY
LINE = "#b9ad95"
INKS = {"A": "blue", "B": "red", "C": "yellow", "D": "green", "E": "purple"}

# (seed, level) of the real tasks in the pictures
PUZZLE = (8, 3)  # also the task of the check picture
FILM = (6, 3)
ALMOST = (16, 3)
HARD = ((4, 1), (9, 3), (9, 5))
LEVEL_SEEDS = {1: 0, 2: 1, 3: 3, 4: 6, 5: 2}


def page(h, body):
    return draw._svg(W, h, f'<rect width="{W}" height="{h}" fill="#ffffff"/>{body}')


def text(x, y, s, size=14, anchor="middle", extra=""):
    return draw.text(x, y, s, size, anchor, extra)


def title(s):
    return text(450, 46, s, 28, extra=BOLD)


def line(y, s):
    return text(450, y, s, 20)


def head(x, y, s):
    return text(x, y, s, 20, extra=BOLD)


def rect(x, y, w, h, fill, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" {extra}/>'


def plural(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def place(x, y, body):
    return f'<g transform="translate({x},{y})">{body}</g>'


def tray(x, y, n, ops, size, comb=None):
    """A smooth render: sim.trace sampled finer than one point per square. `comb` is drawn as an arrow."""
    scale = -(-size // n)
    over = draw.pull(n, comb, size) if comb else ""
    return place(x, y, draw._tray(draw._fine(n, ops, scale), size) + over)


def squares(x, y, rows, size):
    """The exact grid of squares that the computer sees and the check compares."""
    return place(x, y, draw._grid(rows, size / len(rows)))


def words(op):
    if "drop" in op:
        return f'Drop {INKS[op["ink"]]}'
    way = {"v": ("up", "down"), "h": ("left", "right")}[op["comb"]][op["shift"] > 0]
    return f"Comb {way}"


def card(x, y, w, h, number, op, n, size, wrong=False):
    """One step as a small card: a tiny tray that shows the step, and a few words."""
    icon, pad = h - 10, 5
    k = icon / n
    mark = rect(0, 0, icon, icon, draw.PAPER, f'stroke="{LINE}"')
    if "drop" in op:
        cx, cy = ((c + 0.5) * k for c in op["drop"])
        mark += f'<circle cx="{cx:g}" cy="{cy:g}" r="{(op["r"] + 0.5) * k:g}" fill="{draw.PALETTE[op["ink"]]}"/>'
    else:
        mark += draw.pull(n, op, icon)
    label = f"{number}. {words(op)}" + (" ink" if "drop" in op else "")
    edge = f'stroke="{draw.RED}" stroke-width="3.5"' if wrong else f'stroke="{LINE}"'
    return (
        rect(x, y, w, h, "#ffffff", f'rx="6" {edge}')
        + place(x + pad, y + pad, mark)
        + text(x + h + 6, y + h / 2 + size * 0.35, label, size, "start", BOLD)
    )


def puzzle():
    task = gen.make(*PUZZLE)
    n, ops = task["n"], task["solution"]
    body = title("The puzzle")
    body += head(225, 100, "The computer sees this")
    body += tray(25, 125, n, ops, 400)
    body += text(500, 300, "?", 72, extra=BOLD) + draw.arrow(445, 560, 340, 8)
    body += head(720, 100, "It must find these steps, in order")
    for i, op in enumerate(ops):
        body += card(585, 125 + i * 82, 290, 72, i + 1, op, n, 20)
    return page(555, body)


def drop():
    n = 20
    ops = [{"drop": [9, 10], "r": 4, "ink": "A"}, {"drop": [10, 10], "r": 3, "ink": "B"},
           {"drop": [10, 10], "r": 3, "ink": "C"}]
    body = title("An ink drop pushes the old ink away")
    for i, words_ in enumerate(("Drop blue ink", "Then drop red ink", "Then drop yellow ink")):
        x = 25 + i * 300
        body += tray(x, 90, n, ops[: i + 1], 250) + head(x + 125, 375, words_)
        if i:
            body += draw.arrow(x - 43, x - 7, 215, 4)
    body += line(430, "The old ink is pushed out into rings.")
    return page(460, body)


def comb():
    n = 20
    rings = [{"drop": [9, 10], "r": 4, "ink": "A"}, {"drop": [10, 10], "r": 3, "ink": "B"},
             {"drop": [10, 10], "r": 3, "ink": "C"}, {"drop": [10, 10], "r": 2, "ink": "D"}]
    pulled = {"comb": "v", "at": 10, "shift": 4}
    body = title("A comb pulls the ink")
    body += tray(40, 90, n, rings, 360, pulled) + draw.arrow(418, 482, 270, 6)
    body += tray(500, 90, n, rings + [pulled], 360)
    body += head(220, 490, "Pull one comb tooth down") + head(680, 490, "After the pull")
    body += line(540, "Ink near the comb moves far. Ink far away moves little.")
    return page(570, body)


def steps():
    task = gen.make(*FILM)
    n, ops = task["n"], task["solution"]
    body = title("Step by step, a picture grows")
    for i, op in enumerate(ops):
        row, col = divmod(i, 3)
        left = 25 if row == 0 else 175  # the second row has two trays: centre it
        x, y = left + col * 300, 80 + row * 320
        body += tray(x, y, n, ops[: i + 1], 250, op if "comb" in op else None)
        body += head(x + 125, y + 282, f"{i + 1}. {words(op)}")
        if col:
            body += draw.arrow(x - 43, x - 7, y + 125, 4)
    return page(710, body)


def changed(task):
    """The true steps with the last comb pulled the other way."""
    ops = task["solution"]
    i = max(i for i, op in enumerate(ops) if "comb" in op)
    return i, ops[:i] + [dict(ops[i], shift=-ops[i]["shift"])] + ops[i + 1 :]


def check_answer():
    task = gen.make(*PUZZLE)
    n, target = task["n"], task["target"]
    i_wrong, wrong_ops = changed(task)
    body = title("How we check the answer")
    size = 240
    for answer, right, y in ((task["solution"], True, 90), (wrong_ops, False, 455)):
        assert score(task, json.dumps(answer))["exact"] is right
        got = render(n, answer)
        body += text(115, y, "The computer\u2019s steps" if right else "One step changed", 18, extra=BOLD)
        body += text(368, y, "Its picture", 18, extra=BOLD)
        body += text(662, y, "The real picture", 18, extra=BOLD)
        for i, op in enumerate(answer):
            body += card(18, y + 20 + i * 49, 194, 44, i + 1, op, n, 16, not right and i == i_wrong)
        body += draw.arrow(216, 245, y + 140, 4)
        body += squares(248, y + 20, got, size)
        cells = {(c, r) for r in range(n) for c in range(n) if got[r][c] != target[r][c]}
        body += place(248, y + 20, draw.outline(cells, size / n))
        body += text(515, y + 157, "=" if right else "\u2260", 52, extra=BOLD)
        body += squares(542, y + 20, target, size)
        body += (draw.check if right else draw.cross)(795, y + 100, 80)
        body += text(450, y + 298, "Same picture. Correct." if right else "Different picture. Wrong.", 22, extra=BOLD)
    body += '<path d="M25 422H875" stroke="#dddddd" stroke-width="2"/>'
    return page(780, body)


def hard():
    body = title("Why it gets hard")
    notes = ("you can see the drop", "the first drops are bent", "the first drops are hard to recognise")
    for i, ((seed, level), note) in enumerate(zip(HARD, notes)):
        task = gen.make(seed, level)
        x = 25 + i * 295
        body += tray(x, 90, task["n"], task["solution"], 260)
        body += head(x + 130, 385, plural(len(task["solution"]), "step") + ":")
        body += text(x + 130, 412, note, 16)
    body += line(465, "Each new step bends everything that came before it.")
    return page(495, body)


def almost():
    task = gen.make(*ALMOST)
    n = task["n"]
    panels = (
        (("The real picture",), task["target"], None),
        (("A lazy guess:", "one round blob for each ink"), render(n, blobs(task)), "Looks close. Still wrong."),
        (("The right drops,", "but no comb"), render(n, [op for op in task["solution"] if "drop" in op]),
         "Closer. Still wrong."),
    )
    body = title("Almost right is not right")
    for i, (names, rows, verdict) in enumerate(panels):
        x = 25 + i * 295
        for j, name in enumerate(names):
            body += text(x + 130, 100 + j * 24 + (12 if len(names) == 1 else 0), name, 18, extra=BOLD)
        body += squares(x, 140, rows, 260)
        body += (draw.cross if verdict else draw.check)(x + 110, 415, 40)
        body += text(x + 130, 485, verdict or "The answer must match this.", 18)
    body += line(540, "Only the exact picture counts as solved.")
    return page(570, body)


def levels():
    body = title("Five levels: more steps")
    for i, (level, seed) in enumerate(LEVEL_SEEDS.items()):
        task = gen.make(seed, level)
        x = 15 + i * 180
        body += tray(x, 80, task["n"], task["solution"], 150)
        body += text(x + 75, 262, f"Level {level}", 18, extra=BOLD)
        body += text(x + 75, 286, plural(len(task["solution"]), "step"), 16)
    return page(310, body)


def results():
    data = [(1, 1, 12, 12, 12), (2, 3, 12, 12, 11), (3, 5, 12, 11, 1), (4, 7, 12, 2, 0), (5, 9, 12, 0, 0)]
    base, height = 390, 280
    body = text(450, 32, "More steps, fewer exact answers", 20, extra=BOLD)
    body += rect(360, 50, 16, 16, BLUE) + text(384, 63, "Opus", 14, "start")
    body += rect(470, 50, 16, 16, ORANGE) + text(494, 63, "Sonnet", 14, "start")
    for pct in (0, 25, 50, 75, 100):
        y = base - height * pct / 100
        body += f'<path d="M80 {y}H870" stroke="#dddddd"/>' + text(70, y + 5, f"{pct}%", 14, "end")
    body += text(20, 84, "Share of tasks solved exactly", 14, "start")
    for i, (level, ops, total, opus, sonnet) in enumerate(data):
        mid = 159 + i * 158
        for x, k, colour in ((mid - 60, opus, BLUE), (mid + 4, sonnet, ORANGE)):
            h = height * k / total
            body += rect(x, base - h, 56, h, colour) + text(x + 28, base - h - 7, f"{k} of {total}", 14)
        body += text(mid, 414, f"Level {level}", 15, extra=BOLD)
        body += text(mid, 434, plural(ops, "step"), 14)
        body += text(mid, 453, f"{total} tasks", 14)
    body += text(450, 490, "60 tasks per model. One run per task. No code tool: the models reason only.", 14)
    return page(510, body)


def rl():
    """The level 1 practice run by training step, from results/rl-level1/log.jsonl."""
    rows = [json.loads(line) for line in open(DOCS.parent / "results" / "rl-level1" / "log.jsonl")]
    evals = [(int(r["eval"].split()[1]), r["L1"]["iou"], r["L1"]["exact"], r["L1"]["tasks"]) for r in rows if "eval" in r]
    fixed = 0.405  # one fixed centre and size for all 20 dev tasks, with the ink letter copied from each picture
    x0, x1, y0, y1 = 90, 840, 390, 90

    def px(step):
        return x0 + (x1 - x0) * step / evals[-1][0]

    def py(v):
        return y0 - (y0 - y1) * v

    body = text(450, 32, "A small AI model learns the puzzle by practice", 20, extra=BOLD)
    body += text(450, 56, "It gets no example answers. It only gets a score for each try.", 14)
    for v in (0, 0.25, 0.5, 0.75, 1):
        body += f'<path d="M{x0} {py(v)}H{x1}" stroke="#dddddd"/>' + text(x0 - 10, py(v) + 5, f"{v:.2f}", 14, "end")
    body += f'<path d="M{x0} {py(fixed)}H{x1}" stroke="{GREY}" stroke-width="2" stroke-dasharray="7 5"/>'
    body += text(x1, py(fixed) + 20, f"one fixed drop, with the ink colour copied from the picture: {fixed:.2f}", 14, "end")
    line = " ".join(f"{px(s):.1f},{py(v):.1f}" for s, v, _, _ in evals)
    body += f'<polyline points="{line}" fill="none" stroke="{BLUE}" stroke-width="3"/>'
    for s, v, k, n in evals:
        body += f'<circle cx="{px(s):.1f}" cy="{py(v):.1f}" r="5" fill="{BLUE}"/>'
        body += text(px(s), py(v) - 14, f"{v:.2f}", 14)
        body += rect(px(s) - 24, y0 + 44, 48, 24, ORANGE if k else "#eeeeee") + text(px(s), y0 + 61, f"{k} of {n}", 14)
        body += text(px(s), y0 + 22, str(s), 14)
    body += text(x0 - 60, y1 - 12, "How close its picture is to the real one (1.00 = same)", 14, "start")
    body += text(x0 - 12, y0 + 22, "step", 14, "end")
    body += text(x0 - 34, y0 + 54, "exactly", 14, "end") + text(x0 - 34, y0 + 71, "right", 14, "end")
    body += text(450, y0 + 100, "One practice run. It shows learning on easy puzzles, not yet on new shapes.", 14)
    return page(510, body)


def main():
    DOCS.mkdir(exist_ok=True)
    story = (puzzle, drop, comb, steps, check_answer, hard, almost, levels)
    names = ("puzzle", "drop", "comb", "steps", "check", "hard", "almost", "levels")
    files = [(f"{i}-{name}", make) for i, (name, make) in enumerate(zip(names, story))]
    for name, make in (*files, ("results", results), ("rl", rl)):
        path = DOCS / f"{name}.svg"
        path.write_text(make() + "\n")
        print(path, f"{path.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
