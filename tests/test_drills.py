"""Plays every drill on a fake clock: someone perfect, someone hopeless, someone who walks away."""
import random

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QApplication

from saltus.drills import CHECK, DRILLS, TRAINING
from saltus.drills.base import SHAPES, Ctx
from saltus.drills.repro import Reproduce
from saltus.drills.spatial import fold_puzzle, make_shape, mirror, same_shape
from saltus.drills.check import NEW_RULES, matrix_puzzle
from saltus.store import Store

K = Qt


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def play(d, good, seconds, hz=120.0, rng=None):
    """Drive a drill the way the stage does.  good: True / False / None (never answers)."""
    rng = rng or random.Random(0)
    im = QImage(600, 400, QImage.Format_ARGB32)
    t = 100.0
    d.begin(t)
    acted = None
    frames = 0
    while not d.done and t < 100 + seconds * 4 + 400:
        t += 1 / hz
        frames += 1
        d.tick(t)
        if d.done:
            break
        if frames % 25 == 0 or d.phase in ("flash", "mask") or not d.shown:
            p = QPainter(im)
            p.fillRect(im.rect(), 0)
            d.paint(p, 600, 400)
            p.end()
            d.swapped(t)
        if d.reading:
            d.press(K.Key_Space)
        mark = (d.n, d.phase, d.pt, getattr(d, "i", 0), len(getattr(d, "given", ())), len(getattr(d, "chosen", ())), len(getattr(d, "typed", ())), len(getattr(d, "taps", ())))
        if good is not None and d.since > (.6 if d.group == "Reasoning" else .3) and mark != acted and d.phase != "feedback" and not (d.phase == "rules" and d.since < .7):
            acted = mark
            act(d, good, t, rng)
    return d.result()


def act(d, good, t, rng):
    ph = d.phase
    def opt(right, n):
        d.press(K.Key_1 + (right if good else (right + 1) % n))
    def lr(right):
        d.press(K.Key_Right if right == good else K.Key_Left)
    if d.id == "ufov":
        if ph == "arrow": lr(d.right)
        elif ph == "where":
            q = d.at(d.spoke if good else (d.spoke + 4) % 8, 1)
            d.mouse_press(q.x(), q.y())
    elif d.id == "mot" and ph == "pick":
        i = next(i for i in (range(d.total) if good else range(d.total - 1, -1, -1)) if i not in d.chosen)
        q = d.xy(d.pos[i])[0]
        d.mouse_press(q.x(), q.y())
    elif d.id == "nback" and ph == "stim":
        for s, k in ((0, K.Key_A), (1, K.Key_L)):
            if d.is_match(s) == good: d.press(k)
    elif d.id == "span":
        if ph == "test": lr(d.tests[d.i][1])
        elif ph == "recall":
            for c in (d.word if good else d.word[::-1]): d.press(0, c)
    elif d.id == "switch" and ph == "ask": lr(d.card[d.rule])
    elif d.id == "stop" and ph == "arrow":
        if not d.stop or not good: lr(d.right)
    elif d.id == "stroop" and ph == "ask":
        i = d.word if d.boxed else d.ink
        d.press(0, "dfjk"[i if good else (i + 1) % 4])
    elif d.id == "relational" and ph == "ask": opt(d.opts.texts.index(d.ans), 3)
    elif d.id in ("logic", "flaws", "assume") and ph == "ask": opt(d.item.answer, len(d.item.options))
    elif d.id == "dropped" and ph == "ask": opt(d.d["missed"], len(d.opts.texts))
    elif d.id == "rotation" and ph == "ask": lr(d.mirrored)
    elif d.id in ("folding", "t-matrix") and ph == "ask": opt(d.right, 5)
    elif d.id == "interval":
        if ph == "ready": d.press(K.Key_Space); d._until = t + d.want * (1 if good else 2)
        elif ph == "hold":
            pass
    elif d.id == "pitch" and ph == "find":
        b = d._bar()
        d.mouse_press(b.center().x() + (d.off + (0 if good else 700 if d.off < 0 else -700)) / 1500 * b.width(), b.center().y())
        d.press(K.Key_Return)
    elif d.id == "colour" and ph == "find":
        m = d._map()
        x, y = d.cols[d.t_i]
        if not good: x, y = (x + .5) % 1, 1 - y
        d.mouse_press(m.x() + x * m.width(), m.y() + y * m.height())
        d.press(K.Key_Return)
    elif d.id == "t-update" and ph == "ask":
        j = SHAPES.index(d.last[d.ask_order[len(d.given)]])
        d.press(K.Key_1 + (j if good else (j + 1) % 6))
    elif d.id == "t-search" and ph == "ask":
        q = d.at(d.items[0 if good else 1])
        d.mouse_press(q.x(), q.y())
    elif d.id == "t-rules":
        if ph == "rules": d.press(K.Key_Space)
        elif ph == "ask": lr(d.rule[3](d.num, d.let))


def make(cls, tmp_path=None, **k):
    k.setdefault("seconds", 22)
    k.setdefault("hz", 120.0)
    return cls(Ctx(store=Store(tmp_path / "s.db") if tmp_path else None, **k))


NOT_TIMED = [c for c in TRAINING + CHECK if c.id not in ("interval", "rhythm")]


@pytest.mark.parametrize("cls", NOT_TIMED, ids=lambda c: c.id)
def test_perfect_and_hopeless(app, tmp_path, cls):
    for lv in (8, 45):
        g = play(make(cls, tmp_path, level=lv), True, 22)
        assert g["trials"] >= 1 and (g["correct"] == g["trials"] or cls.id in ("stop", "t-rules", "switch", "stroop")), (cls.id, lv, g)
        b = play(make(cls, level=lv), False, 22)
        assert b["correct"] < max(1, b["trials"]) * .5 or cls.id == "stop", (cls.id, lv, b)
        if not cls.tested and g["level"] is not None and b["level"] is not None and cls.id != "stop":
            assert g["level"] >= b["level"]


@pytest.mark.parametrize("cls", TRAINING + CHECK, ids=lambda c: c.id)
def test_walking_away_never_hangs_or_crashes(app, cls):
    d = make(cls, level=30, seconds=15)
    play(d, None, 15)


@pytest.mark.parametrize("cls", TRAINING, ids=lambda c: c.id)
def test_every_level_draws(app, cls):
    for lv in (0, 60, 300):
        play(make(cls, level=lv, seconds=3, adaptive=False), None, 3)
        assert isinstance(cls.fmt(cls.value(lv)), str)


def test_flash_length_is_exact(app):
    for hz, level, want in ((500, 60, 23), (500, 100, 3), (60, 100, 16.7), (240, 40, 64)):
        d = make(DRILLS["ufov"], level=level, hz=float(hz), adaptive=False, seconds=12)
        play(d, True, 12, hz=hz)
        assert d.actual and all(abs(x - want) <= 1000 / hz * .51 + 1.2 for x in d.actual), (hz, want, d.actual)


def test_interval_and_rhythm(app):
    for good in (True, False):
        d = make(DRILLS["interval"], level=20, seconds=20)
        t = 0.0
        d.begin(t)
        down = None
        im = QImage(400, 300, QImage.Format_ARGB32)
        while not d.done and t < 200:
            t += .005
            d.tick(t); p = QPainter(im); d.paint(p, 400, 300); p.end(); d.swapped(t)
            if d.phase == "ready" and down is None: d.press(K.Key_Space); down = t
            elif down is not None and t - down >= d.want * (1 if good else 1.8): d.key_up(K.Key_Space); down = None
        assert (d.correct == d.n) == good
        d = make(DRILLS["rhythm"], level=20, seconds=20)
        t = 0.0
        d.begin(t)
        start, i = None, 0
        while not d.done and t < 300:
            t += .002
            d.tick(t); d.paint_ok = True; d._painted = True; d.swapped(t)
            if d.phase == "tap":
                start = t if start is None else start
                if i < len(d.times) and t - start >= d.times[i] * (1 if good else 1.9): i += 1; d.press(K.Key_Space)
            else: start, i = None, 0
        assert d.n and (d.correct == d.n) == good


def test_shapes_really_differ_from_their_mirror():
    r = random.Random(0)
    for n in (6, 9, 13):
        s = make_shape(r, n)
        assert len(set(s)) == n and not same_shape(s, mirror(s)) and same_shape(s, [(y, -x, z) for x, y, z in s])


def test_puzzles_have_one_answer():
    r = random.Random(0)
    for i in range(150):
        *_x, opts, right = fold_puzzle(r, 1 + i % 4, 1 + i % 2)
        assert len(set(opts)) == 5
        g, o, right = matrix_puzzle(r, 1 + i % 4)
        assert all(a != b for j, a in enumerate(o) for b in o[:j]) and o[right] == g[2][2]


def test_new_rules_split_evenly_enough():
    for _, a, b, f in NEW_RULES:
        hits = [f(n, l) for n in (1, 2, 3, 4, 6, 7, 8, 9) for l in "ABDEGKPRSTUZ"]
        assert .2 < sum(hits) / len(hits) < .8, (a, b)


def test_relational_answers_by_brute_force():
    """Check the solver against trying every possible order."""
    import itertools
    import re
    from saltus.drills.reason import ORDERED, relational
    r = random.Random(5)
    done = 0
    while done < 150:
        facts, q, ans, fam = relational(r, 3, .25, True)
        if fam not in ORDERED:
            continue
        done += 1
        names = sorted(set(re.findall(r"\b[A-Z]{3}\b", " ".join(facts))))
        w = ORDERED[fam]
        def rel(s):
            for pat, f in zip(w[:3], (lambda a, b: a > b, lambda a, b: a < b, lambda a, b: a == b)):
                m = re.fullmatch(pat.replace("{a}", "(?P<a>[A-Z]{3})").replace("{b}", "(?P<b>[A-Z]{3})"), s)
                if m: return m["a"], m["b"], f
        rels = [rel(f) for f in facts]
        m = re.search(r"([A-Z]{3}).*?([A-Z]{3})", q)
        up = re.fullmatch(w[3].replace("?", "\\?").replace("{a}", "[A-Z]{3}").replace("{b}", "[A-Z]{3}"), q)
        seen = set()
        for vals in itertools.product(range(4), repeat=len(names)):
            e = dict(zip(names, vals))
            if all(f(e[a], e[b]) for a, b, f in rels):
                x, y = e[m[1]], e[m[2]]
                seen.add(x > y if up else x < y)
        assert {True: "Yes", False: "No"}.get(seen.copy().pop()) == ans if len(seen) == 1 else ans == "Can't tell", (facts, q, ans)


def test_rule_switch_always_shows_which_side_is_which(app, monkeypatch):
    import saltus.drills.control as control
    said = []
    monkeypatch.setattr(control, "label", lambda p, r, s, *a, **k: said.append(s))
    for lv in (0, 25, 26, 27, 60, 150):
        d = make(DRILLS["switch"], level=lv)
        d.begin(0.0)
        d.tick(1.0)
        assert d.phase == "ask"
        said.clear()
        im = QImage(600, 400, QImage.Format_ARGB32)
        p = QPainter(im)
        d.paint(p, 600, 400)
        p.end()
        a, b = d.RULES[d.rule]
        assert d.rule in said and any(a in s for s in said) and any(b in s for s in said), lv


def test_rhythm_is_loaded_before_it_starts(app):
    calls = []

    class Fake:
        on = True
        def ready_clicks(self, t): calls.append(("ready", t))
        def play_clicks(self): calls.append(("play",))
        def play(self, n): calls.append((n,))
        def beat(self): calls.append(("beat",))
    d = make(DRILLS["rhythm"], level=10, sound=Fake())
    d.begin(0.0)
    assert calls[0][0] == "ready" and min(calls[0][1]) >= .25 and len(calls) == 1
    d.tick(1.0)
    assert calls[1] == ("play",)
    while d.phase != "tap":
        d.tick(d.now + .1)
    d.press(Qt.Key_Space)
    assert calls[2] == ("beat",)


def test_a_leftover_click_does_not_answer_the_next_question(app):
    for d_id in ("logic", "flaws", "assume", "relational"):
        d = make(DRILLS[d_id], level=10)
        d.begin(0.0)
        d.tick(.2)
        d.press(Qt.Key_1)
        assert d.phase == "ask" and d.n == 0, d_id
        d.tick(.8)
        d.press(Qt.Key_1)
        assert d.n == 1, d_id


def test_drill_screens_are_readable_but_not_harsh(app):
    from saltus.drills import base as b
    def lum(c):
        f = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in (c.redF(), c.greenF(), c.blueF())]
        return .2126 * f[0] + .7152 * f[1] + .0722 * f[2]
    def ratio(x, y):
        x, y = sorted((lum(x), lum(y)), reverse=True)
        return (x + .05) / (y + .05)
    try:
        for s in ("dark", "light"):
            b.set_screen(s)
            t = b.T()
            assert 7 < ratio(t.text(), t.window()) < 12, s
            assert 3 < ratio(b.lit(), t.surface()) < 7, s
            assert ratio(b.kit.contrast_text(b.good_fill()), b.good_fill()) > 4.5 and ratio(t.danger(), t.surface()) > 3, s
    finally:
        b.set_screen("dark")


def test_stop_signal_warms_up_then_spots_waiting(app):
    d = make(DRILLS["stop"], level=40, seconds=90)
    d.begin(0.0)
    now, stops, rt = 0.0, 0, .35
    while d.n < 40:
        n = d.n
        while d.phase != "arrow":
            now += .01; d.tick(now)
        t0, stop = now, d.stop
        assert not (stop and n < d.WARM)
        stops += stop
        rt = .35 if n < 20 else .68                # quick at first, then hanging back for the ring
        while d.phase == "arrow":
            now += .01; d.tick(now)
            if now - t0 >= rt and d.phase == "arrow" and not (stop and d.ring):
                d.press(Qt.Key_Right if d.right else Qt.Key_Left)
        if not stop:
            assert d.ok == (n < 20), n
        elif not d.ok:
            assert "won" in d.say or "before" in d.say
    assert stops == 8 and .45 < d.limit < .55 and d.late == 40 - 20 - sum(1 for _ in range(5)) and max(d.ssds) < d.limit


def test_every_drill_that_moves_by_itself_says_whose_turn_it_is(app):
    """Run each drill with nobody answering and look at the label in every phase."""
    for d_id in ("ufov", "mot", "nback", "span", "dropped", "interval", "pitch", "rhythm", "colour"):
        d = make(DRILLS[d_id], level=14, seconds=40)
        d.begin(0.0)
        d.size = (600, 400)
        seen, t = {}, 0.0
        while t < 45 and not d.done:
            t += .02
            d.tick(t)
            d.swapped(t) if setattr(d, "_painted", True) is None else None
            if d.phase not in ("feedback", "verdict") and not d.done:
                c = d.cue()
                assert c and c[1], (d_id, d.phase)
                seen[d.phase] = c[0]
        assert True in seen.values() and False in seen.values(), (d_id, seen)


def test_nback_tells_you_about_every_kind_of_result(app):
    heard = []

    class Ear:
        audible = on = True
        def play(self, n): heard.append(n)
        def letter(self, c): ...
    d = make(DRILLS["nback"], level=0, seconds=80, sound=Ear())
    d.begin(0.0)
    d.seq = [[0, 0, 1, 1, 2] + d.seq[0][5:], [0, 1, 2, 3, 4] + d.seq[1][5:]]
    t, got = 0.0, {}
    while d.i < 5:
        t += .02
        d.tick(t)
        d.mouse_press(-1, -1)
        if d.phase == "stim" and d.since > .5:
            if d.i == 1 and not d.said[0]: d.press(Qt.Key_A)       # a match, caught
            if d.i == 2 and not d.said[1]: d.press(Qt.Key_L)       # not a match
        if d.phase == "verdict":
            got[d.i] = (tuple(d.marks), d.glow and d.glow[0], d.glow and d.glow[1] > t - .7)
            before = list(d.said)
            d.press(Qt.Key_A)
            assert d.said == before                                 # too late for this one
    assert got[0][0] == ("", "") and got[1] == (("hit", ""), True, True) and got[2][0] == ("", "extra") and got[2][1] is False
    assert got[3][0] == ("miss", "") and got[4][0][0] == ""
    assert heard[:3] == ["right", "wrong", "wrong"]


def test_running_out_of_time_says_so(app):
    for d_id in ("switch", "stroop", "logic", "rotation"):
        d = make(DRILLS[d_id], level=40, seconds=60)
        d.begin(0.0)
        t = 0.0
        while not d.n:
            t += .05
            d.tick(t)
        assert d.say == "Too slow" and d.glow[0] is False, d_id


def test_field_of_view_never_loops_on_slow_frames(app):
    """A 500 Hz screen that can only be drawn at 90 a second, with a stutter on every flash."""
    d = make(DRILLS["ufov"], level=60, hz=500.0, adaptive=False, seconds=60)
    d.begin(0.0)
    t, fixes, was = 0.0, 0, ""
    while d.n < 12:
        t += .011 if d.phase != "flash" else .05
        d.tick(t)
        d._painted = True
        d.swapped(t)
        fixes += d.phase == "fix" and was != "fix"
        was = d.phase
        if d.since > .3 and d.phase == "arrow": d.press(Qt.Key_Right)
        elif d.since > .3 and d.phase == "where": d.press(Qt.Key_W, "w")
    assert fixes <= 12 + 6 and d.voids <= 6


def test_every_flash_is_covered_by_the_blots(app):
    """By pixel: wherever the dot or arrow was, a blot at least as bright lands, with room for the eye to move."""
    d = make(DRILLS["ufov"], level=30)
    d.begin(0.0)
    w, h = 1280, 800

    def shot(phase):
        d.phase = phase
        d.now += 1
        im = QImage(w, h, QImage.Format_RGB32)
        im.fill(0)
        p = QPainter(im); d.draw(p, w, h); p.end()
        return im
    d.size = (w, h)
    empty, mask = shot("fix"), shot("mask")
    for s in range(8):
        for r in range(3):
            d.spoke, d.ring = s, r
            c, on = d.at(s, r), shot("flash")
            hits = [(x, y) for x in range(int(c.x()) - 30, int(c.x()) + 31) for y in range(int(c.y()) - 30, int(c.y()) + 31)
                    if on.pixelColor(x, y).lightness() > empty.pixelColor(x, y).lightness() + 20]
            assert len(hits) > 500
            for x, y in hits[::7]:
                for dx, dy in ((0, 0), (16, 0), (-16, 0), (0, 16), (0, -16)):
                    assert mask.pixelColor(x + dx, y + dy).lightness() >= on.pixelColor(x, y).lightness() - 2


def test_a_redone_flash_is_still_wiped_first(app):
    d = make(DRILLS["ufov"], level=60, hz=240.0)
    d.begin(0.0)
    t, masks, start, was = 0.0, [], 0, ""
    while len(masks) < 2:
        t += .05 if d.phase == "flash" else .004
        d.tick(t)
        d._painted = True
        d.swapped(t)
        if d.phase == "mask" and was != "mask":
            start = t
        if was == "mask" and d.phase != "mask":
            masks.append((t - start, d.phase))
        was = d.phase
    assert masks[0][1] == "fix" and masks[1][1] == "arrow" and all(m[0] >= .44 for m in masks)
