"""The sound engine for real, with stand-in players that keep what they're fed."""
import array
import json
import os
import stat
import subprocess
import sys
import time
import wave
from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

import saltus.mixer as mx
from saltus import qt_ui_kit as kit
from saltus.gui import skin as sk
from saltus.gui.app import PAGES, Window, load_theme
from saltus.gui.sounds import CUES, LETTER_DIR, Sound
from saltus.gui.stage import Practice
from saltus.store import Store

SLOW = """#!{py}
import os, sys, time
out = open("{out}", "ab", buffering=0)
while True:                                   # takes sound in real time, as a sound card does
    b = os.read(0, 1024)
    if not b: break
    out.write(b); time.sleep(len(b) / 176400)
"""


def player(folder, name, text):
    folder.mkdir(exist_ok=True)
    p = folder / name
    p.write_text(text)
    p.chmod(p.stat().st_mode | stat.S_IEXEC)


def engine(path):
    return subprocess.Popen([sys.executable, "-I", mx.__file__], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env={"PATH": str(path)})


def send(p, *c):
    p.stdin.write(json.dumps(c) + "\n")
    p.stdin.flush()


def test_plays_through_pw_play(tmp_path):
    player(tmp_path / "bin", "pw-play", SLOW.format(py=sys.executable, out=tmp_path / "heard"))
    p = engine(tmp_path / "bin")
    send(p, "awake", True)
    assert p.stdout.readline() == "on pw-play\n"
    for _ in range(2):
        send(p, "play", str(LETTER_DIR / "K.wav"), .5)
        time.sleep(.7)
    p.stdin.close()
    assert p.wait(3) == 0
    x = array.array("h", (tmp_path / "heard").read_bytes())
    left = list(x[::2])
    k = mx.read(str(LETTER_DIR / "K.wav"))
    top = max(range(len(k)), key=lambda i: abs(k[i]))
    assert x[::2] == x[1::2] and max(map(abs, left)) == int(abs(k[top]) * .5)
    at = [i for i, v in enumerate(left) if v == int(k[top] * .5)]
    assert len(at) >= 2 and left[at[0] - 400:at[0] + 400] == [int(v * .5) for v in k[top - 400:top + 400]]       # unbroken


def test_moves_on_when_a_player_fails(tmp_path):
    player(tmp_path / "bin", "pw-play", "#!/bin/sh\necho 'no such option' >&2\nexit 1\n")
    player(tmp_path / "bin", "paplay", SLOW.format(py=sys.executable, out=tmp_path / "heard"))
    p = engine(tmp_path / "bin")
    send(p, "awake", True)
    assert p.stdout.readline() == "on paplay\n"
    p.stdin.close()
    assert p.wait(3) == 0


@pytest.mark.parametrize("text, says", [(None, "no audio player"), ("#!/bin/sh\necho 'cannot connect' >&2\nexit 1\n", "cannot connect"), ("#!/bin/sh\nsleep 30\n", "isn't playing")])
def test_says_why_when_nothing_works(tmp_path, text, says):
    (tmp_path / "bin").mkdir()
    if text:
        os.symlink("/bin/sleep", tmp_path / "bin" / "sleep")
        player(tmp_path / "bin", "pw-play", text)
    p = engine(tmp_path / "bin")
    send(p, "awake", True)
    line = p.stdout.readline()
    assert line.startswith("off ") and says in line
    p.stdin.close()
    p.wait(4)


def test_a_new_note_replaces_the_last():
    m = mx.Mixer(lambda s: None)
    a, b = array.array("h", [1000] * 5000), array.array("h", [300] * 5000)
    now = time.monotonic()
    m._do(("play", a, 1.0, now, True))
    m._do(("play", a, 1.0, now, False))
    m.block()
    m._do(("play", b, 1.0, now, True))
    x = array.array("h", m.block() + m.block())
    assert x[0] > 2000 and x[-1] == 1300                      # faded, and the ordinary sound carries on


def test_beds_loop_and_fade():
    m = mx.Mixer(lambda s: None)
    m._do(("bed", array.array("h", [1000] * 700), 0.0, 0))
    m._do(("level", .5))
    got = b"".join(m.block() for _ in range(60))
    x = array.array("h", got)
    assert 0 <= x[0] < 20 and x[-1] in (499, 500) and max(abs(a - b) for a, b in zip(x[::2], x[2::2])) < 3       # no click at the seam
    m._do(("unbed",))
    for _ in range(60):
        m.block()
    assert m.bed is None


def test_every_theme_has_every_sound():
    QApplication.instance() or QApplication([])
    for t in sk.all_skins():
        for c in CUES:
            x = mx.read(str(LETTER_DIR / "ui" / t / f"{c}.wav"))
            assert 500 < max(map(abs, x)) < 30000 and len(x) < 2.6 * mx.RATE, (t, c)


class Ear(Sound):
    """Writes down what would have been sent."""
    def _launch(self): ...
    def _send(self, *c):
        if c[0] == "play":
            self.__dict__.setdefault("sent", []).append(Path(c[1]).name[:-4] if "ui" not in c[1] else "/".join(Path(c[1]).parts[-2:])[:-4])


@pytest.fixture
def win(tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication([])
    import saltus.gui.app as appmod
    monkeypatch.setattr(appmod, "Sound", Ear)
    s = Store(str(tmp_path / "a.db"))
    s.set("animations", False); s.set("fullscreen", False)
    kit.install(app, load_theme(s).kit_style)
    w = Window(s)
    w.sound.status = "on test"
    w.show()
    QTest.qWait(30)
    w.sound.sent = []
    yield w
    w.close()


def test_the_interface_makes_the_right_noises(win):
    ear = win.sound.sent
    win.home.choose("page:1")
    assert ear == ["golgi/page"]
    win.open_page("Settings")
    ear.clear()
    box = next(b for b in win.page.findChildren(kit.CustomCheckBox) if b.text() == "Explain mistakes")
    box.click(); box.click()
    assert ear == ["golgi/off", "golgi/on"]
    ear.clear()
    win.set_theme("dojo")
    QTest.qWait(60)
    assert ear == ["dojo/go"]
    win.store.set("sound_set", "iron"); win.sound.refresh(); win.sound.cue("tap")
    win.store.set("sound_ui", False); win.sound.refresh(); win.sound.cue("tap"); win.sound.cue("right")
    assert ear[1:] == ["iron/tap", "iron/right"]
    win.store.set("sound", False); win.sound.refresh(); win.sound.cue("right")
    assert len(ear) == 3


def test_drills_sound_right_wrong_and_spoken(win):
    st, ear = win.stage, win.sound.sent
    win.run(lambda: Practice(win.store, 90, only="switch"))
    QTest.qWait(230)
    QTest.keyClick(st, Qt.Key_Space)
    d = st.drill
    for want in (True, False):
        while d.phase != "ask":
            QTest.qWait(5)
        ear.clear()
        QTest.keyClick(st, Qt.Key_Right if d.card[d.rule] == want else Qt.Key_Left)
        assert ear == ["golgi/right" if want else "golgi/wrong"]
    st.leave()
    win.run(lambda: Practice(win.store, 90, only="nback"))
    QTest.qWait(230)
    QTest.keyClick(st, Qt.Key_Space)
    ear.clear()
    QTest.qWait(2300)
    assert len(ear) == 1 and ear[0] in "CHKLQRST"


def test_letters_show_when_they_cant_be_heard(win, monkeypatch):
    import saltus.drills.memory as memory
    said = []
    real = memory.label
    monkeypatch.setattr(memory, "label", lambda p, r, s, *a, **k: (said.append(s), real(p, r, s, *a, **k)))
    st = win.stage
    for status, show, seen in (("on test", False, False), ("off broken", False, True), ("on test", True, True)):
        win.sound.status = status
        win.store.set("nback_letters", show)
        win.run(lambda: Practice(win.store, 90, only="nback"))
        QTest.qWait(230)
        QTest.keyClick(st, Qt.Key_Space)
        said.clear()
        end = time.time() + 4
        while not (st.drill.phase == "stim" and st.drill.since > .1) and time.time() < end:
            QTest.qWait(10)
        assert any(len(s) == 1 for s in said) == seen, (status, show)
        st.leave()
