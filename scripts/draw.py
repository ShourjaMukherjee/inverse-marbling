"""Draw the README pictures, or one generated task."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from marbling import draw, gen  # noqa: E402

DOCS = Path(__file__).resolve().parent.parent / "docs"
EXAMPLE_SEED = 9
LEVEL_SEEDS = {1: 0, 2: 1, 3: 3, 4: 6, 5: 2}


def _inner_width(svg):
    return int(svg.split('width="', 1)[1].split('"', 1)[0])


def example():
    task = gen.make(EXAMPLE_SEED, 4)
    n, ops = task["n"], task["solution"]
    # A near miss: the last comb two lines off.
    last = max(i for i, op in enumerate(ops) if "comb" in op)
    attempt = ops[:last] + [dict(ops[last], at=ops[last]["at"] - 2)] + ops[last + 1 :]
    steps, compare = draw.steps_svg(n, ops), draw.compare_svg(task, attempt)
    body = draw.text(9, 26, "The solution, one operation at a time", 15, "start", 'font-weight="bold"')
    body += draw.place(steps, (900 - _inner_width(steps)) // 2, 40)
    body += draw.text(9, 214, "Scoring an attempt: the last comb is two lines off", 15, "start", 'font-weight="bold"')
    body += draw.place(compare, (900 - _inner_width(compare)) // 2, 230)
    return draw.page(900, 564, body)


def levels():
    body = ""
    for i, (level, seed) in enumerate(LEVEL_SEEDS.items()):
        task = gen.make(seed, level)
        x = 12 + i * 178
        side = task["n"] * 8
        smooth = draw.smooth_svg(task["n"], task["solution"])
        smooth = smooth.replace(f'width="{side}" height="{side}"', 'width="164" height="164"', 1)
        body += draw.place(smooth, x, 12)
        count = len(task["solution"])
        body += draw.text(x + 82, 196, f"level {level}", 14, extra='font-weight="bold"')
        body += draw.text(x + 82, 213, f'{count} operation{"s" if count > 1 else ""}')
    return draw.page(900, 226, body)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--docs", action="store_true", help="write docs/example.svg and docs/levels.svg")
    p.add_argument("--seed", type=int)
    p.add_argument("--level", type=int, choices=gen.LEVELS, default=4)
    p.add_argument("--out", type=Path, default=Path("."))
    args = p.parse_args()
    if not args.docs and args.seed is None:
        p.error("give --docs or --seed")
    files = {}
    if args.docs:
        files[DOCS / "example.svg"] = example()
        files[DOCS / "levels.svg"] = levels()
    if args.seed is not None:
        task = gen.make(args.seed, args.level)
        files[args.out / f'{task["id"]}-steps.svg'] = draw.steps_svg(task["n"], task["solution"])
        files[args.out / f'{task["id"]}-grid.svg'] = draw.picture_svg(task["target"])
    for path, svg in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(svg + "\n")
        print(path, f"{path.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
