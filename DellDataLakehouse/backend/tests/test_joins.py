"""DCI-398: which join plan runs. Every figure in ``spec_join.md`` is pinned
here and recomputed by ``tools/lakehouse_join_tables.py``, which shares no code
with ``app/joins.py``."""

from __future__ import annotations

import importlib.util
import json
import random
import sys
from fractions import Fraction
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app.joins as jn
from app.engine import LEDGER, ROWS_JOINED_M, SQL, WORKER_COUNT, simulate
from app.main import app
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)
GB, MB, M = 10**9, 10**6, 10**6
REPO = Path(__file__).resolve().parents[3]


def _tool():
    path = REPO / "tools" / "lakehouse_join_tables.py"
    spec = importlib.util.spec_from_file_location("lakehouse_join_tables", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


TOOL = _tool()
PLANS = {p.id: p for p in jn.enumerate_plans()}
P1, P2 = "P1-", "P2-"


def test_the_module_is_pure():
    assert_engine_is_pure(jn)


def test_the_tool_shares_nothing_with_the_backend():
    source = (REPO / "tools" / "lakehouse_join_tables.py").read_text()
    assert "import app" not in source and "from app" not in source
    assert "DellDataLakehouse/backend" not in source.split('"""')[2]


# --- inputs ---------------------------------------------------------------------


def test_the_inputs_are_the_trace_s_own():
    rel = jn.relations()
    moved = {row.id: row for row in LEDGER}
    assert rel["orders"].rows == moved["orders"].rows_moved_m * M == 2_000 * M
    assert rel["orders"].size == 48 * GB == moved["orders"].moved_gb * GB
    assert rel["customers"].rows == moved["customers"].rows_moved_m * M == 8 * M
    assert rel["customers"].size == 320 * MB
    assert rel["returns"].rows == moved["returns"].rows_kept_by_engine_m * M == 60 * M
    assert rel["returns"].size == 480 * MB
    assert [r.width_is_estimate for r in rel.values()] == [False, False, True]
    assert jn.DEFAULT_STATS == {"orders": True, "customers": True, "returns": False}


def test_the_written_order_is_the_sql_s():
    order = [SQL.index(name) for name in ("sales.orders", "public.customers", "legacy.returns")]
    assert order == sorted(order)
    assert jn.WRITTEN_ORDER == ("orders", "customers", "returns")


def test_both_orders_end_on_the_trace_s_joined_rows():
    assert jn.first_join_rows("customers") == 400 * M
    assert jn.first_join_rows("returns") == 5 * M
    assert jn.final_rows() == ROWS_JOINED_M * M == simulate()[7].rows_joined_m * M
    # Either order thins by the same two fractions.
    assert jn.first_join_rows("customers") * 60 // 2000 // 12 == jn.final_rows()
    assert {p.steps[1].out_rows for p in PLANS.values()} == {1 * M}


# --- the worked tables ------------------------------------------------------------


def test_the_intermediates():
    for pid, p in PLANS.items():
        rows, size = (400 * M, 12_800 * MB) if pid.startswith(P1) else (5 * M, 160 * MB)
        assert (p.intermediate_rows, p.intermediate_bytes) == (rows, size)
    assert 12_800 // 160 == 80


@pytest.mark.parametrize("pid, mb", [
    ("P1-partitioned-partitioned", 46_200),
    ("P1-partitioned-broadcast", 37_680),
    ("P1-broadcast-partitioned", 10_920),
    ("P1-broadcast-broadcast", 2_400),
    ("P2-partitioned-partitioned", 36_720),
    ("P2-partitioned-broadcast", 36_840),
    ("P2-broadcast-partitioned", 1_800),
    ("P2-broadcast-broadcast", 1_920),
])
def test_bytes_on_the_wire(pid, mb):
    assert PLANS[pid].net_bytes == mb * MB


def test_the_wire_step_by_step():
    pp = PLANS["P1-partitioned-partitioned"]
    assert [s.net_bytes for s in pp.steps] == [36_240 * MB, 9_960 * MB]
    pp2 = PLANS["P2-partitioned-partitioned"]
    assert [s.net_bytes for s in pp2.steps] == [36_360 * MB, 360 * MB]
    bp2 = PLANS["P2-broadcast-partitioned"]
    assert [s.net_bytes for s in bp2.steps] == [1_440 * MB, 360 * MB]


def test_the_build_side_is_the_smaller_input():
    for p in PLANS.values():
        first, second = p.steps
        assert first.probe == "orders" and first.build == p.order[1]
        # After orders + returns, 5 M joined rows (0.16 GB) are smaller than
        # 8 M customers (0.32 GB), so the joined rows are the build side.
        assert second.build == ("returns" if p.order[2] == "returns" else "intermediate")
        assert second.build_wire_bytes <= max(p.intermediate_bytes, 320 * MB)
    assert PLANS["P2-broadcast-broadcast"].steps[1].build_wire_bytes == 160 * MB


def test_probe_rows():
    assert {p.probe_rows for i, p in PLANS.items() if i.startswith(P1)} == {2_400 * M}
    assert {p.probe_rows for i, p in PLANS.items() if i.startswith(P2)} == {2_008 * M}


def test_memory_per_worker():
    held = {i: [s.build_bytes_per_worker for s in p.steps] for i, p in PLANS.items()}
    assert held["P2-broadcast-partitioned"] == [1_920 * MB, 70 * MB]
    assert held["P2-partitioned-partitioned"] == [480 * MB, 70 * MB]
    assert held["P1-partitioned-partitioned"] == [128 * MB, 480 * MB]
    assert held["P1-broadcast-broadcast"] == [512 * MB, 1_920 * MB]
    assert PLANS["P2-broadcast-partitioned"].peak_mem_per_worker == 1_990 * MB
    assert all(jn.fits(p, jn.MEMORY_PER_NODE_BYTES) for p in PLANS.values())
    assert jn.MEMORY_PER_NODE_BYTES == 19_200 * MB


def test_the_break_even_and_the_row_limit():
    orders = jn.relations()["orders"].size
    assert jn.break_even_build(orders, WORKER_COUNT) == 16 * GB
    assert 16 * GB // (480 * MB) == 33
    assert jn.broadcast_row_limit(jn.MEMORY_PER_NODE_BYTES, 8) == 600 * M
    assert 600 * M == 10 * jn.relations()["returns"].rows


def test_every_small_side_is_over_the_default_cap():
    cap = jn.BROADCAST_CAP_MB * MB
    assert cap == 100 * MB
    rel = jn.relations()
    assert rel["customers"].size > cap and rel["returns"].size > cap and 160 * MB > cap
    allowed = [i for i, p in PLANS.items() if jn.allowed(p, cap)]
    assert allowed == ["P1-partitioned-partitioned", "P2-partitioned-partitioned"]
    assert all(jn.allowed(p, 2_000 * MB) for p in PLANS.values())


# --- the independent tool ---------------------------------------------------------


def test_the_tool_agrees_on_every_plan_to_the_byte():
    theirs = TOOL.all_plans()
    assert len(theirs) == len(PLANS) == 8
    for t in theirs:
        mine = PLANS[jn.plan_id(tuple(t["order"]), *t["distributions"])]
        assert mine.net_bytes == t["net_bytes"]
        assert mine.intermediate_rows == t["intermediate_rows"]
        assert mine.intermediate_bytes == t["intermediate_bytes"]
        assert mine.probe_rows == t["probe_rows"]
        assert mine.peak_mem_per_worker == t["peak_bytes_per_worker"]
        assert mine.steps[1].out_rows == t["out_rows"]
        for a, b in zip(mine.steps, t["steps"]):
            assert (a.build, a.probe, a.distribution) == (b["build"], b["probe"], b["distribution"])
            assert a.net_bytes == b["net_bytes"]
            assert a.build_bytes_per_worker == b["build_bytes_per_worker"]
            assert a.build_wire_bytes == b["build_wire_bytes"]
            assert (a.spill_passes, a.spill_io_bytes) == (b["spill_passes"], b["spill_io_bytes"])


@pytest.mark.parametrize("workers", [2, 3, 4, 5, 8, 16, 64])
@pytest.mark.parametrize("memory_mb", [19_200, 1_000, 250, 20, 1])
def test_the_tool_agrees_at_other_cluster_sizes_and_memories(workers, memory_mb):
    theirs = TOOL.all_plans(workers=workers, memory=memory_mb * MB)
    mine = {p.id: p for p in jn.enumerate_plans(workers=workers, memory=memory_mb * MB)}
    for t in theirs:
        p = mine[jn.plan_id(tuple(t["order"]), *t["distributions"])]
        assert p.net_bytes == t["net_bytes"]
        assert p.peak_mem_per_worker == t["peak_bytes_per_worker"]
        assert [s.spill_passes for s in p.steps] == [s["spill_passes"] for s in t["steps"]]
        assert [s.spill_io_bytes for s in p.steps] == [s["spill_io_bytes"] for s in t["steps"]]
        assert jn.fits(p, memory_mb * MB) == t["fits"]


def test_the_tool_agrees_on_the_scalars():
    t = TOOL.tables()
    assert t["break_even_build_bytes"] == jn.break_even_build(jn.relations()["orders"].size, 4)
    assert t["broadcast_row_limit"] == jn.broadcast_row_limit(jn.MEMORY_PER_NODE_BYTES, 8)
    assert t["relations"] == {k: {"rows": r.rows, "bytes": r.size} for k, r in jn.relations().items()}
    skew = Fraction(2, 5)
    theirs = TOOL.plan("customers", "returns", "partitioned", "partitioned", hot_share=skew)
    mine = jn.make_plan(jn.WRITTEN_ORDER, "partitioned", "partitioned", hot_share=skew)
    assert mine.peak_mem_per_worker == theirs["peak_bytes_per_worker"]


# --- the lemmas -------------------------------------------------------------------


def test_lemma_1_broadcast_wins_exactly_under_the_break_even():
    rng = random.Random(398)
    for _ in range(3000):
        w = rng.randint(2, 64)
        probe, build = rng.randint(1, 10**12), rng.randint(1, 10**12)
        wins = jn.broadcast_net(build, w) < jn.partitioned_net(probe, build, w)
        assert wins == (build < jn.break_even_build(probe, w))
        assert wins == (TOOL.crossing_broadcast(build, w)
                        < TOOL.crossing_partitioned(probe, w) + TOOL.crossing_partitioned(build, w))
    # On the boundary the two are equal.
    assert jn.broadcast_net(16 * GB, 4) == jn.partitioned_net(48 * GB, 16 * GB, 4) == 48 * GB


def test_lemma_2_the_smaller_first_output_wins_whatever_the_distribution():
    """Same distributions, same build sides: the order with the smaller first
    output probes fewer rows and reshuffles a smaller intermediate."""
    assert jn.first_join_rows("returns") < jn.first_join_rows("customers")
    for d2 in jn.DISTRIBUTIONS:
        for d1 in jn.DISTRIBUTIONS:
            p1 = jn.make_plan(jn.ORDERS_OF_JOIN[0], d1, d2, syntactic=True)
            p2 = jn.make_plan(jn.ORDERS_OF_JOIN[1], d1, d2, syntactic=True)
            assert p2.probe_rows < p1.probe_rows
            assert p2.intermediate_bytes < p1.intermediate_bytes
    # The general statement, on random stars: R joined to A and to B.
    rng = random.Random(2)
    for _ in range(2000):
        w = rng.randint(2, 32)
        r, a, b = (rng.randint(1, 10**12) for _ in range(3))
        out_a, out_b = sorted((rng.randint(0, 10**12), rng.randint(0, 10**12)))
        assert r + out_a <= r + out_b                              # probe rows
        shuffle = lambda first, out, last: (                       # noqa: E731
            jn.partitioned_net(r, first, w) + jn.partitioned_net(out, last, w))
        # Partitioned both times, the two orders move the same base tables once
        # each and differ only by the intermediate.
        assert shuffle(b, out_b, a) - shuffle(a, out_a, b) == Fraction(w - 1, w) * (out_b - out_a)


def test_lemma_2_does_not_let_order_beat_a_bad_distribution():
    """The lemma compares like with like. A broadcast in the worse order still
    sends less than a partitioned join in the better one."""
    assert PLANS["P1-broadcast-broadcast"].net_bytes < PLANS["P2-partitioned-partitioned"].net_bytes


def test_lemma_3_spill_passes():
    assert jn.spill_passes(100, 100) == 0
    assert jn.spill_passes(101, 100) == 1
    assert jn.spill_passes(1600, 100, 16) == 1
    assert jn.spill_passes(1601, 100, 16) == 2
    rng = random.Random(3)
    for _ in range(2000):
        build, memory, k = rng.randint(1, 10**13), rng.randint(1, 10**10), rng.randint(2, 64)
        p = jn.spill_passes(build, memory, k)
        assert build <= memory * k**p                 # p passes are enough
        assert p == 0 or build > memory * k ** (p - 1)  # and p - 1 are not
        assert p == TOOL.passes(Fraction(build), memory, k)
    with pytest.raises(ValueError):
        jn.spill_passes(1, 0)


def test_a_build_side_that_does_not_fit_is_marked_and_costed():
    small = 250 * MB
    plans = {p.id: p for p in jn.enumerate_plans(memory=small)}
    bp = plans["P2-broadcast-partitioned"]
    assert [s.spill_passes for s in bp.steps] == [1, 0]         # 1.92 GB against 0.25
    assert bp.steps[0].spill_io_bytes == 2 * (48_000 + 480) * MB
    assert not any(jn.fits(p, small) for p in plans.values())
    tiny = {p.id: p for p in jn.enumerate_plans(memory=5 * MB)}
    assert tiny["P2-broadcast-partitioned"].steps[0].spill_passes == 3   # 1920 / 5 = 384 <= 16**3
    assert tiny["P2-broadcast-partitioned"].steps[0].spill_io_bytes == 6 * 48_480 * MB


def test_skew_raises_partitioned_memory_and_nothing_else():
    even = jn.make_plan(jn.ORDERS_OF_JOIN[1], "partitioned", "partitioned")
    hot = jn.make_plan(jn.ORDERS_OF_JOIN[1], "partitioned", "partitioned", hot_share=Fraction(1, 2))
    assert hot.steps[0].build_bytes_per_worker == 960 * MB == 2 * even.steps[0].build_bytes_per_worker
    assert hot.net_bytes == even.net_bytes
    cast = jn.make_plan(jn.ORDERS_OF_JOIN[1], "broadcast", "broadcast", hot_share=Fraction(1, 2))
    assert cast.peak_mem_per_worker == PLANS["P2-broadcast-broadcast"].peak_mem_per_worker
    with pytest.raises(ValueError):
        jn.make_plan(jn.ORDERS_OF_JOIN[1], "partitioned", "partitioned", hot_share=Fraction(1, 5))


# --- what the planner picks ---------------------------------------------------------


def test_without_statistics_the_written_order_runs_partitioned():
    ran, best, by = jn.choose()
    assert (ran.id, by) == ("P1-partitioned-partitioned", "syntactic")
    assert best.id == "P2-partitioned-partitioned"
    assert ran.net_bytes - best.net_bytes == 9_480 * MB


def test_with_statistics_the_selective_join_goes_first():
    ran, best, by = jn.choose({"returns": True})
    assert ran is best and by == "cost"
    assert ran.id == "P2-partitioned-partitioned" and ran.net_bytes == 36_720 * MB


def test_statistics_and_a_2_gb_cap_broadcast_the_returns():
    ran, _, by = jn.choose({"returns": True}, cap_bytes=2_000 * MB)
    assert (ran.id, by) == ("P2-broadcast-partitioned", "cost")
    assert ran.net_bytes == 1_800 * MB
    assert ran.steps[0].build == "returns" and ran.steps[0].build_bytes_per_worker == 1_920 * MB
    # The orders rows are never re-dealt: nothing orders-sized crosses.
    assert ran.net_bytes < jn.relations()["orders"].size // 20


def test_a_bigger_cap_alone_cannot_fix_the_order():
    ran, best, by = jn.choose({"returns": False}, cap_bytes=2_000 * MB)
    assert (ran.id, by) == ("P1-broadcast-partitioned", "syntactic")
    assert ran.net_bytes == 10_920 * MB and best.net_bytes == 1_800 * MB
    assert ran.steps[1].distribution == "partitioned"     # returns has no statistics


def test_a_table_without_statistics_is_never_broadcast_or_reordered():
    for missing in ("orders", "customers", "returns"):
        ran, _, by = jn.choose({"returns": True, missing: False}, cap_bytes=10**12)
        assert by == "syntactic" and ran.order == jn.WRITTEN_ORDER
        for step in ran.steps:
            touches = missing in (step.build, step.probe) or (
                step.probe == "intermediate" and missing in jn.WRITTEN_ORDER[:2])
            assert not (touches and step.distribution == "broadcast")
        assert [s.build for s in ran.steps] == ["customers", "returns"]   # right-hand tables


def test_memory_can_force_the_worse_order():
    """At 1 GB a worker the 1.92 GB broadcast of returns does not fit, and the
    cheapest plan left broadcasts customers in the written order."""
    ran, best, _ = jn.choose({"returns": True}, cap_bytes=2_000 * MB, memory=1_000 * MB)
    assert ran.id == best.id == "P1-broadcast-partitioned"
    assert ran.peak_mem_per_worker == 992 * MB


def test_when_nothing_fits_the_least_memory_plan_is_named():
    ran, _, _ = jn.choose({"returns": True}, cap_bytes=2_000 * MB, memory=250 * MB)
    assert ran.id == "P2-partitioned-partitioned" and not jn.fits(ran, 250 * MB)
    assert ran.peak_mem_per_worker == min(p.peak_mem_per_worker for p in PLANS.values())


def test_the_choice_is_the_cheapest_allowed_plan_by_brute_force():
    for cap_mb in (1, 100, 200, 400, 500, 2_000):
        for memory_mb in (300, 600, 1_000, 2_000, 19_200):
            ran, _, _ = jn.choose({"returns": True}, cap_mb * MB, memory_mb * MB)
            ok = [p for p in jn.enumerate_plans(memory=memory_mb * MB)
                  if jn.allowed(p, cap_mb * MB) and jn.fits(p, memory_mb * MB)]
            if ok:
                assert ran.net_bytes == min(p.net_bytes for p in ok)


# --- the trace does not move ---------------------------------------------------------


def test_the_query_answer_is_untouched():
    """The plan is served on its own route, so the trace gains no field and
    ``test_golden.py`` keeps ``/api/query`` byte-identical."""
    before = simulate()
    jn.answer(True, 2000, 0.25)
    assert simulate() == before
    step = client.get("/api/query").json()["trace"][7]
    assert step["phase"] == "join" and "joinOrder" not in step and "shuffledGb" not in step


# --- the route ------------------------------------------------------------------------


def test_the_route_by_default():
    body = client.get("/api/joins").json()
    assert body["ran"] == "P1-partitioned-partitioned" and body["best"] == "P2-partitioned-partitioned"
    assert body["chosenBy"] == "syntactic" and body["gapGb"] == 9.48
    assert [p["shuffledGb"] for p in body["plans"]] == [46.2, 37.68, 10.92, 2.4, 36.72, 36.84, 1.8, 1.92]
    assert [p["intermediateRowsM"] for p in body["plans"]] == [400] * 4 + [5] * 4
    ran = next(p for p in body["plans"] if p["ran"])
    assert ran["joinOrder"] == "(orders + customers), then returns"
    assert ran["joinDistribution"] == ["partitioned", "partitioned"]
    assert [s["buildGbPerWorker"] for s in ran["steps"]] == [0.128, 0.48]
    assert [s["spillPasses"] for s in ran["steps"]] == [0, 0]
    assert sum(p["ran"] for p in body["plans"]) == sum(p["best"] for p in body["plans"]) == 1
    assert body["breakEvenBuildGb"] == 16 and body["broadcastRowLimitM"] == 600
    assert body["joinedRowsM"] == 1 and body["perNodeMemoryGb"] == 19.2
    assert [r["hasStats"] for r in body["relations"]] == [True, True, False]
    assert all(r["overDefaultCap"] for r in body["relations"][1:])
    assert len(body["estimates"]) == 7 and len(body["sources"]) == 9


def test_the_route_with_statistics_and_a_raised_cap():
    body = client.get("/api/joins?returns_stats=true&broadcast_cap_mb=2000").json()
    assert body["ran"] == body["best"] == "P2-broadcast-partitioned"
    assert body["chosenBy"] == "cost" and body["gapGb"] == 0
    ran = next(p for p in body["plans"] if p["ran"])
    assert ran["shuffledGb"] == 1.8 and ran["steps"][0]["buildGbPerWorker"] == 1.92
    assert all(p["allowed"] and p["fits"] for p in body["plans"])
    assert client.get("/api/joins?broadcast_cap_mb=0").status_code == 422
    assert client.get("/api/joins?returns_stats=maybe").status_code == 422


def test_the_presets_are_the_route_s_own_answers():
    presets = client.get("/api/joins").json()["presets"]
    assert len(presets) == 12
    for p in presets:
        asked = client.get(
            f"/api/joins?returns_stats={str(p['returnsStats']).lower()}"
            f"&broadcast_cap_mb={p['broadcastCapMb']}&per_node_memory_gb={p['perNodeMemoryGb']}"
        ).json()
        assert (asked["ran"], asked["best"], asked["gapGb"]) == (p["ran"], p["best"], p["gapGb"])
        assert [x["id"] for x in asked["plans"] if x["allowed"]] == p["allowed"]
        assert [x["id"] for x in asked["plans"] if x["fits"]] == p["fitting"]
        assert {x["id"]: [s["spillPasses"] for s in x["steps"]] for x in asked["plans"]} == p["spillPasses"]
        assert next(x["shuffledGb"] for x in asked["plans"] if x["ran"]) == p["ranGb"]
        assert asked["presets"] == presets


def test_the_note_is_leveled_and_the_numbers_are_not():
    one, three, five = (client.get(f"/api/joins?level={n}").json() for n in (1, 3, 5))
    assert len({one["note"], three["note"], five["note"]}) == 3
    assert len(one["note"]) > len(five["note"])
    assert one["plans"] == three["plans"] == five["plans"]


def test_every_source_is_in_sources_json():
    listed = {s["url"] for s in json.loads((REPO / "DellDataLakehouse" / "sources.json").read_text())}
    assert {url for _, url in jn.SOURCE_REFS} <= listed
