import json

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from saltus import qt_ui_kit as kit
from saltus import training as tr
from saltus.friends import Friends
from saltus.gui.app import Window, load_theme
from saltus.rest import BREATHS, EXERCISES, Counter, moment
from saltus.store import Store


@pytest.mark.parametrize("x", EXERCISES, ids=lambda x: x.id)
def test_every_length_runs_start_to_finish(x):
    for m in x.minutes:
        total, steps, t = m * 60, [], 0.0
        while t < total:
            q = moment(x, t, total)
            assert q.fill is None or -1e-6 <= q.fill <= 1 + 1e-6
            steps.append(q.step)
            t += .25
        assert steps == sorted(steps)                     # never jumps back, so no stray chimes
        if x.steps:
            assert set(steps) == set(range(len(x.steps)))


def test_breathing_is_smooth_and_timed():
    x = EXERCISES[0]
    for k, (_, steps) in BREATHS.items():
        cyc = sum(s[1] for s in steps)
        last = 0.0
        for i in range(int(cyc * 3 * 60)):
            f = moment(x, i / 60, 600, k).fill
            assert abs(f - last) < .02
            last = f
        assert moment(x, steps[0][1] - .01, 600, k).fill > .99


def test_counter():
    c = Counter()
    for _ in range(9):
        c.breath()
    assert c.tenth() and c.n == 0
    c.breath()
    assert not c.tenth() and "all right" in c.word
    for _ in range(10):
        c.breath()
    assert c.n == 0


def test_private_unless_shared(tmp_path):
    share = tmp_path / "share"
    s, o = Store(tmp_path / "a.db"), Store(tmp_path / "b.db")
    for st, n in ((s, "mrtw"), (o, "apple")):
        st.set("player_name", n); st.set("friends_folder", str(share)); st.set("device_name", n)
    s.add_run(drill="open", mode="rest", seconds=600)
    s.add_run(drill="mot", mode="practice", level=3, seconds=90)
    f = Friends(s)
    f.publish()
    file = share / "mrtw.mrtw.json"
    assert "rest" not in file.read_text() and len(json.loads(file.read_text())["runs"]) == 1
    s.set("share_rest", True); f.publish()
    other = Friends(o)
    other.refresh()
    assert [(r["name"], r["score"]) for r in other.board("rest")] == [("mrtw", 10.0)]
    s.set("share_rest", False); f.publish()              # and taking it back takes it back
    other.refresh()
    assert other.board("rest") == []
    assert tr.drill_stats(s, ["mot"])["mot"]["n"] == 1


def test_sitting_in_the_app(tmp_path):
    app = QApplication.instance() or QApplication([])
    s = Store(tmp_path / "s.db")
    for k in ("fullscreen", "sound", "animations"):
        s.set(k, False)
    kit.install(app, load_theme(s).kit_style)
    w = Window(s)
    w.show()
    w.open_page("Rest")
    from saltus.gui.parts import Button
    for x in EXERCISES:
        import time
        t0 = time.perf_counter()
        w.sitter.clock = lambda: (time.perf_counter() - t0) * 900
        QTest.mouseClick(w.page.findChild(Button, "rest-" + x.id), Qt.LeftButton)
        assert w.outer.currentWidget() is w.sitter and w.sitter.state == "card"
        QTest.keyClick(w.sitter, Qt.Key_Space)
        for _ in range(400):
            QTest.keyClick(w.sitter, Qt.Key_Return)
            QTest.qWait(10)
            if w.sitter.state != "sit":
                break
        if w.sitter.state == "done":
            QTest.keyClick(w.sitter, Qt.Key_Space)
        assert w.outer.currentWidget() is w.home, x.id
    rs = s.runs()
    assert {r["mode"] for r in rs} == {"rest"} and {r["drill"] for r in rs} == {x.id for x in EXERCISES}
    n = len(rs)
    w.sitter.clock = lambda: 5.0
    w.cool_down()
    assert w.sitter.state == "sit" and w.sitter.total == 60
    QTest.keyClick(w.sitter, Qt.Key_Escape)              # changed your mind: nothing recorded
    assert len(s.runs()) == n and w.outer.currentWidget() is w.home
    w.close()
