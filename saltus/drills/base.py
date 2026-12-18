"""What every drill shares: the clock, adaptive difficulty, feedback, scoring and drawing helpers.

A drill is drawn straight onto one canvas and knows nothing about windows.  The stage calls
  begin(now) -> then every frame: tick(now), paint(p, w, h, now), swapped(now)
and passes keys / mouse on.  ``swapped`` runs when the frame has really reached the screen, which
is what the flash timing is measured from."""
from __future__ import annotations

import statistics
from dataclasses import dataclass, field

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen

from .. import qt_ui_kit as kit
from ..training import Staircase, net_score, rng_for


@dataclass
class Ctx:
    level: float = 10.0
    seconds: float = 90.0
    adaptive: bool = True
    climb: bool = False             # challenge: harder with every hit, three misses ends it
    seed: str = "0"
    hz: float = 60.0
    sound: object = None
    store: object = None            # phrasing memory; None = plain seeded content (dailies)
    teach: bool = True              # explain mistakes
    hunting: bool = False
    extra: dict = field(default_factory=dict)


class Drill:
    id = ""
    name = ""
    group = ""
    blurb = ""                      # one line: what it trains
    how: list = []                  # what to do
    keys = ""
    unit = ""
    lower_better = False            # direction of the natural unit
    choices = 2                     # for the guessing correction
    smooth = False                  # needs every frame the monitor can show
    start_level = 8.0
    par = 20                        # net right answers a minute that earn 100 points at level 40
    blocks = False                  # whole blocks rather than trials (n-back)
    needs_sound = False
    climbable = True
    sprintable = True
    rev = 1                         # goes up when a change makes old challenge scores incomparable
    own_sounds = False              # plays its own when you press something
    cues: dict = {}                 # phase -> (is it your turn?, what the label says)
    cue_at = .014                   # where the label sits, as a share of the height
    turn_sound = False              # a sound when it becomes your turn
    tested = False                  # True: transfer check only, never trainable

    def __init__(self, ctx: Ctx):
        self.ctx = ctx
        self.stair = Staircase(6 if ctx.climb else ctx.level, ctx.adaptive and not ctx.climb, hunting=ctx.hunting)
        self.n = self.correct = 0
        self.lives = 3
        self.rts: list[float] = []
        self.phase, self.pt, self.now, self.t0 = "", 0.0, 0.0, 0.0
        self.paused = 0.0               # time spent reading explanations doesn't count
        self.done = False
        self.ok = None
        self.note = ""
        self.glow, self.say, self._hold = None, "", .6    # the last verdict shown: (ok, when, how long)
        self.deadline = 0.0             # seconds allowed for this answer (0 = no limit)
        self.mouse = QPointF(-1, -1)
        self.size = (1000.0, 1000.0)
        self.detail: dict = {}
        self._painted = False
        self.shown = False              # something of the current phase has reached the screen

    # ---- to override
    @classmethod
    def value(cls, level: float) -> float:
        """The level in the drill's natural unit."""
        return level

    @classmethod
    def fmt(cls, v: float) -> str:
        return f"{v:.0f} {cls.unit}".strip()

    def new_trial(self, rng, level: float) -> None: ...
    def step(self) -> None: ...
    def draw(self, p: QPainter, w: float, h: float) -> None: ...
    def key(self, k: int, text: str) -> None: ...
    def key_up(self, k: int) -> None: ...
    def click(self, x: float, y: float) -> None: ...
    def release(self, x: float, y: float) -> None: ...

    # ---- running
    @property
    def level(self) -> float:
        return self.stair.level

    @property
    def since(self) -> float:
        return self.now - self.pt

    @property
    def elapsed(self) -> float:
        return self.now - self.t0 - self.paused

    def begin(self, now: float) -> None:
        self.now = self.t0 = now
        self._next()

    def go(self, phase: str) -> None:
        if self.turn_sound and self.ctx.sound and self.cues.get(phase, (0,))[0] and not self.cues.get(self.phase, (0,))[0]:
            self.ctx.sound.play("on")
        self.phase, self.pt, self.shown, self._painted = phase, self.now, False, False

    def _next(self) -> None:
        over = (self.lives <= 0 or self.n >= 80) if self.ctx.climb else self.elapsed >= self.ctx.seconds
        if over and self.n:
            self.done = True
            return
        self.ok, self.note, self.deadline = None, "", 0.0
        self.new_trial(rng_for(self.ctx.seed, self.n), self.level)

    def answer(self, ok: bool, note: str = "", rt: "float | None" = None, hold: float = 0.45) -> None:
        self.n += 1
        self.correct += bool(ok)
        self.ok, self.note = bool(ok), note
        if rt is not None:
            self.rts.append(rt * 1000)
        self.stair.record(bool(ok))
        if self.ctx.climb:
            if ok:
                self.stair.level += 4
            else:
                self.lives -= 1
        self._hold = hold
        self.say = "Right" if ok else "Wrong"
        self.show(ok)
        self.go("feedback")
        if self.ctx.sound:
            self.ctx.sound.play("right" if ok else "wrong")

    def show(self, ok: bool) -> None:
        """Colour the edge of the screen.  It fades on its own, over whatever comes next."""
        self.glow = (bool(ok), self.now, max(.45, min(.9, self._hold)))

    def cue(self) -> "tuple | None":
        """(your turn?, text, share of the time left or None) for the label, or None for no label."""
        c = self.cues.get(self.phase)
        return c and (*c, None)

    @property
    def reading(self) -> bool:
        """Stopped on an explanation, waiting for the player."""
        return self.phase == "feedback" and self.ctx.teach and not self.ok and bool(self.note)

    def tick(self, now: float) -> None:
        self.now = now
        if self.done:
            return
        if self.phase == "feedback":
            if not self.reading and self.since >= self._hold:
                self._next()
            return
        if self.deadline and self.phase == "ask" and self.since >= self.deadline:
            self.timeout()
            return
        self.step()

    def timeout(self) -> None:
        self.answer(False, self.late_note(), self.deadline, hold=.8)
        self.say = "Too slow"

    def late_note(self) -> str:
        return ""

    def swapped(self, now: float) -> None:
        self.now = now
        if not self.shown and self._painted:     # (a key can change the phase between paint and swap)
            self.shown = True
            self.pt = now                 # time phases from when they became visible

    def press(self, k: int, text: str = "") -> None:
        if self.reading and k in (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter, Qt.Key_Right):
            self._resume()
        elif self.phase != "feedback" and not self.done:
            self.key(k, text)

    def mouse_press(self, x: float, y: float) -> None:
        self.mouse = QPointF(x, y)
        if self.reading:
            self._resume()
        elif self.phase != "feedback" and not self.done:
            self.click(x, y)

    def _resume(self) -> None:
        if self.since > 0.25:
            self.paused += self.since
            self._next()

    def mark(self) -> tuple:
        """Changes whenever input does something."""
        return (self.n, self.phase, *(len(getattr(self, a, ())) for a in ("given", "chosen", "typed", "taps")))

    # ---- result
    def result(self) -> dict:
        lv = self.stair.average
        wrong = self.n - self.correct
        return {"level": lv, "value": self.value(lv), "trials": self.n, "correct": self.correct,
                "rt_ms": statistics.median(self.rts) if self.rts else None,
                "seconds": round(self.elapsed, 1), "net": net_score(self.correct, wrong, self.choices),
                "detail": dict(self.detail, hits=self.correct)}

    # ---- drawing
    def paint(self, p: QPainter, w: float, h: float) -> None:
        self.size = (w, h)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing | QPainter.SmoothPixmapTransform)
        if self.phase:
            self._painted = True
            self.draw(p, w, h)
            if self.phase == "feedback":
                self.draw_feedback(p, w, h)
            elif self.deadline and self.phase == "ask":
                left = max(0.0, 1 - self.since / self.deadline)
                p.fillRect(QRectF(w * 0.3, h * 0.965, w * 0.4 * left, h * .007), T().danger() if left < .25 else dim(.8))
            if not self.tested:
                self.draw_cue(p, w, h)

    def draw_cue(self, p, w, h) -> None:
        u = min(w, h) / 1000
        if self.glow:
            ok, at, long = self.glow
            k = 1 - (self.now - at) / long
            if k > 0:
                c = QColor(good_ink() if ok else T().danger())
                c.setAlphaF(min(1.0, k * 1.6) * .9)
                e = 9 * u
                for r in ((0, 0, w, e), (0, h - e, w, e), (0, e, e, h - 2 * e), (w - e, e, e, h - 2 * e)):
                    p.fillRect(QRectF(*r), c)
        if self.phase == "feedback":
            if self.say and (self._hold >= .3 or self.reading):
                pill(p, w, h * self.cue_at, u, self.say, good_fill() if self.ok else T().danger())
            return
        c = self.cue()
        if c:
            mine, text, left = c
            pill(p, w, h * self.cue_at, u, text, lit() if mine else None)
            if left is not None:
                full = 340 * u
                p.fillRect(QRectF(w / 2 - full / 2, h * self.cue_at + 46 * u, full, 7 * u), T().surface())
                p.fillRect(QRectF(w / 2 - full / 2, h * self.cue_at + 46 * u, full * max(0.0, left), 7 * u), lit())

    def draw_feedback(self, p, w, h) -> None:
        u = min(w, h) / 1000
        if self.reading:
            box = QRectF(w / 2 - 430 * u, h - 205 * u, 860 * u, 175 * u)
            panel(p, box, T().surface(), T().outline())
            label(p, QRectF(box.x() + 24 * u, box.y() + 14 * u, box.width() - 48 * u, 110 * u), self.note, 25 * u, fit=True)
            label(p, QRectF(box.x(), box.bottom() - 44 * u, box.width(), 32 * u), "Space to continue", 18 * u, color=dim())
        elif self.tested:
            mark(p, QPointF(w / 2, h - 60 * u), 20 * u, self.ok)


# ---------------------------------------------------------------- drawing helpers

# Drills are drawn in one plain look whatever the theme, so scores stay comparable.  Screens around
# them (cue cards, summaries, charts) are drawn inside ``with dressed(skin):`` and follow the theme.
# Both are well short of black on white: hard contrast leaves after-images when things flash, and those hide what
# comes next.  "contrast" is the old pure black and white, for anyone who wants it.
PLAIN = {
    "dark": kit.Style(window="#202225", base="#26282c", surface="#2b2e32", accent="#373b40", secondary="#4b5057", border="#595f67",
                      outline="#8b919a", text="#c8cbd0", text_outline="#202225", danger="#e2716f"),
    "light": kit.Style(window="#d3d0c9", base="#cbc8c1", surface="#c6c3bb", accent="#b9b6ae", secondary="#a6a39b", border="#8c8983",
                       outline="#56544f", text="#2e2f33", text_outline="#d3d0c9", danger="#a82f35"),
    "contrast": kit.presets.dark(),
}
LIT = {"dark": "#98a1ab", "light": "#626a74"}           # big filled shapes: calmer than the text colour
GOOD_INK = {"dark": "#6fb98a", "light": "#2c7a49"}
GOOD = {"dark": "#3d6a4e", "light": "#93bd9c"}
_screen = ["dark"]
_dress: list = []


def set_screen(name: str) -> None:
    _screen[0] = name if name in PLAIN else "dark"


class dressed:
    def __init__(self, skin):
        self.skin = skin

    def __enter__(self):
        _dress.append(self.skin)
        return self.skin

    def __exit__(self, *_):
        _dress.pop()


def T():
    return kit.Theme(_dress[-1].kit_style if _dress else PLAIN[_screen[0]])


def lit() -> QColor:
    """For large areas that light up."""
    return QColor(LIT.get(_screen[0]) or T().text())


def good_fill() -> QColor:
    return QColor(GOOD.get(_screen[0]) or T().text())


def good_ink() -> QColor:
    """Green that shows up as a line."""
    return QColor(GOOD_INK.get(_screen[0], "#6fb98a"))


def is_light() -> bool:
    return _screen[0] == "light"


def blend(a, b, k: float) -> QColor:
    a, b = QColor(a), QColor(b)
    return QColor.fromRgbF(*[x * (1 - k) + y * k for x, y in zip(a.getRgbF()[:3], b.getRgbF()[:3])])


def dim(a: float = 0.55) -> QColor:
    c = QColor(T().text())
    c.setAlphaF(a)
    return c


def font(px: float, bold=False) -> QFont:
    if _dress:
        return _dress[-1].font(px, "display" if bold and px >= 16 else "body", bold=None if bold and px >= 16 else bold)
    f = QFont()
    f.setPixelSize(max(7, int(px)))
    f.setBold(bold)
    return f


def label(p, r: QRectF, s: str, px: float, bold=False, color=None, align=Qt.AlignCenter, fit=False) -> None:
    fl = int(align) | int(Qt.TextWordWrap)
    f = font(px, bold)
    while fit and f.pixelSize() > 9:
        b = QFontMetricsF(f).boundingRect(r, fl, s)
        if b.height() <= r.height() and b.width() <= r.width() + 1:
            break
        f.setPixelSize(f.pixelSize() - 1)
    p.setFont(f)
    p.setPen(QColor(color) if color is not None else T().text())
    p.drawText(r, fl, s)


def panel(p, r: QRectF, fill, line=None, radius=12.0, width=1.5) -> None:
    path = QPainterPath()
    path.addRoundedRect(r, radius, radius)
    p.fillPath(path, QColor(fill))
    if line is not None:
        p.setPen(QPen(QColor(line), width))
        p.drawPath(path)


def pill(p, w, y, u, text, fill=None) -> None:
    """The label that says whose turn it is.  Filled: yours.  Outline only: just watch."""
    r = QRectF(w / 2 - 170 * u, y, 340 * u, 38 * u)
    panel(p, r, fill or T().window(), None if fill else T().border(), radius=19 * u)
    label(p, r, text, 22 * u, bool(fill), kit.contrast_text(fill) if fill else dim(.7), fit=True)


def mark(p, c: QPointF, s: float, ok: bool) -> None:
    p.setPen(QPen(T().text() if ok else T().danger(), s * 0.22, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    if ok:
        p.drawPolyline([c + QPointF(-s * .6, 0), c + QPointF(-s * .15, s * .5), c + QPointF(s * .7, -s * .55)])
    else:
        p.drawLine(c + QPointF(-s * .5, -s * .5), c + QPointF(s * .5, s * .5))
        p.drawLine(c + QPointF(-s * .5, s * .5), c + QPointF(s * .5, -s * .5))


def cross(p, c: QPointF, s: float, color=None) -> None:
    p.setPen(QPen(color or T().text(), max(2.0, s * 0.16)))
    p.drawLine(c - QPointF(s, 0), c + QPointF(s, 0))
    p.drawLine(c - QPointF(0, s), c + QPointF(0, s))


SHAPES = ("circle", "square", "triangle", "diamond", "star", "plus")


def shape_path(kind: str, c: QPointF, r: float) -> QPainterPath:
    import math
    path = QPainterPath()
    pts = None
    if kind == "circle":
        path.addEllipse(c, r, r)
    elif kind == "square":
        path.addRect(QRectF(c.x() - r * .88, c.y() - r * .88, r * 1.76, r * 1.76))
    elif kind == "triangle":
        pts = [(math.cos(a) * r * 1.15, math.sin(a) * r * 1.15 + r * .15) for a in (-math.pi / 2, math.pi / 6, math.pi * 5 / 6)]
    elif kind == "diamond":
        pts = [(0, -r * 1.2), (r * .85, 0), (0, r * 1.2), (-r * .85, 0)]
    elif kind == "star":
        pts = [(math.cos(-math.pi / 2 + i * math.pi / 5) * r * (1.2 if i % 2 == 0 else .5),
                math.sin(-math.pi / 2 + i * math.pi / 5) * r * (1.2 if i % 2 == 0 else .5)) for i in range(10)]
    elif kind == "plus":
        a, b = r * 1.05, r * .36
        pts = [(-b, -a), (b, -a), (b, -b), (a, -b), (a, b), (b, b), (b, a), (-b, a), (-b, b), (-a, b), (-a, -b), (-b, -b)]
    if pts:
        path.moveTo(c + QPointF(*pts[0]))
        for q in pts[1:]:
            path.lineTo(c + QPointF(*q))
        path.closeSubpath()
    return path


def draw_shape(p, kind, c, r, filled=True, color=None, width=None) -> None:
    col = QColor(color) if color is not None else T().text()
    path = shape_path(kind, c, r)
    if filled:
        p.fillPath(path, col)
    else:
        p.setPen(QPen(col, width or max(2.0, r * .13)))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)


class Options:
    """Numbered answer boxes: 1..n, or click."""

    def __init__(self, texts, cols=1):
        self.texts, self.cols, self.rects = list(texts), cols, []

    def draw(self, p, area: QRectF, px: float, mouse: QPointF, right=None, chosen=None, gap=None) -> None:
        n = len(self.texts)
        rows = -(-n // self.cols)
        g = gap if gap is not None else px * 0.5
        cw, ch = (area.width() - g * (self.cols - 1)) / self.cols, (area.height() - g * (rows - 1)) / rows
        self.rects = [QRectF(area.x() + (i % self.cols) * (cw + g), area.y() + (i // self.cols) * (ch + g), cw, ch) for i in range(n)]
        for i, (r, t) in enumerate(zip(self.rects, self.texts)):
            good, bad = right == i, right is not None and chosen == i and right != i
            hover = right is None and r.contains(mouse)
            if _dress:
                ink = _dress[-1].button(p, r, float(hover), False, i == 0, False)
            else:
                fill = good_fill() if good else T().secondary() if hover else T().accent()
                panel(p, r, fill, T().danger() if bad else T().border(), width=2.5 if bad else 1.2)
                ink = kit.contrast_text(fill)
            num = QColor(ink)
            num.setAlphaF(0.6)
            label(p, QRectF(r.x() + px * .5, r.y(), px * 1.2, r.height()), str(i + 1), px * .8, color=num)
            tag = "" if right is None or r.width() < px * 14 else "Your answer" if bad else "Right answer" if good and chosen != i else "Right" if good else ""
            room = px * 5.2 if tag else 0
            if tag:
                label(p, QRectF(r.right() - room - px * .4, r.y(), room, r.height()), tag, px * .72, True,
                      T().danger() if bad else ink, Qt.AlignRight | Qt.AlignVCenter)
            label(p, QRectF(r.x() + px * 1.9, r.y() + 3, r.width() - px * 2.6 - room, r.height() - 6), t, px, color=ink,
                  align=Qt.AlignVCenter | Qt.AlignLeft, fit=True)

    def hit(self, x, y) -> "int | None":
        return next((i for i, r in enumerate(self.rects) if r.contains(QPointF(x, y))), None)

    def key(self, k) -> "int | None":
        i = k - Qt.Key_1
        return i if 0 <= i < len(self.texts) else None
