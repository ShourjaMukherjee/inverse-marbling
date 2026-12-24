"""A small GRPO-style RL run with LoRA on one GPU (for example a Colab T4).

    python3 scripts/train_grpo.py --levels 1 --steps 80

Each step: take some new tasks, sample a group of answers for each task, score them with the verifier,
and push up the answers that are better than their group mean. One update per step, no clipping, no KL term.
The model is loaded in 4-bit. The same 4-bit model is evaluated (greedy) on the dev split before, during and after.
Training tasks never have a picture that is in data/dev.jsonl or data/test.jsonl, also not in other inks.
"""

import argparse
import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from hf_eval import DIRECT  # noqa: E402
from marbling import make, prompt, score  # noqa: E402


def canon(target):
    """The picture with its inks renamed by first appearance, so the same shapes in other inks are equal."""
    names = {}
    return tuple("".join(c if c == "." else names.setdefault(c, chr(97 + len(names))) for c in row) for row in target)


def held_out():
    return {canon(json.loads(line)["target"]) for name in ("dev", "test") for line in open(ROOT / "data" / f"{name}.jsonl")}


def new_task(rng, levels, held):
    for _ in range(1000):
        task = make(rng.randrange(10**6, 10**9), rng.choice(levels))
        if canon(task["target"]) not in held:
            return task
    raise RuntimeError("no new task found")


def train_reward(task, text):
    """The raw mean ink IoU: 1 for an exact picture, 0 for an answer that does not parse.

    The eval reward is 0 or 1 at level 1 (the cheap answer is exact there), which is too sparse to learn from.
    """
    got = score(task, text)
    return got["iou"], got


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen3-4B-Instruct-2507")
    ap.add_argument("--levels", type=int, nargs="+", default=[1])
    ap.add_argument("--steps", type=int, default=80)
    ap.add_argument("--tasks", type=int, default=4, help="tasks per step")
    ap.add_argument("--group", type=int, default=6, help="sampled answers per task")
    ap.add_argument("--chunk", type=int, default=4, help="sequences per backward pass")
    ap.add_argument("--gen-batch", type=int, default=24, help="sequences per generate call")
    ap.add_argument("--lr", type=float, default=5e-5)
    ap.add_argument("--temperature", type=float, default=1.0, help="above 1 gives more different answers per group")
    ap.add_argument("--rank", type=int, default=16)
    ap.add_argument("--max-new-tokens", type=int, default=96)
    ap.add_argument("--eval-every", type=int, default=20)
    ap.add_argument("--eval-limit", type=int, default=20, help="dev tasks per level")
    ap.add_argument("--labels", action="store_true", help="write the picture with row labels and spaces")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default="grpo")
    args = ap.parse_args()

    import torch
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

    torch.manual_seed(args.seed)
    rng = random.Random(args.seed)
    out_dir = ROOT / "runs" / args.out
    out_dir.mkdir(parents=True, exist_ok=True)
    log = open(out_dir / "log.jsonl", "a")

    tok = AutoTokenizer.from_pretrained(args.model)
    tok.padding_side = "left"
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16)
    model = AutoModelForCausalLM.from_pretrained(args.model, quantization_config=quant, device_map="auto")
    model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
    model = get_peft_model(
        model,
        LoraConfig(r=args.rank, lora_alpha=2 * args.rank, lora_dropout=0.0, target_modules=["q_proj", "k_proj", "v_proj", "o_proj"], task_type="CAUSAL_LM"),
    )
    params = [p for p in model.parameters() if p.requires_grad]
    print(f"trainable parameters: {sum(p.numel() for p in params):,}", flush=True)
    opt = torch.optim.AdamW(params, lr=args.lr, weight_decay=0.0)
    scaler = torch.amp.GradScaler("cuda")
    eos = model.generation_config.eos_token_id
    eos = torch.tensor(eos if isinstance(eos, list) else [eos], device=model.device)
    lm = model.base_model.model  # the causal LM with the LoRA layers in place

    def generate(prompts, n):
        """n = 0: one greedy answer per prompt. n > 0: n sampled answers per prompt, from the plain distribution."""
        texts = [tok.apply_chat_template([{"role": "user", "content": p + "\n\n" + DIRECT}], tokenize=False, add_generation_prompt=True) for p in prompts]
        batch = tok(texts, return_tensors="pt", padding=True).to(model.device)
        how = dict(do_sample=True, temperature=args.temperature, top_p=1.0, top_k=0, num_return_sequences=n) if n else dict(do_sample=False)
        model.eval()
        start = batch["input_ids"].shape[1]
        per = max(1, args.gen_batch // max(n, 1))  # prompts per generate call, to bound the memory
        parts = []
        with torch.no_grad(), torch.autocast("cuda", dtype=torch.float16):
            for i in range(0, len(prompts), per):
                part = {k: v[i : i + per] for k, v in batch.items()}
                parts.append(model.generate(**part, max_new_tokens=args.max_new_tokens, pad_token_id=tok.pad_token_id, **how)[:, start:])
        width = max(p.shape[1] for p in parts)
        new = torch.cat([torch.nn.functional.pad(p, (0, width - p.shape[1]), value=tok.pad_token_id) for p in parts])
        ids = torch.cat([batch["input_ids"].repeat_interleave(max(n, 1), 0), new], 1)
        torch.cuda.empty_cache()
        is_eos = torch.isin(new, eos)
        keep = (is_eos.cumsum(1) - is_eos.long()) == 0  # up to and with the first end token
        attn = torch.cat([batch["attention_mask"].repeat_interleave(max(n, 1), 0), keep.long()], 1)
        texts = [tok.decode(row[k], skip_special_tokens=True) for row, k in zip(new, keep)]
        return ids, attn, keep, start, texts

    def evaluate(tag):
        tasks, per = [], {}
        for t in map(json.loads, open(ROOT / "data" / "dev.jsonl")):
            if t["level"] in args.levels and per.get(t["level"], 0) < args.eval_limit:
                per[t["level"]] = per.get(t["level"], 0) + 1
                tasks.append(t)
        got = []
        for i in range(0, len(tasks), 10):
            chunk = tasks[i : i + 10]
            got += [score(t, text) | {"level": t["level"], "text": text} for t, text in zip(chunk, generate([prompt(t, args.labels) for t in chunk], 0)[4])]
        row = {"eval": tag}
        for level in sorted(per):
            g = [x for x in got if x["level"] == level]
            row[f"L{level}"] = {"tasks": len(g), "exact": sum(x["exact"] for x in g), "valid": sum(x["valid"] for x in g), "iou": round(sum(x["iou"] for x in g) / len(g), 3)}
        row["sample"] = got[0]["text"][-120:]
        print("EVAL", json.dumps(row), flush=True)
        log.write(json.dumps(row) + "\n")
        log.flush()
        return row

    held = held_out()
    evals = [evaluate("step 0")]
    for step in range(1, args.steps + 1):
        t0 = time.time()
        tasks = [new_task(rng, args.levels, held) for _ in range(args.tasks)]
        ids, attn, keep, start, texts = generate([prompt(t, args.labels) for t in tasks], args.group)
        scored = [train_reward(tasks[i // args.group], text) for i, text in enumerate(texts)]
        r = torch.tensor([s[0] for s in scored], device=model.device).view(args.tasks, args.group)
        adv = ((r - r.mean(1, keepdim=True)) / (r.std(1, keepdim=True) + 1e-4)).view(-1)
        adv[(r.std(1, keepdim=True) < 1e-6).expand_as(r).reshape(-1)] = 0.0  # a group with equal rewards teaches nothing

        if adv.abs().sum() > 0:
            model.train()
            n_tokens = keep.sum()
            for i in range(0, len(ids), args.chunk):
                sl = slice(i, i + args.chunk)
                if adv[sl].abs().sum() == 0:
                    continue
                with torch.autocast("cuda", dtype=torch.float16):
                    hidden = lm.model(input_ids=ids[sl], attention_mask=attn[sl]).last_hidden_state
                    logits = lm.lm_head(hidden[:, start - 1 : -1])
                # the same distribution that was sampled
                logp = torch.log_softmax(logits.float() / args.temperature, -1).gather(-1, ids[sl, start:].unsqueeze(-1)).squeeze(-1)
                loss = -(adv[sl].unsqueeze(1) * logp * keep[sl]).sum() / n_tokens
                scaler.scale(loss).backward()
            scaler.unscale_(opt)
            torch.nn.utils.clip_grad_norm_(params, 1.0)
            scaler.step(opt)
            scaler.update()
            opt.zero_grad(set_to_none=True)

        row = {
            "step": step,
            "reward": round(r.mean().item(), 3),
            "best": round(r.max().item(), 3),
            "exact": sum(s[1]["exact"] for s in scored),
            "valid": sum(s[1]["valid"] for s in scored),
            "of": len(scored),
            "distinct": round(sum(len(set(texts[i : i + args.group])) for i in range(0, len(texts), args.group)) / args.tasks, 1),
            "seconds": round(time.time() - t0),
        }
        print(json.dumps(row), flush=True)
        log.write(json.dumps(row) + "\n")
        log.flush()
        if step % args.eval_every == 0 or step == args.steps:
            evals.append(evaluate(f"step {step}"))
            model.save_pretrained(out_dir / "adapter")

    print(f"\nmodel: {args.model}, 4-bit, LoRA rank {args.rank}, lr {args.lr}, {args.tasks} tasks x {args.group} answers per step, levels {args.levels}, labels: {args.labels}, temperature {args.temperature}\n")
    print("| eval | " + " | ".join(f"L{lv} exact | L{lv} mean IoU" for lv in sorted(args.levels)) + " |")
    print("|---|" + "---|---|" * len(args.levels))
    for e in evals:
        print(f"| {e['eval']} | " + " | ".join(f"{e[f'L{lv}']['exact']} of {e[f'L{lv}']['tasks']} | {e[f'L{lv}']['iou']:.2f}" for lv in sorted(args.levels)) + " |")


if __name__ == "__main__":
    main()
