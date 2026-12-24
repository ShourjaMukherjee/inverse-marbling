"""Evaluate a Hugging Face model on a split, on one GPU (for example a Colab T4).

    python3 scripts/hf_eval.py --model Qwen/Qwen3-4B-Instruct-2507 --levels 1 2 3 --limit 20

Writes runs/<name>.jsonl (one record per task, resumes if the file exists) and prints a table.
--stub oracle|blobs runs with no model, to test the pipeline.
"""

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from marbling import prompt, score  # noqa: E402
from marbling.score import blobs  # noqa: E402


DIRECT = "Reply with the JSON list only. Do not write any other text."


def load(name, four_bit):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(name)
    tok.padding_side = "left"
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    kwargs = {"device_map": "auto"}
    if four_bit:
        from transformers import BitsAndBytesConfig

        kwargs["quantization_config"] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_compute_dtype=torch.float16)
    else:
        kwargs["torch_dtype"] = torch.float16
    return tok, AutoModelForCausalLM.from_pretrained(name, **kwargs).eval()


def generate(tok, model, prompts, max_new_tokens):
    import torch

    texts = [tok.apply_chat_template([{"role": "user", "content": p}], tokenize=False, add_generation_prompt=True) for p in prompts]
    batch = tok(texts, return_tensors="pt", padding=True).to(model.device)
    with torch.no_grad():
        out = model.generate(**batch, max_new_tokens=max_new_tokens, do_sample=False, pad_token_id=tok.pad_token_id)
    new = out[:, batch["input_ids"].shape[1] :]
    return [(tok.decode(row, skip_special_tokens=True), int((row != tok.pad_token_id).sum())) for row in new]


def table(records):
    lines = ["| level | tasks | exact | mean reward | valid | hit token limit |", "|---|---|---|---|---|---|"]
    for level in sorted({r["level"] for r in records}):
        got = [r for r in records if r["level"] == level]
        n = len(got)
        lines.append(
            f"| {level} | {n} | {sum(r['exact'] for r in got)} | {sum(r['reward'] for r in got) / n:.2f} "
            f"| {sum(r['valid'] for r in got)} | {sum(r['truncated'] for r in got)} |"
        )
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen3-4B-Instruct-2507")
    ap.add_argument("--split", default=str(ROOT / "data" / "dev.jsonl"))
    ap.add_argument("--levels", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--limit", type=int, default=20, help="tasks per level")
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--max-new-tokens", type=int, default=1024)
    ap.add_argument("--four-bit", action="store_true", help="load in 4-bit (needs bitsandbytes)")
    ap.add_argument("--direct", action="store_true", help="ask for the JSON list only, with no working")
    ap.add_argument("--labels", action="store_true", help="write the picture with row labels and spaces")
    ap.add_argument("--stub", choices=["oracle", "blobs"])
    ap.add_argument("--out")
    args = ap.parse_args()

    name = args.out or (args.stub or args.model.split("/")[-1]) + ("-direct" if args.direct else "") + ("-labels" if args.labels else "") + "-dev"
    suffix = "\n\n" + DIRECT if args.direct else ""
    path = ROOT / "runs" / f"{name}.jsonl"
    path.parent.mkdir(exist_ok=True)
    records = [json.loads(line) for line in open(path)] if path.exists() else []
    seen = {r["id"] for r in records}

    per = {}
    tasks = []
    for t in map(json.loads, open(args.split)):
        if t["level"] in args.levels and per.get(t["level"], 0) < args.limit:
            per[t["level"]] = per.get(t["level"], 0) + 1
            if t["id"] not in seen:
                tasks.append(t)
    print(f"{len(seen)} done before, {len(tasks)} to run, output {path}", flush=True)

    if tasks and not args.stub:
        tok, model = load(args.model, args.four_bit)
    with open(path, "a") as f:
        for i in range(0, len(tasks), args.batch):
            chunk = tasks[i : i + args.batch]
            start = time.time()
            if args.stub:
                outs = [(json.dumps(t["solution"] if args.stub == "oracle" else blobs(t)), 0) for t in chunk]
            else:
                outs = generate(tok, model, [prompt(t, args.labels) + suffix for t in chunk], args.max_new_tokens)
            for t, (text, n_tokens) in zip(chunk, outs):
                got = score(t, text)
                rec = {
                    "id": t["id"],
                    "level": t["level"],
                    "reward": got["reward"],
                    "exact": got["exact"],
                    "valid": got["valid"],
                    "error": got["error"],
                    "tokens": n_tokens,
                    "truncated": n_tokens >= args.max_new_tokens,
                    "output": text,
                }
                records.append(rec)
                f.write(json.dumps(rec) + "\n")
                f.flush()
            print(f"{min(i + args.batch, len(tasks))}/{len(tasks)}  {time.time() - start:.0f} s for this batch", flush=True)

    print(f"\nmodel: {args.stub or args.model}, max_new_tokens {args.max_new_tokens}, greedy, 4-bit: {args.four_bit}, direct: {args.direct}\n")
    print(table(records))
    for r in [r for r in records if r["valid"] and not r["exact"]][:3]:
        print(f"\n--- example of a valid wrong answer, {r['id']}, reward {r['reward']:.2f}\n{r['output'][-300:]}")
    bad = [r for r in records if not r["valid"]][:2]
    for r in bad:
        print(f"\n--- example of an invalid answer, {r['id']}: {r['error']}\n{r['output'][-600:]}")


if __name__ == "__main__":
    main()
