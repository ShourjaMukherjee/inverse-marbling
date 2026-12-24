# Greedy repair of the wrong Opus answers

`python3 scripts/repair.py data/dev.jsonl results/opus-probe/*.json`, 2026-12-24. `iou` is the mean ink IoU before the rescale. The search takes the best single edit at each step, at most 4 steps, so it can miss a repair that needs two edits together.

| task | iou before | edits | iou after | exact after |
|---|---|---|---|---|
| L4-2 | 0.82 | drop, comb, drop, comb | 0.91 | no |
| L4-3 | 0.97 | swap | 0.97 | no |
| L5-0 | 0.69 | comb, drop, add comb, drop | 0.86 | no |
| L5-1 | 0.82 | add comb, comb, drop, comb | 0.93 | no |
| L5-2 | 0.73 | drop, drop, add comb, comb | 0.91 | no |
| L5-3 | 0.67 | comb, drop, add comb, comb | 0.80 | no |
