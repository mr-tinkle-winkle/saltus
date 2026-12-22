from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import QAbstractButton, QGridLayout, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from .. import qt_ui_kit as kit
from . import skin as sk
from .sounds import cue


def role_for(px, bold) -> str:
    return "display" if bold and px >= 16 else "body"


def font(px, bold=False):
    r = role_for(px, bold)
    return sk.current().font(px, r, None if r == "display" else bold)


def text(s="", px=14, bold=False, faded=False, wrap=True, align=None) -> QLabel:
    w = QLabel(s)
    w.setFont(font(px, bold))
    w.setWordWrap(wrap)
    w.setTextFormat(Qt.PlainText)
    if align is not None:
        w.setAlignment(align)
    pal = w.palette()
    c = kit.Theme().text()
    if faded:
        c.setAlphaF(.74)
    pal.setColor(w.foregroundRole(), c)
    w.setPalette(pal)
    return w


class Hover:
    """Eases ``self.f`` between 0 and 1 as the pointer comes and goes."""

    def init_hover(self):
        self.f, self.goal = 0.0, 0.0
        self.hover_timer = QTimer(self, interval=14, timeout=self._ease)

    def enterEvent(self, _):
        self._to(1.0)

    def leaveEvent(self, _):
        self._to(0.0)

    def _to(self, g):
        self.goal = g if self.isEnabled() else 0.0
        if not sk_moving():
            self.f = self.goal
            self.update()
        else:
            self.hover_timer.start()

    def _ease(self):
        self.f = min(self.goal, self.f + .16) if self.f < self.goal else max(self.goal, self.f - .16)
        self.update()
        if self.f == self.goal:
            self.hover_timer.stop()


_moving = [True]


def sk_moving() -> bool:
    return _moving[0]


def set_moving(on: bool) -> None:
    _moving[0] = bool(on)


class Button(Hover, QAbstractButton):
    def __init__(self, s, fn=None, px=14, bold=False, strong=False, height=38, width=None, sound="tap"):
        super().__init__()
        self.init_hover()
        self.setText(s)
        self.px, self.strong = px, strong
        self.role = role_for(px, bold or strong)
        self.setFont(sk.current().font(px, self.role, None if self.role == "display" else bold or strong))
        self._h, self._w = height, width
        self.setMinimumHeight(height)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.TabFocus)
        if sound:
            self.clicked.connect(lambda *_: cue(sound))
        if fn:
            self.clicked.connect(lambda *_: fn())

    def sizeHint(self):
        return QSize(self._w or self.fontMetrics().horizontalAdvance(self.text()) + 34, max(self._h, self.fontMetrics().height() + 10))

    minimumSizeHint = sizeHint

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        if not self.isEnabled():
            p.setOpacity(.45)
        s = sk.current()
        r = QRectF(self.rect())
        ink = s.button(p, r, max(self.f, float(self.hasFocus())), self.isDown(), self.strong and self.isEnabled(), self.isChecked())
        s.t(p, r.adjusted(8, 0, -8, 0), self.text(), self.px, self.role, ink, bold=None if self.role == "display" else self.font().bold())


class Choice(QWidget):
    """A row of buttons; one is always on."""
    changed = Signal(int)

    def __init__(self, names, on=0, width=None):
        super().__init__()
        from PySide6.QtWidgets import QButtonGroup
        l = QHBoxLayout(self)
        l.setContentsMargins(0, 0, 0, 0)
        l.setSpacing(4)
        self.group = QButtonGroup(self)
        for i, n in enumerate(names):
            b = Button(n, px=13, height=34, width=width)
            b.setCheckable(True)
            self.group.addButton(b, i)
            l.addWidget(b)
        l.addStretch(1)
        self.group.button(on).setChecked(True)
        self.group.idClicked.connect(self.changed)

    @property
    def index(self):
        return self.group.checkedId()


class Card(Hover, QWidget):
    """A panel; ``clicked`` makes the whole of it a button."""
    clicked = Signal()

    def __init__(self, clickable=False, margins=16, spacing=6):
        super().__init__()
        self.init_hover()
        self.clickable = clickable
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(margins, margins, margins, margins)
        self.lay.setSpacing(spacing)
        if clickable:
            self.clicked.connect(lambda: cue("tap"))
            self.setCursor(Qt.PointingHandCursor)
            self.setFocusPolicy(Qt.TabFocus)

    def add(self, *ws, stretch=0):
        for w in ws:
            self.lay.addWidget(w, stretch)
        return self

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
        sk.current().card(p, QRectF(self.rect()).adjusted(1, 1, -1, -1), self.f if self.clickable else 0.0, self.hasFocus())


class Avatar(QWidget):
    """A round profile picture; a gif (or any animated picture) plays.  No picture: the name's first letter."""

    def __init__(self, path=None, size=40, name=""):
        super().__init__()
        self.setFixedSize(size, size)
        self.name, self.movie, self.pix = name, None, None
        self.set_path(path)

    def set_path(self, path) -> None:
        from pathlib import Path
        from PySide6.QtGui import QImage, QMovie
        if self.movie is not None:
            self.movie.stop()
            self.movie.deleteLater()
        self.movie = self.pix = None
        if path and Path(path).is_file():
            m = QMovie(str(path))
            if m.isValid() and m.frameCount() > 1:
                self.movie = m
                m.setParent(self)
                m.setCacheMode(QMovie.CacheAll)
                m.frameChanged.connect(lambda _: self.update())
                if self.isVisible():
                    m.start()
            else:
                img = QImage(str(path))
                if not img.isNull():
                    self.pix = QPixmap.fromImage(img.scaled(self.width() * 3, self.height() * 3, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation))
        self.update()

    def showEvent(self, _):
        if self.movie is not None:
            self.movie.start() if self.movie.state() == self.movie.MovieState.NotRunning else self.movie.setPaused(False)

    def hideEvent(self, _):
        if self.movie is not None and self.movie.state() == self.movie.MovieState.Running:
            self.movie.setPaused(True)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        clip = QPainterPath()
        clip.addEllipse(r)
        p.setClipPath(clip)
        pix = self.movie.currentPixmap() if self.movie is not None else self.pix
        if pix is not None and not pix.isNull():
            sc = pix.scaled(self.size() * self.devicePixelRatioF(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            sc.setDevicePixelRatio(self.devicePixelRatioF())
            sw, sh = sc.width() / sc.devicePixelRatio(), sc.height() / sc.devicePixelRatio()
            p.drawPixmap(QPointF((self.width() - sw) / 2, (self.height() - sh) / 2), sc)
        else:
            bg = kit.Theme().accent()
            p.fillRect(self.rect(), bg)
            p.setPen(kit.contrast_text(bg))
            p.setFont(font(max(8, self.height() // 2), True))
            p.drawText(self.rect(), Qt.AlignCenter, (self.name.strip()[:1] or "?").upper())
        p.setClipping(False)
        c = QColor(kit.Theme().text())
        c.setAlphaF(.35)
        p.setPen(c)
        p.drawEllipse(r)


def face(path, name, px=14, size=26, bold=False) -> QWidget:
    """A picture and a name side by side."""
    w = QWidget()
    lay = QHBoxLayout(w)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(8)
    lay.addWidget(Avatar(path, size, name))
    lay.addWidget(text(name, px, bold, wrap=False), 1)
    return w


class Page(kit.SmoothScrollArea):
    """A scrolling page with a title, over the theme's background.  ``refresh`` runs each time it's opened."""

    def __init__(self, title, sub=""):
        super().__init__()
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setFrameShape(self.Shape.NoFrame)
        self.body = QWidget()
        self.body.setAutoFillBackground(False)
        self.viewport().setAutoFillBackground(False)
        self.setAutoFillBackground(False)
        self.lay = QVBoxLayout(self.body)
        self.lay.setContentsMargins(18, 14, 18, 22)
        self.lay.setSpacing(14)
        self.setWidget(self.body)
        self.body.setAutoFillBackground(False)         # setWidget turns it back on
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


def row(*ws, spacing=10) -> QHBoxLayout:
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
                q = s if isinstance(s, QWidget) else text(s, 14, bold=lead is not None and r - 1 == lead, wrap=False)
                q.setMinimumHeight(32)
                g.addWidget(q, r, c)
        self.lay.addLayout(g)
