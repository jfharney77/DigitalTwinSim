"""The paced-copy scenario (DCI-314): the join with the copy paced by its share
of the prior array, up to the cap the service floor sets. The default trace is
untouched (the golden store pins it); this one is opt-in on
``GET /api/join?scenario=paced-copy&share=<1..15>``. The moved figures are
re-derived here by hand from the stated constants."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import app.paced as paced_module
from app.engine import SERVICE_FLOOR_PCT, simulate
from app.leveling import LEVELS, variant_for
from app.main import app as api
from app.pace import PACE
from app.paced import (
    PACED,
    SCENARIO_ID,
    SHARES,
    copy_seconds,
    paced_plan,
    served_iops,
    simulate_paced,
)
from app.tour import TOUR_RESPONSE
from tests.test_engine import PROFILE
from twinkit.testing import (
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

DEFAULT = simulate()
client = TestClient(api)


def moves(trace):
    return [s for s in trace if s.phase == "rebalance"]


def test_module_is_pure():
    assert_engine_is_pure(paced_module)


def test_shares_run_from_one_to_the_floors_cap():
    assert SHARES == tuple(range(1, 100 - SERVICE_FLOOR_PCT + 1)) == tuple(PACED)
    for bad in (0, 16, -1):
        with pytest.raises(ValueError):
            simulate_paced(bad)


@pytest.mark.parametrize("share", SHARES)
def test_every_paced_trace_keeps_the_default_traces_invariants(share):
    trace = simulate_paced(share)
    assert_trace_invariants(trace, PROFILE)
    assert_deterministic(lambda: simulate_paced(share))
    base = trace[0].iops_thousands
    assert all(s.downtime_seconds == 0 for s in trace)
    assert all(100 * s.iops_thousands >= SERVICE_FLOOR_PCT * base for s in trace)
    cut = next(i for i, s in enumerate(trace) if s.phase == "cutover")
    assert all(s.iops_thousands <= 1.2 * base for s in trace[:cut])
    assert all(s.iops_thousands >= 3 * base for s in trace[cut:])
    longest = max(s.cycle_cost for s in trace)
    assert [s.phase for s in trace if s.cycle_cost == longest] == ["rebalance"]
    pcts = [s.data_on_elite_pct for s in trace]
    assert pcts == sorted(pcts)
    for s in trace:
        assert s.served_by_elite_pct == s.data_on_elite_pct
        active = set(s.active_regions)
        if s.phase == "rebalance":
            assert {"cluster-mesh", "elite-io-a", "elite-io-b"} <= active
        if s.served_by_elite_pct < 100:
            assert {"prior-io-a", "prior-io-b"} <= active
    assert trace[-1].generations_in_cluster == 2


@pytest.mark.parametrize("share", SHARES)
def test_the_window_ends_when_the_copy_does(share):
    """By hand: 1,200 TB at 5:1 is 240,000,000 MB, copied at u * 400,000 / 32
    = 125 MB/s per percent, from the mesh step at 720 s. Later steps keep
    their distance from the window's end and change nothing else."""
    seconds = round(240_000_000 / (125 * share))
    assert copy_seconds(share) == seconds
    trace = simulate_paced(share)
    assert moves(trace)[-1].elapsed_seconds == 720 + seconds
    shift = 720 + seconds - 21_600
    assert paced_plan(share).shift_seconds == shift
    assert trace[:6] == DEFAULT[:6]
    for d, p in zip(DEFAULT[7:], trace[8:], strict=True):
        assert p == d.model_copy(update=dict(
            step=d.step + 1, elapsed_seconds=d.elapsed_seconds + shift))


@pytest.mark.parametrize("share", SHARES)
def test_the_share_moved_is_the_clocks_share_of_the_window(share):
    trace = simulate_paced(share)
    start, end = 720, moves(trace)[-1].elapsed_seconds
    for s in trace:
        frac = min(max(s.elapsed_seconds - start, 0), end - start) / (end - start)
        assert abs(s.data_on_elite_pct - 100 * frac) <= 0.5, (share, s.step)
    # The default's mid-copy step keeps its place in the window.
    assert moves(trace)[1].data_on_elite_pct == moves(DEFAULT)[0].data_on_elite_pct == 66


def test_the_plan_is_the_pace_panels_row():
    for row in PACE.rows:
        plan = paced_plan(row.copy_share_pct)
        assert plan.copy_rate_mb_per_s == row.copy_rate_mb_per_s
        assert plan.copy_hours == row.reduced_hours
        assert plan.prior_hosts_iops_thousands == row.host_iops_thousands
    cap = paced_plan()
    assert (cap.copy_share_pct, cap.copy_seconds, cap.copy_hours) == (15, 128_000, 35.6)
    assert cap.default_copy_hours == PACE.window_hours == 5.8


@pytest.mark.parametrize("share, first, middle", [
    # 250 (1 - m)(1 - u) + 300 m, half up. m = 3 %, 2 %, under 1 %, under 1 %
    # an hour in; 66 % at the middle step.
    (15, 215, 270), (8, 231, 276), (2, 245, 281), (1, 248, 282),
])
def test_served_iops_is_the_taxed_prior_share_plus_the_moved_share(share, first, middle):
    steps = moves(simulate_paced(share))
    assert [s.iops_thousands for s in steps] == [first, middle, 300]
    for s in steps:
        m, u = s.data_on_elite_pct / 100, share / 100
        exact = 250 * (1 - m) * (1 - u) + 300 * m
        assert abs(s.iops_thousands - exact) <= 0.5


def test_untaxed_it_is_the_default_traces_own_figure():
    for s in moves(DEFAULT):
        assert served_iops(s.data_on_elite_pct, 0) == s.iops_thousands


def test_a_gentler_copy_keeps_hosts_faster_and_takes_longer():
    firsts = [moves(simulate_paced(p))[0].iops_thousands for p in SHARES]
    ends = [copy_seconds(p) for p in SHARES]
    assert firsts == sorted(firsts, reverse=True) and firsts[0] > firsts[-1]
    assert all(a > b for a, b in zip(ends, ends[1:]))
    assert all(f < DEFAULT[0].iops_thousands for f in firsts), "the copy must show its cost"


@pytest.mark.parametrize("share", SHARES)
def test_the_new_prose_quotes_its_own_numbers_at_every_level(share):
    for s in moves(simulate_paced(share))[:2]:
        texts = [variant_for(s.description, level) for level in LEVELS]
        assert len(set(texts)) == 5 and len(texts[0]) > len(texts[4])
        for level, text in zip(LEVELS, texts):
            assert f"{s.iops_thousands}K" in text, level
            assert f"{share}%" in text or f"{100 - share}%" in text, level


def test_the_route_is_opt_in_and_the_default_is_unchanged():
    default = client.get("/api/join").json()
    assert set(default) == {"trace", "viz"}
    assert client.get("/api/join?scenario=live-join").json() == default
    body = client.get(f"/api/join?scenario={SCENARIO_ID}").json()
    assert set(body) == {"scenario", "pace", "trace", "viz"}
    assert len(body["trace"]) == 12 and body["pace"]["copySharePct"] == 15
    assert body == client.get(f"/api/join?scenario={SCENARIO_ID}&share=15").json()
    gentle = client.get(f"/api/join?scenario={SCENARIO_ID}&share=8").json()
    assert gentle["pace"]["copyHours"] == 66.7
    assert client.get("/api/join?scenario=nope").status_code == 404
    for bad in (0, 16):
        assert client.get(f"/api/join?scenario={SCENARIO_ID}&share={bad}").status_code == 422
    # The default trace has no share to set, so it says so and does not ignore it.
    assert client.get("/api/join?share=8").status_code == 422
    assert [s["id"] for s in client.get("/api/scenarios").json()] == ["live-join", SCENARIO_ID]


def test_the_tour_still_plays_the_default_trace():
    """The signature step is unmoved: it points at the default trace's join."""
    sig = next(s for s in TOUR_RESPONSE.tour.steps if s.id == "zero-downtime-join")
    assert DEFAULT[sig.trace_cursor].phase == "join"
