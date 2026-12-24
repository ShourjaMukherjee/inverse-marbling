"""How far is a wrong answer from a right one? Greedy repair: at most STEPS single edits, each the best one found.

Edits: move or resize one drop (centre within 3 pixels), replace one comb, add a comb, delete an op, swap two neighbours.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from marbling.score import ink_iou  # noqa: E402
from marbling.sim import render  # noqa: E402

STEPS = 4


def edits(ops, task):
    n = task["n"]
    combs = [{"comb": c, "at": k, "shift": z} for c in "vh" for k in range(n) for z in task["shifts"]]
    for i, op in enumerate(ops):
        yield "delete", ops[:i] + ops[i + 1 :]
        if i:
            yield "swap", ops[: i - 1] + [op, ops[i - 1]] + ops[i + 1 :]
        if "drop" in op:
            for dx in range(-3, 4):
                for dy in range(-3, 4):
                    for r in task["sizes"]:
                        new = {"drop": [op["drop"][0] + dx, op["drop"][1] + dy], "r": r, "ink": op["ink"]}
                        if new != op:
                            yield "drop", ops[:i] + [new] + ops[i + 1 :]
        else:
            for new in combs:
                if new != op:
                    yield "comb", ops[:i] + [new] + ops[i + 1 :]
    if len(ops) < task["max_ops"]:
        for i in range(len(ops) + 1):
            for new in combs:
                yield "add comb", ops[:i] + [new] + ops[i:]


def repair(task, ops):
    """Return (list of edit names, final iou). Stops at an exact picture or after STEPS edits."""
    done, best = [], ink_iou(render(task["n"], ops), task["target"])
    for _ in range(STEPS):
        if render(task["n"], ops) == task["target"]:
            break
        top = max(((ink_iou(render(task["n"], new), task["target"]), name, new) for name, new in edits(ops, task)), key=lambda t: t[0])
        if top[0] <= best:
            break
        best, ops = top[0], top[2]
        done.append(top[1])
    return done, best, render(task["n"], ops) == task["target"]


def main(split, *files):
    tasks = {t["id"]: t for t in map(json.loads, open(split))}
    print("| task | iou before | edits | iou after | exact after |\n|---|---|---|---|---|")
    for f in files:
        for tid, ops in json.load(open(f)).items():
            task = tasks[tid]
            before = ink_iou(render(task["n"], ops), task["target"])
            if before == 1:
                continue
            done, after, exact = repair(task, ops)
            print(f"| {tid} | {before:.2f} | {', '.join(done) or 'none'} | {after:.2f} | {'yes' if exact else 'no'} |", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
