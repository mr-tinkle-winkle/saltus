"""The history chart.  Black and white like the rest of the app, so lines are told apart by dash and
marker shape, never by shade alone.  One step across is one run: a burst of runs on one evening
stays readable, and the dates along the bottom say when."""
from __future__ import annotations

import datetime as dt
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QFontMetricsF, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from ..drills.base import T, dim, draw_shape, dressed, font, label, panel
from . import skin as sk

STYLES = [(Qt.SolidLine, "circle", True, 1.0), (Qt.DashLine, "diamond", False, .75), (Qt.DotLine, "triangle", False, .75), (Qt.DashDotLine, "square", False, .75)]


def ticks(lo, hi, n=5):
    span = hi - lo or 1
    raw = span / n
    mag = 10 ** math.floor(math.log10(raw))
    step = next(s * mag for s in (1, 2, 2.5, 5, 10) if s * mag >= raw)
    a = math.ceil(lo / step - 1e-9)
    return [k * step for k in range(a, int(math.floor(hi / step + 1e-9)) + 1)]


class Chart(QWidget):
    """series: [{"name", "points": [(ts, value, {"star": bool, "note": str})]}]"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self.setMinimumHeight(260)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.series, self.fmt, self.lower, self.empty = [], str, False, "Nothing here yet."
        self.spots, self.hover = [], None

    def set_data(self, series, fmt=str, lower_better=False, empty="Nothing here yet."):
        self.series = [s for s in series if s["points"]]
        self.fmt, self.lower, self.empty, self.hover = fmt, lower_better, empty, None
        self.update()

    def mouseMoveEvent(self, e):
        q = e.position()
        near = min(self.spots, key=lambda s: abs(s[0].x() - q.x()) * 2 + abs(s[0].y() - q.y()), default=None)
        self.hover = near if near and abs(near[0].x() - q.x()) < 40 else None
        self.update()

    def leaveEvent(self, _):
        self.hover = None
        self.update()

    def paintEvent(self, _):
        with dressed(sk.current()):
            self._paint()

    def _paint(self):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        w, h = self.width(), self.height()
        self.spots = []
        if not self.series:
            label(p, QRectF(20, 0, w - 40, h), self.empty, 15, color=dim())
            return
        vals = [v for s in self.series for _, v, _ in s["points"]]
        lo, hi = min(vals), max(vals)
        pad = (hi - lo) * .12 or abs(hi) * .15 or 1
        lo, hi = max(0, lo - pad) if lo >= 0 else lo - pad, hi + pad
        ys = ticks(lo, hi)
        fm = QFontMetricsF(font(12))
        left = max(fm.horizontalAdvance(self.fmt(y)) for y in ys) + 18
        top = 34 if len(self.series) > 1 else 26
        r = QRectF(left, top, w - left - 22, h - top - 34)

        def Y(v):
            f = (v - lo) / (hi - lo)
            return r.top() + r.height() * f if self.lower else r.bottom() - r.height() * f
        for y in ys:
            p.fillRect(QRectF(r.left(), Y(y), r.width(), 1), T().accent())
            label(p, QRectF(0, Y(y) - 10, left - 10, 20), self.fmt(y), 12, color=dim(.65), align=Qt.AlignRight | Qt.AlignVCenter)
        label(p, QRectF(r.left(), 0, r.width(), 22), "up is better" + (" (lower numbers)" if self.lower else ""), 11, color=dim(.5),
              align=(Qt.AlignRight if len(self.series) > 1 else Qt.AlignLeft) | Qt.AlignVCenter)

        order = sorted({(t, i) for i, s in enumerate(self.series) for t, _, _ in s["points"]})
        slot = {o: k for k, o in enumerate(order)}
        n = len(order)
        X = lambda k: r.center().x() if n == 1 else r.left() + 8 + (r.width() - 16) * k / (n - 1)       # noqa: E731
        # dates: the first run of each day, as many as fit
        last_x, last_d = -999, None
        for k, (t, _) in enumerate(order):
            d = dt.date.fromtimestamp(t)
            if d != last_d and X(k) - last_x > 64:
                label(p, QRectF(X(k) - 40, r.bottom() + 8, 80, 18), f"{d:%b} {d.day}", 11, color=dim(.65))
                last_x, last_d = X(k), d
        for i, s in enumerate(self.series):
            dash, shape, solid, a = STYLES[i % len(STYLES)]
            pts = [(QPointF(X(slot[(t, i)]), Y(v)), t, v, m) for t, v, m in s["points"]]
            path = QPainterPath(pts[0][0])
            for q, *_r in pts[1:]:
                path.lineTo(q)
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(dim(a), 2, dash, Qt.RoundCap, Qt.RoundJoin))
            p.drawPath(path)
            rad = 4.2 if len(pts) < 60 else 2.6
            for q, t, v, m in pts:
                draw_shape(p, "circle", q, rad + 2, True, T().surface())
                if m.get("star"):
                    draw_shape(p, "star", q, 7.5)
                else:
                    draw_shape(p, shape, q, rad, solid, dim(a), 1.6)
                self.spots.append((q, s["name"], t, v, m))
        if len(self.series) > 1:
            x = r.left()
            for i, s in enumerate(self.series):
                dash, shape, solid, a = STYLES[i % len(STYLES)]
                p.setPen(QPen(dim(a), 2, dash, Qt.RoundCap))
                p.drawLine(QPointF(x, 12), QPointF(x + 26, 12))
                draw_shape(p, "circle", QPointF(x + 13, 12), 6, True, T().surface())
                draw_shape(p, shape, QPointF(x + 13, 12), 4.2, solid, dim(a), 1.6)
                tw = fm.horizontalAdvance(s["name"]) + 10
                label(p, QRectF(x + 32, 2, tw, 20), s["name"], 12, align=Qt.AlignLeft | Qt.AlignVCenter)
                x += 32 + tw + 14
        if self.hover:
            q, name, t, v, m = self.hover
            p.fillRect(QRectF(q.x(), r.top(), 1, r.height()), dim(.4))
            d = dt.datetime.fromtimestamp(t)
            lines = [self.fmt(v) + ("  ★ PR" if m.get("star") else ""), f"{d:%b} {d.day}, {d:%H:%M}" + (f"  ·  {name}" if len(self.series) > 1 else "")]
            if m.get("note"):
                lines.append(m["note"])
            bw = max(QFontMetricsF(font(14, True)).horizontalAdvance(lines[0]), *(fm.horizontalAdvance(x) for x in lines[1:])) + 26
            bh = 22 * len(lines) + 12
            b = QRectF(min(max(q.x() + 14, 4), w - bw - 4), max(4, q.y() - bh - 12), bw, bh)
            panel(p, b, T().surface(), T().outline(), 8)
            for k, x in enumerate(lines):
                label(p, QRectF(b.x() + 12, b.y() + 6 + k * 22, bw - 20, 22), x, 14 if k == 0 else 12, k == 0,
                      None if k == 0 else dim(.75), Qt.AlignLeft | Qt.AlignVCenter)


class Spark(QWidget):
    """A few pixels of history for the drill cards."""

    def __init__(self, vals, parent=None):
        super().__init__(parent)
        self.vals = vals[-20:]
        self.setFixedHeight(26)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)

    def paintEvent(self, _):
        if len(self.vals) >= 2:
            with dressed(sk.current()):
                self._paint()

    def _paint(self):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        lo, hi = min(self.vals), max(self.vals)
        pts = [QPointF(4 + (self.width() - 8) * i / (len(self.vals) - 1), self.height() - 5 - (self.height() - 10) * ((v - lo) / (hi - lo) if hi > lo else .5))
               for i, v in enumerate(self.vals)]
        p.setPen(QPen(dim(.6), 1.6))
        p.drawPolyline(pts)
        draw_shape(p, "circle", pts[-1], 3)
