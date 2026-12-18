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


FORM.sort(key=hard)                      # 0.4.0 used exactly this list; since then it only sets how hard each place is


def _library() -> list[dict]:
    """Every sensible mix of rules."""
    ways = [{}] + [dict(ang=r) for r in ("cyc1", "cyc2", "cyc3", "cyc-2", "cyc-3", "cyc+", "speed")] + [dict(segs=r) for r in OPS] + \
        [dict(pips=r) for r in ("step", "add", "sub")]
    for sh in ("const", "rows", "latin"):
        for f in (None, "rows", "step", "latin"):
            for z in (None, "rows", "step", "latin"):
                if sh != "const" or f or z:
                    ways.append({"shape": sh, **({"fill": f} if f else {}), **({"size": z} if z else {})})
    turns = (None, "cyc1", "cyc2", "cyc3", "cyc-2", "cyc-3", "speed")
    out = []
    for c in ways:
        for d in turns:
            for g in turns if d else (None,):
                for b in (None, "step", "latin"):
                    x = {**c, **({"dot": d} if d else {}), **({"ring": g} if g and g != d else {}), **({"back": b} if b else {})}
                    if 1 <= len(x) <= 4 and set(x) != {"back"} and x not in out:
                        out.append(x)
    return out


def recipe(seed) -> list[dict]:
    """Which rules this attempt uses: as hard as ``FORM`` place by place, but a different mix every time."""
    global _lib
    if not _lib:
        _lib = sorted(_library(), key=hard)
    rng, got, kinds = random.Random(f"{seed}/recipe"), [], []
    for old in FORM:
        h, reach = hard(old), 1.0
        while True:
            # fewer, trickier rules rather than a pile of easy ones
            near = [x for x in _lib if abs(hard(x) - h) <= reach and x not in got and len(x) <= (2 if h < 112 else 3 if h < 132 else 4)]
            fresh = [x for x in near if _kind(x) not in kinds[-2:]]
            if len(fresh) >= 4 or reach > 5 and near:
                break
            reach += .5
        by: dict = {}                    # pick the kind first, or the kinds with most variants would crowd out the rest
        for x in fresh or near:
            by.setdefault(_kind(x), []).append(x)
        deep = [x for x in near if x.get("segs") in ("and", "xor", "diff")]        # the rules that need real working out
        if h > 100 and deep and "segs" not in kinds[-1:] and rng.random() < .55:
            by = {"segs": deep}
        ks = sorted(by)
        x = rng.choice(by[rng.choices(ks, [3 if k == "segs" and h > 100 else 1 for k in ks])[0]])
        got.append(x)
        kinds.append(_kind(x))
    return sorted(got, key=hard)


def _kind(x: dict) -> str:
    return next((k for k in ("shape", "ang", "segs", "pips") if k in x), "dot")


_lib: list = []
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
    return {"grid": grid, "options": options, "right": options.index(ans), "hard": hard(spec), "spec": spec}


def paper(seed, form: int = 2) -> list[dict]:
    """The same seed and form always give the same puzzles, so a past attempt can be looked at again."""
    return [puzzle(s, random.Random(f"{seed}/{i}")) for i, s in enumerate(FORM if form == 1 else recipe(seed))]


# ---------------------------------------------------------------- explaining an answer

THING = {"shape": "shape", "fill": "shading", "size": "size", "back": "background", "ang": "arrow", "dot": "edge dot", "ring": "edge ring", "pips": "number of middle dots", "segs": "lines"}


def _turn(ch: str, d: int) -> str:
    way = "clockwise" if d > 0 else "counterclockwise"
    return f"turns {abs(d) * 45}° {way}" if ch == "ang" else f"moves {abs(d)} place{'s' * (abs(d) > 1)} {way} around the edge"


def explain(p: dict) -> list[str]:
    """The pattern, one sentence per rule."""
    out = []
    for ch, rule in p["spec"].items():
        g = [[c[ch] for c in r] for r in p["grid"]]
        x, y, z = g[2]
        name = THING[ch]
        if rule == "const":
            continue
        if rule == "rows":
            out.append(f"The {name} stays the same along each row.")
        elif rule == "latin":
            out.append(f"Each {name} appears once in every row, so the missing one goes here.")
        elif rule == "step" and ch != "pips":
            out.append({"size": "The shape gets bigger", "fill": "The shape gets darker", "back": "The background gets darker"}[ch] + " from left to right.")
        elif rule == "step":
            out.append(f"Each box has {y - x} more dot{'s' * (y - x > 1)} in the middle than the one before: {x}, {y}, {z}.")
        elif rule == "add":
            out.append(f"The dots in the middle add up: {x} + {y} = {z}.")
        elif rule == "sub":
            out.append(f"Take the second box's middle dots away from the first's: {x} - {y} = {z}.")
        elif rule in CYC or rule.startswith("cyc") or rule == "speed":
            d = (y - x + 4) % 8 - 4
            out.append((f"In each row the {name} moves by its own steady amount. In the bottom row it " if rule == "speed" else f"With every step to the right, the {name} ") + _turn(ch, d) + ".")
        else:
            out.append({"or": "Lay the first two pictures on top of each other: the third has every line from both.",
                        "and": "The third picture keeps only the lines that are in both of the first two.",
                        "xor": "Lay the first two pictures on top of each other. Lines in both cancel out, and only the lines in just one of them stay.",
                        "diff": "Take the first picture and remove every line that's also in the second."}[rule])
    return out


def slip(p: dict, k: int) -> str:
    """What was wrong with option k."""
    a, b = p["options"][p["right"]], p["options"][k]
    off = [THING[c] for c in a if a[c] != b[c]]
    return f"Your answer has the wrong {' and '.join([', '.join(off[:-1]), off[-1]] if len(off) > 1 else off)}." if off else ""


# ---------------------------------------------------------------- the estimate

SLOPE, GUESS = .1, 1 / 6
JUDGED = 6.0            # how far off the difficulties themselves may be, in IQ points
WHOLE = .8              # assumed correlation between a good matrix test and a full IQ test, which also covers words, memory and speed


def chance(iq: float, b: float) -> float:
    return GUESS + (1 - GUESS) / (1 + math.exp(-SLOPE * (iq - b)))


def estimate(right: list[bool], hards=None) -> dict:
    """``iq`` is the score on this test: every IQ weighed by how common it is and how well it explains the answers.
    ``mean`` and ``sd`` are the bell curve for what a proper, full IQ test would say.  It sits a little nearer 100
    than the score, as a retest by any other measure tends to, and it's wide because this test is rough."""
    hards = hards or [hard(x) for x in FORM]
    ws = []
    for q in range(40, 191):
        w = -.5 * ((q - 100) / 15) ** 2
        for b, ok in zip(hards, right):
            c = chance(q, b)
            w += math.log(c if ok else 1 - c)
        ws.append((q, w))
    top = max(w for _, w in ws)
    ws = [(q, math.exp(w - top)) for q, w in ws]
    z = sum(w for _, w in ws)
    raw = sum(q * w for q, w in ws) / z
    # a full IQ test: this one's puzzles share only part of what it covers, and their difficulties may be off
    wide = 225 + JUDGED ** 2
    post = [(q, w * math.exp((q - 100) ** 2 / 450 - (q - 100) ** 2 / 2 / wide)) for q, w in ws]
    z = sum(w for _, w in post)
    at = sum(q * w for q, w in post) / z
    var = sum((q - at) ** 2 * w for q, w in post) / z
    k = 225 * WHOLE / wide
    noise = 1 / max(1e-4, 1 / var - 1 / wide)
    return {"iq": round(max(85, min(145, raw))), "raw": raw, "mean": round(100 + k * (at - 100), 1), "sd": round(math.sqrt(225 - 225 * WHOLE * k + k * k * var), 1),
            "seen": 100 + (at - 100) / var * noise, "noise": math.sqrt(noise)}          # the last two: the same evidence without the starting guess


def shown(score: float, correct: int) -> str:
    """The score in words.  At either end the test ran out before you did, so a flat number would claim too much."""
    return f"> {score:.0f}" if correct >= COUNT else "< 85" if score <= 85 else f"{score:.0f}"


def spread(mean: float, sd: float, k: float = 1.0) -> tuple[int, int]:
    """k = 1 holds 68%, k = 2 holds 95%."""
    return round(mean - k * sd), round(mean + k * sd)


def over(mean: float, sd: float, x: float) -> float:
    """The chance of being at or above x."""
    return .5 * (1 - math.erf((x - mean) / sd / math.sqrt(2)))
