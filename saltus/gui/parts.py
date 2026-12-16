from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from .. import qt_ui_kit as kit
from ..drills.base import T, font, panel


def text(s="", px=14, bold=False, faded=False, wrap=True, align=None) -> QLabel:
    w = QLabel(s)
    w.setFont(font(px, bold))
    w.setWordWrap(wrap)
    w.setTextFormat(Qt.PlainText)
    if align is not None:
        w.setAlignment(align)
    if faded:
        pal = w.palette()
        c = T().text()
        c.setAlphaF(.62)
        pal.setColor(w.foregroundRole(), c)
        w.setPalette(pal)
    return w


class Button(kit.CustomButton):
    def __init__(self, s, fn=None, px=14, bold=False, strong=False, height=38, width=None):
        super().__init__(s)
        self.setFont(font(px, bold or strong))
        self._h, self._w = height, width
        self.setMinimumHeight(height)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        if strong:
            self.set_fill_color(T().text())
        if fn:
            self.clicked.connect(lambda *_: fn())

    def sizeHint(self):
        return QSize(self._w or self.fontMetrics().horizontalAdvance(self.text()) + 34, self._h)

    minimumSizeHint = sizeHint


class Card(QWidget):
    """A rounded panel; ``clicked`` makes the whole of it a button."""
    clicked = Signal()

    def __init__(self, clickable=False, margins=16, spacing=6):
        super().__init__()
        self.hot = False
        self.clickable = clickable
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(margins, margins, margins, margins)
        self.lay.setSpacing(spacing)
        if clickable:
            self.setCursor(Qt.PointingHandCursor)
            self.setFocusPolicy(Qt.TabFocus)

    def add(self, *ws, stretch=0):
        for w in ws:
            self.lay.addWidget(w, stretch)
        return self

    def enterEvent(self, _):
        self.hot = True
        self.update()

    def leaveEvent(self, _):
        self.hot = False
        self.update()

    def mousePressEvent(self, e):
        e.accept()

    def mouseReleaseEvent(self, e):
        if self.clickable and e.button() == Qt.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit()

    def keyPressEvent(self, e):
        if self.clickable and e.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.clicked.emit()
        else:
            super().keyPressEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        lit = self.clickable and (self.hot or self.hasFocus())
        panel(p, QRectF(self.rect()).adjusted(1, 1, -1, -1), T().accent() if lit else T().surface(), T().outline() if self.hasFocus() else T().border() if lit else T().accent())


class Page(kit.SmoothScrollArea):
    """A scrolling page with a title.  ``refresh`` runs each time it's opened."""

    def __init__(self, title, sub=""):
        super().__init__()
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setFrameShape(self.Shape.NoFrame)
        self.body = QWidget()
        self.body.setAutoFillBackground(True)
        self.viewport().setAutoFillBackground(True)
        self.lay = QVBoxLayout(self.body)
        self.lay.setContentsMargins(34, 26, 34, 30)
        self.lay.setSpacing(14)
        self.setWidget(self.body)
        self.head = text(title, 27, True)
        self.lay.addWidget(self.head)
        if sub:
            self.lay.addWidget(text(sub, 14, faded=True))

    def refresh(self): ...


def clear(layout) -> None:
    while layout.count():
        it = layout.takeAt(0)
        if it.widget():
            it.widget().hide()
            it.widget().deleteLater()
        elif it.layout():
            clear(it.layout())


def row(*ws, spacing=10, stretch_last=False) -> QHBoxLayout:
    r = QHBoxLayout()
    r.setSpacing(spacing)
    for w in ws:
        if w is None:
            r.addStretch(1)
        else:
            r.addWidget(w)
    return r


def grid(spacing=12) -> QGridLayout:
    g = QGridLayout()
    g.setSpacing(spacing)
    return g


class Table(Card):
    """Plain rows.  cells are strings; the first row is the heading."""

    def __init__(self, head, rows, widths, lead=None):
        super().__init__(margins=8, spacing=0)
        g = QGridLayout()
        g.setVerticalSpacing(0)
        g.setHorizontalSpacing(16)
        g.setContentsMargins(10, 4, 10, 6)
        for c, (hd, st) in enumerate(zip(head, widths)):
            g.setColumnStretch(c, st)
            q = text(hd, 12, faded=True, wrap=False)
            q.setMinimumHeight(28)
            g.addWidget(q, 0, c)
        for r, cells in enumerate(rows, 1):
            for c, s in enumerate(cells):
                q = text(s, 14, bold=lead is not None and r - 1 == lead, wrap=False)
                q.setMinimumHeight(32)
                g.addWidget(q, r, c)
        self.lay.addLayout(g)
