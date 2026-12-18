from __future__ import annotations

import itertools
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPen, QPolygonF

from .. import qt_ui_kit as kit
from .base import Drill, Options, T, dim, good_fill, label, panel

# ---- rotation: the 24 ways to turn a cube
ROTS = []
for perm in itertools.permutations(range(3)):
    for signs in itertools.product((1, -1), repeat=3):
        inv = sum(perm[i] > perm[j] for i in range(3) for j in range(i + 1, 3))
        if (-1) ** inv * signs[0] * signs[1] * signs[2] == 1:
            ROTS.append((perm, signs))


def _norm(cubes):
    m = [min(c[i] for c in cubes) for i in range(3)]
    return frozenset(tuple(c[i] - m[i] for i in range(3)) for c in cubes)


def _turn(cubes, rot):
    perm, s = rot
    return [tuple(s[i] * c[perm[i]] for i in range(3)) for c in cubes]


def mirror(cubes):
    return [(-x, y, z) for x, y, z in cubes]


def same_shape(a, b) -> bool:
    return any(_norm(_turn(a, r)) == _norm(b) for r in ROTS)


def make_shape(rng, n: int):
    """A snake of cubes that can't be turned into its own mirror image."""
    while True:
        cubes, d = [(0, 0, 0)], None
        while len(cubes) < n:
            if d is None or rng.random() < .45:
                axis = rng.choice([a for a in range(3) if d is None or a != d[0]])
                d = (axis, rng.choice((1, -1)))
            c = list(cubes[-1])
            c[d[0]] += d[1]
            if tuple(c) in cubes:
                break
            cubes.append(tuple(c))
        if len(cubes) == n and not same_shape(cubes, mirror(cubes)):
            return cubes


def _matrix(yaw, pitch, roll=0.0):
    cy, sy, cp, sp, cr, sr = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll)
    ry = ((cy, 0, sy), (0, 1, 0), (-sy, 0, cy))
    rx = ((1, 0, 0), (0, cp, -sp), (0, sp, cp))
    rz = ((cr, -sr, 0), (sr, cr, 0), (0, 0, 1))
    mul = lambda a, b: tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))   # noqa: E731
    return mul(rz, mul(rx, ry))


def _app(m, v):
    return tuple(sum(m[i][k] * v[k] for k in range(3)) for i in range(3))


_FACES = [((1, 0, 0), [(1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)]), ((-1, 0, 0), [(-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1)]),
          ((0, 1, 0), [(-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1)]), ((0, -1, 0), [(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)]),
          ((0, 0, 1), [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]), ((0, 0, -1), [(-1, -1, -1), (-1, 1, -1), (1, 1, -1), (1, -1, -1)])]


def draw_cubes(p, cubes, m, c: QPointF, size: float) -> None:
    """Painter's algorithm: back faces dropped, the rest drawn far to near."""
    mid = [sum(q[i] for q in cubes) / len(cubes) for i in range(3)]
    have, faces = set(cubes), []
    for q in cubes:
        depth = _app(m, [q[i] - mid[i] for i in range(3)])[2]      # whole cubes far to near: always right for a lattice
        for nrm, pts in _FACES:
            if tuple(q[i] + nrm[i] for i in range(3)) in have:
                continue
            n = _app(m, nrm)
            if n[2] <= 0.01:
                continue
            v = [_app(m, [q[i] - mid[i] + pt[i] / 2 for i in range(3)]) for pt in pts]
            light = max(0.0, n[0] * .35 - n[1] * .62 + n[2] * .55)
            faces.append((depth, light, v))
    ink, back = T().text(), T().window()
    for _, l, v in sorted(faces, key=lambda f: f[0]):
        k = .22 + .68 * min(1, l)
        col = QColor.fromRgbF(*[back.getRgbF()[i] * (1 - k) + ink.getRgbF()[i] * k for i in range(3)])
        p.setPen(QPen(back, size * .05, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(col)
        p.drawPolygon(QPolygonF([QPointF(c.x() + a[0] * size, c.y() + a[1] * size) for a in v]))
    p.setBrush(Qt.NoBrush)


class Rotation(Drill):
    id, name, group = "rotation", "Mental rotation", "Spatial"
    blurb = "Turn shapes around in your head."
    how = ["Two shapes appear, turned differently.", "Decide if they're the same shape, or mirror images of each other."]
    keys = "← same   → mirrored"
    unit, par, start_level = "level", 12, 6

    @classmethod
    def fmt(cls, v):
        return f"level {v:.0f}"

    def new_trial(self, rng, level):
        self.a = make_shape(rng, int(min(13, 6 + level // 12)))
        self.mirrored = rng.random() < .5
        self.b = mirror(self.a) if self.mirrored else list(self.a)
        yaw, pitch = rng.uniform(.35, .9), rng.uniform(.4, .7)
        self.ma = _matrix(yaw, pitch)
        ang = math.radians(min(180, 30 + level * 2.6))
        turn = rng.choice((1, -1)) * rng.uniform(.6, 1) * ang
        self.mb = _matrix(yaw + turn, pitch + (rng.choice((1, -1)) * rng.uniform(.3, .9) * ang if level >= 14 else 0),
                          rng.uniform(-1, 1) * ang if level >= 32 else 0)
        self.said = None
        self.go("ask")
        self.deadline = max(3.5, 25 * .98 ** level)

    def _say(self, mir):
        if self.phase == "ask":
            self.said = mir
            self.answer(mir == self.mirrored, rt=self.since, hold=.5 if mir == self.mirrored else 1.2)

    def key(self, k, text):
        if k in (Qt.Key_Left, Qt.Key_Right):
            self._say(k == Qt.Key_Right)

    def click(self, x, y):
        self._say(x > self.size[0] / 2)

    def draw(self, p, w, h):
        u = min(w, h) / 1000
        s = 420 * u / (len(self.a) * .5 + 1.6)
        gap = min(w * .24, 330 * u)
        draw_cubes(p, self.a, self.ma, QPointF(w / 2 - gap, h * .42), s)
        draw_cubes(p, self.b, self.mb, QPointF(w / 2 + gap, h * .42), s)
        fb = self.phase == "feedback"
        for t, x, me in (("←  same", w / 2 - 270 * u, False), ("mirrored  →", w / 2 + 20 * u, True)):
            r = QRectF(x, h * .77, 250 * u, 74 * u)
            good = fb and me == self.mirrored
            panel(p, r, good_fill() if good else T().accent(), T().danger() if fb and self.said == me and not good else T().border(), width=2)
            label(p, r, t, 26 * u, color=kit.contrast_text(good_fill()) if good else None)


# ---- folding
N = 6                                        # the sheet is a 6 x 6 grid


def fold_once(layers: dict, axis: int, k: int, low: bool) -> "dict | None":
    """Fold along the line before row/column k; ``low`` moves the part below k over.  None if it
    would hang off the other side."""
    out = {}
    vals = [pos[axis] for pos in layers.values()]
    lo, hi = min(vals), max(vals)
    if not lo < k <= hi or (low and k - lo > hi + 1 - k) or (not low and hi + 1 - k > k - lo):
        return None
    for cell, pos in layers.items():
        pos = list(pos)
        if (pos[axis] < k) == low:
            pos[axis] = 2 * k - 1 - pos[axis]
        out[cell] = tuple(pos)
    return out


def fold_puzzle(rng, folds: int, punches: int):
    while True:
        layers = {(x, y): (x, y) for x in range(N) for y in range(N)}
        steps = [set(layers.values())]
        lines = []
        for _ in range(folds):
            for _ in range(30):
                axis, k, low = rng.randrange(2), rng.randrange(1, N), rng.random() < .5
                nl = fold_once(layers, axis, k, low)
                if nl and len(set(nl.values())) >= 4:
                    layers = nl
                    lines.append((axis, k, low))
                    steps.append(set(nl.values()))
                    break
        if len(lines) < folds:
            continue
        spots = sorted(set(layers.values()))
        depth = {s: sum(v == s for v in layers.values()) for s in spots}
        deep = [s for s in spots if depth[s] >= 2]
        if len(deep) < punches:
            continue
        punch = rng.sample(deep, punches)
        holes = frozenset(c for c, pos in layers.items() if pos in punch)
        wrong: set = set()
        for _ in range(200):
            if len(wrong) >= 4:
                break
            h = set(holes)
            kind = rng.randrange(4)
            if kind == 0:
                c = rng.choice(sorted(h))
                h.remove(c)
                h.add((N - 1 - c[0], c[1]) if rng.random() < .5 else (c[0], N - 1 - c[1]))
            elif kind == 1 and len(h) > 2:
                h.remove(rng.choice(sorted(h)))
            elif kind == 2:
                c = rng.choice(sorted(h))
                h.remove(c)
                d = (c[0] + rng.choice((-1, 0, 1)), c[1] + rng.choice((-1, 0, 1)))
                if 0 <= d[0] < N and 0 <= d[1] < N:
                    h.add(d)
            else:
                f = rng.choice((lambda c: (N - 1 - c[0], c[1]), lambda c: (c[0], N - 1 - c[1]), lambda c: (c[1], c[0])))
                h = {f(c) for c in h}
            if h and frozenset(h) != holes:
                wrong.add(frozenset(h))
        if len(wrong) < 4:
            continue
        opts = [holes] + sorted(wrong, key=lambda s: sorted(s))[:4]
        rng.shuffle(opts)
        return steps, lines, punch, opts, opts.index(holes)


class Folding(Drill):
    id, name, group = "folding", "Paper folding", "Spatial"
    blurb = "Fold, punch and unfold a sheet in your head."
    how = ["The top row shows a sheet being folded, then punched through.", "Pick what it looks like unfolded."]
    keys = "1 to 5"
    unit, choices, par, start_level = "folds", 5, 4, 6

    @classmethod
    def value(cls, level):
        return 1 + level / 18

    @classmethod
    def fmt(cls, v):
        return f"{v:.1f} folds"

    def new_trial(self, rng, level):
        folds = int(min(5, 1 + level // 18))
        self.steps, self.lines, self.punch, self.options, self.right = fold_puzzle(rng, folds, 1 if level % 18 < 10 else 2)
        self.opts = Options([""] * 5, 5)
        self.said = None
        self.go("ask")
        self.deadline = max(8.0, (22 + 10 * folds) * .985 ** level)

    def _say(self, i):
        if i is not None and self.phase == "ask":
            self.said = i
            self.answer(i == self.right, rt=self.since, hold=.5 if i == self.right else 2.0)

    def key(self, k, text):
        self._say(self.opts.key(k))

    def click(self, x, y):
        self._say(self.opts.hit(x, y))

    def _sheet(self, p, r: QRectF, cells, holes=(), ghost=None):
        s = r.width() / N
        if ghost:
            p.setPen(QPen(dim(.35), 1, Qt.DashLine))
            p.drawRect(r)
        for x, y in cells:
            q = QRectF(r.x() + x * s, r.y() + y * s, s + .5, s + .5)
            p.fillRect(q, T().secondary())
        p.setPen(QPen(T().text(), 2))
        for x, y in cells:                                        # the outline of what's left
            a, b = r.x() + x * s, r.y() + y * s
            for dx, dy, l in ((-1, 0, (a, b, a, b + s)), (1, 0, (a + s, b, a + s, b + s)), (0, -1, (a, b, a + s, b)), (0, 1, (a, b + s, a + s, b + s))):
                if (x + dx, y + dy) not in cells:
                    p.drawLine(QPointF(l[0], l[1]), QPointF(l[2], l[3]))
        for x, y in holes:
            p.setBrush(T().window())
            p.setPen(QPen(T().text(), 1.5))
            p.drawEllipse(QPointF(r.x() + (x + .5) * s, r.y() + (y + .5) * s), s * .32, s * .32)
            p.setBrush(Qt.NoBrush)

    def draw(self, p, w, h):
        u = min(w, h) / 1000
        n = len(self.steps) + 1
        s = min(190 * u, (w * .94) / (n * 1.3))
        x = w / 2 - (n * s * 1.3 - .3 * s) / 2
        for i in range(n):
            r = QRectF(x + i * s * 1.3, h * .2, s, s)
            last = i == n - 1
            self._sheet(p, r, self.steps[-1 if last else i], self.punch if last else (), ghost=i > 0)
            if i < n - 1 and i < len(self.lines):                 # where the next fold goes
                axis, k, _ = self.lines[i]
                p.setPen(QPen(T().text(), 2.5, Qt.DashLine))
                t = k / N * s
                p.drawLine(*((QPointF(r.x() + t, r.y() - 8), QPointF(r.x() + t, r.bottom() + 8)) if axis == 0 else
                             (QPointF(r.x() - 8, r.y() + t), QPointF(r.right() + 8, r.y() + t))))
            label(p, QRectF(r.x(), r.bottom() + 10 * u, s, 34 * u), "punch" if last else f"fold {i + 1}" if i < n - 2 else "folded", 20 * u, color=dim())
        label(p, QRectF(0, h * .5, w, 50 * u), "Unfolded, it looks like…", 27 * u)
        s = min(180 * u, w * .94 / 6.4)
        x = w / 2 - (5 * s * 1.25 - .25 * s) / 2
        self.opts.rects = []
        fb = self.phase == "feedback"
        full = {(a, b) for a in range(N) for b in range(N)}
        for i, o in enumerate(self.options):
            r = QRectF(x + i * s * 1.25, h * .58, s, s)
            self.opts.rects.append(r)
            self._sheet(p, r, full, o)
            lit = fb and i == self.right
            bad = fb and i == self.said and not lit
            if lit or bad or (not fb and r.contains(self.mouse)):
                p.setPen(QPen(T().danger() if bad else T().text(), 5 * u))
                p.drawRect(r.adjusted(-7 * u, -7 * u, 7 * u, 7 * u))
            label(p, QRectF(r.x(), r.bottom() + 14 * u, s, 34 * u), str(i + 1), 23 * u, lit)
