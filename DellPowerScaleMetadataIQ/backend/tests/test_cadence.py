"""DCI-328: how often to export, how stale the answer is, what a burst does.

Every figure is pinned here and recomputed by
``tools/metadataiq_cadence_tables.py``, which shares no code with
``app/cadence.py``: it draws change events on a real hot set, samples query
times, finds the budget period by fixed-point iteration and the weighted one on
a grid, and runs the burst on a 0.01-minute event loop. Derivation:
``spec_cadence.md``.
"""

from __future__ import annotations

import importlib.util
import math
import random
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app.cadence as cd
from app.anatomy import ANATOMY
from app.engine import (
    CLUSTERS,
    batches_for,
    entries_k,
    entries_on_clusters_k,
    query_reach,
    simulate,
    timeline,
)
from app.main import app
from app.models import CadenceInputs
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)
REPO = Path(__file__).resolve().parents[3]
AMS, AUS, SGP = CLUSTERS


def _tool():
    path = REPO / "tools" / "metadataiq_cadence_tables.py"
    spec = importlib.util.spec_from_file_location("metadataiq_cadence_tables", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


tool = _tool()
TABLES = tool.tables()


def test_the_module_is_pure_and_the_tool_shares_no_code():
    assert_engine_is_pure(cd)
    source = (REPO / "tools" / "metadataiq_cadence_tables.py").read_text()
    assert "import app" not in source and "from app" not in source
    assert "sys.path" not in source


def test_the_tool_retyped_the_engine_s_constants_correctly():
    assert (tool.X, tool.C0, tool.P_DELL) == (cd.X, cd.C0, 30)
    assert tool.NEW_SHARE == 1 / 5 and tool.INGEST == cd.INGEST_K_PER_MIN
    for c in CLUSTERS:
        name, entries, rate, h, hot = tool.SITES[c.id]
        assert (name, entries, rate) == (c.name, entries_k(c), c.changes_per_minute_k)
        assert (h, hot) == cd.HOT_SETS[c.id]


# --- unique changes ----------------------------------------------------------


def test_unique_is_never_more_than_raw_and_is_concave():
    for c in CLUSTERS:
        previous_gain = math.inf
        for t in range(1, 2_000, 7):
            u = cd.unique_changes_k(c, t)
            assert 0 < u <= c.changes_per_minute_k * t
            gain = cd.unique_changes_k(c, t + 7) - u
            assert 0 < gain <= previous_gain + 1e-9
            previous_gain = gain


def test_unique_tends_to_raw_as_the_hot_set_grows():
    for c in CLUSTERS:
        h = cd.HOT_SETS[c.id][0]
        raw = c.changes_per_minute_k * 240
        gaps = [raw - cd.unique_changes_k(c, 240, (h, hot)) for hot in (1e3, 1e5, 1e7, 1e9)]
        assert gaps == sorted(gaps, reverse=True) and gaps[-1] < 1e-2


def test_unique_ratios_are_the_spec_s_table():
    want = {
        "c1": (0.949, 0.718, 0.469),
        "c2": (0.985, 0.897, 0.664),
        "c3": (0.952, 0.798, 0.717),
    }
    for c in CLUSTERS:
        got = tuple(
            round(cd.unique_changes_k(c, t) / (c.changes_per_minute_k * t), 3)
            for t in (30, 240, 1_440)
        )
        assert got == want[c.id]
        for t in (30, 240, 1_440):
            assert cd.unique_changes_k(c, t) == pytest.approx(TABLES["unique_formula"][c.id][t])


def test_the_formula_matches_change_events_drawn_one_by_one():
    """The tool draws every event on a bitmap of the hot set (seed 7)."""
    for c in CLUSTERS:
        for t, drawn in TABLES["unique_drawn"][c.id].items():
            assert cd.unique_changes_k(c, t) == pytest.approx(drawn, rel=0.005)


# --- one cluster -------------------------------------------------------------


def test_the_period_table():
    rows = {r.period: r for r in cd.plan().period_rows}
    assert (rows[5].cycle_low, rows[5].cycle_high) == (3.0, 3.01)
    assert (rows[30].cycle_low, rows[30].cycle_high) == (3.02, 3.08)
    assert (rows[30].mean_age_low, rows[30].mean_age_high) == (18.0, 18.1)
    assert (rows[30].worst_age_low, rows[30].worst_age_high) == (33.0, 33.1)
    assert (rows[30].job_share_low, rows[30].job_share_high) == (0.1006, 0.1026)
    assert (rows[60].job_share_low, rows[60].job_share_high) == (0.0506, 0.0526)
    assert (rows[120].cycle_low, rows[120].cycle_high) == (3.07, 3.3)
    assert (rows[120].worst_age_low, rows[120].worst_age_high) == (123.1, 123.3)
    # The spec's table says 60% at five minutes. It is 60.1 to 60.3.
    assert (rows[5].job_share_low, rows[5].job_share_high) == (0.6007, 0.6027)
    for p, by_site in TABLES["periods"].items():
        for c in CLUSTERS:
            s = cd.age_stats(c, p)
            assert s.cycle_minutes == pytest.approx(by_site[c.id]["d"])
            assert s.job_share == pytest.approx(by_site[c.id]["share"])


def test_mean_age_is_d_plus_half_a_period_against_sampled_query_times():
    for c in CLUSTERS:
        s = cd.age_stats(c, 30)
        assert s.mean_age == s.cycle_minutes + 15 and s.worst_age == s.cycle_minutes + 30
        mean, worst = TABLES["sampled_age_30"][c.id]
        assert abs(mean - s.mean_age) < 0.1
        assert s.worst_age - 0.01 < worst <= s.worst_age


def test_mean_age_against_a_schedule_walked_here():
    """A third check that uses ``run_schedule`` itself."""
    rng = random.Random(328)
    for c in CLUSTERS:
        for period in (15, 30, 120):
            run = cd.run_schedule(c, period, horizon=period * 300)
            ages = []
            for _ in range(20_000):
                t = rng.uniform(period * 5, period * 290)
                ages.append(t - cd.indexed_snapshot(run, t, 0.0))
            assert abs(sum(ages) / len(ages) - cd.age_stats(c, period).mean_age) < 0.01 * period


@pytest.mark.parametrize("beta", [0.05, 0.10, 0.20, 0.33])
def test_the_budget_period_is_inside_the_budget_and_minimal(beta):
    for c in CLUSTERS:
        p = cd.min_period(c, beta)
        assert cd.age_stats(c, p).job_share <= beta + 1e-12
        assert cd.age_stats(c, p - 0.1).job_share > beta
        assert p > cd.C0 / beta
        if beta in TABLES["budget"]:
            assert p == pytest.approx(TABLES["budget"][beta][c.id], abs=1e-6)


def test_dell_s_thirty_minutes_is_the_ten_percent_line():
    got = {c.id: round(cd.min_period(c, 0.10), 2) for c in CLUSTERS}
    assert got == {"c1": 30.48, "c2": 30.81, "c3": 30.19}
    assert all(30 < p < 31 for p in got.values())
    assert {c.id: round(cd.min_period(c, 0.05), 1) for c in CLUSTERS} == {
        "c1": 61.9, "c2": 63.3, "c3": 60.7}
    assert {c.id: round(cd.min_period(c, 0.20), 1) for c in CLUSTERS} == {
        "c1": 15.1, "c2": 15.2, "c3": 15.0}


@pytest.mark.parametrize("w, closed", [(50, 17.32), (150, 30.0), (450, 51.96)])
def test_the_weighted_period_is_near_the_closed_form(w, closed):
    assert round(math.sqrt(2 * w * cd.C0), 2) == closed
    for c in CLUSTERS:
        p = cd.best_period(c, w)
        assert abs(p - closed) < 0.15
        assert abs(p - TABLES["weight"][w][c.id]) <= 0.011  # the tool's grid is 0.01
        assert cd.cost(c, p, w) <= min(cd.cost(c, p - 0.5, w), cd.cost(c, p + 0.5, w))


# --- the fleet ---------------------------------------------------------------


def test_fleet_ages_at_thirty_minutes():
    fleet = cd.plan().fleet
    assert [f.youngest_age_minutes for f in fleet] == [3.08, 3.08, 23.02]
    got = {f.id: (f.mean_age_minutes, f.worst_age_minutes) for f in fleet}
    assert got == {
        "aligned": (18.08, 33.08),
        "independent": (25.55, 33.08),  # the spec says 25.5
        "staggered": (28.05, 33.08),
    }
    for fid, (mean, worst) in got.items():
        sampled_mean, sampled_worst = TABLES["fleet"][fid]
        assert abs(mean - sampled_mean) < 0.1
        assert worst - 0.01 < sampled_worst <= worst + 0.005
        assert abs(mean - TABLES["fleet_closed_form"][fid]) < 0.05


@pytest.mark.parametrize("period", [5, 15, 30, 60, 240, 1_440])
def test_aligned_is_youngest_and_staggered_oldest(period):
    aligned = cd.fleet_age(period, (0.0, 0.0, 0.0))[0]
    independent = cd.fleet_age(period, None)[0]
    stag = cd.fleet_age(period, cd.staggered(period))[0]
    assert aligned < independent < stag
    # Any phases at all sit between the two.
    rng = random.Random(period)
    for _ in range(50):
        phases = tuple(rng.uniform(0, period) for _ in CLUSTERS)
        assert aligned - 1e-9 <= cd.fleet_age(period, phases)[0] <= stag + 1e-9


def test_the_exact_fleet_mean_against_brute_force():
    rng = random.Random(11)
    for phases in ((0.0, 0.0, 0.0), (0.0, 10.0, 20.0), (3.0, 3.5, 29.0)):
        exact = cd.fleet_age(30, phases)[0]
        n = 60_000
        brute = sum(
            max(cd.part_age(c, 30, p, (i + 0.5) * 30 / n) for c, p in zip(CLUSTERS, phases))
            for i in range(n)
        ) / n
        assert exact == pytest.approx(brute, abs=1e-3)
    draws = [
        max(cd.part_age(c, 30, rng.uniform(0, 30), rng.uniform(0, 30)) for c in CLUSTERS)
        for _ in range(100_000)
    ]
    assert cd.fleet_age(30, None)[0] == pytest.approx(sum(draws) / len(draws), abs=0.08)


def test_aligning_is_free_at_these_rates():
    host = cd.plan().host
    assert (host.arriving_k, host.minutes, host.ratio, host.align) == (436.0, 0.29, 0.0097, True)
    assert host.arriving_k == pytest.approx(TABLES["host"]["arriving_k"], abs=0.05)


# --- ticks -------------------------------------------------------------------


@pytest.mark.parametrize("rule", ["skip", "queue"])
@pytest.mark.parametrize("period", [5, 30, 60, 240])
def test_two_cycles_of_one_cluster_never_overlap(rule, period):
    for c in CLUSTERS:
        burst = ((period / 2, float(entries_k(c))),)
        run = cd.run_schedule(c, period, burst, horizon=3_000, on_busy=rule)
        for a, b in zip(run.cycles, run.cycles[1:]):
            assert a.lands <= b.started + 1e-9 and a.tick < b.tick
        for cy in run.cycles:
            assert cy.started >= cy.tick and cy.lands > cy.started
        ticks = {cy.tick for cy in run.cycles}
        if rule == "skip":
            assert not ticks & set(run.missed)
            assert all(cy.started == cy.tick for cy in run.cycles)
        else:
            assert set(run.missed) <= ticks
            assert all(cy.span == period for cy in run.cycles)
    with pytest.raises(ValueError):
        cd.run_schedule(AMS, 30, horizon=100, on_busy="later")


def test_a_burst_changelist_never_exceeds_what_exists():
    for c in CLUSTERS:
        n = entries_k(c)
        assert cd.differing_k(c, 30) == cd.unique_changes_k(c, 30)
        assert cd.differing_k(c, 30, 1_000.0) == 1_000 + cd.unique_changes_k(c, 30)
        assert cd.differing_k(c, 30, float(n)) == n + cd.created_k(c, 30)


def test_the_burst_at_dell_s_period():
    skip, queue = cd.plan().burst
    assert (skip.rule, queue.rule) == ("skip", "queue")
    assert skip.changelist_k == 420_030.0
    assert skip.cycle_minutes == 143.01 and skip.lands_at == 173.01
    assert skip.ticks_missed == [60, 90, 120, 150]
    assert skip.recovered_at == 183.2
    # Queued: the same wait, five late cycles after it, and five minutes more.
    assert queue.lands_at == 173.01 and queue.ticks_missed == [60, 90, 120, 150, 180]
    assert queue.recovered_at == 188.25
    b = TABLES["burst"]
    assert b["skipped"] == skip.ticks_missed
    assert b["lands"] == pytest.approx(173.01, abs=0.006)
    assert b["cycles"][0]["entries_k"] == pytest.approx(420_030.0)
    assert (b["cycles"][1]["at"], b["cycles"][1]["span"]) == (180, 150)
    assert b["cycles"][1]["minutes"] == pytest.approx(3.2, abs=0.005)
    assert b["worst_age"] == pytest.approx(173.0, abs=0.011)


def test_what_the_index_is_missing_and_what_the_spec_said():
    p = cd.plan()
    assert (p.burst_entries_k, p.burst_missing_k, p.burst_rate_times_age_k) == (
        420_000, 420_173, 865)
    assert p.burst_times_too_low == 485.7
    b = TABLES["burst"]
    assert (round(b["missing_k"]), b["linear_k"], b["last_whole_minute"]) == (420_173, 865, 173)
    # The catalog spec adds U(173) to the burst: 420,669. That counts entries
    # users changed twice, once in the burst and once for themselves.
    spec = 420_000 + cd.unique_changes_k(AMS, 173)
    assert round(spec) == 420_669 == round(b["spec_additive_k"])
    assert round(spec / 865) == 486 == round(p.burst_times_too_low)


# --- the trace ---------------------------------------------------------------


def test_the_bulk_acl_trace():
    trace = cd.simulate_bulk_acl()
    tl = timeline()
    base = tl.s2
    at = {s.phase: s for s in trace}
    assert [s.phase for s in trace] == [
        "steady", "burst", "long-cycle", "others-land", "skipped", "stale",
        "landed", "catch-up", "recovered",
    ]
    assert [s.elapsed_minutes - base for s in trace] == [4, 15, 30, 34, 150, 173, 174, 180, 184]
    assert [s.index_age_minutes for s in trace] == [4, 15, 30, 34, 150, 173, 144, 150, 4]
    assert [s.skipped_ticks for s in trace] == [0, 0, 0, 0, 4, 4, 4, 4, 4]
    assert max(s.index_age_minutes for s in trace) == 173
    stale = at["stale"]
    ams = stale.parts[0]
    assert (ams.id, ams.age_minutes, ams.unique_k, ams.rate_times_age_k) == ("c1", 173, 420_173, 865)
    assert ams.skipped_ticks == 4 and ams.busy
    assert stale.unique_changes_not_in_index_k == 420_173 + 182 + 44
    assert at["long-cycle"].changelist_entries_k == 420_030 + 236 + 57 + 1
    assert at["landed"].parts[0].unique_k == round(cd.unique_changes_k(AMS, 144))


def test_trace_invariants():
    trace = cd.simulate_bulk_acl()
    regions = {r.id for r in ANATOMY.regions}
    reach = query_reach()
    assert [s.step for s in trace] == list(range(len(trace)))
    times = [s.elapsed_minutes for s in trace]
    assert times == sorted(set(times))
    for s in trace:
        assert set(s.active_regions) <= regions and "tree-walk" not in s.active_regions
        assert s.directories_walked_by_query == 0 and s.clusters_indexed == 3
        assert s.cluster_full_passes == 3
        assert s.index_age_minutes == max(p.age_minutes for p in s.parts)
        assert s.changes_not_in_index_k == sum(p.rate_times_age_k for p in s.parts)
        assert s.unique_changes_not_in_index_k == sum(p.unique_k for p in s.parts)
        assert s.skipped_ticks == sum(p.skipped_ticks for p in s.parts)
        assert s.entries_on_clusters_k == entries_on_clusters_k(s.elapsed_minutes)
        assert s.docs_in_index_k <= s.entries_on_clusters_k
        assert s.snapshots_held == 3 + sum(p.busy for p in s.parts)
        for p, c in zip(s.parts, CLUSTERS):
            assert p.rate_times_age_k == c.changes_per_minute_k * p.age_minutes
            assert p.age_minutes >= 4
            if c.id != cd.BURST_CLUSTER:
                # No burst: unique never exceeds the raw count, and no tick is missed.
                assert p.unique_k <= p.rate_times_age_k and p.skipped_ticks == 0
                assert p.age_minutes <= 34
    asked = [s for s in trace if s.docs_matched_k]
    assert [s.phase for s in asked] == ["stale"]
    assert set(asked[0].active_regions) == reach | {"client"}
    batches = [s.batches_sent for s in trace]
    assert batches == sorted(batches)
    landed = next(s for s in trace if s.phase == "landed")
    before = next(s for s in trace if s.phase == "stale")
    assert landed.batches_sent - before.batches_sent == batches_for(420_030)


def test_the_burst_starts_and_ends_where_the_main_trace_ends():
    last = simulate()[-1]
    trace = cd.simulate_bulk_acl()
    for field in ("elapsed_minutes", "docs_in_index_k", "index_age_minutes",
                  "batches_sent", "changes_not_in_index_k", "entries_on_clusters_k"):
        assert getattr(trace[0], field) == getattr(last, field), field
    assert trace[0].unique_changes_not_in_index_k == trace[0].changes_not_in_index_k == 60
    assert trace[-1].index_age_minutes == last.index_age_minutes
    assert trace[-1].docs_in_index_k == entries_on_clusters_k(trace[-1].elapsed_minutes - 4)


def test_the_default_trace_is_untouched():
    plain = client.get("/api/index").json()
    assert "scenario" not in plain and "cadence" not in plain
    assert all("skippedTicks" not in s and "parts" not in s for s in plain["trace"])


# --- routes ------------------------------------------------------------------


def test_routes():
    ids = [s["id"] for s in client.get("/api/scenarios").json()]
    assert ids[-1] == cd.SCENARIO_ID == "bulk-acl"
    body = client.get("/api/index?scenario=bulk-acl").json()
    assert body["scenario"]["id"] == "bulk-acl"
    assert body["scenario"]["heroMetric"] == "Oldest part of the index: 173 minutes"
    stale = body["trace"][5]
    assert (stale["skippedTicks"], stale["indexAgeMinutes"]) == (4, 173)
    assert stale["parts"][0]["uniqueK"] == 420_173
    assert body["cadence"] == client.get("/api/cadence").json()
    novice = client.get("/api/index?scenario=bulk-acl&level=1").json()["trace"]
    expert = client.get("/api/index?scenario=bulk-acl&level=5").json()["trace"]
    for a, b in zip(novice, expert):
        assert len(a["description"]) > len(b["description"])
    assert client.get("/api/index?scenario=bulk-ac").status_code == 404


def test_the_planner_by_query_and_by_body_agree():
    default = client.get("/api/cadence").json()
    assert default["inputs"] == {"period": 30.0, "beta": 0.1, "w": 150.0}
    assert default["floorMinutes"] == 30.0 and default["weightClosedFormMinutes"] == 30.0
    assert [c["minPeriodMinutes"] for c in default["clusters"]] == [30.48, 30.81, 30.19]
    q = client.get("/api/cadence?period=60&beta=0.05&w=450").json()
    b = client.post("/api/cadence", json={"period": 60, "beta": 0.05, "w": 450}).json()
    assert q == b and q != default
    assert q["burst"][0]["ticksMissed"] == [120, 180] and q["floorMinutes"] == 60.0
    assert client.get("/api/cadence?period=2").status_code == 422
    assert client.get("/api/cadence?beta=0.9").status_code == 422
    assert len(default["assumptions"]) == len(cd.ASSUMPTIONS) == 7
    assert all(a["basis"] for a in default["assumptions"])


@pytest.mark.parametrize("period", [5, 7.5, 30, 45, 240, 1_440])
def test_the_planner_answers_across_its_range(period):
    p = cd.plan(CadenceInputs(period=period, beta=0.6, w=1))
    skip, queue = p.burst
    assert skip.lands_at == queue.lands_at and skip.recovered_at > skip.lands_at
    assert queue.recovered_at > queue.lands_at
    assert len(queue.ticks_missed) >= len(skip.ticks_missed)
    assert p.burst_missing_k > 400 * p.burst_rate_times_age_k / 10


# --- the frontend's fixture --------------------------------------------------

FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "cadence.json"


def test_the_panel_fixture_is_what_the_backend_serves():
    """``frontend/test/cadence.test.ts`` reads this file. Rewrite it with
    ``WRITE_FIXTURES=1 pytest DellPowerScaleMetadataIQ``."""
    import json
    import os

    want = {
        "plans": {
            str(p): cd.plan(CadenceInputs(period=p)).model_dump(
                by_alias=True, include={"inputs", "clusters", "fleet", "host"})
            for p in (5, 30, 240)
        },
        "stale": cd.simulate_bulk_acl()[5].model_dump(by_alias=True, include={"parts", "step"}),
    }
    if os.environ.get("WRITE_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(json.dumps(want, indent=1) + "\n")
    assert json.loads(FIXTURE.read_text()) == want
