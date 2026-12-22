"""A short looping preview of a drill being played, for its card on the Drills page.

The real drill runs on a pretend clock at a fixed seed, so every loop is identical, like a gif.  A
small player answers for it, a pointer and key chips show what it pressed, and every sound the drill
makes is shown as a caption with a speaker.  The sounds themselves only play while the pointer is
over the preview."""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import QSizePolicy, QWidget

from ..drills.base import Ctx, T, dim
from .parts import sk_moving

VW, VH = 1120.0, 630.0          # the drill is drawn at this size, then shrunk to the card
FPS = 30
SHOW = 1.6                      # how long a caption stays

KEY_NAMES = {Qt.Key_Left: "←", Qt.Key_Right: "→", Qt.Key_Space: "Space", Qt.Key_Return: "Enter"}
UI_WORDS = {"right": "Right chime", "wrong": "Wrong buzz", "on": "Your-turn chime", "tap": "Soft tap",
            "off": "Soft click", "done": "Done chime", "pr": "Record chime"}


class Ears:
    """Stands in for the sound player: notes every sound as a caption, and passes it on only while heard."""
    on = audible = True
    status = "on"

    def __init__(self, demo):
        self.demo = demo
        self.clicks: list = []

    def _real(self):
        return self.demo.real if self.demo.heard else None

    def play(self, name):
        self.demo.say(UI_WORDS.get(name, name.capitalize()))
        if self._real():
            self._real().play(name)

    cue = play

    def letter(self, ch):
        self.demo.say(f"Voice: “{ch}”")
        if self._real():
            self._real().letter(ch)

    def tone(self, f, dur):
        self.demo.say(f"Tone, {f:.0f} Hz")
        if self._real():
            self._real().tone(f, dur)

    def beat(self):
        self.demo.say("Tap")
        if self._real():
            self._real().beat()

    def ready_clicks(self, times):
        self.clicks = list(times)

    def play_clicks(self):
        for t in self.clicks:
            self.demo.later(t, "Click")
        if self._real() and self.clicks:
            self._real().ready_clicks(self.clicks)
            self._real().play_clicks()

    def refresh(self):
        pass


# ---- the player: (drill, seconds into the phase) -> what to press, once each
def _opt(i):
    return ("key", Qt.Key_1 + i, str(i + 1))


def _lr(right):
    return ("key", Qt.Key_Right if right else Qt.Key_Left, "")


def plan(d) -> list:
    """[(when, tag, action)]: do ``action`` once ``when`` seconds into the current phase."""
    ph, i = d.phase, d.id
    if i == "ufov":
        if ph == "arrow":
            return [(.5, "a", _lr(d.right))]
        if ph == "where":
            p = d.at(d.spoke, d.ring)
            return [(.5, "w", ("click", p.x(), p.y()))]
    elif i == "mot" and ph == "pick":
        return [(.5 + .55 * j, f"m{j}", ("click", *_xy(d, d.pos[j]))) for j in sorted(d.mine)]
    elif i == "nback" and ph == "stim":
        return [(.55 + .2 * s, f"n{d.i}{s}", ("key", (Qt.Key_A, Qt.Key_L)[s], "al"[s])) for s in (0, 1) if d.is_match(s)]
    elif i == "span":
        if ph == "test":
            return [(.8, f"t{d.i}", _lr(d.tests[d.i][1]))]
        if ph == "recall":
            return [(.6 + .45 * j, f"r{j}", ("key", 0, c.lower())) for j, c in enumerate(d.word)]
    elif i == "switch" and ph == "ask":
        return [(.55, "s", _lr(d.card[d.rule]))]
    elif i == "stop" and ph == "arrow" and not d.stop:
        return [(.33, "s", _lr(d.right))]
    elif i == "stroop" and ph == "ask":
        k = d.word if d.boxed else d.ink
        return [(.6, "c", ("key", 0, "dfjk"[k]))]
    elif i == "relational" and ph == "ask":
        return [(3.0, "r", _opt(d.opts.texts.index(d.ans)))]
    elif i in ("logic", "flaws", "assume") and ph == "ask":
        return [(3.5, "a", _opt(d.item.answer))]
    elif i == "dropped":
        if ph == "card":
            return [(1.6, f"c{d.i}", ("key", Qt.Key_Space, " "))]
        if ph == "ask":
            return [(2.5, "a", _opt(d.d["missed"]))]
    elif i == "rotation" and ph == "ask":
        return [(1.6, "r", _lr(d.mirrored))]
    elif i == "folding" and ph == "ask":
        return [(2.6, "f", _opt(d.right))]
    elif i == "interval":
        if ph == "ready":
            return [(.4, "d", ("key", Qt.Key_Space, " "))]
        if ph == "hold":
            return [(d.want * 1.04, "u", ("up", Qt.Key_Space))]
    elif i == "pitch" and ph == "find":
        b = d._bar()
        x = b.center().x() + d.off / 1500 * b.width()
        far = x + (.16 if x < b.center().x() else -.16) * b.width()
        return [(.5, "p0", ("click", far, b.center().y())), (1.5, "p1", ("click", x + b.width() * .004, b.center().y())),
                (2.5, "p2", ("key", Qt.Key_Return, "\r"))]
    elif i == "rhythm" and ph == "tap":
        return [(.5 + t * 1.02, f"t{j}", ("key", Qt.Key_Space, " ")) for j, t in enumerate(d.times)]
    elif i == "colour" and ph == "find":
        m, q = d._map(), d.cols[d.t_i]
        return [(.7, "c", ("click", m.x() + q[0] * m.width() + 6, m.y() + q[1] * m.height() - 4)),
                (1.6, "e", ("key", Qt.Key_Return, "\r"))]
    return []


def _xy(d, q):
    p = d.xy(q)[0]
    return p.x(), p.y()


class Demo:
    """One drill playing itself.  No widget: ``advance`` the clock, ``paint``, then ``swapped``."""
    TRIALS = {"switch": 4, "stop": 5, "stroop": 4, "ufov": 2, "rotation": 3, "span": 1, "mot": 1, "nback": 1,
              "dropped": 1, "interval": 2, "relational": 3, "logic": 3, "flaws": 3, "assume": 3, "folding": 3, "pitch": 1, "rhythm": 1, "colour": 1}
    CAP = {"nback": 12.0}

    def __init__(self, cls, real=None):
        self.cls, self.real, self.heard = cls, real, False
        self.restart()

    def restart(self):
        self.ears = Ears(self)
        ctx = Ctx(level=self.cls.start_level, seconds=600, adaptive=False, seed=f"demo-{self.cls.id}", hz=FPS,
                  sound=self.ears, store=None, teach=False)
        self.d = self.cls(ctx)
        self.d.size = (VW, VH)
        self.t, self.done_tags, self.caps, self.pending = 0.0, set(), [], []
        self.cursor, self.cursor_from, self.cursor_at, self.keys = None, QPointF(VW * .62, VH * .7), -9.0, []
        self.queued: list = []          # clicks wait for the pointer to arrive
        self.loops = getattr(self, "loops", -1) + 1
        self.d.begin(0.0)

    # ---- sounds
    def say(self, text):
        self.caps = [c for c in self.caps if self.t - c[0] < SHOW][-2:] + [(self.t, text)]

    def later(self, dt, text):
        self.pending.append((self.t + dt, text))

    # ---- clock
    def advance(self, dt):
        self.t += min(dt, .1)
        d = self.d
        d.tick(self.t)
        for at, text in [x for x in self.pending if x[0] <= self.t]:
            self.pending.remove((at, text))
            self.say(text)
        for at, x, y in [q for q in self.queued if q[0] <= self.t]:
            self.queued.remove((at, x, y))
            d.mouse_press(x, y)
            d.release(x, y)
        if d.phase not in ("", "feedback") and not d.done:
            for when, tag, act in plan(d):
                tag = (d.n, d.phase, tag)
                if d.since >= when and tag not in self.done_tags:
                    self.done_tags.add(tag)
                    self._do(act)
        trials = self.TRIALS.get(d.id, 1)
        if d.done or d.n >= trials and d.phase != "feedback" or self.t > self.CAP.get(d.id, 24.0):
            self.restart()

    def _do(self, act):
        d = self.d
        if act[0] == "click":
            here = self.where()
            self.cursor_from, self.cursor, self.cursor_at = here, QPointF(act[1], act[2]), self.t
            self.queued.append((self.t + .3, act[1], act[2]))
        elif act[0] == "key":
            self.keys = [k for k in self.keys if self.t - k[0] < .5] + [(self.t, KEY_NAMES.get(act[1], act[2].strip().upper() or act[2]))]
            d.press(act[1], act[2])
        elif act[0] == "up":
            d.key_up(act[1])

    def where(self) -> QPointF:
        if self.cursor is None:
            return self.cursor_from
        k = min(1.0, (self.t - self.cursor_at) / .3)
        k = k * k * (3 - 2 * k)
        return self.cursor_from + (self.cursor - self.cursor_from) * k

    def swapped(self):
        self.d.swapped(self.t)

    # ---- drawing
    def paint(self, p: QPainter, w: float, h: float):
        p.save()
        p.fillRect(QRectF(0, 0, w, h), T().window())
        s = min(w / VW, h / VH)
        p.translate((w - VW * s) / 2, (h - VH * s) / 2)
        p.scale(s, s)
        p.setClipRect(QRectF(0, 0, VW, VH))
        self.d.paint(p, VW, VH)
        if self.cursor is not None and self.t - self.cursor_at < 1.6:
            pointer(p, self.where(), 30)
        p.restore()
        u = h / 200
        for at, name in self.keys:
            if self.t - at < .5:
                chip(p, QRectF(8 * u, h - 30 * u, max(26, len(name) * 9 + 14) * u, 22 * u), name, u, 1 - (self.t - at) / .5)
        live = [c for c in self.caps if self.t - c[0] < SHOW]
        for j, (at, text) in enumerate(reversed(live[-2:])):
            caption(p, w, h - (30 + 26 * j) * u, text, u, self.heard, min(1.0, (SHOW - (self.t - at)) / .4))


def chip(p, r: QRectF, text, u, k):
    c = QColor(T().text())
    c.setAlphaF(.85 * k)
    p.setPen(QPen(c, 1.2 * u))
    bg = QColor(T().window())
    bg.setAlphaF(.9 * k)
    p.setBrush(bg)
    p.drawRoundedRect(r, 5 * u, 5 * u)
    f = QFont()
    f.setPixelSize(max(9, int(12 * u)))
    f.setBold(True)
    p.setFont(f)
    p.drawText(r, Qt.AlignCenter, text)
    p.setBrush(Qt.NoBrush)


def caption(p, w, y, text, u, heard, k):
    """A speaker and what the sound is, centred near the bottom."""
    f = QFont()
    f.setPixelSize(max(9, int(12 * u)))
    p.setFont(f)
    tw = p.fontMetrics().horizontalAdvance(text)
    r = QRectF((w - tw) / 2 - 24 * u, y, tw + 34 * u, 22 * u)
    bg = QColor(T().window())
    bg.setAlphaF(.92 * k)
    line = QColor(T().text())
    line.setAlphaF(.5 * k)
    p.setPen(QPen(line, 1 * u))
    p.setBrush(bg)
    p.drawRoundedRect(r, 11 * u, 11 * u)
    ink = QColor(T().text())
    ink.setAlphaF(k)
    speaker(p, QPointF(r.x() + 12 * u, r.center().y()), 6 * u, ink, heard)
    p.setPen(ink)
    p.drawText(QRectF(r.x() + 22 * u, r.y(), tw + 6 * u, r.height()), Qt.AlignVCenter | Qt.AlignLeft, text)
    p.setBrush(Qt.NoBrush)


def speaker(p, c: QPointF, s, ink, waves):
    """A speaker; with sound waves while you can hear it, crossed out while muted."""
    body = QPolygonF([QPointF(c.x() - s, c.y() - s * .4), QPointF(c.x() - s * .45, c.y() - s * .4), QPointF(c.x() + s * .2, c.y() - s),
                      QPointF(c.x() + s * .2, c.y() + s), QPointF(c.x() - s * .45, c.y() + s * .4), QPointF(c.x() - s, c.y() + s * .4)])
    p.setPen(Qt.NoPen)
    p.setBrush(ink)
    p.drawPolygon(body)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(ink, max(1.0, s * .22), Qt.SolidLine, Qt.RoundCap))
    if waves:
        for r in (s * .55, s * 1.0):
            p.drawArc(QRectF(c.x() + s * .2 - r, c.y() - r, 2 * r, 2 * r), -45 * 16, 90 * 16)
    else:
        p.drawLine(QPointF(c.x() + s * .5, c.y() - s * .35), QPointF(c.x() + s * 1.2, c.y() + s * .35))
        p.drawLine(QPointF(c.x() + s * .5, c.y() + s * .35), QPointF(c.x() + s * 1.2, c.y() - s * .35))


def pointer(p, at: QPointF, s):
    path = QPainterPath(at)
    for dx, dy in ((0, 1.0), (.27, .76), (.46, 1.12), (.6, 1.05), (.42, .7), (.74, .7)):
        path.lineTo(at + QPointF(dx * s, dy * s))
    path.closeSubpath()
    p.fillPath(path, QColor(T().text()))
    p.setPen(QPen(QColor(T().window()), 2))
    p.drawPath(path)


class Preview(QWidget):
    """The looping preview on a drill's card.  Runs only while it's on screen; sound only while hovered."""

    def __init__(self, cls, sound=None, parent=None):
        super().__init__(parent)
        self.demo = Demo(cls, sound)
        sp = QSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        sp.setHeightForWidth(True)
        self.setSizePolicy(sp)
        self.setMouseTracking(True)
        self.setToolTip("Hover to hear it")
        self.timer = QTimer(self, interval=1000 // FPS, timeout=self._frame)
        self.painted = False

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, w):
        return int(w * VH / VW)

    def sizeHint(self):
        return QSize(320, 180)

    def resizeEvent(self, e):
        self.setFixedHeight(self.heightForWidth(self.width()))
        super().resizeEvent(e)

    def showEvent(self, _):
        self.timer.start()

    def hideEvent(self, _):
        self.timer.stop()

    def enterEvent(self, _):
        self.demo.heard = True
        self.update()

    def leaveEvent(self, _):
        self.demo.heard = False
        self.update()

    def _frame(self):
        if self.visibleRegion().isEmpty() or not self.window().isActiveWindow() and not self.demo.heard:
            return
        if not sk_moving() and not self.demo.heard:     # animations off: a still frame until you hover
            if self.painted:
                return
        self.demo.advance(1 / FPS)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing | QPainter.SmoothPixmapTransform)
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()), 8, 8)
        p.setClipPath(path)
        self.demo.paint(p, self.width(), self.height())
        p.end()
        self.painted = True
        self.demo.swapped()
