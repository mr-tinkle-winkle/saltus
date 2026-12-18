"""Where drills run: one canvas, and the plan that decides what goes on it."""
from __future__ import annotations

import datetime as dt
import os
import random
import statistics
import time
import uuid

from PySide6.QtCore import QEvent, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

from .. import challenges as ch
from .. import iq
from .. import training as tr
from ..drills import CHECK, DRILLS, TRAINING
from ..drills.base import Ctx, Options, T, dim, dressed, label, panel
from . import skin as sk
from .chart import draw_curve
from .sounds import silent


class _Canvas:
    """Mixed into a GL widget (normal) or a plain one (no GL, and the tests)."""

    def setup(self, stage):
        self.stage = stage
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.NoFocus)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.stage.on_mouse(e.position().x(), e.position().y())
        e.accept()

    mouseDoubleClickEvent = mousePressEvent          # fast clicking must not lose every second click

    def mouseReleaseEvent(self, e):
        self.stage.on_release(e.position().x(), e.position().y())

    def mouseMoveEvent(self, e):
        self.stage.on_move(e.position())


class RasterCanvas(_Canvas, QWidget):
    def __init__(self, stage):
        QWidget.__init__(self)
        self.setup(stage)

    def paintEvent(self, _):
        p = QPainter(self)
        try:
            self.stage.render_to(p, self.width(), self.height())
        finally:
            p.end()
        QTimer.singleShot(0, self.stage.on_swapped)


def make_canvas(stage):
    if os.environ.get("SALTUS_RASTER") or QApplication.platformName() in ("offscreen", "minimal"):
        return RasterCanvas(stage)
    try:
        from PySide6.QtGui import QSurfaceFormat
        from PySide6.QtOpenGLWidgets import QOpenGLWidget
    except ImportError:
        return RasterCanvas(stage)

    class GLCanvas(_Canvas, QOpenGLWidget):
        def __init__(self, stage):
            QOpenGLWidget.__init__(self)
            f = QSurfaceFormat.defaultFormat()
            f.setSamples(4)
            f.setSwapInterval(1)
            self.setFormat(f)
            self.setup(stage)
            self.frameSwapped.connect(stage.on_swapped)

        def paintGL(self):
            p = QPainter(self)
            try:
                self.stage.render_to(p, self.width(), self.height())
            finally:
                p.end()                        # or one bad frame would black out every one after it
    return GLCanvas(stage)


class Leg:
    def __init__(self, drill: str, level: float, seconds: float, mode: str, key="", why="", adaptive=True, climb=False, seed=None):
        self.drill, self.level, self.seconds, self.mode, self.key, self.why = drill, level, seconds, mode, key, why
        self.adaptive, self.climb, self.seed = adaptive, climb, seed or uuid.uuid4().hex


class Plan:
    single = False                    # one drill: offer the next one
    cool = False                      # offer a cool-down afterwards
    """What to run, one leg at a time.  ``after`` sees each finished leg and returns extra summary lines."""
    title = ""
    strict = False                    # no pausing, no explanations
    auto = False                      # don't wait for a key between legs

    def __init__(self, store):
        self.store = store
        self.done: list[tuple[Leg, dict]] = []

    def next(self) -> "Leg | None": ...

    def after(self, leg: Leg, res: dict, hz: float) -> None:
        self.done.append((leg, res))

    def summary(self) -> dict:
        """{"title", "big", "sub", "rows": [(name, value, note)]}"""

    def _leg(self, drill, seconds, mode, why="") -> Leg:
        return Leg(drill, self.store.level(drill, DRILLS[drill].start_level), seconds, mode, why=why)

    def _save(self, leg, r, hz, score=None, **more):
        return self.store.add_run(drill=leg.drill, mode=leg.mode, key=leg.key, level=r["level"], value=r["value"], score=score, trials=r["trials"],
                                  correct=r["correct"], rt_ms=r["rt_ms"], hz=hz, seconds=r["seconds"], seed=leg.seed, detail=dict(r["detail"], **more))


def usable(store) -> list[str]:
    off = set(store.get("drills_off", []))
    mute = not store.get("sound", True) or silent()
    got = [d.id for d in TRAINING if d.id not in off and not (mute and d.id == "pitch")]
    return got or [d.id for d in TRAINING]


class Practice(Plan):
    """Go, sessions, the adaptive gauntlet, or one chosen drill."""

    def __init__(self, store, seconds: "float | None", mixed=False, only: "str | None" = None, first: "tuple | None" = None, rng=None):
        super().__init__(store)
        self.total, self.mixed, self.only, self.first, self.rng = seconds, mixed, only, first, rng or random.Random()
        self.auto = mixed
        self.cool = only is None and seconds != 0
        self.single = only is not None or seconds == 0
        self.title = "Adaptive gauntlet" if mixed else DRILLS[only].name if only else "Session" if seconds != 0 else "Go"
        self.spent = 0.0
        self.last = None

    def next(self):
        if self.only:
            return self._leg(self.only, 90, "practice") if not self.done else None
        if self.total == 0 and self.done:                       # a single Go
            return None
        if self.total and self.spent >= self.total - 20:
            return None
        if self.first:
            (d, why), self.first = self.first, None
        else:
            d, why = tr.pick(tr.drill_stats(self.store, usable(self.store)), self.last, self.rng, avoid=[l.drill for l, _ in self.done[-3:]])
        self.last = d
        return self._leg(d, self.rng.uniform(30, 90), "gauntlet", why) if self.mixed else self._leg(d, 90, "practice", why)

    def after(self, leg, r, hz):
        super().after(leg, r, hz)
        self.spent += r["seconds"]
        usual = [x["level"] for x in self.store.runs(leg.drill, (leg.mode,), device=self.store.device) if x["level"] is not None][-10:]
        r["usual"] = statistics.fmean(usual) if len(usual) >= 3 else None
        self._save(leg, r, hz)
        self.store.set_level(leg.drill, r["next_level"])

    def summary(self):
        rows = []
        for leg, r in self.done:
            d = DRILLS[leg.drill]
            rows.append((d.name, d.fmt(r["value"]) if r["value"] is not None else "too short to say", versus(d, r)))
        n = sum(r["trials"] for _, r in self.done)
        ok = sum(r["correct"] for _, r in self.done)
        if len(rows) == 1:
            d, r = DRILLS[self.done[0][0].drill], self.done[0][1]
            return {"title": d.name, "big": rows[0][1], "sub": rows[0][2] or f"{ok} of {n} right", "rows": facts(d, r)}
        return {"title": self.title, "big": f"{self.spent / 60:.0f} min", "sub": f"{len({l.drill for l, _ in self.done})} drills, {ok} of {n} right", "rows": rows}


def versus(d, r) -> str:
    if r.get("usual") is None or r["level"] is None:
        return ""
    diff = r["level"] - r["usual"]
    return "about your usual" if abs(diff) < 2 else "above your usual" if diff > 0 else "below your usual"


def facts(d, r) -> list:
    out = [("Right", f"{r['correct']} of {r['trials']}", "")] if not d.blocks else []
    if r["rt_ms"]:
        out.append(("Typical answer time", f"{r['rt_ms'] / 1000:.2f} s" if r["rt_ms"] > 1500 else f"{r['rt_ms']:.0f} ms", ""))
    x = r["detail"]
    if x.get("shown_ms"):
        out.append(("Flash, measured", f"{x['shown_ms']} ms", f"{x['dropped']} redone after a dropped frame" if x.get("dropped") else ""))
    if "switch_cost_ms" in x:
        out.append(("Extra time when the rule changes", f"{x['switch_cost_ms']} ms", ""))
    if "stopped" in x:
        out.append(("Stopped in time", x["stopped"], "about half is the aim"))
        if x.get("too_slow"):
            out.append(("Too slow", str(x["too_slow"]), "waiting for the ring"))
    if "typical_error" in x:
        out.append(("Typical error", d.fmt(x["typical_error"]), ""))
    if "false_alarms" in x:
        out += [("Matches caught", f"{x['hits']} of {x['hits'] + x['missed']}", ""), ("False alarms", str(x["false_alarms"]), "")]
    if "centre" in x:
        out.append(("Center / edge right", f"{x['centre']} / {x['edge']}", ""))
    return out


class Fixed(Plan):
    """A challenge or the daily."""
    strict = True

    def __init__(self, store, c: ch.Challenge, mode="challenge", key=None):
        super().__init__(store)
        self.c, self.mode, self.key = c, mode, key or c.id
        self.title = c.name if c.kind == "gauntlet" else f"{DRILLS[c.legs[0][0]].name}: {c.name}"
        self.i, self.total, self.before, self.first_try = 0, None, None, True

    def next(self):
        if self.i >= len(self.c.legs):
            return None
        d, lv, s = self.c.legs[self.i]
        self.i += 1
        return Leg(d, lv, s, "leg", self.key, adaptive=False, climb=self.c.kind == "climb", seed=f"{self.key}/{self.i}" if self.mode == "daily" else None)

    def after(self, leg, r, hz):
        super().after(leg, r, hz)
        if self.i < len(self.c.legs):
            return
        rs = [x for _, x in self.done]
        self.total = ch.score(self.c, rs)
        self.before = self.store.best(self.key, self.c.lower_better)
        self.first_try = not self.store.runs(modes=(self.mode,), key=self.key)
        one = len(rs) == 1
        self.store.add_run(drill=self.c.legs[0][0] if one else "", mode=self.mode, key=self.key, level=rs[0]["level"] if one else None,
                           value=rs[0]["value"] if one else None, score=self.total, trials=sum(x["trials"] for x in rs),
                           correct=sum(x["correct"] for x in rs), rt_ms=rs[0]["rt_ms"] if one else None, hz=hz, seconds=sum(x["seconds"] for x in rs),
                           detail={"legs": {l.drill: round(ch.leg_points(l.drill, x)) for l, x in self.done}} if not one else rs[0]["detail"])

    @property
    def is_pr(self) -> bool:
        if self.mode != "challenge" or self.total is None:
            return False
        if self.before is None:
            return True
        return self.total < self.before["score"] if self.c.lower_better else self.total > self.before["score"]

    def summary(self):
        rows = [(DRILLS[l.drill].name, f"{ch.leg_points(l.drill, r):.0f}", f"{r['correct']} of {r['trials']} right") for l, r in self.done] \
            if len(self.done) > 1 else facts(DRILLS[self.done[0][0].drill], self.done[0][1])
        if self.mode == "daily":
            sub = "Today's score" if self.first_try else "Practice run. Your first try today is the one that counts."
        elif self.total is None:
            sub = "Not enough answers to score"
        elif self.before is None:
            sub = "First PR on this device"
        elif self.is_pr:
            sub = f"{sk.current().word('pr')} The old one was {self.c.fmt(self.before['score'])}."
        else:
            sub = f"Your PR is {self.c.fmt(self.before['score'])}"
        return {"title": self.title, "big": self.c.fmt(self.total), "sub": sub, "rows": rows, "star": self.is_pr}


class Check(Plan):
    """The transfer check: four unpractised tasks, always the same length and ramp."""
    strict = True
    title = "Transfer check"

    def __init__(self, store, number: int):
        super().__init__(store)
        self.number, self.i = number, 0

    def next(self):
        if self.i >= len(CHECK):
            return None
        d = CHECK[self.i]
        self.i += 1
        return Leg(d.id, 0, d.seconds, "check", str(self.number), adaptive=False)

    def after(self, leg, r, hz):
        super().after(leg, r, hz)
        if self.i == len(CHECK):                              # all or nothing
            for l, x in self.done:
                self._save(l, x, hz, score=round(x["net"], 1))

    def summary(self):
        return {"title": self.title, "big": f"Check {self.number}", "sub": "Saved. See how it compares on the Check page.",
                "rows": [(DRILLS[l.drill].name, f"{r['net']:.0f}", f"{r['correct']} of {r['trials']} right") for l, r in self.done]}


def result(run: dict) -> dict:
    """A saved attempt's score and curve, worked out again so old ones get any later correction to the maths."""
    d = run["detail"]
    if not d.get("right") or not run.get("seed"):
        return {"iq": run["score"], "mean": d["mean"], "sd": d["sd"]}
    e = iq.estimate([c == "1" for c in d["right"]], [p["hard"] for p in iq.paper(run["seed"], d.get("form", 1))])
    return {**e, "iq": run["score"]}


class IQ(Plan):
    """The IQ-style test, for fun."""
    strict = True
    title = "IQ-style test"

    def __init__(self, store):
        super().__init__(store)
        self.given, self.when = False, ""

    @classmethod
    def past(cls, store, run: dict) -> "IQ":
        """A finished attempt, for looking at again."""
        me = cls(store)
        me.done = [(Leg("iq", 0, run["seconds"], "iq", run["key"], adaptive=False, seed=run["seed"]), run)]
        me.est = result(run)
        me.before = store.runs(modes=("iq",), key=run["key"], device=None)
        me.before = [r for r in me.before if r["ts"] < run["ts"]]
        d = dt.datetime.fromtimestamp(run["ts"])
        me.when = f"{d:%B} {d.day}, {d.year}"
        return me

    def next(self):
        if self.given:
            return None
        self.given = True
        return Leg("iq", 0, DRILLS["iq"].seconds, "iq", iq.KEY, adaptive=False)

    def after(self, leg, r, hz):
        super().after(leg, r, hz)
        self.before = self.store.runs(modes=("iq",), key=iq.KEY)
        self.est = iq.estimate([c == "1" for c in r["detail"]["right"]], [p["hard"] for p in iq.paper(leg.seed)])
        r["detail"].update(mean=self.est["mean"], sd=self.est["sd"])
        self._save(leg, r, hz, score=self.est["iq"])

    def summary(self):
        e, r = self.est, self.done[0][1]
        m, sd = e["mean"], e["sd"]
        (a, b), (c, d) = iq.spread(m, sd), iq.spread(m, sd, 2)
        all_right, secs = r["correct"] >= r["trials"], int(r["seconds"])
        sub = "You got every puzzle right, so the test ran out before you did. It can't tell how much higher you'd go." if all_right else \
            "This is below what the test can measure well, so take it lightly." if e["iq"] <= 85 else \
            "One short, unproven test can't pin down your IQ. The curve shows where it probably is."
        pc = iq.over(m, sd, 130) * 100
        rows = [("68% chance your IQ is", f"{a} to {b}", f"95% chance: {c} to {d}"),
                ("Chance it's 130 or more", f"{pc:.0f}%" if pc >= 1 else "under 1%", "about what Mensa asks for"),
                ("Right", f"{r['correct']} of {r['trials']}", f"{r['detail']['answered']} answered, {secs // 60}:{secs % 60:02d} used")]
        if self.before:
            rows.append(("First try", iq.shown(self.before[0]["score"], self.before[0]["correct"]), "the fairest one: practice raises scores"))
        return {"title": f"IQ-style test, {self.when}" if self.when else "IQ-style test: your score here", "big": iq.shown(e["iq"], r["correct"]), "sub": sub,
                "rows": rows, "curve": (m, sd, e["iq"])}


class Stage(QWidget):
    closed = Signal()
    cooldown = Signal()
    finished = Signal(object)                  # the Plan

    def __init__(self, store, sound, parent=None, clock=time.perf_counter):
        super().__init__(parent)
        self.store, self.sound, self.clock = store, sound, clock
        self.setFocusPolicy(Qt.StrongFocus)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.canvas = make_canvas(self)
        lay.addWidget(self.canvas)
        self.plan = self.leg = self.drill = None
        self.state = "idle"                    # card | run | paused | summary
        self.since = 0.0
        self.offset = 0.0
        self.mouse = QPointF(-1, -1)
        self.fade, self.fade_at, self.shot = None, 0.0, None
        self.buttons = Options([])
        self.swaps: list[float] = []
        self.retry = None
        self.back, self.back_key = None, None
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.timeout.connect(self.canvas.update)

    # ---- clock
    @property
    def now(self) -> float:
        return self.clock() - self.offset

    def screen_hz(self) -> float:
        s = self.screen()
        return float(s.refreshRate()) if s and s.refreshRate() > 20 else 60.0

    def real_hz(self) -> float:
        """What the canvas really ran at, when a smooth drill gave enough frames to tell."""
        if len(self.swaps) < 60:
            return self.screen_hz()
        gap = statistics.median(b - a for a, b in zip(self.swaps, self.swaps[1:]))
        return round(1 / gap, 1) if gap > 0 else self.screen_hz()

    # ---- running a plan
    def start(self, plan: Plan, retry=None) -> None:
        self.plan, self.retry = plan, retry
        self.offset = 0.0
        self.sound.refresh()
        self._next_leg()
        self.setFocus()

    def _grab(self):
        return self.canvas.grab() if self.isVisible() and self.store.get("animations", True) else None

    def _enter(self, state) -> None:
        shot, self.shot, self.fade = self.shot, None, None
        if (state == "run") != (self.state == "run") and self.state != "idle" and state != "idle":
            self.fade = shot or self._grab()                 # cross-fade between the theme and the plain drill screen
            self.fade_at = self.clock()
        self.state, self.since = state, self.clock()
        self.canvas.setCursor(Qt.BlankCursor if state == "run" and self.drill.id in ("stop", "switch", "nback", "rhythm") else Qt.ArrowCursor)
        self.timer.start(16)
        self.canvas.update()

    def _next_leg(self) -> None:
        self.leg = self.plan.next()
        if self.leg is None:
            return self._finish()
        l, d = self.leg, DRILLS[self.leg.drill]
        self.new_to_you = not self.store.runs(l.drill)
        content = self.store if not (self.plan.strict and getattr(self.plan, "mode", "") == "daily") else None
        self.swaps = []
        self.drill = d(Ctx(level=l.level, seconds=l.seconds, adaptive=l.adaptive, climb=l.climb, seed=l.seed, hz=self.screen_hz(), sound=self.sound,
                           store=content, teach=not self.plan.strict and self.store.get("explain", True), hunting=l.adaptive and self.new_to_you, extra={"letters": self.store.get("nback_letters", False)}))
        self._enter("card")

    def _begin(self) -> None:
        self.sound.cue("on")
        self.drill.begin(self.now)
        self._enter("run")

    def _leg_done(self) -> None:
        self.shot = self._grab()               # while there's still a drill to photograph
        d, r = self.drill, self.drill.result()
        r["next_level"] = d.level if d.id != "stop" or r["level"] is None else max(0.0, r["level"])
        self.plan.after(self.leg, r, self.real_hz() if d.smooth else self.screen_hz())
        self._next_leg()

    def _finish(self) -> None:
        if not self.plan.done:
            return self.leave()
        self.drill = None
        self.info = self.plan.summary()
        self.third = "Copy result" if getattr(self.plan, "mode", "") == "daily" else "Cool down" if self.plan.cool else None
        self._offer()
        self.copied = False
        self.sound.play("pr" if self.info.get("star") else "done")
        self._enter("summary")
        self.finished.emit(self.plan)

    def review(self, plan: Plan, retry) -> None:
        """Show a finished result again.  Nothing is saved or announced."""
        self.plan, self.retry, self.drill, self.third, self.copied = plan, retry, None, None, False
        self.info = plan.summary()
        self._offer()
        self.buttons.texts[0] = "Back"
        self._enter("summary")
        self.setFocus()

    def _close_answers(self) -> None:
        self.shot = self._grab()
        self.drill = None
        self._enter("summary")

    def _offer(self) -> None:
        """The buttons under a result.  The first is the main one: Space and Enter press it."""
        w, self.up_next = sk.current().word, None
        acts = [("done", w("done")), ("again", w("again"))]
        if self.plan.single:
            last = self.plan.done[-1][0].drill
            self.up_next = tr.pick(tr.drill_stats(self.store, usable(self.store)), last)
            if self.plan.only is None:                  # after Go, Again means this drill, not another pick
                self.retry = lambda: Practice(self.store, 0, first=(last, "again"))
            acts = [("next", "Move on"), ("again", w("again")), ("done", w("done"))]
        if isinstance(self.plan, IQ) and self.plan.done[0][1]["detail"].get("right") and self.plan.done[0][0].seed:
            acts.insert(1, ("answers", "See the answers"))
        if self.third:
            acts.append(("copy" if self.third == "Copy result" else "cool", self.third))
        self.actions = [a for a, _ in acts]
        self.buttons = Options([n for _, n in acts], len(acts))

    def _move_on(self) -> None:
        nxt = self.up_next
        self.start(Practice(self.store, 0, first=nxt), lambda: Practice(self.store, 0, first=nxt))

    def leave(self) -> None:
        """Esc.  An unfinished practice run is kept if there's enough of it to mean something."""
        d = self.drill
        if self.state in ("run", "paused") and d is not None and not self.plan.strict and d.n >= 5 and d.elapsed >= min(30, self.leg.seconds * .4):
            r = d.result()
            r["next_level"] = d.level if d.id != "stop" or r["level"] is None else max(0.0, r["level"])
            self.plan.after(self.leg, r, self.screen_hz())
            self.finished.emit(self.plan)
        self.timer.stop()
        self.state, self.drill = "idle", None
        self.closed.emit()

    # ---- frames
    def render_to(self, p: QPainter, w: int, h: int) -> None:
        p.fillRect(QRectF(0, 0, w, h), T().window())
        if self.state == "idle" or self.state in ("run", "paused", "answers") and self.drill is None:
            return
        if self.state == "answers":
            self.drill.mouse = self.mouse
            self.drill.tick(self.now)
            self.drill.paint(p, w, h)
        elif self.state == "run":                        # always the plain look: see drills/base.py
            self.drill.mouse = self.mouse
            self.drill.tick(self.now)
            if self.drill.done:
                QTimer.singleShot(0, self._done_once)
            self.drill.paint(p, w, h)
            self._hud(p, w, h)
        else:
            p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing | QPainter.SmoothPixmapTransform)
            with dressed(sk.current()) as skin:
                self._backdrop(p, w, h, skin)
                getattr(self, "_draw_" + self.state)(p, w, h, min(w, h) / 1000)
        self._cross_fade(p, w, h)

    def _cross_fade(self, p, w, h) -> None:
        if self.fade is not None:
            k = 1 - (self.clock() - self.fade_at) / .22
            if k <= 0:
                self.fade = None
            else:
                p.setOpacity(k)
                p.drawPixmap(QRectF(0, 0, w, h), self.fade, QRectF(self.fade.rect()))
                p.setOpacity(1)

    def _backdrop(self, p, w, h, skin) -> None:
        key = (w, h, skin.id, skin.v)
        if key != self.back_key:
            s = min(w / sk.W, h / sk.H) or 1
            dx, dy = (w / s - sk.W) / 2, (h / s - sk.H) / 2
            e = sk.Ext(-dx, -dy, sk.W + dx, sk.H + dy)
            self.back, self.back_key = sk.render(skin.calm(e), e, self.canvas.size(), self.devicePixelRatioF()), key
        p.drawPixmap(0, 0, self.back)
        u = min(w, h) / 1000                           # a calm sheet to read from
        c = QColor(T().window())
        c.setAlphaF(.84)
        p.setPen(Qt.NoPen)
        p.setBrush(c)
        p.drawRoundedRect(QRectF(w * .05, h * .05, w * .9, h * .91), 16 * u, 16 * u)
        p.setBrush(Qt.NoBrush)

    def _done_once(self) -> None:
        if self.state == "run" and self.drill and self.drill.done:
            self._leg_done()

    def on_swapped(self) -> None:
        if self.state != "run" or self.drill is None:
            return
        t = self.now
        self.drill.swapped(t)
        if self.drill.smooth:
            self.swaps = self.swaps[-2000:] + [t]
            if not self.timer.isActive() or not isinstance(self.canvas, RasterCanvas):
                self.canvas.update()              # straight on to the next refresh

    def _hud(self, p, w, h) -> None:
        d, u = self.drill, min(w, h) / 1000
        if d.ctx.climb:
            label(p, QRectF(w - 240 * u, 14 * u, 220 * u, 34 * u), f"{d.correct}   " + "● " * d.lives + "○ " * (3 - d.lives), 22 * u, color=dim(.7), align=Qt.AlignRight)
        else:
            f = min(1.0, d.elapsed / max(1, d.ctx.seconds)) if not d.blocks else max(0, d.i) / len(d.seq[0])
            p.fillRect(QRectF(0, 0, w, 3), T().accent())
            p.fillRect(QRectF(0, 0, w * f, 3), dim(.7))

    def _draw_card(self, p, w, h, u) -> None:
        d, l = self.drill, self.leg
        full = self.new_to_you or not self.plan.auto
        name = d.name if len(getattr(self.plan, "c", ch.GAUNTLET).legs) > 1 or not self.plan.strict else self.plan.title
        label(p, QRectF(0, h * .16, w, 80 * u), name, 58 * u, True)
        sub = l.why and l.why[0].upper() + l.why[1:] or d.blurb
        label(p, QRectF(w * .1, h * .25, w * .8, 44 * u), sub, 25 * u, color=dim(.7))
        if full:
            for i, t in enumerate(d.how):
                label(p, QRectF(w * .08, h * .35 + i * 66 * u, w * .84, 62 * u), t, 28 * u, fit=True)
        r = QRectF(w / 2 - 330 * u, h * .62, 660 * u, 70 * u)
        panel(p, r, T().surface(), T().border())
        label(p, r, d.keys, 27 * u, True, fit=True)
        if self.plan.auto and not self.new_to_you:
            left = 2.6 - (self.clock() - self.since)
            p.fillRect(QRectF(w / 2 - 200 * u, h * .75, 400 * u * max(0, left / 2.6), 4), T().text())
            if left <= 0:
                QTimer.singleShot(0, lambda: self.state == "card" and self._begin())
        else:
            label(p, QRectF(0, h * .75, w, 50 * u), sk.current().word("start"), 28 * u)
            extra = f"Starting from {d.fmt(d.value(l.level))}" if l.adaptive and not d.blocks and not self.new_to_you else ""
            if d.id == "ufov" and not extra:
                extra = f"Your screen can flash for {1000 / self.screen_hz():.1f} ms at the shortest ({self.screen_hz():.0f} Hz)"
            if d.needs_sound and not self.sound.audible:
                why = "Sound is off" if self.sound.status.startswith("on") or not self.sound.on else "Sound isn't working (see Settings)"
                extra = why + (", so the letters are shown instead" if d.id == "nback" else ". Follow the flashing circle instead" if d.id == "rhythm" else ", and this one needs it")
            label(p, QRectF(0, h * .81, w, 40 * u), extra, 21 * u, color=dim())

    def _draw_paused(self, p, w, h, u) -> None:
        label(p, QRectF(0, h * .36, w, 90 * u), "Stop here?" if self.plan.strict else "Paused", 60 * u, True)
        label(p, QRectF(0, h * .47, w, 50 * u), "The clock is still running. Leaving now throws this attempt away." if self.plan.strict else
              f"{self.drill.name}, {self.drill.correct} of {self.drill.n} right so far", 25 * u, color=dim(.7))
        self.buttons.draw(p, QRectF(w / 2 - 300 * u, h * .58, 600 * u, 72 * u), 26 * u, self.mouse)

    def _draw_summary(self, p, w, h, u) -> None:
        s = self.info
        label(p, QRectF(0, h * .1, w, 50 * u), s["title"], 30 * u, color=dim(.8))
        label(p, QRectF(0, h * .16, w, 130 * u), ("★ " if s.get("star") else "") + s["big"], 100 * u, True)
        label(p, QRectF(w * .05, h * .16 + 135 * u, w * .9, 46 * u), s["sub"], 27 * u)
        rows, top, room = s["rows"][-9:], .4, 385
        if "curve" in s:
            rows, top, room = s["rows"], .665, 150
            cw = min(w * .86, 900 * u)
            draw_curve(p, QRectF((w - cw) / 2, h * .355, cw, 290 * u), *s["curve"], 21 * u)
        bw, rh = min(w * .86, 860 * u), min(52 * u, room * u / max(1, len(rows)))
        for i, (a, b, c) in enumerate(rows):
            y = h * top + i * rh
            x = (w - bw) / 2
            p.fillRect(QRectF(x, y + rh - 1, bw, 1), T().accent())
            left, right = Qt.AlignLeft | Qt.AlignVCenter, Qt.AlignRight | Qt.AlignVCenter
            label(p, QRectF(x, y, bw * .42, rh), a, 24 * u, align=left, fit=True)
            label(p, QRectF(x + bw * .42, y, bw * .2, rh), b, 24 * u, True, align=right, fit=True)
            label(p, QRectF(x + bw * .65, y, bw * .35, rh), c, 20 * u, color=dim(.7), align=right, fit=True)
        if self.up_next:
            label(p, QRectF(0, h * .805, w, 40 * u), f"Next: {DRILLS[self.up_next[0]].name}, {self.up_next[1]}", 23 * u)
        bw = (300 if len(self.buttons.texts) == 2 else 270) * len(self.buttons.texts) * u
        self.buttons.draw(p, QRectF((w - bw) / 2, h * .86, bw, 72 * u), 25 * u, self.mouse)
        if self.copied:
            label(p, QRectF(0, h * .94, w, 36 * u), "Copied", 20 * u, color=dim(.8))

    def result_text(self) -> str:
        p = self.plan
        return f"Saltus daily {p.key}: {p.total:.0f}  (" + ", ".join(f"{DRILLS[l.drill].name} {ch.leg_points(l.drill, r):.0f}" for l, r in p.done) + ")"

    # ---- input
    def _choose(self, i) -> None:
        if i is None:
            return
        if self.state == "paused":
            self.sound.cue("back" if i else "on")
            if i == 0:
                self._resume()
            else:
                self.leave()
        elif self.state == "summary":
            act = self.actions[i]
            self.sound.cue({"next": "page", "done": "back"}.get(act, "tap"))
            if act == "next":
                self._move_on()
            elif act == "again" and self.retry:
                self.start(self.retry(), self.retry)
            elif act == "answers":
                leg, r = self.plan.done[0]
                self.drill = DRILLS["iq"].look(Ctx(level=0, seconds=1, adaptive=False, sound=self.sound), leg.seed, r["detail"])
                self._enter("answers")
            elif act == "cool":
                self.leave()
                self.cooldown.emit()
            elif act == "copy":
                QApplication.clipboard().setText(self.result_text())
                self.copied = True
            else:
                self.leave()

    def pause(self) -> None:
        if self.state != "run":
            return
        self.buttons = Options(["Carry on", "Leave"], 2)
        self.sound.cue("off")
        self._enter("paused")

    def _resume(self) -> None:
        if not self.plan.strict:
            self.offset += self.clock() - self.since
            if not self.drill.blocks and self.drill.phase != "feedback":
                self.drill.now = self.now
                self.drill._next()                     # a fresh question, not one you could study while paused
        self._enter("run")

    def _act(self, fn) -> None:
        """Pass input to the drill, with a tick if it took it without that being an answer."""
        d = self.drill
        d.now = self.now
        was = d.mark()
        fn()
        if not d.own_sounds and d.n == was[0] and d.mark() != was:
            self.sound.cue("tap")

    def on_mouse(self, x, y) -> None:
        self.mouse = QPointF(x, y)
        if self.state == "answers":
            self.drill.mouse_press(x, y)
            if self.drill.done:
                self._close_answers()
        elif self.state == "run":
            self._act(lambda: self.drill.mouse_press(x, y))
        elif self.state == "card":
            if self.clock() - self.since > .25 and not (self.plan.auto and not self.new_to_you):
                self._begin()
        else:
            self._choose(self.buttons.hit(x, y))

    def on_release(self, x, y) -> None:
        if self.state == "run":
            self.drill.now = self.now
            self.drill.release(x, y)

    def on_move(self, q) -> None:
        self.mouse = q

    def keyPressEvent(self, e) -> None:
        if e.isAutoRepeat():
            return
        k = e.key()
        if self.state == "answers":
            self.drill.press(k, e.text())
            if self.drill.done or k == Qt.Key_Escape:
                self._close_answers()
            return
        if self.state == "run":
            if k == Qt.Key_Escape:
                self.pause()
            else:
                self._act(lambda: self.drill.press(k, e.text()))
        elif self.state == "card":
            if k == Qt.Key_Escape:
                if self.plan.done and not self.plan.strict:
                    self.drill = None
                    self._finish()
                else:
                    self.sound.cue("back")
                    self.leave()
            elif k in (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter) and self.clock() - self.since > .2:
                self._begin()
        elif self.state == "paused":
            self._choose(0 if k in (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter) else 1 if k == Qt.Key_Escape else self.buttons.key(k))
        elif self.state == "summary":
            if k == Qt.Key_Escape:
                self.sound.cue("back")
                self.leave()
            elif k in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
                if self.clock() - self.since > .4:              # not the tap that ended the drill
                    self._choose(0)
            else:
                self._choose(self.buttons.key(k))

    def keyReleaseEvent(self, e) -> None:
        if self.state == "run" and not e.isAutoRepeat():
            self.drill.now = self.now
            self.drill.key_up(e.key())

    def changeEvent(self, e) -> None:
        if e.type() == QEvent.ActivationChange and not self.isActiveWindow() and self.state == "run" and self.plan and not self.plan.strict:
            self.pause()
        super().changeEvent(e)


__all__ = ["Stage", "Practice", "Fixed", "Check"]
