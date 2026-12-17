"""Sound.  ``saltus/mixer.py`` plays it, in a process of its own, through pw-play: Qt's audio classes were silent on
the owner's NixOS machine while pw-play (Jeeves, Afterglow) worked.  Patterns are rendered into one clip rather than
played click by click, so their timing doesn't depend on the app's.

``cue(name)`` is the one call the interface makes: tap, go, back, page, on, off, right, wrong, done, pr.  Each theme
has its own set in ``sounds/ui/<theme>`` (tools/make_ui_sounds.py)."""
from __future__ import annotations

import array
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

from PySide6.QtCore import QObject, QSocketNotifier, Signal

from . import skin as sk

RATE = 44100
LETTER_DIR = Path(__file__).resolve().parent.parent / "sounds"
CUES = ("tap", "go", "back", "page", "on", "off", "right", "wrong", "done", "pr")
DRILL_CUES = ("right", "wrong", "done", "pr")           # these have their own setting
_live: list = [None]


def cue(name: str) -> None:
    """Play one of the theme's sounds, if there's anything to play it."""
    if _live[0] is not None:
        _live[0].cue(name)


def silent() -> bool:
    """True when a running app can't make a sound."""
    return _live[0] is not None and not _live[0].audible


def tone(f, dur, amp=.3, decay=0.0, partials=(1.0, .3, .12)):
    n, out = int(dur * RATE), []
    tot = sum(partials)
    for i in range(n):
        t = i / RATE
        env = min(1, t / .008, (dur - t) / .02) * (math.exp(-t / decay) if decay else 1)
        out.append(amp * env / tot * sum(a * math.sin(2 * math.pi * f * (k + 1) * t) for k, a in enumerate(partials)))
    return out


def wood():
    """The rhythm drill's tap: the same in every theme, like everything inside a drill."""
    return tone(740, .15, .85, .04, (1.0, .45, .2))


class Sound(QObject):
    changed = Signal()                  # what ``status`` says

    def __init__(self, store, parent=None):
        super().__init__(parent)
        self.store = store
        self.dir = Path(tempfile.mkdtemp(prefix="saltus-"))
        self.status, self._n, self._buf, self._old = "starting", 0, b"", []
        self.proc = None
        self._awake = False
        self.refresh()
        _live[0] = self
        if os.environ.get("SALTUS_SOUND") != "off":
            self._launch()
        else:
            self.status = "off switched off by SALTUS_SOUND"

    def _launch(self) -> None:
        try:
            self.proc = subprocess.Popen([sys.executable, "-I", str(LETTER_DIR.parent / "mixer.py")], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        except OSError as e:
            self.status = f"off {e}"
            return
        os.set_blocking(self.proc.stdin.fileno(), False)
        os.set_blocking(self.proc.stdout.fileno(), False)
        self._hear = QSocketNotifier(self.proc.stdout.fileno(), QSocketNotifier.Read, self)
        self._hear.activated.connect(self._heard)
        for ch in LETTER_DIR.glob("*.wav"):
            self._send("load", str(ch))
        self.awake(True)

    def _heard(self, *_) -> None:
        got = self.proc.stdout.read() if self.proc else b""
        if not got:
            self._hear.setEnabled(False)
            self.status = "off the sound engine stopped"
        else:
            self._buf += got
            *lines, self._buf = self._buf.split(b"\n")
            if not lines:
                return
            self.status = lines[-1].decode(errors="replace")
        self.changed.emit()

    def _send(self, *c) -> None:
        if self.proc is not None:
            try:
                os.write(self.proc.stdin.fileno(), (json.dumps(c) + "\n").encode())
            except OSError:                 # gone, or so far behind that the sound would be late anyway
                pass

    # ---- state
    @property
    def audible(self) -> bool:
        """False when a drill has to show what it would have said."""
        return self.on and self.volume > 0 and not self.status.startswith("off")

    def describe(self) -> str:
        if self.status.startswith("on "):
            return f"Playing through {self.status[3:]}."
        return "Starting up…" if self.status == "starting" else f"Sound isn't working: {self.status[4:]}."

    def refresh(self) -> None:
        g = self.store.get
        self.on = bool(g("sound", True))
        self.feedback, self.ui = bool(g("sound_feedback", True)), bool(g("sound_ui", True))
        self.set = g("sound_set", "match")
        self.volume = g("volume", 70) / 100
        self.awake(self._awake)

    def awake(self, on: bool) -> None:
        """Keep the stream open while the app is in front, so nothing is late.  The sound card can sleep otherwise."""
        self._awake = on
        self._send("awake", bool(on and self.on))

    def close(self) -> None:
        if _live[0] is self:
            _live[0] = None
        if self.proc is not None:
            self._hear.setEnabled(False)
            p, self.proc = self.proc, None
            p.stdin.close()
            try:
                p.wait(1)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
            p.stdout.close()
        shutil.rmtree(self.dir, ignore_errors=True)

    # ---- playing
    def _play(self, path, gain=1.0, solo=False) -> None:
        """solo: the last solo sound stops first."""
        if self.on and self.volume > 0:
            self._send("play", str(path), round(self.volume * gain, 3), solo)

    def path(self, name: str) -> Path:
        base = LETTER_DIR / "ui"
        p = base / (sk.current().id if self.set == "match" else self.set) / f"{name}.wav"
        return p if p.exists() else base / "plain" / f"{name}.wav"

    def cue(self, name: str) -> None:
        if self.feedback if name in DRILL_CUES else self.ui:
            self._play(self.path(name))

    play = cue

    def letter(self, ch: str) -> None:
        self._play(LETTER_DIR / f"{ch}.wav")

    def _render(self, samples) -> Path:
        self._n += 1
        p = self.dir / f"clip{self._n}.wav"
        with wave.open(str(p), "wb") as w:
            w.setparams((1, 2, RATE, 0, "NONE", ""))
            w.writeframes(array.array("h", (int(max(-1, min(1, s)) * 32000) for s in samples)).tobytes())
        self._old.append(p)
        if len(self._old) > 8:
            self._old.pop(0).unlink(missing_ok=True)
        return p

    def tone(self, f: float, dur: float) -> None:
        self._play(self._render(tone(f, dur, .35)), solo=True)

    def beat(self) -> None:
        """One tap of your own in the rhythm drill."""
        if not hasattr(self, "_wood"):
            self._wood = self.dir / "wood.wav"
            self._render(wood()).rename(self._wood)
        self._play(self._wood)

    def ready_clicks(self, times) -> None:
        """Render a rhythm ahead of time, so ``play_clicks`` can begin on the dot."""
        c = wood()
        out = [0.0] * int((max(times) + .3) * RATE)
        for t in times:
            for j, v in enumerate(c):
                out[int(t * RATE) + j] += v
        self._beat = self._render(out)
        self._send("load", str(self._beat))

    def play_clicks(self) -> None:
        self._play(self._beat)

    # ---- Rest
    def rest(self, name: str) -> None:
        """A bell or chime.  Not tied to the right / wrong sounds setting."""
        self._play(LETTER_DIR / "rest" / f"{name}.wav")

    def loop(self, name: str, level: float = 1.0) -> None:
        """Background sound for a sitting; '' or 'none' stops it."""
        path = LETTER_DIR / "rest" / f"{name}.wav"
        if not self.on or name in ("", "none") or not path.exists():
            return self.unloop()
        self._bed = None
        self._send("bed", str(path), 0)
        self.loop_level(level)

    def loop_level(self, level: float) -> None:
        g = round(self.volume * .7 * max(0.0, min(1.0, level)), 2)
        if g != getattr(self, "_bed", None):
            self._bed = g
            self._send("level", g)

    def unloop(self) -> None:
        self._send("unbed")
