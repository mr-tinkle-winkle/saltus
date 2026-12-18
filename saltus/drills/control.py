from __future__ import annotations

import statistics

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPen

from .base import Drill, T, dim, draw_shape, is_light, label, lit, panel


class RuleSwitch(Drill):
    id, name, group = "switch", "Rule switch", "Control"
    blurb = "Change how you sort without slowing down."
    how = ["Sort each shape left or right, using the rule written above it.", "The rule keeps changing. Read it every time."]
    keys = "← →"
    unit, lower_better, par, start_level, rev = "ms", True, 45, 10, 2
    RULES = {"SHAPE": ("circle", "square"), "FILL": ("solid", "hollow"), "SIZE": ("small", "big"), "COUNT": ("one", "two")}

    @classmethod
    def value(cls, level):
        return max(300.0, 3000 * .967 ** level)

    def __init__(self, ctx):
        super().__init__(ctx)
        self.rule = None
        self.times = {True: [], False: []}

    def new_trial(self, rng, level):
        rules = list(self.RULES)[:2 + (level >= 15) + (level >= 32)]
        prev = self.rule
        self.switched = prev is not None and (prev not in rules or rng.random() < .45)
        self.rule = rng.choice([r for r in rules if r != prev]) if self.switched or prev is None else prev
        self.card = {r: rng.random() < .5 for r in self.RULES}
        self.gap = rng.uniform(.25, .45)
        self.go("gap")

    def step(self):
        if self.phase == "gap" and self.since >= self.gap:
            self.deadline = self.value(self.level) / 1000
            self.go("ask")

    def _say(self, right):
        if self.phase == "ask":
            rt, ok = self.since, right == self.card[self.rule]
            if ok:
                self.times[self.switched].append(rt * 1000)
            self.answer(ok, rt=rt, hold=.15 if ok else .6)

    def key(self, k, text):
        if k in (Qt.Key_Left, Qt.Key_Right):
            self._say(k == Qt.Key_Right)

    def click(self, x, y):
        self._say(x > self.size[0] / 2)

    def draw(self, p, w, h):
        u = min(w, h) / 1000
        if self.phase == "gap":
            return
        label(p, QRectF(0, h * .2, w, 80 * u), self.rule, 54 * u, True)
        c = self.card
        r = (112 if c["SIZE"] else 62) * u
        n = 2 if c["COUNT"] else 1
        for i in range(n):
            x = w / 2 + (i - (n - 1) / 2) * 260 * u
            draw_shape(p, "square" if c["SHAPE"] else "circle", QPointF(x, h * .48), r, not c["FILL"], width=9 * u, color=lit())
        wrong = self.phase == "feedback" and not self.ok
        a, b = self.RULES[self.rule]
        for t, x, hit in ((f"←  {a}", w / 2 - 330 * u, not c[self.rule]), (f"{b}  →", w / 2 + 110 * u, c[self.rule])):
            label(p, QRectF(x, h * .74, 220 * u, 50 * u), t, 28 * u, wrong and hit, T().text() if wrong and hit else dim(.75))

    def draw_feedback(self, p, w, h):
        if not self.ok:
            super().draw_feedback(p, w, h)

    def result(self):
        r = super().result()
        a, b = self.times[True], self.times[False]
        if len(a) > 2 and len(b) > 2:
            r["detail"]["switch_cost_ms"] = round(statistics.median(a) - statistics.median(b))
        return r


class StopSignal(Drill):
    id, name, group = "stop", "Stop signal", "Control"
    blurb = "Cancel a move you've already started."
    rev = 2
    how = ["Press the way the arrow points right away. Never wait to see if a ring is coming: most arrows don't get one.",
           "If a ring does pop up, try to stop your finger before it presses.",
           "The ring is late on purpose, so it will beat you about half the time. That isn't a mistake."]
    cue_at = 2.0                    # off the screen: the words go in the middle here
    WARM = 8                        # arrows with no rings, to find your own speed
    keys = "← →"
    unit, lower_better, smooth, climbable, sprintable, start_level, par = "ms", True, True, False, False, 40, 1

    @classmethod
    def value(cls, level):
        return 450 - 3.5 * level

    def __init__(self, ctx):
        super().__init__(ctx)
        self.ssd, self.ssds, self.go_rt, self.stops, self.go_miss = .2, [], [], [0, 0], 0
        self.queue: list = [False] * self.WARM
        self.limit, self.late = .8, 0

    def new_trial(self, rng, level):
        if self.n == self.WARM:
            # Slower than this is waiting for the ring, which would make the score meaningless
            if self.go_rt:
                self.limit = max(.42, min(.7, statistics.median(self.go_rt) * 1.4))
            self.go_rt, self.go_miss = [], 0
            self.ssd = max(.1, self.limit / 1.4 - .25)
        if not self.queue:                               # exactly 2 in every 8, never predictable
            self.queue = [True] * 2 + [False] * 6
            rng.shuffle(self.queue)
        self.stop, self.right = self.queue.pop(), rng.random() < .5
        self.wait = rng.uniform(.45, .95)
        self.ring = False
        self.go("fix")

    def step(self):
        if self.phase == "fix" and self.since >= self.wait:
            self.go("arrow")
        elif self.phase == "arrow":
            if self.stop and not self.ring and self.since >= self.ssd:
                self.ring = True
            if self.since >= 1.1:
                self._end(None)

    def _end(self, said):
        rt = self.since
        if self.stop:
            ok = said is None
            self.ssds.append(self.ssd)
            self.stops[0] += ok
            self.stops[1] += 1
            self.ssd = min(self.limit - .05, self.ssd + .035) if ok else max(.03, self.ssd - .035)
        else:
            ok = said == self.right
            if ok:
                self.go_rt.append(rt)
            else:
                self.go_miss += 1
            if ok and rt > self.limit:
                ok, self.late = False, self.late + 1
        self.n += 1
        self.correct += ok
        beaten = self.stop and not ok
        if not beaten:
            self.show(ok)
        self.say = ("Stopped" if ok else "The ring won that one" if self.ring else "Pressed before the ring") if self.stop else \
            "" if ok else "Too slow. Don't wait for the ring" if said is None or said == self.right else "Wrong way"
        self.ok, self.note, self._hold = ok, "", .12 if ok and not self.stop else .5 if self.stop else .7
        self.go("feedback")
        if self.ctx.sound:
            self.ctx.sound.play("tap" if beaten else "right" if ok else "wrong")

    def key(self, k, text):
        if self.phase == "arrow" and k in (Qt.Key_Left, Qt.Key_Right):
            self._end(k == Qt.Key_Right)

    def click(self, x, y):
        if self.phase == "arrow":
            self._end(x > self.size[0] / 2)

    def draw(self, p, w, h):
        u, c = min(w, h) / 1000, QPointF(w / 2, h / 2)
        if self.phase == "fix":
            draw_shape(p, "circle", c, 7 * u)
            return
        fb = self.phase == "feedback"
        bad = fb and not self.ok and not self.stop
        s, d = 80 * u, 1 if self.right else -1
        p.setPen(QPen(T().danger() if bad else T().text(), 22 * u, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawLine(c - QPointF(s * d, 0), c + QPointF(s * d, 0))
        p.drawPolyline([c + QPointF(s * .2 * d, -s * .7), c + QPointF(s * d, 0), c + QPointF(s * .2 * d, s * .7)])
        if self.ring:
            draw_shape(p, "circle", c, 165 * u, False, width=16 * u)
        if fb and self.say:
            label(p, QRectF(0, h * .72, w, 50 * u), self.say, 28 * u, True, dim(.85) if self.ok or self.stop else T().danger())
        elif self.n < self.WARM:
            label(p, QRectF(0, h * .72, w, 50 * u), "Warming up: no rings yet", 24 * u, color=dim(.6))

    def draw_feedback(self, p, w, h): ...

    def ssrt(self) -> "float | None":
        """How long it takes you to cancel: the go time at the point you stop half of them, minus the delay."""
        if len(self.ssds) < 4 or len(self.go_rt) < 8:
            return None
        rts = sorted(self.go_rt + [1.1] * self.go_miss)
        missed = 1 - self.stops[0] / self.stops[1]
        at = rts[min(len(rts) - 1, int(missed * len(rts)))]
        return max(50.0, (at - statistics.fmean(self.ssds)) * 1000)

    def result(self):
        r = super().result()
        v = self.ssrt()
        r["value"] = v
        r["level"] = None if v is None else (450 - v) / 3.5
        r["rt_ms"] = statistics.median(self.go_rt) * 1000 if self.go_rt else None
        r["net"] = 0 if v is None else max(0.0, min(1.5, (450 - v) / 200))
        r["detail"].update(too_slow=self.late, stopped=f"{self.stops[0]}/{self.stops[1]}")
        return r


class ColourClash(Drill):
    id, name, group = "stroop", "Color clash", "Control"
    blurb = "Ignore the word and answer with the ink."
    how = ["Name the COLOR the word is printed in, not what it says.", "If the word is in a box, do the opposite: go by what it says."]
    keys = "D F J K"
    unit, lower_better, choices, par, start_level = "ms", True, 4, 36, 10
    COLS = (("RED", "#e5484d"), ("GREEN", "#35b568"), ("BLUE", "#3f8cff"), ("YELLOW", "#f2c231"))

    @classmethod
    def value(cls, level):
        return max(350.0, 3400 * .967 ** level)

    def new_trial(self, rng, level):
        self.word = rng.randrange(4)
        self.ink = rng.choice([i for i in range(4) if i != self.word]) if rng.random() < .8 else self.word
        self.boxed = level >= 20 and rng.random() < .3
        self.gap = rng.uniform(.25, .45)
        self.said = None
        self.go("gap")

    def step(self):
        if self.phase == "gap" and self.since >= self.gap:
            self.deadline = self.value(self.level) / 1000
            self.go("ask")

    def _say(self, i):
        if self.phase == "ask":
            self.said = i
            ok = i == (self.word if self.boxed else self.ink)
            self.answer(ok, rt=self.since, hold=.15 if ok else .6)

    def key(self, k, text):
        i = "dfjk".find(text.lower()) if text else -1
        if i >= 0:
            self._say(i)

    def _pads(self):
        w, h = self.size
        u = min(w, h) / 1000
        return [QRectF(w / 2 + (i - 2) * 190 * u + 8 * u, h * .74, 174 * u, 92 * u) for i in range(4)]

    def click(self, x, y):
        for i, r in enumerate(self._pads()):
            if r.contains(QPointF(x, y)):
                self._say(i)

    def draw(self, p, w, h):
        u = min(w, h) / 1000
        right = (self.word if self.boxed else self.ink) if self.phase == "feedback" else None
        for i, r in enumerate(self._pads()):
            panel(p, r, self.COLS[i][1], T().text() if right == i else None, width=5)
            label(p, r, "DFJK"[i], 34 * u, True, "#000000")
        if self.phase == "gap":
            return
        r = QRectF(w / 2 - 250 * u, h * .38, 500 * u, 150 * u)
        if self.boxed or is_light():
            panel(p, r, "#2b2e32" if is_light() else T().surface(), ("#98a1ab" if is_light() else T().text()) if self.boxed else None, width=9 * u if is_light() else 5 * u)
        label(p, r, self.COLS[self.word][0], 100 * u, True, self.COLS[self.ink][1])

    def draw_feedback(self, p, w, h):
        if not self.ok:
            super().draw_feedback(p, w, h)
