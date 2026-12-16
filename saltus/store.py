"""Everything Saltus remembers, in one SQLite file (~/.local/share/saltus/saltus.db).

Levels run from 0 upwards and HIGHER IS ALWAYS HARDER, whatever the drill.  Charts show the
drill's natural unit instead (ms, items, n), which is stored next to the level as ``value``.
"""
from __future__ import annotations

import csv
import json
import os
import platform
import sqlite3
import time
import uuid
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs(
  id TEXT PRIMARY KEY, ts REAL, device TEXT, drill TEXT, mode TEXT, key TEXT DEFAULT '',
  level REAL, value REAL, score REAL, trials INTEGER, correct INTEGER, rt_ms REAL, hz REAL,
  seconds REAL, seed TEXT, detail TEXT);
CREATE INDEX IF NOT EXISTS runs_drill ON runs(drill, mode, ts);
CREATE TABLE IF NOT EXISTS levels(device TEXT, drill TEXT, level REAL, PRIMARY KEY(device, drill));
CREATE TABLE IF NOT EXISTS used(kind TEXT, piece TEXT, n INTEGER, PRIMARY KEY(kind, piece));
CREATE TABLE IF NOT EXISTS texts(hash TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS phrasing(ts REAL, drill TEXT, label TEXT, uses INTEGER, correct INTEGER);
CREATE TABLE IF NOT EXISTS kv(k TEXT PRIMARY KEY, v TEXT);
"""
RUN_COLS = ("id ts device drill mode key level value score trials correct rt_ms hz seconds seed detail").split()


def data_dir() -> Path:
    base = os.environ.get("SALTUS_DATA") or os.path.join(
        os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "saltus")
    p = Path(base)
    p.mkdir(parents=True, exist_ok=True)
    return p


class Store:
    def __init__(self, path: "str | Path | None" = None):
        self.db = sqlite3.connect(str(path or data_dir() / "saltus.db"))
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript(SCHEMA)

    # ---- settings
    def get(self, k: str, default=None):
        r = self.db.execute("SELECT v FROM kv WHERE k=?", (k,)).fetchone()
        return json.loads(r[0]) if r else default

    def set(self, k: str, v) -> None:
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO kv VALUES(?,?)", (k, json.dumps(v)))

    @property
    def device(self) -> str:
        return self.get("device_name") or platform.node() or "this computer"

    def rename_device(self, new: str) -> None:
        old, new = self.device, new.strip()
        if not new or new == old:
            return
        with self.db:
            self.db.execute("UPDATE runs SET device=? WHERE device=?", (new, old))
            self.db.execute("UPDATE OR REPLACE levels SET device=? WHERE device=?", (new, old))
        self.set("device_name", new)

    def devices(self) -> list[str]:
        got = [r[0] for r in self.db.execute("SELECT DISTINCT device FROM runs ORDER BY device")]
        return got if self.device in got else [self.device] + got

    # ---- levels
    def level(self, drill: str, default: float) -> float:
        r = self.db.execute("SELECT level FROM levels WHERE device=? AND drill=?", (self.device, drill)).fetchone()
        if r:
            return r[0]
        # first time on this device: start a little under the best level known elsewhere
        r = self.db.execute("SELECT MAX(level) FROM levels WHERE drill=?", (drill,)).fetchone()
        return max(default, r[0] - 10) if r and r[0] is not None else default

    def set_level(self, drill: str, level: float) -> None:
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO levels VALUES(?,?,?)", (self.device, drill, level))

    # ---- runs
    def add_run(self, **r) -> dict:
        r.setdefault("id", uuid.uuid4().hex)
        r.setdefault("ts", time.time())
        r.setdefault("device", self.device)
        r["detail"] = json.dumps(r.get("detail") or {})
        row = {c: r.get(c) for c in RUN_COLS}
        row["key"] = row["key"] or ""
        with self.db:
            self.db.execute(f"INSERT INTO runs({','.join(RUN_COLS)}) VALUES({','.join('?' * len(RUN_COLS))})",
                            [row[c] for c in RUN_COLS])
        return row

    def runs(self, drill=None, modes=None, key=None, device=None, since=None) -> list[dict]:
        q, a = "SELECT * FROM runs WHERE 1", []
        if drill is not None:
            q += " AND drill=?"; a.append(drill)
        if modes:
            q += f" AND mode IN ({','.join('?' * len(modes))})"; a += list(modes)
        if key is not None:
            q += " AND key=?"; a.append(key)
        if device:
            q += " AND device=?"; a.append(device)
        if since:
            q += " AND ts>=?"; a.append(since)
        out = []
        for r in self.db.execute(q + " ORDER BY ts", a):
            d = dict(r)
            d["detail"] = json.loads(d["detail"] or "{}")
            out.append(d)
        return out

    def best(self, key: str, lower_better=False, device=None) -> "dict | None":
        rs = [r for r in self.runs(modes=("challenge",), key=key, device=device or self.device) if r["score"] is not None]
        if not rs:
            return None
        return min(rs, key=lambda r: r["score"]) if lower_better else max(rs, key=lambda r: r["score"])

    # ---- phrasing memory: what keeps the reasoning drills from repeating themselves
    def uses(self, kind: str) -> dict[str, int]:
        return {r[0]: r[1] for r in self.db.execute("SELECT piece,n FROM used WHERE kind=?", (kind,))}

    def use(self, kind: str, piece: str) -> None:
        with self.db:
            self.db.execute("INSERT INTO used VALUES(?,?,1) ON CONFLICT(kind,piece) DO UPDATE SET n=n+1", (kind, piece))

    def text_seen(self, h: str) -> bool:
        return self.db.execute("SELECT 1 FROM texts WHERE hash=?", (h,)).fetchone() is not None

    def add_text(self, h: str) -> None:
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO texts VALUES(?)", (h,))

    def log_phrasing(self, drill: str, label: str, uses: int, correct: bool) -> None:
        with self.db:
            self.db.execute("INSERT INTO phrasing VALUES(?,?,?,?,?)", (time.time(), drill, label, uses, int(correct)))

    def phrasing_gap(self, drill: str, days: float = 60) -> dict:
        """Accuracy on wordings met for the first time vs ones met 3+ times (last ``days`` days)."""
        out = {}
        for name, cond in (("new", "uses=0"), ("familiar", "uses>=3")):
            n, c = self.db.execute(f"SELECT COUNT(*), COALESCE(SUM(correct),0) FROM phrasing WHERE drill=? AND {cond} "
                                   "AND ts>=?", (drill, time.time() - days * 86400)).fetchone()
            out[name] = (c, n)
        return out

    # ---- export / import (merge two machines)
    def export_json(self, path) -> int:
        rs = self.runs()
        Path(path).write_text(json.dumps({"saltus": 1, "runs": rs}, indent=1))
        return len(rs)

    def export_csv(self, path) -> int:
        rs = self.runs()
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(RUN_COLS)
            for r in rs:
                w.writerow([json.dumps(r[c]) if c == "detail" else r[c] for c in RUN_COLS])
        return len(rs)

    def import_json(self, path) -> int:
        data = json.loads(Path(path).read_text())
        if not isinstance(data, dict) or "saltus" not in data or not isinstance(data.get("runs"), list):
            raise ValueError("That isn't a Saltus export.")
        n = 0
        with self.db:
            for r in data["runs"]:
                row = [json.dumps(r.get(c) or {}) if c == "detail" else r.get(c) for c in RUN_COLS]
                n += self.db.execute(f"INSERT OR IGNORE INTO runs({','.join(RUN_COLS)}) "
                                     f"VALUES({','.join('?' * len(RUN_COLS))})", row).rowcount
        return n
