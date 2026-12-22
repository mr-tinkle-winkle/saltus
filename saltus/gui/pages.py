from __future__ import annotations

import datetime as dt
import statistics
import time

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from .. import __version__
from .. import challenges as ch
from .. import estimate, iq
from .. import qt_ui_kit as kit
from .. import training as tr
from ..drills import CHECK, DRILLS, GROUPS, TRAINING
from ..rest import BREATHS, EXERCISES
from . import skin as sk
from .chart import Bell, Chart, Spark
from .demo import Preview
from .parts import Avatar, Button, Card, Choice, Page, Table, clear, face, grid, row, text
from .sitter import SOUNDS
from ..totals import SETS, cuts, totals
from .stage import IQ, Check, result, Fixed, Practice, usable

SCREENS = ("match", "dark", "light", "contrast")


def ago(ts) -> str:
    d = (dt.date.today() - dt.date.fromtimestamp(ts)).days
    return "today" if d <= 0 else "yesterday" if d == 1 else f"{d} days ago" if d < 60 else f"{d // 30} months ago"


class TrainPage(Page):
    def __init__(self, win):
        super().__init__("Train")
        self.win = win
        self.box = QVBoxLayout()
        self.box.setSpacing(14)
        self.lay.addLayout(self.box)
        self.lay.addStretch(1)
        self.next = None

    def reroll(self):
        s = self.win.store
        last = self.next[0] if self.next else None
        self.next = tr.pick(tr.drill_stats(s, usable(s)), last)

    def refresh(self):
        s, win = self.win.store, self.win
        self.reroll()
        clear(self.box)
        d, why = self.next
        go = Card(margins=26, spacing=10)
        big = Button("Go", lambda: win.run(lambda: Practice(s, 0, first=self.next)), px=44, strong=True, height=120)
        big.setObjectName("go")
        go.add(big)
        line = QHBoxLayout()
        line.addWidget(text(f"Next: {DRILLS[d].name}, {why}. About 90 seconds.", 15, wrap=False))
        line.addStretch(1)
        line.addWidget(Button("Something else", self.refresh, 13, height=32))
        go.lay.addLayout(line)
        self.box.addWidget(go)

        two = QHBoxLayout()
        two.setSpacing(14)
        a = Card(spacing=10).add(text("Session", 19, True), text("One drill after another, chosen the same way Go chooses.", 13, faded=True))
        a.lay.addStretch(1)
        a.lay.addLayout(row(Button("5 min", lambda: win.run(lambda: Practice(s, 300))), Button("15 min", lambda: win.run(lambda: Practice(s, 900))),
                            Button("Open-ended", lambda: win.run(lambda: Practice(s, None))), None))
        b = Card(spacing=10).add(text("Adaptive gauntlet", 19, True),
                                 text("Switches drill without warning every 30 to 90 seconds, so you never settle in. Each drill keeps its own difficulty.", 13, faded=True))
        b.lay.addStretch(1)
        b.lay.addLayout(row(Button("5 min", lambda: win.run(lambda: Practice(s, 300, mixed=True))), Button("15 min", lambda: win.run(lambda: Practice(s, 900, mixed=True))),
                            Button("Open-ended", lambda: win.run(lambda: Practice(s, None, mixed=True))), None))
        two.addWidget(a, 1)
        two.addWidget(b, 1)
        self.box.addLayout(two)

        today = ch.daily()
        key = dt.date.today().isoformat()
        tries = s.runs(modes=("daily",), key=key)
        c = Card(spacing=8)
        names = ", ".join(DRILLS[x[0]].name for x in today.legs)
        c.lay.addLayout(row(text("Daily", 19, True, wrap=False), None, text(f"Today: {tries[0]['score']:.0f}" if tries else "Not played today", 15, True, wrap=False)))
        c.add(text(f"{names}. Everyone gets exactly the same questions, and only the first try counts.", 13, faded=True))
        c.lay.addLayout(row(Button("Play again for practice" if tries else "Play", lambda: win.run(lambda: Fixed(s, ch.daily(), "daily", dt.date.today().isoformat()))), None))
        self.box.addWidget(c)

        st = tr.drill_stats(s, [x.id for x in TRAINING])
        weak = sorted(((v["struggle"], k) for k, v in st.items() if (v["struggle"] or 0) > .3), reverse=True)[:3]
        day0 = dt.datetime.combine(dt.date.today(), dt.time()).timestamp()
        mins = sum(r["seconds"] or 0 for r in s.runs(since=day0) if r["mode"] != "rest") / 60
        bits = [f"{mins:.0f} minutes today." if mins >= 1 else "Nothing yet today."]
        if weak:
            bits.append("Below your usual lately: " + ", ".join(DRILLS[k].name for _, k in weak) + ".")
        self.box.addWidget(text("  ".join(bits), 14, faded=True))


class DrillsPage(Page):
    def __init__(self, win):
        super().__init__("Drills", "Each one adjusts until you get about 80% right. Runs last about 90 seconds.")
        self.win = win
        self.box = QVBoxLayout()
        self.box.setSpacing(10)
        self.lay.addLayout(self.box)
        self.lay.addStretch(1)

    def reveal(self, group):
        """Scroll to a group (after the layout has settled)."""
        QTimer.singleShot(0, lambda: group in self.heads and self.verticalScrollBar().setValue(self.heads[group].y() - 10))

    def refresh(self):
        s = self.win.store
        clear(self.box)
        self.heads = {}
        stats = tr.drill_stats(s, [d.id for d in TRAINING])
        for g in GROUPS:
            self.box.addSpacing(6)
            self.heads[g] = text(g, 17, True)
            self.box.addWidget(self.heads[g])
            gr = grid()
            for i in range(3):
                gr.setColumnStretch(i, 1)
            for i, d in enumerate(x for x in TRAINING if x.group == g):
                runs = [r for r in s.runs(d.id, ("practice",), device=s.device) if r["level"] is not None]
                c = Card(True, spacing=4)
                c.setObjectName("drill-" + d.id)
                c.setMinimumHeight(142)
                c.add(Preview(d, self.win.sound))
                c.lay.addLayout(row(text(d.name, 16, True, wrap=False), None, text(d.fmt(runs[-1]["value"]) if runs else "new", 14, True, wrap=False)))
                c.add(text(d.blurb, 13, faded=True))
                c.lay.addStretch(1)
                c.add(Spark([r["level"] for r in runs]))
                v = stats[d.id]
                c.add(text("Not tried yet" if not v["last_ts"] else f"{v['n']} run{'s' * (v['n'] != 1)}, last {ago(v['last_ts'])}", 12, faded=True))
                c.clicked.connect(lambda i=d.id: self.win.run(lambda: Practice(s, 90, only=i)))
                gr.addWidget(c, i // 3, i % 3)
            self.box.addLayout(gr)


class ChallengesPage(Page):
    def __init__(self, win):
        super().__init__("Challenges", "These never change, so every score can be compared with any other. PRs are kept for each device.")
        self.win = win
        self.box = QVBoxLayout()
        self.box.setSpacing(10)
        self.lay.addLayout(self.box)
        self.lay.addStretch(1)

    def refresh(self):
        s = self.win.store
        clear(self.box)
        c = ch.GAUNTLET
        best = s.best(c.id)
        g = Card(margins=20, spacing=8)
        g.lay.addLayout(row(text(c.name, 21, True, wrap=False), None, text(f"★ {c.fmt(best['score'])}" if best else "No PR yet", 19, True, wrap=False)))
        g.add(text("Five minutes: " + ", ".join(DRILLS[l[0]].name for l in c.legs) + ".", 13, faded=True))
        g.lay.addLayout(row(Button("Start", lambda: self.win.run(lambda: Fixed(s, c)), strong=True), None))
        self.box.addWidget(g)
        for gr_name in GROUPS:
            self.box.addSpacing(6)
            self.box.addWidget(text(gr_name, 17, True))
            for d in [x for x in TRAINING if x.group == gr_name]:
                cs = [x for x in ch.CHALLENGES if x.kind != "gauntlet" and x.legs[0][0] == d.id]
                line = Card(margins=12, spacing=0)
                h = QHBoxLayout()
                h.setSpacing(10)
                nm = text(d.name, 15, True, wrap=False)
                nm.setMinimumWidth(190)
                h.addWidget(nm)
                h.addStretch(1)
                for x in cs:
                    b = s.best(x.id, x.lower_better)
                    btn = Button(f"{x.name}   ★ {x.fmt(b['score'])}" if b else x.name, lambda x=x: self.win.run(lambda: Fixed(s, x)), 13, height=34)
                    btn.setToolTip(x.blurb)
                    h.addWidget(btn)
                line.lay.addLayout(h)
                self.box.addWidget(line)
        self.box.addSpacing(6)
        self.box.addWidget(text("For fun", 17, True))
        tries = s.runs(modes=("iq",), key=iq.KEY)
        c = Card(margins=20, spacing=8)
        again = lambda r: lambda: self.win.review(IQ.past(s, r), lambda: IQ(s))                           # noqa: E731
        c.lay.addLayout(row(text("IQ-style test", 19, True, wrap=False), None,
                            Button(f"First try: {iq.shown(tries[0]['score'], tries[0]['correct'])}", again(tries[0]), 14, height=34) if tries else text("Not taken yet", 15, True, wrap=False)))
        c.add(text(f"{iq.COUNT} picture puzzles in {iq.MINUTES} minutes, in the same format as Mensa Norway's online test but with our own puzzles, new every time.", 13, faded=True))
        c.add(text("The score is a rough guess, so it comes with a curve of where your IQ probably is. A real IQ test is scored against thousands of people, and nobody has been measured on this one. "
                   "Your first try means the most, because practice raises scores. It's also practice for the Patterns task in the Transfer check, so if you want a clean baseline there, take that first.", 13, faded=True))
        if tries:
            x = result(tries[0])
            a, b = iq.spread(x["mean"], x["sd"])
            bell = Bell(x["mean"], x["sd"], tries[0]["score"])
            bell.setCursor(Qt.PointingHandCursor)
            bell.setToolTip("Open the full result")
            bell.clicked.connect(again(tries[0]))
            c.add(bell, text(f"From your first try: a 68% chance your IQ is between {a} and {b}.", 14, True))
        if len(tries) > 1:
            c.lay.addLayout(row(text("Later tries", 13, wrap=False), *[Button(iq.shown(r["score"], r["correct"]), again(r), 13, height=30) for r in tries[1:][-8:]], None))
        e = estimate.overall(s.runs(), cuts(s))
        if e["pieces"]:
            c.lay.addLayout(row(text("Best guess from everything you've done, not just this test:", 13, wrap=False),
                                Button(f"{e['mean']:.0f} ± {e['sd']:.0f}", lambda: (self.win.open_page("Progress"), self.win.page.show_drill("guess", "")), 13, height=30), None))
        share = kit.CustomCheckBox("Let friends see my scores")
        share.setChecked(bool(s.get("share_iq", False)))
        share.toggled.connect(lambda on: (s.set("share_iq", bool(on)), self.win.share()))
        c.lay.addLayout(row(Button("Take it again" if tries else "Start, 25 minutes", lambda: self.win.run(lambda: IQ(s))), share, None))
        self.box.addWidget(c)


RANGES = (("30 days", 30), ("90 days", 90), ("1 year", 365), ("All", None))


class ProgressPage(Page):
    def __init__(self, win):
        super().__init__("Progress")
        self.win = win
        s = win.store
        self.what = kit.CustomComboBox()
        for k, (n, _ids) in SETS.items():
            self.what.addItem(f"Total: {n.lower()}", ("total", k))
        self.what.addItem("IQ estimate (for fun)", ("guess", ""))
        self.what.addItem(ch.GAUNTLET.name, ("challenge", ch.GAUNTLET.id))
        self.what.addItem("Daily", ("daily", ""))
        for d in TRAINING:
            self.what.addItem(d.name, ("drill", d.id))
            for c in ch.CHALLENGES:
                if c.kind != "gauntlet" and c.legs[0][0] == d.id:
                    self.what.addItem(f"{d.name}: {c.name}", ("challenge", c.id))
        self.what.setMinimumWidth(220)
        self.device, self.friend = kit.CustomComboBox(), kit.CustomComboBox()
        self.device.setMinimumWidth(130)
        self.friend.setMinimumWidth(140)
        self.range = Choice([r[0] for r in RANGES], 1)
        self.as_table = kit.CustomCheckBox("Show as a table")
        self.lay.addLayout(row(self.what, self.device, self.friend, None))
        self.lay.addLayout(row(self.range, None, self.as_table))
        self.tiles = QHBoxLayout()
        self.tiles.setSpacing(12)
        self.lay.addLayout(self.tiles)
        self.extra = QVBoxLayout()
        self.lay.addLayout(self.extra)
        holder = Card(margins=14)
        self.chart = Chart()
        self.chart.setMinimumHeight(340)
        holder.add(self.chart)
        self.lay.addWidget(holder, 1)
        self.note = text("", 13, faded=True)
        self.lay.addWidget(self.note)
        self.table_box = QVBoxLayout()
        self.lay.addLayout(self.table_box)
        self.show_drill(*s.get("progress_what", ("total", "all")))
        for c in (self.what, self.device, self.friend):
            c.currentIndexChanged.connect(lambda *_: self.redraw())
        self.range.changed.connect(lambda *_: self.redraw())
        self.as_table.toggled.connect(lambda *_: self.redraw())

    def show_drill(self, kind, key):
        for i in range(self.what.count()):
            if tuple(self.what.itemData(i)) == (kind, key):
                self.what.setCurrentIndex(i)

    def refresh(self):
        s = self.win.store
        dev, fr = self.device.currentText(), self.friend.currentText()
        for c in (self.device, self.friend):
            c.blockSignals(True)
            c.clear()
        self.device.addItems(s.devices() + (["All devices"] if len(s.devices()) > 1 else []))
        self.device.setCurrentIndex(max(0, self.device.findText(dev or s.device)))
        people = [n for n in self.win.friends.people() if n != (self.win.friends.name or "You")]
        self.friend.addItem("Compare with…" if people else "No friends yet")
        self.friend.addItems(people)
        self.friend.setCurrentIndex(max(0, self.friend.findText(fr)))
        self.friend.setEnabled(bool(people))
        for c in (self.device, self.friend):
            c.blockSignals(False)
        self.redraw()

    def redraw(self):
        s = self.win.store
        kind, key = self.what.currentData()
        for x in (self.device, self.friend):
            x.setVisible(kind != "guess")
        self.as_table.setVisible(kind != "guess")
        s.set("progress_what", [kind, key])
        days = RANGES[self.range.index][1]
        since = time.time() - days * 86400 if days else 0
        dev = None if self.device.currentText() == "All devices" else self.device.currentText()
        who = self.friend.currentText() if self.friend.currentIndex() > 0 else None
        theirs = self.win.friends.people().get(who, []) if who else []
        lower, fmt, extra = False, lambda v: f"{v:.0f}", ""
        clear(self.extra)
        if kind == "guess":
            return self.draw_guess(since)
        if kind == "total":
            return self.draw_total(key, s.runs(device=dev), since, who, theirs)
        if kind == "drill":
            d = DRILLS[key]
            lower, fmt = d.lower_better, d.fmt
            pick = lambda rs, m: [(r["ts"], r["value"], {"note": f"{r['correct']} of {r['trials']} right" if not d.blocks else ""})        # noqa: E731
                                  for r in rs if r["drill"] == key and r["mode"] == m and r["value"] is not None and r["ts"] >= since]
            mine = s.runs(key, device=dev)
            series = [{"name": "Practice", "points": pick(mine, "practice")}, {"name": "Adaptive gauntlet", "points": pick(mine, "gauntlet")}]
            if who:
                series.append({"name": who, "points": sorted(pick(theirs, "practice"), key=lambda p: p[0])})
            main = series[0]["points"]
            if key in ("logic", "flaws", "assume"):
                gap = s.phrasing_gap(key)
                (a, n), (b, m) = gap["new"], gap["familiar"]
                if n >= 15 and m >= 15:
                    diff = 100 * (b / m - a / n)
                    extra = f"First time seeing a line: {a / n:.0%} right. Lines you've met before: {b / m:.0%}. " + (
                        "That gap suggests you're recognizing wordings, not just the logic." if diff > 10 else "Those match, so you're following the logic rather than the wording.")
                else:
                    extra = "Once you've seen enough questions, this shows whether you're learning the logic or just the wordings."
        else:
            mode = "daily" if kind == "daily" else "challenge"
            c = ch.BY_ID.get(key)
            if c:
                lower, fmt = c.lower_better, c.fmt

            def pts(rs):
                out, best, firsts = [], None, set()
                for r in sorted(rs, key=lambda r: r["ts"]):
                    if r["mode"] != mode or (c and r["key"] != key) or r["score"] is None:
                        continue
                    if mode == "daily":
                        if r["key"] in firsts:
                            continue
                        firsts.add(r["key"])
                    star = mode == "challenge" and (best is None or (r["score"] < best if lower else r["score"] > best))
                    best = r["score"] if star or best is None else best
                    if r["ts"] >= since:
                        out.append((r["ts"], r["score"], {"star": star, "note": r["device"] if dev is None else ""}))
                return out
            main = pts(s.runs(device=dev))
            series = [{"name": s.get("player_name") or "You", "points": main}] + ([{"name": who, "points": pts(theirs)}] if who else [])
        self.chart.setMinimumHeight(340)
        self.chart.set_data(series, fmt, lower, "Nothing in this range yet. Play it once and it shows up here.")
        self.note.setText(extra)
        self.note.setVisible(bool(extra))
        clear(self.tiles)
        if main:
            vs = [v for _, v, _ in main]
            best = min(vs) if lower else max(vs)
            facts = [("Best", fmt(best)), ("Last 5 runs" if len(vs) >= 5 else "Average", fmt(statistics.fmean(vs[-5:]))), ("Runs", str(len(vs)))]
            if len(vs) >= 10:
                a, b = statistics.fmean(vs[:5]), statistics.fmean(vs[-5:])
                facts.append(("First 5 to last 5", f"{fmt(a)} → {fmt(b)}"))
            for k, v in facts:
                self.tiles.addWidget(Card(margins=12, spacing=2).add(text(k, 12, faded=True, wrap=False), text(v, 20, True, wrap=False)), 1)
        clear(self.table_box)
        if self.as_table.isChecked():
            rows = sorted(((t, sr["name"], fmt(v), "PR" if m.get("star") else m.get("note", "")) for sr in series for t, v, m in sr["points"]), reverse=True)[:200]
            self.table_box.addWidget(Table(("When", "Line", "Result", ""), [(f"{dt.datetime.fromtimestamp(t):%Y-%m-%d %H:%M}", a, b, c_) for t, a, b, c_ in rows], (2, 2, 2, 3)))


    def draw_guess(self, since):
        """The overall IQ estimate.  See saltus/estimate.py."""
        s = self.win.store
        runs, at = s.runs(), cuts(s)
        e = estimate.overall(runs, at)
        pts = [p for p in estimate.history(runs, at) if p[0] >= since] if e["pieces"] else []
        fmt = lambda v: f"{v:.0f}"                                             # noqa: E731
        clear(self.tiles)
        clear(self.table_box)
        self.chart.setMinimumHeight(260)
        self.chart.set_data([{"name": "Estimate", "points": [(t, m, {"band": sd, "note": f"give or take {sd:.0f}"}) for t, m, sd in pts]}], fmt, False,
                            "Take the IQ-style test (bottom of Challenges), or do any drill twice, and an estimate starts here.")
        if e["pieces"]:
            m, sd = e["mean"], e["sd"]
            (a, b), (c, d) = iq.spread(m, sd), iq.spread(m, sd, 2)
            for k, v in (("Best guess", fmt(m)), ("68% chance it's", f"{a} to {b}"), ("95% chance it's", f"{c} to {d}"), ("Give or take", f"{sd:.0f}  (began at 15)")):
                self.tiles.addWidget(Card(margins=12, spacing=2).add(text(k, 12, faded=True, wrap=False), text(v, 20 if len(v) < 12 else 16, True, wrap=False)), 1)
            self.extra.addWidget(Card(margins=14).add(Bell(m, sd, m)))
            self.table_box.addWidget(Table(["Based on", "Results used", "On its own it says"], [[n, str(k), f"{x:.0f}, give or take {y:.0f}"] for n, k, x, y in e["parts"]], [3, 2, 3]))
        self.note.setText("Just for fun. This combines your IQ-style tests, challenges and drills. Each one counts for as much as that skill tends to go with IQ, so reasoning counts far more than reaction time.\n\n"
                          "Practice improves drill scores without raising IQ, so your growth only counts where it beats what practice alone would give an average person.\n\n"
                          f"The range narrows as you do more, especially more different things, but it can't get much tighter than about {estimate.FLOOR} either way. "
                          "Nobody has been measured on these drills, so what counts as average is an educated guess, and playing more can't fix that.")
        self.note.setVisible(True)

    def draw_total(self, key, runs, since, who, theirs):
        """One score for several drills.  See saltus/totals.py for what it means."""
        got = totals(runs, key, cuts(self.win.store))
        fmt = lambda v: f"{v:.0f}"                                             # noqa: E731
        pts = [p for p in got["points"] if p[0] >= since]
        if got["points"] and pts and len(pts) < len(got["points"]):            # start the range from where you stood
            before = got["points"][len(got["points"]) - len(pts) - 1]
            pts = [(max(since, before[0]), before[1], set())] + pts
        series = [{"name": n, "points": [(t, v[n], {"quiet": n != "Total" and n not in ran}) for t, v, ran in pts if n in v]} for n in got["lines"]]
        if who:
            series.append({"name": who, "points": [(t, v["Total"], {}) for t, v, _ in totals(theirs, key)["points"] if t >= since]})
        ids = SETS[key][1]
        joined = [d for d in ids if got["runs"][d] >= 2]
        self.chart.setMinimumHeight(420)
        self.chart.set_data(series, fmt, False, "Do any of these drills twice and your total starts here." if not got["points"] else "Nothing in this range yet.", together=True)
        waiting = [DRILLS[d].name + (" (1 more run)" if got["runs"][d] else "") for d in ids if d not in joined]
        extra = "You start at 100. Every drill gets harder in equal steps, so 110 means about 10 steps harder than where you started, averaged over what's on the chart. Trying a new drill never lowers it."
        if who:
            extra += f" {who} starts at 100 too, so this compares how much you've each improved, not who is better."
        if waiting:
            extra += "\n\nEach drill joins on its second run. Not in yet: " + ", ".join(waiting) + "."
        self.note.setText(extra)
        self.note.setVisible(True)
        clear(self.tiles)
        if pts:
            first, last = pts[0][1], pts[-1][1]
            week = next((v for t, v, _ in reversed(got["points"]) if t < time.time() - 7 * 86400), None)
            sign = lambda x: f"{x:+.0f}" if abs(x) >= .5 else "no change"      # noqa: E731
            facts = [("Total", fmt(last["Total"])), ("Since you started", sign(last["Total"] - 100))]
            if week:
                facts.append(("Last 7 days", sign(last["Total"] - week["Total"])))
            moves = {n: last[n] - first.get(n, 100) for n in got["lines"][1:]}
            if len(moves) > 1:
                top, low = max(moves, key=moves.get), min(moves, key=moves.get)
                if moves[top] >= .5:
                    facts.append(("Up the most", f"{top} {sign(moves[top])}"))
                if moves[low] < moves[top] - .5:
                    facts.append(("Furthest behind", f"{low} {sign(moves[low])}"))
            for k, v in facts:
                self.tiles.addWidget(Card(margins=12, spacing=2).add(text(k, 12, faded=True, wrap=False), text(v, 20 if len(v) < 14 else 15, True, wrap=False)), 1)
        clear(self.table_box)
        if self.as_table.isChecked() and pts:
            self.table_box.addWidget(Table(["When"] + got["lines"], [[f"{dt.datetime.fromtimestamp(t):%b %d, %H:%M}"] + [fmt(v[n]) if n in v else "" for n in got["lines"]] for t, v, _ in reversed(pts[-200:])],
                                           [2] + [1] * len(got["lines"])))


class CheckPage(Page):
    GAP = 28

    def __init__(self, win):
        super().__init__("Transfer check", "Getting better at a drill can just mean you've learned that drill. These four tasks need the same skills but can't be practiced, "
                                           "so if they rise too, the skill may be carrying over.")
        self.win = win
        self.box = QVBoxLayout()
        self.box.setSpacing(12)
        self.lay.addLayout(self.box)
        self.lay.addStretch(1)

    def checks(self) -> list[dict]:
        out: dict = {}
        for r in self.win.store.runs(modes=("check",), device=self.win.store.device):
            out.setdefault(r["key"], {"ts": r["ts"]})[r["drill"]] = r["score"]
        return sorted((c for c in out.values() if len(c) == 5), key=lambda c: c["ts"])

    @staticmethod
    def baseline(cs) -> int:
        """How many of the first checks were taken close together, before training: the last of them is the baseline."""
        n = min(1, len(cs))
        while n < min(3, len(cs)) and cs[n]["ts"] - cs[n - 1]["ts"] < 10 * 86400:
            n += 1
        return n

    def status(self):
        """(can start, sentence)"""
        cs = self.checks()
        n = self.baseline(cs)
        if n == len(cs) and n < 3 and (not n or time.time() - cs[-1]["ts"] < 10 * 86400):
            return True, ["Take this two or three times before you train much. Scores jump early just from learning the format, so your last one becomes the baseline.",
                          "One done. Take it again, today or tomorrow. The last one before you start training counts as your baseline.",
                          "Two done. One more is optional; after that it's once a month."][n]
        due = cs[-1]["ts"] + self.GAP * 86400
        if time.time() >= due:
            return True, "Your monthly check is ready."
        return False, f"Next one on {dt.date.fromtimestamp(due):%B} {dt.date.fromtimestamp(due).day}. Spacing them out keeps you from getting better at the check itself."

    def refresh(self):
        s = self.win.store
        clear(self.box)
        ok, line = self.status()
        cs = self.checks()
        c = Card(margins=20, spacing=10).add(text(line, 15))
        b = Button("Start, about 10 minutes", lambda: self.win.run(lambda: Check(s, int(time.time()))), strong=ok)
        b.setEnabled(ok)
        c.lay.addLayout(row(b, None))
        self.box.addWidget(c)
        n = self.baseline(cs)
        base = cs[n - 1] if cs else None
        for d in CHECK:
            card = Card(spacing=6)
            now = cs[-1][d.id] if cs else None
            right = "" if now is None else f"{now:.0f}" if len(cs) == n else f"{base[d.id]:.0f} → {now:.0f}"
            card.lay.addLayout(row(text(d.name, 16, True, wrap=False), None, text(right, 18, True, wrap=False)))
            card.add(text(self.verdict(d, cs, base), 13, faded=True))
            self.box.addWidget(card)
        if len(cs) > 1:
            self.box.addWidget(Table(["Check"] + [d.name for d in CHECK],
                                     [[f"{dt.date.fromtimestamp(x['ts']):%b} {dt.date.fromtimestamp(x['ts']).day}"] + [f"{x[d.id]:.0f}" for d in CHECK] for x in cs],
                                     [1] * 5))
        self.box.addWidget(text("This is one person's data, and retaking any test helps a little, so treat it as a hint rather than proof. For a better test, leave some drills "
                                "until a month after the others and see whether only the matching task moves.", 13, faded=True))

    def verdict(self, d, cs, base) -> str:
        if len(cs) == self.baseline(cs):
            return d.blurb
        gain = (cs[-1][d.id] - base[d.id]) / max(1, base[d.id])
        s = self.win.store
        moved = []
        for p in d.pairs:
            ls = [r["level"] for r in s.runs(p, ("practice",), device=s.device) if r["level"] is not None]
            if len(ls) >= 10 and statistics.fmean(ls[-5:]) - statistics.fmean(ls[:5]) > 5:
                moved.append(DRILLS[p].name)
        up = gain > .2 and cs[-1][d.id] - base[d.id] >= 3      # less than that is ordinary day-to-day noise
        if moved and up:
            return f"{' and '.join(moved)} improved, and this rose {gain:.0%} too. The skill may be carrying over."
        if moved:
            return f"{' and '.join(moved)} improved, but this hasn't clearly moved ({gain:+.0%}). You may mostly be learning the drill."
        return f"{gain:+.0%} since your baseline. The matching drills ({', '.join(DRILLS[p].name for p in d.pairs)}) haven't clearly improved yet."


class FriendsPage(Page):
    def __init__(self, win):
        super().__init__("Friends")
        self.win = win
        self.banner = QVBoxLayout()
        self.lay.addLayout(self.banner)
        self.what = kit.CustomComboBox()
        self.what.setMinimumWidth(320)
        self.what.addItem("Daily, today", ("daily", 0))
        self.what.addItem("Daily, yesterday", ("daily", 1))
        self.what.addItem("Rest, last 7 days", ("rest", ""))
        for c in ch.CHALLENGES:
            self.what.addItem(c.name if c.kind == "gauntlet" else f"{DRILLS[c.legs[0][0]].name}: {c.name}", ("challenge", c.id))
        for d in TRAINING:
            self.what.addItem(f"{d.name}: practice level", ("level", d.id))
        self.what.currentIndexChanged.connect(lambda *_: self.redraw())
        self.faces = grid(10)
        self.lay.addLayout(self.faces)
        self.viewing = None                         # whose profile is open, or None for the boards
        self.bar = QWidget()
        self.bar.setLayout(row(self.what, None, Button("Open the folder", self.open_folder, 13, height=34)))
        self.bar.layout().setContentsMargins(0, 0, 0, 0)
        self.lay.addWidget(self.bar)
        self.box = QVBoxLayout()
        self.lay.addLayout(self.box)
        self.lay.addStretch(1)
        self.foot = text("", 13, faded=True)
        self.lay.addWidget(self.foot)

    def open_folder(self):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        f = self.win.friends.folder
        if f and f.is_dir():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(f)))
        else:
            self.win.open_page("Settings")

    def refresh(self):
        self.win.friends.refresh()
        self.redraw()

    def redraw(self):
        f = self.win.friends
        clear(self.banner)
        clear(self.box)
        clear(self.faces)
        if not f.ready:
            c = Card(margins=20, spacing=10).add(text("Compare scores with friends", 18, True), text(
                "1. Make a folder and share it with your friends in Syncthing, set to send and receive.\n"
                "2. In Settings, pick a name and choose that folder.\n"
                "3. Your friends do the same. Everyone shows up here as their files arrive.", 14))
            c.lay.addLayout(row(Button("Open Settings", lambda: self.win.open_page("Settings"), strong=True), None))
            self.banner.addWidget(c)
        for file in f.same_name():
            d = f.files[file]
            c = Card(spacing=10).add(text(f"“{d['device']}” is also using the name {d['name']}. Is that your other computer?", 15))
            c.lay.addLayout(row(Button("Yes, combine them", lambda x=file: (f.link(x, True), self.redraw())),
                                Button("No, someone else", lambda x=file: (f.link(x, False), self.redraw())), None))
            self.banner.addWidget(c)
        if f.ready:
            f.people()
            seen = {}
            for d in f.files.values():
                seen.setdefault(d["name"].casefold(), d)
            mine = (f.name, None, f.description)
            for n, upd, about in [mine] + [(d["name"], d["updated"], next((x["description"] for x in f.files.values() if x["name"] == d["name"] and x["description"]), ""))
                                           for d in seen.values() if d["name"].casefold() != f.name.casefold()]:
                c = Card(True, margins=10, spacing=2)
                c.setObjectName("face")
                c.clicked.connect(lambda n=n: self.open_profile(n))
                c.setFixedWidth(170)
                c.lay.addWidget(Avatar(f.faces.get(n) or next((d["avatar"] for d in f.files.values() if d["name"] == n and d["avatar"]), None), 56, n), 0, Qt.AlignHCenter)
                c.add(text(n, 14, True, wrap=False, align=Qt.AlignHCenter))
                if about:
                    c.add(text(about, 12, align=Qt.AlignHCenter))
                c.lay.addStretch(1)
                c.add(text("you" if upd is None else ago(upd), 12, faded=True, wrap=False, align=Qt.AlignHCenter))
                c.setToolTip((about + "\n\n" if about else "") + "Click to see their scores and PBs")
                k = self.faces.count()
                self.faces.addWidget(c, k // 7, k % 7)
            self.faces.setColumnStretch(7, 1)
        everyone = f.people() if f.ready else {}
        if self.viewing is not None and self.viewing not in everyone:
            self.viewing = None
        self.bar.setVisible(self.viewing is None)
        if self.viewing is not None:
            self.profile(self.viewing, everyone[self.viewing])
            self.foot.setText("")
            return
        kind, key = self.what.currentData()
        fmt, lower = (lambda v: f"{v:.0f}"), False
        if kind == "daily":
            rows = f.board("daily", (dt.date.today() - dt.timedelta(days=key)).isoformat())
        elif kind == "rest":
            fmt, rows = (lambda v: f"{v:.0f} min"), f.board("rest")
        elif kind == "challenge":
            c = ch.BY_ID[key]
            fmt, lower = c.fmt, c.lower_better
            rows = f.board("challenge", key, lower_better=lower)
        else:
            d = DRILLS[key]
            fmt = lambda lv: d.fmt(d.value(lv))             # noqa: E731
            rows = f.board("level", drill=key)
        me = f.name or "You"
        if rows:
            lead = next((i for i, r in enumerate(rows) if r["name"] == me), None)
            cells = [(str(i), face(r.get("avatar"), r["name"], 14, 26, i - 1 == lead), fmt(r["score"]), r["device"] + (f", {r['hz']:.0f} Hz" if r["hz"] else ""), ago(r["ts"])) for i, r in enumerate(rows, 1)]
            self.box.addWidget(Table(("", "Name", "Score", "Device", "When"), cells, (0, 3, 2, 4, 2), next((i for i, r in enumerate(rows) if r["name"] == me), None)))
        else:
            self.box.addWidget(Card(margins=20).add(text("Nobody has a score here yet.", 15, faded=True)))
        if kind == "rest":
            self.box.addWidget(text("Only people who chose to share their Rest time are here. " + (
                "You're sharing yours." if self.win.store.get("share_rest", False) else "You aren't, so nobody else sees your row."), 13, faded=True))
        bits = [f"{d['name']} ({d['device']}): updated {ago(d['updated'])}" for d in f.files.values()]
        if f.problems:
            bits.append("Skipped: " + "; ".join(f.problems))
        self.foot.setText("\n".join(bits))


    def open_profile(self, name):
        self.viewing = name
        self.redraw()
        self.verticalScrollBar().setValue(0)

    def profile(self, name, runs):
        """Everything of one person's: their bests, where each drill stands, and what they did last."""
        f = self.win.friends
        me = name == (f.name or "You")
        info = next((d for d in f.files.values() if d["name"] == name), None)
        about = f.description if me else (info or {}).get("description", "")
        head = Card(margins=18, spacing=6)
        top = QHBoxLayout()
        top.setSpacing(16)
        top.addWidget(Avatar(f.faces.get(name), 88, name))
        col = QVBoxLayout()
        col.setSpacing(4)
        col.addWidget(text(name + ("  (you)" if me else ""), 22, True, wrap=False))
        if about:
            col.addWidget(text(about, 14))
        devices = sorted({r["device"] for r in runs if r.get("device")})
        bits = [f"{len([r for r in runs if r['mode'] != 'leg'])} runs"] + ([", ".join(devices)] if devices else [])
        if not me and info:
            bits.append(f"updated {ago(info['updated'])}")
        col.addWidget(text("  ·  ".join(bits), 13, faded=True))
        col.addStretch(1)
        top.addLayout(col, 1)
        top.addWidget(Button("Back to the boards", self.close_profile, 13, height=34), 0, Qt.AlignTop)
        head.lay.addLayout(top)
        self.box.addWidget(head)

        best = []
        for c in ch.CHALLENGES:
            rs = [r for r in runs if r["mode"] == "challenge" and r["key"] == c.id and r["score"] is not None]
            if rs:
                b = (min if c.lower_better else max)(rs, key=lambda r: r["score"])
                last = max(rs, key=lambda r: r["ts"])
                what = c.name if c.kind == "gauntlet" else f"{DRILLS[c.legs[0][0]].name}: {c.name}"
                best.append((what, c.fmt(b["score"]), c.fmt(last["score"]), str(len(rs)), b["device"], ago(b["ts"])))
        daily = [r for r in runs if r["mode"] == "daily" and r["score"] is not None]
        if daily:
            first = {}
            for r in sorted(daily, key=lambda r: r["ts"]):
                first.setdefault(r["key"], r)          # only the first try of a day counts
            b, last = max(first.values(), key=lambda r: r["score"]), max(first.values(), key=lambda r: r["key"])
            best.insert(0, ("Daily", f"{b['score']:.0f}", f"{last['score']:.0f}", str(len(first)), b["device"], ago(b["ts"])))
        iqs = [r for r in runs if r["mode"] == "iq" and r["score"] is not None]
        if iqs:
            b, last = max(iqs, key=lambda r: r["score"]), max(iqs, key=lambda r: r["ts"])
            best.append(("IQ-style test (for fun)", f"{b['score']:.0f}", f"{last['score']:.0f}", str(len(iqs)), b["device"], ago(b["ts"])))
        self.box.addWidget(text("Personal bests", 17, True))
        if best:
            self.box.addWidget(Table(("", "Best", "Latest", "Tries", "Device", "Best set"), best, (5, 2, 2, 1, 3, 2)))
        else:
            self.box.addWidget(Card(margins=16).add(text("No challenges played yet.", 14, faded=True)))

        levels = []
        for d in TRAINING:
            rs = sorted((r for r in runs if r["drill"] == d.id and r["mode"] in ("practice", "mixed") and r["level"] is not None), key=lambda r: r["ts"])
            if rs:
                now = sum(r["level"] for r in rs[-3:]) / len(rs[-3:])
                top_ = max(rs, key=lambda r: r["level"])
                levels.append((d.name, d.fmt(d.value(now)), d.fmt(d.value(top_["level"])), str(len(rs)), ago(rs[-1]["ts"])))
        self.box.addWidget(text("Drills", 17, True))
        if levels:
            self.box.addWidget(Table(("", "Now", "Best ever", "Runs", "Last"), levels, (5, 2, 2, 1, 2)))
        else:
            self.box.addWidget(Card(margins=16).add(text("No practice yet.", 14, faded=True)))
        rest = [r for r in runs if r["mode"] == "rest"]
        if rest:
            week = sum(r["seconds"] or 0 for r in rest if r["ts"] > time.time() - 7 * 86400) / 60
            self.box.addWidget(text(f"Rest: {week:.0f} minutes in the last 7 days, {sum(r['seconds'] or 0 for r in rest) / 60:.0f} in all.", 14, faded=True))

        recent = []
        for r in sorted((r for r in runs if r["mode"] != "leg"), key=lambda r: -r["ts"])[:20]:
            m = r["mode"]
            if m == "challenge" and r["key"] in ch.BY_ID:
                c = ch.BY_ID[r["key"]]
                what, sc = (c.name if c.kind == "gauntlet" else f"{DRILLS[c.legs[0][0]].name}: {c.name}"), c.fmt(r["score"]) if r["score"] is not None else ""
            elif m == "daily":
                what, sc = "Daily", f"{r['score']:.0f}" if r["score"] is not None else ""
            elif m == "iq":
                what, sc = "IQ-style test", f"{r['score']:.0f}" if r["score"] is not None else ""
            elif m == "rest":
                what, sc = "Rest", f"{(r['seconds'] or 0) / 60:.0f} min"
            elif m == "check":
                what, sc = "Transfer check: " + (DRILLS[r["drill"]].name if r["drill"] in DRILLS else r["drill"]), f"{r['score']:.0f}" if r["score"] is not None else ""
            elif r["drill"] in DRILLS:
                d = DRILLS[r["drill"]]
                what, sc = d.name, d.fmt(r["value"]) if r["value"] is not None else ""
            else:
                continue
            recent.append((what, sc, r["device"], ago(r["ts"])))
        self.box.addWidget(text("Most recent", 17, True))
        if recent:
            self.box.addWidget(Table(("", "Score", "Device", "When"), recent, (5, 2, 3, 2)))
        else:
            self.box.addWidget(Card(margins=16).add(text("Nothing yet.", 14, faded=True)))

    def close_profile(self):
        self.viewing = None
        self.redraw()


class RestPage(Page):
    def __init__(self, win):
        super().__init__("Rest", "Nothing here is scored, and Go never picks it. Only the time is kept.")
        self.win = win
        s = win.store
        bar = Card(margins=12, spacing=8)
        self.sound = kit.CustomComboBox()
        self.sound.setFont(sk.current().font(13))
        for k, n in SOUNDS:
            self.sound.addItem(n, k)
        self.sound.setCurrentIndex(max(0, self.sound.findData(s.get("rest_sound", "none"))))
        self.sound.currentIndexChanged.connect(lambda *_: s.set("rest_sound", self.sound.currentData()))
        self.pattern = kit.CustomComboBox()
        self.pattern.setFont(sk.current().font(13))
        for k, (n, _) in BREATHS.items():
            self.pattern.addItem(n, k)
        self.pattern.setCurrentIndex(max(0, self.pattern.findData(s.get("breath_pattern", "long"))))
        self.pattern.currentIndexChanged.connect(lambda *_: s.set("breath_pattern", self.pattern.currentData()))
        self.pattern.setMinimumWidth(250)
        self.sound.setMinimumWidth(140)
        bar.lay.addLayout(row(text("Background", 14, wrap=False), self.sound, None, text("Breathing", 14, wrap=False), self.pattern))
        self.lay.addWidget(bar)
        g = grid()
        for i in range(3):
            g.setColumnStretch(i, 1)
        for i, x in enumerate(EXERCISES):
            c = Card(margins=14, spacing=6)
            c.add(text(x.name, 18, True), text(x.blurb, 13, faded=True))
            c.lay.addStretch(1)
            mins = list(x.minutes)
            pick = Choice([str(m) for m in mins], mins.index(s.get("rest_len_" + x.id, x.usual)) if s.get("rest_len_" + x.id, x.usual) in mins else 0, 38)
            pick.changed.connect(lambda k, x=x: s.set("rest_len_" + x.id, x.minutes[k]))
            b = Button("Begin", lambda x=x, p=pick: win.sit(x, x.minutes[p.index]), strong=True, height=36)
            b.setObjectName("rest-" + x.id)
            c.lay.addLayout(row(text("Minutes", 12, faded=True, wrap=False), None))
            c.add(pick)
            c.lay.addLayout(row(b, None))
            g.addWidget(c, i // 3, i % 3)
        self.lay.addLayout(g)
        self.total = text("", 14, faded=True)
        self.lay.addWidget(self.total)
        self.share = kit.CustomCheckBox("Let friends see my Rest time")
        self.share.toggled.connect(lambda on: (s.set("share_rest", bool(on)), win.share()))
        self.lay.addWidget(self.share)
        self.lay.addStretch(1)

    def refresh(self):
        s = self.win.store
        rs = s.runs(modes=("rest",))
        week = sum(r["seconds"] or 0 for r in rs if r["ts"] > time.time() - 7 * 86400) / 60
        allt = sum(r["seconds"] or 0 for r in rs) / 60
        self.total.setText(f"{week:.0f} minutes in the last 7 days, {allt:.0f} in all." if rs else "Try one minute of paced breathing if you're not sure where to start.")
        self.share.blockSignals(True)
        self.share.setChecked(bool(s.get("share_rest", False)))
        self.share.blockSignals(False)


def preview(cls, variant: int, data: dict, w: int, dpr: float) -> QPixmap:
    """A theme's Train page as a thumbnail."""
    k, e, h = cls(variant), sk.Ext(), round(w * sk.H / sk.W)
    from PySide6.QtCore import QSize
    pm = sk.render(k.ground(e, k.scene) + (k.art(data, e) if k.scene else ""), e, QSize(w, h), dpr)
    p = QPainter(pm)
    p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
    p.scale(w / sk.W, w / sk.W)

    def do(fn, *a):
        p.save()
        fn(p, *a)
        p.restore()
    if k.scene:
        do(k.under, data, e, None, 1.0)
        do(k.over, data, e, 1.0)
        for x in k.hots(data, e):
            do(k.paint_hot, x, 0.0, data)
    else:
        for i in range(3):
            do(k.card, QRectF(230, 40 + i * 250, 960, 226), 0.0, False)
        do(k.button, QRectF(260, 70, 900, 130), 0.0, False, True, False)
        do(k.t, QRectF(260, 70, 900, 130), "Go", 60, "display", k.c["window"])
    for i, r in enumerate(k.nav(e, False)):
        do(k.paint_nav, i, sk.PAGES[i], r, i == 0, 0.0)
    p.end()
    return pm


class ThemePicker(QLabel):
    """Cards with a live thumbnail each, drawn one at a time so the page opens at once."""

    def __init__(self, win):
        super().__init__()
        self.win = win
        self.g = grid(10)
        self.setLayout(self.g)
        self.cards, self.todo = {}, []
        for i in range(3):
            self.g.setColumnStretch(i, 1)
        for i, (k, cls) in enumerate(sk.all_skins().items()):
            c = Card(True, margins=8, spacing=4)
            c.setObjectName("theme-" + k)
            pic = QLabel()
            pic.setFixedSize(212, 140)
            on = k == sk.current().id
            c.lay.addWidget(pic, 0, Qt.AlignHCenter)
            c.add(text(cls.name + ("  (now)" if on else ""), 16, True, wrap=False), text(cls.blurb, 12, faded=True))
            c.lay.addStretch(1)
            c.clicked.connect(lambda k=k: win.set_theme(k))
            self.g.addWidget(c, i // 3, i % 3)
            self.cards[k] = pic
            self.todo.append(k)
        self.data = None
        self.timer = QTimer(self, interval=5, timeout=self._one)

    def showEvent(self, _):
        if self.todo:
            self.timer.start()

    def _one(self):
        if not self.todo:
            return self.timer.stop()
        if self.data is None:
            from .shell import scene_data
            self.data = scene_data(self.win.store, ("switch", "not done lately"))
            return
        k = self.todo.pop(0)
        v = int((self.win.store.get("theme_variants", {}) or {}).get(k, 0))
        self.cards[k].setPixmap(preview(sk.all_skins()[k], v, self.data, 212, self.devicePixelRatioF()))


class SettingsPage(Page):
    def __init__(self, win):
        super().__init__("Settings")
        self.win, s = win, win.store

        def group(title):
            c = Card(margins=18, spacing=10).add(text(title, 17, True))
            self.lay.addWidget(c)
            return c

        def field(card, name, w, hint=""):
            lb = text(name, 14, wrap=False)
            lb.setFixedWidth(150)
            card.lay.addLayout(row(lb, w) if hint == "wide" else row(lb, w, None))

        def check(card, name, key, default, after=None):
            b = kit.CustomCheckBox(name)
            b.setChecked(bool(s.get(key, default)))
            b.toggled.connect(lambda on: (s.set(key, bool(on)), after and after()))
            card.add(b)
            return b
        g = group("Friends")
        self.name = kit.CustomLineEdit(s.get("player_name", ""))
        self.name.setMinimumWidth(260)
        self.name.setMaxLength(30)
        self.name.setPlaceholderText("What your friends see")
        self.name.editingFinished.connect(self.save_names)
        field(g, "Your name", self.name)
        self.pic = Avatar(s.get("avatar") or None, 48, s.get("player_name", ""))
        self.pic_path = kit.CustomLineEdit(s.get("avatar", ""))
        self.pic_path.setPlaceholderText("A picture or a gif (a gif animates)")
        self.pic_path.setMinimumWidth(260)
        self.pic_path.editingFinished.connect(lambda: self.save_picture(self.pic_path.text()))
        self.about = kit.CustomLineEdit(s.get("description", ""))
        self.about.setPlaceholderText("A line about you, for your friends")
        self.about.setMaxLength(160)
        self.about.setMinimumWidth(420)
        self.about.editingFinished.connect(self.save_about)
        field(g, "Description", self.about, "wide")
        g.lay.addLayout(row(*self._labelled("Profile picture"), self.pic, self.pic_path, Button("Choose…", self.choose_picture, 13, height=34),
                            Button("Clear", lambda: self.save_picture(""), 13, height=34), None))
        self.folder = text(s.get("friends_folder") or "Not chosen yet", 14, wrap=False)
        g.lay.addLayout(row(*self._labelled("Shared folder"), self.folder, None, Button("Choose…", self.choose_folder, 13, height=34), Button("Stop sharing", self.stop, 13, height=34)))
        g.add(text("Share this folder with your friends in Syncthing. Everything you do in Saltus is visible to anyone in it, practice included. Rest is left out unless you tick the box below, and so is the IQ-style test unless you allow it on the Challenges page.", 13, faded=True))
        check(g, "Share my Rest time too", "share_rest", False, win.share)
        g = group("This device")
        self.device = kit.CustomLineEdit(s.device)
        self.device.setMinimumWidth(260)
        self.device.setMaxLength(30)
        self.device.editingFinished.connect(self.save_names)
        field(g, "Name", self.device)
        self.hz = text("", 13, faded=True)
        g.add(self.hz)
        check(g, "Go full screen to train (Esc or F11 goes back to a window)", "fullscreen", True)
        g = group("Sound")
        check(g, "Sound", "sound", True, win.sound.refresh)
        check(g, "Right and wrong sounds", "sound_feedback", True, win.sound.refresh)
        check(g, "Button and menu sounds", "sound_ui", True, win.sound.refresh)
        self.set_ = kit.CustomComboBox()
        for i, n in [("match", "Match the theme")] + [(c.id, c.name) for c in sk.all_skins().values()]:
            self.set_.addItem(n, i)
        self.set_.setCurrentIndex(max(0, self.set_.findData(s.get("sound_set", "match"))))
        self.set_.setMinimumWidth(190)
        self.set_.currentIndexChanged.connect(lambda *_: (s.set("sound_set", self.set_.currentData()), win.sound.refresh(), win.sound.cue("right")))
        field(g, "Sound set", self.set_)
        self.vol = kit.VolumeBar()
        self.vol.set_value(int(s.get("volume", 70)))
        self.vol.value_changed.connect(lambda v: (s.set("volume", v), win.sound.refresh()))
        self.vol.setFixedSize(320, 40)
        g.lay.addLayout(row(self.vol, Button("Test", lambda: win.sound.letter("K"), 13, height=34, sound=None), None))
        self.heard = text(win.sound.describe(), 13, faded=True)
        g.add(self.heard)
        win.sound.changed.connect(self._sound_status)
        check(g, "Show the letters in dual n-back too", "nback_letters", False)
        g = group("Training")
        check(g, "Explain mistakes", "explain", True)
        g.add(text("Drills that Go, sessions and the gauntlet can pick:", 14))
        off = set(s.get("drills_off", []))
        gr = grid(8)
        self.boxes = {}
        for i, d in enumerate(TRAINING):
            b = kit.CustomCheckBox(d.name)
            b.setChecked(d.id not in off)
            b.toggled.connect(self.save_drills)
            self.boxes[d.id] = b
            gr.addWidget(b, i // 3, i % 3)
        g.lay.addLayout(gr)
        g = group("Theme")
        self.themes = ThemePicker(win)
        g.add(self.themes)
        names = [n for n, _ in sk.current().variants]
        self.look = Choice(names, sk.current().v)
        self.look.changed.connect(lambda i: win.set_theme(sk.current().id, i))
        g.lay.addLayout(row(text(f"{sk.current().name} comes in:", 14, wrap=False), self.look, None))
        rnd = check(g, "Random theme each time Saltus opens, from these:", "random_theme", False, lambda: self._random_shown())
        self.pool = QWidget()
        pg = grid(6)
        self.pool.setLayout(pg)
        pg.setContentsMargins(26, 0, 0, 0)
        mix = set(s.get("random_themes") or sk.all_skins())
        self.mix = {}
        for i, (k, cls) in enumerate(sk.all_skins().items()):
            b = kit.CustomCheckBox(cls.name)
            b.setChecked(k in mix)
            b.toggled.connect(self.save_mix)
            self.mix[k] = b
            pg.addWidget(b, i // 4, i % 4)
        g.add(self.pool)
        self._random_shown(rnd.isChecked())
        check(g, "Animations", "animations", True, win.apply_motion)
        self.screen_ = Choice(["Match the theme", "Dark", "Light", "High contrast"], max(0, SCREENS.index(s.get("drill_screen", "match")) if s.get("drill_screen", "match") in SCREENS else 0))
        self.screen_.changed.connect(lambda i: (s.set("drill_screen", SCREENS[i]), win.apply_motion()))
        g.lay.addLayout(row(text("Drill screen:", 14, wrap=False), self.screen_, None))
        g.add(text("Drills always use a plain look, so your scores stay comparable. High contrast is pure black and white.", 13, faded=True))
        g = group("Your data")
        g.lay.addLayout(row(Button("Export a backup…", self.export, 13), Button("Export a spreadsheet…", self.export_csv, 13), Button("Import a backup…", self.import_, 13), None))
        self.lay.addWidget(text(f"Saltus {__version__}", 12, faded=True))
        self.lay.addStretch(1)

    def save_about(self):
        from ..friends import about
        t = about(self.about.text())
        self.about.setText(t)
        if t != (self.win.store.get("description") or ""):
            self.win.store.set("description", t)
            self.win.share()

    def choose_picture(self):
        p, _ = kit.get_open_file_name(self, "Choose a profile picture", self.pic_path.text(),
                                      "Pictures (*.png *.jpg *.jpeg *.gif *.webp *.bmp);;All files (*)")
        if p:
            self.save_picture(p)

    def save_picture(self, path):
        from pathlib import Path
        from ..friends import PICTURE_BYTES, PICTURES
        path = path.strip()
        q = Path(path).expanduser() if path else None
        if q and not (q.is_file() and q.suffix.lower() in PICTURES):
            self.pic_path.setText(self.win.store.get("avatar", ""))
            return kit.show_message(self, "Can't use that picture", "It needs to be a png, jpg, gif, webp or bmp file.")
        if q and q.stat().st_size > PICTURE_BYTES:
            self.pic_path.setText(self.win.store.get("avatar", ""))
            return kit.show_message(self, "Can't use that picture", "It's over 12 MB, which is a lot to send every friend. Try a smaller one.")
        self.win.store.set("avatar", str(q) if q else "")
        self.pic_path.setText(str(q) if q else "")
        self.pic.name = self.win.store.get("player_name", "")
        self.pic.set_path(q)
        self.win.share()

    def _random_shown(self, on=None):
        self.pool.setVisible(bool(self.win.store.get("random_theme", False)) if on is None else on)

    def save_mix(self, *_):
        on = [k for k, b in self.mix.items() if b.isChecked()]
        if not on:                                  # never none: keep the one just unticked
            b = next(b for b in self.mix.values() if b is self.sender())
            b.blockSignals(True)
            b.setChecked(True)
            b.blockSignals(False)
            return
        self.win.store.set("random_themes", on)

    def _sound_status(self):
        self.heard.setText(self.win.sound.describe())

    @staticmethod
    def _labelled(name):
        lb = text(name, 14, wrap=False)
        lb.setFixedWidth(150)
        return (lb,)

    def refresh(self):
        hz = self.win.stage.screen_hz()
        self._sound_status()
        self.hz.setText(f"This screen: {hz:.0f} Hz, so one frame is {1000 / hz:.1f} ms. PRs are kept separately for each device name.")

    def save_names(self):
        s = self.win.store
        s.set("player_name", self.name.text().strip())
        s.rename_device(self.device.text())
        self.device.setText(s.device)
        self.pic.name = s.get("player_name", "")
        self.pic.update()
        self.win.share()

    def save_drills(self, *_):
        self.win.store.set("drills_off", [k for k, b in self.boxes.items() if not b.isChecked()])

    def choose_folder(self):
        f = kit.get_existing_directory(self, "Choose the shared folder", self.win.store.get("friends_folder") or "")
        if f:
            self.win.store.set("friends_folder", f)
            self.folder.setText(f)
            self.win.share()
            if not self.name.text().strip():
                self.name.setFocus()

    def stop(self):
        fr, s = self.win.friends, self.win.store
        if not fr.folder or not kit.ask_confirm(self, "Stop sharing", "This deletes your file from the shared folder, and friends stop seeing your scores. "
                                                                      "Your own history stays here.", "Stop sharing", danger=True):
            return
        last = s.get("friends_last_file")
        if last:
            from pathlib import Path
            Path(last).unlink(missing_ok=True)
        s.set("friends_last_file", None)
        s.set("friends_folder", None)
        self.folder.setText("Not chosen yet")
        self.win.share()

    def _say(self, title, fn):
        try:
            kit.show_message(self, title, fn())
        except (OSError, ValueError) as e:
            kit.show_message(self, title, f"That didn't work: {e}")

    def export(self):
        p = self._save_name("saltus-backup.json", "JSON (*.json)")
        if p:
            self._say("Export", lambda: f"Saved {self.win.store.export_json(p)} runs.")

    def export_csv(self):
        p = self._save_name("saltus.csv", "CSV (*.csv)")
        if p:
            self._say("Export", lambda: f"Saved {self.win.store.export_csv(p)} runs.")

    def _save_name(self, name, kind):
        r = kit.get_save_file_name(self, "Save as", name, kind)
        return r[0] if isinstance(r, tuple) else r

    def import_(self):
        r = kit.get_open_file_name(self, "Import a backup", "", "JSON (*.json)")
        p = r[0] if isinstance(r, tuple) else r
        if p:
            self._say("Import", lambda: f"Added {self.win.store.import_json(p)} runs that weren't here already.")


__all__ = ["TrainPage", "DrillsPage", "ChallengesPage", "ProgressPage", "CheckPage", "FriendsPage", "SettingsPage", "RestPage"]
