"""The window, driven with real events."""
import datetime as dt
import json
import random
import time
from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel, QWidget

from saltus import challenges as ch
from saltus import iq
from saltus import qt_ui_kit as kit
from saltus.drills import CHECK, TRAINING
from saltus.gui import skin as sk
from saltus.gui.app import PAGES, Window, load_theme
from saltus.gui.chart import Bell
from saltus.gui.parts import Button
from saltus.gui.stage import IQ, Check, Fixed, Practice
from saltus.store import Store


@pytest.fixture
def win(tmp_path):
    app = QApplication.instance() or QApplication([])
    s = Store(tmp_path / "s.db")
    s.set("fullscreen", False)
    s.set("sound", False)
    s.set("animations", False)
    kit.install(app, load_theme(s).kit_style)
    w = Window(s)
    w.show()
    QTest.qWait(50)
    yield w
    w.close()


class Clock:
    """Runs fast, so a session takes a moment."""
    def __init__(self, speed):
        self.t0, self.speed = time.perf_counter(), speed

    def __call__(self):
        return (time.perf_counter() - self.t0) * self.speed


def mash(w, until, limit=60):
    """Press and click at random until the stage reaches a state."""
    r, end = random.Random(0), time.time() + limit
    st = w.stage
    while st.state != until and time.time() < end:
        if st.state == "card":
            QTest.keyClick(st, Qt.Key_Space)
        QTest.keyClick(st, r.choice((Qt.Key_Left, Qt.Key_Right, Qt.Key_1, Qt.Key_2, Qt.Key_Space, Qt.Key_Return, Qt.Key_D, Qt.Key_B, Qt.Key_X, Qt.Key_H)))
        QTest.mouseClick(st.canvas, Qt.LeftButton, pos=QPoint(r.randrange(st.width()), r.randrange(st.height())))
        QTest.qWait(1)
    assert st.state == until, (st.state, st.leg and st.leg.drill, st.drill and st.drill.phase)


def test_pages_open_empty_and_full(win):
    for n, _ in PAGES:
        win.open_page(n)
        QTest.qWait(5)
    for d in TRAINING:
        for i in range(7):
            win.store.add_run(drill=d.id, mode="practice", level=20 + i, value=d.value(20 + i), trials=20, correct=16, seconds=90, hz=60)
    for c in ch.CHALLENGES:
        win.store.add_run(drill="", mode="challenge", key=c.id, score=10, seconds=60, hz=60)
    for n, _ in PAGES:
        win.open_page(n)
    win.open_page("Progress")
    for i in range(win.page.what.count()):
        win.page.what.setCurrentIndex(i)
        win.page.grab()
    win.page.as_table.click()
    win.open_page("Friends")
    for i in range(win.page.what.count()):
        win.page.what.setCurrentIndex(i)
    for name in ("plain", "golgi"):
        win.set_theme(name, 1)
        QTest.qWait(20)
        assert sk.current().id == name and sk.current().v == 1


@pytest.mark.parametrize("theme", ["plain", "golgi"])
def test_go_with_real_clicks(win, theme):
    win.set_theme(theme)
    QTest.qWait(20)
    win.open_page("Train")
    win.stage.clock = Clock(25)
    if theme == "plain":
        QTest.mouseClick(next(b for b in win.page.findChildren(QWidget, "go") if b.isVisible()), Qt.LeftButton)
        picked = win.page.next[0]
    else:
        press(win.home, "go")
        picked = win.home.next[0]
    assert win.outer.currentWidget() is win.stage
    mash(win, "summary")
    rs = win.store.runs()
    assert len(rs) == 1 and rs[0]["drill"] == picked and rs[0]["mode"] == "practice"
    assert win.store.level(picked, -1) >= 0
    QTest.qWait(40)
    QTest.keyClick(win.stage, Qt.Key_Escape)
    assert win.outer.currentWidget() is win.home


def press(shell, hot):
    h = next(x for x in shell.items() if x.id == hot)
    QTest.mouseClick(shell, Qt.LeftButton, pos=shell.to_px(h.r).center())


def test_adaptive_gauntlet_switches_and_logs_separately(win):
    win.stage.clock = Clock(40)
    win.run(lambda: Practice(win.store, 300, mixed=True, rng=random.Random(3)))
    mash(win, "summary", 90)
    rs = win.store.runs()
    assert len(rs) >= 4 and {r["mode"] for r in rs} == {"gauntlet"}
    assert all(a["drill"] != b["drill"] for a, b in zip(rs, rs[1:]))


def test_gauntlet_pr_and_daily(win):
    win.stage.clock = Clock(40)
    for _ in range(2):
        win.run(lambda: Fixed(win.store, ch.GAUNTLET))
        mash(win, "summary", 90)
        win.stage.leave()
    rs = win.store.runs(modes=("challenge",))
    assert len(rs) == 2 and rs[0]["score"] is not None and win.store.best(ch.GAUNTLET.id)["score"] == max(r["score"] for r in rs)
    key = dt.date.today().isoformat()
    win.run(lambda: Fixed(win.store, ch.daily(), "daily", key))
    mash(win, "summary", 90)
    assert win.stage.result_text().startswith(f"Saltus daily {key}:")
    assert win.store.runs(modes=("daily",))[0]["key"] == key
    assert not win.store.db.execute("SELECT 1 FROM levels").fetchall()            # challenges never move your levels


@pytest.mark.parametrize("c", [c for c in ch.CHALLENGES if c.kind != "gauntlet"], ids=lambda c: c.id)
def test_every_challenge_finishes(win, c):
    win.stage.clock = Clock(60)
    win.run(lambda: Fixed(win.store, c))
    mash(win, "summary", 60)
    QTest.qWait(5)
    win.stage.canvas.grab()


def test_check_is_all_or_nothing(win):
    win.stage.clock = Clock(60)
    win.open_page("Check")
    win.run(lambda: Check(win.store, 1))
    QTest.qWait(30)
    win.stage.leave()
    assert win.store.runs() == []
    win.run(lambda: Check(win.store, 1))
    mash(win, "summary", 90)
    assert {r["drill"] for r in win.store.runs(modes=("check",))} == {d.id for d in CHECK}
    win.stage.leave()
    assert len(win.page.checks()) == 1
    assert win.page.status()[0]


def test_pause_stops_the_clock_and_leaving_keeps_enough(win):
    win.run(lambda: Practice(win.store, 90, only="switch"))
    QTest.qWait(260)
    QTest.keyClick(win.stage, Qt.Key_Space)
    QTest.qWait(60)
    d = win.stage.drill
    QTest.keyClick(win.stage, Qt.Key_Escape)
    assert win.stage.state == "paused"
    before = d.elapsed
    QTest.qWait(400)
    QTest.keyClick(win.stage, Qt.Key_Space)
    QTest.qWait(40)
    assert win.stage.state == "run" and d.elapsed - before < .25
    win.stage.leave()
    assert win.store.runs() == []               # a second isn't a run


def test_friend_appears_while_running(win, tmp_path):
    from saltus.friends import Friends
    share = tmp_path / "share"
    win.store.set("player_name", "mrtw"); win.store.set("friends_folder", str(share))
    win.share()
    win.open_page("Friends")
    s = Store(tmp_path / "apple.db")
    s.set("player_name", "apple"); s.set("device_name", "box"); s.set("friends_folder", str(share))
    s.add_run(drill="", mode="daily", key=dt.date.today().isoformat(), score=42, seconds=180, hz=144)
    Friends(s).publish()
    QTest.qWait(1400)
    assert [r["name"] for r in win.friends.board("daily", dt.date.today().isoformat())] == ["apple"]


def test_no_unscoped_stylesheets(win):
    """An unscoped sheet bleeds into every custom-painted child on a real desktop (kit guide 7.1)."""
    for n, _ in PAGES:
        win.open_page(n)
    for w in win.findChildren(QWidget):
        ss = w.styleSheet().strip()
        assert not ss or "{" in ss, (w, ss)


def test_move_on_is_the_main_choice(win):
    win.stage.clock = Clock(30)
    win.run(lambda: Practice(win.store, 90, only="switch"))
    mash(win, "summary")
    st = win.stage
    assert st.actions == ["next", "again", "done"] and st.up_next[0] != "switch"
    nxt = st.up_next[0]
    QTest.qWait(60)
    QTest.keyClick(st, Qt.Key_Space)
    assert st.state == "card" and st.leg.drill == nxt
    mash(win, "summary")
    QTest.qWait(60)
    st._choose(st.actions.index("again"))                    # redoes the one you just did, not the first
    assert st.leg.drill == nxt
    st.leave()
    # a whole session ends with Done first, and a way to redo it
    win.run(lambda: Practice(win.store, 60))
    mash(win, "summary")
    assert st.actions == ["done", "again", "cool"]
    QTest.qWait(60)
    QTest.keyClick(st, Qt.Key_Return)
    assert win.outer.currentWidget() is win.home


def test_full_screen_lasts_until_you_leave_it(win):
    win.store.set("fullscreen", True)
    win.run(lambda: Practice(win.store, 90, only="switch"))
    assert win.isFullScreen()
    win.stage.leave()
    assert win.isFullScreen() and win.outer.currentWidget() is win.home
    win.cool_down()
    win.sitter.leave()
    assert win.isFullScreen()
    QTest.keyClick(win.home, Qt.Key_Escape)
    assert not win.isFullScreen()


def test_again_after_go_repeats_that_drill(win):
    win.stage.clock = Clock(30)
    for _ in range(3):
        win.run(lambda: Practice(win.store, 0))
        mash(win, "summary")
        did = win.stage.plan.done[-1][0].drill
        win.stage._choose(1)
        assert win.stage.state == "card" and win.stage.leg.drill == did
        win.stage.leave()


@pytest.mark.parametrize("make", [lambda s: Practice(s, 90, only="switch"), lambda s: Practice(s, 0), lambda s: Practice(s, 60),
                                  lambda s: Fixed(s, ch.BY_ID[ch.GAUNTLET.id]), lambda s: Check(s, 1)])
def test_everything_reaches_its_results_with_animations_on(win, make, monkeypatch):
    """They ended on a black screen once, because only the tests had animations off."""
    import sys
    bad = []
    monkeypatch.setattr(sys, "excepthook", lambda *a: bad.append(a[1]))
    win.store.set("animations", True)
    win.stage.clock = Clock(30)
    win.run(lambda: make(win.store))
    mash(win, "summary")
    QTest.qWait(80)
    assert win.stage.state == "summary" and win.stage.drill is None and not bad, bad[:1]
    win.stage._choose(0)
    QTest.qWait(40)
    assert not bad


def test_iq_test_from_start_to_score(win):
    win.store.set("animations", True)
    win.run(lambda: IQ(win.store))
    QTest.qWait(300)
    QTest.keyClick(win.stage, Qt.Key_Space)
    d = win.stage.drill
    d.given = [q["right"] if i < 20 else None for i, q in enumerate(d.paper)]
    d.t0 -= 60
    QTest.keyClick(win.stage, Qt.Key_Return)
    QTest.qWait(30)
    QTest.keyClick(win.stage, Qt.Key_Return)
    QTest.qWait(120)
    assert win.stage.state == "summary"
    r = win.store.runs(modes=("iq",))[0]
    assert r["correct"] == 20 and 90 < r["detail"]["mean"] < 115 and 8 < r["detail"]["sd"] < 14
    win.stage.leave()
    win.open_page("Challenges")
    assert not win.store.runs(modes=("practice",))


def test_past_iq_results_open_again(win):
    win.store.set("animations", True)
    for k, (score, right) in enumerate(((141, 35), (85, 4), (112, 25))):
        win.store.add_run(drill="iq", mode="iq", key=iq.KEY, ts=1.8e9 + k * 1000, score=score, trials=35, correct=right, seconds=1327.6,
                          detail={"right": "", "answered": 35, "mean": 120.0, "sd": 11.0})
    win.open_page("Challenges")
    QTest.qWait(20)
    n = len(win.store.runs())
    for label, title in (("First try: > 141", "> 141"), ("< 85", "< 85"), ("112", "112")):
        next(b for b in win.page.findChildren(Button) if b.text() == label).click()
        QTest.qWait(60)
        st = win.stage
        assert win.outer.currentWidget() is st and st.state == "summary" and st.info["big"] == title and "2027" in st.info["title"]
        assert any("22:07" in r[2] for r in st.info["rows"])
        QTest.keyClick(st, Qt.Key_Escape)
        assert win.outer.currentWidget() is win.home and len(win.store.runs()) == n
        QTest.qWait(20)
    bell = win.page.findChild(Bell)
    QTest.mouseClick(bell, Qt.LeftButton)
    assert win.stage.state == "summary"
    win.stage._choose(1)
    assert win.stage.state == "card" and win.stage.leg.drill == "iq"
    win.stage.leave()


def test_answers_and_the_overall_estimate_from_the_app(win):
    import sys
    bad = []
    old, sys.excepthook = sys.excepthook, lambda *a: bad.append(a[1])
    try:
        win.store.set("animations", True)
        win.run(lambda: IQ(win.store))
        QTest.qWait(300)
        QTest.keyClick(win.stage, Qt.Key_Space)
        st, d = win.stage, win.stage.drill
        d.given = [q["right"] if i != 6 else (q["right"] + 1) % 6 for i, q in enumerate(d.paper)]
        d.t0 -= 60
        QTest.keyClick(st, Qt.Key_Return); QTest.keyClick(st, Qt.Key_Return)
        QTest.qWait(120)
        for leave in (Qt.Key_Escape, Qt.Key_Return):
            st._choose(st.actions.index("answers"))
            QTest.qWait(40)
            assert st.state == "answers" and st.drill.i == 6 and st.drill.paper == d.paper
            QTest.keyClick(st, Qt.Key_Right)
            QTest.keyClick(st, leave)
            QTest.qWait(40)
            assert st.state == "summary" and st.drill is None
        st.leave()
        win.open_page("Challenges")
        QTest.qWait(20)
        next(b for b in win.page.findChildren(Button) if b.text().startswith("First try")).click()
        QTest.qWait(40)
        st._choose(st.actions.index("answers"))
        assert st.drill.paper == d.paper and st.drill.given == d.given
        QTest.keyClick(st, Qt.Key_Escape)
        st.leave()
        QTest.qWait(20)
        next(b for b in win.page.findChildren(Button) if " ± " in b.text()).click()
        QTest.qWait(40)
        assert win.page.what.currentText().startswith("IQ estimate") and win.page.findChild(Bell)
        win.page.grab()
        win.page.show_drill("total", "all")
        QTest.qWait(20)
        assert not bad, bad[:1]
    finally:
        sys.excepthook = old


class Heard:
    def __init__(self):
        self.got = []

    def __getattr__(self, name):
        return lambda *a: self.got.append(name)


@pytest.mark.parametrize("d", TRAINING, ids=lambda d: d.id)
def test_every_preview_plays_itself_right_and_loops(win, d):
    from PySide6.QtGui import QImage, QPainter
    from saltus.gui.demo import Demo
    ears = Heard()
    dm, im, right, wrong, caps = Demo(d, ears), QImage(160, 90, QImage.Format_RGB32), 0, 0, set()
    for _ in range(30 * 26):
        n, c, loops = dm.d.n, dm.d.correct, dm.loops
        dm.advance(1 / 30)
        p = QPainter(im)
        dm.paint(p, 160, 90)
        p.end()
        dm.swapped()
        if dm.loops == loops:
            right += dm.d.correct - c
            wrong += (dm.d.n - n) - (dm.d.correct - c)
        caps |= {t for _, t in dm.caps}
    assert dm.loops >= 1 and wrong == 0 and (right or d.id == "nback")
    assert caps and not ears.got                    # captions always; sound only while hovered
    dm.heard = True
    for _ in range(30 * 12):
        dm.advance(1 / 30)
        p = QPainter(im)
        dm.paint(p, 160, 90)
        p.end()
        dm.swapped()
    assert ears.got


def test_drill_cards_have_previews_that_sound_on_hover(win):
    from saltus.gui.demo import Preview
    win.open_page("Drills")
    QTest.qWait(300)
    ps = win.findChildren(Preview)
    assert len(ps) == len(TRAINING) and all(p.height() > 50 for p in ps if p.isVisible())
    p = ps[0]
    QTest.mouseMove(p, QPoint(20, 20))
    QApplication.sendEvent(p, __import__("PySide6.QtGui", fromlist=["QEnterEvent"]).QEnterEvent(p.rect().center(), p.rect().center(), p.mapToGlobal(p.rect().center())))
    assert p.demo.heard


def test_random_theme_picks_from_the_ticked_ones(win):
    from saltus.gui.app import roll_theme
    s = win.store
    s.set("ui_theme", "golgi")
    roll_theme(s)
    assert s.get("ui_theme") == "golgi"             # off by default
    s.set("random_theme", True)
    s.set("random_themes", ["crag", "dojo"])
    seen = set()
    for i in range(30):
        roll_theme(s, random.Random(i))
        seen.add(s.get("ui_theme"))
    assert seen == {"crag", "dojo"}
    s.set("random_themes", ["dojo"])
    roll_theme(s)
    assert s.get("ui_theme") == "dojo"
    win.open_page("Settings")
    QTest.qWait(100)
    pg = win.made[PAGES.index(next(x for x in PAGES if x[0] == "Settings"))]
    assert pg.pool.isVisible()
    pg.mix["dojo"].setChecked(False)                # can't untick the last one
    assert pg.mix["dojo"].isChecked() and s.get("random_themes") == ["dojo"]
    pg.mix["iron"].setChecked(True)
    assert set(s.get("random_themes")) == {"dojo", "iron"}


def test_friends_show_their_pictures_and_gifs_play(win, tmp_path, monkeypatch):
    from saltus.friends import Friends
    from saltus.gui.parts import Avatar
    from test_core import _gif
    share = tmp_path / "share"
    win.store.set("player_name", "mrtw"); win.store.set("friends_folder", str(share))
    s = Store(tmp_path / "apple.db")
    s.set("player_name", "apple"); s.set("device_name", "box"); s.set("friends_folder", str(share))
    s.set("avatar", str(_gif(tmp_path / "apple.gif")))
    s.set("description", "lifts on wednesdays")
    s.add_run(drill="", mode="daily", key=dt.date.today().isoformat(), score=42, seconds=180, hz=144)
    Friends(s).publish()
    win.open_page("Settings")
    pg = win.made[[n for n, _ in PAGES].index("Settings")]
    pg.save_picture(str(_gif(tmp_path / "me.gif", 2)))
    assert (share / f"mrtw.{win.store.device}.avatar.gif").exists() and pg.pic.movie is not None
    win.open_page("Friends")
    QTest.qWait(300)
    avs = [a for a in win.findChildren(Avatar) if a.isVisible()]
    names = {a.name for a in avs}
    assert {"mrtw", "apple"} <= names
    apple = [a for a in avs if a.name == "apple"]
    assert apple and all(a.movie is not None for a in apple)
    f0 = apple[0].movie.currentFrameNumber()
    QTest.qWait(400)
    assert apple[0].movie.currentFrameNumber() != f0 or apple[0].movie.frameCount() > 1
    said = []
    monkeypatch.setattr(kit, "show_message", lambda *a: said.append(a[1]))
    pg.save_picture("/nonexistent.png")
    assert win.store.get("avatar").endswith("me.gif") and said
    pg.about.setText("  trains   a lot ")
    pg.save_about()
    assert win.store.get("description") == "trains a lot"
    assert json.loads((share / f"mrtw.{win.store.device}.json").read_text())["description"] == "trains a lot"
    win.open_page("Friends")
    QTest.qWait(200)
    shown = {l.text() for l in win.findChildren(QLabel) if l.isVisible()}
    assert "lifts on wednesdays" in shown and "trains a lot" in shown


def test_file_pickers_are_the_systems_own(win, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog
    from saltus.gui.app import use_system_file_dialogs
    asked = []
    pic = tmp_path / "me.png"
    pic.write_bytes(b"\x89PNG\r\n\x1a\n")
    monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(lambda *a: (asked.append(("open", a[0], a[2])), (str(pic), ""))[1]))
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *a: (asked.append(("save", a[0], a[2])), ("", ""))[1]))
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", staticmethod(lambda *a: (asked.append(("dir", a[0], a[2])), str(tmp_path))[1]))
    win.open_page("Settings")
    pg = win.made[[n for n, _ in PAGES].index("Settings")]
    pg.choose_picture()
    pg.choose_folder()
    pg.export()
    assert [k for k, *_ in asked] == ["open", "dir", "save"] and all(w is win for _, w, _ in asked)
    assert win.store.get("avatar") == str(pic) and win.store.get("friends_folder") == str(tmp_path)
    assert asked[2][2].endswith("saltus-backup.json") and asked[2][2].startswith(str(Path.home()))
    for before, after in (("", "xdgdesktopportal"), ("kde", "xdgdesktopportal"), ("qt6ct", "qt6ct")):
        monkeypatch.setenv("QT_QPA_PLATFORMTHEME", before)
        use_system_file_dialogs()
        assert __import__("os").environ["QT_QPA_PLATFORMTHEME"] == after
    monkeypatch.setenv("QT_QPA_PLATFORMTHEME", "")
    monkeypatch.setenv("SALTUS_NATIVE_DIALOGS", "0")
    use_system_file_dialogs()
    assert __import__("os").environ["QT_QPA_PLATFORMTHEME"] == ""


def test_clicking_a_friend_shows_their_bests_and_latest(win, tmp_path):
    from saltus.friends import Friends
    from saltus.gui.parts import Card
    share = tmp_path / "share"
    win.store.set("player_name", "mrtw"); win.store.set("friends_folder", str(share))
    s = Store(tmp_path / "apple.db")
    s.set("player_name", "apple"); s.set("device_name", "box"); s.set("friends_folder", str(share)); s.set("description", "lifts")
    c = ch.CHALLENGES[1]
    for sc, t in ((30, 100.0), (55, 200.0), (40, 300.0)):
        s.add_run(drill=c.legs[0][0], mode="challenge", key=c.id, score=sc, seconds=120, hz=144, ts=time.time() - 9000 + t)
    s.add_run(drill="logic", mode="practice", level=40, value=40, seconds=90, hz=144)
    Friends(s).publish()
    win.share()
    win.open_page("Friends")
    pg = win.made[[n for n, _ in PAGES].index("Friends")]
    QTest.qWait(200)
    card = next(x for x in win.findChildren(Card) if x.objectName() == "face" and x.isVisible() and "lifts" in x.toolTip())
    QTest.mouseClick(card, Qt.LeftButton)
    QTest.qWait(100)
    shown = [l.text() for l in pg.findChildren(QLabel) if l.isVisible()]
    assert pg.viewing == "apple" and not pg.bar.isVisible()
    assert "Personal bests" in shown and "Most recent" in shown and c.fmt(55) in shown and c.fmt(40) in shown
    assert "Does it follow?" in shown
    pg.close_profile()
    assert pg.viewing is None and pg.bar.isVisible()
