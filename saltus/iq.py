"""A just-for-fun IQ-style test: its puzzles and its estimate.  No Qt in here.

The format follows Mensa Norway's online test: 35 picture puzzles, 25 minutes, getting harder, 85 to 145.  The
puzzles are our own, generated from the kinds of rules described for Raven-style matrices (Carpenter, Just & Shell
1990; Matzen et al. 2010): things that change step by step, things that appear once in each row, and one picture
combined with another.

What it can't have is norms.  A real test gets its numbers from thousands of people; here each puzzle's difficulty
(``hard``, the IQ at which someone has about even odds of working it out) is a judgement from which rules it uses.
So the estimate is always shown as a range, and the range allows for those judgements being off."""
from __future__ import annotations

import math
import random

COUNT, MINUTES, KEY = 35, 25, "iq-1"          # change KEY if the puzzles or the scoring change
SHAPE_NAMES = ("circle", "square", "triangle", "diamond", "star")
ORD = {"shape": SHAPE_NAMES, "fill": (0, 1, 2), "size": (0, 1, 2), "back": (0, 1, 2)}
CYC, NUM, SET = ("ang", "dot", "ring"), ("pips",), ("segs",)
WEIGHT = {"const": 0, "rows": 5, "step": 8, "latin": 13, "cyc1": 12, "cyc2": 15, "cyc3": 19, "cyc-2": 17, "cyc-3": 20, "cyc+": 20, "speed": 26,
          "add": 20, "sub": 24, "or": 22, "diff": 36, "and": 38, "xor": 46}
FORM = [dict(shape="rows"), dict(shape="const", fill="step"), dict(shape="rows", size="step"), dict(dot="cyc1"), dict(pips="step"), dict(shape="latin"),
        dict(ang="cyc1"), dict(shape="latin", fill="rows"), dict(pips="add"), dict(dot="cyc2", shape="rows"), dict(ang="cyc+"), dict(segs="or"),
        dict(shape="latin", fill="latin"), dict(shape="rows", size="step", fill="latin"), dict(dot="cyc3", back="latin"), dict(pips="sub", back="step"),
        dict(segs="or", dot="cyc1"), dict(ang="cyc3", back="latin"), dict(dot="cyc1", ring="cyc-2"), dict(segs="diff"), dict(shape="latin", fill="latin", size="latin"),
        dict(segs="and"), dict(dot="speed", shape="latin"), dict(segs="xor"), dict(ang="speed", back="latin"), dict(pips="add", dot="cyc3", back="latin"),
        dict(segs="and", dot="cyc2"), dict(shape="latin", fill="latin", dot="cyc3", ring="cyc-2"), dict(segs="xor", back="latin"), dict(ang="speed", dot="cyc-3"),
        dict(segs="diff", dot="speed"), dict(segs="xor", dot="cyc3"), dict(shape="latin", fill="latin", dot="speed", ring="speed"),
        dict(segs="xor", dot="speed", back="latin"), dict(segs="xor", dot="speed", ring="cyc3", back="latin")]


def hard(spec: dict) -> float:
    s = sum(WEIGHT[r] for r in spec.values()) + 2 * (len(spec) - 1)
    return 64 + min(s, 50) + .5 * max(0, s - 50)


FORM.sort(key=hard)
assert len(FORM) == COUNT


# ---------------------------------------------------------------- rules

OPS = {"or": lambda a, b: a | b, "and": lambda a, b: a & b, "xor": lambda a, b: a ^ b, "diff": lambda a, b: a - b}


def _fill(ch: str, rule: str, rng) -> list[list]:
    """Nine values following a rule, or raise ValueError to try again."""
    if ch in ORD:
        vals = list(ORD[ch])
        three = vals if len(vals) == 3 else rng.sample(vals, 3)
        if rule == "const":
            return [[rng.choice(three)] * 3] * 3
        if rule == "rows":
            return [[x] * 3 for x in rng.sample(three, 3)]
        if rule == "step":
            return [three] * 3
        s, d = rng.sample(three, 3), rng.choice((1, 2))
        return [[s[(c + r * d) % 3] for c in range(3)] for r in range(3)]
    if ch in CYC:
        s = rng.randrange(8)
        if rule == "speed":                            # each row turns at its own pace
            ds = rng.sample((1, 2, 3, -1, -2, -3), 3)
            return [[(rs + d * c) % 8 for c in range(3)] for d, rs in ((d, rng.randrange(8)) for d in ds)]
        d, o = {"cyc1": (1, 0), "cyc2": (2, 0), "cyc3": (3, 0), "cyc-2": (-2, 0), "cyc-3": (-3, 0), "cyc+": (rng.choice((1, -1, 2)), rng.choice((2, 3, -3)))}[rule]
        o = o or rng.choice((0, 1, 2))
        return [[(s + d * c + o * r) % 8 for c in range(3)] for r in range(3)]
    if ch in NUM:
        if rule == "step":
            a, d, o = rng.randrange(1, 4), rng.choice((1, 2)), rng.choice((0, 1))
            g = [[a + d * c + o * r for c in range(3)] for r in range(3)]
        else:
            g = []
            for _ in range(3):
                a, b = rng.randrange(1, 9), rng.randrange(1, 9)
                g.append([a, b, a + b if rule == "add" else a - b])
        if any(not 1 <= x <= 9 for r in g for x in r):
            raise ValueError
        return g
    g = []
    for _ in range(3):
        a, b = (frozenset(rng.sample(range(8), rng.choice((3, 4)))) for _ in range(2))
        c = OPS[rule](a, b)
        if not 1 <= len(c) <= 6 or a == b or c in (a, b):
            raise ValueError
        g.append([a, b, c])
    return g


def _readings(ch: str, g: list[list]) -> set:
    """What every sensible rule that fits the finished lines, read across or down, says goes in the last cell."""
    out = set()
    for lines in (g, [list(x) for x in zip(*g)]):
        (a, b, c), (d, e, f), (x, y, _) = lines
        if a == b == c and d == e == f and x == y:
            out.add(x)
        if len({a, b, c}) == 3 and {a, b, c} == {d, e, f} and x != y and {x, y} <= {a, b, c}:
            out |= {a, b, c} - {x, y}
        if ch in CYC and (b - a - c + b) % 8 == 0 and (e - d - f + e) % 8 == 0:
            out.add((2 * y - x) % 8)
        if ch in NUM or ch in ("size", "fill", "back"):
            if b - a == c - b and e - d == f - e:
                out.add(2 * y - x)
        if ch in NUM:
            out |= {y + x} if a + b == c and d + e == f else set()
            out |= {x - y} if a - b == c and d - e == f else set()
        if ch in SET:
            for op in OPS.values():
                if op(a, b) == c and op(d, e) == f:
                    out.add(op(x, y))
    return out


def _wrong(ch: str, g: list[list], rng) -> list:
    """Tempting wrong values, most tempting first."""
    v, (x, y, _) = g[2][2], g[2]
    if ch in ORD:
        near = [i for i in dict.fromkeys(c for r in g for c in r) if i != v]
        return rng.sample(near, len(near)) + rng.sample([i for i in ORD[ch] if i != v and i not in near], len([i for i in ORD[ch] if i != v and i not in near]))
    if ch in CYC:
        return [(v + d) % 8 for d in rng.sample((1, -1), 2) + rng.sample((2, -2, 3, -3, 4), 5)]
    if ch in NUM:
        return [v + d for d in rng.sample((1, -1), 2) + [2, -2, 3, -3, 4, -4, 5, -5] if 1 <= v + d <= 9]
    slips = [op(x, y) for op in OPS.values()] + [x, y, y - x]
    slips += [v ^ {i} for i in rng.sample(range(8), 8)]
    return list(dict.fromkeys(s for s in slips if s != v and 1 <= len(s) <= 8))


def puzzle(spec: dict, rng) -> dict:
    """{"grid": 3x3 of {channel: value}, "options": six of them, "right": index}.

    The options are balanced: every feature value is on the same number of them, so the odd ones out don't give
    the answer away without looking at the grid (a known hole in generated matrices)."""
    while True:
        try:
            cols = {ch: _fill(ch, r, rng) for ch, r in spec.items()}
        except ValueError:
            continue
        if any(_readings(ch, g) != {g[2][2]} for ch, g in cols.items()):
            continue
        break
    if "shape" in spec:
        for ch, v in (("fill", 1), ("size", 1)):
            cols.setdefault(ch, [[rng.choice((0, 2)) if ch == "fill" else v] * 3] * 3)
            cols[ch] = cols[ch] if ch in spec else [[cols[ch][0][0]] * 3] * 3
    grid = [[{ch: g[r][c] for ch, g in cols.items()} for c in range(3)] for r in range(3)]
    ans = grid[2][2]
    dims = sorted(cols, key=lambda ch: (-WEIGHT.get(spec.get(ch), 0), rng.random()))[:3]
    alts = [[ans[ch]] + _wrong(ch, cols[ch], rng) for ch in dims]
    if len(dims) == 3:
        corners = [(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1)]
        drop = rng.choice([x for x in corners if x[0] == 0 and any(x)])
        picks = [x for x in corners if x != drop and x != tuple(1 - i for i in drop)]
    elif len(dims) == 2:
        picks = [(a, b) for a in range(3) for b in range(2)]
    else:
        picks = [(a,) for a in range(6)]
    options = [{**ans, **{ch: alts[k][i] for k, (ch, i) in enumerate(zip(dims, x))}} for x in picks]
    rng.shuffle(options)
    return {"grid": grid, "options": options, "right": options.index(ans), "hard": hard(spec)}


def paper(seed) -> list[dict]:
    return [puzzle(s, random.Random(f"{seed}/{i}")) for i, s in enumerate(FORM)]


# ---------------------------------------------------------------- the estimate

SLOPE, GUESS = .1, 1 / 6
JUDGED = 6.0            # how far off the difficulties themselves may be, in IQ points
WHOLE = .8              # assumed correlation between a good matrix test and a full IQ test, which also covers words, memory and speed


def chance(iq: float, b: float) -> float:
    return GUESS + (1 - GUESS) / (1 + math.exp(-SLOPE * (iq - b)))


def estimate(right: list[bool]) -> dict:
    """``iq`` is the score on this test: every IQ weighed by how common it is and how well it explains the answers.
    ``mean`` and ``sd`` are the bell curve for what a proper, full IQ test would say.  It sits a little nearer 100
    than the score, as a retest by any other measure tends to, and it's wide because this test is rough."""
    ws = []
    for q in range(40, 161):
        w = -.5 * ((q - 100) / 15) ** 2
        for s, ok in zip(FORM, right):
            c = chance(q, hard(s))
            w += math.log(c if ok else 1 - c)
        ws.append((q, w))
    top = max(w for _, w in ws)
    ws = [(q, math.exp(w - top)) for q, w in ws]
    z = sum(w for _, w in ws)
    raw = sum(q * w for q, w in ws) / z
    var = sum((q - raw) ** 2 * w for q, w in ws) / z + JUDGED ** 2
    mean, sd = 100 + WHOLE * (raw - 100), math.sqrt(WHOLE ** 2 * var + 225 * (1 - WHOLE ** 2))
    return {"iq": round(max(85, min(145, raw))), "raw": raw, "mean": round(mean, 1), "sd": round(sd, 1)}


def spread(mean: float, sd: float, k: float = 1.0) -> tuple[int, int]:
    """k = 1 holds 68%, k = 2 holds 95%."""
    return round(mean - k * sd), round(mean + k * sd)


def over(mean: float, sd: float, x: float) -> float:
    """The chance of being at or above x."""
    return .5 * (1 - math.erf((x - mean) / sd / math.sqrt(2)))
