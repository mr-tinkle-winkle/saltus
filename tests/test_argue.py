import random
import re

import pytest

from saltus.argue import flaws as F, frames as fr, topics as T
from saltus.argue.bank import FORMS, Bank, entails, phrasing_counts, syllogism_valid
from saltus.store import Store


def test_checker():
    a, b = "+p", "+q"
    assert entails([("if", a, b), ("fact", a)], ("fact", b))
    assert not entails([("if", a, b), ("fact", b)], ("fact", a))
    assert syllogism_valid([("all", 0, 1), ("all", 1, 2)], ("all", 0, 2))
    assert not syllogism_valid([("all", 0, 1), ("some", 1, 2)], ("some", 0, 2))
    # every difficulty tier has both sound and unsound forms
    for tier in (1, 2, 3, 4):
        assert {entails(f[2], f[3]) for f in FORMS if f[1] == tier} == {True, False}


def test_at_least_200_phrasings_each():
    for name, n in phrasing_counts().items():
        assert max(n.values()) >= 250, name
        if "flawed" in n:
            assert n["flawed"] >= 250 and n["sound"] >= 200, name


def test_no_duplicate_lines():
    for lst in [v for v in vars(fr).values() if isinstance(v, list)] + [F.ANSWER, F.CASE, F.CLAIMS, F.REPLIES]:
        assert len(lst) == len(set(lst))
    for a, b in F.FLAWED.values():
        assert len(set(a)) == 16 and len(set(b)) == 16


@pytest.mark.parametrize("kind", ["logic", "flaw", "assumption"])
def test_never_repeats_and_is_well_formed(tmp_path, kind):
    store = Store(tmp_path / "s.db")
    bank = Bank(random.Random(4), store)
    seen, answers = set(), []
    for i in range(3000):
        it = getattr(bank, kind)(i % 80)
        bank.shown(it)
        assert it.text not in seen, "repeated text"
        seen.add(it.text)
        assert "{" not in it.text and ".." not in it.text and "  " not in it.text, it.text
        assert not re.search(r"[.!?] [a-z]", it.text.replace("i.e. ", "")), it.text
        assert len(set(it.options)) == len(it.options) and 0 <= it.answer < len(it.options)
        answers.append(it.answer)
    if kind == "logic":
        assert 0.42 < answers.count(0) / len(answers) < 0.58


def test_lines_are_spread_out(tmp_path):
    """A line can't come back until all the others of its kind have been used."""
    store = Store(tmp_path / "s.db")
    bank = Bank(random.Random(1), store)
    for _ in range(400):
        bank.shown(bank.flaw(50))
    for k in F.FLAWED:
        u = store.uses("setup-" + k)
        if u:
            full = [u.get(x, 0) for x in u] + [0] * (16 - len(u))
            assert max(full) - min(full) <= 1


def test_dropped():
    b = Bank(random.Random(2))
    for lv in (0, 30, 90):
        d = b.dropped(lv)
        assert len(d["replies"]) == len(d["points"]) - 1
        assert not any(T.TOPICS[[t["claim"].capitalize() for t in T.TOPICS].index(d["options"][d["missed"]].capitalize())]["rebut"].lower()
                       in r.lower() for r in d["replies"])


def test_daily_is_the_same_for_everyone():
    a, b = (Bank(random.Random("x")).flaw(40).text for _ in range(2))
    assert a == b


def test_every_fact_stands_on_its_own():
    """The logic should be the hard part, not working out what a sentence is talking about."""
    from saltus.argue.scenes import SCENES, negate
    facts = [c for s in SCENES for c in s]
    assert len(facts) == len(set(facts)) and all(len(s) == 5 for s in SCENES)
    for c in facts:
        assert negate(c) != c and len(re.findall(r"n't", negate(c))) == 1
        assert c.startswith("the ") and " still " not in c, c
    for t in T.TOPICS:                          # these get read before, or without, the claim they belong to
        for k in ("why", "rebut"):
            assert not re.match(r"(it|they|that|this|both|those)\b", t[k]), t[k]


def test_frames_mean_what_they_say():
    """Read a fixed set of wordings back into logic by their key words, as a guard on later edits."""
    for f in fr.COND_EASY + fr.COND_HARD + fr.BICOND + fr.OR_INCL + fr.OR_EXCL + fr.NOT_BOTH:
        low = f.lower()
        assert ("{p}" in low or "{np}" in low) and ("{q}" in low or "{nq}" in low), f
        assert "just in case" not in low and " holds" not in low, f
