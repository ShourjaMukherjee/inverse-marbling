"""The text that the model sees."""

RULES = """A tray of water is a grid of {n} x {n} pixels. x is the column from the left, y is the row from the top. Both start at 0, and the centre of pixel (x, y) is the point (x, y), with no half-pixel offset. The water has no walls: ink that leaves the grid is kept, and a later operation can bring it back. The tray starts with no ink. You do operations in sequence:

- Drop: {{"drop": [cx, cy], "r": r, "ink": "A"}} puts a disc of ink with centre (cx, cy) and radius R = r + 0.5. A point is in the disc when its distance from the centre is less than R. No pixel of this picture is on a disc edge. All ink that is already there moves away from the centre: a point P goes to C + (P - C) * sqrt(1 + R^2 / |P - C|^2). r is one of {sizes}. The ink is one of {inks}.
- Comb: {{"comb": "v", "at": k, "shift": z}} pulls a tine along the vertical line x = k. A point at (x, y) moves to (x, y + z * 0.5^|x - k|). {{"comb": "h", "at": k, "shift": z}} pulls along the horizontal line y = k: a point at (x, y) moves to (x + z * 0.5^|y - k|, y). z is one of {shifts}.

The picture shows the ink at the centre of each pixel after all operations ("." is no ink):

{grid}

Write the operations that make this picture. Use at most {max_ops} operations. All numbers are integers.

End your answer with one JSON list, for example:
[{{"drop": [5, 6], "r": 3, "ink": "A"}}, {{"comb": "v", "at": 8, "shift": 2}}]"""


def prompt(task, labels=False):
    """labels=True writes each row as "y=3: . . B B . ." (one token per pixel), for models that read plain rows badly."""
    rows = task["target"]
    if labels:
        rows = [f"y={y}: " + " ".join(row) for y, row in enumerate(rows)]
        rows = [f"Each row lists its pixels from x=0 to x={task['n'] - 1}, with spaces between them."] + rows
    return RULES.format(
        n=task["n"],
        sizes=", ".join(map(str, task["sizes"])),
        inks=", ".join(task["inks"]),
        shifts=", ".join(map(str, task["shifts"])),
        grid="\n".join(rows),
        max_ops=task["max_ops"],
    )
