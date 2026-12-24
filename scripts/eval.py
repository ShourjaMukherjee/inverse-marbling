"""Evaluate a model behind an OpenAI-compatible chat completions endpoint.

API key, if needed: environment variable EVAL_API_KEY.
"""

import argparse
import json
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from marbling import prompt, score  # noqa: E402


def ask(args, task):
    body = {
        "model": args.model,
        "messages": [{"role": "user", "content": prompt(task)}],
        "max_tokens": args.max_tokens,
        "temperature": args.temperature,
    }
    headers = {"Content-Type": "application/json"}
    if key := os.environ.get("EVAL_API_KEY"):
        headers["Authorization"] = f"Bearer {key}"
    url = args.base_url.rstrip("/") + "/chat/completions"
    request = urllib.request.Request(url, json.dumps(body).encode(), headers)
    with urllib.request.urlopen(request, timeout=args.timeout) as response:
        return json.load(response)


def run_one(args, task):
    rec = {"id": task["id"], "level": task["level"], "model": args.model}
    start = time.time()
    try:
        reply = ask(args, task)
        choice = reply["choices"][0]
        message = choice["message"]
    except Exception as e:  # infrastructure, not the model: no reward
        detail = f"{type(e).__name__}: {e}"
        if key := os.environ.get("EVAL_API_KEY"):
            detail = detail.replace(key, "***")
        return rec | {"failed": detail}
    answer = message.get("content") or ""
    return rec | {
        "answer": answer,
        "reasoning": message.get("reasoning") or message.get("reasoning_content"),
        **score(task, answer),
        "finish_reason": choice.get("finish_reason"),
        "usage": reply.get("usage"),
        "seconds": round(time.time() - start, 1),
    }


def table(tasks, records):
    lines = ["| level | n | mean reward | exact | valid | API failures |", "|---|---|---|---|---|---|"]
    levels = sorted({t["level"] for t in tasks})
    for level in [*levels, "all"]:
        recs = [records[t["id"]] for t in tasks if level in ("all", t["level"])]
        ok = [r for r in recs if "failed" not in r]
        n = len(ok)
        cells = ["-"] * 3
        if n:
            cells = [
                f"{sum(r['reward'] for r in ok) / n:.3f}",
                f"{sum(r['reward'] == 1.0 for r in ok) / n:.0%}",
                f"{sum(r['valid'] for r in ok) / n:.0%}",
            ]
        lines.append("| " + " | ".join(map(str, [level, n, *cells, len(recs) - n])) + " |")
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base-url", required=True, help="for example http://127.0.0.1:8321/v1")
    p.add_argument("--model", required=True)
    p.add_argument("--split", default=str(ROOT / "data" / "dev.jsonl"))
    p.add_argument("--levels", type=int, nargs="+")
    p.add_argument("--limit", type=int, help="tasks per level")
    p.add_argument("--max-tokens", type=int, default=4096)
    p.add_argument("--temperature", type=float, default=0)
    p.add_argument("--concurrency", type=int, default=1)
    p.add_argument("--timeout", type=float, default=3600, help="seconds per request")
    p.add_argument("--out", help="run name; writes runs/<name>.jsonl")
    args = p.parse_args()

    tasks, seen = [], {}
    with open(args.split) as f:
        for task in map(json.loads, f):
            if args.levels and task["level"] not in args.levels:
                continue
            seen[task["level"]] = seen.get(task["level"], 0) + 1
            if args.limit is None or seen[task["level"]] <= args.limit:
                tasks.append(task)

    name = args.out or f"{args.model.split('/')[-1]}-{Path(args.split).stem}"
    path = ROOT / "runs" / f"{name}.jsonl"
    path.parent.mkdir(exist_ok=True)
    records = {}
    if path.exists():
        for line in path.read_text().splitlines():
            try:
                rec = json.loads(line)
            except ValueError:  # a line cut off by an interrupt
                continue
            if rec["model"] != args.model:
                p.error(f"{path} holds results for {rec['model']}; use another --out")
            if "failed" not in rec:
                records[rec["id"]] = rec

    todo = [t for t in tasks if t["id"] not in records]
    with path.open("w") as f, ThreadPoolExecutor(args.concurrency) as pool:
        f.writelines(json.dumps(r) + "\n" for r in records.values())
        f.flush()
        futures = [pool.submit(run_one, args, t) for t in todo]
        for i, future in enumerate(as_completed(futures), 1):
            rec = future.result()
            records[rec["id"]] = rec
            f.write(json.dumps(rec) + "\n")
            f.flush()
            status = rec.get("failed") or f"reward {rec['reward']:.2f}"
            print(f"{i}/{len(todo)} {rec['id']} {status}", file=sys.stderr, flush=True)

    print(table(tasks, records))


if __name__ == "__main__":
    main()
