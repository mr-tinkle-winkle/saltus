"""The IQ-style test on screen: 35 puzzles you can move around in, one clock.  See saltus/iq.py."""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPen

from .. import iq
from .. import qt_ui_kit as kit
from .base import Drill, T, blend, dim, draw_shape, good_fill, good_ink, label, lit, panel, pill

SEGS = [((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1)), ((-1, -1), (1, 1)), ((1, -1), (-1, 1)), ((0, -1), (0, 1)), ((-1, 0), (1, 0))]


def draw_cell(p, r: QRectF, v: dict) -> None:
    c, s = r.center(), r.width()
    if v.get("back"):
        p.fillRect(r.adjusted(2, 2, -2, -2), blend(T().surface(), lit(), (0, .28, .6)[v["back"]]))
    ink, w = T().text(), max(1.6, s * .022)
    if "shape" in v:
        rad = s * (.11, .17, .24)[v["size"]]
        draw_shape(p, v["shape"], c, rad, True, (T().surface(), lit(), ink)[v["fill"]])
        draw_shape(p, v["shape"], c, rad, False, ink, w)
    if "ang" in v:
        a, n = math.radians(v["ang"] * 45 - 90), s * .25
        d, q = QPointF(math.cos(a), math.sin(a)), QPointF(-math.sin(a), math.cos(a))
        p.setPen(QPen(ink, w * 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawLine(c - d * n, c + d * n)
        p.drawPolyline([c + d * n * .35 + q * n * .5, c + d * n, c + d * n * .35 - q * n * .5])
    if "pips" in v:
        for i in range(v["pips"]):
            draw_shape(p, "circle", c + QPointF((i % 3 - 1) * s * .17, (i // 3 - 1) * s * .17), s * .052, True, ink)
    if "segs" in v:
        n = s * .22
        p.setPen(QPen(ink, w * 1.7, Qt.SolidLine, Qt.RoundCap))
        for i in v["segs"]:
            (x0, y0), (x1, y1) = SEGS[i]
            p.drawLine(c + QPointF(x0 * n, y0 * n), c + QPointF(x1 * n, y1 * n))
    ring = [(0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)]
    for ch, rad in (("ring", .075), ("dot", .042)):
        if ch in v:
            x, y = ring[v[ch]]
            draw_shape(p, "circle", c + QPointF(x * s * .385, y * s * .385), s * rad, ch == "dot", ink, w)


class IQTest(Drill):
    id, name, group = "iq", "IQ-style test", "For fun"
    tested, climbable, sprintable = True, False, False
    blurb = f"For fun. {iq.COUNT} puzzles, {iq.MINUTES} minutes, getting harder."
    how = ["Each grid follows rules across its rows. Pick the piece that belongs in the empty corner.",
           "Rules can be about one part of the picture or several at once, and sometimes two pictures combine into the third.",
           "Skip anything you like and come back to it. Guess if you're stuck: wrong answers cost nothing.",
           "Find a quiet spot first. There's no pausing, and leaving early throws the attempt away."]
    keys = "1 to 6    ← → to move    Enter to finish"
    seconds = iq.MINUTES * 60
    own_sounds = True
    looking = False                 # going back over a finished attempt

    def begin(self, now):
        self.now = self.t0 = now
        self.paper = iq.paper(self.ctx.seed)
        self.given: list = [None] * iq.COUNT
        self.i, self.asked, self.move_at = 0, False, None
        self.go("ask")

    @classmethod
    def look(cls, ctx, seed, detail: dict) -> "IQTest":
        d = cls(ctx)
        form = detail.get("form", 1)
        d.paper, d.looking = iq.paper(seed, form), True
        d.marks = [c == "1" for c in detail["right"]]
        d.given = detail.get("given") or [q["right"] if ok else None for q, ok in zip(d.paper, d.marks)]
        d.kept = "given" in detail
        d.asked, d.move_at = False, None
        d.i = d.marks.index(False) if False in d.marks else 0
        d.go("ask")
        return d

    def tick(self, now):
        self.now = now
        if self.done or self.looking:
            return
        if self.elapsed >= self.ctx.seconds:
            return self._hand_in()
        if self.move_at and now >= self.move_at:
            self._to(self.i + 1)

    def _hand_in(self):
        self.marks = [g == q["right"] for g, q in zip(self.given, self.paper)]
        self.n, self.correct, self.done = iq.COUNT, sum(self.marks), True

    def _to(self, i):
        self.i, self.asked, self.move_at = max(0, min(iq.COUNT - 1, i)), False, None

    def _tap(self, name="tap"):
        if self.ctx.sound:
            self.ctx.sound.play(name)

    def _pick(self, k):
        if 0 <= k < 6 and not self.move_at and not self.looking:
            self.given[self.i], self.asked = k, False
            self._tap()
            if self.i < iq.COUNT - 1:
                self.move_at = self.now + .3           # long enough to see what you chose

    def _finish(self):
        if self.looking:
            self.done = True
            return
        if self.elapsed < 1:
            return
        if self.asked:
            self._hand_in()
        else:
            self.asked, self.move_at = True, None
            self._tap()

    def key(self, k, text):
        if k in (Qt.Key_Left, Qt.Key_Right):
            self._to(self.i + (1 if k == Qt.Key_Right else -1))
            self._tap()
        elif k in (Qt.Key_Return, Qt.Key_Enter):
            self._finish()
        else:
            self._pick(k - Qt.Key_1)

    def click(self, x, y):
        q, g = QPointF(x, y), self._where()
        for i, r in enumerate(g["nav"]):
            if r.contains(q):
                self._to(i)
                return self._tap()
        if g["end"].contains(q):
            return self._finish()
        for i, r in enumerate(g["opts"]):
            if r.contains(q):
                return self._pick(i)

    def _where(self) -> dict:
        w, h = self.size
        u = min(w / 1250, h / 1000)
        x, y, s = w / 2 - 590 * u, h / 2 - 385 * u, 218 * u
        ox, o = w / 2 + 144 * u, 218 * u
        nw = min(34 * u, (w - 240 * u) / iq.COUNT)
        nx = w / 2 - (nw * iq.COUNT + 170 * u) / 2
        return {"u": u, "grid": [[QRectF(x + c * s + 4 * u, y + r * s + 4 * u, s - 8 * u, s - 8 * u) for c in range(3)] for r in range(3)],
                "opts": [QRectF(ox + i % 2 * (o + 32 * u), y + i // 2 * s + 4 * u, o - 8 * u, s - 8 * u) for i in range(6)],
                "nav": [QRectF(nx + i * nw + 1.5 * u, h / 2 + 385 * u, nw - 3 * u, 40 * u) for i in range(iq.COUNT)],
                "end": QRectF(nx + nw * iq.COUNT + 20 * u, h / 2 + 380 * u, 150 * u, 50 * u)}

    def draw(self, p, w, h):
        g = self._where()
        u, q = g["u"], self.paper[self.i]
        left = 0 if self.looking else max(0, math.ceil(self.ctx.seconds - self.elapsed))
        top = h / 2 - 460 * u
        label(p, QRectF(g["grid"][0][0].x(), top, 500 * u, 50 * u), f"Puzzle {self.i + 1} of {iq.COUNT}", 27 * u, True, align=Qt.AlignLeft | Qt.AlignVCenter)
        if self.looking:
            return self._draw_answer(p, w, h, g)
        label(p, QRectF(g["opts"][1].right() - 300 * u, top, 300 * u, 50 * u), f"{left // 60}:{left % 60:02d}", 30 * u, True,
              T().danger() if left <= 60 else None, Qt.AlignRight | Qt.AlignVCenter)
        for r in range(3):
            for c in range(3):
                b = g["grid"][r][c]
                last = (r, c) == (2, 2)
                panel(p, b, T().surface(), lit() if last else T().border(), 8 * u, 3 * u if last else 1.2)
                if not last:
                    draw_cell(p, b, q["grid"][r][c])
                elif self.given[self.i] is None:
                    label(p, b, "?", 80 * u, True, dim(.6))
                else:
                    draw_cell(p, b, q["options"][self.given[self.i]])
        for i, (b, o) in enumerate(zip(g["opts"], q["options"])):
            mine, hot = self.given[self.i] == i, b.contains(self.mouse)
            panel(p, b, T().surface(), T().text() if mine or hot else T().border(), 8 * u, 5 * u if mine else 2.5 * u if hot else 1.2)
            draw_cell(p, b, o)
            label(p, QRectF(b.x() - 28 * u, b.y(), 24 * u, 30 * u), str(i + 1), 20 * u, mine, None if mine else dim(.65))
        for i, b in enumerate(g["nav"]):
            done = self.given[i] is not None
            panel(p, b, lit() if done else T().surface(), T().text() if i == self.i else T().border(), 5 * u, 3 * u if i == self.i else 1)
            label(p, b, str(i + 1), 14 * u, i == self.i, T().window() if done else dim(.75))
        e = g["end"]
        panel(p, e, lit() if self.asked else T().accent(), T().outline() if e.contains(self.mouse) else T().border(), 10 * u)
        label(p, e, "Yes, finish" if self.asked else "Finish", 22 * u, True, T().window() if self.asked else None)
        if self.asked:
            k = self.given.count(None)
            pill(p, w, h / 2 + 318 * u, u, f"{k} unanswered. Finish?" if k else "Finish now?", lit())

    def _draw_answer(self, p, w, h, g) -> None:
        u, q, mine, ok = g["u"], self.paper[self.i], self.given[self.i], self.marks[self.i]
        top = h / 2 - 460 * u
        said = "Right" if ok else "Not answered" if mine is None and self.kept else "Wrong"
        label(p, QRectF(g["opts"][1].right() - 400 * u, top, 400 * u, 50 * u), said, 30 * u, True, good_ink() if ok else T().danger(), Qt.AlignRight | Qt.AlignVCenter)
        for r in range(3):
            for c in range(3):
                b, last = g["grid"][r][c], (r, c) == (2, 2)
                panel(p, b, T().surface(), good_ink() if last else T().border(), 8 * u, 4 * u if last else 1.2)
                draw_cell(p, b, q["grid"][r][c])
        for i, (b, o) in enumerate(zip(g["opts"], q["options"])):
            best = i == q["right"]
            panel(p, b, T().surface(), good_ink() if best else T().danger() if i == mine else T().border(), 8 * u, 5 * u if best or i == mine else 1.2)
            draw_cell(p, b, o)
            label(p, QRectF(b.x() - 28 * u, b.y(), 24 * u, 30 * u), str(i + 1), 20 * u, best or i == mine, good_ink() if best else T().danger() if i == mine else dim(.65))
        why = " ".join(iq.explain(q))
        if not ok and mine is not None:
            why += "  " + iq.slip(q, mine)
        elif not ok and not self.kept:
            why += "  (This attempt is from before your choices were saved.)"
        x = g["grid"][0][0].x()
        label(p, QRectF(x, h / 2 + 282 * u, g["opts"][1].right() - x, 92 * u), why, 25 * u, fit=True)
        for i, b in enumerate(g["nav"]):
            panel(p, b, good_fill() if self.marks[i] else T().danger(), T().text() if i == self.i else None, 5 * u, 3 * u)
            label(p, b, str(i + 1), 14 * u, i == self.i, kit.contrast_text(good_fill() if self.marks[i] else T().danger()))
        e = g["end"]
        panel(p, e, T().accent(), T().outline() if e.contains(self.mouse) else T().border(), 10 * u)
        label(p, e, "Back", 22 * u, True)

    def draw_feedback(self, p, w, h): ...

    def result(self):
        return {"level": None, "value": None, "trials": iq.COUNT, "correct": self.correct, "rt_ms": None, "seconds": round(self.elapsed, 1),
                "net": self.correct, "detail": {"right": "".join("1" if m else "0" for m in self.marks), "answered": iq.COUNT - self.given.count(None),
                           "given": self.given, "form": 2}}
