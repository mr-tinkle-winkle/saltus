from __future__ import annotations

import signal
import sys

from PySide6.QtCore import QFileSystemWatcher, Qt, QTimer
from PySide6.QtGui import QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import QApplication, QButtonGroup, QHBoxLayout, QMainWindow, QStackedWidget, QVBoxLayout, QWidget

from .. import qt_ui_kit as kit
from ..friends import Friends
from ..store import Store
from . import pages as P
from .parts import font, text
from .sounds import Sound
from .stage import Stage

PAGES = [("Train", P.TrainPage), ("Drills", P.DrillsPage), ("Challenges", P.ChallengesPage), ("Progress", P.ProgressPage),
         ("Check", P.CheckPage), ("Friends", P.FriendsPage), ("Settings", P.SettingsPage)]


class Window(QMainWindow):
    def __init__(self, store: Store):
        super().__init__()
        self.store = store
        self.friends = Friends(store)
        self.sound = Sound(store, self)
        self.setWindowTitle("Saltus")
        self.setMinimumSize(980, 640)
        self.resize(1240, 820)
        self.outer = QStackedWidget()
        self.setCentralWidget(self.outer)
        # made once and kept: putting a GL surface into a window later makes Qt rebuild the window
        self.stage = Stage(store, self.sound)
        self.stage.closed.connect(self._stage_closed)
        self.stage.finished.connect(lambda *_: self.share(soon=True))
        self.outer.addWidget(self.stage)
        self.home = None
        self.was_full = False
        self.build()
        QShortcut(QKeySequence("F11"), self, activated=self.toggle_full)
        QShortcut(QKeySequence.Quit, self, activated=self.close)
        self.watch = QFileSystemWatcher(self)
        self._late = QTimer(self, singleShot=True, interval=800)
        self._late.timeout.connect(self._friends_changed)
        self.watch.directoryChanged.connect(lambda *_: self._late.start())
        self.watch.fileChanged.connect(lambda *_: self._late.start())
        self._pub = QTimer(self, singleShot=True, interval=1500)
        self._pub.timeout.connect(self.share)
        QTimer.singleShot(300, self.share)

    # ---- pages
    def build(self, page: str = "Train") -> None:
        old = self.home
        self.home = QWidget()
        self.home.setAutoFillBackground(True)
        lay = QHBoxLayout(self.home)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        side = QWidget()
        side.setFixedWidth(196)
        v = QVBoxLayout(side)
        v.setContentsMargins(18, 26, 10, 18)
        v.setSpacing(0)
        v.addWidget(text("Saltus", 25, True))
        v.addSpacing(18)
        self.nav = QButtonGroup(self)
        self.pages = QStackedWidget()
        self.made: dict[int, QWidget] = {}
        for i, (name, _) in enumerate(PAGES):
            b = kit.SegmentButton(None, "top" if i == 0 else "bottom" if i == len(PAGES) - 1 else "middle", name)
            b.setFont(font(15))
            b.setFixedHeight(44)
            self.nav.addButton(b, i)
            v.addWidget(b)
            self.pages.addWidget(QWidget())
        self.nav.idClicked.connect(self._show)
        v.addStretch(1)
        lay.addWidget(side)
        lay.addWidget(self.pages, 1)
        self.outer.addWidget(self.home)
        self.open_page(page)
        self.outer.setCurrentWidget(self.home)
        if old:
            self.outer.removeWidget(old)
            old.hide()
            old.deleteLater()

    def open_page(self, name: str) -> None:
        self._show([n for n, _ in PAGES].index(name))

    def _show(self, i: int) -> None:
        if i not in self.made:
            w = PAGES[i][1](self)
            old = self.pages.widget(i)
            self.pages.insertWidget(i, w)
            self.pages.removeWidget(old)
            old.deleteLater()
            self.made[i] = w
        self.nav.button(i).setChecked(True)
        self.pages.setCurrentIndex(i)
        self.made[i].refresh()

    @property
    def page(self):
        return self.made.get(self.pages.currentIndex())

    def set_theme(self, name: str) -> None:
        self.store.set("theme", name)
        kit.set_style(kit.presets.light() if name == "light" else kit.presets.dark())
        kit.apply_palette()
        self.build("Settings")

    # ---- training
    def run(self, make_plan) -> None:
        self.was_full = self.isFullScreen()
        if self.store.get("fullscreen", True) and not self.was_full:
            self.showFullScreen()
        self.outer.setCurrentWidget(self.stage)
        self.stage.start(make_plan(), make_plan)

    def _stage_closed(self) -> None:
        self.outer.setCurrentWidget(self.home)
        if self.isFullScreen() and not self.was_full:
            self.showNormal()
        if self.page:
            self.page.refresh()

    def toggle_full(self) -> None:
        self.showNormal() if self.isFullScreen() else self.showFullScreen()

    # ---- friends
    def share(self, soon=False) -> None:
        if soon:
            self._pub.start()
            return
        try:
            self.friends.publish()
            self.friends.refresh()
        except OSError as e:
            self.friends.problems = [f"can't write to the shared folder ({e.strerror or e})"]
        self._rewatch()

    def _rewatch(self) -> None:
        f = self.friends.folder
        want = {str(f), *(str(f / n) for n in self.friends.files)} if f and f.is_dir() else set()
        have = set(self.watch.directories() + self.watch.files())
        if have - want:
            self.watch.removePaths(list(have - want))
        if want - have:
            self.watch.addPaths(list(want - have))

    def _friends_changed(self) -> None:
        if self.friends.refresh() and isinstance(self.page, P.FriendsPage) and self.outer.currentWidget() is self.home:
            self.page.redraw()
        self._rewatch()

    def closeEvent(self, e) -> None:
        if self.outer.currentWidget() is self.stage and self.stage.state in ("run", "paused"):
            self.stage.leave()                # keeps a practice run that was long enough
        self.share()
        self.sound.close()
        super().closeEvent(e)


def main(argv=None) -> int:
    argv = list(sys.argv if argv is None else argv)
    if "--version" in argv:
        from .. import __version__
        print("saltus", __version__)
        return 0
    QApplication.setApplicationName("saltus")
    QApplication.setDesktopFileName("saltus")
    app = QApplication(argv)
    app.setWindowIcon(QIcon.fromTheme("saltus"))
    store = Store()
    kit.install(app, kit.presets.light() if store.get("theme") == "light" else kit.presets.dark())
    win = Window(store)
    win.show()
    signal.signal(signal.SIGINT, lambda *_: win.close())
    tick = QTimer()                         # lets Python see Ctrl+C
    tick.timeout.connect(lambda: None)
    tick.start(400)
    return app.exec()


__all__ = ["Window", "main", "Qt"]
