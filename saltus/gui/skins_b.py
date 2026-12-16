"""Dojo, Raked sand, Answer sheet, Halma, Op art."""
from __future__ import annotations

import math
import random

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen

from .skin import GROUPS, L, PAGES, R, V, Ext, Hot, Skin, alpha, arc_text_level, blob, ease, mix, spread
from .skins_a import frac, rect

NP = len(PAGES)
LV, RV = int(L | V), int(R | V)


class Dojo(Skin):
    id, name, trans, radius = "dojo", "Dojo", "doors", 2
    blurb = "A quiet training hall. Every drill is a wooden plaque, blank side out until you try it."
    display, body = ("Shippori Mincho", 1.0, True), ("Shippori Mincho", 1.0, False)
    words = {"start": "Space to begin", "pr": "A new best.", "done": "Bow out", "again": "Once more", "go": "Go"}
    variants = [("Day", dict(window="#ece3d0", base="#ece3d0", surface="#f7f1e2", accent="#e2bd86", secondary="#cfa56c", border="#5d3b23", outline="#a3231c", text="#2b1a0f", danger="#a3231c",
                             beam="#4c2f1c", grain="#6d4628", mat="#b7b274", matl="#9b965a", edge="#26351f", pla="#e2bd86", off="#cfa56c", offt="#5a4020", ink="#1c1510", beamt="#f2dfba", rope="#7d1d18")),
                ("Lantern", dict(window="#1f1610", base="#1f1610", surface="#2d2118", accent="#5c3f27", secondary="#7a5534", border="#8a6138", outline="#ffb45c", text="#f5e3c0", danger="#ff8a70",
                                 beam="#120b07", grain="#2c1c11", mat="#3b3a22", matl="#2c2b18", edge="#12190e", pla="#a9783f", off="#5c4128", offt="#d5b487", ink="#ffcf8a", beamt="#f5e3c0", rope="#c24a3a"))]

    def _wood(self, r, x, y, w, h, n):
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{self.c["beam"]}"/>' + "".join(
            f'<path d="M{x} {y + k * h / n:.0f}Q{x + w / 2} {y + k * h / n + r.uniform(-6, 6):.0f} {x + w} {y + k * h / n + r.uniform(-3, 3):.0f}" stroke="{self.c["grain"]}" stroke-width="1" fill="none" opacity=".5"/>' for k in range(1, n))

    def backdrop(self, e):
        return rect(e, self.c["window"]) + self._wood(random.Random(2), e.x0, e.y0, e.w, 84, 9)

    def calm(self, e):
        return rect(e, self.c["window"]) + f'<rect x="{e.x0 + 9:.0f}" y="{e.y0 + 9:.0f}" width="{e.w - 18:.0f}" height="{e.h - 18:.0f}" fill="none" stroke="{self.c["beam"]}" stroke-width="18"/>'

    def nav(self, e, page):
        w = min(128, (e.w - 250) / NP)
        x = e.x1 - 20 - w * NP
        return [QRectF(x + i * w, e.y0 + 20, w - 6, 44) for i in range(NP)]

    def content(self, e):
        return QRectF(e.x0 + 14, e.y0 + 90, e.w - 28, e.h - 98)

    def paint_nav(self, p, i, name, r, on, hov):
        if i == 0:
            self.t(p, QRectF(r.x() - 215 if r.x() > 235 else 22, r.y() - 8, 200, 58), "Saltus", 38, "display", self.c["beamt"], LV)
        if on or hov:
            self.shape(p, r, 3, alpha(self.c["pla"], 1 if on else .3 * hov))
        self.t(p, r, name, 19, color="#2b1a0f" if on else self.c["beamt"])

    def art(self, d, e):
        c, r = self.c, random.Random(2)
        s = self._wood(r, e.x0, 118, 820 - e.x0, 16, 3) + self._wood(r, 820, 84, 18, 550, 3)
        s += f'<rect x="{e.x0}" y="634" width="{e.w}" height="{e.y1 - 634}" fill="{c["mat"]}"/>' + "".join(f'<path d="M{e.x0} {y}H{e.x1}" stroke="{c["matl"]}" stroke-width="1"/>' for y in range(638, int(e.y1), 5))
        s += "".join(f'<rect x="{x}" y="634" width="14" height="{e.y1 - 634}" fill="{c["edge"]}"/>' for x in (400, 820)) + f'<rect x="{e.x0}" y="634" width="{e.w}" height="10" fill="{c["beam"]}"/>'
        return s + "".join(f'<path d="M{h.x + 19} 128V152" stroke="{c["rope"]}" stroke-width="3"/>' for h in self.hots(d, e) if h.look == "plaque")

    def hots(self, d, e):
        hs, x = [Hot("go", 890, 160, 280, 280, "Go", d["next_name"], "go")], 18
        for g in GROUPS:
            for i in [i for i in d["order"] if d["drills"][i]["group"] == g]:
                hs.append(Hot("drill:" + i, x, 150, 38, 250, d["drills"][i]["short"], "", "plaque", int(d["drills"][i]["lv"] is None)))
                x += 42
            x += 8
        for i, (k, a, b) in enumerate((("s5", "5 minutes", "a short practice"), ("s15", "15 minutes", "a full practice"), ("sopen", "Open-ended", "until you bow out"))):
            hs.append(Hot(k, 30 + i * 258, 446, 242, 104, a, b, "paper"))
        return hs + [Hot("mixed", 30, 690, 340, 84, "Adaptive gauntlet", "no settling in", "ink"), Hot("daily", 440, 690, 350, 84, "Daily trial", d["daily"], "red"),
                     Hot("cool", 860, 690, 340, 84, "Cool down", "one quiet minute", "paper"), Hot("reroll", 930, 466, 200, 44, "another drill", "", "small")]

    def paint_hot(self, p, h, hov, d):
        c = self.c
        if h.look == "go":
            self.t(p, QRectF(h.x, h.y + 62, h.w, 88), "Go", 70, "display", mix(c["ink"], "#a3231c" if not self.v else "#ffffff", hov))
            self.t(p, QRectF(h.x + 40, h.y + 152, h.w - 80, 28), h.sub, 20)
            self.t(p, QRectF(h.x + 40, h.y + 180, h.w - 80, 24), d["why"], 16)
        elif h.look == "plaque":
            hot = h.id == "drill:" + d["next"]
            p.save()
            p.translate(h.x + 19, 130)
            p.rotate(3 * hov)
            p.translate(-19, 20)
            q = QRectF(0, 0, h.w, h.h)
            self.shape(p, q.translated(2, 5), 3, alpha("#000000", .25))
            self.shape(p, q, 3, "#a3231c" if hot else mix(c["off"] if h.n else c["pla"], "#ffffff", .2 * hov))
            p.translate(h.w / 2, 14)
            p.rotate(90)
            ink = "#ffffff" if hot else c["offt"] if h.n else "#2b1a0f"
            self.t(p, QRectF(0, -19, h.h - 22, 38), h.title, 19, "display", ink, LV)
            p.restore()
        elif h.look == "small":
            self.t(p, h.r, h.title, 18)
            p.setPen(QPen(alpha(c["text"], .4 + .6 * hov), 1.5))
            p.drawLine(QPointF(h.x + 30, h.y + 38), QPointF(h.x + h.w - 30, h.y + 38))
        else:
            fill, ink = {"paper": (c["surface"], c["text"]), "ink": ("#1c1510", "#f2dfba"), "red": ("#a3231c", "#ffffff")}[h.look]
            self.shape(p, h.r, 0, mix(fill, ink, .1 * hov), c["border"] if h.look == "paper" else None, 5)
            self.two(p, h.r.adjusted(8, 0, -8, 0), h.title, h.sub, 25, 16, ink)

    def _enso(self, p, c, r, t, col):
        n, r0 = 90, random.Random(4)
        for k in range(int(n * t)):
            a = -1.9 + k / n * 5.75
            w = r * .19 * (1 - .55 * k / n) * r0.uniform(.9, 1.06)
            p.setPen(QPen(QColor(col), w, Qt.SolidLine, Qt.RoundCap))
            b = a + 5.75 / n
            p.drawLine(QPointF(c.x() + math.cos(a) * r, c.y() + math.sin(a) * r), QPointF(c.x() + math.cos(b) * r, c.y() + math.sin(b) * r))

    def over(self, p, d, e, t):
        for g in GROUPS:
            xs = [h for h in self.hots(d, e) if h.id.startswith("drill:") and d["drills"][h.id[6:]]["group"] == g]
            self.t(p, QRectF(xs[0].x - 14, 90, xs[-1].x + 38 - xs[0].x + 28, 26), g, 16, "display")
        self._enso(p, QPointF(1030, 300), 150, ease(t), self.c["ink"])
        blank = sum(v["lv"] is None for v in d["drills"].values())
        self.t(p, QRectF(30, 566, 760, 30), f"{d['today']}  " + (f"{blank} plaque{'s' * (blank != 1)} still blank." if blank else "Every plaque is turned."), 18, align=LV)
        if d["weak"]:
            self.t(p, QRectF(30, 596, 760, 28), f"Below your usual lately: {d['weak']}", 17, align=LV)

    def go(self, p, d, e, t):
        self._enso(p, QPointF(1030, 300), 150, t, "#a3231c" if not self.v else "#ffffff")

    def button(self, p, r, hov, down, strong, on):
        c, q = self.c, r.adjusted(1, 1, -2, -4)
        self.shape(p, q.translated(1.5, 3), 3, alpha("#000000", .25))
        fill = QColor("#a3231c") if strong else QColor("#4c2f1c" if not self.v else "#f0c27c") if on else mix(c["pla"] if not self.v else c["accent"], "#ffffff", .1 * hov)
        self.shape(p, q.translated(0, 1.5 * down), 3, fill)
        return QColor("#ffffff") if strong else QColor("#f2dfba" if on and not self.v else "#2b1a0f" if on or not self.v else c["text"])

    def card(self, p, r, hov, focus):
        self.shape(p, r.adjusted(1, 1, -1, -1), 0, mix(self.c["surface"], self.c["accent"], hov * .6), "#a3231c" if focus else self.c["border"], 2.5)

    def breath(self, p, c, r, f):
        self._enso(p, c, r * .82, .04 + .96 * f, self.c["ink"])


class RakedSand(Skin):
    id, name, trans, radius, heavy = "sand", "Raked sand", "slow", 6, False
    blurb = "A dry garden with almost no interface. Stones grow moss when you neglect them."
    display, body = ("Zen Antique", 1.0, False), ("Zen Antique", 1.0, False)
    words = {"start": "Space when you're ready", "pr": "Further than before.", "done": "Leave the garden", "again": "Walk it again", "go": "Go"}
    variants = [("Day", dict(window="#d8d0c0", base="#d8d0c0", surface="#e6dfd1", accent="#c6bca6", secondary="#a89d84", border="#8c8371", outline="#2f302e", text="#2b2a26", danger="#8f2d1d",
                             line="#b3a992", lite="#ece6d9", shade="#8c8371", rock="#4b4d4f", big="#34363a", bar="#2f302e", moss="#66763f", rt="#f1ece0", bt="#f1ece0", sub="#c9d19e")),
                ("Moonlight", dict(window="#23272e", base="#23272e", surface="#2d323b", accent="#3b424d", secondary="#525b69", border="#647082", outline="#dfe6f2", text="#dfe6f2", danger="#ff9a88",
                                   line="#15181d", lite="#3a414c", shade="#12151a", rock="#59616d", big="#7d8796", bar="#14171b", moss="#4f6a52", rt="#f3f6fb", bt="#dfe6f2", sub="#a9c9ae"))]
    ST = [(250, 210), (560, 150), (905, 235), (1030, 540), (365, 560), (130, 455)]
    GO = (640, 405)

    def backdrop(self, e, calm=True):
        c, s, y = self.c, rect(e, self.c["window"]), e.y0 - 20
        while y < e.y1 + 20:
            pts = "L".join(f"{e.x0 + i * (e.w / 50):.0f} {y + math.sin((e.x0 + i * e.w / 50) / 210 + y / 300) * 5:.1f}" for i in range(51))
            s += f'<path d="M{pts}" fill="none" stroke="{c["line"]}" stroke-width="2.4"/><path d="M{pts}" fill="none" stroke="{c["lite"]}" stroke-width="1.5" transform="translate(0 3)"/>'
            y += 11 if not calm else 22
        return s

    def nav(self, e, page):
        return [QRectF(x, e.y1 - 70, w - 6, 44) for x, w in spread(PAGES, e.x0 + 20, e.x0 + 20 + min(1000 if page else 690, e.w - 40), 26)]

    def content(self, e):
        return QRectF(e.x0 + 20, e.y0 + 12, e.w - 40, e.h - 118)

    def paint_nav(self, p, i, name, r, on, hov):
        c = self.c
        if i == 0:
            p.fillRect(QRectF(r.x() - 400, r.y() - 26, 6000, 400), QColor(c["bar"]))
        self.t(p, r, name, 18, color=c["bt"])
        k = 1 if on else hov
        if k:
            p.setPen(QPen(alpha(c["bt"], k), 2))
            p.drawLine(QPointF(r.center().x() - r.width() * .36 * k, r.bottom()), QPointF(r.center().x() + r.width() * .36 * k, r.bottom()))

    def ground(self, e, scene):
        return self.backdrop(e, not scene)

    def _stones(self, d):
        return [(g, x, y, 36 + 40 * frac(d["groups"][g])) for g, (x, y) in zip(GROUPS, self.ST)] + [("Go", *self.GO, 112)]

    def art(self, d, e):
        c, r, s = self.c, random.Random(9), ""
        for g, x, y, q in self._stones(d):
            k = 7 if g == "Go" else 4
            s += f'<ellipse cx="{x}" cy="{y}" rx="{q * 1.15 + k * 12 + 6:.0f}" ry="{q * .9 + k * 12 + 6:.0f}" fill="{c["window"]}"/>'
            for i in range(k):
                a, b = q * 1.15 + 12 + i * 12, q * .9 + 12 + i * 12
                s += f'<ellipse cx="{x}" cy="{y}" rx="{a:.0f}" ry="{b:.0f}" fill="none" stroke="{c["line"]}" stroke-width="2.6"/><ellipse cx="{x}" cy="{y + 3}" rx="{a:.0f}" ry="{b:.0f}" fill="none" stroke="{c["lite"]}" stroke-width="1.6"/>'
        for g, x, y, q in self._stones(d):
            b = blob(r, x, y, q, 10, 1.12, .86, .12)
            s += f'<path d="{b}" fill="{c["shade"]}" transform="translate(6 12)"/><path d="{b}" fill="{c["big"] if g == "Go" else c["rock"]}"/>'
            old = d["idle"].get(g)
            if g != "Go" and old is not None and old > 7:          # moss, after a week alone
                for _ in range(min(7, int(old / 5) + 1)):
                    a = r.uniform(.4, 2.8)
                    s += f'<ellipse cx="{x + math.cos(a) * q * 1.05:.0f}" cy="{y + math.sin(a) * q * .8:.0f}" rx="{r.uniform(12, 24):.0f}" ry="{r.uniform(7, 13):.0f}" fill="{c["moss"]}"/>'
        return s

    def hots(self, d, e):
        hs = [Hot("go", self.GO[0] - 105, self.GO[1] - 84, 210, 168, "Go", d["next_name"], "go")]
        hs += [Hot("group:" + g, x - 64, y - 30, 128, 60, g, arc_text_level(d["groups"][g]), "stone", i) for i, (g, x, y, q) in enumerate(self._stones(d)[:6])]
        x = e.x1 - 474
        for k, a, w in (("session", "Session", 84), ("mixed", "Gauntlet", 96), ("daily", "Daily", 70), ("cool", "Cool down", 106), ("reroll", "Another", 90)):
            hs.append(Hot(k, x, e.y1 - 70, w, 44, a, "", "foot"))
            x += w + 4
        return hs + [Hot("rest", e.x1 - 270, e.y0 + 40, 230, 60, "Sit for a while", "", "sit")]

    def paint_hot(self, p, h, hov, d):
        c = self.c
        if h.look == "go":
            ink = c["rt"]
            self.t(p, QRectF(h.x, h.y + 28, h.w, 72), "Go", 60, "display", ink)
            self.t(p, QRectF(h.x + 18, h.y + 100, h.w - 36, 28), h.sub, 19, color=ink)
        elif h.look == "stone":
            if hov:
                p.setBrush(Qt.NoBrush)
                for k in range(2):
                    p.setPen(QPen(alpha(c["text"], .5 * hov), 2))
                    q = self._stones(d)[h.n][3]
                    p.drawEllipse(h.r.center(), q * 1.15 + 18 + k * 24 * hov, q * .9 + 18 + k * 24 * hov)
            self.two(p, h.r.adjusted(4, 0, -4, 0), h.title, h.sub, 18, 13, c["rt"])
        elif h.look == "sit":
            self.shape(p, h.r, 4, mix(c["bar"], c["bt"], .15 * hov))
            self.t(p, h.r, h.title, 21, color=c["bt"])
        else:
            self.t(p, h.r, h.title, 18, color=mix(c["sub"], c["bt"], hov))

    def over(self, p, d, e, t):
        q = QRectF(e.x0 + 40, e.y0 + 30, 250, 74)
        p.fillRect(q, QColor(self.c["window"]))
        self.t(p, QRectF(q.x() + 12, q.y() + 2, 230, 44), "Saltus", 36, "display", align=LV)
        self.t(p, QRectF(q.x() + 12, q.y() + 46, 230, 24), d["today"], 15, align=LV)

    def go(self, p, d, e, t):
        p.setBrush(Qt.NoBrush)
        for k in range(6):
            f = t * 1.4 - k * .12
            if 0 < f < 1:
                p.setPen(QPen(alpha(self.c["text"], .55 * (1 - f)), 3))
                p.drawEllipse(QPointF(*self.GO), 130 + 560 * f, 105 + 440 * f)

    def button(self, p, r, hov, down, strong, on):
        c = self.c
        fill = QColor(c["bar"]) if strong or on else mix(c["accent"], c["text"], .12 * hov + .08 * down)
        self.shape(p, r.adjusted(1, 1, -1, -1), 4, mix(fill, c["bt"], .12 * hov) if strong else fill)
        return QColor(c["bt"]) if strong or on else QColor(c["text"])

    def card(self, p, r, hov, focus):
        self.shape(p, r, 4, mix(self.c["surface"], self.c["accent"], hov * .7), self.c["outline"] if focus else None, 2)

    def breath(self, p, c, r, f):
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(self.c["window"]))
        p.drawEllipse(c, r * 1.12, r * .93)
        p.setBrush(Qt.NoBrush)
        for k in range(7):
            q = r * (.38 + .09 * k * (.35 + .75 * f))
            p.setPen(QPen(QColor(self.c["line"]), 3))
            p.drawEllipse(c, q * 1.15, q * .95)
            p.setPen(QPen(QColor(self.c["lite"]), 1.8))
            p.drawEllipse(c + QPointF(0, 3), q * 1.15, q * .95)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(self.c["big"]))
        p.drawEllipse(c, r * .36, r * .3)


class AnswerSheet(Skin):
    id, name, trans, radius = "answers", "Answer sheet", "feed", 0
    blurb = "The bubble form from every test you ever took, graded in red pen."
    display, body = ("Azeret Mono", .88, True), ("Azeret Mono", .88, False)
    words = {"start": "Space to open your booklet", "pr": "A+. New PR.", "done": "Hand it in", "again": "Retake", "go": "GO"}
    variants = [("Form", dict(window="#e6f3e2", base="#e6f3e2", surface="#f6fcf3", accent="#cfe6ca", secondary="#a9cfa6", border="#14663c", outline="#14663c", text="#14532f", danger="#b01c2b",
                              g="#14663c", gt="#ffffff", pencil="#3a3a40", pt="#ffffff", red="#b01c2b", tick="#111111")),
                ("Negative", dict(window="#14202a", base="#14202a", surface="#1a2a36", accent="#263c4c", secondary="#355468", border="#8fd0f0", outline="#8fd0f0", text="#c5e8f8", danger="#ff9b8c",
                                  g="#8fd0f0", gt="#0d1820", pencil="#f2efe4", pt="#14202a", red="#ff9b8c", tick="#e8f6fd"))]

    def backdrop(self, e):
        return rect(e, self.c["window"]) + "".join(f'<rect x="{e.x0 + 10}" y="{e.y0 + 30 + i * 22:.0f}" width="26" height="9" fill="{self.c["tick"]}"/>' for i in range(int((e.h - 50) / 22) + 1))

    def nav(self, e, page):
        return [QRectF(e.x0 + 62, e.y0 + 142 + i * 45, 196, 42) for i in range(NP)]

    def content(self, e):
        return QRectF(e.x0 + 284, e.y0 + 12, e.w - 296, e.h - 24)

    def _box(self, p, r, title):
        self.shape(p, r, 0, self.c["surface"], self.c["g"], 2)
        p.fillRect(QRectF(r.x(), r.y(), r.width(), 30), QColor(self.c["g"]))
        self.t(p, QRectF(r.x() + 12, r.y(), r.width() - 20, 30), title, 17, "display", self.c["gt"], LV)

    def _bub(self, p, c, f, ch, w=34):
        p.setBrush(QColor(self.c["window"]))
        p.setPen(QPen(QColor(self.c["g"]), 2))
        p.drawEllipse(c, w / 2, w * .36)
        if f < 1:
            self.t(p, QRectF(c.x() - 16, c.y() - 11, 32, 22), ch, 14, color=self.c["text"])
        if f > 0:                                        # pencilled in, side to side
            clip = QPainterPath()
            clip.addEllipse(c, w / 2 + 1.5, w * .36 + 1.5)
            p.save()
            p.setClipPath(clip)
            p.setPen(QPen(QColor(self.c["pencil"]), 6, Qt.SolidLine, Qt.RoundCap))
            n = 9
            for k in range(int(n * f + .99)):
                x = c.x() - w / 2 + k * w / (n - 1)
                p.drawLine(QPointF(x - 5, c.y() + w * .4), QPointF(x + 5, c.y() - w * .4))
            p.restore()

    def paint_nav(self, p, i, name, r, on, hov):
        if i == 0:
            self.t(p, QRectF(r.x() - 2, r.y() - 118, 240, 62), "SALTUS", 42, "display", align=LV)
            self._box(p, QRectF(r.x() - 12, r.y() - 40, 220, 45 * NP + 52), "PAGE")
        self._bub(p, QPointF(r.x() + 20, r.center().y()), 1 if on else hov, "ABCDEFGH"[i])
        self.t(p, r.adjusted(48, 0, 0, 0), name, 18, align=LV)

    def hots(self, d, e):
        x = e.x0 + 300
        hs = [Hot("go", e.x0 + 70, 590, 320, 178, "GO", f"{d['next_name']}, 90 s", "go")]
        hs += [Hot("group:" + g, x + 12, 150 + i * 58, 512, 48, f"{i + 1}. {g}", "", "row", i) for i, g in enumerate(GROUPS)]
        for i, (k, a) in enumerate((("s5", "Session, 5 minutes"), ("s15", "Session, 15 minutes"), ("sopen", "Session, open-ended"), ("mixed", "Adaptive gauntlet"), ("reroll", "Ask me something else"))):
            hs.append(Hot(k, e.x0 + 430, 578 + i * 41, 400, 39, a, "", "pick", i))
        w = e.x1 - e.x0 - 900
        return hs + [Hot("daily", e.x0 + 878, 576, w, 70, "Daily", d["daily"], "pick", 0), Hot("cool", e.x0 + 862, 690, w + 16, 94, "Cool down", "Pencils down for one minute.", "dash")]

    def paint_hot(self, p, h, hov, d):
        c = self.c
        if h.look == "go":
            p.save()
            p.translate(h.r.center())
            p.rotate(-1)
            q = QRectF(-h.w / 2, -h.h / 2, h.w, h.h)
            self.shape(p, q, h.h / 2, mix(c["pencil"], c["g"], .5 * hov))
            self.two(p, q.adjusted(30, 0, -30, 0), "GO", h.sub, 66, 16, c["pt"])
            p.restore()
        elif h.look == "row":
            self.t(p, QRectF(h.x + 6, h.y, 180, h.h), h.title, 18, align=LV, bold=hov > .5)
            lv = d["groups"][h.title[3:]]
            for k in range(7):
                self._bub(p, QPointF(h.x + 214 + k * 45, h.r.center().y()), float(lv is not None and k == min(6, round(lv / 10))), str(k * 10))
        elif h.look == "pick":
            self._bub(p, QPointF(h.x + 22, h.r.center().y()), 1 if (h.id == "daily" and d["played"]) else hov, "ABCDE"[h.n])
            self.t(p, h.r.adjusted(52, 0, 0, 0), f"{h.title}: {h.sub}" if h.sub else h.title, 18, align=LV)
        else:
            p.setBrush(alpha(c["accent"], hov))
            p.setPen(QPen(QColor(c["g"]), 2, Qt.DashLine))
            p.drawRect(h.r)
            self.two(p, h.r.adjusted(10, 0, -10, 0), h.title, h.sub, 19, 15, role="body")

    def over(self, p, d, e, t):
        c = self.c
        self.t(p, QRectF(e.x0 + 300, 22, 560, 60), "Use a No. 2 pencil only. " + d["today"], 16, align=LV)
        self.t(p, QRectF(e.x0 + 862, 78, 330, 22), "", 14)
        red, r = QColor(c["red"]), QRectF(e.x0 + 884, 150, e.x1 - e.x0 - 910, 330)
        from PySide6.QtGui import QFont
        f = QFont("Caveat")
        f.setBold(True)
        p.save()
        p.setOpacity(ease(t))
        p.translate(r.x(), r.y())
        p.rotate(-2)
        f.setPixelSize(88)
        p.setFont(f)
        p.setPen(red)
        p.drawText(QRectF(0, 0, r.width(), 92), LV, d["score"])
        f.setPixelSize(30)
        p.setFont(f)
        for i, s in enumerate(d["marks"]):
            p.drawText(QRectF(0, 100 + i * 40, r.width(), 40), LV, s)
        p.restore()

    def art(self, d, e):
        return ""

    def under(self, p, d, e, mouse=None, t=1.0):
        x = e.x0
        self._box(p, QRectF(x + 300, 102, 540, 412), "SECTION 1. SKILLS")
        self._box(p, QRectF(x + 50, 530, 790, 262), "SECTION 2. MARK ONE")
        self._box(p, QRectF(x + 862, 102, e.w - 884, 412), "SCORE")
        self._box(p, QRectF(x + 862, 530, e.w - 884, 140), "DAILY")

    def go(self, p, d, e, t):
        q = QRectF(e.x0 + 70, 590, 320, 178).adjusted(-8, -8, 8, 8)
        p.setPen(QPen(QColor(self.c["red"]), 5, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawArc(q, 80 * 16, int(-380 * 16 * ease(t)))

    def button(self, p, r, hov, down, strong, on):
        c, q = self.c, r.adjusted(1, 1, -1, -1)
        self.shape(p, q, q.height() / 2, c["pencil"] if strong or on else mix(c["surface"], c["g"], .16 * hov + .1 * down), None if strong or on else c["g"], 2)
        return QColor(c["pt"]) if strong or on else QColor(c["text"])

    def card(self, p, r, hov, focus):
        self.shape(p, r.adjusted(1, 1, -1, -1), 0, mix(self.c["surface"], self.c["accent"], hov * .8), self.c["red"] if focus else self.c["g"], 2)

    def breath(self, p, c, r, f):
        p.setBrush(QColor(self.c["surface"]))
        p.setPen(QPen(QColor(self.c["g"]), 5))
        p.drawEllipse(c, r, r * .74)
        clip = QPainterPath()
        clip.addEllipse(c, r * .97, r * .71)
        p.save()
        p.setClipPath(clip)
        p.setPen(QPen(QColor(self.c["pencil"]), 17, Qt.SolidLine, Qt.RoundCap))
        for k in range(int(24 * f + .5)):
            x = c.x() - r + k * r * 2 / 23
            p.drawLine(QPointF(x - 16, c.y() + r * .76), QPointF(x + 16, c.y() - r * .76))
        p.restore()


def meander(p, x, y, n, col, u=10.0):
    p.setPen(QPen(QColor(col), u * .4, Qt.SolidLine, Qt.FlatCap, Qt.MiterJoin))
    p.setBrush(Qt.NoBrush)
    for i in range(n):
        ox = x + i * 6 * u
        p.drawPolyline([QPointF(ox + a * u, y + b * u) for a, b in ((0, 5), (0, 0), (5, 0), (5, 4), (2, 4), (2, 2), (3, 2))])
    p.drawLine(QPointF(x, y + 5 * u), QPointF(x + n * 6 * u, y + 5 * u))


class Halma(Skin):
    id, name, trans, radius = "halma", "Halma", "turn", 0
    blurb = "A painted Greek vase. Halma is Greek for leap, which is what saltus means too."
    display, body = ("Cinzel", .94, True), ("Cinzel", .95, False)
    words = {"start": "Space to leap", "pr": "A laurel: new PR.", "done": "Leave the contest", "again": "Leap again", "go": "GO"}
    variants = [("Red figure", dict(window="#16100c", base="#16100c", surface="#211812", accent="#3a2618", secondary="#5c3a22", border="#cf6a35", outline="#f0d9b0", text="#f0d9b0", danger="#ff8a70",
                                    ground="#16100c", fig="#cf6a35", lite="#ec8d55", disk="#cf6a35", man="#16100c", onfig="#16100c")),
                ("Black figure", dict(window="#d98450", base="#d98450", surface="#e59a69", accent="#c8713d", secondary="#a9572a", border="#1a110b", outline="#1a110b", text="#1a110b", danger="#6b0f0a",
                                      ground="#d98450", fig="#1a110b", lite="#3b1c0c", disk="#1a110b", man="#d98450", onfig="#f3c9a4"))]
    ICON = ['<path d="M-30 0Q0 -30 30 0Q0 30 -30 0Z" fill="F"/><circle r="10" fill="G"/>',
            '<path d="M-20 26L-28 -10Q-28 -28 0 -28Q28 -28 28 -10L20 26Z" fill="F"/><path d="M-28 -10Q-44 -6 -24 12M28 -10Q44 -6 24 12" stroke="F" stroke-width="5" fill="none"/>',
            '<path d="M0 -30V30M-28 -14H28" stroke="F" stroke-width="6"/><path d="M-40 12Q-28 26 -16 12ZM16 12Q28 26 40 12Z" fill="F"/><path d="M-28 -14L-40 12M-28 -14L-16 12M28 -14L16 12M28 -14L40 12" stroke="F" stroke-width="2"/>',
            '<path d="M-26 28V-12L0 -30L26 -12V28" fill="F"/><path d="M-12 28V-4M0 28V-4M12 28V-4" stroke="G" stroke-width="5"/>',
            '<path d="M0 -30L28 24H-28Z" fill="F"/><path d="M0 -8L12 14H-12Z" fill="G"/>',
            '<path d="M-22 -26Q-30 10 0 12Q30 10 22 -26" stroke="F" stroke-width="7" fill="none"/><path d="M-22 -18H22M-8 -18V10M8 -18V10M-12 12H12V28H-12Z" stroke="F" stroke-width="3" fill="F"/>']

    def backdrop(self, e):
        return rect(e, self.c["window"])

    def nav(self, e, page):
        return [QRectF(x, e.y1 - 66 if page else 730, w - 3, 46) for x, w in (spread(PAGES, e.x0 + 24, e.x1 - 24, 60) if page else spread(PAGES, 582, 1220, 20))]

    def content(self, e):
        return QRectF(e.x0 + 20, e.y0 + 16, e.w - 40, e.h - 116)

    def paint_nav(self, p, i, name, r, on, hov):
        page = r.y() != 730
        if i == 0 and page:
            p.setPen(QPen(QColor(self.c["fig"]), 3))
            p.drawLine(QPointF(r.x() - 10, r.y() - 8), QPointF(r.x() + 6000, r.y() - 8))
        self.t(p, r, name, 17 if page else 15, "display", self.c["lite"] if on else self.c["text"])
        k = 1 if on else hov
        if k:
            p.setPen(QPen(alpha(self.c["fig"], k), 3))
            p.drawLine(QPointF(r.center().x() - 24 * k, r.bottom() - 4), QPointF(r.center().x() + 24 * k, r.bottom() - 4))

    def art(self, d, e):
        c = self.c
        s = f'<circle cx="620" cy="402" r="226" fill="{c["disk"]}"/><circle cx="620" cy="402" r="212" fill="none" stroke="{c["man"]}" stroke-width="5"/>'
        for i in range(6):
            x, y = (34 if i < 3 else 874), 180 + i % 3 * 156
            s += f'<path d="M{x} {y + 140}H{x + 332}" stroke="{c["fig"]}" stroke-width="3"/>' + "".join(f'<path d="M{x + k * 18 + 6} {y + 140}q6 -14 12 0" stroke="{c["fig"]}" stroke-width="2.5" fill="none"/>' for k in range(18))
            s += f'<g transform="translate({x + 46} {y + 62})">{self.ICON[i].replace(chr(34) + "F" + chr(34), chr(34) + c["fig"] + chr(34)).replace(chr(34) + "G" + chr(34), chr(34) + c["ground"] + chr(34))}</g>'
        return s

    def _man(self, p, x, y, a=0.0, s=1.0):
        """The long jumper, weights in hand."""
        c = self.c
        p.save()
        p.translate(x, y)
        p.rotate(a)
        p.scale(s, s)
        p.setBrush(Qt.NoBrush)

        def limb(w, *pts):
            path = QPainterPath(QPointF(*pts[0]))
            for q in pts[1:]:
                path.quadTo(QPointF(*q[:2]), QPointF(*q[2:])) if len(q) == 4 else path.lineTo(QPointF(*q))
            p.setPen(QPen(QColor(c["man"]), w, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.drawPath(path)
        limb(46, (-22, 34), (-6, -14, 18, -62))
        limb(27, (-20, 38), (24, 46, 62, 24), (112, 48))
        limb(17, (62, 24), (112, 48), (132, 40))
        limb(25, (-24, 40), (-30, 78, -66, 84), (-118, 62))
        limb(15, (-66, 84), (-118, 62), (-132, 78))
        limb(17, (20, -64), (60, -58, 84, -34), (126, -44))
        limb(17, (14, -60), (-22, -54, -44, -24), (-76, -34))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(c["man"]))
        p.drawEllipse(QPointF(38, -104), 24, 27)
        for tri in (((54, -112), (68, -98), (56, -94)), ((52, -84), (62, -70), (40, -78))):
            p.drawPolygon([QPointF(*q) for q in tri])
        p.drawRoundedRect(QRectF(116, -62, 34, 32), 14, 14)
        p.drawRoundedRect(QRectF(-96, -52, 34, 32), 14, 14)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(c["disk"]), 5))
        path = QPainterPath(QPointF(14, -108))
        path.quadTo(QPointF(36, -124), QPointF(62, -112))
        p.drawPath(path)
        p.restore()

    def hots(self, d, e):
        hs = [Hot("go", 500, 500, 240, 90, "GO", d["next_name"], "go")]
        hs += [Hot("group:" + g, 124 if i < 3 else 964, 196 + i % 3 * 156, 242, 92, g, arc_text_level(d["groups"][g]), "band", i) for i, g in enumerate(GROUPS)]
        x = 34
        for k, a, w in (("session", "Session", 120), ("mixed", "Gauntlet", 138), ("daily", "Daily", 92), ("cool", "Cool down", 150)):
            hs.append(Hot(k, x, 724, w, 60, a, "", "box"))
            x += w + 10
        return hs + [Hot("reroll", 450, 36, 220, 44, "another contest", "", "small")]

    def paint_hot(self, p, h, hov, d):
        c = self.c
        if h.look == "go":
            self.shape(p, h.r, 45, mix(c["man"], c["disk"], .22 * hov))
            self.two(p, h.r.adjusted(20, 0, -20, 0), "GO", h.sub, 40, 15, c["onfig"] if self.v else c["text"], c["disk"] if self.v else c["text"])
            if self.v:
                self.two(p, h.r.adjusted(20, 0, -20, 0), "GO", h.sub, 40, 15, "#1a110b")
        elif h.look == "band":
            self.two(p, h.r, h.title, h.sub, 26, 17, mix(c["text"], c["lite"], hov), c["lite"], LV)
        elif h.look == "box":
            on = h.id == "mixed"
            self.shape(p, h.r.adjusted(1.5, 1.5, -1.5, -1.5), 0, mix(c["fig"] if on else c["ground"], c["fig"] if not on else c["lite"], 0 if on and not hov else .35 * hov), c["fig"], 3)
            self.t(p, h.r.adjusted(6, 0, -6, 0), h.title, 19, "display", c["onfig"] if on else c["text"])
        else:
            self.t(p, h.r, h.title, 15, color=mix(c["text"], c["lite"], hov))

    def over(self, p, d, e, t):
        self.t(p, QRectF(34, 22, 420, 66), "SALTVS", 50, "display", align=LV)
        self.two(p, QRectF(700, 28, 506, 60), d["today"], f"Daily: {d['daily']}    Gauntlet: {d['pr']}", 17, 16, align=RV, role="body")
        n = math.ceil((e.w - 40) / 60 * ease(t))
        n = min(n, int((e.w - 30) // 60))
        for y in (104, 652):
            meander(p, e.x0 + 20, y, n, self.c["fig"])
        self._man(p, 620, 372 + 30 * (1 - ease(t)))

    def go(self, p, d, e, t):
        c = self.c
        p.setPen(Qt.NoPen)                     # wipe the figure off the disk, then let him leap out of it
        p.setBrush(QColor(c["disk"]))
        p.drawEllipse(QPointF(620, 372), 168, 128)
        clip = QPainterPath()
        clip.addEllipse(QPointF(620, 402), 209, 209)
        p.save()
        p.setClipPath(clip)
        self._man(p, 620 + 330 * t, 372 - 150 * math.sin(math.pi * min(1, t * 1.1)), -14 + 34 * t)
        p.restore()

    def button(self, p, r, hov, down, strong, on):
        c, q = self.c, r.adjusted(1.5, 1.5, -1.5, -1.5)
        self.shape(p, q, 0, c["fig"] if strong or on else mix(c["surface"], c["fig"], .25 * hov + .1 * down), c["fig"], 2)
        return QColor(c["onfig"]) if strong or on else QColor(c["text"])

    def card(self, p, r, hov, focus):
        self.shape(p, r, 0, mix(self.c["surface"], self.c["accent"], hov))
        p.setPen(QPen(QColor(self.c["outline"] if focus else self.c["fig"]), 3))
        for y in (r.y() + 1.5, r.bottom() - 1.5):
            p.drawLine(QPointF(r.x(), y), QPointF(r.right(), y))

    def breath(self, p, c, r, f):
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(self.c["disk"]))
        s = r * (.5 + .48 * f)
        p.drawEllipse(c, s, s)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(self.c["man"]), 5))
        p.drawEllipse(c, s * .93, s * .93)
        p.save()
        p.setPen(QPen(QColor(self.c["fig"]), 4))
        for k in range(28):                             # laurel
            a = k / 28 * math.tau
            q = QPointF(c.x() + math.cos(a) * r * 1.08, c.y() + math.sin(a) * r * 1.08)
            p.drawLine(q, QPointF(q.x() + math.cos(a + .9) * 15, q.y() + math.sin(a + .9) * 15))
        p.restore()
        self._man(p, c.x(), c.y() + s * .02, 0, s / 190)


class OpArt(Skin):
    id, name, trans, radius = "opart", "Op art", "wave", 0
    blurb = "Black and white, and it argues with your eyes. The stripes lean toward your pointer. Skip it if stripes bother you."
    display, body = ("Unbounded", .82, True), ("Unbounded", .84, False)
    words = {"start": "Space to start", "pr": "New PR.", "done": "Done", "again": "Again", "go": "Go"}
    variants = [("White", dict(window="#ffffff", base="#ffffff", surface="#ffffff", accent="#e2e2e2", secondary="#bdbdbd", border="#000000", outline="#000000", text="#000000", danger="#b3141f", a="#000000", b="#ffffff")),
                ("Black", dict(window="#000000", base="#000000", surface="#000000", accent="#262626", secondary="#4a4a4a", border="#ffffff", outline="#ffffff", text="#ffffff", danger="#ff7b84", a="#ffffff", b="#000000"))]
    lively = True                                          # repaints as the pointer moves

    def backdrop(self, e):
        s, w = rect(e, self.c["b"]), 9
        y = e.y0 - 20
        while y < e.y1 + 20:                           # a strip of waves down the right-hand edge
            s += f'<path d="M{e.x1 - 34} {y:.0f}Q{e.x1 - 25} {y - 12:.0f} {e.x1 - 17} {y:.0f}T{e.x1 + 2} {y:.0f}" stroke="{self.c["a"]}" stroke-width="{w}" fill="none"/>'
            y += 18
        return s

    def nav(self, e, page):
        return [QRectF(e.x0 + 20, e.y0 + 118 + i * 52, 206, 44) for i in range(NP)]

    def content(self, e):
        return QRectF(e.x0 + 254, e.y0 + 8, e.w - 296, e.h - 16)

    def paint_nav(self, p, i, name, r, on, hov):
        c = self.c
        if i == 0:
            p.fillRect(QRectF(r.x() - 400, r.y() - 600, 400 + 220, 4000), QColor(c["b"]))
            p.fillRect(QRectF(r.x() + 220, r.y() - 600, 12, 4000), QColor(c["a"]))
            self.t(p, QRectF(r.x() + 4, r.y() - 92, 206, 60), "Saltus", 44, "display", align=LV)
        if on or hov:
            self.shape(p, QRectF(r.x(), r.y(), r.width() * (1 if on else hov), r.height()), 22, c["a"] if on else alpha(c["a"], .16))
        self.t(p, r.adjusted(18, 0, 0, 0), name, 18, "display", c["b"] if on else c["a"], LV)

    def _stripes(self, p, e, cx, cy, r, swell):
        x0 = e.x0 + 252

        def warp(x, y):
            dx, dy = x - cx, y - cy
            q = math.hypot(dx, dy)
            if q >= r or q == 0:
                return x, y
            f = 1 + (math.sin(q / r * math.pi / 2) * r / q - 1) * swell
            return cx + dx * f, cy + dy * f
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(self.c["a"]))
        n = int(e.h / 18) + 3
        ys = [e.y0 - 18 + k * 18 for k in range(n)]
        for i in range(int(e.w / 48) + 3):
            a, b = [], []
            for y in ys:
                o = x0 - 40 + math.sin(y / 130) * 16 + i * 48
                a.append(QPointF(*warp(o, y)))
                b.append(QPointF(*warp(o + 24, y)))
            path = QPainterPath(a[0])
            for q in a[1:] + b[::-1]:
                path.lineTo(q)
            path.closeSubpath()
            p.drawPath(path)

    CXY = (760, 400)

    def under(self, p, d, e, mouse=None, t=1.0):
        cx, cy = self.CXY
        if mouse is not None:
            cx += max(-60, min(60, (mouse.x() - cx) * .12))
            cy += max(-50, min(50, (mouse.y() - cy) * .12))
        p.fillRect(QRectF(e.x0, e.y0, e.w, e.h), QColor(self.c["b"]))
        self._stripes(p, e, cx, cy, 330, ease(t))

    def hots(self, d, e):
        hs = [Hot("go", 640, 280, 240, 240, "Go", d["next_name"], "go")]
        for k, a, b, x, y, w in (("session", "Session", "5, 15 or open", 300, 40, 250), ("mixed", "Gauntlet", "adaptive", 960, 40, 240), ("daily", "Daily", d["daily"], 300, 690, 250), ("cool", "Cool down", "1 minute", 960, 690, 240)):
            hs.append(Hot(k, x, y, w, 92, a, b, "box"))
        return hs + [Hot("reroll", 650, 740, 220, 44, "something else", "", "box")]

    def paint_hot(self, p, h, hov, d):
        c = self.c
        if h.look == "go":
            k = 120 + 10 * hov
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(c["b"]))
            p.drawEllipse(h.r.center(), k, k)
            p.setBrush(QColor(c["a"]))
            p.drawEllipse(h.r.center(), k - 14, k - 14)
            self.t(p, QRectF(h.x, h.y + 62, h.w, 74), "Go", 72, "display", c["b"])
            self.t(p, QRectF(h.x + 34, h.y + 142, h.w - 68, 26), h.sub, 17, color=c["b"])
        else:
            self.shape(p, h.r, 0, c["a"])
            q = h.r.adjusted(10 - 4 * hov, 10 - 4 * hov, -10 + 4 * hov, -10 + 4 * hov) if h.sub else h.r.adjusted(5, 5, -5, -5)
            self.shape(p, q, 0, c["b"])
            self.two(p, q.adjusted(8, 0, -8, 0), h.title, h.sub, 24 if h.sub else 17, 16)

    def over(self, p, d, e, t):
        for i, s in enumerate([d["today"], f"Daily: {d['daily']}", f"Gauntlet PR: {d['pr']}"] + (["Below usual:", d["weak"]] if d["weak"] else [])):
            self.t(p, QRectF(e.x0 + 24, 560 + i * 32, 208, 30), s, 15, align=LV)

    def go(self, p, d, e, t):
        p.setBrush(Qt.NoBrush)
        for k in range(7):
            q = 120 + (t * 900 - k * 60)
            if q > 120:
                p.setPen(QPen(QColor(self.c["b"] if k % 2 else self.c["a"]), 30))
                p.drawEllipse(QPointF(760, 400), q, q)

    def button(self, p, r, hov, down, strong, on):
        c, q = self.c, r.adjusted(1.5, 1.5, -1.5, -1.5)
        self.shape(p, q, 0, c["a"] if strong or on else mix(c["b"], c["a"], .14 * hov + .1 * down), c["a"], 3)
        return QColor(c["b"]) if strong or on else QColor(c["a"])

    def card(self, p, r, hov, focus):
        self.shape(p, r.adjusted(1.5, 1.5, -1.5, -1.5), 0, mix(self.c["b"], self.c["a"], .1 * hov), self.c["a"], 5 if focus else 3)

    def breath(self, p, c, r, f):
        p.setPen(Qt.NoPen)
        n = 9
        for k in range(n):
            q = r * (1 - (k / n) ** (1.6 - .9 * f))
            p.setBrush(QColor(self.c["a"] if k % 2 == 0 else self.c["b"]))
            p.drawEllipse(c, q, q)
