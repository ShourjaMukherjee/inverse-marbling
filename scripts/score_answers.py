"""Score saved answers: JSON files of {task id: list of operations}. Prints a table by level."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from marbling import score  # noqa: E402


def main(split, *files):
    tasks = {t["id"]: t for t in map(json.loads, open(split))}
    by = {}
    for f in files:
        for tid, ops in json.load(open(f)).items():
            by.setdefault(tasks[tid]["level"], []).append(score(tasks[tid], json.dumps(ops)))
    print("| level | operations | tasks | exact | mean reward |\n|---|---|---|---|---|")
    for level, got in sorted(by.items()):
        ops = next(t["max_ops"] for t in tasks.values() if t["level"] == level)
        print(f"| {level} | {ops} | {len(got)} | {sum(g['exact'] for g in got)} | {sum(g['reward'] for g in got) / len(got):.2f} |")
    every = [g for got in by.values() for g in got]
    print(f"| all | | {len(every)} | {sum(g['exact'] for g in every)} | {sum(g['reward'] for g in every) / len(every):.2f} |")


if __name__ == "__main__":
    main(*sys.argv[1:])
