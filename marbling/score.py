"""Verifier: parse the answer, replay it, compare the picture with the target."""

import json
import math
import re

from .sim import BLANK, render

TAIL = 20_000  # a valid answer is short; scanning long junk text is quadratic


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def parse(text, task):
    """Return the ops from the JSON list at the end of the text. Raise ValueError if not valid."""
    n = task["n"]
    ops = _last_op_list(text)
    if len(ops) > task["max_ops"]:
        raise ValueError("too many ops")
    for op in ops:
        if set(op) == {"drop", "r", "ink"}:
            c = op["drop"]
            if not (isinstance(c, list) and len(c) == 2 and all(_is_int(v) and -n <= v <= 2 * n for v in c)):
                raise ValueError("bad drop centre")
            if not _is_int(op["r"]) or op["r"] not in task["sizes"]:
                raise ValueError("bad drop size")
            if not isinstance(op["ink"], str) or len(op["ink"]) != 1 or op["ink"] not in task["inks"]:
                raise ValueError("bad ink")
        elif set(op) == {"comb", "at", "shift"}:
            if op["comb"] not in ("v", "h"):
                raise ValueError("bad comb axis")
            if not _is_int(op["at"]) or not -n <= op["at"] <= 2 * n:
                raise ValueError("bad comb line")
            if not _is_int(op["shift"]) or op["shift"] not in task["shifts"]:
                raise ValueError("bad comb shift")
        else:
            raise ValueError("unknown op")
    return ops


def _no_duplicates(pairs):
    keys = [k for k, _ in pairs]
    if len(keys) != len(set(keys)):
        raise ValueError("duplicate key")
    return dict(pairs)


def _last_op_list(text):
    """The answer must END with the list (a closing code fence after it is allowed). Earlier lists do not count."""
    if not isinstance(text, str):
        raise ValueError("answer is not text")
    text = text[-TAIL:].rstrip()
    if text.endswith("```"):
        text = text[:-3].rstrip()
    decoder = json.JSONDecoder(object_pairs_hook=_no_duplicates)
    for m in reversed(list(re.finditer(r"\[\s*\{", text))):
        try:
            data, end = decoder.raw_decode(text, m.start())
        except (ValueError, RecursionError):
            continue
        if end == len(text) and isinstance(data, list) and data and all(isinstance(d, dict) for d in data):
            return data
    raise ValueError("no JSON list of ops at the end of the answer")


def ink_iou(got, target):
    """Mean IoU over the inks that are in either picture. An empty tray scores 0."""
    a, b = "".join(got), "".join(target)
    inks = (set(a) | set(b)) - {BLANK}
    if not inks:
        return 1.0
    total = 0.0
    for ink in sorted(inks):
        both = sum(p == ink and q == ink for p, q in zip(a, b))
        either = sum(p == ink or q == ink for p, q in zip(a, b))
        total += both / either
    return total / len(inks)


def blobs(task):
    """The cheap answer: one drop per ink, at the mean ink pixel, with the size from the ink area."""
    cells = {}
    for y, row in enumerate(task["target"]):
        for x, ink in enumerate(row):
            if ink != BLANK:
                cells.setdefault(ink, []).append((x, y))
    ops = []
    for ink, pts in sorted(cells.items()):
        r = math.sqrt(len(pts) / math.pi) - 0.5
        centre = [round(sum(p[i] for p in pts) / len(pts)) for i in (0, 1)]
        ops.append({"drop": centre, "r": min(task["sizes"], key=lambda size: abs(size - r)), "ink": ink})
    return ops


def baseline(task):
    """Ink IoU of the cheap answer. The reward counts only what is above it."""
    return ink_iou(render(task["n"], blobs(task)), task["target"])


def score(task, text):
    """reward in [0, 1]: 1 for the exact picture, 0 for an answer no better than round blobs.

    exact: every pixel is right. iou: mean ink IoU before the rescale.
    """
    try:
        ops = parse(text, task)
    except ValueError as e:
        return {"reward": 0.0, "exact": False, "iou": 0.0, "valid": False, "error": str(e)}
    got = render(task["n"], ops)
    exact = got == task["target"]
    iou = ink_iou(got, task["target"])
    base = baseline(task)
    reward = float(exact) if exact or base >= 1 else max(0.0, (iou - base) / (1 - base))
    return {"reward": reward, "exact": exact, "iou": iou, "valid": True, "error": None}
