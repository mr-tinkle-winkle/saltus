"""Every theme, both versions: nothing overlaps, nothing is unreachable, everything can be read."""
import itertools
import random

import pytest
from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from saltus import qt_ui_kit as kit
from saltus.drills import DRILLS, TRAINING
from saltus.drills.base import Ctx
from saltus.gui import skin as sk
from saltus.gui.app import Window, load_theme
from saltus.gui.shell import scene_data
from saltus.store import Store

ALL = [(k, v) for k, c in sk.all_skins().items() for v in range(len(c.variants))]
EXTS = [sk.Ext(), sk.Ext(-109, 0, 1349, 820), sk.Ext(0, -60, 1240, 880)]        # 1240x820, 16:9, tall


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def filled(path, full=True):
    s = Store(path)
    r = random.Random(1)
    for d in TRAINING if full else []:
        for i in range(6):
            lv = r.uniform(0, 110)
            s.add_run(drill=d.id, mode="practice", level=lv, value=d.value(lv), trials=20, correct=16, seconds=90, hz=60)
    return s


def lum(c):
    v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in QColor(c).getRgbF()[:3]]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def contrast(a, b):
    a, b = sorted((lum(a), lum(b)))
    return (b + .05) / (a + .05)


@pytest.mark.parametrize("name,v", ALL)
def test_layout(app, tmp_path, name, v):
    k = sk.use(name, v)
    for full, e in itertools.product((True, False), EXTS):
        d = scene_data(filled(tmp_path / f"{full}{e.x0}{e.y0}.db", full), ("switch", "not done lately"))
        nav = {p: k.nav(e, p) for p in (True, False)}
        for p in nav:
            assert len(nav[p]) == len(sk.PAGES)
            for r in nav[p]:
                assert r.left() >= e.x0 and r.right() <= e.x1 + .5 and r.top() >= e.y0 and r.bottom() <= e.y1, (name, "nav off the edge")
        body = k.content(e)
        assert not any(body.intersects(r) for r in nav[True]), "a page covers the page list"
        assert body.width() > 700 and body.height() > 560
        if not k.scene:
            continue
        hots = k.hots(d, e)
        ids = [h.id for h in hots]
        assert len(ids) == len(set(ids)) and {"go", "mixed", "daily", "reroll", "cool"} <= set(ids) and ("session" in ids or {"s5", "s15", "sopen"} <= set(ids))
        boxes = [(h.id, h.r) for h in hots] + [(f"page:{i}", r) for i, r in enumerate(nav[False])]
        for n, r in boxes:
            assert r.left() >= e.x0 and r.right() <= e.x1 + .5 and r.top() >= e.y0 and r.bottom() <= e.y1, (name, n)
        for (a, ra), (b, rb) in itertools.combinations(boxes, 2):
            x = ra.intersected(rb)
            assert x.isEmpty() or (a.startswith("drill:") and b.startswith("drill:") and x.height() < 34), (name, a, b)


@pytest.mark.parametrize("name,v", ALL)
def test_text_can_be_read(app, name, v):
    k = sk.use(name, v)
    for bg in ("window", "base", "surface"):
        assert contrast(k.c["text"], k.c[bg]) >= 4.5, (name, bg)
    im = QImage(200, 40, QImage.Format_ARGB32)
    for strong, on, hov in itertools.product((0, 1), (0, 1), (0.0, 1.0)):
        im.fill(QColor(k.c["surface"]))
        p = QPainter(im)
        ink = k.button(p, QRectF(0, 0, 200, 40), hov, False, bool(strong), bool(on))
        p.end()
        assert contrast(ink, im.pixelColor(60, 22)) >= 4.5, (name, v, strong, on, hov)


@pytest.mark.parametrize("name,v", ALL)
def test_everything_draws(app, tmp_path, name, v):
    k = sk.use(name, v)
    for full in (True, False):
        d = scene_data(filled(tmp_path / f"{full}.db", full), ("switch", "x"))
        e = sk.Ext()
        pm = sk.render(k.calm(e) + k.ground(e, True) + k.ground(e, False) + k.art(d, e), e, QSize(620, 410), 1)
        p = QPainter(pm)
        for t in (0.0, .01, .5, 1.0):
            k.under(p, d, e, QPointF(300, 300), t)
            k.over(p, d, e, t)
            k.breath(p, QPointF(620, 400), 200, t)
            if k.scene:
                k.go(p, d, e, t)
        for h in k.hots(d, e):
            k.paint_hot(p, h, .5, d)
        for i, r in enumerate(k.nav(e, True)):
            k.paint_nav(p, i, sk.PAGES[i], r, i == 2, .5)
        p.end()


def test_drills_look_identical_in_every_theme(app):
    shots = set()
    for name, v in ALL:
        sk.use(name, v)
        for i in ("relational", "switch", "folding"):
            d = DRILLS[i](Ctx(level=20, seed="same"))
            d.begin(0.0)
            for t in (0.0, .5, 1.0):
                d.tick(t)
            im = QImage(400, 300, QImage.Format_RGB32)
            im.fill(0)
            p = QPainter(im)
            d.paint(p, 400, 300)
            p.end()
            shots.add((i, bytes(im.constBits())))
    assert len(shots) == 3


def test_animations_and_every_transition(app, tmp_path):
    s = filled(tmp_path / "s.db")
    s.set("fullscreen", False); s.set("sound", False)
    kit.install(app, load_theme(s).kit_style)
    w = Window(s)
    w.show()
    for name in sk.all_skins():
        w.set_theme(name)
        QTest.qWait(30)
        w.open_page("Rest")
        QTest.qWait(60)
        w.open_page("Train")
        QTest.qWait(60)
        assert w.home.index == 0
    w.set_theme("crag")
    QTest.qWait(20)
    w.open_page("Train")
    QTest.keyClick(w.home, Qt.Key_Space)                 # the route lights up first, then it opens
    assert w.outer.currentWidget() is w.home and w.home.t_go is not None
    QTest.qWait(1000)
    assert w.outer.currentWidget() is w.stage and w.stage.plan.next is not None
    w.stage.leave()
    QTest.keyClick(w.home, Qt.Key_Tab)
    assert w.home.focus_id == w.home.items()[0].id
    w.close()


def test_old_light_setting_carries_over(app, tmp_path):
    s = Store(tmp_path / "s.db")
    s.set("theme", "light")
    assert load_theme(s).id == "golgi" and s.get("drill_screen") == "light"
    s.set("drill_screen", "dark"); s.set("ui_theme", "no such theme")
    assert load_theme(s).id == "golgi" and s.get("drill_screen") == "dark"
