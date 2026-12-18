from __future__ import annotations

from PySide6.QtCore import QRectF, Qt

from ..argue.bank import Bank
from .base import Drill, Options, T, dim, label, panel

VOWELS, CONS = "AEIOU", "BCDFGHJKLMNPRSTVWXZ"


class Order:
    """Facts of the form a > b and a = b.  Answers True / False / None (can't tell)."""

    def __init__(self):
        self.gt: set = set()
        self.eq: dict = {}

    def root(self, a):
        while self.eq.get(a, a) != a:
            a = self.eq[a]
        return a

    def add(self, a, rel, b):
        if rel == "=":
            self.eq[self.root(a)] = self.root(b)
        else:
            self.gt.add((a, b) if rel == ">" else (b, a))

    def above(self, a, b) -> bool:
        a, b = self.root(a), self.root(b)
        edges = [(self.root(x), self.root(y)) for x, y in self.gt]
        seen, todo = set(), [a]
        while todo:
            x = todo.pop()
            for s, t in edges:
                if s == x and t not in seen:
                    if t == b:
                        return True
                    seen.add(t)
                    todo.append(t)
        return False

    def ask(self, a, b) -> "bool | None":
        """Is a > b?"""
        if self.above(a, b):
            return True
        if self.root(a) == self.root(b) or self.above(b, a):
            return False
        return None


# family: (a > b, a < b, a = b)
ORDERED = {
    "size": ("{a} is more than {b}", "{a} is less than {b}", "{a} is equal to {b}", "Is {a} more than {b}?", "Is {a} less than {b}?"),
    "time": ("{a} is after {b}", "{a} is before {b}", "{a} is at the same time as {b}", "Is {a} after {b}?", "Is {a} before {b}?"),
    "rank": ("{a} outranks {b}", "{a} is outranked by {b}", "{a} has the same rank as {b}", "Does {a} outrank {b}?", "Is {a} outranked by {b}?"),
    "inside": ("{a} contains {b}", "{a} is inside {b}", "{a} is another name for {b}", "Does {a} contain {b}?", "Is {a} inside {b}?"),
}


def relational(rng, n: int, mix: float = 0.2, spread: bool = False):
    """n facts about made-up words, a question, and its answer ("Yes" / "No" / "Can't tell")."""
    names: list = []
    while len(names) < n + 1:
        w = rng.choice(CONS) + rng.choice(VOWELS) + rng.choice(CONS)
        if w not in names:
            names.append(w)
    fam = rng.choice(["opposite", "compass"] + list(ORDERED))
    facts, left = [], names[:1]

    def anchor(i):                      # usually a chain; sometimes a branch, which is harder to hold
        return names[i - 1] if not spread or rng.random() < .75 else rng.choice(names[:i])
    if fam == "opposite":
        side = {names[0]: 0}
        for i in range(1, n + 1):
            a, b = anchor(i), names[i]
            opp = rng.random() < .5
            side[b] = side[a] ^ opp
            x, y = (a, b) if rng.random() < .5 else (b, a)
            facts.append(f"{x} is the {'opposite of' if opp else 'same as'} {y}")
        a, b = (names[0], names[-1]) if rng.random() < .5 else (names[-1], names[0])
        opp = rng.random() < .5
        q, ans = f"Is {a} the {'opposite of' if opp else 'same as'} {b}?", (side[a] != side[b]) == opp
    elif fam == "compass":
        ns, ew = Order(), Order()
        dirs = {"north": (">", "="), "south": ("<", "="), "east": ("=", ">"), "west": ("=", "<"),
                "north-east": (">", ">"), "north-west": (">", "<"), "south-east": ("<", ">"), "south-west": ("<", "<")}
        # lean one way, or the question is nearly always undecidable
        lean = rng.choice([("north", "east", "north-east"), ("north", "west", "north-west"), ("south", "east", "south-east"), ("south", "west", "south-west")])
        for i in range(1, n + 1):
            a, b = anchor(i), names[i]
            d = rng.choice(lean if rng.random() < .85 else list(dirs))
            ns.add(a, dirs[d][0], b)
            ew.add(a, dirs[d][1], b)
            if rng.random() < .4:
                flip = {"north": "south", "south": "north", "east": "west", "west": "east"}
                facts.append(f"{b} is directly {'-'.join(flip[x] for x in d.split('-'))} of {a}")
            else:
                facts.append(f"{a} is directly {d} of {b}")
        a, b = names[0], names[-1]
        d = rng.choice(("north", "south", "east", "west"))
        o = ns if d in ("north", "south") else ew
        ans = o.ask(a, b) if d in ("north", "east") else o.ask(b, a)
        q = f"Is {a} at all {d} of {b}?"
    else:
        o, words = Order(), ORDERED[fam]
        way = rng.choice("<>")
        for i in range(1, n + 1):
            a, b = anchor(i), names[i]
            rel = "=" if rng.random() < mix else way if rng.random() < .85 else "<>".replace(way, "")
            o.add(a, rel, b)
            if rel == "=":
                facts.append(words[2].format(a=a, b=b))
            elif rng.random() < .5:
                facts.append(words[0 if rel == ">" else 1].format(a=a, b=b))
            else:
                facts.append(words[1 if rel == ">" else 0].format(a=b, b=a))
        a, b = (names[0], names[-1]) if rng.random() < .5 else (names[-1], names[0])
        up = rng.random() < .5
        q, ans = words[3 if up else 4].format(a=a, b=b), o.ask(a, b) if up else o.ask(b, a)
    if spread:
        rng.shuffle(facts)
    return facts, q, {True: "Yes", False: "No", None: "Can't tell"}[ans], fam


# nobody reads a question this fast: it's a second click left over from the last one
TOO_SOON = .5


class Relational(Drill):
    id, name, group = "relational", "Relational reasoning", "Reasoning"
    blurb = "Work out how things relate from a web of made-up words."
    how = ["Read the facts. The words mean nothing on purpose.", "Decide if the question follows: yes, no, or can't tell.",
           "“Can't tell” is right when the facts leave it open."]
    keys = "1 yes   2 no   3 can't tell"
    unit, choices, par, start_level = "facts", 3, 7, 6

    @classmethod
    def value(cls, level):
        return 2 + level / 12

    @classmethod
    def fmt(cls, v):
        return f"{v:.1f} facts"

    def new_trial(self, rng, level):
        n = int(min(12, 2 + level // 12))
        want = rng.choice(("Yes", "No", "Can't tell") if level >= 12 else ("Yes", "No"))
        for _ in range(300):                                  # even split, so guessing never pays
            self.facts, self.q, self.ans, self.fam = relational(rng, n, .2 if level >= 8 else 0, level >= 20)
            if self.ans == want:
                break
        self.opts = Options(("Yes", "No", "Can't tell"), 3)
        self.said = None
        self.go("ask")
        self.deadline = max(6.0, (8 + 5 * n) * .99 ** level)

    def _say(self, i):
        if i is not None and self.phase == "ask" and self.since > TOO_SOON:
            self.said = i
            ok = self.opts.texts[i] == self.ans
            self.answer(ok, "" if ok else f"The answer is “{self.ans}”." + (
                " The facts leave it open." if self.ans == "Can't tell" else ""), rt=self.since)

    def late_note(self):
        return f"Out of time. The answer is “{self.ans}”."

    def key(self, k, text):
        self._say(self.opts.key(k))

    def click(self, x, y):
        self._say(self.opts.hit(x, y))

    def draw(self, p, w, h):
        u = min(w, h) / 1000
        n = len(self.facts)
        lh = min(62 * u, 430 * u / n)
        top = h * .36 - n * lh / 2
        for i, f in enumerate(self.facts):
            label(p, QRectF(0, top + i * lh, w, lh), f, min(34 * u, lh * .62))
        label(p, QRectF(0, h * .6, w, 70 * u), self.q, 40 * u, True)
        fb = self.phase == "feedback"
        self.opts.draw(p, QRectF(w / 2 - 340 * u, h * .695, 680 * u, 72 * u), 25 * u, self.mouse,
                       self.opts.texts.index(self.ans) if fb else None, self.said)


class _Argued(Drill):
    """The drills that use the wording bank."""
    group = "Reasoning"
    unit = "level"
    start_level = 5
    cols = 1
    maker = ""
    limit = 45.0

    def __init__(self, ctx):
        super().__init__(ctx)
        self.bank = Bank(store=ctx.store)

    @classmethod
    def fmt(cls, v):
        return f"level {v:.0f}"

    def new_trial(self, rng, level):
        self.bank.rng = rng
        self.item = getattr(self.bank, self.maker)(level)
        self.bank.shown(self.item)
        self.opts = Options(self.item.options, self.cols)
        self.said = None
        self.go("ask")
        self.deadline = max(9.0, self.limit * .987 ** level)

    def _say(self, i):
        if i is not None and self.phase == "ask" and self.since > TOO_SOON:
            self.said = i
            self._log(i == self.item.answer)
            self.answer(i == self.item.answer, "" if i == self.item.answer else self.item.why, rt=self.since)

    def _log(self, ok):
        if self.ctx.store:
            self.ctx.store.log_phrasing(self.id, self.item.label, self.item.uses, ok)

    def timeout(self):
        self._log(False)
        super().timeout()

    def late_note(self):
        return "Out of time. " + self.item.why

    def key(self, k, text):
        self._say(self.opts.key(k))

    def click(self, x, y):
        self._say(self.opts.hit(x, y))

    def draw(self, p, w, h):
        u = min(w, h) / 1000
        bw = min(w * .88, 1080 * u)
        x = (w - bw) / 2
        lines = self.item.lines
        y, total = h * .1, 400 * u
        bh = (total - 14 * u * (len(lines) - 1)) / len(lines)
        for who, t in lines:
            r = QRectF(x, y, bw, bh)
            panel(p, r, T().surface(), T().border())
            if who:
                label(p, QRectF(r.x() + 26 * u, r.y() + 12 * u, bw, 30 * u), who, 21 * u, True, dim(.7), Qt.AlignLeft | Qt.AlignVCenter)
            label(p, r.adjusted(26 * u, (44 if who else 18) * u, -26 * u, -16 * u), t, 31 * u, align=Qt.AlignLeft | Qt.AlignVCenter, fit=True)
            y += bh + 14 * u
        label(p, QRectF(x, h * .1 + total + 14 * u, bw, 50 * u), self.item.question, 25 * u, color=dim(.8), fit=True)
        top = h * .1 + total + 76 * u
        rows = -(-len(self.opts.texts) // self.cols)
        fb = self.phase == "feedback"
        self.opts.draw(p, QRectF(x, top, bw, min(h * .94 - top - (150 * u if self.reading else 0), rows * 78 * u)), 25 * u, self.mouse,
                       self.item.answer if fb else None, self.said, gap=11 * u)


class Logic(_Argued):
    id, name, maker, cols, par = "logic", "Does it follow?", "logic", 2, 9
    rev = 2
    blurb = "Tell a real proof from one that only sounds like it."
    how = ["Take every statement as true, even the silly ones.", "Decide if the conclusion must also be true.",
           "The same wordings appear in sound and unsound versions, so only the logic helps."]
    keys = "1 it follows   2 it doesn't"


class Flaws(_Argued):
    id, name, maker, choices, cols, par = "flaws", "Name the flaw", "flaw", 4, 2, 8
    rev = 2
    blurb = "Spot what's wrong in an argument, or that nothing is."
    how = ["Someone makes an argument, or answers one.", "Pick what's wrong with their reasoning.",
           "A conclusion you agree with can still be badly argued, and the other way round."]
    keys = "1 to 4"


class Assumptions(_Argued):
    id, name, maker, choices, par = "assume", "Hidden assumption", "assumption", 4, 6
    rev = 2
    blurb = "Find the thing an argument needs but never says."
    how = ["Read the argument.", "Pick the statement it depends on. If that were false, the argument would fall apart.",
           "Watch for ones that say more than the argument needs."]
    keys = "1 to 4"


class Dropped(Drill):
    id, name, group = "dropped", "Dropped point", "Reasoning"
    rev = 2
    blurb = "Keep track of a debate and catch the point nobody answered."
    how = ["Several points go by, one at a time.", "Then replies, in a different order. One point gets no reply.", "Pick the point that went unanswered."]
    cues = {"card": (False, "Just read"), "turn": (False, "Next: the replies"), "ask": (True, "Your turn")}
    turn_sound = True
    keys = "1 to 8, or space to move on sooner"
    unit, choices, par, start_level, sprintable = "points", 4, 3, 4, False

    def __init__(self, ctx):
        super().__init__(ctx)
        self.bank = Bank(store=ctx.store)

    @classmethod
    def value(cls, level):
        return min(8.0, 3 + level / 14)

    @classmethod
    def fmt(cls, v):
        return f"{v:.1f} points"

    def new_trial(self, rng, level):
        self.bank.rng = rng
        self.d = self.bank.dropped(level)
        if self.ctx.store:
            for kind, k, _ in self.d["pieces"]:
                self.ctx.store.use(kind, k)
        self.cards = [("Point", t) for t in self.d["points"]] + [("Reply", t) for t in self.d["replies"]]
        self.each = max(2.4, 6.5 * .988 ** level)
        self.i = 0
        self.opts = Options(self.d["options"])
        self.said = None
        self.go("card")

    def step(self):
        if self.phase == "card" and self.since >= self.each:
            self._turn()
        elif self.phase == "turn" and self.since >= 1.1:
            self.go("card")

    def cue(self):
        c = super().cue()
        return c and (c[0], c[1], 1 - self.since / self.each if self.phase == "card" else None)

    def _turn(self):
        self.i += 1
        self.go("ask" if self.i >= len(self.cards) else "turn" if self.i == len(self.d["points"]) else "card")
        self.deadline = 25.0

    def _say(self, i):
        if i is not None and self.phase == "ask":
            self.said = i
            ok = i == self.d["missed"]
            self.answer(ok, "" if ok else f"Nobody answered this one: {self.d['points'][self.d['missed']]}", rt=self.since)

    def key(self, k, text):
        if self.phase == "card":
            if k == Qt.Key_Space and self.since > .4:
                self._turn()
        else:
            self._say(self.opts.key(k))

    def click(self, x, y):
        if self.phase == "ask":
            self._say(self.opts.hit(x, y))

    def draw(self, p, w, h):
        u = min(w, h) / 1000
        bw = min(w * .85, 1000 * u)
        x = (w - bw) / 2
        if self.phase == "card":
            kind, t = self.cards[self.i]
            n = len(self.d["points"])
            k = self.i + 1 if kind == "Point" else self.i - n + 1
            label(p, QRectF(x, h * .22, bw, 50 * u), f"{kind} {k} of {n if kind == 'Point' else n - 1}", 25 * u, color=dim(.8))
            r = QRectF(x, h * .3, bw, 300 * u)
            panel(p, r, T().surface() if kind == "Point" else T().accent(), T().border())
            k = min(1.0, self.since / .2)                       # each card fades in, so you notice it changed
            label(p, r.adjusted(36 * u, 20 * u, -36 * u, -20 * u), t, 37 * u, color=dim(k), fit=True)
            label(p, QRectF(x, r.bottom() + 14 * u, bw, 36 * u), "Moves on by itself. Space if you're done early.", 20 * u, color=dim())
        elif self.phase == "turn":
            label(p, QRectF(x, h * .32, bw, 80 * u), "Now the replies", 48 * u, True)
            label(p, QRectF(x, h * .42, bw, 50 * u), "One of those points won't get one.", 28 * u, color=dim(.8))
        else:
            label(p, QRectF(x, h * .1, bw, 60 * u), "Which point did nobody answer?", 32 * u, True)
            top = h * .1 + 90 * u
            fb = self.phase == "feedback"
            room = h * .94 - top - (190 * u if self.reading else 0)
            self.opts.draw(p, QRectF(x, top, bw, min(room, len(self.opts.texts) * 88 * u)), 26 * u, self.mouse,
                           self.d["missed"] if fb else None, self.said, gap=11 * u)
