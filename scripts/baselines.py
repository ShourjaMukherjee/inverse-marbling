"""Cheap answers on a split: what the reward gives with no real inference."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from marbling import score  # noqa: E402
from marbling.score import blobs  # noqa: E402


def empty(task):
    return []


def true_drops(task):
    """The stored drops with no combs: an upper bound for an answer that ignores the combs."""
    return [op for op in task["solution"] if "drop" in op]


def main(path="data/dev.jsonl"):
    tasks = [json.loads(line) for line in open(path)]
    print(f"`{path}`, mean reward / mean ink IoU / exact rate\n")
    print("| level | empty | one blob per ink | true drops, no combs |")
    print("|---|---|---|---|")
    for level in sorted({t["level"] for t in tasks}):
        cells = []
        for answer in (empty, blobs, true_drops):
            got = [score(t, json.dumps(answer(t)) or "[]") for t in tasks if t["level"] == level]
            cells.append(" / ".join((f"{sum(g['reward'] for g in got) / len(got):.2f}", f"{sum(g['iou'] for g in got) / len(got):.2f}", f"{sum(g['exact'] for g in got) / len(got):.0%}")))
        print(f"| {level} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main(*sys.argv[1:])
