import math

import pytest

from saltus.estimate import FLOOR, LEARNING, NORMS, PACE, history, overall


def person(z, growth, n, drills=NORMS, tests=0, right=26, challenges=False):
    rs = [dict(drill=d, mode="practice", ts=i + 1.0, level=NORMS[d][0] + NORMS[d][1] * z + growth * LEARNING * (1 - math.exp(-max(0, i - 1) / PACE)),
               score=None, key="", detail={}, seed=None) for d in drills for i in range(n)]
    rs += [dict(drill="iq", mode="iq", ts=100.0 + t, level=None, score=1, key="iq-1", seed=None, detail={"right": "1" * right + "0" * (35 - right)}) for t in range(tests)]
    if challenges:
        from saltus.challenges import CHALLENGES
        rs += [dict(drill="", mode="challenge", ts=90.0, level=None, score=s, key=c.id, seed=None, detail={}) for c in CHALLENGES for s in (15, 15, 15)]
    return rs


def test_nothing_means_average_and_wide():
    e = overall([])
    assert (e["mean"], e["sd"], e["pieces"]) == (100, 15, 0)
    assert overall(person(1, 1, 1))["pieces"] == 0               # one run of something only finds your level


def test_more_data_narrows_it_but_never_to_nothing():
    sds = [overall(r)["sd"] for r in ([], person(0, 1, 2, ["logic"]), person(0, 1, 3), person(0, 1, 10, tests=1), person(0, 1, 60, tests=5, challenges=True))]
    assert sds == sorted(sds, reverse=True) and sds[0] - sds[-1] > 5
    assert FLOOR - 1 < sds[-1] < FLOOR + 1


def test_practice_alone_never_raises_it():
    for n in (2, 10, 40, 200):
        assert overall(person(0, 1, n))["mean"] == pytest.approx(100, abs=1.5)
    assert overall(person(0, 1.8, 40))["mean"] > 103            # growing faster than people usually do
    assert overall(person(0, 0, 40))["mean"] < 97


def test_better_scores_mean_a_higher_guess_and_reasoning_counts_most():
    assert overall(person(1, 1, 10))["mean"] > 107 > overall(person(0, 1, 10))["mean"] > overall(person(-1, 1, 10))["mean"]
    hi = lambda d: overall(person(1.5, 1, 10, [d]))["mean"]      # noqa: E731
    assert hi("logic") > hi("ufov") > hi("stop") > 100
    assert overall(person(0, 1, 0, tests=1, right=33))["mean"] > hi("logic")


def test_retaking_the_test_is_not_rewarded():
    one, two = (overall(person(0, 1, 0, tests=n, right=28)) for n in (1, 2))
    assert two["mean"] < one["mean"] + .5 and two["sd"] < one["sd"]


def test_runs_from_before_a_drill_changed_are_left_out():
    rs = person(2, 1, 6, ["ufov"])
    assert overall(rs, {"ufov": 99.0})["pieces"] == 0


def test_history_ends_where_the_estimate_is():
    rs = person(1, 1, 30, tests=1)
    h = history(rs)
    e = overall(rs)
    assert 5 < len(h) <= 24 and h[-1][1:] == (e["mean"], e["sd"]) and h[0][2] > h[-1][2]
