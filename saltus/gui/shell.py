"""The window's home: draws the theme's background, page list and Train page, and holds the other pages."""
from __future__ import annotations

import datetime as dt
import math
import time

from PySide6.QtCore import QPointF, QRect, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QCursor, QPainter
from PySide6.QtWidgets import QMenu, QWidget

from .. import challenges as ch
from .. import training as tr
from ..drills import DRILLS, GROUPS, TRAINING
from . import skin as sk
from .sounds import cue
from .skin import H, PAGES, W, Ext, Hot, ease

SHORT = {"ufov": "Field of view", "mot": "Tracking", "nback": "N-back", "span": "Complex span", "switch": "Rule switch", "stop": "Stop signal", "stroop": "Color clash",
         "relational": "Relational", "logic": "It follows?", "flaws": "The flaw", "assume": "Assumption", "dropped": "Dropped point", "rotation": "Rotation", "folding": "Folding",
         "interval": "Time sense", "pitch": "Pitch", "rhythm": "Rhythm", "colour": "Color"}


def scene_data(store, nxt: tuple) -> dict:
    """Everything a theme may draw on its Train page."""
    now = time.time()
    d: dict = {"order": [x.id for x in TRAINING], "drills": {}, "groups": {}, "hist": {g: [] for g in GROUPS}, "idle": {}}
    runs: dict[str, list] = {x.id: [] for x in TRAINING}
    for r in store.runs(modes=("practice",), device=store.device):
        if r["drill"] in runs and r["level"] is not None:
            runs[r["drill"]].append(r)
            d["hist"][DRILLS[r["drill"]].group].append((r["ts"], r["drill"], r["level"]))
    for x in TRAINING:
        rs = runs[x.id]
        d["drills"][x.id] = {"lv": sum(r["level"] for r in rs[-3:]) / len(rs[-3:]) if rs else None, "group": x.group, "short": SHORT[x.id], "n": len(rs)}
    for g in GROUPS:
        lv = [v["lv"] for v in d["drills"].values() if v["group"] == g and v["lv"] is not None]
        d["groups"][g] = sum(lv) / len(lv) if lv else None
        last = max((r["ts"] for x in TRAINING if x.group == g for r in runs[x.id]), default=None)
        d["idle"][g] = (now - last) / 86400 if last else None
        # a group's history: the average of its drills after each run, so one hard drill doesn't make it jump
        cur, hist = {}, []
        for _, i, l in sorted(d["hist"][g]):
            cur[i] = l
            hist.append(sum(cur.values()) / len(cur))
        d["hist"][g] = hist
    day0 = dt.datetime.combine(dt.date.today(), dt.time()).timestamp()
    mins = sum(r["seconds"] or 0 for r in store.runs(since=day0) if r["mode"] != "rest") / 60
    tries = store.runs(modes=("daily",), key=dt.date.today().isoformat())
    best = store.best(ch.GAUNTLET.id)
    st = tr.drill_stats(store, d["order"])
    weak = [k for k, v in sorted(st.items(), key=lambda kv: -(kv[1]["struggle"] or 0)) if (v["struggle"] or 0) > .3][:2]
    d.update(next=nxt[0], next_name=DRILLS[nxt[0]].name, next_group=DRILLS[nxt[0]].group, why=nxt[1], mins=f"{mins:.0f} min",
             today=f"{mins:.0f} minute{'s' * (round(mins) != 1)} today." if mins >= .5 else "Nothing yet today.", played=bool(tries),
             daily=f"{tries[0]['score']:.0f}" if tries else "not played", score=f"{tries[0]['score']:.0f}" if tries else "?", pr=f"{best['score']:.0f}" if best else "none",
             weak=", ".join(DRILLS[k].name for k in weak))
    log = []
    for r in reversed(store.runs(modes=("practice", "gauntlet"), device=store.device)[-40:]):
        x = DRILLS.get(r["drill"])
        if x and r["value"] is not None and SHORT[x.id] not in [a for a, _ in log]:
            log.append((SHORT[x.id], x.fmt(r["value"])))
    d["log"] = log or [("Nothing lifted yet", "")]
    d["marks"] = (["Daily. Good!"] if tries else ["Daily: absent"]) + ([f"{log[0][0]}:", log[0][1]] if log else ["See me after class"]) + \
        ([f"Revise {DRILLS[weak[0]].name}"] if weak else []) + [f"Gauntlet PR: {d['pr']}"]
    return d


class Cover(QWidget):
    """Plays the change from one page to the next over the top of both."""

    def __init__(self, parent, old, new, kind, ms, clock):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setGeometry(parent.rect())
        self.old, self.new, self.kind, self.ms, self.clock, self.t0 = old, new, kind, ms, clock, clock()
        self.timer = QTimer(self, interval=8, timeout=self.step)
        self.timer.start()
        self.show()
        self.raise_()

    def step(self):
        if (self.clock() - self.t0) * 1000 >= self.ms:
            self.timer.stop()
            self.hide()
            self.deleteLater()
        else:
            self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        t = min(1.0, (self.clock() - self.t0) * 1000 / self.ms)
        w, h, k = self.width(), self.height(), ease(t)
        at = lambda pm, x, y: p.drawPixmap(QPointF(x, y), pm)        # noqa: E731
        clip = lambda x, y, a, b: p.setClipRect(QRect(round(x), round(y), round(a), round(b)))     # noqa: E731
        if self.kind == "scroll":                      # chart paper
            at(self.old, -w * k, 0)
            at(self.new, w * (1 - k), 0)
        elif self.kind == "feed":                      # through the reader
            at(self.old, 0, -h * k)
            at(self.new, 0, h * (1 - k))
        elif self.kind == "drop":
            at(self.old, 0, 0)
            b = abs(math.cos(t * math.pi * 1.5)) * (1 - t) if t < 1 else 0
            at(self.new, 0, -h * b)
        elif self.kind == "slam":
            at(self.new, 0, 0)
            if t < .45:
                clip(0, 0, w, h)
                at(self.old, 0, h * (t / .45) ** 2)
            elif t < .9:
                at(self.new, 0, math.sin((t - .45) * 40) * 9 * (.9 - t))
        elif self.kind == "doors":                     # two sliding panels part
            at(self.new, 0, 0)
            m = w / 2
            clip(0, 0, m - m * k, h)
            at(self.old, -m * k, 0)
            clip(m + m * k, 0, m, h)
            at(self.old, m * k, 0)
        elif self.kind == "clack":                     # six blinds, one after another
            at(self.old, 0, 0)
            n = 6
            for i in range(n):
                f = ease((t * 1.7 - i * .12))
                if f > 0:
                    clip(i * w / n, 0, w / n + 1, h * f)
                    at(self.new, 0, 0)
        elif self.kind == "turn":                      # the pot goes round
            a = math.cos(t * math.pi)
            pm = self.old if a > 0 else self.new
            p.fillRect(self.rect(), sk.current().kit_style.window)
            p.translate(w / 2, 0)
            p.scale(max(.02, abs(a)), 1)
            at(pm, -w / 2, 0)
        elif self.kind == "wave":
            at(self.old, 0, 0)
            n = 28
            for i in range(n):
                f = k * 1.3 - .3 * (math.sin(i / n * math.tau * 2) * .5 + .5)
                if f > 0:
                    clip(0, i * h / n, w * min(1, f), h / n + 1)
                    at(self.new, 0, 0)
        else:                                          # fade, slow
            at(self.old, 0, 0)
            p.setOpacity(k if self.kind == "fade" else t)
            at(self.new, 0, 0)


class Shell(QWidget):
    act = Signal(str)                                  # something on the Train page was chosen
    want = Signal(int)                                 # a page was chosen

    def __init__(self, store, clock=time.perf_counter):
        super().__init__()
        self.store, self.clock, self.skin = store, clock, sk.current()
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.index, self.page, self.data = 0, None, None
        self.next = None
        self.hov: dict[str, float] = {}
        self.over_id = self.focus_id = None
        self.t_in, self.t_go, self.pending = 0.0, None, None
        self.art, self.art_key = None, None
        self.ground, self.ground_key = None, None
        self.mouse = None
        self.cover = None
        self.timer = QTimer(self, interval=12, timeout=self._frame)

    # ---- geometry
    @property
    def moving(self) -> bool:
        return bool(self.store.get("animations", True))

    def ext(self) -> tuple[float, Ext]:
        s = min(self.width() / W, self.height() / H) or 1
        dx, dy = (self.width() / s - W) / 2, (self.height() / s - H) / 2
        return s, Ext(-dx, -dy, W + dx, H + dy)

    def to_px(self, r: QRectF) -> QRect:
        s, e = self.ext()
        return QRectF((r.x() - e.x0) * s, (r.y() - e.y0) * s, r.width() * s, r.height() * s).toRect()

    def at(self, q) -> QPointF:
        s, e = self.ext()
        return QPointF(q.x() / s + e.x0, q.y() / s + e.y0)

    @property
    def scene(self) -> bool:
        return self.index == 0 and self.skin.scene

    def items(self) -> list[Hot]:
        _, e = self.ext()
        nav = [Hot(f"page:{i}", r.x(), r.y(), r.width(), r.height(), PAGES[i]) for i, r in enumerate(self.skin.nav(e, not self.scene))]
        return (self.skin.hots(self.data, e) if self.scene and self.data else []) + nav

    # ---- pages
    def reroll(self) -> None:
        from .stage import usable
        self.next = tr.pick(tr.drill_stats(self.store, usable(self.store)), self.next[0] if self.next else None)

    def refresh_scene(self, pick=True) -> None:
        if pick or self.next is None:
            self.reroll()
        self.data = scene_data(self.store, self.next)
        self.art_key = None
        self.t_go = self.pending = None
        self.t_in = self.clock()
        self._wake()

    def show_page(self, i: int, widget: "QWidget | None", animate=True) -> None:
        old = self.grab() if animate and self.moving and self.isVisible() else None
        if self.page is not None and self.page is not widget:
            self.page.hide()
        self.index, self.page = i, widget
        self.over_id = self.focus_id = None
        self.hov.clear()
        if widget is not None:
            widget.setParent(self)
            self._place()
            widget.show()
        if self.scene:
            self.refresh_scene()
            self.setFocus()
        self.update()
        if old is not None:
            if self.cover is not None:
                try:
                    self.cover.hide()
                    self.cover.deleteLater()
                except RuntimeError:
                    pass
            if self.scene:
                self.t_in = self.clock() - 10              # arrive complete behind the cover...
            new = self.grab()
            ms = {"slow": 620, "slam": 420, "doors": 480, "turn": 480, "clack": 420, "wave": 460, "drop": 520}.get(self.skin.trans, 300)
            self.cover = Cover(self, old, new, self.skin.trans, ms, self.clock)

    def _place(self) -> None:
        if self.page is not None:
            self.page.setGeometry(self.to_px(self.skin.content(self.ext()[1])))

    def resizeEvent(self, _):
        self._place()

    # ---- animation
    def _wake(self):
        if not self.timer.isActive():
            self.timer.start()

    def _frame(self):
        busy = False
        step = 1.0 if not self.moving else .14
        for k in {*self.hov, self.over_id, self.focus_id} - {None}:
            goal = 1.0 if k in (self.over_id, self.focus_id) else 0.0
            v = self.hov.get(k, 0.0)
            v = min(goal, v + step) if v < goal else max(goal, v - step)
            self.hov[k] = v
            busy |= v != goal
        if self.scene and self._arrive() < 1:
            busy = True
        if self.t_go is not None:
            busy = True
            if self._leave() >= 1:
                self.t_go = None
                a, self.pending = self.pending, None
                self.timer.stop()
                self.act.emit(a)
                return
        self.update()
        if not busy:
            self.timer.stop()

    def _arrive(self) -> float:
        return 1.0 if not self.moving else min(1.0, (self.clock() - self.t_in) / .8)

    def _leave(self) -> float:
        return 1.0 if self.t_go is None or not self.moving else min(1.0, (self.clock() - self.t_go) / .6)

    # ---- painting
    def paintEvent(self, _):
        s, e = self.ext()
        dpr = self.devicePixelRatioF()
        key = (self.size().toTuple(), dpr, self.scene)
        if key != self.art_key:
            if key != self.ground_key:
                self.ground, self.ground_key = sk.render(self.skin.ground(e, self.scene), e, self.size(), dpr), key
            self.art = sk.render(self.skin.art(self.data, e), e, self.size(), dpr) if self.scene and self.data else None
            self.art_key = key
        p = QPainter(self)
        p.drawPixmap(0, 0, self.ground)
        if self.art is not None:
            p.drawPixmap(0, 0, self.art)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        p.scale(s, s)
        p.translate(-e.x0, -e.y0)
        draw = self.scene and self.data
        if draw:
            t = self._arrive()
            self._clean(p, self.skin.under, self.data, e, self.mouse if self.moving else None, t)
        for i, r in enumerate(self.skin.nav(e, not self.scene)):
            self._clean(p, self.skin.paint_nav, i, PAGES[i], r, i == self.index, self.hov.get(f"page:{i}", 0.0))
        if draw:
            self._clean(p, self.skin.over, self.data, e, t)
            for h in self.skin.hots(self.data, e):
                self._clean(p, self.skin.paint_hot, h, self.hov.get(h.id, 0.0), self.data)
        if self.scene and self.t_go is not None and self.moving:
            self._clean(p, self.skin.go, self.data, e, self._leave())

    @staticmethod
    def _clean(p, fn, *a):
        p.save()
        fn(p, *a)
        p.restore()

    # ---- input
    def _hit(self, q) -> "Hot | None":
        pt = self.at(q)
        return next((h for h in self.items() if h.r.contains(pt)), None)

    def mouseMoveEvent(self, e):
        h = self._hit(e.position())
        self.mouse = self.at(e.position())
        new = h.id if h else None
        if new != self.over_id:
            self.over_id, self.focus_id = new, None
            self.setCursor(Qt.PointingHandCursor if new else Qt.ArrowCursor)
            self._wake()
        elif self.scene and self.skin.lively and self.moving:
            self.update()

    def leaveEvent(self, _):
        self.over_id = None
        self._wake()

    def mousePressEvent(self, e):
        self.setFocus()
        self._down = (self._hit(e.position()) or Hot("", 0, 0, 0, 0)).id if e.button() == Qt.LeftButton else ""

    def mouseReleaseEvent(self, e):
        h = self._hit(e.position())
        if e.button() == Qt.LeftButton and h and h.id == getattr(self, "_down", ""):
            self.choose(h.id)

    def keyPressEvent(self, e):
        k = e.key()
        if k in (Qt.Key_Tab, Qt.Key_Backtab, Qt.Key_Right, Qt.Key_Left, Qt.Key_Down, Qt.Key_Up):
            ids = [h.id for h in self.items()]
            i = ids.index(self.focus_id) if self.focus_id in ids else -1
            back = k in (Qt.Key_Backtab, Qt.Key_Left, Qt.Key_Up)
            self.focus_id = ids[(i - 1 if i >= 0 else len(ids) - 1) if back else (i + 1) % len(ids)]
            self._wake()
        elif k in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space) and (self.focus_id or self.scene):
            self.choose(self.focus_id or "go")
        else:
            super().keyPressEvent(e)

    def focusNextPrevChild(self, _):
        return False if self.scene else super().focusNextPrevChild(_)

    def choose(self, i: str) -> None:
        if self.t_go is not None:
            return
        cue("page" if i.startswith("page:") else "go" if i == "go" else "tap")
        if i.startswith("page:"):
            self.want.emit(int(i[5:]))
        elif i == "reroll":
            self.refresh_scene()
            if self.moving:
                self.t_in = self.clock() - .4
        elif i in ("session", "mixed"):
            m = QMenu(self)
            for label, code in (("5 minutes", "5"), ("15 minutes", "15"), ("Open-ended", "open")):
                m.addAction(label).triggered.connect(lambda _=False, c=code: cue("tap") or self.act.emit(f"{'s' if i == 'session' else 'g'}{c}"))
            m.popup(QCursor.pos() if self.over_id else self.mapToGlobal(self.to_px(next(h.r for h in self.items() if h.id == i)).center()))
            self.menu = m
        elif i == "go" and self.moving:
            self.pending, self.t_go = "go", self.clock()
            self._wake()
        else:
            self.act.emit(i)
