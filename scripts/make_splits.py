"""Write the frozen splits. Seeds are counted up until each level has enough different targets."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from marbling import LEVELS, make  # noqa: E402

SIZES = {"dev": 20, "test": 50}


def main():
    out = {name: [] for name in SIZES}
    for level in LEVELS:
        seen, seed = set(), 0
        for name, size in SIZES.items():
            count = 0
            while count < size:
                task = make(seed, level)
                seed += 1
                key = tuple(task["target"])
                if key not in seen:
                    seen.add(key)
                    out[name].append(task)
                    count += 1
    for name, tasks in out.items():
        path = Path("data") / f"{name}.jsonl"
        path.write_text("".join(json.dumps(t) + "\n" for t in tasks))
        print(path, len(tasks))


if __name__ == "__main__":
    main()
