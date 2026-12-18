from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt

from .. import qt_ui_kit as kit
from .base import Drill, T, blend, dim, draw_shape, good_fill, label, mark, panel, pill
from .base import lit as lit_

LETTERS = "CHKLQRST"


class NBack(Drill):
    rev = 2
    id, name, group = "nback", "Dual n-back", "Memory"
    blurb = "Hold two moving streams in mind and keep updating them."
    how = ["A square lights up and a letter is spoken, again and again.",
           "Press A when the square is in the same place as n steps ago.",
           "Press L when the letter is the same as n steps ago. Sometimes it's both."]
    keys = "A = same place    L = same letter"
    unit, blocks, climbable, sprintable, start_level, needs_sound = "back", True, False, False, 6, True
    par = 1
    own_sounds = True
    cue_at = .742
    VERDICT = .6                    # how long each result stays before the next square

    @classmethod
    def value(cls, level):
        return min(12.0, 1 + level / 12)

    @classmethod
    def fmt(cls, v):
        return f"{v:.1f}-back"

    def __init__(self, ctx):
        super().__init__(ctx)
        self.totals = [0, 0, 0]             # hits, misses, false alarms

    def new_trial(self, rng, level):
        self.back = int(min(12, 1 + level // 12))
        self.window = 2.5 - 0.7 * (level % 12) / 12
        n = 20 + self.back
        self.seq = [[], []]
        for s, size in ((0, 9), (1, 8)):
            hits = set(rng.sample(range(self.back, n), 6))
            for i in range(n):
                if i in hits:
                    self.seq[s].append(self.seq[s][i - self.back])
                else:
                    no = self.seq[s][i - self.back] if i >= self.back else None
                    self.seq[s].append(rng.choice([x for x in range(size) if x != no]))
        self.i, self.said, self.marks = -1, [False, False], ["", ""]
        self.block = [0, 0, 0]
        self.go("ready")

    def is_match(self, s):
        return self.i >= self.back and self.seq[s][self.i] == self.seq[s][self.i - self.back]

    def _score_step(self):
        for s in (0, 1):
            m, said = self.is_match(s), self.said[s]
            self.marks[s] = ("hit" if said else "miss") if m else "extra" if said else ""
            if m or said:
                self.block[0 if m and said else 1 if m else 2] += 1
        wrong = "miss" in self.marks or "extra" in self.marks
        if wrong or "hit" in self.marks:
            self.show(not wrong)
        if "miss" in self.marks and self.ctx.sound:
            self.ctx.sound.play("wrong")

    def step(self):
        if self.phase == "ready" and self.since >= 2.0 or self.phase == "verdict" and self.since >= self.VERDICT:
            self.i += 1
            if self.i >= len(self.seq[0]):
                return self._end_block()
            self.said, self.marks = [False, False], ["", ""]
            self.go("stim")
            if self.ctx.sound:
                self.ctx.sound.letter(LETTERS[self.seq[1][self.i]])
        elif self.phase == "stim" and self.since >= self.window:
            self._score_step()
            self.go("verdict")

    def _end_block(self):
        h, m, f = self.block
        acc = h / max(1, h + m + f)
        for i in range(3):
            self.totals[i] += self.block[i]
        self.stair.history.append(self.level)
        if self.ctx.adaptive:
            self.stair.level = max(0.0, self.level + max(-6.0, min(6.0, (acc - .65) * 30)))
        self.n += 1
        self.correct += acc >= .65
        self.ok, self.note, self._hold = acc >= .65, "", 3.0
        self.summary = f"{acc:.0%}"
        self.tally = f"{h} caught, {m} missed, {f} pressed by mistake"
        then = int(min(12, 1 + self.level // 12))
        self.say = "Block done" if not self.ctx.adaptive or self.n and self.elapsed + 38 > self.ctx.seconds else \
            f"Next block: {then}-back" + (", harder" if then > self.back else ", easier" if then < self.back else "")
        self.go("feedback")
        if self.ctx.sound:
            self.ctx.sound.play("right" if self.ok else "wrong")

    def _next(self):
        # blocks don't stop half-way: only start another if most of it fits
        if self.n and self.elapsed + 35 > self.ctx.seconds:
            self.done = True
            return
        super()._next()

    def _say(self, s):
        if not self.said[s] and self.ctx.sound:
            self.ctx.sound.play("right" if self.is_match(s) else "wrong")
        self.said[s] = True

    def key(self, k, text):
        if self.phase == "stim" and k in (Qt.Key_A, Qt.Key_L, Qt.Key_Left, Qt.Key_Right):
            self._say(0 if k in (Qt.Key_A, Qt.Key_Left) else 1)

    def click(self, x, y):
        if self.phase == "stim" and y > self.size[1] * .78:
            self._say(0 if x < self.size[0] / 2 else 1)

    def cue(self):
        far = "the last one" if self.back == 1 else f"{self.back} ago"
        if self.phase == "ready":
            return False, "Get ready", 1 - self.since / 2
        if self.i < self.back:
            return False, "Just remember this one", None
        if self.phase == "stim":
            return True, f"Same as {far}?", 1 - self.since / self.window
        return False, "", None

    def draw_cue(self, p, w, h):
        if self.phase == "feedback":                    # news about the next block, not a verdict
            return pill(p, w, h * self.cue_at, min(w, h) / 1000, self.say, lit_())
        m = [x for x in self.marks if x] if self.phase == "verdict" else []
        super().draw_cue(p, w, h)
        if self.phase == "verdict" and self.i >= self.back:
            wrong = "miss" in m or "extra" in m
            t = "You missed a match" if "miss" in m else "That wasn't a match" if wrong else "Right" if m else "Right, no match"
            pill(p, w, h * self.cue_at, min(w, h) / 1000, t, T().danger() if wrong else good_fill() if m else None)

    def draw(self, p, w, h):
        u = min(w, h) / 1000
        s = 180 * u
        ox, oy = w / 2 - 1.5 * s, h * .45 - 1.5 * s
        on = self.phase == "stim" and self.since < .55
        for i in range(9):
            r = QRectF(ox + i % 3 * s + 6 * u, oy + i // 3 * s + 6 * u, s - 12 * u, s - 12 * u)
            lit = on and self.seq[0][self.i] == i
            # eases in and out, so the eye isn't hit by a flash
            k = max(0.0, min(1.0, self.since / .07, (.55 - self.since) / .12)) if lit else 0
            panel(p, r, blend(T().surface(), lit_(), k), T().border())
            if lit and (self.ctx.extra.get("letters") or not (self.ctx.sound and self.ctx.sound.audible)):     # no sound: read it instead
                label(p, r, LETTERS[self.seq[1][self.i]], 90 * u, True, T().window())
        label(p, QRectF(0, oy - 80 * u, w, 60 * u), f"{self.back}-back", 38 * u, True)
        if self.phase in ("stim", "verdict"):
            label(p, QRectF(0, oy - 110 * u, w, 34 * u), f"{self.i + 1} of {len(self.seq[0])}", 21 * u, color=dim(.6))
        for s_, (t, x) in enumerate((("A   same place", w / 2 - 290 * u), ("L   same letter", w / 2 + 20 * u))):
            r = QRectF(x, h * .83, 270 * u, 78 * u)
            on = self.phase == "stim" and self.i >= self.back
            m = self.marks[s_] if self.phase == "verdict" else ""
            if self.phase == "stim" and self.said[s_]:          # say so the moment it's pressed
                m = "hit" if self.is_match(s_) else "extra"
            fill = {"hit": good_fill(), "extra": T().danger(), "miss": T().window()}.get(m) or (T().accent() if on else T().window())
            panel(p, r, fill, T().danger() if m == "miss" else T().outline() if on else T().border(), width=3 if m == "miss" else 1.5)
            t = {"hit": "Right", "extra": "Not a match", "miss": f"Missed: {t[4:]}"}.get(m, t)
            label(p, r, t, 25 * u, bool(m), T().danger() if m == "miss" else kit.contrast_text(fill) if m else None if on else dim(.45), fit=True)
        if self.phase == "feedback":
            panel(p, QRectF(w / 2 - 330 * u, h * .45 - 140 * u, 660 * u, 280 * u), T().window(), T().outline())
            label(p, QRectF(0, h * .45 - 125 * u, w, 110 * u), self.summary, 76 * u, True)
            label(p, QRectF(0, h * .45 - 18 * u, w, 44 * u), "of matches caught cleanly", 22 * u, color=dim())
            label(p, QRectF(0, h * .45 + 52 * u, w, 50 * u), self.tally, 27 * u)

    def draw_feedback(self, p, w, h): ...

    def result(self):
        r = super().result()
        h, m, f = self.totals
        r["acc"] = h / max(1, h + m + f)
        r["net"] = r["acc"]
        r["detail"].update(hits=h, missed=m, false_alarms=f, acc=round(r["acc"], 3))
        return r


class ComplexSpan(Drill):
    id, name, group = "span", "Complex span", "Memory"
    blurb = "Remember a list while something else keeps interrupting."
    how = ["Remember each letter, in order.", "Between letters, say if the pattern is a mirror image left to right.",
           "Then enter the letters in the order they came."]
    keys = "→ mirror   ← not a mirror   then type the letters"
    unit, choices, par, start_level = "letters", 50, 4, 8
    sprintable = False
    cues = {"letter": (False, "Remember this letter"), "test": (True, "Your turn"), "recall": (True, "Your turn: the letters")}
    POOL = "BFHJKLMPQRSX"

    @classmethod
    def value(cls, level):
        return 2 + level / 10

    @classmethod
    def fmt(cls, v):
        return f"{v:.1f} letters"

    def new_trial(self, rng, level):
        self.k = int(min(12, 2 + level // 10))
        self.word = rng.sample(self.POOL, self.k)
        self.tests = []
        for _ in range(self.k):
            half = [[rng.random() < .5 for _ in range(3)] for _ in range(6)]
            sym = rng.random() < .5
            grid = [r + r[::-1] for r in half]
            if not sym:
                for y in rng.sample(range(6), 2):
                    x = rng.randrange(3)
                    grid[y][x] = not grid[y][x]
            self.tests.append((grid, sym))
        self.i, self.right, self.typed, self.late = 0, 0, [], 5.0 - min(2.8, level / 30)
        self.go("letter")

    def step(self):
        if self.phase == "letter" and self.since >= 1.0:
            self.go("test")
        elif self.phase == "test" and self.since >= self.late:
            self._judge(None)
        elif self.phase == "verdict" and self.since >= .5:
            self.i += 1
            self.go("letter" if self.i < self.k else "recall")
            if self.phase == "recall" and self.ctx.sound:
                self.ctx.sound.play("on")

    def _judge(self, sym):
        self.was = sym is not None and sym == self.tests[self.i][1]
        self.right += self.was
        self.told = "Right" if self.was else "Too slow" if sym is None else "Wrong"
        self.show(self.was)
        self.go("verdict")
        if self.ctx.sound:
            self.ctx.sound.play("right" if self.was else "wrong")

    def cue(self):
        c = super().cue()
        return c and (c[0], c[1], 1 - self.since / self.late if self.phase == "test" else None)

    def draw_cue(self, p, w, h):
        super().draw_cue(p, w, h)
        if self.phase == "verdict":
            pill(p, w, h * self.cue_at, min(w, h) / 1000, self.told, good_fill() if self.was else T().danger())

    def key(self, k, text):
        if self.phase == "test" and k in (Qt.Key_Left, Qt.Key_Right) and self.since > .15:
            self._judge(k == Qt.Key_Right)
        elif self.phase == "recall":
            if k == Qt.Key_Backspace:
                self.typed = self.typed[:-1]
            elif text.upper() in self.POOL and text:
                self._type(text.upper())

    def _type(self, ch):
        if ch in self.typed:
            return
        self.typed.append(ch)
        if len(self.typed) == self.k:
            fair = self.right >= self.k * .6
            good = self.typed == self.word
            self.detail["patterns_right"] = self.detail.get("patterns_right", 0) + self.right
            self.detail["patterns"] = self.detail.get("patterns", 0) + self.k
            self.answer(good and fair, "" if good == (good and fair) else
                        "The letters were right, but too many of the patterns were wrong for it to count.", hold=1.2)

    def _keys(self):
        w, h = self.size
        u = min(w, h) / 1000
        return [(c, QRectF(w / 2 - 250 * u + i % 4 * 128 * u, h * .46 + i // 4 * 112 * u, 116 * u, 100 * u)) for i, c in enumerate(self.POOL)]

    def click(self, x, y):
        if self.phase == "test":
            if self.since > .15:
                self._judge(x > self.size[0] / 2)
        elif self.phase == "recall":
            for c, r in self._keys():
                if r.contains(QPointF(x, y)):
                    self._type(c)

    def draw(self, p, w, h):
        u = min(w, h) / 1000
        if self.phase == "letter":
            label(p, QRectF(0, h * .3, w, h * .4), self.word[self.i], 220 * u, True)
            label(p, QRectF(0, h * .16, w, 40 * u), f"Letter {self.i + 1} of {self.k}", 24 * u, color=dim(.7))
        elif self.phase in ("test", "verdict"):
            g, _ = self.tests[self.i]
            s = 62 * u
            for y in range(6):
                for x in range(6):
                    r = QRectF(w / 2 + (x - 3) * s + 2, h * .42 + (y - 3) * s + 2, s - 4, s - 4)
                    p.fillRect(r, lit_() if g[y][x] else T().surface())
            label(p, QRectF(0, h * .68, w, 50 * u), "Mirror image?", 28 * u)
            label(p, QRectF(0, h * .74, w, 50 * u), "←  no          yes  →", 26 * u, color=dim())
        else:
            bx = 92 * u
            for i in range(self.k):
                r = QRectF(w / 2 + (i - self.k / 2) * bx + 4, h * .28, bx - 8, bx)
                done = self.phase == "feedback"
                got = self.typed[i] if i < len(self.typed) else ""
                bad = done and got != self.word[i]
                panel(p, r, T().surface(), T().danger() if bad else T().border(), width=2.5 if bad else 1.2)
                label(p, r, got, 44 * u, True)
                if bad:
                    label(p, r.translated(0, -bx * .85), self.word[i], 34 * u)
            if self.phase == "recall":
                label(p, QRectF(0, h * .18, w, 50 * u), "Type them in order", 26 * u, color=dim(.8))
                for c, r in self._keys():
                    used = c in self.typed
                    panel(p, r, T().base() if used else T().secondary() if r.contains(self.mouse) else T().accent(), T().border())
                    label(p, r, c, 36 * u, color=dim(.25) if used else None)


__all__ = ["NBack", "ComplexSpan", "LETTERS", "draw_shape", "mark"]
