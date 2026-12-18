import pytest

from saltus.store import Store
from saltus.totals import GROUPS, SETS, cuts, totals


def run(d, ts, level, mode="practice"):
    return {"drill": d, "ts": ts * 86400.0, "level": level, "mode": mode}


def last(rs, which="all", **k):
    return totals(rs, which, **k)["points"][-1][1]


def test_sets_cover_every_drill():
    assert sorted(i for g in GROUPS.values() for i in g) == sorted(SETS["all"][1])
    assert all(len(ids) >= 2 for _, ids in SETS.values())


def test_the_first_run_only_finds_your_level():
    rs = [run("logic", 1, 5), run("logic", 2, 40)]
    assert totals(rs[:1], "all")["points"] == []
    assert last(rs) == {"Total": 100, "Reasoning": 100}
    assert totals(rs, "all")["runs"]["logic"] == 2


def test_a_new_drill_never_moves_the_total():
    rs = [run("logic", t, 20 + 2 * t) for t in range(1, 12)]
    before = last(rs)["Total"]
    assert before > 110
    assert last(rs + [run("mot", 12, 3), run("mot", 13, 4)])["Total"] == before
    assert last(rs + [run("flaws", 12, 3), run("flaws", 13, 4)])["Reasoning"] == before


def test_improving_everything_by_ten_is_ten_points():
    rs = [run(d, t, (20 if t < 3 else 30) + i) for i, d in enumerate(SETS["all"][1]) for t in (1, 2, *range(3, 30))]
    v = last(rs)
    assert all(x == pytest.approx(110, abs=.1) for x in v.values())
    assert last(rs, "debate")["Total"] == pytest.approx(110, abs=.1)


def test_gauntlet_runs_are_not_read_as_getting_worse():
    rs = [run("logic", t, 30) for t in range(1, 6)] + [run("logic", t, 24, "gauntlet") for t in range(6, 12)]
    assert last(rs)["Total"] == 100
    up = [run("logic", t, 30 + 10 * (t > 4), m) for t in range(1, 30) for m in ("practice", "gauntlet")]
    assert last(up)["Total"] == pytest.approx(110, abs=.5)


def test_groups_count_the_same_however_many_drills_they_have():
    rs = [run(d, t, 20 + 10 * (t > 2) * (d in GROUPS["Vision"])) for d in GROUPS["Vision"] + GROUPS["Reasoning"] for t in range(1, 30)]
    assert last(rs)["Total"] == pytest.approx(105, abs=.1)


def test_a_changed_drill_starts_fresh_without_a_jump(tmp_path):
    rs = [run("ufov", t, 30) for t in range(1, 6)] + [run("ufov", t, 45) for t in range(6, 9)]
    assert last(rs)["Total"] > 105 and last(rs, cuts={"ufov": 5.5 * 86400})["Total"] == 100
    s = Store(str(tmp_path / "a.db"))
    c = cuts(s)
    assert c["mot"] == 0 and c["ufov"] > 0 and cuts(s) == c


def test_long_histories_become_one_point_a_day():
    rs = [run("logic", t / 4, 20 + t / 10) for t in range(400)]
    p = totals(rs, "all")["points"]
    assert 98 <= len(p) <= 102 and p[-1][1] == totals(rs, "all")["points"][-1][1]
