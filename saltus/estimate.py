"""A running guess at your IQ from everything you've done: IQ-style tests, challenges and drills.  No Qt in here.

How it works.  Every result is turned into "how far from average is this", and they're combined the way a set of
imperfect measurements should be (a Gaussian model): each counts for as much as that skill really says about IQ,
things that overlap don't count twice, and the more there is, the narrower the answer.

Practice raises drill scores a lot and IQ hardly at all (a 2024 meta-analysis of working memory training found no
change in fluid intelligence).  So a drill is compared with what someone average would reach *after as many runs as
you've had*.  Growing as expected changes nothing, and growing faster than that counts in your favour.

What it can't know.  Nobody has been measured on these drills, so ``NORMS`` are judgements: the level an average
young adult settles at, how much people differ, and how closely the skill goes with IQ (working memory and general
ability correlate at about .48 in Ackerman, Beier & Boyle 2005; the rest are set around that).  They may all be off
in the same direction, which no amount of playing fixes.  That's what keeps the range from ever closing: FLOOR is about as narrow as it gets."""
from __future__ import annotations

import math
import statistics

from . import iq
from .challenges import CHALLENGES, GAUNTLET
from .drills import DRILLS

#            average level, spread between people, correlation with IQ
NORMS = {"ufov": (36, 12, .30), "mot": (28, 11, .35), "nback": (17, 10, .40), "span": (28, 11, .45), "switch": (36, 11, .30), "stop": (56, 13, .15),
         "stroop": (42, 11, .25), "relational": (24, 12, .50), "logic": (30, 14, .50), "flaws": (32, 14, .45), "assume": (30, 14, .45), "dropped": (22, 12, .45),
         "rotation": (30, 13, .40), "folding": (27, 12, .50), "interval": (34, 12, .20), "pitch": (42, 14, .25), "rhythm": (40, 13, .25), "colour": (40, 13, .15)}
FLOOR = 9
LEARNING, PACE = 10.0, 9.0                      # an average person gains about this many levels, most of it in this many runs
PRACTICE = (0, 4, 6, 7)                         # IQ points a retake of the test gains just from having done it before
TEST_OFF, DRILLS_OFF, EACH_OFF = iq.JUDGED, 7.0, 11.0      # how wrong the judgements could be: the test's, all the drills' together, each drill's


def expected(drill: str, runs: int) -> float:
    return NORMS[drill][0] + LEARNING * (1 - math.exp(-max(0, runs - 2) / PACE))


def _solve(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    n = len(a)
    m = [r[:] + x[:] for r, x in zip(a, b)]
    for i in range(n):
        k = max(range(i, n), key=lambda r: abs(m[r][i]))
        m[i], m[k] = m[k], m[i]
        for r in range(i + 1, n):
            f = m[r][i] / m[i][i]
            if f:
                m[r] = [x - f * y for x, y in zip(m[r], m[i])]
    out = [None] * n
    for i in range(n - 1, -1, -1):
        out[i] = [(m[i][n + c] - sum(m[i][j] * out[j][c] for j in range(i + 1, n))) / m[i][i] for c in range(len(b[0]))]
    return out


class Seen:
    """One piece of evidence: a score on the IQ scale, how closely that skill goes with IQ, and what else moves it.
    ``shared`` names the causes it has in common with other evidence, so agreeing for the same reason isn't
    counted as agreeing twice."""

    def __init__(self, source: str, score: float, link: float, shared: dict, noise: float):
        self.source, self.score, self.link, self.shared, self.noise = source, max(40.0, min(175.0, score)), link, shared, noise


def combine(seen: list[Seen]) -> tuple[float, float]:
    """(mean, sd) starting from knowing nothing: 100, give or take 15."""
    if not seen:
        return 100.0, 15.0
    k = [[225 * a.link * b.link + sum(v * b.shared[c] for c, v in a.shared.items() if c in b.shared) + (a.noise ** 2 if i == j else 0)
          for j, b in enumerate(seen)] for i, a in enumerate(seen)]
    w = _solve(k, [[s.score - 100, 225 * s.link] for s in seen])
    mean = 100 + sum(225 * s.link * x[0] for s, x in zip(seen, w))
    var = 225 - sum(225 * s.link * x[1] for s, x in zip(seen, w))
    return mean, math.sqrt(max(1.0, var))


def _skill(drill: str) -> dict:
    """What a drill measures besides IQ: partly its group's knack, partly its own."""
    rest = 15 * math.sqrt(1 - NORMS[drill][2] ** 2)
    return {"group " + DRILLS[drill].group: rest * math.sqrt(.35), "skill " + drill: rest * math.sqrt(.65), "drills off": DRILLS_OFF}


def evidence(runs: list[dict], cuts: "dict | None" = None) -> list[Seen]:
    cuts, out = cuts or {}, []
    runs = sorted(runs, key=lambda r: r["ts"])
    # ---- IQ-style tests
    for k, r in enumerate(r for r in runs if r["mode"] == "iq" and r["detail"].get("right")):
        d = r["detail"]
        hards = [p["hard"] for p in iq.paper(r["seed"], d.get("form", 1))] if r.get("seed") else None
        e = iq.estimate([c == "1" for c in d["right"]], hards)
        out.append(Seen("IQ-style tests", e["seen"] - PRACTICE[min(k, 3)], iq.WHOLE, {"matrices": 15 * math.sqrt(1 - iq.WHOLE ** 2), "test off": TEST_OFF}, e["noise"]))
    # ---- drills
    for d, (_, spread, link) in NORMS.items():
        rs = [r for r in runs if r["drill"] == d and r["mode"] == "practice" and r["level"] is not None and r["ts"] >= cuts.get(d, 0)]
        if len(rs) < 2:
            continue
        lv = statistics.fmean(r["level"] for r in rs[1:][-4:])
        every = sum(r["drill"] == d and r["mode"] in ("practice", "gauntlet") for r in runs)
        score = 100 + 15 * (lv - expected(d, every)) / spread
        out.append(Seen(DRILLS[d].group + " drills", score, link, {**_skill(d), "norm " + d: EACH_OFF}, 15 * 5 / spread / math.sqrt(min(len(rs) - 1, 4))))
    # ---- challenges: the first few tries, before they've been drilled
    by: dict = {}
    for r in runs:
        if r["mode"] == "challenge" and r["score"] is not None:
            by.setdefault(r["key"], []).append(r)
    for c in CHALLENGES:
        rs, d = by.get(c.id, [])[:3], c.legs[0][0]
        if not rs or c.kind == "block" or c.id != GAUNTLET.id and d not in NORMS:
            continue
        got = statistics.fmean(r["score"] for r in rs)
        if c.kind == "gauntlet":
            link, shared, score = .55, {"drills off": DRILLS_OFF, "mixed": 10.0}, 100 + 15 * (got / len(c.legs) - 85) / 35
        elif c.kind == "climb":                                # up four levels for each right answer, until three misses
            link, shared, score = NORMS[d][2], _skill(d), 100 + 15 * (4 * got - 4 - NORMS[d][0] - 6) / (NORMS[d][1] * 1.3)
        else:
            link, shared, score = NORMS[d][2], _skill(d), 100 + 15 * (100 * got / DRILLS[d].par - 85) / 35
        out.append(Seen("Challenges", score, link, {**shared, "norm " + c.id: EACH_OFF + 3}, 8 / math.sqrt(len(rs))))
    daily = list({r["key"]: r for r in reversed(runs) if r["mode"] == "daily" and r["score"] is not None}.values())[-10:]
    if daily:
        out.append(Seen("Challenges", 100 + 15 * (statistics.fmean(r["score"] for r in daily) / 3 - 85) / 35, .5,
                        {"drills off": DRILLS_OFF, "mixed": 9.0, "norm daily": EACH_OFF}, 10 / math.sqrt(len(daily))))
    return out


def overall(runs: list[dict], cuts=None) -> dict:
    """{"mean", "sd", "parts": [(source, pieces, mean, sd on its own)]}"""
    seen = evidence(runs, cuts)
    mean, sd = combine(seen)
    names = list(dict.fromkeys(s.source for s in seen))
    parts = []
    for n in names:
        mine = [s for s in seen if s.source == n]
        parts.append((n, len(mine), *combine(mine)))
    return {"mean": mean, "sd": sd, "parts": parts, "pieces": len(seen)}


def history(runs: list[dict], cuts=None, most=24) -> list[tuple[float, float, float]]:
    """[(ts, mean, sd)]: what the estimate would have been after each run that could change it, thinned out."""
    ts = [r["ts"] for r in sorted(runs, key=lambda r: r["ts"]) if r["mode"] in ("iq", "practice", "challenge", "daily")]
    if len(ts) > most:
        ts = [ts[round(i * (len(ts) - 1) / (most - 1))] for i in range(most)]
    out = []
    for t in dict.fromkeys(ts):
        e = overall([r for r in runs if r["ts"] <= t], cuts)
        if e["pieces"]:
            out.append((t, e["mean"], e["sd"]))
    return out
