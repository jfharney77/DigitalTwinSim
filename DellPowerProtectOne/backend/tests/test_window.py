"""DCI-179: the update-window planner."""

from __future__ import annotations

import random

from fastapi.testclient import TestClient

import app.window as wn
from app.engine import simulate
from app.main import app
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)
HOURLY, FOUR_HOURLY, DAILY = wn.POLICIES


def test_the_module_is_pure():
    assert_engine_is_pure(wn)


def test_the_three_row_table_comes_from_the_policy_list():
    total = sum(p.count for p in wn.POLICIES)
    plans = {p.id: p for p in wn.answer().plans}
    for plan, minute in (("scheduler", 80), ("store", 60)):
        row = plans[plan]
        assert (row.best_start, row.best_breached, row.best_interrupted) == (wn.clock(minute), 0, 0)
        # The worst start cuts off every policy at once, each counted once.
        assert (row.worst_breached, row.worst_interrupted) == (0, total)
    both = plans["both"]
    assert both.window_min == wn.SCHEDULER_MIN + wn.STORE_MIN == 75
    assert (both.best_start, both.best_breached, both.best_interrupted) == ("01:00", HOURLY.count, 0)
    assert (both.worst_breached, both.worst_interrupted) == (HOURLY.count, total)


def test_the_combined_window_has_no_free_start():
    assert all(sum(wn.cost(wn.POLICIES, s, 75)) >= HOURLY.count for s in range(wn.DAY_MIN))


def test_the_hourly_policy_hides_70_minutes_and_not_71():
    assert wn.invisible(HOURLY, 70)
    assert not wn.invisible(HOURLY, 71)
    assert wn.best_start([HOURLY], 70)[1:] == (0, 0)
    assert sum(wn.best_start([HOURLY], 71)[1:]) == HOURLY.count


def test_staggered_jobs_miss_231_and_a_quarter_times():
    assert wn.uniform_expectation(wn.POLICIES, 75) == 231.25
    # Spread evenly, even the scheduler's own window is not free.
    assert wn.uniform_expectation(wn.POLICIES, 45) == 75.0
    assert wn.uniform_expectation(wn.POLICIES, 30) == 0.0


def test_the_rule_agrees_with_an_exhaustive_search_on_random_policies():
    rng = random.Random(179)
    periods = [p for p in range(15, wn.DAY_MIN + 1) if wn.DAY_MIN % p == 0]
    seen = {True: 0, False: 0}
    for _ in range(200):
        T = rng.choice(periods)
        d = rng.randint(1, T)
        R = T + rng.randint(0, T)
        p = wn.Policy("r", 1, T, R, d, rng.randrange(T))
        W = max(1, R - d + rng.randint(-20, 20))
        free = sum(wn.best_start([p], W)[1:]) == 0
        assert free == wn.invisible(p, W), (p, W)
        seen[free] += 1
    assert min(seen.values()) > 40


def test_an_overlap_shortens_the_window_until_it_hides():
    assert wn.combined_window(45, 30, 5) == 70
    body = client.get("/api/update-window", params={"overlap_min": 5}).json()
    assert body["combinedMin"] == 70 and body["overlapMin"] == 5
    assert body["plans"][2]["bestBreached"] == 0
    # An overlap cannot exceed the shorter half.
    assert wn.combined_window(45, 30, 99) == 45


def test_the_answer_labels_its_estimates_and_leaves_the_trace_alone():
    body = client.get("/api/update-window").json()
    assert "illustrative" in body["note"]
    assert [p["longestInvisibleWindowMin"] for p in body["policies"]] == [70, 260, 1620]
    assert [p["hiddenFromCombined"] for p in body["policies"]] == [False, True, True]
    assert all("window of" not in s.description for s in simulate())
