import json
import random
import time

import pytest

from saltus import training as tr
from saltus.friends import COLS, Friends
from saltus.store import Store

DAY = 86400


def run(store, **k):
    d = dict(drill="mot", mode="practice", level=20.0, value=3.4, score=5.0, trials=10, correct=8, hz=500.0, seconds=90.0)
    d.update(k)
    return store.add_run(**d)


def test_staircase_settles_near_80_percent():
    r = random.Random(0)
    s = tr.Staircase(5, hunting=True)
    got = []
    for i in range(4000):
        ok = r.random() < 1 / (1 + 2.718 ** ((s.level - 50) / 6))        # someone whose skill is about 50
        s.record(ok)
        got.append(ok)
    assert 0.77 < sum(got[500:]) / 3500 < 0.83


def test_struggle_matches_its_definition():
    now = time.time()
    mk = lambda ls: [(now - (len(ls) - i) * 3600, x) for i, x in enumerate(ls)]     # noqa: E731
    assert tr.struggle(mk([30, 30, 30, 30])) is None
    assert tr.struggle(mk([40] * 10 + [25] * 3)) > 1
    assert tr.struggle(mk([30, 32, 34, 36, 38, 40])) < 0
    assert tr.struggle([(now - 60 * DAY, 90)] * 20 + mk([30] * 6)) == 0       # old runs don't count


def test_go_mix_and_no_repeats():
    now = time.time()
    stats = {f"d{i}": {"struggle": 0.0, "last_ts": now - i * DAY} for i in range(12)}
    stats["d1"]["struggle"] = 1.5
    r, last, why, picks = random.Random(1), None, [], []
    for _ in range(4000):
        d, w = tr.pick(stats, last, r, now)
        assert d != last
        picks.append(d); why.append(w); last = d
    assert 0.3 < picks.count("d1") / 4000 < 0.55
    assert set(picks) == set(stats)
    assert why.count("not done lately") > 800


def test_daily_seed_is_stable():
    import datetime as dt
    from saltus.challenges import daily
    d = dt.date(2027, 1, 2)
    assert daily(d).legs == daily(d).legs and len({x[0] for x in daily(d).legs}) == 3
    assert tr.rng_for("a", 3).random() == tr.rng_for("a", 3).random()


def test_prs_are_per_device(tmp_path):
    s = Store(tmp_path / "a.db")
    s.set("device_name", "desk")
    run(s, mode="challenge", key="x", score=10)
    run(s, mode="challenge", key="x", score=12)
    run(s, mode="challenge", key="x", score=99, device="laptop")
    assert s.best("x")["score"] == 12 and s.best("x", True)["score"] == 10
    s.rename_device("rig")
    assert s.best("x")["score"] == 12 and set(s.devices()) == {"rig", "laptop"}


def test_export_import(tmp_path):
    a, b = Store(tmp_path / "a.db"), Store(tmp_path / "b.db")
    run(a); run(a, detail={"k": 1})
    a.export_json(tmp_path / "x.json")
    assert b.import_json(tmp_path / "x.json") == 2 and b.import_json(tmp_path / "x.json") == 0
    (tmp_path / "bad.json").write_text("{}")
    with pytest.raises(ValueError):
        b.import_json(tmp_path / "bad.json")


@pytest.fixture
def trio(tmp_path):
    share = tmp_path / "share"
    out = []
    for name, dev in (("mrtw", "true-larp"), ("apple", "box"), ("mrtw", "framework")):
        s = Store(tmp_path / f"{name}-{dev}.db")
        s.set("device_name", dev); s.set("player_name", name); s.set("friends_folder", str(share))
        out.append((s, Friends(s)))
    return share, out


def test_friend_boards(trio):
    share, ((s1, f1), (s2, f2), (s3, f3)) = trio
    run(s1, mode="challenge", key="c", score=10)
    run(s3, mode="challenge", key="c", score=30, hz=165.0)
    run(s2, mode="challenge", key="c", score=20)
    run(s2, mode="daily", key="d", score=5, ts=100.0); run(s2, mode="daily", key="d", score=50, ts=200.0)
    for f in (f1, f2, f3):
        f.publish()
    assert sorted(p.name for p in share.iterdir()) == ["apple.box.json", "mrtw.framework.json", "mrtw.true-larp.json"]
    # a friend sees one row for mrtw, with the device the best score came from
    f2.refresh()
    b = f2.board("challenge", "c")
    assert [(r["name"], r["score"], r["device"]) for r in b] == [("mrtw", 30, "framework"), ("apple", 20, "box")]
    assert [r["score"] for r in f2.board("challenge", "c", lower_better=True)] == [10, 20]
    # only the first daily counts
    f1.refresh()
    assert f1.board("daily", "d")[0]["score"] == 5
    # my other computer isn't merged until I say it's mine
    assert len(s1.runs()) == 1 and f1.same_name() == ["mrtw.framework.json"]
    f1.link("mrtw.framework.json", True)
    assert len(s1.runs()) == 2 and f1.same_name() == []
    assert [r["name"] for r in f1.board("challenge", "c")] == ["mrtw", "apple"]
    # and publishing still only writes this device's own runs
    f1.publish()
    assert len(json.loads((share / "mrtw.true-larp.json").read_text())["runs"]) == 1
    # renaming takes the old file away
    s1.set("player_name", "m r/t..w"); f1.publish()
    assert (share / "m_rtw.true-larp.json").exists() and not (share / "mrtw.true-larp.json").exists()


def test_bad_friend_files_are_ignored(trio):
    share, ((s1, f1), *_rest) = trio
    f1.publish()
    good = ["i", time.time(), "d", "mot", "challenge", "c", 1, 1, 7, 1, 1, 1, 60, 1]
    (share / "junk.x.json").write_text("not json")
    (share / "list.x.json").write_text("[1,2]")
    (share / "eve.x.sync-conflict-20270101.json").write_text("{}")
    bad = [good[:3], dict(), good[:8] + ["9"] + good[9:], ["i", 9e12] + good[2:], good[:8] + [float("nan")] + good[9:]]
    (share / "eve.x.json").write_text(json.dumps({"saltus": 1, "name": "eve", "device": "x", "cols": COLS, "runs": bad + [good]}))
    f1.refresh()
    assert len(f1.problems) == 2
    assert [r["score"] for r in f1.board("challenge", "c")] == [7]
    assert s1.runs() == []


def _gif(path, frames=3):
    """A tiny animated gif, written by hand so the tests need nothing beyond Python."""
    out = bytearray(b"GIF89a\x01\x00\x01\x00\xf0\x00\x00" + bytes((40, 90, 200, 230, 120, 60)))
    out += b"\x21\xff\x0bNETSCAPE2.0\x03\x01\x00\x00\x00"
    for i in range(frames):
        out += b"\x21\xf9\x04\x00\x08\x00\x00\x00"                     # 80 ms
        out += b"\x2c\x00\x00\x00\x00\x01\x00\x01\x00\x00"
        out += b"\x02\x02\x44\x01\x00" if i % 2 == 0 else b"\x02\x02\x4c\x01\x00"
    out += b"\x3b"
    path.write_bytes(bytes(out))
    return path


def test_profile_pictures_travel_with_the_file(trio, tmp_path):
    share, ((s1, f1), (s2, f2), _) = trio
    run(s1, mode="challenge", key="c", score=10)
    s1.set("avatar", str(_gif(tmp_path / "me.gif")))
    f1.publish()
    assert (share / "mrtw.true-larp.avatar.gif").read_bytes() == (tmp_path / "me.gif").read_bytes()
    f2.refresh()
    assert f2.board("challenge", "c")[0]["avatar"] == share / "mrtw.true-larp.avatar.gif"
    assert f1.board("challenge", "c")[0]["avatar"] == tmp_path / "me.gif"        # mine, straight from where I keep it
    # a different kind of picture replaces the old one; none takes it away
    (tmp_path / "me.png").write_bytes(b"\x89PNG\r\n\x1a\n not checked here")
    s1.set("avatar", str(tmp_path / "me.png")); f1.publish()
    assert not (share / "mrtw.true-larp.avatar.gif").exists() and (share / "mrtw.true-larp.avatar.png").exists()
    s1.set("avatar", ""); f1.publish()
    assert not list(share.glob("*.avatar.*"))
    f2.refresh()
    assert f2.board("challenge", "c")[0]["avatar"] is None
    # renaming moves the picture too
    s1.set("avatar", str(tmp_path / "me.png")); f1.publish()
    s1.set("player_name", "max2"); f1.publish()
    assert [p.name for p in share.glob("*.avatar.*")] == ["max2.true-larp.avatar.png"]


def test_a_friend_file_cant_point_at_other_pictures(trio, tmp_path):
    share, ((s1, f1), (s2, f2), _) = trio
    f2.publish()
    (tmp_path / "secret.png").write_bytes(b"x")
    _gif(share / "mrtw.true-larp.avatar.gif")
    (share / "huge.avatar.png").write_bytes(b"0")
    for bad in ("../secret.png", str(tmp_path / "secret.png"), "apple.box.avatar.gif", "huge.avatar.png", "mrtw.true-larp.avatar.gif/../x", 5):
        d = json.loads((share / "apple.box.json").read_text())
        d["avatar"] = bad
        (share / "apple.box.json").write_text(json.dumps(d))
        f1.refresh()
        assert f1.files["apple.box.json"]["avatar"] is None, bad
    big = share / "apple.box.avatar.png"
    big.write_bytes(b"0" * 12_000_001)
    d["avatar"] = big.name
    (share / "apple.box.json").write_text(json.dumps(d) + " ")
    f1.refresh()
    assert f1.files["apple.box.json"]["avatar"] is None


def test_descriptions_are_shared_and_kept_tidy(trio):
    share, ((s1, f1), (s2, f2), _) = trio
    s1.set("description", "climbs  things\nand trains\u202e here")
    f1.publish()
    f2.refresh()
    assert f2.files["mrtw.true-larp.json"]["description"] == "climbs things and trains here"
    d = json.loads((share / "mrtw.true-larp.json").read_text())
    for bad, want in ((5, ""), (None, ""), ("x" * 500, "x" * 160), ("a\x00b\tc", "a b c")):
        d["description"] = bad
        (share / "mrtw.true-larp.json").write_text(json.dumps(d) + " " * len(str(bad)))
        f2.refresh()
        assert f2.files["mrtw.true-larp.json"]["description"] == want
