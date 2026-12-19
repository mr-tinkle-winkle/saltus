from __future__ import annotations

import math
import statistics

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPen

from .base import lit, Drill, T, cross, dim, draw_shape, label


class FieldOfView(Drill):
    rev = 4
    id, name, group = "ufov", "Field of view", "Vision"
    cues = {"fix": (False, "Look at the middle"), "flash": (False, "Look at the middle"), "mask": (False, "Ignore the blots"),
            "arrow": (True, "Your turn"), "where": (True, "Your turn")}
    blurb = "Take in the center and the edge of your vision in one glance."
    how = ["Keep your eyes on the cross.", "An arrow flashes in the middle while one of the faint rings around it fills in.",
           "Then every ring fills in. That means nothing: it just wipes the after-image.",
           "Answer which way the arrow pointed, then click where the circle was."]
    keys = "← → for the arrow, then click the spoke"
    unit, lower_better, choices, smooth, par, start_level = "ms", True, 16, True, 16, 10
    sprintable = False
    RINGS = (0.38, 0.66, 0.93)
    DOT, BLOT, MASK = 21, 48, .45   # the blots are over twice the dot's size, so a small eye movement can't slide its after-image out

    @classmethod
    def value(cls, level):
        return 500 * 0.95 ** level

    @classmethod
    def fmt(cls, v):
        return f"{v:.0f} ms" if v >= 20 else f"{v:.1f} ms"

    def __init__(self, ctx):
        super().__init__(ctx)
        self.actual, self.voids, self.redone, self.again = [], 0, False, False
        self.gaps, self.last = [], None

    @property
    def frame(self) -> float:
        """Milliseconds a frame really takes here.  A 500 Hz screen doesn't mean 500 drawn frames a second."""
        return max(1000 / self.ctx.hz, statistics.median(self.gaps) if len(self.gaps) >= 20 else 0)

    def new_trial(self, rng, level):
        self.ms = max(1000 / self.ctx.hz, self.value(level))
        self.right = rng.random() < .5
        self.spoke = rng.randrange(8)
        self.ring = rng.randrange(3) if level >= 10 else rng.randrange(2)
        self.wait = rng.uniform(0.7, 1.3)
        self.redone = self.again = False
        self.said = None
        self.picked = None
        self.t_on = None
        self.go("fix")

    def at(self, spoke, ring):
        w, h = self.size
        a = -math.pi / 2 + spoke * math.pi / 4
        ry = h * 0.43 * self.RINGS[ring]
        rx = min(w * 0.46, h * 0.75) * self.RINGS[ring]
        return QPointF(w / 2 + math.cos(a) * rx, h / 2 + math.sin(a) * ry)

    def step(self):
        if self.phase == "fix" and self.since >= self.wait:
            self.go("flash")
        elif self.phase == "mask" and self.since >= self.MASK:
            if self.again:                     # only now, so the spoiled flash is wiped as thoroughly as any other
                self.again = False
                self.spoke = (self.spoke + 3) % 8
                self.right = not self.right
                self.go("fix")
            else:
                self.go("arrow")

    def swapped(self, now):
        first = not self.shown
        super().swapped(now)
        if self.last is not None and self.phase in ("fix", "mask"):
            self.gaps = self.gaps[-59:] + [(now - self.last) * 1000]
        self.last = now
        if not self.shown:
            return
        if self.phase == "flash":
            if first:
                self.t_on = now
            # leave on the frame that lands closest to the wanted duration
            if (now - self.t_on) * 1000 + 1.5 * self.frame >= self.ms:
                self.go("mask")
        elif self.phase == "mask" and first and self.t_on is not None:
            got = (now - self.t_on) * 1000
            if got > self.ms + 2.5 * self.frame + 4 and not self.redone and self.voids < 3 + self.n / 4:
                self.voids += 1            # a dropped frame showed it for too long: do it again, uncounted
                self.redone = self.again = True         # once only: never keep someone waiting for a perfect frame
                return
            self.actual.append(got)

    def key(self, k, text):
        if self.phase == "arrow" and k in (Qt.Key_Left, Qt.Key_Right):
            self.said = k == Qt.Key_Right
            self.go("where")
        elif self.phase == "where":
            i = "wedcxzaq".find(text.lower()) if text else -1
            if i >= 0:
                self.pick(i)

    def click(self, x, y):
        w, h = self.size
        if self.phase == "arrow":
            self.said = x > w / 2
            self.go("where")
        elif self.phase == "where":
            dx, dy = (x - w / 2) / min(w * 0.46, h * 0.75), (y - h / 2) / (h * 0.43)
            if math.hypot(dx, dy) > 0.12:
                self.pick(round((math.atan2(dy, dx) + math.pi / 2) / (math.pi / 4)) % 8)

    def pick(self, i):
        self.picked = i
        a, b = self.said == self.right, i == self.spoke
        self.detail["centre"] = self.detail.get("centre", 0) + a
        self.detail["edge"] = self.detail.get("edge", 0) + b
        self.answer(a and b, hold=0.8)

    def arrow(self, p, c, s, right, col=None):
        d = 1 if right else -1
        p.setPen(QPen(col or T().text(), s * .28, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawLine(c - QPointF(s * d, 0), c + QPointF(s * d, 0))
        p.drawPolyline([c + QPointF(s * .2 * d, -s * .7), c + QPointF(s * d, 0), c + QPointF(s * .2 * d, s * .7)])

    def draw(self, p, w, h):
        c, u = QPointF(w / 2, h / 2), min(w, h) / 1000
        ph = self.phase
        if ph in ("fix", "flash"):             # every place the dot can be, and where the blots will land
            for s in range(8):
                for r in range(3):
                    draw_shape(p, "circle", self.at(s, r), self.BLOT * u, False, T().accent(), 2 * u)
        if ph == "fix":
            cross(p, c, 16 * u)
        elif ph == "flash":
            self.arrow(p, c, 26 * u, self.right, lit())
            draw_shape(p, "circle", self.at(self.spoke, self.ring), self.DOT * u, True, lit())
        elif ph == "mask":
            # as bright as the flash, or its after-image would show through.  The same blot on every spot, so there's nothing in it to mistake for the answer
            draw_shape(p, "circle", c, 62 * u, True, lit())
            for s in range(8):
                for r in range(3):
                    draw_shape(p, "circle", self.at(s, r), self.BLOT * u, True, lit())
        elif ph == "arrow":
            label(p, QRectF(0, h * .3, w, 50 * u), "Which way did the arrow point?", 28 * u)
            self.arrow(p, c - QPointF(110 * u, 0), 34 * u, False)
            self.arrow(p, c + QPointF(110 * u, 0), 34 * u, True)
        else:
            fb = ph == "feedback"
            for s in range(8):
                far, near = self.at(s, 2), self.at(s, 0)
                hot = not fb and self._near(s)
                p.setPen(QPen(T().text() if hot else T().border(), (5 if hot else 2) * u, Qt.SolidLine, Qt.RoundCap))
                p.drawLine(c + (near - c) * .5, far)
            if fb:
                draw_shape(p, "circle", self.at(self.spoke, self.ring), 21 * u)
                if self.picked != self.spoke:
                    draw_shape(p, "circle", self.at(self.picked, self.ring), 21 * u, False, T().danger())
                self.arrow(p, c, 26 * u, self.right, T().text() if self.said == self.right else T().danger())
            else:
                label(p, QRectF(w / 2 - 60 * u, h / 2 - 20 * u, 120 * u, 40 * u), "Where?", 24 * u)

    def _near(self, s):
        w, h = self.size
        if self.mouse.x() < 0:
            return False
        dx, dy = (self.mouse.x() - w / 2) / min(w * 0.46, h * 0.75), (self.mouse.y() - h / 2) / (h * 0.43)
        return math.hypot(dx, dy) > .12 and round((math.atan2(dy, dx) + math.pi / 2) / (math.pi / 4)) % 8 == s

    def result(self):
        r = super().result()
        # never claim a shorter flash than the screen could show
        r["value"] = max(r["value"], 1000 / self.ctx.hz)
        r["detail"].update(dropped=self.voids, shown_ms=round(statistics.median(self.actual), 2) if self.actual else None)
        return r


class ObjectTracking(Drill):
    id, name, group = "mot", "Object tracking", "Vision"
    cues = {"mark": (False, "Watch"), "move": (False, "Keep following them"), "pick": (True, "Your turn")}
    turn_sound = True
    blurb = "Follow several moving dots at once."
    how = ["Some dots blink at the start. Those are yours.", "They all turn identical and move around. Don't lose track.",
           "When they stop, click the ones you were following."]
    keys = "click the dots"
    unit, choices, smooth, par, start_level = "dots", 8, True, 6, 8
    sprintable = False

    @classmethod
    def value(cls, level):
        return min(9.0, 2 + level / 14)

    @classmethod
    def fmt(cls, v):
        return f"{v:.1f} dots"

    def new_trial(self, rng, level):
        self.k = int(min(9, 2 + level // 14))
        self.total = max(8, 2 * self.k + 2)
        self.speed = 0.17 + 0.012 * (level % 14) + 0.012 * (level // 14)
        self.pos, self.vel = [], []
        while len(self.pos) < self.total:
            q = (rng.uniform(.06, 1.34), rng.uniform(.06, .94))
            if all(math.dist(q, o) > .11 for o in self.pos):
                self.pos.append(q)
                a = rng.uniform(0, math.tau)
                self.vel.append((math.cos(a) * self.speed, math.sin(a) * self.speed))
        self.rng = rng
        self.mine = set(range(self.k))
        self.chosen: set = set()
        self.sim = 0.0
        self.go("mark")

    def _move(self, dt):
        for i, ((x, y), (vx, vy)) in enumerate(zip(self.pos, self.vel)):
            x, y = x + vx * dt, y + vy * dt
            if not .04 < x < 1.36:
                vx = abs(vx) if x < .7 else -abs(vx)
            if not .04 < y < .96:
                vy = abs(vy) if y < .5 else -abs(vy)
            if self.rng.random() < .6 * dt:
                a = math.atan2(vy, vx) + self.rng.uniform(-1.2, 1.2)
                vx, vy = math.cos(a) * self.speed, math.sin(a) * self.speed
            self.pos[i], self.vel[i] = (x, y), (vx, vy)
        for i in range(self.total):                       # keep them from overlapping
            for j in range(i):
                (ax, ay), (bx, by) = self.pos[i], self.pos[j]
                d = math.hypot(ax - bx, ay - by)
                if 0 < d < .06:
                    nx, ny = (ax - bx) / d, (ay - by) / d
                    self.vel[i] = (nx * self.speed, ny * self.speed)
                    self.vel[j] = (-nx * self.speed, -ny * self.speed)

    def step(self):
        if self.phase == "mark" and self.since >= 2.0:
            self.go("move")
            self.sim = 0.0
        elif self.phase == "move":
            # fixed steps, so a seed moves the same way on every monitor
            while self.sim + 1 / 240 <= min(self.since, 5.0):
                self._move(1 / 240)
                self.sim += 1 / 240
            if self.since >= 5.0:
                self.go("pick")

    def xy(self, q):
        w, h = self.size
        s = min(h * .9, w * .95 / 1.4)
        return QPointF(w / 2 + (q[0] - .7) * s, h / 2 + (q[1] - .5) * s), s

    def click(self, x, y):
        if self.phase != "pick":
            return
        d, i = min((math.hypot(self.xy(q)[0].x() - x, self.xy(q)[0].y() - y), i) for i, q in enumerate(self.pos))
        if d < self.xy((0, 0))[1] * .05:
            self.chosen ^= {i}
            if len(self.chosen) == self.k:
                hit = len(self.chosen & self.mine)
                self.detail["dots_kept"] = self.detail.get("dots_kept", 0) + hit
                self.detail["dots_total"] = self.detail.get("dots_total", 0) + self.k
                self.answer(hit == self.k, hold=1.1)

    def draw(self, p, w, h):
        c, s = self.xy((.7, .5))
        u = min(w, h) / 1000
        p.setPen(QPen(T().border(), 1.5))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(QRectF(c.x() - .7 * s, c.y() - .5 * s, 1.4 * s, s), 14, 14)
        # between frames, draw where the dots are right now rather than at the last whole step
        lag = min(self.since, 5.0) - self.sim if self.phase == "move" else 0
        for i, (q, v) in enumerate(zip(self.pos, self.vel)):
            at = self.xy((q[0] + v[0] * lag, q[1] + v[1] * lag))[0]
            lit = self.phase == "mark" and i in self.mine and int(self.since * 5) % 2 == 0
            on = i in self.chosen
            draw_shape(p, "circle", at, .024 * s, True, T().text() if lit or on else T().border())
            if self.phase == "feedback" and (i in self.mine or on):
                draw_shape(p, "circle", at, .036 * s, False, T().text() if i in self.mine else T().danger(), 3 * u)
            elif on or (self.phase == "mark" and i in self.mine):
                draw_shape(p, "circle", at, .034 * s, False, T().text(), 2 * u)
        if self.phase in ("mark", "pick"):
            t = f"Follow these {self.k}" if self.phase == "mark" else f"Click your {self.k}  ({len(self.chosen)}/{self.k})"
            label(p, QRectF(0, c.y() - .5 * s + 8 * u, w, 40 * u), t, 24 * u, color=dim(.8))
