"""Draw one generated task: its steps and its picture grid. The README pictures come from scripts/diagrams.py."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from marbling import draw, gen  # noqa: E402


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--level", type=int, choices=gen.LEVELS, default=4)
    p.add_argument("--out", type=Path, default=Path("."))
    args = p.parse_args()
    task = gen.make(args.seed, args.level)
    files = {
        args.out / f'{task["id"]}-steps.svg': draw.steps_svg(task["n"], task["solution"]),
        args.out / f'{task["id"]}-grid.svg': draw.picture_svg(task["target"]),
    }
    for path, svg in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(svg + "\n")
        print(path, f"{path.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
