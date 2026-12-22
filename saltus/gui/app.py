from __future__ import annotations

import datetime as dt
import random
import signal
import sys

from PySide6.QtCore import QFileSystemWatcher, Qt, QTimer
from PySide6.QtGui import QColor, QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import QApplication, QMainWindow, QStackedWidget, QWidget

from .. import challenges as ch
from .. import qt_ui_kit as kit
from ..drills.base import set_screen
from ..friends import Friends
from ..rest import BY_ID as REST
from ..rest import Exercise
from ..store import Store
from . import pages as P
from . import skin as sk
from .parts import set_moving
from .shell import Shell
from .sitter import Sitter
from ..totals import cuts
from .sounds import LETTER_DIR, Sound
from .stage import Fixed, Practice, Stage

PAGES = [("Train", P.TrainPage), ("Drills", P.DrillsPage), ("Challenges", P.ChallengesPage), ("Progress", P.ProgressPage),
         ("Check", P.CheckPage), ("Rest", P.RestPage), ("Friends", P.FriendsPage), ("Settings", P.SettingsPage)]


def pick_screen(store: Store) -> None:
    """The drills' own screen.  "match" follows how light the theme is, so going in and out isn't a flash."""
    want = store.get("drill_screen", "match")
    if want == "match":
        want = "light" if QColor(sk.current().kit_style.window).lightnessF() > .5 else "dark"
    set_screen(want)


def roll_theme(store: Store, rng=random) -> None:
    """With Random theme on: one of the ticked themes, a different one from last time when there's a choice."""
    if not store.get("random_theme", False):
        return
    ids = [k for k in (store.get("random_themes") or list(sk.all_skins())) if k in sk.all_skins()]
    now = store.get("ui_theme", sk.DEFAULT)
    pick = [k for k in ids if k != now] or ids
    if pick:
        store.set("ui_theme", rng.choice(pick))


def load_theme(store: Store) -> sk.Skin:
    name = store.get("ui_theme", sk.DEFAULT)
    if store.get("theme") == "light" and store.get("drill_screen") is None:
        store.set("drill_screen", "light")              # 0.1 had one dark / light switch for everything
    skin = sk.use(name, int((store.get("theme_variants", {}) or {}).get(name, 0)))
    pick_screen(store)
    set_moving(store.get("animations", True))
    return skin


class Window(QMainWindow):
    def __init__(self, store: Store):
        super().__init__()
        self.store = store
        self.friends = Friends(store)
        self.sound = Sound(store, self)
        self.setWindowTitle("Saltus")
        cuts(store)                            # notes which version of each drill is in use from now on
        QApplication.instance().applicationStateChanged.connect(lambda st: self.sound.awake(st == Qt.ApplicationActive))
        self.setMinimumSize(1080, 715)
        self.resize(1240, 820)
        self.outer = QStackedWidget()
        self.setCentralWidget(self.outer)
        # made once and kept: putting a GL surface into a window later makes Qt rebuild the window
        self.stage = Stage(store, self.sound)
        self.stage.closed.connect(self._stage_closed)
        self.stage.cooldown.connect(self.cool_down)
        self.stage.finished.connect(lambda *_: self.share(soon=True))
        self.sitter = Sitter(store, self.sound)
        self.sitter.closed.connect(self._stage_closed)
        self.sitter.saved.connect(lambda: self.share(soon=True))
        self.outer.addWidget(self.stage)
        self.outer.addWidget(self.sitter)
        self.home: "Shell | None" = None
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
        self.home = Shell(self.store)
        self.home.want.connect(self._show)
        self.home.act.connect(self._act)
        self.made: dict[int, QWidget] = {}
        self.outer.addWidget(self.home)
        self.outer.setCurrentWidget(self.home)
        self._show([n for n, _ in PAGES].index(page), animate=False)
        if old:
            self.outer.removeWidget(old)
            old.hide()
            old.deleteLater()

    def open_page(self, name: str) -> None:
        self._show([n for n, _ in PAGES].index(name))

    def _show(self, i: int, animate=True) -> None:
        if i == 0 and sk.current().scene:
            self.home.show_page(0, None, animate)
            return
        if i not in self.made:
            self.made[i] = PAGES[i][1](self)
            self.made[i].setFont(sk.current().font(14))
            for w in self.made[i].findChildren(kit.CustomComboBox) + self.made[i].findChildren(kit.CustomCheckBox) + self.made[i].findChildren(kit.CustomLineEdit):
                w.setFont(sk.current().font(13))
            for w in self.made[i].findChildren(kit.CustomCheckBox):
                w.toggled.connect(lambda on: self.sound.cue("on" if on else "off"))
            for w in self.made[i].findChildren(kit.CustomComboBox):
                w.activated.connect(lambda *_: self.sound.cue("tap"))
        self.made[i].refresh()
        self.home.show_page(i, self.made[i], animate)

    @property
    def page(self):
        return self.home.page

    def set_theme(self, name: str, variant: "int | None" = None) -> None:
        saved = dict(self.store.get("theme_variants", {}) or {})
        if variant is not None:
            saved[name] = variant
            self.store.set("theme_variants", saved)
        self.store.set("ui_theme", name)
        load_theme(self.store)
        kit.apply_palette()
        # later: the click that got us here is still being handled by a widget that's about to go
        QTimer.singleShot(0, lambda: (self.build("Settings"), self.sound.cue("go")))

    def apply_motion(self) -> None:
        set_moving(self.store.get("animations", True))
        pick_screen(self.store)

    # ---- the Train page
    def _act(self, a: str) -> None:
        s = self.store
        secs = {"5": 300, "15": 900, "open": None}
        if a == "go":
            nxt = self.home.next
            self.run(lambda: Practice(s, 0, first=nxt))
        elif a[0] in "sg" and a[1:] in secs:
            self.run(lambda: Practice(s, secs[a[1:]], mixed=a[0] == "g"))
        elif a == "daily":
            self.run(lambda: Fixed(s, ch.daily(), "daily", dt.date.today().isoformat()))
        elif a == "cool":
            self.cool_down()
        elif a == "rest":
            self.open_page("Rest")
        elif a.startswith("drill:"):
            self.run(lambda: Practice(s, 90, only=a[6:]))
        elif a.startswith("group:"):
            self.open_page("Drills")
            self.page.reveal(a[6:])

    # ---- training and resting
    def _enter(self, w: QWidget) -> None:
        if self.store.get("fullscreen", True) and not self.isFullScreen():
            self.showFullScreen()
        self.outer.setCurrentWidget(w)

    def run(self, make_plan) -> None:
        self._enter(self.stage)
        self.stage.start(make_plan(), make_plan)

    def review(self, plan, retry) -> None:
        self._enter(self.stage)
        self.stage.review(plan, retry)

    def sit(self, x: Exercise, minutes: float, straight_in=False) -> None:
        self._enter(self.sitter)
        self.sitter.begin(x, minutes, straight_in)

    def cool_down(self) -> None:
        self.sit(REST["breathe"], 1, straight_in=True)

    def _stage_closed(self) -> None:
        self.outer.setCurrentWidget(self.home)           # still full screen: the next drill is a click away
        if self.home.scene:
            self.home.refresh_scene()
            self.home.setFocus()
        elif self.page:
            self.page.refresh()

    def keyPressEvent(self, e) -> None:
        if e.key() == Qt.Key_Escape and self.isFullScreen() and self.outer.currentWidget() is self.home:
            self.showNormal()
        else:
            super().keyPressEvent(e)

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
        elif self.outer.currentWidget() is self.sitter:
            self.sitter.leave()
        self.share()
        self.sound.close()
        super().closeEvent(e)


def sound_test() -> int:
    """Says one letter and reports what played it, for when there's no sound."""
    from PySide6.QtCore import QCoreApplication
    app = QCoreApplication([])
    snd = Sound(Store())
    QTimer.singleShot(1200, lambda: (snd._send("play", str(LETTER_DIR / "K.wav"), .7), print("Playing the letter K.")))
    QTimer.singleShot(3000, app.quit)
    app.exec()
    print(snd.describe(), f"(volume {snd.volume:.0%}, sound {'on' if snd.on else 'off'} in Settings)")
    ok = snd.status.startswith("on ")
    snd.close()
    return 0 if ok else 1


def use_system_file_dialogs() -> None:
    """File pickers are the desktop's own (Plasma's on KDE), through the XDG desktop portal, as in
    afterglow.  Qt's "xdgdesktopportal" platform theme is part of Qt itself, so it always loads; it sends
    file dialogs to the portal and keeps the desktop's normal look for everything else.  Without it Qt
    only shows Plasma's dialog if KDE's own Qt plugin loads, which it doesn't when Plasma was built
    against a different Qt than Saltus.  A theme you chose (qt6ct, ...) is left alone;
    SALTUS_NATIVE_DIALOGS=0 turns this off.  With no portal running, Qt falls back by itself."""
    import os
    if not sys.platform.startswith("linux") or os.environ.get("SALTUS_NATIVE_DIALOGS") == "0":
        return
    if os.environ.get("QT_QPA_PLATFORMTHEME", "").strip().lower() in ("", "kde", "gnome", "gtk3", "xdgdesktopportal"):
        os.environ["QT_QPA_PLATFORMTHEME"] = "xdgdesktopportal"


def main(argv=None) -> int:
    argv = list(sys.argv if argv is None else argv)
    if "--version" in argv:
        from .. import __version__
        print("saltus", __version__)
        return 0
    if "--sound-test" in argv:
        return sound_test()
    use_system_file_dialogs()
    QApplication.setApplicationName("saltus")
    QApplication.setDesktopFileName("saltus")
    app = QApplication(argv)
    app.setWindowIcon(QIcon.fromTheme("saltus"))
    store = Store()
    roll_theme(store)
    kit.install(app, load_theme(store).kit_style)
    win = Window(store)
    win.show()
    signal.signal(signal.SIGINT, lambda *_: win.close())
    tick = QTimer()                         # lets Python see Ctrl+C
    tick.timeout.connect(lambda: None)
    tick.start(400)
    return app.exec()


__all__ = ["Window", "main", "load_theme", "roll_theme"]
