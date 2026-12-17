"""Challenges never change, so a PR from today can be compared with one from next year.
Change a number here and you must change the id too."""
from __future__ import annotations

from dataclasses import dataclass, field

from .drills import DRILLS, TRAINING
from .training import daily_plan, daily_seed


@dataclass(frozen=True)
class Challenge:
    id: str
    name: str
    blurb: str
    legs: tuple = field(default=())          # (drill id, level, seconds)
    kind: str = "sprint"                     # sprint | climb | block | gauntlet
    lower_better: bool = False

    def fmt(self, score) -> str:
        if score is None:
            return "–"
        if self.kind == "block":
            return f"{score:.0f} ms" if self.lower_better else f"{score:.0f}%"
        if self.kind == "climb":
            return f"{score:.0f} cleared"
        return f"{score:.0f}" if self.kind == "gauntlet" else f"{score:.0f} points"


GAUNTLET = Challenge("gauntlet-3", "The Gauntlet", "Five drills, one minute each, one score.", kind="gauntlet", legs=(
    ("ufov", 40, 60), ("relational", 30, 60), ("switch", 36, 60), ("rotation", 30, 60), ("flaws", 30, 60)))

CHALLENGES: list[Challenge] = [GAUNTLET]
for d in TRAINING:
    if d.sprintable:
        CHALLENGES.append(Challenge(f"{d.id}-sprint-{d.rev}", "Sprint", "As many as you can in 60 seconds. Guessing costs points.", ((d.id, 36, 60),)))
    if d.climbable:
        CHALLENGES.append(Challenge(f"{d.id}-climb-{d.rev}", "Climb", "Harder with every one you get. Three misses and it's over.", ((d.id, 6, 0),), "climb"))
for n in (2, 3, 4, 5):
    CHALLENGES.append(Challenge(f"nback-{n}-1", f"{n}-back", f"One block at exactly {n}-back. Share of matches caught cleanly.", (("nback", (n - 1) * 12, 1),), "block"))
CHALLENGES.append(Challenge("stop-1", "Brake test", "Two minutes. How fast can you cancel a move?", (("stop", 40, 120),), "block", True))
BY_ID = {c.id: c for c in CHALLENGES}

# what can be fair for everyone: no sound needed, nothing that depends on how long you've trained
DAILY_POOL = [d.id for d in TRAINING if d.id in ("ufov", "mot", "span", "switch", "stroop", "relational", "logic", "flaws",
                                                "assume", "rotation", "folding", "colour", "interval")]


def daily(day=None) -> Challenge:
    return Challenge(daily_seed(day), "Daily", "", tuple((d, 34, 60) for d in daily_plan(day, DAILY_POOL)), "gauntlet")


def leg_points(drill_id: str, result: dict) -> float:
    """100 = a solid minute at the fixed level, whatever the drill."""
    return 100 * result["net"] / DRILLS[drill_id].par


def score(ch: Challenge, results: list[dict]) -> "float | None":
    if ch.kind == "climb":
        return float(results[0]["correct"])
    if ch.kind == "block":
        return results[0]["value"] if ch.lower_better else round(results[0]["acc"] * 100, 1)
    if ch.kind == "gauntlet":
        return round(sum(leg_points(l[0], r) for l, r in zip(ch.legs, results)))
    return round(results[0]["net"], 1)
