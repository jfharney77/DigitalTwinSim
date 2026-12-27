"""DCI-124: the rebalance has a duration and an order.

The closed forms in ``app/rebalance.py`` are checked three ways: against the
engine's own placement and chunk arithmetic, against the area under each
order's curve, and against a seeded event simulation of 2,000 chunks moved
one fragment at a time."""

from __future__ import annotations

import random

import pytest
from fastapi.testclient import TestClient

from app.anatomy import INITIAL_NODES, NODE_COUNT
from app.catalog import CATALOG
from app.engine import (
    CHUNK_MB,
    DATA_FRAGMENTS,
    GROWN_OBJECTS,
    fragments_moved,
    node_losses_tolerated,
    sealed_chunks,
    simulate,
)
from app.leveling import leveled
from app.main import app as api
from app.rebalance import (
    CHUNK_BATCH,
    ORDERS,
    REBALANCE_MB_S_PER_NODE,
    REBALANCE_RATE_ESTIMATED,
    REBALANCE_RATE_NOTE,
    TRACE_ORDER,
    batch_node_load,
    curve,
    duration_h,
    exposure_fraction,
    exposure_h,
    first_protected_fraction,
    moved_fragments,
    moved_per_chunk,
    moved_tb,
    per_node_tb,
    plan,
    protected_fraction,
)
from app.usecases import USE_CASES
from twinkit.testing import assert_engine_is_pure

TRACE = simulate()
CHUNKS = sealed_chunks(GROWN_OBJECTS)
N0, N1 = INITIAL_NODES, NODE_COUNT
PLAN = plan()
BY = {o.id: o for o in PLAN.orders}
SIM_CHUNKS = 2_000
SEED = 124


def _step(phase: str):
    return next(s for s in TRACE if s.phase == phase)


# --- what moves, and how long it takes ---------------------------------------


def test_the_moved_data_is_320_tb_from_the_engines_own_counts():
    """30,000,000 fragments, each a twelfth of a 128 MB chunk."""
    fragments = sum(fragments_moved(c, N0, N1) for c in range(64)) * CHUNKS // 64
    assert fragments == moved_fragments(CHUNKS, N0, N1) == 30_000_000
    assert fragments == _step("rebalance").fragments_moved
    assert fragments * CHUNK_MB == 320 * 1_000_000 * DATA_FRAGMENTS  # exact
    assert moved_tb(CHUNKS, N0, N1) == 320
    # Half the raw space: half of every chunk's fragments.
    assert moved_tb(CHUNKS, N0, N1) * 2 == _step("rebalance").raw_tb == 640


def test_forty_tb_leave_each_old_node_and_reach_each_new_one():
    assert per_node_tb(moved_tb(CHUNKS, N0, N1), N1 - N0) == 40
    assert per_node_tb(moved_tb(CHUNKS, N0, N1), N0) == 40
    assert PLAN.per_node_tb == 40 and PLAN.old_nodes == PLAN.new_nodes == 8


def test_the_move_takes_22_2_hours_at_the_illustrative_rate():
    hours = duration_h(320, 8, 500)
    assert hours == pytest.approx(40_000_000 / 500 / 3600)
    assert round(hours, 1) == 22.2 == PLAN.hours
    # Twice the rate, half the time; the rate is the only thing it rests on.
    assert duration_h(320, 8, 1000) == pytest.approx(hours / 2)


def test_the_rate_is_labelled_illustrative():
    assert REBALANCE_MB_S_PER_NODE == 500 == PLAN.mb_s_per_node
    assert REBALANCE_RATE_ESTIMATED is True and PLAN.rate_estimated is True
    assert "illustrative" in REBALANCE_RATE_NOTE == PLAN.rate_note
    assert "Dell publishes no Smart Rebalance rate" in PLAN.rate_note


def test_a_batch_of_eight_chunks_keeps_every_node_equally_busy():
    for first in (0, 8, 3, 3_749_992):
        out, into = batch_node_load(first, N0, N1)
        assert out == {n: CHUNK_BATCH for n in range(1, N0 + 1)}, first
        assert into == {n: CHUNK_BATCH for n in range(N0 + 1, N1 + 1)}, first
    # A single chunk does too, at one fragment a node.
    out, into = batch_node_load(5, N0, N1, batch=1)
    assert set(out.values()) == set(into.values()) == {1}


# --- the order ---------------------------------------------------------------


def test_exposure_is_fifteen_sixteenths_eight_ninths_and_a_half():
    assert moved_per_chunk(N0, N1) == 8
    assert exposure_fraction("index") == 15 / 16
    assert exposure_fraction("random") == pytest.approx(8 / 9)
    assert exposure_fraction("chunk") == 1 / 2
    # The general forms, for m moved fragments per chunk.
    for m in (1, 2, 4, 8, 12):
        assert exposure_fraction("index", m) == pytest.approx((2 * m - 1) / (2 * m))
        assert exposure_fraction("random", m) == pytest.approx(m / (m + 1))
        assert exposure_fraction("chunk", m) == 0.5
    # With one moved fragment per chunk there is nothing to order.
    assert {exposure_fraction(o, 1) for o in ORDERS} == {0.5}


def test_the_reported_mean_exposure_is_20_8_19_8_and_11_1_hours():
    assert [o.id for o in PLAN.orders] == ["index", "random", "chunk"]
    assert BY["index"].exposure_hours == 20.8
    assert BY["random"].exposure_hours == 19.8
    assert BY["chunk"].exposure_hours == 11.1
    hours = duration_h(320, 8)
    for order in ORDERS:
        assert BY[order].exposure_hours == round(exposure_h(order, hours), 1)
    # Moving a chunk's fragments together halves the job's worth of waiting.
    assert exposure_fraction("chunk") * 2 == 1.0
    assert exposure_fraction("chunk") < exposure_fraction("random") < exposure_fraction("index")


def test_protected_fraction_is_monotone_and_ends_at_one():
    xs = [i / 400 for i in range(401)]
    for order in ORDERS:
        ys = [protected_fraction(order, x) for x in xs]
        assert ys[0] == 0.0 and ys[-1] == pytest.approx(1.0), order
        assert all(b >= a for a, b in zip(ys, ys[1:])), order
        assert all(0.0 <= y <= 1.0 for y in ys), order
        # Clamped outside the job.
        assert protected_fraction(order, -1) == 0.0
        assert protected_fraction(order, 2) == pytest.approx(1.0)


def test_protected_fraction_closed_forms():
    assert protected_fraction("index", 7 / 8) == 0.0
    assert protected_fraction("index", 0.5) == 0.0
    assert protected_fraction("index", 15 / 16) == pytest.approx(0.5)
    assert protected_fraction("random", 0.5) == pytest.approx(0.5 ** 8)
    assert protected_fraction("chunk", 0.3) == 0.3
    assert first_protected_fraction("index") == 7 / 8
    assert first_protected_fraction("random") == first_protected_fraction("chunk") == 0.0


def test_exposure_is_one_minus_the_area_under_the_curve():
    n = 20_000
    for order in ORDERS:
        for m in (2, 8):
            area = sum(protected_fraction(order, (i + 0.5) / n, m) for i in range(n)) / n
            assert 1 - area == pytest.approx(exposure_fraction(order, m), abs=1e-6), (order, m)


def test_an_unknown_order_is_refused():
    for call in (exposure_fraction, first_protected_fraction):
        with pytest.raises(ValueError):
            call("fastest")
    with pytest.raises(ValueError):
        protected_fraction("fastest", 0.5)


# --- the seeded event simulation ---------------------------------------------


def _moves(order: str, chunks: int, m: int, rng: random.Random) -> list[int]:
    """The chunk each move belongs to, in the order the moves are made."""
    if order == "index":
        return [c for _fragment in range(m) for c in range(chunks)]
    if order == "chunk":
        return [c for c in range(chunks) for _fragment in range(m)]
    moves = [c for c in range(chunks) for _fragment in range(m)]
    rng.shuffle(moves)
    return moves


def _simulate(order: str, chunks: int = SIM_CHUNKS, m: int = 8,
              batch: int = 1, seed: int = SEED) -> tuple[float, list[float]]:
    """Mean fraction of the job done when a chunk's last fragment lands,
    and every chunk's own fraction. One move per tick; with ``batch`` > 1 a
    whole batch of chunks counts as landed when the batch's last move is."""
    moves = _moves(order, chunks, m, random.Random(seed))
    total = len(moves)
    last = [0] * chunks
    for tick, chunk in enumerate(moves, start=1):
        last[chunk] = tick
    if batch > 1:
        for start in range(0, chunks, batch):
            done = max(last[start:start + batch])
            last[start:start + batch] = [done] * len(last[start:start + batch])
    fractions = [t / total for t in last]
    return sum(fractions) / chunks, fractions


def test_the_simulation_agrees_with_index_order_exactly():
    mean, fractions = _simulate("index")
    assert mean == pytest.approx(exposure_fraction("index", 8, SIM_CHUNKS), abs=1e-12)
    assert mean == pytest.approx(15 / 16, abs=1e-4)
    # No chunk is finished before seven eighths of the move is done.
    assert min(fractions) > 7 / 8


def test_the_simulation_agrees_with_chunk_order_exactly():
    mean, fractions = _simulate("chunk")
    assert mean == pytest.approx(exposure_fraction("chunk", 8, SIM_CHUNKS, batch=1), abs=1e-12)
    batched, _ = _simulate("chunk", batch=CHUNK_BATCH)
    assert batched == pytest.approx(exposure_fraction("chunk", 8, SIM_CHUNKS), abs=1e-12)
    assert batched == pytest.approx(1 / 2, abs=3e-3)
    # Chunks finish steadily from the start.
    assert min(fractions) == pytest.approx(1 / SIM_CHUNKS)


def test_the_simulation_agrees_with_random_order_within_a_hundredth():
    mean, _ = _simulate("random")
    assert mean == pytest.approx(8 / 9, abs=0.01)
    assert mean == pytest.approx(exposure_fraction("random", 8, SIM_CHUNKS), abs=0.01)
    # Seeded, so the same every run.
    assert mean == _simulate("random")[0]


def test_the_simulated_curve_is_the_closed_form():
    for order, tol in (("index", 1e-3), ("chunk", 1e-3), ("random", 0.03)):
        _, fractions = _simulate(order)
        for x in (0.25, 0.5, 0.875, 0.9375, 1.0):
            share = sum(f <= x for f in fractions) / SIM_CHUNKS
            assert share == pytest.approx(protected_fraction(order, x), abs=tol), (order, x)


# --- the trace and the response ----------------------------------------------


def test_the_rebalance_step_reports_320_tb_and_22_2_hours():
    s = _step("rebalance")
    assert s.step == 9
    assert s.moved_tb == 320
    assert s.rebalance_hours == 22.2
    assert s.rebalance_order == TRACE_ORDER == "chunk"
    assert s.exposure_hours == 11.1 == BY["chunk"].exposure_hours


def test_the_rebalance_fields_appear_on_the_rebalance_step_and_after_only():
    for s in TRACE:
        if s.fragments_moved:
            assert (s.moved_tb, s.rebalance_hours, s.rebalance_order, s.exposure_hours) == (
                320, 22.2, "chunk", 11.1), s.step
        else:
            assert (s.moved_tb, s.rebalance_hours, s.rebalance_order, s.exposure_hours) == (
                0, 0.0, "", 0.0), s.step
    assert [s.step for s in TRACE if s.moved_tb] == [9, 10, 11]


def test_no_key_changes_and_tolerance_is_four_after_the_step():
    s = _step("rebalance")
    assert all(t.keys_changed == 0 for t in TRACE)
    assert s.node_losses_tolerated == 4 == PLAN.tolerance_after
    assert PLAN.tolerance_during == node_losses_tolerated(N0) == 2
    assert _step("get").node_losses_tolerated == 4


def test_the_listing_is_still_the_unique_longest_stage():
    costs = [s.cycle_cost for s in TRACE]
    longest = max(costs)
    assert costs.count(longest) == 1
    assert TRACE[costs.index(longest)].phase == "list"
    assert _step("rebalance").cycle_cost == 3


def test_the_plan_is_served_with_the_trace_and_its_curves():
    body = TestClient(api).get("/api/object").json()
    served = body["rebalance"]
    assert served == PLAN.model_dump(by_alias=True)
    assert served["movedTb"] == 320 and served["hours"] == 22.2
    assert served["rateEstimated"] is True
    for row in served["orders"]:
        assert row["protected"] == curve(row["id"])
        assert len(row["protected"]) == 17
        assert row["protected"][0] == 0.0 and row["protected"][-1] == 1.0
    assert BY["index"].first_protected_hours == round(7 / 8 * duration_h(320, 8), 1) == 19.4
    assert body["trace"][9]["movedTb"] == 320
    # The same at every reading level: numbers are not prose.
    for level in (1, 5):
        assert TestClient(api).get(f"/api/object?level={level}").json()["rebalance"] == served


def test_the_plan_says_what_it_is_not():
    note = " ".join(PLAN.note.split())
    assert "not describe the product" in note
    assert "Dell does not publish" in note
    assert "not a chance of losing data" in note
    assert "foreground traffic" in note


# --- the card and the option -------------------------------------------------


def test_the_use_case_card_quotes_the_computed_figures():
    card = next(u for u in USE_CASES if u.id == "growing-a-training-lake")
    assert card.title == "Growing a 480 TB training lake"
    assert _step("rebalance").logical_tb == 480
    for level in (1, 3, 5):
        text = " ".join(" ".join(leveled(card, level).narrative).split())
        for figure in ("320", "22.2", "20.8", "19.8", "11.1"):
            assert figure in text, (level, figure)
        assert "500" in text
    standard = " ".join(" ".join(leveled(card, 3).narrative).split())
    assert "illustrative 500 MB/s" in standard
    assert "Dell publishes no Smart Rebalance rate" in standard
    assert "not a description of the product" in standard
    outcomes = {o.label: o.value for o in card.outcomes}
    assert outcomes["Data moved"] == "320 TB, 40 TB per node"
    assert "illustrative rate" in outcomes["Time to move it"]
    assert outcomes["Keys changed"] == "0"


def test_the_catalog_carries_the_rebalance_order_under_growing_the_cluster():
    scale = next(c for c in CATALOG if c.id == "scale")
    option = next(o for o in scale.options if o.id == "rebalance-order")
    assert option.name == "Rebalance order (illustrative)"
    for level in (1, 3, 5):
        text = " ".join(leveled(option, level).details.split())
        for figure in ("320", "22.2", "20.8", "19.8", "11.1"):
            assert figure in text, (level, figure)
    assert "illustrative 500 MB/s" in " ".join(leveled(option, 3).details.split())


def test_rebalance_module_is_pure():
    import app.rebalance as module

    assert_engine_is_pure(module, also_ban=["random"])
