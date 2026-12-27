"""C3 with a lost storage node (TI-033)."""

from __future__ import annotations

import copy

import pytest

from compose import Chain, Link, assert_seams, presets, run
from compose.couplings import c3_storage_to_compute_feed as c3
from compose.loader import load_engine

CHAIN = "storage-feed-node-loss"


@pytest.fixture(scope="module")
def traces():
    return run(presets.chain("storage-feed")), run(presets.chain(CHAIN))


def _config(trace):
    return next(s for s in trace.stages if s.id == "PhysicsCompute").injected_config


def _idle(trace):
    return [s["gpuIdleDueToDataPct"] for s in trace.stages[0].trace]


def _chain(scenario, loss):
    return Chain(id="t-c3-loss",
                 scenarios={"PhysicsStorage": scenario, "PhysicsCompute": presets.XE9712_FULL},
                 links=(Link("c3", "PhysicsStorage", "PhysicsCompute", {"node_loss": loss}),))


def test_the_lightning_pool_left_is_fifteen_sixteenths():
    storage = load_engine("PhysicsStorage")
    before = storage.Scenario.model_validate(presets.EXASCALE)
    after = storage.Scenario.model_validate(
        c3.reduced_scenario(presets.EXASCALE, {"at_h": 48, "pool": "lightning"}))
    a = storage.engine.pool_capacities_k(before.config)
    b = storage.engine.pool_capacities_k(after.config)
    assert b["lightning"] == pytest.approx(a["lightning"] * 15 / 16)
    assert {k: v for k, v in b.items() if k != "lightning"} == \
           {k: v for k, v in a.items() if k != "lightning"}


def test_hours_before_the_loss_are_untouched_and_saturated_hours_after_are_worse(traces):
    healthy, lossy = traces
    a, b = _idle(healthy), _idle(lossy)
    assert a[:48] == b[:48]
    assert all(y > x for x, y in zip(a[48:], b[48:]))


def test_with_headroom_the_loss_costs_nothing():
    calm = copy.deepcopy(presets.EXASCALE)
    calm["events"] = []
    calm["workload"]["iopsDemandK"] = 1000
    trace = run(_chain(calm, {"at_h": 48}))
    assert_seams(trace)
    assert _config(trace)["gpuHours"]["lost"] == 0.0


def test_both_seams_and_the_weighted_total_hold(traces):
    _, lossy = traces
    assert_seams(lossy)
    assert len(lossy.seams) == 4, "gauge, window waste, run total, starved power"
    cfg = _config(lossy)
    points, hours = cfg["operatingPoints"], cfg["gpuHours"]
    assert sum(p["hours"] for p in points) == len(lossy.stages[0].trace) == hours["storageHours"]
    assert hours["withFailure"] == pytest.approx(
        sum(p["gpuHoursOverStorageRun"] for p in points), abs=0.01)
    by_tick = sum(_idle(lossy)) / 100.0 * 72
    assert hours["withFailure"] == pytest.approx(by_tick, abs=0.005 * 72 * len(points) + 0.3)
    assert hours["lost"] == pytest.approx(hours["withFailure"] - hours["withoutFailure"], abs=0.002)
    assert hours["lost"] == pytest.approx(50.4, abs=0.001), "the figure the chain's prose quotes"
    assert hours["withFailure"] == pytest.approx(1157.04, abs=0.001)


def test_the_preset_without_a_failure_carries_no_new_field(traces):
    healthy, _ = traces
    cfg = _config(healthy)
    assert set(cfg) == {"operatingPoints"}
    assert all("gpuHoursOverStorageRun" not in p for p in cfg["operatingPoints"])


@pytest.mark.parametrize("change", [
    {"flash": {}},
    {"events": [{"atH": 10, "action": "fail-node"}]},
    {"config": {**presets.EXASCALE["config"], "product": "powerscale"}},
    {"config": {**presets.EXASCALE["config"], "lightningUnits": 1}},
])
def test_a_run_that_cannot_be_spliced_is_refused(change):
    with pytest.raises(ValueError):
        run(_chain({**presets.EXASCALE, **change}, {"at_h": 48}))
