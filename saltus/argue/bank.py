"""Builds arguments for the reasoning drills.

The guarantee: with a Store attached, the app never shows you the same text twice.  Wordings are
drawn least-used-first, so a written line only comes back once every other line of its kind has
been used, and the assembled text is checked against everything you've been shown before.

Whether an argument is sound is never typed in by hand for the formal drills: ``entails`` and
``syllogism_valid`` work it out by checking every possible case."""
from __future__ import annotations

import itertools
import random
import re
from dataclasses import dataclass, field

from ..training import text_hash
from . import flaws as F
from . import frames as fr
from . import topics as T
from .scenes import ANCESTORS, NOUNS, SCENES, negate, really


@dataclass
class Item:
    label: str                       # which form / flaw
    lines: list                      # [(speaker, text)]
    question: str
    options: list
    answer: int
    why: str
    uses: int = 0                    # times you'd met the deciding line before this
    pieces: list = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n".join(f"{s}: {t}" if s else t for s, t in self.lines)


def cap(s: str) -> str:
    return s[:1].upper() + s[1:]


def fill(frame: str, **v) -> str:
    """{x} as given, {X} with a capital.  Also tidies doubled punctuation."""
    def sub(m):
        k = m.group(1)
        if k in v:
            return v[k]
        return cap(v[k[0].lower() + k[1:]])
    out = re.sub(r"\{(\w+)\}", sub, frame)
    return re.sub(r"\.\.+", ".", out)


# ---------------------------------------------------------------- truth

def _holds(prem, env) -> bool:
    k = prem[0]
    lit = lambda x: env[x[1]] if x[0] == "+" else not env[x[1]]   # noqa: E731
    if k == "fact":
        return lit(prem[1])
    a, b = lit(prem[1]), lit(prem[2])
    return {"if": (not a) or b, "iff": a == b, "or": a or b, "xor": a != b, "nand": not (a and b)}[k]


def entails(premises, conclusion) -> bool:
    names = sorted({x[1] for p in list(premises) + [conclusion] for x in p[1:]})
    for vals in itertools.product((True, False), repeat=len(names)):
        env = dict(zip(names, vals))
        if all(_holds(p, env) for p in premises) and not _holds(conclusion, env):
            return False
    return True


def _q_holds(q, a, b, regions) -> bool:
    ab = any(r[a] and r[b] for r in regions)
    a_not_b = any(r[a] and not r[b] for r in regions)
    return {"all": not a_not_b, "no": not ab, "some": ab, "somenot": a_not_b}[q]


_REGIONS = list(itertools.product((False, True), repeat=3))


def syllogism_valid(prems, concl, existing=False) -> bool:
    """Checks all 256 ways things could be arranged.  ``existing``: assume each kind has members."""
    for mask in range(256):
        regions = [r for i, r in enumerate(_REGIONS) if mask >> i & 1]
        if existing and not all(any(r[i] for r in regions) for i in range(3)):
            continue
        if all(_q_holds(q, a, b, regions) for q, a, b in prems) and not _q_holds(*concl, regions):
            return False
    return True


# ---------------------------------------------------------------- forms: (name, tier, premises, conclusion)
_if, _or, _xor, _nand, _iff = "if", "or", "xor", "nand", "iff"
FORMS = [
    ("if, and it happened", 1, [(_if, "+p", "+q"), ("fact", "+p")], ("fact", "+q")),
    ("if, worked backwards", 1, [(_if, "+p", "+q"), ("fact", "+q")], ("fact", "+p")),
    ("if, and the result is missing", 1, [(_if, "+p", "+q"), ("fact", "-q")], ("fact", "-p")),
    ("if, and the trigger is missing", 1, [(_if, "+p", "+q"), ("fact", "-p")], ("fact", "-q")),
    ("at least one, one ruled out", 2, [(_or, "+p", "+q"), ("fact", "-p")], ("fact", "+q")),
    ("at least one, one confirmed", 2, [(_or, "+p", "+q"), ("fact", "+p")], ("fact", "-q")),
    ("exactly one, one confirmed", 2, [(_xor, "+p", "+q"), ("fact", "+p")], ("fact", "-q")),
    ("not both, one confirmed", 2, [(_nand, "+p", "+q"), ("fact", "+q")], ("fact", "-p")),
    ("not both, one ruled out", 2, [(_nand, "+p", "+q"), ("fact", "-p")], ("fact", "+q")),
    ("if and only if, backwards", 2, [(_iff, "+p", "+q"), ("fact", "+q")], ("fact", "+p")),
    ("if and only if, denied", 2, [(_iff, "+p", "+q"), ("fact", "-p")], ("fact", "-q")),
    ("chain", 3, [(_if, "+p", "+q"), (_if, "+q", "+r")], (_if, "+p", "+r")),
    ("chain reversed", 3, [(_if, "+p", "+q"), (_if, "+q", "+r")], (_if, "+r", "+p")),
    ("chain, end missing", 3, [(_if, "+p", "+q"), (_if, "+q", "+r"), ("fact", "-r")], ("fact", "-p")),
    ("chain, start missing", 3, [(_if, "+p", "+q"), (_if, "+q", "+r"), ("fact", "-p")], ("fact", "-r")),
    ("chain, end confirmed", 3, [(_if, "+p", "+q"), (_if, "+q", "+r"), ("fact", "+r")], ("fact", "+p")),
    ("shared result", 3, [(_if, "+p", "+q"), (_if, "+r", "+q"), ("fact", "+p")], ("fact", "+r")),
    ("shared result, missing", 3, [(_if, "+p", "+q"), (_if, "+r", "+q"), ("fact", "-q")], ("fact", "-r")),
    ("both roads lead there", 4, [(_or, "+p", "+q"), (_if, "+p", "+r"), (_if, "+q", "+r")], ("fact", "+r")),
    ("one road blocked", 4, [(_or, "+p", "+q"), (_if, "+p", "+r"), ("fact", "-r")], ("fact", "+q")),
    ("one road taken?", 4, [(_or, "+p", "+q"), (_if, "+p", "+r"), ("fact", "+r")], ("fact", "-q")),
    ("clash", 4, [(_if, "+p", "+q"), (_nand, "+q", "+r"), ("fact", "+r")], ("fact", "-p")),
    ("no clash", 4, [(_if, "+p", "+q"), (_nand, "+q", "+r"), ("fact", "-r")], ("fact", "+p")),
    ("switch, then chain", 4, [(_xor, "+p", "+q"), (_if, "+q", "+r"), ("fact", "-p")], ("fact", "+r")),
    ("switch, chain missing", 4, [(_xor, "+p", "+q"), (_if, "+q", "+r"), ("fact", "+p")], ("fact", "-r")),
]
_KIND_FRAMES = {"iff": fr.BICOND, "or": fr.OR_INCL, "xor": fr.OR_EXCL, "nand": fr.NOT_BOTH}
_Q_FRAMES = {"all": fr.ALL, "no": fr.NO, "some": fr.SOME, "somenot": fr.SOMENOT}
_Q_PLAIN = {"all": "all {a} are {b}", "no": "no {a} are {b}", "some": "some {a} are {b}", "somenot": "some {a} aren't {b}"}


class Bank:
    """store=None gives plain seeded randomness (dailies: the same for everyone)."""

    def __init__(self, rng: "random.Random | None" = None, store=None):
        self.rng = rng or random.Random()
        self.store = store
        self._uses: dict[str, dict] = {}

    # ---- least-used-first choice
    def _counts(self, kind):
        if self.store is None:
            return {}
        if kind not in self._uses:
            self._uses[kind] = self.store.uses(kind)
        return self._uses[kind]

    def pick(self, kind: str, options, pieces: list, ok=None):
        """One of ``options`` (strings or dicts), among those used least."""
        opts = [o for o in options if ok is None or ok(o)]
        key = lambda o: text_hash(o if isinstance(o, str) else "|".join(o.values()))    # noqa: E731
        n = self._counts(kind)
        low = min(n.get(key(o), 0) for o in opts)
        o = self.rng.choice([x for x in opts if n.get(key(x), 0) == low])
        pieces.append((kind, key(o), low))
        return o

    def shown(self, item: Item) -> None:
        """Call when the item goes on screen."""
        if self.store is None:
            return
        for kind, k, _ in item.pieces:
            self.store.use(kind, k)
            self._counts(kind)[k] = self._counts(kind).get(k, 0) + 1
        self.store.add_text(text_hash(item.text))

    def _fresh(self, make) -> Item:
        for _ in range(60):
            it = make()
            if self.store is None or not self.store.text_seen(text_hash(it.text)):
                return it
        return it

    # ---- does it follow?
    def logic(self, level: float) -> Item:
        if level >= 22 and self.rng.random() < 0.3:
            return self._fresh(lambda: self._syllogism(level))
        top = 1 + (level >= 10) + (level >= 28) + (level >= 46)
        want = self.rng.random() < 0.5
        pool = [f for f in FORMS if f[1] <= top and entails(f[2], f[3]) == want]
        # mostly the hardest kinds you've reached
        w = [1 + 2 * (f[1] == top) for f in pool]
        return self._fresh(lambda: self._formal(self.rng.choices(pool, w)[0], level))

    def _formal(self, form, level) -> Item:
        r, pieces = self.rng, []
        name, _, prems, concl = form
        scene = self.pick("scene", [dict(enumerate(s)) for s in SCENES], pieces)
        facts = r.sample(list(scene.values()), 3)
        flip = 0.0 if level < 16 else 0.3
        env = {}
        for v, c in zip("pqr", facts):
            a, b = c, negate(c)
            env[v] = (b, a) if r.random() < flip else (a, b)
        say = lambda x: env[x[1]][0 if x[0] == "+" else 1]       # noqa: E731
        neg = lambda x: env[x[1]][1 if x[0] == "+" else 0]       # noqa: E731
        hard = min(0.75, max(0.0, (level - 6) / 50))
        out, uses = [], 0
        for p in prems:
            if p[0] == "fact":
                out.append(fill(self.pick("fact", fr.FACT, pieces), x=say(p[1])))
                continue
            if p[0] == "if":
                kind, opts = ("if-hard", fr.COND_HARD) if r.random() < hard else ("if", fr.COND_EASY)
            else:
                kind, opts = p[0], _KIND_FRAMES[p[0]]
            f = self.pick(kind, opts, pieces)
            uses = max(uses, pieces[-1][2])
            out.append(fill(f, p=say(p[1]), q=say(p[2]), np=neg(p[1]), nq=neg(p[2])))
        if level >= 12:
            r.shuffle(out)
        x = say(concl[1]) if concl[0] == "fact" else f"if {say(concl[1])}, {say(concl[2])}"
        if r.random() < 0.3:
            out.insert(0, fill(self.pick("claim-first", fr.CLAIM_FIRST, pieces), x=x))
        else:
            out.append(fill(self.pick("so", fr.SO, pieces), x=x))
        valid = entails(prems, concl)
        return Item(name, [("", " ".join(out))], "If the statements are true, does the conclusion have to be?",
                    ["It follows", "It doesn't follow"], 0 if valid else 1, self._why(prems, concl, valid, say, x), uses, pieces)

    def _why(self, prems, concl, valid, say, x) -> str:
        if valid:
            return f"There's no way for every statement to be true without this too: {x}."
        names = sorted({l[1] for p in prems + [concl] for l in p[1:]})
        for vals in itertools.product((True, False), repeat=len(names)):
            env = dict(zip(names, vals))
            if all(_holds(p, env) for p in prems) and not _holds(concl, env):
                return "It could be that " + " and ".join(say(("+" if env[n] else "-") + n) for n in names) + \
                    ". Every statement is still true, but the conclusion isn't."
        raise AssertionError

    def _syllogism(self, level) -> Item:
        r, pieces = self.rng, []
        want = r.random() < 0.5
        while True:
            prems = [(r.choice(("all", "no", "some", "somenot")), *r.sample((0, 1), 2)),
                     (r.choice(("all", "no", "some", "somenot")), *r.sample((1, 2), 2))]
            concl = (r.choice(("all", "no", "some", "somenot")), *r.sample((0, 2), 2))
            v = syllogism_valid(prems, concl)
            if v == want and v == syllogism_valid(prems, concl, existing=True):   # skip the textbook quibble
                break
        trap = r.random() < (0.5 if level < 35 else 0.75)
        for _ in range(400):
            base = r.choice(NOUNS)
            pool = [n for n in NOUNS if n != base and ANCESTORS[n] & ANCESTORS[base]] + r.sample(NOUNS, 3)
            names = [base] + r.sample(sorted(set(pool) - {base}), 2)
            r.shuffle(names)
            if really(concl[0], names[concl[1]], names[concl[2]]) == (want != trap):
                break
        out, uses = [], 0
        for q, a, b in prems:
            f = self.pick("q-" + q, _Q_FRAMES[q], pieces)
            uses = max(uses, pieces[-1][2])
            out.append(fill(f, a=names[a], b=names[b]))
        r.shuffle(out)
        x = fill(_Q_PLAIN[concl[0]], a=names[concl[1]], b=names[concl[2]])
        if r.random() < 0.3:
            out.insert(0, fill(self.pick("claim-first", fr.CLAIM_FIRST, pieces), x=x))
        else:
            out.append(fill(self.pick("so", fr.SO, pieces), x=x))
        real = really(concl[0], names[concl[1]], names[concl[2]])
        if want:
            why = "The statements force it" + ("." if real else ", even though it isn't true in real life.")
        else:
            why = "The statements could all be true with the conclusion false" + \
                (". It happens to be true in real life, but not because of them." if real else ".")
        return Item("kinds of things", [("", " ".join(out))], "Take the statements as true. Does the conclusion have to be?",
                    ["It follows", "It doesn't follow"], 0 if want else 1, why, uses, pieces)

    # ---- what's wrong with it?
    def flaw(self, level: float) -> Item:
        kinds = list(F.FLAWED)
        if level < 10:
            kinds = ["adhominem", "popularity", "circular", "hasty", "dilemma", "redherring"]
        elif level < 22:
            kinds = [k for k in kinds if k not in ("burden", "tuquoque", "authority")]
        kind = self.rng.choice(kinds)
        sound = self.rng.random() < min(0.45, 0.2 + level / 160)
        return self._fresh(lambda: self._flaw(kind, sound, kinds, level))

    def _flaw(self, kind, sound, kinds, level) -> Item:
        r, pieces = self.rng, []
        who, other = r.sample(T.NAMES, 2)
        v = dict(N=who, n=who)
        if kind == "posthoc":
            v.update(self.pick("cause", T.CAUSES, pieces))
        elif kind == "hasty":
            v.update(self.pick("general", T.GENERAL, pieces))
        else:
            v.update(self.pick("topic", T.TOPICS, pieces))
            v["trait"] = self.pick("trait", T.TRAITS, pieces) if kind == "adhominem" else ""
            v["side"] = self.pick("side", T.SIDETRACKS, pieces) if kind == "redherring" else ""
            v["star"] = self.pick("star", T.STARS, pieces) if kind == "authority" else ""
        if sound:
            end, own = F.TWINS[kind]
            if end == "+":
                s = fill(self.pick("setup-" + kind, F.FLAWED[kind][0], pieces), **v)
                s += " " + fill(self.pick("twin-" + kind, own, pieces), **v)
                uses = pieces[-1][2]
            else:
                s = fill(self.pick("twin-" + kind, own, pieces), **v)
                uses = pieces[-1][2]
                s += " " + fill(self.pick("end-" + end, F.ANSWER if end == "a" else F.CASE, pieces), **v)
        else:
            a, b = F.FLAWED[kind]
            s = fill(self.pick("setup-" + kind, a, pieces), **v)
            uses = pieces[-1][2]
            s += " " + fill(self.pick("punch-" + kind, b, pieces), **v)
        lines = [(other, s)]
        if kind in F.REPLY:
            lines.insert(0, (who, fill(self.pick("claim", F.CLAIMS, pieces), **v)))
        right = "none" if sound else kind
        rest = [k for k in (F.FLAWED if level >= 22 else kinds) if k != kind and k not in F.OVERLAP[kind]]
        opts = [right, kind if sound else "none"] + r.sample(sorted(rest), 2)
        opts = [o for o in F.LABELS if o in opts and o != "none"]
        r.shuffle(opts)
        opts.append("none")
        why = F.LABELS[right][1]
        if sound:
            why += f" It only looks like “{F.LABELS[kind][0].strip('“”').lower()}”."
        return Item(kind + ("-sound" if sound else ""), lines, f"What's wrong with what {other} says?" if len(lines) > 1
                    else "What's wrong with this argument?", [F.LABELS[o][0] for o in opts], opts.index(right), why, uses, pieces)

    # ---- what does it take for granted?
    def assumption(self, level: float) -> Item:
        w = [3, 2, 2, 3 if level >= 8 else 1]
        return self._fresh(lambda: self._assumption(self.rng.choices(("topic", "cause", "general", "gap"), w)[0], level))

    def _argue(self, name, frames, flaw, v, pieces):
        """A one-sentence version, or the two-sentence one from the flaw drill."""
        if self.rng.random() < 0.35:
            text = fill(self.pick(name, frames, pieces), **v)
            return text, pieces[-1][2]
        a, b = F.FLAWED[flaw]
        text = fill(self.pick("setup-" + flaw, a, pieces), **v)
        uses = pieces[-1][2]
        return text + " " + fill(self.pick("punch-" + flaw, b, pieces), **v), uses

    def _assumption(self, kind, level) -> Item:
        r, pieces = self.rng, []
        if kind == "gap":
            scene = self.pick("scene", [dict(enumerate(s)) for s in SCENES], pieces)
            c1, c2 = r.sample(list(scene.values()), 2)
            flip = level >= 18
            x, nx = (negate(c1), c1) if flip and r.random() < 0.4 else (c1, negate(c1))
            y, ny = (negate(c2), c2) if flip and r.random() < 0.4 else (c2, negate(c2))
            text = fill(self.pick("gap", F.GAP_FRAMES, pieces), x=x, y=y)
            uses = pieces[-1][2]
            hard = level >= 14
            right = r.choice([f"If {x}, {y}"] + ([f"If {ny}, {nx}", f"{cap(x)} only if {y}"] if hard else []))
            wrong = [f"If {y}, {x}", f"If {nx}, {ny}", r.choice((f"{cap(y)} only if {x}", f"If {x}, {ny}"))]
            why = f"The step from “{x}” to “{y}” needs exactly that. The others run it backwards, or say the opposite."
        elif kind == "cause":
            v = self.pick("cause", T.CAUSES, pieces)
            text, uses = self._argue("cause-frame", F.CAUSE_FRAMES, "posthoc", v, pieces)
            right = fill(self.pick("cause-needs", F.CAUSE_NEEDS, pieces), **v)
            wrong = r.sample(F.CAUSE_EXTRA, 3)
            why = f"If something else explains it, the argument falls apart. For instance, what if {v['other']}?"
        elif kind == "general":
            v = self.pick("general", T.GENERAL, pieces)
            text, uses = self._argue("gen-frame", F.GEN_FRAMES, "hasty", v, pieces)
            right = self.pick("gen-needs", F.GEN_NEEDS, pieces)
            wrong = r.sample(F.GEN_EXTRA, 3)
            why = "Going from a few cases to all of them only works if those few are typical."
        else:
            v = self.pick("topic", T.TOPICS, pieces)
            text = fill(self.pick("assume-frame", F.ASSUME_FRAMES + F.CLAIMS, pieces), **v)
            uses = pieces[-1][2]
            right = cap(v["assume"])
            wrong = [cap(v["strong"])] + [fill(x, **v) for x in r.sample(F.TOPIC_EXTRA, 2)]
            why = f"If that were false, the reason wouldn't support the conclusion. “{cap(v['strong'])}” says more than it needs."
        opts = [right] + wrong
        r.shuffle(opts)
        return Item(kind, [("", text)], "Which of these does the argument need to be true?", opts, opts.index(right), why, uses, pieces)

    # ---- which point went unanswered?
    def dropped(self, level: float) -> dict:
        """n points, then n-1 replies in another order.  Returns the parts for the timed drill."""
        r, pieces = self.rng, []
        n = min(8, 3 + int(level // 14))
        chosen = []
        for _ in range(n):
            chosen.append(self.pick("topic", T.TOPICS, pieces, ok=lambda t: t not in chosen))
            if self.store is not None:                       # within one round, count picks straight away
                self._counts("topic")[pieces[-1][1]] = pieces[-1][2] + 1
        missed = r.randrange(n)
        points = [fill(self.pick("claim", F.CLAIMS, pieces, ok=None), **t) for t in chosen]
        order = [i for i in range(n) if i != missed]
        r.shuffle(order)
        replies = [fill(self.pick("reply", F.REPLIES, pieces), **chosen[i]) for i in order]
        return {"points": points, "replies": replies, "missed": missed, "options": [cap(t["claim"]) for t in chosen],
                "pieces": pieces}


def phrasing_counts() -> dict[str, dict]:
    """How many different wordings each kind has, before the subjects change (used by the tests and README)."""
    out = {}
    c = len(F.CLAIMS)
    for k, (a, b) in F.FLAWED.items():
        end, tw = F.TWINS[k]
        out[F.LABELS[k][0]] = {"flawed": len(a) * len(b), "sound": len(tw) * {"a": len(F.ANSWER), "c": len(F.CASE), "+": len(a)}[end],
                               "with_opening": len(a) * len(b) * (c if k in F.REPLY else 1)}
    conds = len(fr.COND_EASY) + len(fr.COND_HARD)
    tails = len(fr.SO) + len(fr.CLAIM_FIRST)
    size = {"if": conds, **{k: len(v) for k, v in _KIND_FRAMES.items()}, "fact": len(fr.FACT)}
    for name, _, prems, _c in FORMS:
        n = tails
        for p in prems:
            n *= size[p[0]]
        out["logic: " + name] = {"total": n}
    return out
