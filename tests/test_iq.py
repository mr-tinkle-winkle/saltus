import random

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QApplication

from saltus import iq
from saltus.drills import DRILLS
from saltus.drills.base import Ctx
from saltus.friends import Friends
from saltus.store import Store


def test_puzzles_have_one_answer_and_options_give_nothing_away():
    typical = n = 0
    for seed in range(40):
        paper = iq.paper(seed)
        assert [p["hard"] for p in paper] == sorted(p["hard"] for p in paper) and len(paper) == 35
        for spec, p in zip(iq.FORM, paper):
            o, a = p["options"], p["options"][p["right"]]
            assert len(o) == 6 and all(x != y for i, x in enumerate(o) for y in o[:i])
            assert a == p["grid"][2][2]
            for ch in spec:
                assert iq._readings(ch, [[c[ch] for c in row] for row in p["grid"]]) == {a[ch]}, (seed, spec, ch)
            votes = [sum(y[c] == x[c] for y in o for c in x) for x in o]
            typical += (votes[p["right"]] == max(votes)) / votes.count(max(votes))
            n += 1
    assert typical / n == pytest.approx(1 / 6, abs=.02)


def test_the_estimate_is_sane():
    r = random.Random(4)
    for q, near in ((85, 4), (100, 3), (115, 4), (130, 8)):
        got = [iq.estimate([r.random() < iq.chance(q, iq.hard(s)) for s in iq.FORM]) for _ in range(300)]
        assert sum(g["raw"] for g in got) / 300 == pytest.approx(q, abs=near)
    assert iq.estimate([False] * 35)["iq"] == 85 and iq.estimate([True] * 35)["iq"] >= 135
    worse = [iq.estimate([i < k for i in range(35)])["raw"] for k in range(36)]
    assert worse == sorted(worse)


@pytest.fixture
def test():
    QApplication.instance() or QApplication([])
    d = DRILLS["iq"](Ctx(level=0, seconds=1500, adaptive=False, seed="x"))
    d.size = (1280, 800)
    d.begin(0.0)
    return d


def test_moving_around_changing_answers_and_finishing(test):
    d = test
    d.tick(2.0)
    d.press(Qt.Key_3)
    d.tick(2.1)
    assert d.i == 0 and d.given[0] == 2
    d.tick(2.5)
    assert d.i == 1
    w = d._where()
    d.mouse_press(*[getattr(w["nav"][0].center(), a)() for a in "xy"])
    d.mouse_press(*[getattr(w["opts"][d.paper[0]["right"]].center(), a)() for a in "xy"])
    assert d.i == 0 and d.given[0] == d.paper[0]["right"]
    d.tick(3.0)
    im = QImage(1280, 800, QImage.Format_ARGB32)
    for i in range(35):
        d._to(i)
        p = QPainter(im); d.paint(p, 1280, 800); p.end()
    d.press(Qt.Key_Return)
    assert not d.done
    d.press(Qt.Key_Left)                         # changed my mind
    d.press(Qt.Key_Return)
    assert not d.done
    d.press(Qt.Key_Return)
    assert d.done and d.result()["correct"] == 1 and d.result()["detail"]["answered"] == 1


def test_time_runs_out(test):
    test.tick(1499.0)
    assert not test.done
    test.tick(1500.1)
    assert test.done and test.result()["correct"] == 0


def test_friends_only_see_it_if_you_say_so(tmp_path):
    s = Store(str(tmp_path / "a.db"))
    f = Friends(s)
    s.set("friends_folder", str(tmp_path / "f")); (tmp_path / "f").mkdir(); s.set("player_name", "me")
    s.add_run(drill="iq", mode="iq", key=iq.KEY, score=110, trials=35, correct=20, seconds=900)
    read = lambda: "".join(p.read_text() for p in (tmp_path / "f").rglob("*") if p.is_file())   # noqa: E731
    f.publish()
    assert '"iq"' not in read()
    s.set("share_iq", True); f.publish()
    assert '"iq"' in read()


def test_the_curve_holds_what_it_says():
    """Simulate people whose full IQ only partly agrees with matrix tests, taking a paper whose difficulties are a bit off."""
    r = random.Random(8)
    one = two = big = said = 0
    n = 3000
    for _ in range(n):
        whole = r.gauss(100, 15)
        puzzles = 100 + iq.WHOLE * (whole - 100) + r.gauss(0, 15 * (1 - iq.WHOLE ** 2) ** .5)
        slip = r.gauss(0, iq.JUDGED)
        e = iq.estimate([r.random() < iq.chance(puzzles + slip, iq.hard(s)) for s in iq.FORM])
        (a, b), (c, d) = iq.spread(e["mean"], e["sd"]), iq.spread(e["mean"], e["sd"], 2)
        one += a <= whole <= b
        two += c <= whole <= d
        big += whole >= 120
        said += iq.over(e["mean"], e["sd"], 120)
    assert one / n == pytest.approx(.68, abs=.04) and two / n == pytest.approx(.95, abs=.02)
    assert said / n == pytest.approx(big / n, abs=.02)
