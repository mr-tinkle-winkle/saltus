"""Screenshots with made-up history.  python tools/shots.py OUTDIR [THEME[:VARIANT] ...] [-dDRILL ...] [--size WxH]
With themes named: every page of each, the cue card, the summary and a Rest exercise.  Without: every drill."""
import os
import random
import sys
import tempfile
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from saltus import challenges as ch, qt_ui_kit as kit
from saltus.drills import DRILLS
from saltus.friends import Friends
from saltus.gui.app import PAGES, Window, load_theme
from saltus.gui.stage import Practice
from saltus.rest import BY_ID as REST
from saltus.store import Store


def history(s, seed=1, gain=14, days=45, hz=500.0):
    r = random.Random(seed)
    now = time.time()
    for d in DRILLS.values():
        if d.id == "iq":
            continue
        if d.tested:
            for k, age in enumerate((days + 2, days + 1.5, days + 1, 12)):
                s.add_run(drill=d.id, mode="check", key=str(k), ts=now - age * 86400, score=round(r.uniform(10, 14) + (k == 3) * r.uniform(0, 4), 1), level=1, value=1, trials=20, correct=14, seconds=150, hz=hz)
            continue
        lv = r.uniform(15, 30)
        for i in range(r.randrange(8, 26)):
            age = days * (1 - (i + r.random() * .6) / 26)
            x = lv + gain * i / 26 + r.gauss(0, 2.5)
            n = r.randrange(20, 40)
            mixed = r.random() < .25
            s.add_run(drill=d.id, mode="gauntlet" if mixed else "practice", ts=now - age * 86400, level=x - 4 * mixed, value=d.value(x - 4 * mixed), trials=n, correct=int(n * .8), rt_ms=900, seconds=90, hz=hz)
        s.set_level(d.id, x)
    for c in ch.CHALLENGES[:20]:
        for i in range(r.randrange(2, 8)):
            base = {"gauntlet": 320, "climb": 14, "block": 70}.get(c.kind, 22)
            s.add_run(drill="", mode="challenge", key=c.id, ts=now - (30 - i * 4) * 86400, score=round(base * r.uniform(.8, 1.1 + i * .04)), seconds=60, hz=hz)
    import datetime as dt
    s.add_run(drill="", mode="daily", key=dt.date.today().isoformat(), ts=now - 600, score=r.randrange(200, 340), seconds=180, hz=hz)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("themes", nargs="*"); ap.add_argument("-d", action="append", default=[])
    ap.add_argument("--size", default="1240x820"); ap.add_argument("--pages", default=",".join(n for n, _ in PAGES)); ap.add_argument("--fresh", action="store_true")
    a = ap.parse_args()
    out = a.out
    os.makedirs(out, exist_ok=True)
    tmp = tempfile.mkdtemp()
    app = QApplication([])
    for i, (n, d) in enumerate((("apple", "box"), ("T", "tower"))):
        s = Store(f"{tmp}/{n}.db")
        s.set("device_name", d); s.set("player_name", n); s.set("friends_folder", tmp + "/share")
        history(s, i + 5, 8, hz=144.0)
        Friends(s).publish()
    s = Store(f"{tmp}/me.db")
    for k, v in (("device_name", "true-larp"), ("player_name", "mrtw"), ("friends_folder", tmp + "/share"), ("fullscreen", False), ("sound", False),
                 ("progress_what", ["total", "all"]), ("animations", False)):
        s.set(k, v)
    if not a.fresh:
        history(s)
    kit.install(app, load_theme(s).kit_style)
    for th in a.themes:
        name, _, v = th.partition(":")
        s.set("ui_theme", name); s.set("theme_variants", {name: int(v or 0)})
        load_theme(s); kit.apply_palette()
        w = Window(s)
        w.resize(*map(int, a.size.split("x")))
        w.show()
        QTest.qWait(120)
        tag = f"{out}/{name}{v}"
        for n in a.pages.split(","):
            if not n:
                continue
            w.open_page(n)
            if n == "Progress":
                w.page.friend.setCurrentIndex(1)
            QTest.qWait(500 if n == "Settings" else 60)
            if n == "Settings":
                w.page.verticalScrollBar().setValue(760)
                QTest.qWait(60)
            w.home.grab().save(f"{tag}-{n.lower()}.png")
        w.run(lambda: Practice(s, 90, only="ufov"))
        QTest.qWait(60)
        w.stage.grab().save(f"{tag}-card.png")
        w.stage._begin()
        for i in range(24):
            w.stage.drill.n += 1
            w.stage.drill.correct += i % 5 > 0
        w.stage.plan.after(w.stage.leg, {**w.stage.drill.result(), "next_level": 36}, 500.0)
        w.stage._finish()
        QTest.qWait(120)
        w.stage.grab().save(f"{tag}-summary.png")
        w.stage.leave()
        w.sit(REST["breathe"], 3)
        w.sitter._start()
        w.sitter.sat = 14.5
        QTest.qWait(60)
        w.sitter.grab().save(f"{tag}-sit.png")
        w.sitter.sat = 0
        w.sitter.leave()
        w.close()
    if a.themes and not a.d:
        return
    w = Window(s)
    w.show()
    QTest.qWait(100)
    show = {"ufov": "flash where", "mot": "mark", "nback": "stim", "span": "test recall", "switch": "ask", "stop": "arrow", "stroop": "ask", "dropped": "card ask",
            "interval": "ready", "pitch": "find", "rhythm": "tap", "colour": "show find", "t-update": "ask", "t-search": "ask", "t-rules": "rules"}
    only = a.d
    for d in DRILLS.values():
        if only and d.id not in only:
            continue
        s.set_level(d.id, 34)
        w.run(lambda: Practice(s, 90, only=d.id))
        QTest.qWait(80)
        if d.id == "ufov":
            w.grab().save(f"{out}/card.png")
        w.stage._begin()
        dr = w.stage.drill
        for ph in show.get(d.id, "ask").split():
            for _ in range(1500):
                QTest.qWait(8)
                if dr.phase == ph and dr.shown:
                    break
                if dr.phase == "arrow" and d.id == "ufov":
                    dr.press(0x01000014)
            w.grab().save(f"{out}/{d.id}-{ph}.png")
        if d.id in ("flaws", "logic", "assume"):
            dr.press(0x31 + (dr.item.answer + 1) % len(dr.item.options))
            QTest.qWait(60)
            w.grab().save(f"{out}/{d.id}-why.png")
        w.stage.leave()
    w.close()


if __name__ == "__main__":
    main()
