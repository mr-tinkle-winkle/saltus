"""The transfer check: four tasks the app never lets you practise.  Difficulty follows a fixed ramp
rather than your level, so every check is the same test with new questions."""
from __future__ import annotations

import random

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPen

from .base import SHAPES, Drill, Options, T, dim, draw_shape, label, panel


class Checked(Drill):
    tested, climbable, sprintable, group = True, False, False, "Check"
    seconds = 150

    def _next(self):
        self.ctx.teach = False
        self.stair.level = self.n                   # the ramp
        super()._next()


class Updating(Checked):
    id, name = "t-update", "Keeping track"
    pairs = ("nback", "span")
    blurb = "Compare with dual n-back and complex span."
    how = ["Symbols land in the boxes, one after another.", "Only the latest symbol in each box matters.", "Then you're asked for one box after another."]
    keys = "click, or 1 to 6"
    choices = 20

    def new_trial(self, rng, level):
        self.k = min(6, 3 + int(level) // 4)
        n = self.k * 2 + rng.randrange(1, 4)
        self.events = [(i, rng.choice(SHAPES)) for i in rng.sample(range(self.k), self.k)]
        while len(self.events) < n:
            b = rng.randrange(self.k)
            if b != self.events[-1][0]:
                self.events.append((b, rng.choice(SHAPES)))
        self.last = dict(self.events)
        self.ask_order = rng.sample(range(self.k), self.k)
        self.given: dict = {}
        self.i = 0
        self.go("show")

    def step(self):
        if self.phase == "show" and self.since >= 1.15:
            self.i += 1
            self.go("show" if self.i < len(self.events) else "ask")

    def _say(self, j):
        if self.phase == "ask" and j is not None:
            self.given[self.ask_order[len(self.given)]] = SHAPES[j]
            if len(self.given) == self.k:
                self.answer(self.given == self.last, hold=.6)

    def key(self, k, text):
        j = k - Qt.Key_1
        self._say(j if 0 <= j < 6 else None)

    def click(self, x, y):
        self._say(next((j for j, r in enumerate(self._pads()) if r.contains(QPointF(x, y))), None))

    def _pads(self):
        w, h = self.size
        u = min(w, h) / 1000
        return [QRectF(w / 2 + (j - 3) * 130 * u + 6 * u, h * .7, 118 * u, 118 * u) for j in range(6)]

    def draw(self, p, w, h):
        u = min(w, h) / 1000
        s = 140 * u
        cur = self.ask_order[len(self.given)] if self.phase == "ask" else None
        for i in range(self.k):
            r = QRectF(w / 2 + (i - self.k / 2) * s * 1.1 + s * .05, h * .34, s, s)
            panel(p, r, T().surface(), T().text() if i == cur else T().border(), width=4 if i == cur else 1.2)
            if self.phase == "show" and self.events[self.i][0] == i and self.since < .85:
                draw_shape(p, self.events[self.i][1], r.center(), s * .3)
            elif self.phase != "show" and i in self.given:
                draw_shape(p, self.given[i], r.center(), s * .2, color=dim(.6))
        if self.phase == "ask":
            label(p, QRectF(0, h * .57, w, 50 * u), "What was in the outlined box last?", 27 * u)
            for j, r in enumerate(self._pads()):
                panel(p, r, T().secondary() if r.contains(self.mouse) else T().accent(), T().border())
                draw_shape(p, SHAPES[j], r.center(), 34 * u)


class Search(Checked):
    id, name = "t-search", "Searching"
    pairs = ("ufov", "mot")
    blurb = "Compare with field of view and object tracking."
    how = ["One T is hidden among the L shapes.", "Click it as fast as you can."]
    keys = "click the T"
    choices, seconds = 30, 90

    def new_trial(self, rng, level):
        n = (14, 24, 34, 44)[int(level) % 4]
        cells = rng.sample([(x, y) for x in range(12) for y in range(7)], n)
        self.items = [((x + .5 + rng.uniform(-.22, .22)) / 12, (y + .5 + rng.uniform(-.22, .22)) / 7, rng.randrange(4)) for x, y in cells]
        self.said = None
        self.go("gap")

    def step(self):
        if self.phase == "gap" and self.since > .5:
            self.go("ask")

    def at(self, it):
        w, h = self.size
        return QPointF(w * .06 + it[0] * w * .88, h * .07 + it[1] * h * .86)

    def click(self, x, y):
        if self.phase == "ask":
            q = QPointF(x, y)
            i = min(range(len(self.items)), key=lambda i: (self.at(self.items[i]) - q).manhattanLength())
            self.said = i
            self.answer(i == 0, rt=self.since, hold=.3)

    def draw(self, p, w, h):
        u = min(w, h) / 1000
        if self.phase == "gap":
            draw_shape(p, "circle", QPointF(w / 2, h / 2), 5 * u)
            return
        s = 17 * u
        for i, it in enumerate(self.items):
            p.save()
            p.translate(self.at(it))
            p.rotate(it[2] * 90)
            p.setPen(QPen(T().danger() if self.phase == "feedback" and self.said == i and i else T().text(), 5 * u, Qt.SolidLine, Qt.SquareCap))
            p.drawLine(QPointF(-s, s) if i else QPointF(-s, -s), QPointF(s, s) if i else QPointF(s, -s))
            off = 0 if i == 0 else -s * .78           # the L's corner is slightly offset, so it really takes looking
            p.drawLine(QPointF(off, -s), QPointF(off, s))
            p.restore()
        if self.phase == "feedback" and not self.ok:
            draw_shape(p, "circle", self.at(self.items[0]), 34 * u, False, width=4 * u)


ATTRS = {"shape": ("circle", "square", "triangle", "diamond", "star"), "count": (1, 2, 3), "size": (.5, .75, 1.0), "fill": (0, 1, 2)}


def matrix_puzzle(rng: random.Random, moving: int):
    """A 3 x 3 grid where ``moving`` attributes follow a rule along every row.  (cells, options, right)"""
    names = rng.sample(list(ATTRS), moving)
    grid = [[{} for _ in range(3)] for _ in range(3)]
    for a, vals in ATTRS.items():
        three = list(vals) if len(vals) == 3 else rng.sample(vals, 3)
        if a not in names:
            v = 1 if a == "count" else rng.choice(three)
            rows = [[v] * 3] * 3
        else:
            rule = rng.choice(("step", "latin", "rows"))
            if a == "shape" and rule == "step":
                rule = "latin"
            if rule == "step":
                s = three if rng.random() < .5 else three[::-1]
                rows = [s] * 3
            elif rule == "rows":
                s = rng.sample(three, 3)
                rows = [[x] * 3 for x in s]
            else:
                s, d = rng.sample(three, 3), rng.choice((1, 2))
                rows = [[s[(c + r * d) % 3] for c in range(3)] for r in range(3)]
        for r in range(3):
            for c in range(3):
                grid[r][c][a] = rows[r][c]
    ans = grid[2][2]
    opts = [ans]
    guard = 0
    while len(opts) < 6:
        guard += 1
        o = dict(rng.choice(opts) if guard < 60 else ans)
        a = rng.choice(names if guard < 60 and rng.random() < .85 else list(ATTRS))
        o[a] = rng.choice([v for v in ATTRS[a] if v != o[a]])
        if o not in opts:
            opts.append(o)
    rng.shuffle(opts)
    return grid, opts, opts.index(ans)


class Matrices(Checked):
    id, name = "t-matrix", "Patterns"
    pairs = ("relational", "logic", "folding")
    blurb = "Compare with relational reasoning, logic and paper folding."
    how = ["Each row of the grid follows the same rules.", "Pick the piece that belongs in the empty corner."]
    keys = "1 to 6"
    choices, seconds = 6, 180

    def new_trial(self, rng, level):
        self.grid, self.options, self.right = matrix_puzzle(rng, min(4, 1 + int(level) // 3))
        self.opts = Options([""] * 6, 6)
        self.said = None
        self.go("ask")
        self.deadline = 60.0

    def _say(self, i):
        if i is not None and self.phase == "ask":
            self.said = i
            self.answer(i == self.right, rt=self.since, hold=.5)

    def key(self, k, text):
        self._say(self.opts.key(k))

    def click(self, x, y):
        self._say(self.opts.hit(x, y))

    def _cell(self, p, r, d):
        n = d["count"]
        rad = r.width() * (.33 if n == 1 else .2 if n == 2 else .145) * d["size"]
        for i in range(n):
            c = r.center() + QPointF((i - (n - 1) / 2) * r.width() * (.42 if n == 2 else .3), 0)
            draw_shape(p, d["shape"], c, rad, False, width=2.2)
            if d["fill"]:
                draw_shape(p, d["shape"], c, rad, True, dim(1.0 if d["fill"] == 2 else .4))

    def draw(self, p, w, h):
        u = min(w, h) / 1000
        s = 172 * u
        for r in range(3):
            for c in range(3):
                q = QRectF(w / 2 + (c - 1.5) * s + 5, h * .06 + r * s + 5, s - 10, s - 10)
                panel(p, q, T().surface(), T().border())
                if (r, c) == (2, 2):
                    label(p, q, "?", 70 * u, True, dim())
                else:
                    self._cell(p, q, self.grid[r][c])
        s = 142 * u
        self.opts.rects = []
        fb = self.phase == "feedback"
        for i, o in enumerate(self.options):
            q = QRectF(w / 2 + (i - 3) * s * 1.06 + 4, h * .68, s - 8, s - 8)
            self.opts.rects.append(q)
            lit = fb and i == self.right or not fb and q.contains(self.mouse)
            panel(p, q, T().accent(), T().danger() if fb and i == self.said != self.right else T().text() if lit else T().border(), width=4 if lit or fb and i == self.said else 1.2)
            self._cell(p, q, o)
            label(p, QRectF(q.x(), q.bottom() + 6 * u, q.width(), 32 * u), str(i + 1), 21 * u, color=dim())


NEW_RULES = [
    ("NUMBER", "odd", "even", lambda n, l: n % 2 == 0), ("NUMBER", "under 5", "over 5", lambda n, l: n > 5),
    ("LETTER", "consonant", "vowel", lambda n, l: l in "AEU"), ("LETTER", "before M", "after M", lambda n, l: l > "M"),
    ("LETTER", "straight lines", "has a curve", lambda n, l: l in "BDGPRSU"), ("NUMBER", "can't be halved twice", "can be", lambda n, l: n % 4 == 0),
    ("NUMBER", "middle: 3 to 7", "edge: 1, 2, 8, 9", lambda n, l: n in (1, 2, 8, 9)),
    ("LETTER", "closed in, like A or B", "open, like E or S", lambda n, l: l not in "ABDPR"),
    ("NUMBER", "divides by 3", "doesn't", lambda n, l: n % 3 != 0),
]


class NewRules(Checked):
    id, name = "t-rules", "New rules"
    pairs = ("switch", "stop", "stroop")
    blurb = "Compare with the three control drills."
    how = ["You get two sorting rules you haven't used in the drills.", "The word at the top says which one to use. It keeps changing.",
           "The rules themselves change every check."]
    keys = "← →"
    choices, seconds = 2, 120

    def __init__(self, ctx):
        super().__init__(ctx)
        r = random.Random(f"{ctx.seed}/rules")
        nums, lets = [x for x in NEW_RULES if x[0] == "NUMBER"], [x for x in NEW_RULES if x[0] == "LETTER"]
        self.rules = [r.choice(nums), r.choice(lets)]
        self.intro = True

    def new_trial(self, rng, level):
        self.rule = rng.choice(self.rules)
        self.num, self.let = rng.choice([1, 2, 3, 4, 6, 7, 8, 9]), rng.choice("ABDEGKPRSTUZ")
        self.gap = .3
        self.go("rules" if self.intro else "gap")

    def step(self):
        if self.phase == "gap" and self.since >= self.gap:
            self.deadline = max(1.1, 3.2 - .05 * self.n)
            self.go("ask")

    def _say(self, right):
        if self.phase == "rules":
            if self.since > .6:
                self.paused += self.since
                self.intro = False
                self.go("gap")
        elif self.phase == "ask":
            ok = self.rule[3](self.num, self.let) == right
            self.answer(ok, rt=self.since, hold=.12 if ok else .5)

    def key(self, k, text):
        if k in (Qt.Key_Left, Qt.Key_Right) or self.phase == "rules":
            self._say(k == Qt.Key_Right)

    def click(self, x, y):
        self._say(x > self.size[0] / 2)

    def draw(self, p, w, h):
        u = min(w, h) / 1000
        if self.phase == "rules":
            label(p, QRectF(0, h * .2, w, 60 * u), "Learn these two rules", 38 * u, True)
            for i, r in enumerate(self.rules):
                q = QRectF(w / 2 - 400 * u, h * (.34 + .17 * i), 800 * u, 130 * u)
                panel(p, q, T().surface(), T().border())
                label(p, QRectF(q.x(), q.y() + 8 * u, q.width(), 50 * u), r[0], 30 * u, True)
                label(p, QRectF(q.x() + 20 * u, q.y() + 62 * u, 370 * u, 50 * u), f"←  {r[1]}", 25 * u, align=Qt.AlignLeft | Qt.AlignVCenter, fit=True)
                label(p, QRectF(q.x() + 410 * u, q.y() + 62 * u, 370 * u, 50 * u), f"{r[2]}  →", 25 * u, align=Qt.AlignRight | Qt.AlignVCenter, fit=True)
            label(p, QRectF(0, h * .74, w, 50 * u), "Press any key when you have them", 24 * u, color=dim())
        elif self.phase != "gap":
            label(p, QRectF(0, h * .2, w, 80 * u), self.rule[0], 52 * u, True)
            label(p, QRectF(0, h * .36, w, 240 * u), f"{self.let}{self.num}", 170 * u, True)

    def draw_feedback(self, p, w, h):
        if not self.ok:
            super().draw_feedback(p, w, h)
