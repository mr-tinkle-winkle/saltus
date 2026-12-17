"""Sound.  Everything except the spoken letters is synthesised.  Patterns are rendered into one
clip rather than played click by click, so their timing doesn't depend on the app's."""
from __future__ import annotations

import array
import math
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

from PySide6.QtCore import QObject, QUrl

RATE = 44100
TAIL = .12        # Qt can hold back the last few ms of a clip until the next one starts: make them silence
LETTER_DIR = Path(__file__).resolve().parent.parent / "sounds"


def tone(f, dur, amp=.3, decay=0.0, partials=(1.0, .3, .12)):
    n, out = int(dur * RATE), []
    tot = sum(partials)
    for i in range(n):
        t = i / RATE
        env = min(1, t / .008, (dur - t) / .02) * (math.exp(-t / decay) if decay else 1)
        out.append(amp * env / tot * sum(a * math.sin(2 * math.pi * f * (k + 1) * t) for k, a in enumerate(partials)))
    return out


def _seq(notes, step, dur, amp, decay):
    out = [0.0] * int((step * len(notes) + dur) * RATE)
    for i, f in enumerate(notes):
        for j, v in enumerate(tone(f, dur, amp, decay)):
            out[int(i * step * RATE) + j] += v
    return out


CLICK = lambda: tone(740, .15, .85, .04, (1.0, .45, .2))        # noqa: E731  a wood block: long and loud enough for any speaker
FX = {"right": lambda: tone(880, .1, .13, .03), "wrong": lambda: tone(196, .16, .2, .06), "tap": CLICK,
      "done": lambda: _seq([659, 988], .09, .5, .14, .14), "pr": lambda: _seq([659, 831, 988, 1319], .09, .7, .14, .18)}


class Sound(QObject):
    def __init__(self, store, parent=None):
        super().__init__(parent)
        self.store = store
        self.dir = Path(tempfile.mkdtemp(prefix="saltus-"))
        self._fx: dict = {}
        self._n = 0
        self.refresh()
        try:
            from PySide6.QtMultimedia import QSoundEffect
            self._cls = QSoundEffect
        except ImportError:
            self._cls = None
        self._cli = shutil.which("pw-play") or shutil.which("paplay")

    def refresh(self) -> None:
        self.on = bool(self.store.get("sound", True))
        self.feedback = bool(self.store.get("sound_feedback", True))
        self.volume = self.store.get("volume", 70) / 100

    def close(self) -> None:
        self.unloop()
        for e in self._fx.values():
            e.stop()
        self._fx.clear()
        shutil.rmtree(self.dir, ignore_errors=True)

    def _write(self, name, samples) -> Path:
        p = self.dir / f"{name}.wav"
        with wave.open(str(p), "wb") as w:
            w.setparams((1, 2, RATE, 0, "NONE", ""))
            w.writeframes(array.array("h", (int(max(-1, min(1, s)) * 32000) for s in samples)).tobytes())
            w.writeframes(bytes(2 * int(RATE * TAIL)))
        return p

    def _start(self, key, path) -> None:
        if not self.on or self.volume <= 0:
            return
        if self._cls is None:
            return self._outside(path)
        e = self._fx.get(key)
        if e is None:
            e = self._cls(self)
            e.setSource(QUrl.fromLocalFile(str(path)))
            self._fx[key] = e
        self._go(e, path)

    def _go(self, e, path) -> None:
        """Play once the clip has loaded, and by another route if Qt can't play it at all."""
        st = self._cls.Status
        e.setVolume(self.volume)
        if e.status() == st.Ready:
            e.play()
        elif e.status() == st.Error:
            self._outside(path)
        else:
            def loaded():
                if e.status() in (st.Ready, st.Error):
                    e.statusChanged.disconnect(loaded)
                    self._go(e, path)
            e.statusChanged.connect(loaded)

    def _outside(self, path) -> None:
        if self._cli:
            subprocess.Popen([self._cli, str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def preload(self) -> None:
        """Load the clips that must start instantly."""
        if self._cls is None:
            return
        for k, p in [(f"L{p.stem}", p) for p in LETTER_DIR.glob("*.wav")] + [(n, self._path(n)) for n in FX]:
            if k not in self._fx:
                e = self._cls(self)
                e.setSource(QUrl.fromLocalFile(str(p)))
                self._fx[k] = e

    def _path(self, name) -> Path:
        p = self.dir / f"{name}.wav"
        return p if p.exists() else self._write(name, FX[name]())

    def play(self, name: str) -> None:
        if self.feedback or name == "tap":
            self._start(name, self._path(name))

    def letter(self, ch: str) -> None:
        self._start("L" + ch, LETTER_DIR / f"{ch}.wav")

    # ---- Rest
    def rest(self, name: str) -> None:
        """A bell or chime.  Not tied to the right / wrong sounds setting."""
        self._start("rest-" + name, LETTER_DIR / "rest" / f"{name}.wav")

    def loop(self, name: str, level: float = 1.0) -> None:
        """Background sound for a sitting; '' or 'none' stops it."""
        self.unloop()
        path = LETTER_DIR / "rest" / f"{name}.wav"
        if not self.on or self._cls is None or name in ("", "none") or not path.exists():
            return
        self._bed = self._cls(self)
        self._bed.setSource(QUrl.fromLocalFile(str(path)))
        self._bed.setLoopCount(self._cls.Loop.Infinite.value)
        self.loop_level(level)
        self._bed.play()

    def loop_level(self, level: float) -> None:
        if getattr(self, "_bed", None) is not None:
            self._bed.setVolume(self.volume * .7 * max(0.0, min(1.0, level)))

    def unloop(self) -> None:
        if getattr(self, "_bed", None) is not None:
            self._bed.stop()
            self._bed.deleteLater()
            self._bed = None

    def _once(self, samples) -> None:
        self._n = (self._n + 1) % 6                      # a small ring of one-off clips
        key = f"once{self._n}"
        old = self._fx.pop(key, None)
        if old is not None:
            old.stop()
            old.deleteLater()
        (self.dir / f"{key}.wav").unlink(missing_ok=True)
        self._start(key, self._write(key, samples))

    def tone(self, f: float, dur: float) -> None:
        self._once(tone(f, dur, .35))

    def ready_clicks(self, times) -> None:
        """Render a rhythm and start loading it, so ``play_clicks`` can begin on the dot."""
        c = CLICK()
        out = [0.0] * int((max(times) + .3) * RATE)
        for t in times:
            for j, v in enumerate(c):
                out[int(t * RATE) + j] += v
        self._n = (self._n + 1) % 6
        key = f"beat{self._n}"
        old = self._fx.pop(key, None)
        if old is not None:
            old.stop()
            old.deleteLater()
        (self.dir / f"{key}.wav").unlink(missing_ok=True)
        self._beat = (key, self._write(key, out))
        if self._cls is not None:
            e = self._fx[key] = self._cls(self)
            e.setSource(QUrl.fromLocalFile(str(self._beat[1])))

    def play_clicks(self) -> None:
        self._start(*self._beat)
