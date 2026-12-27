"""The replication-window scenarios (DCI-395)."""

from __future__ import annotations

import itertools

import pytest
from fastapi.testclient import TestClient

import app.replication as replication_module
from app.anatomy import ANATOMY
from app.engine import simulate
from app.leveling import LEVELS, leveled, registry
from app.main import app
from app.models import WindowResponse
from app.replication import (
    BIG_CHANGE_ID,
    MAX_CATCHUP_DAYS,
    SCENARIOS,
    TEN_GIG_ID,
    simulate_window,
)
from app.window import max_unique_tb, open_hours
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

FIRST = TraceProfile(phases=["ready", "seed", "sealed", "daily", "steady"], anatomy=ANATOMY)
EXTENDED = TraceProfile(phases=["normal", "change", "sync", "settled"], anatomy=ANATOMY)
BIG = TraceProfile(phases=["normal", "change", "sync", "catchup", "settled"], anatomy=ANATOMY)
STUCK = TraceProfile(phases=["normal", "change", "sync", "catchup", "behind"], anatomy=ANATOMY)
client = TestClient(app)

SWEEP = [
    dict(preset=preset, link_gbps=link, eta=eta, setup_min=setup, window_h=window,
         change_pct=change, on_overrun=policy)
    for preset, link, eta, setup, window, change, policy in itertools.product(
        (TEN_GIG_ID, BIG_CHANGE_ID), (5, 10, 25, 100), (0.7, 0.9), (0, 5),
        (1, 4), (1, 10, 60, 100), ("extend", "stop"),
    )
]


def test_trace_invariants_and_purity():
    assert_trace_invariants(simulate_window(), FIRST)
    assert_trace_invariants(simulate_window(BIG_CHANGE_ID), EXTENDED)
    assert_trace_invariants(simulate_window(BIG_CHANGE_ID, on_overrun="stop"), BIG)
    stuck = simulate_window(BIG_CHANGE_ID, on_overrun="stop", change_pct=100)
    assert_trace_invariants(stuck, STUCK)
    assert_deterministic(simulate_window)
    assert_engine_is_pure(replication_module)


def test_the_happy_path_is_untouched_and_is_where_this_starts():
    main = {s.phase: s for s in simulate()}
    assert (main["replicate"].elapsed_hours, main["airgap"].elapsed_hours) == (721, 722)
    assert "gapOpenHours" not in main["replicate"].model_dump(by_alias=True)
    first = simulate_window()[0]
    assert (first.logical_tb, first.stored_tb, first.elapsed_hours) == (
        main["dedupe"].logical_tb, main["dedupe"].stored_tb, main["dedupe"].elapsed_hours
    )


def test_ten_gig_vault_is_hours_once_then_minutes_a_day():
    trace = simulate_window()
    assert [s.phase for s in trace] == ["ready", "seed", "sealed", "daily", "steady"]
    seed, daily = trace[1], trace[3]
    assert (seed.unique_tb_sent, seed.gap_open_hours, seed.transfer_hours) == (25, 6.26, 6.17)
    assert seed.elapsed_hours == 726.26 and seed.exposure_pct == 26.1
    assert (daily.unique_tb_sent, daily.gap_open_hours, daily.exposure_pct) == (1, 0.33, 1.4)
    assert [s.vault_tb for s in trace] == [0, 25, 25, 26, 26]
    assert all(s.window_carries_tb == 3.71 for s in trace)
    assert "6.3 hours" in trace[1].label and "20 minutes a day" in trace[4].label


def test_big_change_extended_runs_to_the_end():
    trace = simulate_window(BIG_CHANGE_ID)
    assert [s.phase for s in trace] == ["normal", "change", "sync", "settled"]
    change, sync = trace[1], trace[2]
    assert change.waiting_tb == 11  # 10 TB rewritten plus the day's 1 TB
    assert (sync.unique_tb_sent, sync.gap_open_hours, sync.exposure_pct) == (11, 2.8, 11.7)
    assert sync.waiting_tb == 0 and not sync.sync_stopped
    assert trace[-1].syncs_stopped == 0


def test_big_change_stopped_leaves_the_vault_behind_for_three_days():
    trace = simulate_window(BIG_CHANGE_ID, on_overrun="stop")
    assert [s.phase for s in trace] == [
        "normal", "change", "sync", "catchup", "catchup", "catchup", "settled"
    ]
    assert [s.waiting_tb for s in trace[2:6]] == [7.29, 4.58, 1.86, 0]
    assert [s.sync_stopped for s in trace[2:6]] == [True, True, True, False]
    assert all(s.gap_open_hours <= s.window_h for s in trace)
    assert trace[5].gap_open_hours == 0.79 and trace[-1].syncs_stopped == 3
    # The same change, never silently: the policy is on every state.
    assert {s.on_overrun for s in trace} == {"stop"}


def test_a_change_too_big_ends_behind_and_says_so():
    trace = simulate_window(BIG_CHANGE_ID, on_overrun="stop", change_pct=100)
    assert trace[-1].phase == "behind" and trace[-1].waiting_tb > 0
    assert [s.phase for s in trace].count("catchup") == MAX_CATCHUP_DAYS


@pytest.mark.parametrize("params", SWEEP)
def test_the_ledgers_close_on_every_step(params):
    trace = simulate_window(**params)
    carries = max_unique_tb(params["link_gbps"], params["eta"], params["window_h"], params["setup_min"])
    for prev, s in zip([None, *trace], trace):
        assert s.waiting_tb == pytest.approx(s.stored_tb - s.vault_tb, abs=0.011)
        assert 0 <= s.vault_tb <= s.stored_tb + 0.011
        assert ("gap" in s.active_regions) == (s.phase in ("seed", "daily", "normal", "sync", "catchup"))
        if "gap" in s.active_regions:
            assert s.gap_open_hours == pytest.approx(s.transfer_hours + s.setup_min / 60, abs=0.011)
            assert s.gap_open_hours == pytest.approx(
                open_hours(s.unique_tb_sent, s.link_gbps, s.eta, s.setup_min), abs=0.02
            )
            assert prev is None or s.vault_tb == pytest.approx(prev.vault_tb + s.unique_tb_sent, abs=0.021)
            if s.sync_stopped:
                assert s.gap_open_hours == s.window_h
                assert s.unique_tb_sent == pytest.approx(carries, abs=0.011)
                assert s.waiting_tb > 0
            else:
                assert s.waiting_tb == pytest.approx(0, abs=0.011)
        elif prev is not None:
            assert s.vault_tb == prev.vault_tb
    if params["on_overrun"] == "extend" or params["preset"] == TEN_GIG_ID:
        assert not any(s.sync_stopped for s in trace)
    assert all(b.vault_tb >= a.vault_tb for a, b in zip(trace, trace[1:]))


def test_an_ordinary_day_must_fit_the_window():
    with pytest.raises(ValueError, match="ordinary day must fit"):
        simulate_window(BIG_CHANGE_ID, link_gbps=1)
    assert simulate_window(TEN_GIG_ID, link_gbps=1)[1].gap_open_hours > 48


def test_prose_is_leveled_and_no_parameters_collide():
    for params in SWEEP:
        simulate_window(**params)
    reg = registry()
    runs = (
        simulate_window() + simulate_window(BIG_CHANGE_ID)
        + simulate_window(BIG_CHANGE_ID, on_overrun="stop")
        + simulate_window(BIG_CHANGE_ID, on_overrun="stop", change_pct=100)
    )
    for s in runs:
        variants = reg[s.description]
        assert set(variants) == set(LEVELS), s.label
        assert len(variants[1]) > len(variants[5]), s.label
    for info in SCENARIOS:
        for text in (info.intro, info.counters_note):
            assert set(reg[text]) == set(LEVELS)
            assert len(reg[text][1]) > len(reg[text][5])
    base = WindowResponse(scenario=TEN_GIG_ID, trace=simulate_window())
    assert leveled(base, 3).model_dump() == base.model_dump()


def test_the_endpoints():
    for preset in (TEN_GIG_ID, BIG_CHANGE_ID):
        got = client.get(f"/api/lifecycle?scenario={preset}&level=1").json()
        posted = client.post("/api/lifecycle/window?level=1", json={"preset": preset}).json()
        assert got == posted and got["scenario"] == preset
    held = client.post(
        "/api/lifecycle/window", json={"preset": BIG_CHANGE_ID, "onOverrun": "stop"}
    ).json()["trace"]
    assert held[2]["syncStopped"] and held[2]["waitingTb"] == 7.29
    for bad in ({"linkGbps": 0.5}, {"eta": 1.2}, {"windowH": 0.1}, {"onOverrun": "ignore"},
                {"preset": "nope"}, {"preset": BIG_CHANGE_ID, "linkGbps": 1}):
        assert client.post("/api/lifecycle/window", json=bad).status_code == 422
    assert client.get("/api/lifecycle?scenario=nope").status_code == 404
    listed = [s["id"] for s in client.get("/api/scenarios").json()]
    assert listed == ["attack-recovery", "cleaning-gc", "encrypted-nightly", TEN_GIG_ID, BIG_CHANGE_ID]
    assert all("dell.com" in src.url for info in SCENARIOS for src in info.sources)


def test_the_viz_declarations_hold():
    from twinkit.viz import assert_viz

    for preset in (TEN_GIG_ID, BIG_CHANGE_ID):
        assert_viz(client.get(f"/api/lifecycle?scenario={preset}").json())
