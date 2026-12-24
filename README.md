# Inverse marbling

An RL task. The model sees a marbled picture and writes the ink drops and comb pulls that make it.

Checking an answer is cheap. Finding one is hard. One number, the count of operations, sets how hard.

![The two operations and the loop](docs/how-it-works.svg)

## Why it is hard

Each operation bends all the ink that is already there. To solve the task, the model must undo the operations from last to first.

![One task, step by step](docs/why-hard.svg)

## Strong models fail as the operations grow

![Exact answers by level for two models](docs/results.svg)

With a Python tool, Opus solved 3 of 6 tasks at levels 4 and 5 in a partial test. The task is hard for reasoning, not for a program.

## The reward does not pay for a guess

![The cheap answer gets reward 0](docs/reward.svg)

## A small model learns from the reward alone

![Dev score by training step](docs/rl.svg)

## The verifier

It replays the answer and compares pictures, so each recipe that makes the same picture is correct.

- 350 of 350 stored answers are exact.
- A second simulator, written from the task text alone, agrees on 100 of 100.
- Four independent attacks found two faults. Both are corrected and have tests. 79 tests pass.

## Use

No dependencies. Python 3.10 or later.

```python
from marbling import make, prompt, score

task = make(seed=0, level=3)
text = prompt(task)
result = score(task, model_output)  # reward, exact, iou, valid, error
```

```bash
uv run --with pytest pytest -q
python3 scripts/score_answers.py data/dev.jsonl results/opus-probe/*.json
python3 scripts/train_grpo.py --levels 1 --steps 200 --tasks 6 --group 12 --lr 3e-5 --labels
```

Settings, limits and all commands: [docs/details.md](docs/details.md).

The drop and comb formulas follow Aubrey Jaffer, [Mathematical Marbling](https://people.csail.mit.edu/jaffer/Marbling/). The code is new.
