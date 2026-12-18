"""Copy it back as exactly as you can.  All four share one idea: you see or hear something, give it
back, and it counts if the error is inside a margin that shrinks as you improve."""
from __future__ import annotations

import math
import statistics

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPen

from .base import Drill, T, dim, draw_shape, label, lit, panel


class Reproduce(Drill):
    group = "Precision"
    lower_better, choices, par, start_level = True, 4, 9, 8
    sprintable = False
    base, rate = 40.0, 0.97

    def __init__(self, ctx):
        super().__init__(ctx)
        self.errors: list[float] = []

    @classmethod
    def value(cls, level):
        return cls.base * cls.rate ** level

    def judge(self, err: float, signed: str, hold=1.3) -> None:
        self.margin = self.value(self.level)
        self.errors.append(err)
        self.verdict = signed
        self.answer(err <= self.margin, hold=hold)
        self.say = "Right" if self.ok else "Not close enough"

    def verdict_text(self, p, w, h, y=.84):
        u = min(w, h) / 1000
        label(p, QRectF(0, h * y, w, 50 * u), self.verdict, 32 * u, True)
        label(p, QRectF(0, h * y + 46 * u, w, 36 * u), f"needed to be within {self.fmt(self.margin)}", 20 * u, color=dim())

    def draw_feedback(self, p, w, h): ...

    def result(self):
        r = super().result()
        if self.errors:
            r["detail"]["typical_error"] = round(statistics.median(self.errors), 2)
        return r


class Interval(Reproduce):
    id, name = "interval", "Time sense"
    cues = {"wait": (False, "Watch"), "show": (False, "Watch"), "blank": (False, "Watch"), "ready": (True, "Your turn"), "hold": (True, "Your turn")}
    blurb = "Feel exactly how long something lasted."
    how = ["A circle fills in for a while. Feel how long it lasts.", "Then hold space, or the mouse button, for the same length.",
           "Try not to count."]
    keys = "hold space"
    unit, base, rate = "%", 40.0, .973

    @classmethod
    def fmt(cls, v):
        return f"±{v:.0f}%" if v >= 10 else f"±{v:.1f}%"

    def new_trial(self, rng, level):
        self.want = rng.uniform(.5, min(5.0, 1.4 + level / 18))
        self.wait = rng.uniform(.5, 1.0)
        self.go("wait")

    def step(self):
        if self.phase == "wait" and self.since >= self.wait:
            self.go("show")
        elif self.phase == "show" and self.shown and self.since >= self.want:
            self.want = self.since                    # what was really on screen
            self.go("blank")
        elif self.phase == "blank" and self.since >= .6:
            self.go("ready")

    def _down(self):
        if self.phase == "ready":
            self.go("hold")
            self.start = self.now

    def _up(self):
        if self.phase == "hold":
            got = self.now - self.start
            e = (got / self.want - 1) * 100
            self.judge(abs(e), f"{abs(e):.0f}% too {'long' if e > 0 else 'short'}  ({got:.2f} s, it was {self.want:.2f} s)")

    def key(self, k, text):
        if k == Qt.Key_Space:
            self._down()

    def key_up(self, k):
        if k == Qt.Key_Space:
            self._up()

    def click(self, x, y):
        self._down()

    def release(self, x, y):
        self._up()

    def draw(self, p, w, h):
        u, c = min(w, h) / 1000, QPointF(w / 2, h * .43)
        on = self.phase in ("show", "hold")
        draw_shape(p, "circle", c, 120 * u, on, lit() if on else T().border(), 3 * u)
        t = {"show": "Feel this", "ready": "Now hold space for as long", "hold": "Holding"}.get(self.phase)
        if t:
            label(p, QRectF(0, h * .66, w, 50 * u), t, 28 * u, color=dim(.8))
        if self.phase == "feedback":
            self.verdict_text(p, w, h, .66)


class Pitch(Reproduce):
    id, name = "pitch", "Pitch memory"
    cues = {"ready": (False, "Listen"), "listen": (False, "Listen"), "noise": (False, "Listen"), "find": (True, "Your turn")}
    blurb = "Hold a note in your head and find it again."
    how = ["Listen to the note.", "Move the mouse and click to hear other notes. Right is higher.", "Press Enter when it matches."]
    keys = "click to hear, Enter to confirm"
    unit, base, rate, needs_sound, par = "cents", 320.0, .963, True, 5
    own_sounds = True

    @classmethod
    def fmt(cls, v):
        return f"±{v:.0f} cents"

    def new_trial(self, rng, level):
        self.f = 220 * 2 ** rng.uniform(0, 1.6)
        self.off = rng.uniform(-450, 450)                 # so the middle of the bar is never the answer
        self.noise = [220 * 2 ** rng.uniform(0, 1.6) for _ in range(min(5, int(max(0, level - 18) // 9)))]
        self.x, self.heard, self.i = None, 0, 0
        self.go("ready")                   # lets the sound before it die away

    def play(self, f, dur=.7):
        if self.ctx.sound:
            self.ctx.sound.tone(f, dur)

    def swapped(self, now):
        first = not self.shown
        super().swapped(now)
        if first and self.shown and self.phase == "listen":
            self.play(self.f, 1.0)

    def step(self):
        if self.phase == "ready" and self.since >= .7:
            self.go("listen")
        elif self.phase == "listen" and self.since >= 1.9:
            self.go("noise")
        elif self.phase == "noise":
            if self.i < len(self.noise):
                if self.since >= self.i * .42:
                    self.play(self.noise[self.i], .3)
                    self.i += 1
            elif self.since >= len(self.noise) * .42 + .5:
                self.go("find")

    def _bar(self):
        w, h = self.size
        return QRectF(w * .12, h * .42, w * .76, h * .14)

    def cents(self, x):
        b = self._bar()
        return ((min(max(x, b.left()), b.right()) - b.center().x()) / b.width()) * 1500 - self.off

    def click(self, x, y):
        if self.phase == "find":
            self.x = x
            self.heard += 1
            self.play(self.f * 2 ** (self.cents(x) / 1200))

    def key(self, k, text):
        if self.phase == "find" and k in (Qt.Key_Return, Qt.Key_Enter) and self.x is not None:
            c = self.cents(self.x)
            self.judge(abs(c), f"{abs(c):.0f} cents too {'high' if c > 0 else 'low'}")
        elif self.phase == "find" and self.x is not None and k in (Qt.Key_Left, Qt.Key_Right):
            self.x += (1 if k == Qt.Key_Right else -1) * self._bar().width() / 1500 * 5
            self.play(self.f * 2 ** (self.cents(self.x) / 1200), .4)

    def draw(self, p, w, h):
        u, b = min(w, h) / 1000, self._bar()
        if self.phase in ("ready", "listen", "noise"):
            label(p, QRectF(0, h * .4, w, 90 * u), "Remember this note" if self.phase != "noise" else "Ignore these" if self.noise else "", 36 * u)
            return
        panel(p, b, T().surface(), T().border())
        fb = self.phase == "feedback"
        if not fb and b.contains(self.mouse):
            p.fillRect(QRectF(self.mouse.x() - 1, b.y(), 2, b.height()), dim(.5))
        if self.x is not None:
            p.fillRect(QRectF(self.x - 3 * u, b.y(), 6 * u, b.height()), T().text() if not fb or self.ok else T().danger())
        label(p, QRectF(b.x(), b.bottom() + 10 * u, b.width(), 36 * u), "lower", 21 * u, color=dim(), align=Qt.AlignLeft)
        label(p, QRectF(b.x(), b.bottom() + 10 * u, b.width(), 36 * u), "higher", 21 * u, color=dim(), align=Qt.AlignRight)
        if fb:
            x = b.center().x() + self.off / 1500 * b.width()
            p.setPen(QPen(T().text(), 3 * u, Qt.DashLine))
            p.drawLine(QPointF(x, b.y() - 22 * u), QPointF(x, b.bottom() + 22 * u))
            self.verdict_text(p, w, h, .68)
        else:
            label(p, QRectF(0, h * .3, w, 60 * u), "Find the note", 32 * u, True)
            label(p, QRectF(0, h * .68, w, 50 * u), "Click to hear. Arrow keys nudge. Enter when it matches.", 23 * u, color=dim())


class Rhythm(Reproduce):
    id, name = "rhythm", "Rhythm memory"
    cues = {"ready": (False, "Listen"), "listen": (False, "Listen"), "tap": (True, "Your turn")}
    blurb = "Catch a pattern by ear and tap it straight back."
    how = ["Listen to the taps. The circle flashes along.", "Tap the same rhythm back on space.", "Only the gaps between taps count, so start whenever you like."]
    keys = "tap space"
    LEAD = .3                       # silence before the first tap, so a sleeping sound card doesn't swallow it
    needs_sound = own_sounds = True
    unit, base, rate = "ms", 150.0, .974

    @classmethod
    def fmt(cls, v):
        return f"±{v:.0f} ms"

    def new_trial(self, rng, level):
        n = int(min(9, 3 + level // 14))
        unit = rng.uniform(.17, .25)
        while True:
            gaps = [rng.choice((1, 1, 2, 2, 3, 4) if level >= 10 else (1, 2, 2, 3)) for _ in range(n)]
            if len(set(gaps)) > 1:
                break
        self.times = [0.0]
        for g in gaps:
            self.times.append(self.times[-1] + g * unit)
        self.taps: list[float] = []
        if self.ctx.sound:
            self.ctx.sound.ready_clicks([t + self.LEAD for t in self.times])
        self.go("ready")

    def step(self):
        if self.phase == "ready" and self.since >= .8:
            self.go("listen")
            if self.ctx.sound:
                self.ctx.sound.play_clicks()
        elif self.phase == "listen" and self.since >= self.times[-1] + self.LEAD + .6:
            self.go("tap")
        elif self.phase == "tap" and self.taps and self.now - self.taps[-1] > 2.5:
            self.judge(999, "Too few taps")

    def _tap(self):
        if self.phase != "tap":
            return
        self.taps.append(self.now)
        if self.ctx.sound:
            self.ctx.sound.beat()
        if len(self.taps) == len(self.times):
            want = [b - a for a, b in zip(self.times, self.times[1:])]
            got = [b - a for a, b in zip(self.taps, self.taps[1:])]
            e = statistics.fmean(abs(a - b) for a, b in zip(want, got)) * 1000
            drift = (sum(got) / sum(want) - 1) * 100
            self.judge(e, f"{e:.0f} ms off per gap" + (f", {'dragging' if drift > 0 else 'rushing'} {abs(drift):.0f}%" if abs(drift) > 4 else ""))

    def key(self, k, text):
        if k == Qt.Key_Space:
            self._tap()

    def click(self, x, y):
        self._tap()

    def draw(self, p, w, h):
        u, c = min(w, h) / 1000, QPointF(w / 2, h * .4)
        on = self.phase == "listen" and any(0 <= self.since - t - self.LEAD < .12 for t in self.times) or \
            self.phase == "tap" and self.taps and self.now - self.taps[-1] < .09
        draw_shape(p, "circle", c, 105 * u, on, lit() if on else T().border(), 3 * u)
        if self.phase in ("listen", "ready", "tap"):
            label(p, QRectF(0, h * .6, w, 50 * u), f"Your turn  ({len(self.taps)}/{len(self.times)})" if self.phase == "tap" else "Listen", 28 * u, color=dim(.8))
        elif self.phase == "feedback":
            span = self.times[-1] * 1.25
            for row, (name, ts) in enumerate((("pattern", self.times), ("you", [t - self.taps[0] for t in self.taps] if self.taps else []))):
                y = h * (.6 + row * .06)
                label(p, QRectF(w * .12, y - 18 * u, w * .1, 36 * u), name, 19 * u, color=dim(), align=Qt.AlignVCenter | Qt.AlignLeft)
                for t in ts:
                    draw_shape(p, "circle", QPointF(w * .24 + min(1.0, t / span) * w * .6, y), 9 * u, row == 0 or self.ok)
            self.verdict_text(p, w, h, .74)


def lab(c: QColor) -> tuple:
    """sRGB -> OKLab x 100."""
    r, g, b = (x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in (c.redF(), c.greenF(), c.blueF()))
    l_ = (.4122214708 * r + .5363325363 * g + .0514459889 * b) ** (1 / 3)
    m = (.2119034982 * r + .6806995451 * g + .1073969566 * b) ** (1 / 3)
    s = (.0883024619 * r + .2817188376 * g + .6299787005 * b) ** (1 / 3)
    return (100 * (.2104542553 * l_ + .7936177850 * m - .0040720468 * s), 100 * (1.9779984951 * l_ - 2.4285922050 * m + .4505937099 * s),
            100 * (.0259040371 * l_ + .7827717662 * m - .8086757660 * s))


class ColourMemory(Reproduce):
    id, name = "colour", "Color memory"
    cues = {"show": (False, "Watch"), "blank": (False, "Watch"), "find": (True, "Your turn")}
    blurb = "Remember a color precisely enough to pick it out again."
    how = ["Look at the colors.", "One empty box gets outlined. Find the color that was there on the chart.", "Click to choose, then press Enter."]
    keys = "click, then Enter"
    unit, base, rate, par = "off", 26.0, .972, 5

    @classmethod
    def fmt(cls, v):
        return f"±{v:.1f}"

    _img = None

    @staticmethod
    def at(x, y) -> QColor:
        """The chart: hue across, dark to light down."""
        return QColor.fromHslF(min(.9999, max(0, x)), .72, .9 - .75 * min(1, max(0, y)))

    @classmethod
    def chart(cls):
        if cls._img is None:
            im = QImage(180, 60, QImage.Format_RGB32)
            for y in range(60):
                for x in range(180):
                    im.setPixelColor(x, y, cls.at((x + .5) / 180, (y + .5) / 60))
            cls._img = im
        return cls._img

    def new_trial(self, rng, level):
        self.k = int(min(6, 1 + level // 16))
        self.cols = []
        while len(self.cols) < self.k:
            q = (rng.random(), rng.uniform(.12, .88))
            if all(math.dist(lab(self.at(*q)), lab(self.at(*o))) > 12 for o in self.cols):
                self.cols.append(q)
        self.t_i = rng.randrange(self.k)
        self.got = None
        self.delay = 1.0 + min(3.0, level / 20)
        self.go("show")

    def step(self):
        if self.phase == "show" and self.since >= 1.0 + .5 * self.k:
            self.go("blank")
        elif self.phase == "blank" and self.since >= self.delay:
            self.go("find")

    def _map(self):
        w, h = self.size
        return QRectF(w * .14, h * .42, w * .72, h * .36)

    def click(self, x, y):
        m = self._map()
        if self.phase == "find" and m.contains(QPointF(x, y)):
            self.got = ((x - m.x()) / m.width(), (y - m.y()) / m.height())

    def key(self, k, text):
        if self.phase == "find" and self.got and k in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            a, b = lab(self.at(*self.cols[self.t_i])), lab(self.at(*self.got))
            e = math.dist(a, b)
            lean = [] if e < 2 else ["too light" if b[0] - a[0] > e * .6 else "too dark" if a[0] - b[0] > e * .6 else "the hue drifted"]
            self.judge(e, f"{e:.1f} off" + (f", {lean[0]}" if lean else ""), hold=1.8)

    def draw(self, p, w, h):
        u = min(w, h) / 1000
        s = 150 * u
        for i, q in enumerate(self.cols):
            r = QRectF(w / 2 + (i - self.k / 2) * s * 1.15 + s * .075, h * .16, s, s)
            mine = i == self.t_i
            if self.phase in ("show", "feedback") and (self.phase == "show" or mine):
                panel(p, r, self.at(*q))
            elif self.phase == "find":
                panel(p, r, self.at(*self.got) if mine and self.got else T().window(), T().text() if mine else T().border(), width=4 if mine else 1.2)
            if self.phase == "feedback" and mine:
                panel(p, QRectF(r.center().x(), r.y(), s / 2, s), self.at(*self.got), radius=0)
        if self.phase in ("find", "feedback"):
            m = self._map()
            p.drawImage(m, self.chart())
            for q, ok in (((self.got, False),) if self.got else ()) + (((self.cols[self.t_i], True),) if self.phase == "feedback" else ()):
                c = QPointF(m.x() + q[0] * m.width(), m.y() + q[1] * m.height())
                draw_shape(p, "circle", c, 13 * u, False, "#000000", 6 * u)
                draw_shape(p, "circle", c, 13 * u, False, "#ffffff", 2.5 * u)
                if ok:
                    draw_shape(p, "circle", c, 4 * u, True, "#ffffff")
            if self.phase == "find":
                label(p, QRectF(0, h * .82, w, 50 * u), "Enter to confirm" if self.got else "Find the missing color", 26 * u, color=dim(.8))
            else:
                self.verdict_text(p, w, h, .81)
