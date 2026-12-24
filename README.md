# Inverse marbling

A puzzle for AI models. Ink is dropped on water and pulled with a comb. The computer sees only the finished picture, and must say which steps made it.

![The puzzle](docs/0-puzzle.svg)

## How the puzzle is made

![An ink drop pushes the old ink away](docs/1-drop.svg)

![A comb pulls the ink](docs/2-comb.svg)

![Step by step, a picture grows](docs/3-steps.svg)

## How the computer answers, and how we check

![How we check the answer](docs/4-check.svg)

## Why it is hard

![Why it gets hard](docs/5-hard.svg)

![Almost right is not right](docs/6-almost.svg)

## What happened when AI models tried it

![Five levels](docs/7-levels.svg)

![Puzzles solved by level, for two AI models](docs/results.svg)

![A small AI model learns the puzzle by practice](docs/rl.svg)

## For engineers

No dependencies. Python 3.10 or later.

```python
from marbling import make, prompt, score

task = make(seed=0, level=3)
text = prompt(task)
result = score(task, model_output)  # reward, exact, iou, valid, error
```

Settings, limits, the review of the checker, the training run, and all commands: [docs/details.md](docs/details.md).

The drop and comb formulas follow Aubrey Jaffer, [Mathematical Marbling](https://people.csail.mit.edu/jaffer/Marbling/). The code is new.
