"""Themes.  A Skin decides how the whole app looks AND how it's laid out: where the pages are listed,
what the Train page is a picture of, how buttons and cards are drawn, what things are called and how
they move.  The drills are the exception: they always use the same plain look (drills/base.py), so
a score means the same thing in every theme.

Everything is drawn in a 1240 x 820 space that is scaled to the window.  When the window has another
shape there's spare room at the sides or top and bottom; ``Ext`` says how much, and backgrounds run into it."""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QByteArray, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QFontMetricsF, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtSvg import QSvgRenderer

from .. import qt_ui_kit as kit

W, H = 1240, 820
PAGES = ["Train", "Drills", "Challenges", "Progress", "Check", "Rest", "Friends", "Settings"]
GROUPS = ["Vision", "Memory", "Control", "Reasoning", "Spatial", "Precision"]
FONT_DIR = Path(__file__).resolve().parent.parent / "fonts"
L, R, C, V = Qt.AlignLeft, Qt.AlignRight, Qt.AlignHCenter, Qt.AlignVCenter
MID = int(C) | int(V)


@dataclass
class Ext:
    x0: float = 0
    y0: float = 0
    x1: float = W
    y1: float = H

    @property
    def w(self): return self.x1 - self.x0

    @property
    def h(self): return self.y1 - self.y0


@dataclass
class Hot:
    """Something to press on the Train page."""
    id: str
    x: float
    y: float
    w: float
    h: float
    title: str = ""
    sub: str = ""
    look: str = ""
    n: int = 0

    @property
    def r(self): return QRectF(self.x, self.y, self.w, self.h)


_fonts_loaded = False


def load_fonts() -> None:
    global _fonts_loaded
    if not _fonts_loaded:
        _fonts_loaded = True
        for f in sorted(FONT_DIR.glob("*.ttf")):
            QFontDatabase.addApplicationFont(str(f))


def ease(t: float) -> float:
    t = min(1.0, max(0.0, t))
    return 1 - (1 - t) ** 3


def spread(names, x0, x1, pad) -> list:
    """(x, width) for each name, sharing a row by how long the words are."""
    k = (x1 - x0 - pad * len(names)) / sum(len(n) for n in names)
    out, x = [], x0
    for n in names:
        out.append((x, len(n) * k + pad))
        x += len(n) * k + pad
    return out


def mix(a, b, f) -> QColor:
    a, b = QColor(a), QColor(b)
    return QColor.fromRgbF(*(x * (1 - f) + y * f for x, y in zip(a.getRgbF()[:3], b.getRgbF()[:3])))


def alpha(c, a) -> QColor:
    c = QColor(c)
    c.setAlphaF(a)
    return c


def blob(r: random.Random, x, y, s, n=9, sx=1.0, sy=1.0, rough=.16) -> str:
    """A lumpy closed shape, as an SVG path."""
    p = [(x + math.cos(i / n * math.tau) * s * sx * r.uniform(1 - rough, 1 + rough), y + math.sin(i / n * math.tau) * s * sy * r.uniform(1 - rough, 1 + rough)) for i in range(n)]
    d = f"M{(p[0][0] + p[-1][0]) / 2:.1f} {(p[0][1] + p[-1][1]) / 2:.1f}"
    for i in range(n):
        a, b = p[i], p[(i + 1) % n]
        d += f"Q{a[0]:.1f} {a[1]:.1f} {(a[0] + b[0]) / 2:.1f} {(a[1] + b[1]) / 2:.1f}"
    return d + "Z"


def render(svg: str, e: Ext, size, dpr: float) -> QPixmap:
    pm = QPixmap(int(size.width() * dpr), int(size.height() * dpr))
    pm.fill(Qt.transparent)
    doc = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{e.x0:.2f} {e.y0:.2f} {e.w:.2f} {e.h:.2f}">{svg}</svg>'
    ren = QSvgRenderer(QByteArray(doc.encode()))
    if not ren.isValid():
        raise ValueError("bad theme art")
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    ren.render(p, QRectF(pm.rect()))
    p.end()
    pm.setDevicePixelRatio(dpr)
    return pm


class Skin:
    id = "plain"
    name = "Plain"
    blurb = ""
    display = ("", 1.0, True)            # family, size factor, bold
    body = ("", 1.0, False)
    variants: list = []                  # [(label, palette dict)]; the first is the default
    radius = 12
    heavy = True                         # the body font has a bold
    trans = "fade"
    lively = False                       # repaint the Train page as the pointer moves
    scene = True                         # False: the ordinary widget version of the Train page
    words = {"start": "Space to start", "pr": "New PR.", "again": "Again", "done": "Done", "go": "Go"}
    moves = ""

    def __init__(self, variant: int = 0):
        self.v = variant if 0 <= variant < len(self.variants) else 0
        self.c = dict(self.variants[self.v][1]) if self.variants else {}

    def word(self, k: str) -> str:
        return self.words.get(k) or Skin.words[k]

    @property
    def kit_style(self):
        if not hasattr(self, "_style"):
            self._style = self.style()
        return self._style

    # ---- colours for the ordinary widgets
    def style(self) -> "kit.Style":
        keys = "window base surface accent secondary border outline text danger".split()
        return kit.Style(**{k: self.c[k] for k in keys}, text_outline=self.c["window"], corner_radius=self.radius, rounded_corners=self.radius > 0)

    # ---- type
    def font(self, px: float, role="body", bold=None, italic=False) -> QFont:
        fam, k, b = self.display if role == "display" else self.body
        f = QFont(fam) if fam else QFont()
        f.setPixelSize(max(11, round(px * k)))
        f.setBold((b if bold is None else bold) and (self.heavy or role == "display"))
        f.setItalic(italic)
        return f

    def t(self, p, r: QRectF, s: str, px: float, role="body", color=None, align=MID, bold=None, italic=False, wrap=False) -> None:
        """Text that always fits its box: it shrinks before it's cut off."""
        fl = int(align) | (int(Qt.TextWordWrap) if wrap else 0)
        f = self.font(px, role, bold, italic)
        while f.pixelSize() > 8:
            b = QFontMetricsF(f).boundingRect(r, fl, s)
            if b.width() <= r.width() + 1 and (b.height() <= r.height() + f.pixelSize() * .45):
                break
            f.setPixelSize(f.pixelSize() - 1)
        p.setFont(f)
        p.setPen(QColor(color or self.c["text"]))
        p.drawText(r, fl | int(Qt.TextDontClip), s)

    def two(self, p, r: QRectF, a: str, b: str, pa: float, pb: float, color=None, color2=None, align=MID, role="display", **k) -> None:
        """A title with a smaller line under it, centred together."""
        if not b:
            return self.t(p, r, a, pa, role, color, align, **k)
        hz = (align & ~int(Qt.AlignVertical_Mask))
        tot = pa * 1.18 + pb * 1.3
        y = r.center().y() - tot / 2
        self.t(p, QRectF(r.x(), y, r.width(), pa * 1.18), a, pa, role, color, hz | int(V), **k)
        self.t(p, QRectF(r.x(), y + pa * 1.18, r.width(), pb * 1.3), b, pb, "body", color2 or color, hz | int(V))

    # ---- layout (all in the 1240 x 820 space)
    def nav(self, e: Ext, page: bool) -> list[QRectF]: ...
    def content(self, e: Ext) -> QRectF: ...
    def backdrop(self, e: Ext) -> str: return ""
    def ground(self, e: Ext, scene: bool) -> str:
        """What never changes while the window keeps its size: rendered once and kept."""
        return self.backdrop(e)

    def calm(self, e: Ext) -> str:
        """The background behind cue cards, summaries and Rest."""
        return self.backdrop(e)

    def art(self, d: dict, e: Ext) -> str: return ""
    def hots(self, d: dict, e: Ext) -> list[Hot]: return []
    def paint_nav(self, p, i: int, name: str, r: QRectF, on: bool, hov: float) -> None: ...
    def paint_hot(self, p, h: Hot, hov: float, d: dict) -> None: ...
    def under(self, p, d: dict, e: Ext, mouse=None, t: float = 1.0) -> None:
        """Drawn between the art and the things to press."""
    def over(self, p, d: dict, e: Ext, t: float) -> None:
        """Drawn over the Train page; ``t`` runs 0 to 1 as the page arrives."""
    def go(self, p, d: dict, e: Ext, t: float) -> None:
        """Go was pressed; 0 to 1 until the drill opens."""

    # ---- ordinary widgets
    def button(self, p, r: QRectF, hov: float, down: bool, strong: bool, on: bool) -> QColor:
        """Draws the button and returns the ink its label should use."""
        fill = QColor(self.c["text"] if strong else self.c["secondary"] if on else self.c["accent"])
        fill = mix(fill, self.c["text"] if not strong else self.c["window"], .12 * hov + .1 * down)
        path = QPainterPath()
        path.addRoundedRect(r, min(self.radius, r.height() / 2), min(self.radius, r.height() / 2))
        p.fillPath(path, fill)
        return kit.contrast_text(fill)

    def card(self, p, r: QRectF, hov: float, focus: bool) -> None:
        path = QPainterPath()
        path.addRoundedRect(r, self.radius, self.radius)
        p.fillPath(path, mix(self.c["surface"], self.c["accent"], hov))
        p.setPen(QPen(QColor(self.c["outline"] if focus else self.c["border"] if hov > .5 else self.c["accent"]), 1.5))
        p.drawPath(path)

    def shape(self, p, r, s, fill=None, line=None, width=1.5) -> None:
        path = QPainterPath()
        path.addRoundedRect(r, s, s) if s else path.addRect(r)
        if fill is not None:
            p.fillPath(path, QColor(fill))
        if line is not None:
            p.setPen(QPen(QColor(line), width))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)

    # ---- breathing figure on the Rest page: f is how full, 0 to 1
    def breath(self, p, c: QPointF, r: float, f: float) -> None:
        p.setPen(Qt.NoPen)
        for k in range(4):
            p.setBrush(alpha(self.c["text"], .10 + .05 * k))
            q = r * (.35 + .65 * f) * (1 - k * .16)
            p.drawEllipse(c, q, q)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(alpha(self.c["text"], .35), 2))
        p.drawEllipse(c, r, r)


def arc_text_level(v) -> str:
    return "new" if v is None else f"level {v:.0f}"


class Plain(Skin):
    blurb = "The original black and white look, with nothing in the way."
    scene = False
    variants = [(n, {k: getattr(s, k) for k in "window base surface accent secondary border outline text danger".split()})
                for n, s in (("Dark", kit.presets.dark()), ("Light", kit.presets.light()))]

    def nav(self, e, page):
        return [QRectF(e.x0 + 18, e.y0 + 90 + i * 46, 168, 44) for i in range(len(PAGES))]

    def content(self, e):
        return QRectF(e.x0 + 200, e.y0, e.w - 200, e.h)

    def backdrop(self, e):
        return f'<rect x="{e.x0}" y="{e.y0}" width="{e.w}" height="{e.h}" fill="{self.c["window"]}"/>'

    def paint_nav(self, p, i, name, r, on, hov):
        if i == 0:
            self.t(p, QRectF(r.x() + 4, r.y() - 66, 160, 40), "Saltus", 27, "display", align=int(L | V))
        fill = mix(self.c["secondary"] if on else self.c["accent"], self.c["text"], .12 * hov)
        self.shape(p, r, 8, fill)
        self.t(p, r, name, 16, color=kit.contrast_text(fill))


CLASSES: dict[str, type] = {}


def register(*cls) -> None:
    for c in cls:
        CLASSES[c.id] = c


def all_skins() -> dict[str, type]:
    if not CLASSES:
        from .skins_a import Crag, Golgi, Iron, SixPack, StripChart
        from .skins_b import AnswerSheet, Dojo, Halma, OpArt, RakedSand
        register(Golgi, StripChart, SixPack, Crag, Iron, Dojo, RakedSand, AnswerSheet, Halma, OpArt, Plain)
    return CLASSES


DEFAULT = "golgi"
_now: "Skin | None" = None


def current() -> Skin:
    global _now
    if _now is None:
        _now = all_skins()[DEFAULT]()
    return _now


def use(name: str, variant: int = 0) -> Skin:
    """Switch theme: fonts, kit colours and everything painted from now on."""
    global _now
    load_fonts()
    _now = all_skins().get(name, all_skins()[DEFAULT])(variant)
    kit.set_style(_now.style())
    return _now
