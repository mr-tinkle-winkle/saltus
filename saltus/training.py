"""Adaptive difficulty, what Go picks next, seeds and scores.  No Qt in here."""
from __future__ import annotations

import datetime as dt
import hashlib
import random
import statistics
import time

TRAIN_MODES = ("practice", "gauntlet")


class Staircase:
    """Weighted up/down: a miss costs four times what a hit earns, so it settles where you get
    about 80% right.  Until the first miss the steps are bigger, to find your level quickly."""

    def __init__(self, level: float, adaptive=True, step=1.1, hunting=False):
        self.level = max(0.0, level)
        self.adaptive, self.step, self.hunting = adaptive, step, hunting
        self.history: list[float] = []

    def record(self, correct: bool) -> None:
        self.history.append(self.level)
        if not self.adaptive:
            return
        if correct:
            self.level += self.step * (3.5 if self.hunting else 1)
        else:
            self.level -= self.step * 4
            self.hunting = False
        self.level = max(0.0, self.level)

    @property
    def average(self) -> float:
        """The run's level: mean over its second half, once it has settled."""
        h = self.history
        return statistics.fmean(h[len(h) // 2:]) if h else self.level


def rng_for(seed, index) -> random.Random:
    """A trial's own generator, so a daily is the same for everyone however fast they go."""
    return random.Random(f"{seed}/{index}")


def daily_seed(day: "dt.date | None" = None) -> str:
    return "saltus-daily-" + (day or dt.date.today()).isoformat()


def daily_plan(day: "dt.date | None", pool: list[str], n=3) -> list[str]:
    r = random.Random(daily_seed(day))
    return r.sample(sorted(pool), n)


# ---------------------------------------------------------------- struggle + Go

MIN_RUNS = 5


def struggle(levels_with_ts: list[tuple[float, float]], now=None) -> "float | None":
    """(30-day average - last 3 runs) / usual variation.  About 1 or more = noticeably worse than
    normal for you.  None until there are enough runs to say."""
    now = now or time.time()
    recent = [(t, l) for t, l in levels_with_ts if t >= now - 30 * 86400]
    if len(recent) < MIN_RUNS:
        return None
    ls = [l for _, l in recent]
    spread = max(2.0, statistics.pstdev(ls))
    return (statistics.fmean(ls) - statistics.fmean(ls[-3:])) / spread


def pick(stats: dict[str, dict], last: "str | None" = None, rng=random, now=None, avoid=()) -> tuple[str, str]:
    """(drill, why).  50% something you're struggling with, 30% something you haven't done lately,
    20% anything -- and never the same drill twice in a row.

    stats: drill -> {"struggle": float | None, "last_ts": float | None}"""
    now = now or time.time()
    pool = {d: s for d, s in stats.items() if d != last and d not in avoid} or \
           {d: s for d, s in stats.items() if d != last} or dict(stats)
    roll = rng.random()
    weak = {d: s["struggle"] for d, s in pool.items() if (s["struggle"] or 0) > 0.3}
    if roll < 0.5 and weak:
        return rng.choices(list(weak), [w for w in weak.values()])[0], "below your usual"
    if roll < 0.8:
        never = [d for d, s in pool.items() if not s["last_ts"]]
        if never:
            return rng.choice(never), "not tried yet"
        oldest = sorted(pool, key=lambda d: pool[d]["last_ts"])[:3]
        days = (now - pool[oldest[0]]["last_ts"]) / 86400
        return rng.choice(oldest), "not done lately" if days >= 1 else "a change"
    return rng.choice(list(pool)), "picked at random"


def drill_stats(store, drill_ids) -> dict[str, dict]:
    out = {d: {"struggle": None, "last_ts": None, "n": 0} for d in drill_ids}
    by: dict[str, dict[str, list]] = {d: {} for d in drill_ids}
    for r in store.runs(modes=TRAIN_MODES, device=store.device):
        if r["drill"] in by and r["level"] is not None:
            by[r["drill"]].setdefault(r["mode"], []).append((r["ts"], r["level"]))
    for d, modes in by.items():
        allr = sorted(x for v in modes.values() for x in v)
        if allr:
            out[d]["last_ts"], out[d]["n"] = allr[-1][0], len(allr)
            # mixed runs come out lower, so they are never compared with focused ones
            out[d]["struggle"] = struggle(modes.get("practice", []))
    return out


# ---------------------------------------------------------------- scores

def net_score(correct: int, wrong: int, choices: int) -> float:
    """Right answers minus what guessing would have earned."""
    return max(0.0, correct - wrong / max(1, choices - 1))


def text_hash(s: str) -> str:
    return hashlib.sha1(s.encode()).hexdigest()[:16]
