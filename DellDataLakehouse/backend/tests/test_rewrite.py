"""DCI-304: the CSV returns table rewritten once, and what it pays back.

The figures the catalog spec gives are pinned beside the ones the engine's own
arithmetic produces; they agree. Where the spec's prose differs from the
result (which step is longest afterwards) the test says so.
"""

from __future__ import annotations

from fractions import Fraction

import pytest
from fastapi.testclient import TestClient

from twinkit.testing import assert_engine_is_pure, assert_trace_invariants

import app.rewrite as rw
from app import engine
from app.anatomy import ANATOMY
from app.leveling import LEVELS, leveled
from app.main import app

client = TestClient(app)
BASE = engine.simulate()
AFTER = rw.simulate_rewritten()
COST = rw.rewrite_cost()


def test_the_module_is_pure():
    assert_engine_is_pure(rw)


def test_the_default_trace_is_untouched_by_importing_this():
    assert engine.simulate() == BASE
    assert engine.SOURCES == (engine.ORDERS, engine.CUSTOMERS, engine.RETURNS)
    assert BASE[-1].moved_to_engine_gb == 138.32 and BASE[-1].elapsed_ms == 70_500


def test_the_spec_s_table():
    """Spec: 60 M rows, 8 B, about 0.48 GB, 48.80 GB, 0 discarded, 27.6 s, 18 GB."""
    r = rw.RETURNS_ICEBERG
    assert engine.rows_moved_m(r) == 60 and engine.rows_left_m(r) == 540
    assert r.moved_bytes_per_row == 8
    assert engine.moved_gb(r) == 0.48
    assert AFTER[-1].moved_to_engine_gb == 48.8
    assert AFTER[-1].rows_discarded_at_engine_m == 0
    assert AFTER[-1].elapsed_ms == 27_584
    assert AFTER[-1].elapsed_ms / 1000 == pytest.approx(27.6, abs=0.5)
    assert engine.at_rest_gb(r) == 18
    # -65 % of the bytes moved, as the spec says.
    assert round(100 * (1 - 48.8 / 138.32)) == 65


def test_the_paces_are_the_trace_s_own():
    lake, csv = rw.paces()
    assert lake == Fraction(48_000, 8_400) and csv == Fraction(90_000, 43_000)
    assert float(lake) == pytest.approx(5.7, abs=0.02)   # spec: 5.7 GB/s
    assert float(csv) == pytest.approx(2.1, abs=0.01)    # spec: 2.1 GB/s
    assert rw.scan_ms_rewritten() == 84


def test_only_the_returns_scan_changes_its_time():
    took = lambda t: [b.elapsed_ms - a.elapsed_ms for a, b in zip(t, t[1:])]  # noqa: E731
    before, after = took(BASE), took(AFTER)
    assert [i for i, (a, b) in enumerate(zip(before, after)) if a != b] == [5]
    assert before[5] == 43_000 and after[5] == 84


def test_the_rewrite_and_its_payback():
    """Spec: 90 GB read, 18 GB written, 43 + 9 = 52 s, 42.9 s saved, payback 1.2."""
    assert (COST.read_gb, COST.write_gb) == (90.0, 18.0)
    assert (COST.read_s, COST.write_s, COST.seconds) == (43.0, 9.0, 52.0)
    assert COST.saved_s_per_query == 42.916
    assert COST.saved_gb_per_query == 89.52
    assert COST.payback_queries == 1.21
    assert COST.payback_queries == pytest.approx(1.2, abs=0.05)
    assert COST.pays_back_on_run == 2
    # After one query the saving has not covered the job; after two it has.
    assert COST.saved_s_per_query < COST.seconds < 2 * COST.saved_s_per_query
    # In bytes crossing the network the answer is the same run.
    assert COST.crossing_gb == 108.0
    assert COST.saved_gb_per_query < COST.crossing_gb < 2 * COST.saved_gb_per_query


def test_the_daily_append_is_small_beside_one_query():
    """Spec: 550 k rows a day, about 0.08 GB."""
    assert COST.daily_append_rows == 547_945
    assert COST.daily_append_read_gb == pytest.approx(0.08, abs=0.005)
    assert COST.daily_append_read_gb < AFTER[-1].moved_to_engine_gb / 100


def test_the_payback_run_does_not_depend_on_the_write_pace_estimate():
    rows = rw.REWRITE_RESPONSE.write_rates
    assert [r.write_gb_per_s for r in rows] == [0.5, 1.0, 2.0, 4.0]
    assert {r.pays_back_on_run for r in rows} == {2}
    assert [r.payback_queries for r in rows] == sorted((r.payback_queries for r in rows), reverse=True)


def test_the_trace_obeys_the_house_invariants():
    from twinkit.testing import TraceProfile, assert_deterministic

    from tests.test_engine import PHASE_ORDER

    assert_trace_invariants(AFTER, TraceProfile(phases=PHASE_ORDER, anatomy=rw.anatomy()))
    assert_deterministic(rw.simulate_rewritten)


def test_nothing_is_copied_to_a_warehouse_in_either_mode():
    for trace in (BASE, AFTER):
        assert all(s.copied_to_warehouse_gb == 0 for s in trace)
        assert all("warehouse-copy" not in s.active_regions for s in trace)


def test_the_csv_source_is_gone_from_the_rewritten_trace():
    assert all(engine.RETURNS.region_id not in s.active_regions for s in AFTER)
    assert rw.REGION_ID in AFTER[6].active_regions and "object-store" in AFTER[6].active_regions
    ids = {r.id for r in rw.anatomy().regions}
    assert engine.RETURNS.region_id not in ids and rw.REGION_ID in ids
    for s in AFTER:
        assert set(s.active_regions) <= ids
    assert "exports.legacy.returns" not in rw.SQL_ICEBERG
    assert "lakehouse.sales.returns" in rw.SQL_ICEBERG
    assert rw.SQL_ICEBERG.count("\n") == engine.SQL.count("\n")


def test_the_new_region_sits_where_the_old_one_did():
    old = next(r for r in ANATOMY.regions if r.id == engine.RETURNS.region_id)
    new = next(r for r in rw.anatomy().regions if r.id == rw.REGION_ID)
    assert (new.x, new.y, new.w, new.h) == (old.x, old.y, old.w, old.h)
    assert new.kind == "lake"
    assert len(rw.anatomy().regions) == len(ANATOMY.regions)


def test_the_ledger_closes_in_both_modes():
    for row in rw.ledger():
        assert row.rows_left_m + row.rows_moved_m == row.rows_m
    last = AFTER[-1]
    assert last.rows_left_at_source_m + last.rows_moved_to_engine_m == last.rows_in_scope_m == 24_640
    assert (last.rows_left_at_source_m, last.rows_moved_to_engine_m) == (22_572, 2_068)
    assert last.moved_to_engine_gb == pytest.approx(sum(r.moved_gb for r in rw.ledger()))
    assert last.warehouse_copy_avoided_gb == 4_838 == rw.at_rest_total_gb()
    assert last.splits_planned == last.splits_done == 759
    assert last.sources_with_pushdown == 3
    assert (last.rows_joined_m, last.result_rows) == (BASE[-1].rows_joined_m, BASE[-1].result_rows)


def test_counters_never_run_backwards():
    for a, b in zip(AFTER, AFTER[1:]):
        assert b.elapsed_ms > a.elapsed_ms
        assert b.moved_to_engine_gb >= a.moved_to_engine_gb
        assert b.rows_left_at_source_m >= a.rows_left_at_source_m
        assert b.splits_done >= a.splits_done


def test_what_is_left_afterwards():
    """The spec calls the orders scan 'most of what is left'. In bytes it is
    (98.4 %). In the twin's step times the join, carried over at 13 s, is the
    longest step and the orders scan is second: the prose says both."""
    share = rw.REWRITE_RESPONSE.traffic_share_pct
    assert share == {"orders": 98.4, "customers": 0.7, "returns": 1.0}
    took = [b.elapsed_ms - a.elapsed_ms for a, b in zip(AFTER, AFTER[1:])]
    assert sorted(took, reverse=True)[:2] == [13_000, 8_400]
    assert "13 s" in rw.NEXT_LEVER and "not modelled" in rw.NEXT_LEVER


def test_the_rewritten_returns_agree_with_the_join_plan_model():
    """joins.py (DCI-398) prices the returns at the same 8 B a row after projection."""
    from app import joins

    assert joins.NARROW_RETURNS_BYTES_PER_ROW == rw.MOVED_BYTES_PER_ROW == 8


def test_every_estimate_is_listed_with_its_value():
    labels = " ".join(f"{a.label} {a.value} {a.basis}" for a in rw.REWRITE_RESPONSE.assumptions)
    for needle in ("8 B", "30 B", "2 GB/s", "5.71 GB/s", "2.09 GB/s", "Estimate", "547,945"):
        assert needle in labels, needle
    marked = {c.label for c in rw.REWRITE_RESPONSE.comparison if c.estimate}
    assert {"Returns moved", "Query total moved", "Returns at rest"} <= marked
    assert "not a warehouse load" in rw.NOTE


def test_the_route_serves_it_at_every_level():
    seen = set()
    for level in LEVELS:
        got = client.get(f"/api/rewrite?level={level}")
        assert got.status_code == 200
        body = got.json()
        assert len(body["trace"]) == len(BASE) == 10
        assert body["rewrite"]["paybackQueries"] == 1.21
        assert body["rewrite"]["paysBackOnRun"] == 2
        assert body["ledger"][2]["regionId"] == rw.REGION_ID
        assert all(s["description"].strip() for s in body["trace"])
        seen.add(body["trace"][6]["description"])
    assert len(seen) == 5
    assert leveled(rw.REWRITE_RESPONSE, 3).model_dump() == rw.REWRITE_RESPONSE.model_dump()


def test_the_default_query_route_is_unchanged():
    body = client.get("/api/query").json()
    assert body["trace"][6]["label"] == "The honest cost: the CSV source ships every row"
    assert body["trace"][-1]["movedToEngineGb"] == 138.32
    assert "exports.legacy.returns" in body["sql"]


def test_the_tour_beat_points_at_the_scan_it_fixes():
    from app.tour import TOUR_RESPONSE
    steps = TOUR_RESPONSE.tour.steps
    beat = next(s for s in steps if s.id == "fix-the-source-once")
    assert BASE[beat.trace_cursor].label == "The honest cost: the CSV source ships every row"
    before = steps[steps.index(beat) - 1]
    assert before.id == "one-source-ships-everything"
    for figure in ("0.48 GB", "48.8 GB", "27.6 s", "52 s"):
        assert figure in beat.script, figure


def test_the_frontend_fixture_is_this_answer():
    """Rewrite it with ``WRITE_FIXTURES=1 pytest DellDataLakehouse``."""
    import json
    import os
    from pathlib import Path

    fixture = Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "rewrite.json"
    counters = {"step", "phase", "active_regions", "rows_left_at_source_m", "rows_moved_to_engine_m",
                "moved_to_engine_gb", "copied_to_warehouse_gb", "elapsed_ms"}
    r = rw.REWRITE_RESPONSE
    want = {
        "rewrite": r.rewrite.model_dump(by_alias=True),
        "ledger": [row.model_dump(by_alias=True, include={
            "id", "name", "region_id", "rows_m", "at_rest_gb", "moved_gb"}) for row in r.ledger],
        "trace": [s.model_dump(by_alias=True, include=counters) for s in r.trace],
        "regionIds": [region.id for region in r.anatomy.regions],
    }
    if os.environ.get("WRITE_FIXTURES"):
        fixture.write_text(json.dumps(want, indent=1) + "\n")
    assert json.loads(fixture.read_text()) == want
