"""Golgi, Strip chart, Six pack, Crag, Iron."""
from __future__ import annotations

import math
import random

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen, QPolygonF

from .skin import C, GROUPS, L, MID, PAGES, R, V, Ext, Hot, Skin, alpha, arc_text_level, blob, ease, mix

NP = len(PAGES)
LV, RV = int(L | V), int(R | V)


def rect(e: Ext, fill) -> str:
    return f'<rect x="{e.x0 - 2:.1f}" y="{e.y0 - 2:.1f}" width="{e.w + 4:.1f}" height="{e.h + 4:.1f}" fill="{fill}"/>'


def frac(v, top=60.0) -> float:
    return 0.0 if v is None else max(0.0, min(1.0, v / top))


class Golgi(Skin):
    id, name, trans, radius, heavy = "golgi", "Golgi", "fade", 16, False
    blurb = "Stained brain cells, like the first drawings of the brain. Branches thicken as you train."
    display, body = ("IM FELL English", 1.12, False), ("IM FELL English", 1.2, False)
    words = {"start": "Space to fire", "pr": "A new connection.", "done": "Rest the cell", "again": "Fire again", "go": "Go"}
    variants = [("Stained", dict(window="#e2ab45", base="#eabb5f", surface="#f0cf86", accent="#d99b33", secondary="#c4831f", border="#7a4a12", outline="#1a0f06", text="#1a0f06",
                                 danger="#9c1c12", ink="#1a0f06", glow="#fff3cf", speck="#7a4a12")),
                ("Inverted", dict(window="#170e07", base="#21150b", surface="#2c1c0f", accent="#432b15", secondary="#6a431d", border="#8a5a26", outline="#f0cf86", text="#f6dfa8",
                                  danger="#ff8a70", ink="#e9bd62", glow="#1a0f06", speck="#8a5a26"))]
    SPOTS = [(190, 182), (590, 92), (1000, 170), (1075, 430), (800, 610), (215, 530)]
    LAB = [(105, 228), (640, 62), (1046, 118), (1010, 482), (850, 620), (94, 574)]
    GO = (600, 372)

    def backdrop(self, e):
        r = random.Random(1)
        return rect(e, self.c["window"]) + "".join(f'<circle cx="{r.uniform(e.x0, e.x1):.0f}" cy="{r.uniform(e.y0, e.y1):.0f}" r="{r.uniform(.5, 2.2):.1f}" fill="{self.c["speck"]}" opacity=".35"/>' for _ in range(170))

    def nav(self, e, page):
        w = (e.w - 60) / NP
        return [QRectF(e.x0 + 30 + i * w + 8, e.y1 - 102, w - 16, 46) for i in range(NP)]

    def content(self, e):
        return QRectF(e.x0 + 30, e.y0 + 14, e.w - 60, e.h - 130)

    def paint_nav(self, p, i, name, r, on, hov):
        ink = self.c["ink"]
        if i == 0:
            p.setPen(QPen(QColor(ink), 7, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(r.x() - 16, r.center().y()), QPointF(r.x() + (r.width() + 16) * NP, r.center().y()))
        self.shape(p, r, 23, ink if on else mix(self.c["surface"], ink, .18 * hov), ink, 2.5)
        self.t(p, r, name, 19, "display", self.c["glow"] if on else self.c["text"])

    def _link(self, i):
        r = random.Random(40 + i)
        (x0, y0), (x1, y1) = self.GO, self.SPOTS[i]
        return (x0, y0), ((x0 + x1) / 2 + r.uniform(-40, 40), (y0 + y1) / 2 + r.uniform(-40, 40)), (x1, y1)

    def art(self, d, e):
        ink, r, out = self.c["ink"], random.Random(7), []
        keep = [(20, 14, 340, 100), (e.x0, 690, e.w, 160)] + [(x, y, 170, 54) for x, y in self.LAB]

        def branch(x, y, a, ln, w, depth):
            n = max(3, int(ln / 13))
            for i in range(n):
                a += r.gauss(0, .13)
                x2, y2, ww = x + math.cos(a) * ln / n, y + math.sin(a) * ln / n, w * (1 - .5 * i / n)
                if any(q - 6 < x2 < q + kw + 6 and s - 6 < y2 < s + kh + 6 for q, s, kw, kh in keep):
                    return
                out.append((max(.7, round(ww * 1.2) / 1.2), f"M{x:.1f} {y:.1f}L{x2:.1f} {y2:.1f}"))
                if depth < 4 and r.random() < .16:
                    branch(x2, y2, a + r.choice((-1, 1)) * r.uniform(.5, 1), ln * r.uniform(.35, .6), ww * .6, depth + 1)
                x, y = x2, y2
            if depth < 4 and w > 1:
                for k in (-.42, .38):
                    branch(x, y, a + k + r.gauss(0, .1), ln * r.uniform(.45, .65), w * .5, depth + 1)
        s = ""
        for i, (x, y) in enumerate(self.SPOTS):
            (x0, y0), m, (x1, y1) = self._link(i)
            f = frac(d["groups"][GROUPS[i]])
            s += f'<path d="M{x0} {y0}Q{m[0]:.1f} {m[1]:.1f} {x1} {y1}" fill="none" stroke="{ink}" stroke-width="{2.5 + 12 * f:.1f}" stroke-linecap="round"/>'
            away = math.atan2(y - self.GO[1], x - self.GO[0])
            for k in (-1.1, -.45, .3, 1.0):
                branch(x, y, away + k, r.uniform(40, 52) + 28 * f, 5, 1)
        for k in range(9):
            branch(*self.GO, k * .7 + .2, r.uniform(70, 105), 9, 2)
        by: dict = {}
        for w, q in out:
            by.setdefault(w, []).append(q)
        s += "".join(f'<path d="{"".join(q)}" stroke="{ink}" stroke-width="{w:.1f}" stroke-linecap="round" fill="none"/>' for w, q in by.items())
        s += "".join(f'<path d="{blob(r, x, y, 40)}" fill="{ink}"/>' for x, y in self.SPOTS) + f'<path d="{blob(r, *self.GO, 112)}" fill="{ink}"/>'
        yy = e.y1 - 79
        return s + f'<path d="M{self.GO[0]} {self.GO[1] + 90}C600 560 420 640 {e.x0 + 30:.0f} {yy:.0f}" fill="none" stroke="{ink}" stroke-width="7"/>'

    def hots(self, d, e):
        y = e.y1 - 46
        hs = [Hot("go", 505, 290, 190, 164, "Go", f"fires to {d['next_name']}", "go")]
        hs += [Hot("group:" + g, x, yy, 170, 54, f"{'abcdef'[i]}. {g}", arc_text_level(d["groups"][g]), "lab", i) for i, ((x, yy), g) in enumerate(zip(self.LAB, GROUPS))]
        x = e.x0 + 38
        for i, n, w in (("session", "Session", 100), ("mixed", "Adaptive gauntlet", 180), ("daily", f"Daily: {d['daily']}", 170), ("reroll", "Pick another drill", 180), ("cool", "Cool down", 120)):
            hs.append(Hot(i, x, y, w, 34, n, "", "foot"))
            x += w + 14
        return hs

    def paint_hot(self, p, h, hov, d):
        if h.look == "go":
            if hov:
                p.setPen(QPen(alpha(self.c["glow"], hov), 3))
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(h.r.center(), 88, 74)
            self.t(p, QRectF(h.x, h.y + 18, h.w, 84), "Go", 72, "display", self.c["glow"])
            self.t(p, QRectF(h.x + 8, h.y + 102, h.w - 16, 26), h.sub, 16, color=self.c["glow"], italic=True)
        elif h.look == "lab":
            self.t(p, QRectF(h.x + 8, h.y + 2, h.w, 27), h.title, 21, "display", align=LV, italic=True)
            self.t(p, QRectF(h.x + 8, h.y + 28, h.w, 22), h.sub, 15, align=LV)
            if hov:
                p.setPen(QPen(alpha(self.c["ink"], hov), 2))
                p.drawLine(QPointF(h.x + 8, h.y + 52), QPointF(h.x + 8 + 130 * hov, h.y + 52))
        else:
            self.t(p, h.r, h.title, 16, align=LV)
            if hov:
                p.setPen(QPen(alpha(self.c["text"], hov), 1.5))
                p.drawLine(QPointF(h.x, h.y + 30), QPointF(h.x + (h.w - 16) * hov, h.y + 30))

    def over(self, p, d, e, t):
        self.t(p, QRectF(e.x0 + 40, e.y0 + 18, 300, 56), "Saltus", 42, "display", align=LV)
        self.t(p, QRectF(e.x0 + 40, e.y0 + 72, 320, 26), f"Plate I. {d['today']}", 17, align=LV, italic=True)

    def go(self, p, d, e, t):
        i = GROUPS.index(d["next_group"])
        a, m, b = self._link(i)
        at = lambda k: QPointF((1 - k) ** 2 * a[0] + 2 * k * (1 - k) * m[0] + k * k * b[0], (1 - k) ** 2 * a[1] + 2 * k * (1 - k) * m[1] + k * k * b[1])  # noqa: E731
        head = min(1.0, t * 1.5)
        for j in range(12):
            k = head - j * .035
            if 0 < k < 1:
                p.setPen(Qt.NoPen)
                p.setBrush(alpha(self.c["glow"], (1 - j / 12)))
                p.drawEllipse(at(k), 8 - j * .5, 8 - j * .5)
        if t > .66:
            f = (t - .66) / .34
            p.setPen(QPen(alpha(self.c["glow"], 1 - f), 6))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(*b), 40 + 60 * f, 40 + 60 * f)

    def button(self, p, r, hov, down, strong, on):
        ink, q = QColor(self.c["ink"]), r.adjusted(1.5, 1.5, -1.5, -1.5)
        dark = strong or on
        self.shape(p, q, min(20, q.height() / 2), ink if dark else mix(self.c["surface"], ink, .16 * hov + .12 * down), ink, 2)
        return QColor(self.c["glow"] if dark else self.c["text"])

    def card(self, p, r, hov, focus):
        self.shape(p, r, 16, mix(self.c["surface"], self.c["ink"], .08 * hov), self.c["ink"], 2.5 if focus else 1.6)
        self.shape(p, r.adjusted(5, 5, -5, -5), 12, None, alpha(self.c["ink"], .35), 1)

    def breath(self, p, c, r, f):
        path, n = QPainterPath(), 14
        s = r * (.42 + .42 * f)
        for i in range(n + 1):
            a = i / n * math.tau
            q = s * (1 + .07 * math.sin(a * 3 + 1) + .05 * math.sin(a * 5))
            pt = QPointF(c.x() + math.cos(a) * q, c.y() + math.sin(a) * q)
            path.moveTo(pt) if i == 0 else path.lineTo(pt)
            if i < n:
                p.setPen(QPen(QColor(self.c["ink"]), 4 + 3 * f, Qt.SolidLine, Qt.RoundCap))
                far = s + r * .18 + r * .28 * f * (1 - .3 * (i % 3))
                p.drawLine(pt, QPointF(c.x() + math.cos(a + .08) * far, c.y() + math.sin(a + .08) * far))
        p.setPen(QPen(QColor(self.c["ink"]), 14, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(QColor(self.c["ink"]))
        p.drawPath(path)


class StripChart(Skin):
    id, name, trans, radius = "strip", "Strip chart", "scroll", 6
    blurb = "An EEG recorder. Each skill is a channel, and the trace is your real history."
    display, body = ("B612 Mono", .93, True), ("B612 Mono", .92, False)
    words = {"start": "Space to start recording", "pr": "Red pen: a new PR.", "done": "Stop the chart", "again": "Run it again", "go": "GO"}
    variants = [("Paper", dict(window="#f5f3e6", base="#f5f3e6", surface="#fbfaf1", accent="#cfdccb", secondary="#a9c0a8", border="#54705f", outline="#16263c", text="#16263c", danger="#b5271a",
                               grid="#8fb09a", pen="#16263c", red="#b5271a", body="#2c3833", lite="#e6ece4")),
                ("Phosphor", dict(window="#04120b", base="#04120b", surface="#082016", accent="#0f3524", secondary="#17563a", border="#2a8a5c", outline="#7dffb8", text="#8dffc2", danger="#ff9a5c",
                                  grid="#1a5236", pen="#59f5a2", red="#ff9a5c", body="#0a1a12", lite="#8dffc2"))]

    def backdrop(self, e):
        s, g = rect(e, self.c["window"]), self.c["grid"]
        x = math.floor(e.x0 / 16) * 16
        while x < e.x1:
            s += f'<path d="M{x} {e.y0 + 92:.0f}V{e.y1:.0f}" stroke="{g}" stroke-width="{1.2 if x % 80 == 0 else .5}" opacity=".55"/>'
            x += 16
        for i in range(int((e.h - 92) / 16) + 1):
            s += f'<path d="M{e.x0} {e.y0 + 92 + i * 16}H{e.x1}" stroke="{g}" stroke-width="{1.2 if i % 5 == 0 else .5}" opacity=".55"/>'
        n = int(e.w / 40) + 1
        return s + "".join(f'<circle cx="{e.x0 + 20 + i * 40:.0f}" cy="{e.y0 + 14:.0f}" r="7" fill="{self.c["body"]}"/>' for i in range(n))

    def nav(self, e, page):
        ws, x, out = [len(n) * 10.5 + 38 for n in PAGES], e.x0 + 24, []
        for w in ws:
            out.append(QRectF(x, e.y0 + 38, w, 54))
            x += w + 5
        return out

    def content(self, e):
        return QRectF(e.x0 + 12, e.y0 + 98, e.w - 24, e.h - 104)

    def paint_nav(self, p, i, name, r, on, hov):
        q = r.adjusted(0, 0 if on else 5 - 5 * hov, 0, 0)
        path = QPainterPath()
        path.moveTo(q.bottomLeft())
        path.lineTo(q.left(), q.top() + 9)
        path.quadTo(q.topLeft(), QPointF(q.left() + 9, q.top()))
        path.lineTo(q.right() - 9, q.top())
        path.quadTo(q.topRight(), QPointF(q.right(), q.top() + 9))
        path.lineTo(q.bottomRight())
        p.fillPath(path, QColor(self.c["window"] if on else self.c["accent"]))
        p.setPen(QPen(QColor(self.c["pen"]), 2))
        p.drawPath(path)
        if not on:
            p.drawLine(q.bottomLeft(), q.bottomRight())
        self.t(p, q, name, 17, bold=on)

    def _trace(self, d, g, x0, x1, y0):
        """Your own levels, one step per run, on the wobble every EEG has."""
        hist, r = d["hist"][g][-40:], random.Random(GROUPS.index(g))
        lo, hi = (min(hist), max(hist)) if len(hist) > 1 else (0, 1)
        pts, v = [], 0.0
        n = int((x1 - x0) / 4)
        for i in range(n + 1):
            v = v * .8 + r.gauss(0, 2.4 if hist else .5)
            base = 0.0
            if len(hist) > 1:
                k = i / n * (len(hist) - 1)
                a = int(k)
                h = hist[a] + (hist[min(a + 1, len(hist) - 1)] - hist[a]) * (k - a)
                base = -((h - lo) / (hi - lo or 1) - .5) * 44
            pts.append((x0 + i * 4, y0 + base + v))
        return pts

    def art(self, d, e):
        rx, by = e.x1 - 180, e.y1 - 120
        s = f'<rect x="{e.x0}" y="{by}" width="{e.w}" height="122" fill="{self.c["body"]}"/><rect x="{rx}" y="{e.y0 + 92}" width="182" height="{by - e.y0 - 92}" fill="{self.c["body"]}"/>'
        self._pen = []
        for g in range(6):
            y0 = e.y0 + 142 + g * 82
            pts = self._trace(d, GROUPS[g], e.x0 + 224, rx - 54, y0)
            s += f'<path d="M{"L".join(f"{x:.0f} {y:.1f}" for x, y in pts)}" fill="none" stroke="{self.c["pen"]}" stroke-width="1.8" stroke-linejoin="round"/>'
            s += f'<path d="M{pts[-1][0]:.0f} {pts[-1][1]:.0f}L{rx} {y0}" stroke="{self.c["border"]}" stroke-width="4"/><circle cx="{pts[-1][0]:.0f}" cy="{pts[-1][1]:.0f}" r="4" fill="{self.c["pen"]}"/>'
            s += f'<rect x="{rx}" y="{y0 - 12}" width="34" height="24" rx="5" fill="{self.c["secondary"]}"/>'
            self._pen.append(pts)
        return s

    def hots(self, d, e):
        by = e.y1 - 104
        hs = [Hot("go", e.x0 + 24, by, 470, 88, "GO", f"{d['next_name']}\n{d['why']}, 90 s", "go")]
        hs += [Hot("group:" + g, e.x0 + 24, e.y0 + 116 + i * 82, 184, 52, g, arc_text_level(d["groups"][g]), "chan", i) for i, g in enumerate(GROUPS)]
        w = (e.w - 48 - 470 - 4 * 14) / 4
        for i, (k, a, b) in enumerate((("session", "Session", "5 / 15 / open"), ("mixed", "Gauntlet", "adaptive"), ("daily", "Daily", d["daily"]), ("cool", "Cool down", "1 min"))):
            hs.append(Hot(k, e.x0 + 24 + 470 + 14 + i * (w + 14), by, w, 88, a, b, "key"))
        return hs + [Hot("reroll", e.x1 - 136, e.y0 + 480, 122, 46, "Re-pick", "", "key")]

    def paint_hot(self, p, h, hov, d):
        c = self.c
        if h.look == "go":
            self.shape(p, h.r, 8, mix(c["red"], "#ffffff", .12 * hov))
            ink = "#ffffff" if self.v == 0 else "#1c0d04"
            self.t(p, QRectF(h.x + 24, h.y, 120, h.h), "GO", 48, "display", ink, LV)
            a, b = h.sub.split("\n")
            self.two(p, QRectF(h.x + 150, h.y, h.w - 174, h.h), a, b, 20, 15, ink, ink, RV)
        elif h.look == "chan":
            self.shape(p, h.r, 0, mix(c["surface"], c["accent"], hov), c["pen"], 2)
            self.two(p, h.r.adjusted(12, 0, -8, 0), h.title, h.sub, 17, 13, align=LV)
        else:
            fill = QColor(c["lite"]) if self.v == 0 else QColor(c["accent"])
            self.shape(p, h.r, 8, mix(fill, c["pen"], .14 * hov))
            self.two(p, h.r.adjusted(10, 0, -8, 0), h.title, h.sub, 19 if h.sub else 16, 14, c["text"], align=LV if h.sub else MID)

    def over(self, p, d, e, t):
        lite, x = QColor(self.c["lite"]), e.x1 - 136
        self.t(p, QRectF(e.x1 - 210, e.y0 + 36, 190, 46), "SALTUS", 30, "display", align=RV)
        for i, (a, b) in enumerate((("Today", d["mins"]), ("Daily", d["daily"]), ("Gauntlet PR", d["pr"]), ("Paper speed", "25 mm/s"))):
            self.t(p, QRectF(x, e.y0 + 112 + i * 88, 124, 22), a, 14, color=lite, align=LV)
            self.t(p, QRectF(x, e.y0 + 134 + i * 88, 124, 34), b, 23, "display", lite, LV)
        if t < 1:                       # the paper rolls in: cover what the pens haven't reached
            x0, x1 = e.x0 + 220, e.x1 - 234
            k = x0 + (x1 - x0) * ease(t)
            p.fillRect(QRectF(k, e.y0 + 100, x1 - k, 500), QColor(self.c["window"]))

    def go(self, p, d, e, t):
        g = GROUPS.index(d["next_group"])
        y0, x = e.y0 + 142 + g * 82, e.x0 + 224
        path, n = QPainterPath(QPointF(x, y0)), int((e.w - 460) / 6)
        for i in range(int(n * min(1, t * 1.15))):
            k = i / n
            path.lineTo(x + i * 6, y0 - math.sin(i * .9) * 36 * math.exp(-((k - .5) * 5) ** 2) * (1.6 if i % 2 else 1))
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(self.c["red"]), 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPath(path)

    def button(self, p, r, hov, down, strong, on):
        c, q = self.c, r.adjusted(1, 1, -1, -1)
        self.shape(p, q, 6, c["red"] if strong else mix(c["secondary"] if on else c["accent"], c["pen"], .14 * hov + .1 * down), None if strong else c["pen"], 1.6)
        return QColor("#ffffff" if self.v == 0 else "#1c0d04") if strong else QColor(c["text"])

    def card(self, p, r, hov, focus):
        self.shape(p, r, 2, mix(self.c["surface"], self.c["accent"], hov), self.c["red"] if focus else self.c["border"], 1.8)

    def breath(self, p, c, r, f):
        self._log = [*getattr(self, "_log", [])[-200:], f]
        path = QPainterPath()
        for i, v in enumerate(self._log):
            q = QPointF(c.x() + r * 1.2 - (len(self._log) - i) * r * 2.6 / 200, c.y() + r * .7 - v * r * 1.4)
            path.moveTo(q) if i == 0 else path.lineTo(q)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(self.c["pen"]), 3.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPath(path)
        p.setBrush(QColor(self.c["red"]))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(c.x() + r * 1.2, c.y() + r * .7 - f * r * 1.4), 11, 11)


class SixPack(Skin):
    id, name, trans, radius = "sixpack", "Six pack", "clack", 8
    blurb = "The six flight instruments every cockpit has, one for each skill group."
    display, body = ("B612", .98, True), ("B612", .95, False)
    words = {"start": "Space for takeoff", "pr": "Logged: a new PR.", "done": "Land", "again": "Go around", "go": "GO"}
    variants = [("Night", dict(window="#464c4f", base="#33383a", surface="#25292b", accent="#3d4447", secondary="#5a6266", border="#181a1b", outline="#ffb000", text="#f2f2ee", danger="#ff7a6b",
                               plate="#2b2f31", face="#0c0d0e", amber="#ffb000", tick="#f2f2ee", screen="#120a02", low="#3a3f42", line="#50575a")),
                ("Day", dict(window="#c3cacd", base="#d5dadc", surface="#e6eaeb", accent="#aeb7bb", secondary="#8c979c", border="#5a6469", outline="#9a4c00", text="#14181a", danger="#b3221a",
                             plate="#a3adb1", face="#f6f7f4", amber="#9a4c00", tick="#14181a", screen="#dfe5e1", low="#aab4b8", line="#97a2a6"))]

    def backdrop(self, e):
        n = int(e.h / 9) + 1
        return rect(e, self.c["window"]) + "".join(f'<path d="M{e.x0} {e.y0 + 6 + i * 9:.0f}H{e.x1}" stroke="{self.c["line"]}" stroke-width="1" opacity=".25"/>' for i in range(n))

    def nav(self, e, page):
        w, x = (230, e.x1 - 250) if page else (320, 870)
        return [QRectF(x, (e.y0 + 40 if page else 70) + i * 64, w, 54) for i in range(NP)]

    def content(self, e):
        return QRectF(e.x0 + 14, e.y0 + 14, e.w - 290, e.h - 28)

    def paint_nav(self, p, i, name, r, on, hov):
        c = self.c
        if i == 0:
            self.shape(p, QRectF(r.x() - 16, r.y() - 16, r.width() + 32, 64 * NP + 22), 14, "#1b1d1f" if self.v == 0 else "#8e999e", c["border"], 3)
        self.shape(p, r, 6, c["screen"], c["amber"] if on else mix(c["border"], c["amber"], hov), 2)
        ink = mix(mix(c["amber"], c["screen"], .25), c["amber"], 1 if on else hov)
        p.setFont(self._mono(24))
        p.setPen(ink)
        p.drawText(r.adjusted(16, 0, -14, 0), LV, name.upper())
        p.setBrush(QColor("#3fbf5f") if on else alpha(c["amber"], .25))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(r.right() - 20, r.center().y()), 6, 6)

    def _mono(self, px):
        from PySide6.QtGui import QFont
        f = QFont("Share Tech Mono")
        f.setPixelSize(px)
        return f

    @staticmethod
    def _at(g):
        return 170 + g % 3 * 268, 198 + g // 3 * 268

    A0, A1 = -2.3, 2.3

    def art(self, d, e):
        c, s = self.c, ""
        for g in range(6):
            cx, cy = self._at(g)
            s += f'<rect x="{cx - 128}" y="{cy - 128}" width="256" height="256" rx="34" fill="{c["plate"]}" stroke="{c["border"]}" stroke-width="2"/>'
            for dx in (-108, 108):
                for dy in (-108, 108):
                    s += f'<circle cx="{cx + dx}" cy="{cy + dy}" r="8" fill="#777c80"/><path d="M{cx + dx - 5} {cy + dy - 3}L{cx + dx + 5} {cy + dy + 3}" stroke="#16181a" stroke-width="2"/>'
            s += f'<circle cx="{cx}" cy="{cy}" r="116" fill="{c["face"]}" stroke="#5c6265" stroke-width="5"/>'
            P = lambda a, q: (cx + math.sin(a) * q, cy - math.cos(a) * q)       # noqa: E731
            for k in range(41):
                a = self.A0 + (self.A1 - self.A0) * k / 40
                q, w = P(a, 106), P(a, 92 if k % 5 == 0 else 99)
                s += f'<path d="M{q[0]:.1f} {q[1]:.1f}L{w[0]:.1f} {w[1]:.1f}" stroke="{c["tick"]}" stroke-width="{3 if k % 5 == 0 else 1.2}"/>'
            lv = d["hist"][GROUPS[g]][-30:]
            if len(lv) > 2:                                     # the green band: where you usually are
                u, v = (P(self._ang(x), 110) for x in (min(lv), max(lv)))
                big = int(self._ang(max(lv)) - self._ang(min(lv)) > math.pi)
                s += f'<path d="M{u[0]:.1f} {u[1]:.1f}A110 110 0 {big} 1 {v[0]:.1f} {v[1]:.1f}" stroke="#3fbf5f" stroke-width="7" fill="none"/>'
        return s + f'<rect x="{e.x0}" y="610" width="{e.w}" height="{e.y1 - 610}" fill="{c["low"]}"/><path d="M{e.x0} 610H{e.x1}" stroke="{c["border"]}" stroke-width="3"/>'

    def _ang(self, lv):
        return self.A0 + (self.A1 - self.A0) * max(0, min(1, (lv or 0) / 80))

    def hots(self, d, e):
        hs = [Hot("go", 40, 634, 380, 160, "GO", f"{d['next_name']}, {d['why']}", "go")]
        hs += [Hot("group:" + g, self._at(i)[0] - 112, self._at(i)[1] - 112, 224, 224, g, arc_text_level(d["groups"][g]), "dial", i) for i, g in enumerate(GROUPS)]
        for i, (k, a, b) in enumerate((("s5", "Session", "5 min"), ("s15", "Session", "15 min"), ("sopen", "Session", "Open"), ("mixed", "Gauntlet", "Adaptive"), ("daily", "Daily", d["daily"]), ("cool", "Cool", "1 min"))):
            hs.append(Hot(k, 446 + i * 126, 634, 114, 160, a, b, "switch"))
        return hs + [Hot("reroll", 560, 10, 240, 44, "Change flight plan", "", "small")]

    def paint_hot(self, p, h, hov, d):
        c = self.c
        if h.look == "go":
            self.shape(p, h.r, 14, "#f5c400")
            p.save()
            clip = QPainterPath()
            clip.addRoundedRect(h.r, 14, 14)
            p.setClipPath(clip)
            for i in range(0, 40, 2):
                x = h.x - 160 + i * 18 * 1.42
                p.setPen(Qt.NoPen)
                p.setBrush(QColor("#17181a"))
                p.drawPolygon(QPolygonF([QPointF(x, h.y + h.h), QPointF(x + 25, h.y + h.h), QPointF(x + 25 + h.h, h.y), QPointF(x + h.h, h.y)]))
            p.restore()
            q = h.r.adjusted(14, 14, -14, -14)
            self.shape(p, q, 8, mix("#a81111", "#ff3a2a", hov))
            self.two(p, q, "GO", h.sub, 58, 16, "#ffffff")
        elif h.look == "dial":
            cx, cy = h.r.center().x(), h.r.center().y()
            for k in range(0, 41, 10):
                a = self.A0 + (self.A1 - self.A0) * k / 40
                self.t(p, QRectF(cx + math.sin(a) * 76 - 20, cy - math.cos(a) * 76 - 12, 40, 24), str(k * 2), 17, color=c["tick"])
            self.t(p, QRectF(cx - 70, cy + 30, 140, 24), h.title, 16, "display", c["tick"])
            self.t(p, QRectF(cx - 70, cy + 54, 140, 22), h.sub, 15, color=c["amber"])
            if hov:
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(alpha(c["amber"], hov), 4))
                p.drawEllipse(h.r.center(), 116, 116)
        elif h.look == "switch":
            self.shape(p, h.r, 10, mix(c["surface"], c["accent"], hov), c["border"], 2)
            y = h.y + 16 + 16 * hov
            self.shape(p, QRectF(h.r.center().x() - 13, h.y + 12, 26, 78), 13, "#0f1112")
            self.shape(p, QRectF(h.r.center().x() - 9, y, 18, 54), 9, "#d5dadd", "#8d9396", 2)
            self.t(p, QRectF(h.x + 4, h.y + 100, h.w - 8, 24), h.title, 16, "display")
            self.t(p, QRectF(h.x + 4, h.y + 124, h.w - 8, 24), h.sub, 15, color=c["amber"])
        else:
            self.shape(p, h.r, 6, mix(c["surface"], c["accent"], hov), c["border"], 2)
            self.t(p, h.r, h.title, 15)

    def over(self, p, d, e, t):
        self.t(p, QRectF(44, 14, 300, 40), "SALTUS", 25, "display", align=LV)
        self.t(p, QRectF(250, 14, 300, 40), d["today"], 15, align=LV)
        k = 1 + math.exp(-5 * t) * math.cos(t * 16) * -1 if t < 1 else 1       # needles swing up and settle
        for g in range(6):
            cx, cy = self._at(g)
            lv = d["groups"][GROUPS[g]]
            a = self.A0 + (self._ang(lv) - self.A0) * k
            p.save()
            p.translate(cx, cy)
            p.rotate(math.degrees(a))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(self.c["amber"] if GROUPS[g] == d["next_group"] else self.c["tick"]))
            p.drawPolygon(QPolygonF([QPointF(-5, 26), QPointF(-3, -84), QPointF(0, -96), QPointF(3, -84), QPointF(5, 26)]))
            p.restore()
            p.setBrush(QColor("#3a3e40"))
            p.drawEllipse(QPointF(cx, cy), 13, 13)

    def go(self, p, d, e, t):
        cx, cy = self._at(GROUPS.index(d["next_group"]))
        p.setBrush(Qt.NoBrush)
        if int(t * 3) % 2 == 0:
            p.setPen(QPen(QColor("#3fbf5f"), 9))
            p.drawEllipse(QPointF(cx, cy), 118, 118)
        p.fillRect(QRectF(e.x0, 604, e.w * ease(t), 6), QColor("#3fbf5f"))

    def button(self, p, r, hov, down, strong, on):
        c, q = self.c, r.adjusted(1, 1, -1, -1)
        fill = QColor("#a81111") if strong else mix(c["screen"] if on else c["accent"], c["text"], (0 if on else .12) * hov)
        self.shape(p, q, 7, fill, c["border"], 2)
        p.setPen(QPen(alpha("#ffffff", .0 if down else .28), 1.5))
        p.drawLine(QPointF(q.x() + 7, q.y() + 2.5), QPointF(q.right() - 7, q.y() + 2.5))
        return QColor("#ffffff") if strong else QColor(c["amber"] if on else c["text"])

    def card(self, p, r, hov, focus):
        self.shape(p, r, 10, mix(self.c["surface"], self.c["accent"], hov * .7), self.c["amber"] if focus else self.c["border"], 2)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#7d8488"))
        for x in (r.x() + 8, r.right() - 8):
            for y in (r.y() + 8, r.bottom() - 8):
                p.drawEllipse(QPointF(x, y), 2.6, 2.6)

    def breath(self, p, c, r, f):                # the artificial horizon climbs as you breathe in
        clip = QPainterPath()
        clip.addEllipse(c, r * .9, r * .9)
        p.save()
        p.setClipPath(clip)
        y = c.y() + r * .7 - f * r * 1.4
        p.fillRect(QRectF(c.x() - r, c.y() - r, 2 * r, y - c.y() + r), QColor("#8a5a2b"))
        p.fillRect(QRectF(c.x() - r, y, 2 * r, c.y() + r - y), QColor("#2f7fc1"))
        p.setPen(QPen(QColor("#ffffff"), 4))
        p.drawLine(QPointF(c.x() - r, y), QPointF(c.x() + r, y))
        p.restore()
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor("#15181a"), 16))
        p.drawEllipse(c, r * .93, r * .93)
        p.setPen(QPen(QColor("#ffb000"), 7))
        p.drawPolyline([c + QPointF(-r * .5, 0), c + QPointF(-r * .15, 0), c + QPointF(0, r * .1), c + QPointF(r * .15, 0), c + QPointF(r * .5, 0)])


class Crag(Skin):
    id, name, trans, radius, heavy = "crag", "Crag", "drop", 3, False
    blurb = "A climbing wall. Every drill is a hold, and its height is your level."
    display, body = ("Archivo Black", .95, False), ("Permanent Marker", 1.0, False)
    words = {"start": "Space to pull on", "pr": "Sent! New PR.", "done": "Come down", "again": "Another go", "go": "GO"}
    variants = [("Day", dict(window="#cfc9bd", base="#cfc9bd", surface="#fffdf6", accent="#ece5d5", secondary="#d8ccb2", border="#6e675b", outline="#e0246b", text="#222222", danger="#b01030",
                             w1="#dcd6ca", w2="#c4bdaf", w3="#b3ab9c", dot="#6e675b", tape="#fffdf6", dark="#222222")),
                ("Night session", dict(window="#1d2126", base="#1d2126", surface="#2d343b", accent="#3c454e", secondary="#55616c", border="#0f1215", outline="#ff4d8d", text="#f6f3ea", danger="#ff7a93",
                                       w1="#262c32", w2="#1d2227", w3="#15191d", dot="#5f6b76", tape="#333b43", dark="#77828c"))]
    GC = {"Vision": "#6b3fc4", "Memory": "#008f84", "Control": "#e0246b", "Reasoning": "#f7c600", "Spatial": "#f2691c", "Precision": "dark"}

    def backdrop(self, e):
        c = self.c
        s = rect(e, c["w2"]) + f'<path d="M{e.x0} {e.y0}H430L350 {e.y1}H{e.x0}Z" fill="{c["w1"]}"/><path d="M900 {e.y0}H{e.x1}V{e.y1}H820L980 420Z" fill="{c["w3"]}"/>'
        y, k = math.floor(e.y0 / 46) * 46 + 24, 0
        while y < e.y1:
            x = math.floor(e.x0 / 52) * 52 + 24 + (k % 2) * 26
            while x < e.x1:
                s += f'<circle cx="{x}" cy="{y}" r="3" fill="{c["dot"]}" opacity=".55"/>'
                x += 52
            y, k = y + 46, k + 1
        return s

    def nav(self, e, page):
        return [QRectF(e.x0 + 24, e.y0 + 122 + i * 58, 158, 44) for i in range(NP)]

    def content(self, e):
        return QRectF(e.x0 + 206, e.y0 + 16, e.w - 222, e.h - 32)

    def _tape(self, p, r, a, fill, ink, s, px, role="body"):
        p.save()
        p.translate(r.center())
        p.rotate(a)
        q = QRectF(-r.width() / 2, -r.height() / 2, r.width(), r.height())
        p.fillRect(q.translated(2, 4), alpha("#000000", .2))
        p.fillRect(q, QColor(fill))
        self.t(p, q.adjusted(6, 0, -6, 0), s, px, role, ink)
        p.restore()

    def paint_nav(self, p, i, name, r, on, hov):
        if i == 0:
            self.t(p, QRectF(r.x(), r.y() - 92, 172, 70), "SALTUS", 48, "display", align=LV)
        self._tape(p, r, [-2, 1, -1, 2, -1.5, 1, -.5, 1.4][i] * (1 - hov), "#e0246b" if on else self.c["tape"], "#ffffff" if on else self.c["text"], name, 21)

    def _pos(self, d):
        """Seven columns, height by level.  In a column, holds that would touch are moved apart."""
        out: dict = {}
        cols: list = [[] for _ in range(7)]
        for k, i in enumerate(d["order"]):
            lv = d["drills"][i]["lv"]
            cols[k * 3 % 7].append([636 - 556 * frac(lv, 75), k, i])
        for c, col in enumerate(cols):
            col.sort(reverse=True)
            for n, h in enumerate(col):                     # from the ground up
                top = 636 - n * 96
                h[0] = min(h[0], col[n - 1][0] - 96 if n else 636, top)
            for n in range(len(col) - 1, -1, -1):           # then down from the top of the wall
                h = col[n]
                h[0] = max(h[0], 64 + (len(col) - 1 - n) * 96)
                out[h[2]] = [278 + c * 148 + (h[1] * 5 % 3 - 1) * 8, h[0]]
        return out

    def art(self, d, e):
        r, s = random.Random(12), ""
        self.pos = self._pos(d)

        def hold(x, y, k, col, n=8):
            col = self.c["dark"] if col == "dark" else col
            q = blob(r, x, y, k, n, 1.25, .95, .2)
            return f'<path d="{q}" fill="#000" opacity=".25" transform="translate(5 10)"/><path d="{q}" fill="{col}"/><path d="{q}" fill="#fff" opacity=".16" transform="translate({x * .28:.0f} {y * .28 - 5:.0f}) scale(.72)"/><circle cx="{x:.0f}" cy="{y:.0f}" r="5" fill="#111" opacity=".6"/>'
        for _ in range(24):
            x, y = r.uniform(230, e.x1 - 20), r.uniform(e.y0 + 30, 690)
            if (x > 360 or y > e.y0 + 120) and all(abs(x - a) > 90 or abs(y - b) > 70 for a, b in self.pos.values()):
                s += hold(x, y, r.uniform(8, 15), r.choice(list(self.GC.values())), 6)
        for i, (x, y) in self.pos.items():
            s += hold(x, y, 34, self.GC[d["drills"][i]["group"]])
        return s

    def hots(self, d, e):
        hs = [Hot("go", 230, e.y1 - 126, 330, 108, "GO", f"{d['next_name']}, {d['why']}", "go")]
        hs += [Hot("drill:" + i, x - 64, y - 36, 128, 92, d["drills"][i]["short"], "", "hold", k) for k, (i, (x, y)) in enumerate(self._pos(d).items())]
        for i, (k, a, b) in enumerate((("session", "Session", "5, 15, open"), ("mixed", "Gauntlet", "adaptive"), ("daily", "Daily", d["daily"]), ("cool", "Cool down", "1 min"))):
            hs.append(Hot(k, 584 + i * 160, e.y1 - 92, 148, 70, a, b, "note", i))
        return hs + [Hot("reroll", e.x0 + 24, e.y1 - 70, 158, 42, "new route", "", "note", 2)]

    def paint_hot(self, p, h, hov, d):
        if h.look == "go":
            path = QPainterPath()
            path.addRoundedRect(h.r, 54, 50)
            p.fillPath(path.translated(6, 12), alpha("#000000", .25))
            p.fillPath(path, mix("#e0246b", "#ff6aa0", .5 * hov))
            self.t(p, QRectF(h.x, h.y + 12, h.w, 58), "GO", 52, "display", "#ffffff")
            self.t(p, QRectF(h.x + 20, h.y + 70, h.w - 40, 24), h.sub, 15, "display", "#ffffff")
        elif h.look == "hold":
            if hov:
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(alpha("#ffffff" if self.v else "#222222", hov), 4))
                p.drawEllipse(QPointF(h.r.center().x(), h.y + 36), 48, 38)
            self._tape(p, QRectF(h.x, h.y + 66, h.w, 25), ((h.n * 37) % 7 - 3) * .9 * (1 - hov), self.c["tape"], self.c["text"], h.title, 15)
        else:
            a = [-1, 1.2, -.8, .9][h.n % 4] * (1 - hov)
            p.save()
            p.translate(h.r.center())
            p.rotate(a)
            q = QRectF(-h.w / 2, -h.h / 2, h.w, h.h)
            p.fillRect(q.translated(3, 5), alpha("#000000", .2))
            p.fillRect(q, QColor(self.c["tape"]))
            self.two(p, q.adjusted(6, 0, -6, 0), h.title, h.sub, 21, 15, role="body")
            p.restore()

    def _route(self, d, e):
        to = self._pos(d)[d["next"]]
        a = (395, e.y1 - 126)
        ln = math.hypot(to[0] - a[0], to[1] - a[1]) or 1
        off = lambda q: abs((q[0] - a[0]) * (to[1] - a[1]) - (to[0] - a[0]) * (q[1] - a[1])) / ln      # noqa: E731
        mids = sorted((q for i, q in self._pos(d).items() if i != d["next"] and to[1] < q[1] - 40 and q[1] < a[1] and off(q) < 90), key=off)[:2]
        return [a, *sorted(mids, key=lambda q: -q[1]), to]

    def over(self, p, d, e, t):
        pts = [QPointF(*q) for q in self._route(d, e)]
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor("#ffffff"), 5, Qt.DotLine, Qt.RoundCap))
        n = max(1, round(len(pts) * ease(t)))
        p.drawPolyline(pts[:n])
        self.t(p, QRectF(e.x0 + 24, e.y1 - 150, 180, 70), d["today"], 18, align=LV, wrap=True)

    def go(self, p, d, e, t):
        pts = self._route(d, e)[1:]
        for i, q in enumerate(pts):
            k = t * (len(pts) + .6) - i
            if k > 0:
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(alpha("#ffffff", max(0, 1 - k * .5)), 8))
                p.drawEllipse(QPointF(*q), 44 + 30 * min(1, k), 36 + 26 * min(1, k))
        r = random.Random(3)                        # chalk
        if t > .6:
            p.setPen(Qt.NoPen)
            for _ in range(36):
                a, s = r.uniform(0, math.tau), r.uniform(10, 90) * (t - .6) / .4
                p.setBrush(alpha("#ffffff", .5 * (1 - t) + .1))
                p.drawEllipse(QPointF(pts[-1][0] + math.cos(a) * s, pts[-1][1] + math.sin(a) * s), 9, 9)

    def button(self, p, r, hov, down, strong, on):
        q = r.adjusted(2, 2, -3, -4)
        p.fillRect(q.translated(2, 3), alpha("#000000", .22))
        p.fillRect(q, QColor("#e0246b") if strong or on else mix(self.c["accent"], self.c["text"], .12 * hov + .1 * down))
        return QColor("#ffffff") if strong or on else QColor(self.c["text"])

    def card(self, p, r, hov, focus):
        q = r.adjusted(0, 4, -3, -4)
        p.fillRect(q.translated(3, 4), alpha("#000000", .18))
        p.fillRect(q, mix(self.c["surface"], self.c["accent"], hov))
        p.fillRect(QRectF(q.center().x() - 30, r.y(), 60, 11), alpha("#e0246b" if focus or hov > .5 else self.c["border"], .55))

    def breath(self, p, c, r, f):
        path = QPainterPath()
        s = r * (.4 + .55 * f)
        for i in range(61):
            a = i / 60 * math.tau
            q = s * (1 + .08 * math.sin(a * 3 + .6) + .05 * math.cos(a * 2))
            pt = QPointF(c.x() + math.cos(a) * q * 1.12, c.y() + math.sin(a) * q * .92)
            path.moveTo(pt) if i == 0 else path.lineTo(pt)
        p.fillPath(path.translated(8, 16), alpha("#000000", .25))
        p.fillPath(path, mix("#008f84", "#e0246b", f))
        p.setPen(Qt.NoPen)
        p.setBrush(alpha("#000000", .5))
        p.drawEllipse(c, 12, 12)


class Iron(Skin):
    id, name, trans, radius = "iron", "Iron", "slam", 8
    blurb = "A gym for your head. One loaded bar, and the plates grow as you improve."
    display, body = ("Anton", 1.02, False), ("B612", .95, False)
    words = {"start": "Space to lift", "pr": "PR!", "done": "Rack it", "again": "One more set", "go": "GO"}
    variants = [("Gym", dict(window="#151515", base="#1c1b1a", surface="#262423", accent="#383533", secondary="#55504c", border="#4a4643", outline="#e8b500", text="#f3f0ea", danger="#ff6b60",
                             wall="#23211f", floor="#151515", speck="#4a4a4a", hi="#e8b500", go="#f3f0ea", goink="#151515", board="#1f2b26")),
                ("Garage", dict(window="#e9e9e6", base="#e9e9e6", surface="#ffffff", accent="#d6d6d1", secondary="#b9b9b2", border="#8d8d86", outline="#a35c00", text="#191919", danger="#b3201a",
                                wall="#f4f4f1", floor="#b9b9b2", speck="#7d7d76", hi="#8a5200", go="#191919", goink="#f4f4f1", board="#24443a"))]
    PL = {"Reasoning": "#c81e1e", "Vision": "#1c4fa8", "Control": "#e8b500", "Precision": "#1f8a43", "Memory": "#e9e7e1", "Spatial": "#4a4a4a"}

    def backdrop(self, e):
        c, r = self.c, random.Random(5)
        s = rect(e, c["wall"])
        if self.v:
            s += "".join(f'<path d="M{e.x0} {y}H{e.x1}" stroke="#dcdcd7" stroke-width="2"/>' for y in range(int(e.y0), int(e.y1), 54))
            s += "".join(f'<path d="M{x} {e.y0}V{e.y1}" stroke="#dcdcd7" stroke-width="2"/>' for x in range(int(e.x0), int(e.x1), 54))
        return s

    def nav(self, e, page):
        w = min(112, (e.w - 290) / NP)
        x = e.x1 - 24 - w * NP
        return [QRectF(x + i * w, e.y0 + 28, w - 4, 42) for i in range(NP)]

    def content(self, e):
        return QRectF(e.x0 + 14, e.y0 + 86, e.w - 28, e.h - 96)

    def paint_nav(self, p, i, name, r, on, hov):
        if i == 0:
            self.t(p, QRectF(r.x() - 270 if r.x() > 290 else 24, r.y() - 12, 220, 66), "SALTUS", 50, "display", align=LV)
        self.shape(p, r, 4, "#e8b500" if on else mix(self.c["wall"], self.c["accent"], hov))
        self.t(p, r, name, 19, "display", "#151515" if on else self.c["text"])

    CY = 330

    def _plates(self, d):
        """(group, x, half height, width), biggest nearest the collar."""
        order = sorted(GROUPS, key=lambda g: -(d["groups"][g] or 0))
        x, out = 330.0, []
        for g in order:
            f = frac(d["groups"][g])
            hh, w = 84 + 112 * f, 38 + 12 * f
            x -= w + 4
            out.append((g, x, hh, w))
        return out

    def art(self, d, e):
        c, r, cy = self.c, random.Random(5), self.CY
        s = f'<rect x="{e.x0}" y="560" width="{e.w}" height="{e.y1 - 560}" fill="{c["floor"]}"/><path d="M{e.x0} 560H{e.x1}" stroke="#0a0a0a" stroke-width="6"/>'
        s += "".join(f'<rect x="{r.uniform(e.x0, e.x1):.0f}" y="{r.uniform(568, e.y1):.0f}" width="{r.randrange(2, 6)}" height="{r.randrange(2, 5)}" fill="{r.choice([c["speck"], "#6b6b6b", "#2f4c7a"])}"/>' for _ in range(420))
        s += f'<rect x="{e.x0}" y="{cy - 7}" width="{880 - e.x0}" height="14" rx="7" fill="#a9adb0"/><rect x="{e.x0}" y="{cy - 7}" width="{880 - e.x0}" height="4" fill="#eceeef"/><rect x="36" y="{cy - 15}" width="294" height="30" rx="4" fill="#8b9094"/><rect x="334" y="{cy - 34}" width="20" height="68" rx="4" fill="#9fa4a8"/>'
        return s + f'<rect x="866" y="96" width="{e.x1 - 866 - 30}" height="404" fill="#7a5632"/><rect x="878" y="108" width="{e.x1 - 866 - 54}" height="380" fill="{c["board"]}"/>'

    def hots(self, d, e):
        hs = [Hot("go", 372, 220, 440, 220, "GO", f"{d['next_name']}. {d['why'].capitalize()}.", "go")]
        hs += [Hot("group:" + g, x, self.CY - hh, w, 2 * hh, g, "", "plate", i) for i, (g, x, hh, w) in enumerate(self._plates(d))]
        for i, (k, a, b) in enumerate((("s5", "SESSION", "5 min"), ("s15", "SESSION", "15 min"), ("sopen", "SESSION", "Open"), ("mixed", "GAUNTLET", "Adaptive"), ("daily", "DAILY", d["daily"]), ("cool", "COOL DOWN", "1 min"))):
            hs.append(Hot(k, 36 + i * 196, 610, 182, 140, a, b, "box"))
        return hs + [Hot("reroll", 492, 462, 200, 44, "Different lift", "", "small")]

    def paint_hot(self, p, h, hov, d):
        c = self.c
        if h.look == "go":
            self.shape(p, h.r, 10, mix(c["go"], c["hi"], .5 * hov))
            self.t(p, QRectF(h.x, h.y + 14, h.w, 144), "GO", 122, "display", c["goink"])
            self.t(p, QRectF(h.x + 16, h.y + 162, h.w - 32, 36), h.sub, 23, "display", c["goink"])
        elif h.look == "plate":
            self._plate(p, h.title, h.x, h.h / 2, h.w, hov)
        elif h.look == "box":
            self.shape(p, h.r, 12, mix(c["surface"], c["accent"], hov), mix(c["border"], c["hi"], hov), 3)
            self.two(p, h.r.adjusted(8, 0, -8, 0), h.title, h.sub, 32, 18, c["text"], c["hi"])
        else:
            self.shape(p, h.r, 6, mix(c["surface"], c["accent"], hov), c["border"], 2)
            self.t(p, h.r, h.title, 18, "display")

    def _plate(self, p, g, x, hh, w, hov=0.0):
        col, cy = QColor(self.PL[g]), self.CY
        self.shape(p, QRectF(x, cy - hh, w, 2 * hh), 12, mix(col, "#ffffff", .18 * hov), "#555555" if g == "Memory" else None, 1)
        self.shape(p, QRectF(x + 5, cy - hh + 8, 6, 2 * hh - 16), 3, alpha("#ffffff", .22))
        self.shape(p, QRectF(x + w - 9, cy - hh + 6, 6, 2 * hh - 12), 3, alpha("#000000", .25))
        p.save()
        p.translate(x + w / 2, cy)
        p.rotate(90)
        self.t(p, QRectF(-76, -w / 2, 152, w), g, 23, "display", "#151515" if g in ("Control", "Memory") else "#ffffff")
        p.restore()

    def over(self, p, d, e, t):
        w = e.x1 - 866 - 54
        p.setPen(QColor("#f4f4ee"))
        from PySide6.QtGui import QFont
        f = QFont("Cabin Sketch")
        f.setPixelSize(23)
        big = QFont(f)
        big.setPixelSize(32)
        big.setBold(True)
        p.setFont(big)
        p.drawText(QRectF(898, 118, w - 40, 44), LV, "LOG")
        p.setFont(f)
        rows = d["log"][:7]
        for i, (a, b) in enumerate(rows[:max(1, round(len(rows) * ease(t) + .4))]):
            q = QRectF(898, 166 + i * 36, w - 40, 34)
            p.drawText(q, LV, a)
            p.drawText(q, RV, b)
        p.setPen(QColor("#ffd84a"))
        p.drawText(QRectF(898, 430, w - 40, 44), LV, f"Gauntlet PR {d['pr']}")
        p.setPen(QColor("#f4f4ee"))
        p.drawText(QRectF(898, 430, w - 40, 44), RV, d["mins"])

    def go(self, p, d, e, t):                       # chalk dust as the bar leaves the rack
        r, y = random.Random(8), self.CY
        p.setPen(Qt.NoPen)
        for _ in range(50):
            x, k = r.uniform(360, 830), r.uniform(.4, 1)
            p.setBrush(alpha("#ffffff", .5 * (1 - t) * k))
            p.drawEllipse(QPointF(x + r.uniform(-50, 50) * t, y + 110 - 190 * t * k), 5 + 16 * t * k, 5 + 16 * t * k)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(alpha(self.c["hi"], 1 - t), 10))
        p.drawRoundedRect(QRectF(372, 220, 440, 220).adjusted(-30 * t, -30 * t, 30 * t, 30 * t), 14, 14)

    def button(self, p, r, hov, down, strong, on):
        c, q = self.c, r.adjusted(1.5, 1.5 + 2 * down, -1.5, -1.5)
        self.shape(p, q, 6, "#e8b500" if strong or on else mix(c["accent"], c["text"], .14 * hov), None if strong or on else c["border"], 2.5)
        return QColor("#151515") if strong or on else QColor(c["text"])

    def card(self, p, r, hov, focus):
        self.shape(p, r.adjusted(1, 1, -1, -1), 10, mix(self.c["surface"], self.c["accent"], hov * .7), self.c["hi"] if focus else self.c["border"], 3)

    def breath(self, p, c, r, f):
        s = r * (.45 + .5 * f)
        p.setPen(Qt.NoPen)
        for k, col in ((1, "#c81e1e"), (.93, "#a01515"), (.62, "#c81e1e"), (.28, "#9fa4a8"), (.12, "#3a3a3a")):
            p.setBrush(QColor(col))
            p.drawEllipse(c, s * k, s * k)


__all__ = ["Golgi", "StripChart", "SixPack", "Crag", "Iron", "MID", "C"]
