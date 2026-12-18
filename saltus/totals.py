"""One score for a set of related drills.  No Qt in here.

Every drill's level is climbed in the same steps, so levels can be added up, but averaging them outright
would mislead: trying a new drill at level 10 would sink the total though nothing got worse.  So a total is
built like a share index.  It starts at 100, and each run moves it by how much that drill changed, divided by
the number of drills in it.  A drill joining changes nothing; only getting better or worse does.

* A drill's first run only finds your level, so it isn't counted.  The second sets the starting point.
* Levels are smoothed, so one bad evening is a dip rather than a cliff.
* Runs inside the adaptive gauntlet come out lower, so they're only ever compared with each other.
* "Everything" averages the groups, not the drills, so five reasoning drills don't drown two vision ones."""
from __future__ import annotations

import datetime as dt
import time

from .drills import DRILLS, TRAINING

START, SMOOTH = 100.0, .4
GROUPS: dict[str, list[str]] = {}
for _d in TRAINING:
    GROUPS.setdefault(_d.group, []).append(_d.id)
SETS = {"all": ("Everything", [d.id for d in TRAINING]),
        "gaming": ("Gaming", ["ufov", "mot", "switch", "stop", "stroop", "interval", "rhythm"]),
        "debate": ("Debating", ["relational", "logic", "flaws", "assume", "dropped", "span"]),
        **{g.lower(): (g, ids) for g, ids in GROUPS.items()}}


class Index:
    def __init__(self):
        self.value, self.members = START, set()

    def move(self, who, delta: float) -> None:
        self.members.add(who)
        self.value += delta / len(self.members)


def totals(runs: list[dict], which: str, cuts: "dict | None" = None) -> dict:
    """{"points": [(ts, {line: value})], "lines": [...], "runs": {drill: n}}.  The first line is "Total"."""
    cuts = cuts or {}
    ids = SETS[which][1]
    group = {i: DRILLS[i].group for i in ids}
    parts = {i: (group[i] if which == "all" else DRILLS[i].name) for i in ids}
    total, lines, level, modes, last, count, pts = Index(), {}, {}, {}, {}, dict.fromkeys(ids, 0), []
    for r in sorted((r for r in runs if r.get("drill") in group and r.get("mode") in ("practice", "gauntlet") and r.get("level") is not None), key=lambda r: r["ts"]):
        d, k = r["drill"], (r["drill"], r["mode"])
        count[d] += 1
        if k not in last:                              # finding your level
            last[k] = r["ts"]
            continue
        was = level.get(k)
        if was is None or last[k] < cuts.get(d, 0) <= r["ts"]:       # a starting point, or the drill itself was changed
            level[k], delta = r["level"], 0.0
        else:
            level[k] = was + SMOOTH * (r["level"] - was)
            delta = level[k] - was
        last[k] = r["ts"]
        modes.setdefault(d, set()).add(r["mode"])
        delta /= len(modes[d])                         # both modes improving is one improvement, not two
        line = lines.setdefault(parts[d], Index())
        before = line.value
        line.move(d, delta)
        total.move(parts[d], line.value - before)
        pts.append((r["ts"], {"Total": total.value, **{n: x.value for n, x in lines.items()}}, parts[d]))
    if len(pts) > 45:                                  # by then one point a day says it better
        days: dict = {}
        for ts, v, n in pts:
            day = dt.date.fromtimestamp(ts)
            days[day] = (ts, v, days.get(day, (0, 0, set()))[2] | {n})
        pts = list(days.values())
    else:
        pts = [(ts, v, {n}) for ts, v, n in pts]
    return {"points": pts, "lines": ["Total"] + [n for n in dict.fromkeys(parts.values()) if n in lines], "runs": count}


def cuts(store) -> dict:
    """When each drill last changed enough that levels from before don't compare with levels since."""
    had = store.get("drill_revs", {})
    now = {d.id: had[d.id] if had.get(d.id, [0])[0] == d.rev else [d.rev, 0 if d.id not in had and d.rev == 1 else time.time()] for d in TRAINING}
    if now != had:
        store.set("drill_revs", now)
    return {k: ts for k, (_, ts) in now.items()}
