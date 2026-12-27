"""Full-trace invariants for the Data Lakehouse query engine, plus the ledger
arithmetic the one idea rests on, pinned directly (house style: assert over
the whole simulate() trace, no HTTP layer)."""

from __future__ import annotations

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    CUSTOMERS,
    ENGINE_SIDE,
    GHOST,
    LEDGER,
    ORDERS,
    RESULT_ROWS,
    RETURNS,
    ROWS_JOINED_M,
    SOURCES,
    SPLIT_MB,
    WORKERS,
    at_rest_gb,
    moved_gb,
    moved_mb,
    rows_discarded_at_engine_m,
    rows_kept_by_engine_m,
    rows_left_m,
    rows_moved_m,
    scope_m,
    simulate,
    splits_for,
    warehouse_copy_gb,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "idle", "parse", "plan", "pushdown", "scan", "join", "result", "done",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
KIND = {r.id: r.kind for r in ANATOMY.regions}
SOURCE_KINDS = {"lake", "objectstore", "database", "files"}
SOURCE_REGIONS = {rid for rid, k in KIND.items() if k in SOURCE_KINDS}
TRACE = simulate()


def _phase(name: str):
    return [s for s in TRACE if s.phase == name]


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=["random"])


# --- the ledger arithmetic ---------------------------------------------------


def test_every_source_row_is_either_left_or_moved():
    """Per source, with no tolerance: rows at rest = rows left at the source
    + rows moved to the engine. Nothing is counted twice or lost."""
    for s in SOURCES:
        assert rows_left_m(s) + rows_moved_m(s) == s.rows_m, s.id
        assert 0 <= rows_moved_m(s) <= s.rows_m


def test_the_example_tables_are_what_the_prose_says():
    assert [at_rest_gb(s) for s in SOURCES] == [4_800, 20, 90]
    assert [rows_moved_m(s) for s in SOURCES] == [2_000, 8, 600]
    assert [rows_left_m(s) for s in SOURCES] == [22_000, 32, 0]
    assert [moved_gb(s) for s in SOURCES] == [48.0, 0.32, 90.0]
    assert scope_m() == 24_640
    assert warehouse_copy_gb() == 4_910


def test_a_source_without_pushdown_ships_everything():
    """The honest cost, as arithmetic: no pushdown means no row stays behind
    and whole rows move. And the converse: a source that accepted the
    predicate leaves most of itself where it is."""
    for s in SOURCES:
        if not s.pushdown:
            assert rows_left_m(s) == 0, s.id
            assert rows_moved_m(s) == s.rows_m
            assert s.moved_bytes_per_row == s.bytes_per_row
            assert moved_mb(s) == at_rest_gb(s) * 1000
        else:
            assert rows_left_m(s) > rows_moved_m(s), s.id
            assert s.moved_bytes_per_row < s.bytes_per_row
    assert [s.pushdown for s in SOURCES] == [True, True, False]


def test_the_engine_only_discards_rows_a_source_could_not_filter():
    """If the source applied the predicate, the engine has nothing left to
    throw away; every discarded row came from the no-pushdown source."""
    for s in SOURCES:
        if s.pushdown:
            assert rows_discarded_at_engine_m(s) == 0, s.id
        else:
            assert rows_discarded_at_engine_m(s) > 0, s.id
    assert rows_discarded_at_engine_m(RETURNS) == 540
    assert rows_kept_by_engine_m(RETURNS) == 60


def test_the_small_source_is_most_of_the_bytes_moved():
    """1.8% of the bytes at rest, 65% of the bytes moved: the numbers the
    prose quotes, recomputed."""
    total_moved = sum(moved_mb(s) for s in SOURCES)
    assert round(100 * at_rest_gb(RETURNS) / warehouse_copy_gb(), 1) == 1.8
    assert round(100 * moved_mb(RETURNS) / total_moved) == 65
    assert round(100 * total_moved / (warehouse_copy_gb() * 1000), 1) == 2.8
    assert moved_mb(RETURNS) > moved_mb(ORDERS) > moved_mb(CUSTOMERS)


def test_splits_follow_the_bytes_read():
    assert splits_for(ORDERS) == 48_000 // SPLIT_MB == 750
    assert splits_for(CUSTOMERS) == 1  # a JDBC table is one split
    assert splits_for(RETURNS) == -(-90_000 // SPLIT_MB) == 1_407


def test_the_served_ledger_matches_the_arithmetic():
    assert [row.id for row in LEDGER] == [s.id for s in SOURCES]
    regions = {r.id for r in ANATOMY.regions}
    for row, s in zip(LEDGER, SOURCES):
        assert row.rows_left_m + row.rows_moved_m == row.rows_m == s.rows_m
        assert row.at_rest_gb == at_rest_gb(s)
        assert row.moved_gb == moved_gb(s)
        assert row.region_id in regions
        assert row.mechanism.strip()


# --- the one idea ------------------------------------------------------------


def test_nothing_is_ever_copied_into_a_warehouse():
    """The twin's reason for existing: the hero counter is 0 on every step,
    and the ghost warehouse on the map is never lit."""
    for s in TRACE:
        assert s.copied_to_warehouse_gb == 0, s.step
        assert GHOST not in s.active_regions, s.step
    assert KIND[GHOST] == "ghost"


def test_the_counter_is_zero_while_real_data_is_in_play():
    """Zero proves nothing unless there was something to copy: the avoided
    copy is every byte at rest, and real rows did move."""
    final = TRACE[-1]
    assert final.warehouse_copy_avoided_gb == warehouse_copy_gb() == 4_910
    assert final.rows_moved_to_engine_m > 0
    assert final.moved_to_engine_gb < final.warehouse_copy_avoided_gb
    for s in TRACE:
        assert s.warehouse_copy_avoided_gb in (0, 4_910)
        assert (s.warehouse_copy_avoided_gb > 0) == (s.rows_in_scope_m > 0)


def test_the_ledger_never_overdraws_and_closes_exactly():
    """On every step, left + moved <= scope; on the last, equality. The
    remainder is rows not yet scanned."""
    for s in TRACE:
        accounted = s.rows_left_at_source_m + s.rows_moved_to_engine_m
        if s.rows_in_scope_m == 0:
            assert accounted == 0, s.step
        else:
            assert accounted <= s.rows_in_scope_m, s.step
    final = TRACE[-1]
    assert (
        final.rows_left_at_source_m + final.rows_moved_to_engine_m
        == final.rows_in_scope_m == scope_m()
    )
    assert final.rows_left_at_source_m == 22_032
    assert final.rows_moved_to_engine_m == 2_608
    assert final.moved_to_engine_gb == pytest.approx(138.32)
    assert final.splits_done == final.splits_planned == 2_158


def test_scope_is_fixed_by_the_plan():
    for s in TRACE:
        if PHASE_ORDER.index(s.phase) < PHASE_ORDER.index("plan"):
            assert s.rows_in_scope_m == 0 and s.splits_planned == 0
        else:
            assert s.rows_in_scope_m == scope_m()
            assert s.splits_planned == sum(splits_for(x) for x in SOURCES)


def test_counters_are_monotonic():
    for name in (
        "rows_left_at_source_m", "rows_moved_to_engine_m", "moved_to_engine_gb",
        "rows_discarded_at_engine_m", "rows_joined_m", "result_rows",
        "splits_done", "sources_with_pushdown",
    ):
        values = [getattr(s, name) for s in TRACE]
        assert values == sorted(values), name


def test_nothing_moves_before_the_scan():
    """Parsing, planning and pushdown read metadata only."""
    for s in TRACE:
        if PHASE_ORDER.index(s.phase) < PHASE_ORDER.index("scan"):
            assert s.rows_moved_to_engine_m == 0, s.step
            assert s.moved_to_engine_gb == 0
            assert s.workers_scanning == 0
            assert "network" not in s.active_regions


def test_pushdown_is_decided_before_any_row_is_read():
    first_pushdown = next(s.step for s in TRACE if s.phase == "pushdown")
    first_scan = next(s.step for s in TRACE if s.phase == "scan")
    assert first_pushdown < first_scan
    step = TRACE[first_pushdown]
    assert step.sources_with_pushdown == 2
    # Every source is told what is wanted, including the one that declines.
    assert {x.region_id for x in SOURCES} <= set(step.active_regions)


def test_each_scan_step_reads_one_source_and_the_ledger_follows():
    """Three scan steps, one per source, in SOURCES order, each moving
    exactly that source's computed rows across the network."""
    scans = _phase("scan")
    assert len(scans) == len(SOURCES) == 3
    prev = TRACE[scans[0].step - 1]
    for state, src in zip(scans, SOURCES):
        assert src.region_id in state.active_regions
        others = {x.region_id for x in SOURCES} - {src.region_id}
        assert not others & set(state.active_regions), state.step
        assert state.rows_moved_to_engine_m - prev.rows_moved_to_engine_m == rows_moved_m(src)
        assert state.rows_left_at_source_m - prev.rows_left_at_source_m == rows_left_m(src)
        assert state.splits_done - prev.splits_done == splits_for(src)
        assert "network" in state.active_regions
        prev = state


def test_workers_scan_in_parallel_and_in_lockstep():
    """No worker is privileged: the lit worker set is empty or all four,
    and a scan uses all of them."""
    for s in TRACE:
        lit = set(WORKERS) & set(s.active_regions)
        assert lit in (set(), set(WORKERS)), s.step
        assert s.workers_scanning in (0, len(WORKERS))
        assert (s.workers_scanning > 0) == (s.phase == "scan")
    for s in _phase("scan"):
        assert set(WORKERS) <= set(s.active_regions)


def test_the_object_store_is_lit_only_with_its_table():
    for s in TRACE:
        if "object-store" in s.active_regions:
            assert "src-lake" in s.active_regions, s.step


def test_the_scan_with_no_pushdown_is_the_longest_stage():
    """Unique max cycleCost, and it sits on the source that ships
    everything: the honest cost is where the playback dwells."""
    costs = [s.cycle_cost for s in TRACE]
    top = max(costs)
    assert costs.count(top) == 1
    longest = TRACE[costs.index(top)]
    assert longest.phase == "scan"
    assert RETURNS.region_id in longest.active_regions
    assert not RETURNS.pushdown
    before = TRACE[longest.step - 1]
    assert longest.rows_left_at_source_m == before.rows_left_at_source_m


def test_the_join_happens_at_the_engine():
    """The other half of the honest cost: no source and no network is lit
    while the join runs, the workers all are, and the rows the engine throws
    away are counted there and not before."""
    (join,) = _phase("join")
    assert not SOURCE_REGIONS & set(join.active_regions)
    assert "network" not in join.active_regions
    assert set(WORKERS) <= set(join.active_regions)
    assert join.rows_discarded_at_engine_m == 540
    assert join.rows_joined_m == ROWS_JOINED_M
    for s in TRACE[: join.step]:
        assert s.rows_discarded_at_engine_m == 0 and s.rows_joined_m == 0
    # The join moved nothing new across the boundary.
    assert join.rows_moved_to_engine_m == TRACE[join.step - 1].rows_moved_to_engine_m
    assert join.rows_joined_m < join.rows_moved_to_engine_m


def test_the_coordinator_plans_and_returns_but_is_not_a_source():
    """The coordinator is lit while there is planning, scheduling or a
    result to hand back; the client only when asking or being answered."""
    for s in TRACE:
        if s.phase in ("parse", "plan", "pushdown", "scan", "join", "result"):
            assert "coordinator" in s.active_regions, s.step
    client_phases = {s.phase for s in TRACE if "client" in s.active_regions}
    assert client_phases == {"parse", "result", "done"}


def test_the_result_is_small_and_arrives_after_the_join():
    for s in TRACE:
        if PHASE_ORDER.index(s.phase) < PHASE_ORDER.index("result"):
            assert s.result_rows == 0, s.step
        else:
            assert s.result_rows == RESULT_ROWS == 65


def test_the_sources_are_unchanged_at_the_end():
    """The final step lights the sources and the client and nothing of the
    engine: the data is where it was, and the engine holds none of it."""
    final = TRACE[-1]
    assert final.phase == "done"
    assert SOURCE_REGIONS <= set(final.active_regions)
    assert not (set(ENGINE_SIDE) - {"client"}) & set(final.active_regions)


def test_labels_carry_the_numbers_the_ledger_computes():
    assert "4,910 GB" in TRACE[-1].label and "138 GB" in TRACE[-1].label
    assert "0 copied" in TRACE[-1].label
    assert "65 rows" in _phase("result")[0].label
