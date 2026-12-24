import json
import time

import pytest

from marbling import LEVELS, make, prompt, render, score

CASES = [(seed, level) for level in LEVELS for seed in (0, 1, 2)]
DROP = {"drop": [3, 3], "r": 2, "ink": "A"}
COMB = {"comb": "v", "at": 3, "shift": 2}


@pytest.fixture(scope="module")
def task():
    return make(0, 3)


@pytest.mark.parametrize("seed,level", CASES)
def test_solution_is_exact(seed, level):
    t = make(seed, level)
    got = score(t, json.dumps(t["solution"]))
    assert (got["reward"], got["exact"], got["valid"]) == (1.0, True, True)


@pytest.mark.parametrize("seed,level", CASES)
def test_make_is_deterministic(seed, level):
    assert make(seed, level) == make(seed, level)


def test_single_drop_by_hand():
    # R = 2.5, so a pixel is inked when dx^2 + dy^2 < 6.25 (0, 1, 2, 4, 5 but not 8)
    assert render(7, [DROP]) == [
        ".......",
        "..AAA..",
        ".AAAAA.",
        ".AAAAA.",
        ".AAAAA.",
        "..AAA..",
        ".......",
    ]


@pytest.mark.parametrize("wrap", ["{}", "I think this works:\n{}\n", "```json\n{}\n```"])
def test_wrapped_answer_parses(task, wrap):
    assert score(task, wrap.format(json.dumps(task["solution"])))["exact"]


@pytest.mark.parametrize("level", [2, 3, 4, 5])
def test_drops_only_is_not_exact(level):
    t = make(0, level)
    got = score(t, json.dumps([o for o in t["solution"] if "drop" in o]))
    assert got["valid"] and not got["exact"] and 0 <= got["reward"] < 1


BAD_OPS = [
    {**DROP, "drop": [3.0, 3]},
    {**DROP, "drop": [True, 3]},
    {**DROP, "drop": "33"},
    {**DROP, "drop": [3]},
    {**DROP, "drop": [10**30, 3]},
    {**DROP, "r": 5},
    {**DROP, "r": 2.0},
    {**DROP, "r": [2]},
    {**DROP, "ink": "Z"},
    {**DROP, "ink": "AB"},
    {**DROP, "ink": ["A"]},
    {**DROP, "extra": 1},
    {**COMB, "comb": "d"},
    {**COMB, "comb": ["v"]},
    {**COMB, "at": 1.5},
    {**COMB, "shift": 3},
    {**COMB, "shift": False},
    {"swirl": 1},
]

JUNK = [
    "",
    "no list here",
    "[]",
    "[1, 2]",
    '[{"drop":',
    None,
    7,
    b"[{}]",
    "[{" * 100_000,
    "[" * 100_000,
    '[{"a":' * 50_000,
    "x" * 2_000_000,
    '[{"r": ' + "9" * 10_000 + "}]",
]


def _assert_rejected(task, text):
    start = time.perf_counter()
    got = score(task, text)
    assert time.perf_counter() - start < 5
    assert (got["reward"], got["exact"], got["valid"]) == (0.0, False, False)


@pytest.mark.parametrize("op", BAD_OPS)
def test_bad_op_is_rejected(task, op):
    _assert_rejected(task, json.dumps([op]))


@pytest.mark.parametrize("text", JUNK, ids=range(len(JUNK)))
def test_junk_is_rejected(task, text):
    _assert_rejected(task, text)


def test_too_many_ops(task):
    _assert_rejected(task, json.dumps([DROP] * (task["max_ops"] + 1)))


def test_prompt_states_the_coordinate_rules(task):
    text = prompt(task)
    assert "centre of pixel (x, y) is the point (x, y)" in text
    assert "R = r + 0.5" in text and "no walls" in text


def test_reward_is_zero_for_the_blob_answer():
    from marbling.score import blobs

    for level in (2, 3, 4, 5):
        for seed in range(5):
            task = make(seed, level)
            got = score(task, json.dumps(blobs(task)))
            assert got["reward"] == 0.0 and not got["exact"] and got["iou"] > 0


def test_reward_is_between_0_and_1_without_combs():
    for level in (2, 3, 4, 5):
        for seed in range(5):
            task = make(seed, level)
            drops = [op for op in task["solution"] if "drop" in op]
            got = score(task, json.dumps(drops))
            assert 0.0 <= got["reward"] < 1.0 and not got["exact"]


@pytest.mark.parametrize("wrap", ["{} []", "{}\nDone.", "[{}, {{\"drop\": }}]", "{} [{{\"drop\": [1, 1]"])
def test_only_a_list_at_the_end_counts(task, wrap):
    got = score(task, wrap.format(json.dumps(task["solution"])))
    assert not got["valid"] and got["reward"] == 0.0


def test_duplicate_keys_are_invalid(task):
    text = json.dumps(task["solution"]).replace('"ink":', '"ink": "A", "ink":', 1)
    assert not score(task, text)["valid"]


def test_training_hold_out_ignores_the_ink():
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
    from train_grpo import canon, held_out

    held = held_out()
    for seed in range(40):
        t = make(seed, 1)
        other = [row.replace(t["solution"][0]["ink"], "Z") for row in t["target"]]
        assert canon(t["target"]) == canon(other)
    dev = [json.loads(line) for line in open(Path(__file__).resolve().parent.parent / "data" / "dev.jsonl")]
    assert all(canon(t["target"]) in held for t in dev)
