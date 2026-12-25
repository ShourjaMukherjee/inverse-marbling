# Inverse marbling: details

Settings, limits and commands for each result in the [README](../README.md).

A single-turn RL task. The model sees a marbled picture and must write the ink drops and comb pulls that make it.

![A task, a wrong attempt and the wrong pixels](4-check.svg)

## Task

A tray is a grid of pixels with no ink. Two operations change it:

- **Drop** `{"drop": [cx, cy], "r": r, "ink": "A"}`: a disc of ink. The ink that is already there moves away from the centre.
- **Comb** `{"comb": "v", "at": k, "shift": z}`: a tine pulled along a line. The ink moves less the farther it is from the line.

The prompt gives the exact formulas and the picture as text. The answer is a JSON list of operations. `marbling.prompt(task)` gives the full text.

| Level | Grid | Drops | Combs |
|---|---|---|---|
| 1 | 12 x 12 | 1 | 0 |
| 2 | 16 x 16 | 2 | 1 |
| 3 | 20 x 20 | 3 | 2 |
| 4 | 24 x 24 | 4 | 3 |
| 5 | 24 x 24 | 5 | 4 |

![One task per level](7-levels.svg)

Each task comes from a known answer, so a solution always exists. The generator rejects a task if an operation has almost no effect or if a pixel is too near an ink edge.

## Reward

The verifier replays the answer and compares the pictures. It does not compare the operations, so each answer that gives the same picture is correct.

- `exact`: every pixel is right. This is the main number.
- `reward`: 1 for an exact picture. Otherwise `max(0, (iou - base) / (1 - base))`, where `iou` is the mean IoU over the inks and `base` is the `iou` of a cheap answer: one round drop per ink at the centre of that ink.
- An answer that does not parse gets 0 and `valid: false`.

The rescale matters. The cheap answer has a mean `iou` of 0.51 to 0.67 at levels 2 to 5 and a reward of 0. See [results/baselines.md](../results/baselines.md).

A reward below about 0.5 does not show partial solving. In an independent review, a hill-climb search from the cheap answer got a mean reward of 0.51 to 0.55 at levels 2 to 5 with 0 exact (6 dev tasks per level). Use `exact` to compare models.

## Results

60 tasks from `data/dev.jsonl` (12 per level), 2026-12-24. Each model ran as a Claude Code subagent with thinking on, about 6 tasks per call, one run per task. The models had **no code tool**: they did all the arithmetic by reasoning. The models were Claude Opus 5.6 and Claude Sonnet 5.6 (`claude-opus-5-6` and `claude-sonnet-5-6` in the run transcripts). Answers: [results/opus-probe/](../results/opus-probe/), [results/sonnet-probe/](../results/sonnet-probe/).

| Level | Operations | Tasks | Opus exact | Opus reward | Sonnet exact | Sonnet reward |
|---|---|---|---|---|---|---|
| 1 | 1 | 12 | 12 | 1.00 | 12 | 1.00 |
| 2 | 3 | 12 | 12 | 1.00 | 11 | 0.98 |
| 3 | 5 | 12 | 11 | 1.00 | 1 | 0.37 |
| 4 | 7 | 12 | 2 | 0.64 | 0 | 0.17 |
| 5 | 9 | 12 | 0 | 0.48 | 0 | 0.09 |
| all | | 60 | 37 | 0.82 | 24 | 0.52 |

Limits of this result:

- One run per task. Effort differs much between runs: Sonnet worked 20 to 90 seconds per file in the later probes and called its answers at levels 3 to 5 rough estimates.
- **A code tool changes the result.** The task measures this search done by reasoning. In an independent review, a search program of about 100 lines solved all dev tasks at levels 1 to 3, 13 of 20 at level 4 and 7 of 20 at level 5 (limit 120 s per task). In a partial test, Opus with Python solved 3 of 6 tasks at levels 4 and 5, among them one that it failed by reasoning. This is not a rate.
- No model has been evaluated on `data/test.jsonl`.

Two more checks:

- A picture with row labels (`prompt(task, labels=True)`) does not help these models: on 8 tasks at levels 4 and 5, Opus got 0 exact (2 with the plain picture) and Sonnet 0 (0). Answers: [results/labelled-probe/](../results/labelled-probe/). The difficulty is the calculation, not the reading.
- The wrong Opus answers are not near misses: a greedy search with up to 4 single edits repairs none of the 6 in the first 18 tasks. See [results/repair.md](../results/repair.md).

## A small RL run

One run on a free Colab T4, 2026-12-24, 3.2 hours, stopped by the quota at step 134 of 200. Log: [results/rl-level1/log.jsonl](../results/rl-level1/log.jsonl).

- Model: `Qwen/Qwen3-4B-Instruct-2507`, 4-bit, LoRA rank 16, learning rate 3e-5.
- Level 1 only (one drop). Each step: 6 new tasks, 12 sampled answers per task, reward = mean ink IoU, one policy-gradient update with the group mean as baseline (GRPO-style, no clipping, no KL term).
- The picture had row labels (`--labels`) and the model had to reply with the list only. With the plain picture the same model learned only a fixed guess.
- Eval: 20 level 1 dev tasks, greedy.

| Step | Dev mean ink IoU | Dev exact of 20 |
|---|---|---|
| 0 | 0.38 | 0 |
| 20 | 0.51 | 1 |
| 40 | 0.62 | 1 |
| 60 | 0.65 | 1 |
| 80 | 0.67 | 3 |
| 100 | 0.69 | 5 |
| 120 | 0.71 | 5 |
| fixed drop, ink copied from the picture | 0.41 | 0 |
| best fully fixed answer | 0.13 | 1 |

The fixed drop has one centre and one size for all 20 tasks and takes the ink letter from each picture. The best fully fixed answer also has a fixed ink (full search). The model is far above both, so it uses the picture. The untrained model at step 0 is below the fixed drop.

Limits of this result:

- **It does not show generalisation to new shapes.** Level 1 has only 108 shapes. In this run the training filter compared pictures with their ink letter, so the dev shapes were in training with other inks. The filter now compares shapes; a run with it has not been made.
- One run, one seed, 20 eval tasks, level 1 only.
- The sampled answers became almost equal (about 1.3 different answers per group of 12 at the end), which slows learning. `--temperature` is there for the next run.

```bash
pip install -U "transformers>=4.51" accelerate peft bitsandbytes
python3 scripts/train_grpo.py --levels 1 --steps 200 --tasks 6 --group 12 --lr 3e-5 --labels
```

## Run

No dependencies. Python 3.10 or later.

```bash
python3 scripts/baselines.py data/dev.jsonl
python3 scripts/score_answers.py data/dev.jsonl results/opus-probe/*.json
python3 scripts/repair.py data/dev.jsonl results/opus-probe/*.json
python3 scripts/draw.py --seed 9 --level 4 --out out
uv run --with pytest pytest -q
```

Evaluate a model behind an OpenAI-compatible endpoint:

```bash
python3 scripts/eval.py --base-url http://127.0.0.1:8000/v1 --model NAME --split data/dev.jsonl --out NAME-dev
```

In code:

```python
from marbling import make, prompt, score

task = make(seed=0, level=3)
text = prompt(task)
result = score(task, model_output)  # reward, exact, iou, valid, error
```

`data/dev.jsonl` (100 tasks) and `data/test.jsonl` (250 tasks) are frozen. `scripts/make_splits.py` makes them again from the seeds.

## Credit

The drop and comb formulas follow Aubrey Jaffer, [Mathematical Marbling](https://people.csail.mit.edu/jaffer/Marbling/). The code here is new.
