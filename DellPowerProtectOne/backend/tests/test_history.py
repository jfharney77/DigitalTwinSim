"""TI-087: the history on the shelf after a retention change."""

from __future__ import annotations

from fastapi.testclient import TestClient

import app.history as h
from app.main import app
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)


def test_the_module_is_pure():
    assert_engine_is_pure(h)


def test_thirty_copies_and_thirty_days_until_day_thirty():
    for day in range(31):
        assert (len(h.copies_on(day)), h.oldest_age(day)) == (30, 30), day


def test_day_forty_five_and_day_sixty_onward():
    assert (len(h.copies_on(45)), h.oldest_age(45)) == (45, 45)
    for day in range(60, h.HORIZON + 1):
        assert (len(h.copies_on(day)), h.oldest_age(day)) == (60, 60), day


def test_oldest_age_follows_the_formula():
    for day in range(h.HORIZON + 1):
        assert h.oldest_age(day) == max(30, min(day, 60)), day


def test_no_copy_outlives_the_rule_it_was_written_under():
    for old, new in ((30, 60), (60, 30)):
        for day in range(h.HORIZON + 1):
            for c in h.copies_on(day, old, new):
                assert c.age <= c.written_days == c.kept_days
                assert c.rule == ("old" if c.age > day else "new")


def test_extending_the_copies_halves_the_wait_and_revives_nothing():
    assert h.first_day_met() == 60
    assert h.first_day_met(extend_existing=True) == 30
    # On the day of the edit nothing older than 30 days exists to extend.
    assert h.copies_on(0, extend_existing=True)[-1].age == 30
    for day in range(31):
        copies = h.copies_on(day, extend_existing=True)
        assert (len(copies), copies[-1].age) == (30 + day, 30 + day), day
    for day in range(h.HORIZON + 1):
        assert all(c.age <= c.kept_days for c in h.copies_on(day, extend_existing=True))


def test_the_reverse_edit_keeps_the_locked_copies():
    counts = [len(h.copies_on(d, 60, 30)) for d in range(h.HORIZON + 1)]
    assert counts[:31] == [60] * 31
    assert (counts[31], counts[45], counts[60]) == (59, 45, 30)
    assert set(counts[60:]) == {30}
    assert h.oldest_age(59, 60, 30) == 60 and h.oldest_age(60, 60, 30) == 30
    # Day 45: new copies to 30 days, locked ones from 46, nothing between.
    assert [(b.rule, b.from_age, b.to_age) for b in h.bands(h.copies_on(45, 60, 30))] == [
        ("new", 1, 30), ("old", 46, 60)]


def test_the_route_agrees_with_the_functions():
    body = client.get("/api/history").json()
    plans = {p["id"]: p for p in body["plans"]}
    assert [plans[i]["metDay"] for i in ("edit", "extend", "shorten")] == [60, 30, None]
    for plan in plans.values():
        for d in plan["days"]:
            copies = h.copies_on(d["day"], plan["oldDays"], plan["newDays"], plan["extendExisting"])
            assert d["count"] == len(copies) == sum(b["toAge"] - b["fromAge"] + 1 for b in d["bands"])
    assert "day 60" in body["stepSentence"]
    assert "Assumption" in body["note"]


def test_the_trace_is_untouched_by_the_route():
    before = client.get("/api/policy").content
    client.get("/api/history", params={"level": 1})
    assert client.get("/api/policy").content == before
