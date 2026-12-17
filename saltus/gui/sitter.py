"""Where a Rest exercise happens.  Unlike the drills this does follow the theme: nothing is timed or scored."""
from __future__ import annotations

import time

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QWidget

from ..drills.base import Options, dressed
from ..rest import BREATHS, Counter, Exercise, moment
from . import skin as sk
from .skin import H, W, Ext, alpha

SOUNDS = [("none", "Silence"), ("brown", "Brown noise"), ("rain", "Rain"), ("drone", "Low drone")]


class Awake:
    """Asks the desktop not to lock the screen during a long sitting."""

    def __init__(self):
        self.cookie = None

    def on(self) -> None:
        try:
            from PySide6.QtDBus import QDBusConnection, QDBusInterface
            self.bus = QDBusInterface("org.freedesktop.ScreenSaver", "/org/freedesktop/ScreenSaver", "org.freedesktop.ScreenSaver", QDBusConnection.sessionBus())
            if self.bus.isValid():
                a = self.bus.call("Inhibit", "Saltus", "A Rest exercise is running").arguments()
                self.cookie = a[0] if a else None
        except Exception:  # noqa: BLE001  (no D-Bus here: the screen may lock, nothing else is lost)
            self.cookie = None

    def off(self) -> None:
        if self.cookie is not None:
            self.bus.call("UnInhibit", self.cookie)
            self.cookie = None


class Sitter(QWidget):
    closed = Signal()
    saved = Signal()

    def __init__(self, store, sound, parent=None, clock=time.perf_counter):
        super().__init__(parent)
        self.store, self.sound, self.clock = store, sound, clock
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMouseTracking(True)
        self.state, self.ex = "idle", None
        self.timer = QTimer(self, interval=16, timeout=self._tick)
        self.mouse, self.moved = QPointF(-1, -1), 0.0
        self.buttons = Options([])
        self.awake = Awake()
        self.back, self.back_key = None, None

    def begin(self, ex: Exercise, minutes: float, straight_in=False) -> None:
        self.ex, self.total = ex, minutes * 60.0
        self.pattern = self.store.get("breath_pattern", "long") if minutes != 1 or not straight_in else "long"
        self.sat, self.last, self.skipped, self.step = 0.0, self.clock(), 0, None
        self.count = Counter()
        self.sound.refresh()
        self.buttons = Options(["Begin", "Back"], 2)
        self.state = "card"
        self.timer.start()
        self.setFocus()
        if straight_in:
            self._start()

    def _start(self) -> None:
        self.state, self.last, self.moved = "sit", self.clock(), self.clock()
        self.awake.on()
        self.sound.rest("bell")
        self.sound.loop(self.store.get("rest_sound", "none"), 0)

    def _finish(self, full: bool) -> None:
        self.awake.off()
        self._keep()
        if full:
            self.sound.rest("bell")
            self.state, self.since = "done", self.clock()
            self.buttons = Options(["Done"], 1)
            self.setCursor(Qt.ArrowCursor)
        else:
            self.leave()

    def _keep(self) -> None:
        if self.sat >= 20:
            self.store.add_run(drill=self.ex.id, mode="rest", seconds=round(self.sat))
            self.saved.emit()
        self.kept, self.sat = self.sat, 0.0

    def leave(self) -> None:
        if self.state in ("sit", "paused"):
            self.awake.off()
            self._keep()
        self.sound.unloop()
        self.timer.stop()
        self.state = "idle"
        self.setCursor(Qt.ArrowCursor)
        self.closed.emit()

    # ---- time
    def _tick(self) -> None:
        now = self.clock()
        if self.state == "sit":
            self.sat += now - self.last
            left = self.total - self.sat
            self.sound.loop_level(min(1.0, self.sat / 4, max(0.0, left) / 6))
            m = moment(self.ex, self.sat, self.total, self.pattern, self.skipped)
            if self.step is not None and m.step != self.step and m.chime and left > 2:
                self.sound.rest("bell" if self.ex.kind == "bell" else "chime")
            self.step = m.step
            if now - self.moved > 2.5:
                self.setCursor(Qt.BlankCursor)
            if left <= 0:
                self._finish(True)
        self.last = now
        self.update()

    # ---- drawing
    def paintEvent(self, _) -> None:
        if self.ex is None:
            return
        skin = sk.current()
        s = min(self.width() / W, self.height() / H) or 1
        dx, dy = (self.width() / s - W) / 2, (self.height() / s - H) / 2
        e, key = Ext(-dx, -dy, W + dx, H + dy), (self.size().toTuple(), skin.id, skin.v)
        if key != self.back_key:
            self.back, self.back_key = sk.render(skin.calm(e), e, self.size(), self.devicePixelRatioF()), key
        p = QPainter(self)
        p.drawPixmap(0, 0, self.back)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        p.scale(s, s)
        p.translate(-e.x0, -e.y0)
        self._map = lambda q: QPointF(q.x() / s + e.x0, q.y() / s + e.y0)
        with dressed(skin):
            getattr(self, "_" + self.state, lambda *_: None)(p, skin)

    def _veil(self, p, skin, r) -> None:
        """Keeps words readable over the busier themes."""
        p.setPen(Qt.NoPen)
        p.setBrush(alpha(skin.c["window"], .82))
        p.drawRoundedRect(r, 14, 14)

    def _card(self, p, skin) -> None:
        x = self.ex
        self._veil(p, skin, QRectF(150, 90, 940, 640))
        skin.t(p, QRectF(170, 120, 900, 74), x.name, 52, "display")
        skin.t(p, QRectF(170, 196, 900, 36), x.blurb, 21)
        for i, s in enumerate(x.how):
            skin.t(p, QRectF(190, 262 + i * 66, 860, 62), s, 22, wrap=True)
        if x.note:
            skin.t(p, QRectF(210, 466, 820, 74), x.note, 17, wrap=True)
        bits = [f"{self.total / 60:.0f} minute{'s' * (self.total != 60)}", dict(SOUNDS).get(self.store.get("rest_sound", "none"), "Silence")]
        if x.kind == "breath":
            bits.insert(1, BREATHS[self.pattern][0])
        skin.t(p, QRectF(170, 552, 900, 32), ", ".join(bits), 18)
        self.buttons.draw(p, QRectF(380, 612, 480, 66), 22, self._map(self.mouse))

    def _sit(self, p, skin) -> None:
        m = moment(self.ex, self.sat, self.total, self.pattern, self.skipped)
        fade = min(1.0, self.sat / 2)
        p.setOpacity(fade)
        c = QPointF(620, 370)
        if m.fill is not None:
            skin.breath(p, c, 215, m.fill)
        big, small = m.big, m.small
        if self.ex.kind == "count":
            big, small = self.count.word, "Space on each out-breath. Enter on the tenth." if self.sat < 25 else ""
        elif self.ex.kind == "bell":
            big = "Eyes closed, or resting low." if self.sat < 12 else ""
        elif self.ex.kind == "drift":
            big = "Let your eyes rest here." if self.sat < 12 else ""
        y = 660 if m.fill is not None else 330
        px = 34 if m.fill is not None else 42
        if big:
            self._veil(p, skin, QRectF(150, y - 10, 940, 104 if small else 70))
            skin.t(p, QRectF(170, y - 4, 900, 58), big, px, "display")
        if small:
            if not big:
                self._veil(p, skin, QRectF(150, y + 44, 940, 50))
            skin.t(p, QRectF(170, y + 52, 900, 32), small, 19)
        if self.clock() - self.moved < 2.5:
            left = max(0, self.total - self.sat)
            self._veil(p, skin, QRectF(420, 20, 400, 44))
            skin.t(p, QRectF(420, 24, 400, 36), f"{int(left // 60)}:{int(left % 60):02d} left. Esc to stop.", 17)

    def _done(self, p, skin) -> None:
        self._veil(p, skin, QRectF(270, 200, 700, 380))
        skin.t(p, QRectF(290, 250, 660, 80), "That's time.", 52, "display")
        skin.t(p, QRectF(290, 340, 660, 40), "Stay as long as you like.", 23)
        self.buttons.draw(p, QRectF(500, 470, 240, 66), 22, self._map(self.mouse))

    # ---- input
    def mouseMoveEvent(self, e) -> None:
        self.mouse, self.moved = e.position(), self.clock()
        self.setCursor(Qt.ArrowCursor)

    def mousePressEvent(self, e) -> None:
        self.mouse = e.position()
        if self.state in ("card", "done") and hasattr(self, "_map"):
            q = self._map(e.position())
            self._choose(self.buttons.hit(q.x(), q.y()))

    def _choose(self, i) -> None:
        if i is not None and not (self.state == "card" and i == 0):      # Begin has the bell
            self.sound.cue("back" if i else "tap")
        if i is None:
            return
        self._start() if self.state == "card" and i == 0 else self.leave()

    def keyPressEvent(self, e) -> None:
        if e.isAutoRepeat():
            return
        k = e.key()
        if k == Qt.Key_Escape:
            self.sound.cue("back")
            self.leave()
        elif self.state == "sit":
            if self.ex.kind == "count" and k == Qt.Key_Space:
                self.count.breath()
            elif self.ex.kind == "count" and k in (Qt.Key_Return, Qt.Key_Enter):
                if self.count.tenth():
                    self.sound.rest("chime")
            elif self.ex.kind == "senses" and k in (Qt.Key_Space, Qt.Key_Right):
                self.skipped += 1
                if int(self.sat / (self.total / len(self.ex.steps))) + self.skipped >= len(self.ex.steps):
                    self._finish(True)
        else:
            self._choose(0 if k in (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter) else self.buttons.key(k))
