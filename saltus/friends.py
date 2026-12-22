"""Friend leaderboards with no server: everyone's app writes one file into a shared folder, and
something else (Syncthing) keeps that folder the same on every computer.

  <folder>/<name>.<device>.json       only ever written by that person's app on that device
  <folder>/<name>.<device>.avatar.<ext>   their profile picture, if they chose one (a gif animates)

One writer per file means there's never a conflict to resolve.  Files from other people are read
into memory and checked field by field; nothing in them can touch your own history.  The exception
is a file you have marked as your own other computer ("linked"), whose runs are merged in."""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import time
from pathlib import Path

COLS = "id ts device drill mode key level value score trials correct rt_ms hz seconds".split()
TEXT = {"id", "device", "drill", "mode", "key"}
MAX_BYTES = 40_000_000
PICTURES = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp")
PICTURE_BYTES = 12_000_000


def safe(s: str) -> str:
    """A file-name-safe version of a name, the same on every system."""
    s = re.sub(r"[^\w\- ]+", "", s, flags=re.UNICODE).strip().replace(" ", "_")
    return s[:40] or "player"


def _clean_run(r) -> "dict | None":
    if not isinstance(r, list) or len(r) != len(COLS):
        return None
    out = {}
    for c, v in zip(COLS, r):
        if c in TEXT:
            if not isinstance(v, str) or len(v) > 80:
                return None
        elif v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)):
            return None
        out[c] = v
    if not out["ts"] or out["ts"] > time.time() + 2 * 86400:
        return None
    out["detail"] = {}
    return out


ABOUT = 160


def about(s) -> str:
    """A profile description: plain text on one line, nothing hidden in it, and short."""
    if not isinstance(s, str):
        return ""
    s = "".join(c if c.isprintable() else " " for c in s)
    s = re.sub(r"[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]", "", s)
    return " ".join(s.split())[:ABOUT]


def _their_picture(p: Path, av) -> "Path | None":
    """Only a picture named after their own file, in the folder itself, of a sensible kind and size."""
    if not isinstance(av, str) or not av.startswith(p.stem + ".avatar.") or "/" in av or "\\" in av:
        return None
    q = p.with_name(av)
    try:
        return q if q.suffix.lower() in PICTURES and q.is_file() and not q.is_symlink() and q.stat().st_size <= PICTURE_BYTES else None
    except OSError:
        return None


class Friends:
    def __init__(self, store):
        self.store = store
        self.files: dict[str, dict] = {}            # file name -> {"mtime", "name", "device", "updated", "runs"}
        self.problems: list[str] = []
        self.faces: dict = {}

    @property
    def folder(self) -> "Path | None":
        f = self.store.get("friends_folder")
        return Path(f).expanduser() if f else None

    @property
    def name(self) -> str:
        return (self.store.get("player_name") or "").strip()

    @property
    def description(self) -> str:
        return about(self.store.get("description") or "")

    @property
    def ready(self) -> bool:
        return bool(self.name and self.folder)

    def my_file(self) -> str:
        return f"{safe(self.name)}.{safe(self.store.device)}.json"

    # ---- writing mine
    def publish(self) -> "Path | None":
        if not self.ready:
            return None
        self.folder.mkdir(parents=True, exist_ok=True)
        shares_iq = bool(self.store.get("share_iq", False))
        shares_rest = bool(self.store.get("share_rest", False))
        rows = [[r[c] for c in COLS] for r in self.store.runs(device=self.store.device) if (r["mode"] != "rest" or shares_rest) and (r["mode"] != "iq" or shares_iq)]
        path = self.folder / self.my_file()
        data = {"saltus": 1, "name": self.name, "device": self.store.device, "updated": time.time(), "cols": COLS, "runs": rows,
                "avatar": self._publish_picture(path), "description": self.description}
        # Syncthing skips its own temporary-file names, so a half-written file is never sent
        tmp = self.folder / f".syncthing.{path.name}.tmp"
        tmp.write_text(json.dumps(data, separators=(",", ":")))
        os.replace(tmp, path)
        old = self.store.get("friends_last_file")
        if old and old != str(path):
            Path(old).unlink(missing_ok=True)       # renamed: take the old one away
            for o in Path(old).parent.glob(Path(old).stem + ".avatar.*"):
                o.unlink(missing_ok=True)
        self.store.set("friends_last_file", str(path))
        return path

    def picture(self) -> "Path | None":
        """The picture I chose, if it's still there and fit to share."""
        a = self.store.get("avatar") or ""
        p = Path(a).expanduser() if a else None
        try:
            return p if p and p.suffix.lower() in PICTURES and p.is_file() and p.stat().st_size <= PICTURE_BYTES else None
        except OSError:
            return None

    def _publish_picture(self, path: Path) -> str:
        src = self.picture()
        dst = path.with_name(path.stem + ".avatar" + src.suffix.lower()) if src else None
        for o in path.parent.glob(path.stem + ".avatar.*"):
            if o != dst:
                o.unlink(missing_ok=True)
        if not src:
            return ""
        try:
            if src.resolve() != dst.resolve() and (not dst.exists() or dst.read_bytes() != src.read_bytes()):
                tmp = path.parent / f".syncthing.{dst.name}.tmp"
                shutil.copyfile(src, tmp)
                os.replace(tmp, dst)
        except OSError:
            return ""
        return dst.name

    # ---- reading everyone's
    def refresh(self) -> bool:
        """Re-read files that changed.  True if anything did."""
        if not self.folder or not self.folder.is_dir():
            changed, self.files = bool(self.files), {}
            return changed
        seen, changed, self.problems = set(), False, []
        for p in sorted(self.folder.glob("*.json")):
            if ".sync-conflict-" in p.name or p.name.startswith(".") or (self.name and p.name == self.my_file()):
                continue
            try:
                st = p.stat()
                seen.add(p.name)
                had = self.files.get(p.name)
                if had and had["mtime"] == st.st_mtime_ns:
                    continue
                if st.st_size > MAX_BYTES:
                    raise ValueError("too big")
                self.files[p.name] = self._read(p, st.st_mtime_ns)
                changed = True
                if p.name in self.linked:
                    self.store_linked(self.files[p.name])
            except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError) as e:
                self.problems.append(f"{p.name}: {e}")
                seen.discard(p.name)
        for gone in set(self.files) - seen:
            del self.files[gone]
            changed = True
        return changed

    @staticmethod
    def _read(p: Path, mtime) -> dict:
        d = json.loads(p.read_text())
        if not isinstance(d, dict) or d.get("saltus") != 1 or d.get("cols") != COLS:
            raise ValueError("not a Saltus file, or from a different version")
        name, device = d["name"], d["device"]
        if not (isinstance(name, str) and name.strip() and isinstance(device, str)):
            raise ValueError("no name in it")
        runs = [r for r in map(_clean_run, d["runs"]) if r]
        return {"mtime": mtime, "name": name.strip()[:40], "device": device[:40], "updated": float(d.get("updated") or 0), "runs": runs,
                "avatar": _their_picture(p, d.get("avatar")), "description": about(d.get("description"))}

    # ---- my own other computers
    @property
    def linked(self) -> list[str]:
        return self.store.get("friends_linked", [])

    def same_name(self) -> list[str]:
        """Files using my name that I haven't said are mine."""
        me = self.name.casefold()
        ignored = self.store.get("friends_not_me", [])
        return [f for f, d in self.files.items() if d["name"].casefold() == me and f not in self.linked and f not in ignored]

    def link(self, file: str, mine: bool) -> None:
        k = "friends_linked" if mine else "friends_not_me"
        self.store.set(k, sorted(set(self.store.get(k, [])) | {file}))
        if mine:
            self.store_linked(self.files[file])

    def store_linked(self, d: dict) -> None:
        mine = self.store.device
        with self.store.db:
            for r in d["runs"]:
                if r["device"] != mine:
                    self.store.db.execute(f"INSERT OR IGNORE INTO runs({','.join(COLS)},detail) VALUES({','.join('?' * len(COLS))},'{{}}')",
                                          [r[c] for c in COLS])

    # ---- people and boards
    def people(self) -> dict[str, list[dict]]:
        """name -> runs, mine first.  One person's computers are merged under their name.  ``faces``: name -> picture."""
        out: dict[str, list] = {self.name or "You": self.store.runs()}
        self.faces: dict[str, "Path | None"] = {self.name or "You": self.picture()}
        for f, d in sorted(self.files.items()):
            if f in self.linked:
                continue
            n = d["name"]
            if n.casefold() == (self.name or "").casefold():
                n = f"{n} ({d['device']})"
            else:
                n = next((x for x in out if x.casefold() == n.casefold()), n)
            out.setdefault(n, []).extend(d["runs"])
            if d.get("avatar") and not self.faces.get(n):
                self.faces[n] = d["avatar"]
        return out

    def board(self, mode: str, key: str = "", drill: str = "", lower_better=False) -> list[dict]:
        """Best first: [{name, score, device, hz, ts}]."""
        rows = []
        everyone = self.people()
        for name, runs in everyone.items():
            if mode == "rest":
                rs = [r for r in runs if r["mode"] == "rest" and r["ts"] > time.time() - 7 * 86400]
                if not rs:
                    continue
                r = dict(rs[-1], score=sum(r["seconds"] or 0 for r in rs) / 60, hz=None)
            elif mode == "level":
                rs = sorted((r for r in runs if r["drill"] == drill and r["mode"] == "practice" and r["level"] is not None), key=lambda r: r["ts"])
                if not rs:
                    continue
                last = rs[-3:]
                r = dict(last[-1], score=sum(x["level"] for x in last) / len(last))
            else:
                rs = [r for r in runs if r["mode"] == mode and r["key"] == key and r["score"] is not None]
                if not rs:
                    continue
                if mode == "daily":
                    r = min(rs, key=lambda r: r["ts"])        # the first try is the one that counts
                else:
                    r = (min if lower_better else max)(rs, key=lambda r: r["score"])
            rows.append({"name": name, "score": r["score"], "device": r["device"], "hz": r["hz"], "ts": r["ts"], "avatar": self.faces.get(name)})
        return sorted(rows, key=lambda r: (r["score"] if lower_better else -r["score"], r["ts"]))
