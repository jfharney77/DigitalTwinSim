"""TI-068: where the scheduler puts an all-to-all job decides how much of it
crosses the spine."""

from __future__ import annotations

import pytest

from app.engine import job_leaf_endpoints, leaf_uplink_demand, simulate
from app.models import FabricConfig, Scenario, SimEvent, Workload
from app.presets import GUIDED_SCENARIOS, SN6000_ADAPTIVE, X800_FABRIC
from app.validation import validate

# The spec's worked fabric: 4 leaves of 16 at 400 Gb/s, two 800 Gb/s uplinks.
CFG = SN6000_ADAPTIVE.model_copy(update={"spines": 2, "leaves": 4})


def job(size: int, placement: str = "packed", **kw) -> Workload:
    return Workload(pattern="alltoall", job_endpoints=size, placement=placement, **kw)


def run(wl: Workload, cfg: FabricConfig = CFG, **kw):
    return simulate(Scenario(config=cfg, workload=wl, duration_s=20, **kw))[0]


@pytest.mark.parametrize("size,placement,per_leaf,pct", [
    (16, "packed", 0.0, 0.0),
    (16, "spread", 1280.0, 80.0),
    (64, "packed", 4876.0, 305.0),
    (64, "spread", 4876.0, 305.0),
])
def test_the_table(size, placement, per_leaf, pct):
    busiest = max(leaf_uplink_demand(CFG, job(size, placement)))
    assert busiest == pytest.approx(per_leaf, abs=1.0)
    assert 100.0 * busiest / (2 * 800) == pytest.approx(pct, abs=0.5)
    state = run(job(size, placement))[5]
    assert state.job.busiest_uplink_pct == pytest.approx(pct, abs=0.5)
    assert max(state.job.leaf_uplink_gbps) == pytest.approx(per_leaf, abs=1.0)


@pytest.mark.parametrize("size", [2, 9, 16])
def test_a_packed_job_that_fits_one_leaf_touches_no_uplink(size):
    for state in run(job(size)):
        assert set(state.link_load.values()) == {0.0}
        assert state.worst_link_pct == state.mean_link_pct == 0.0
        assert state.delivered_gbps == state.demanded_gbps == size * 400
        assert state.ecmp is None


def test_spreading_never_lowers_what_crosses_the_spine():
    for leaves, per_leaf in ((4, 16), (3, 5), (8, 2)):
        cfg = CFG.model_copy(update={"leaves": leaves, "endpoints_per_leaf": per_leaf})
        for size in range(2, leaves * per_leaf + 1):
            packed = sum(leaf_uplink_demand(cfg, job(size)))
            spread = sum(leaf_uplink_demand(cfg, job(size, "spread")))
            assert spread >= packed - 1e-6, (leaves, per_leaf, size)


def test_but_the_busiest_leaf_can_be_lower_spread_than_packed():
    """A job that fills two leaves sends 16 x 16/31 of an endpoint's rate up
    each; spread, each leaf has 8 endpoints and sends 8 x 24/31."""
    packed = max(leaf_uplink_demand(CFG, job(32)))
    spread = max(leaf_uplink_demand(CFG, job(32, "spread")))
    assert packed == pytest.approx(16 * 400 * 16 / 31)
    assert spread == pytest.approx(8 * 400 * 24 / 31)
    assert spread < packed


def test_a_job_filling_the_fabric_is_the_same_either_way():
    a, b = run(job(64)), run(job(64, "spread"))
    for x, y in zip(a, b):
        assert x.model_dump(exclude={"job"}) == y.model_dump(exclude={"job"})


def test_the_busiest_leaf_of_an_uneven_job_feeds_the_links():
    # 40 endpoints packed: 16, 16, 8. The full leaves send the most.
    wl = job(40)
    assert job_leaf_endpoints(CFG, wl) == [16, 16, 8, 0]
    up = leaf_uplink_demand(CFG, wl)
    assert up[0] == up[1] > up[2] > up[3] == 0.0
    # 18 spread: 5, 5, 4, 4.
    wl = job(18, "spread")
    assert job_leaf_endpoints(CFG, wl) == [5, 5, 4, 4]
    state = run(wl)[5]
    assert state.job.busiest_uplink_pct == pytest.approx(100 * 5 * 400 * 13 / 17 / 1600, abs=0.05)
    assert state.worst_link_pct == max(state.link_load.values())
    assert state.worst_link_pct == state.link_load["l0-s0"]


def test_leaf_zero_is_always_a_busiest_leaf():
    """The worst link and the gray link are drawn on leaf 0."""
    for leaves, per_leaf in ((4, 16), (3, 5), (16, 3)):
        cfg = CFG.model_copy(update={"leaves": leaves, "endpoints_per_leaf": per_leaf})
        for size in range(2, leaves * per_leaf + 1):
            for placement in ("packed", "spread"):
                up = leaf_uplink_demand(cfg, job(size, placement))
                assert up[0] == pytest.approx(max(up)), (leaves, per_leaf, size, placement)


def test_a_leaf_without_the_job_has_idle_uplinks():
    state = run(job(40))[5]
    assert state.link_load["l3-s0"] == state.link_load["l3-s1"] == 0.0


def test_only_the_crossing_traffic_is_dropped():
    lossy = CFG.model_copy(update={"lossless_roce": False})
    state = run(job(64), lossy)[5]
    worst = state.job.leaf_uplink_gbps[0] / 1600
    excess = (worst * (1 + state.ecmp.imbalance) - 1) / (worst * (1 + state.ecmp.imbalance))
    assert state.lost_gbps == pytest.approx(state.job.crossing_gbps * excess, rel=1e-3)
    assert state.delivered_gbps + state.lost_gbps == pytest.approx(state.demanded_gbps, abs=0.1)


def test_a_job_on_one_leaf_pays_nothing_for_a_gray_uplink():
    cfg = CFG.model_copy(update={"spines": 4})
    events = [SimEvent(at_s=5, action="gray-failure", value=-1.25)]
    local = run(job(16), cfg, events=events)[10]
    assert local.goodput_penalty_pct == 0.0 and local.drain_advice is None
    spread = run(job(16, "spread"), cfg, events=events)[10]
    assert spread.goodput_penalty_pct > 0.0
    assert spread.delivered_gbps < spread.demanded_gbps


def test_the_job_derives_the_demand_and_is_clamped_to_the_fabric():
    state = run(job(500, demand_gbps=7))[0]
    assert state.job.endpoints == 64 and state.demanded_gbps == 64 * 400
    rules = validate(Scenario(config=CFG, workload=job(500)))
    assert any(v.rule_id == "job" and v.level == "warning" for v in rules)


@pytest.mark.parametrize("cfg,pattern", [
    (CFG, "uniform"),
    (FabricConfig(product="e3200", spines=1, uplink_gbps=10, downlink_gbps=1), "alltoall"),
])
def test_the_job_is_ignored_where_it_does_not_apply(cfg, pattern):
    wl = Workload(pattern=pattern, demand_gbps=40, job_endpoints=8)
    plain = Workload(pattern=pattern, demand_gbps=40)
    assert [s.model_dump() for s in run(wl, cfg)] == [s.model_dump() for s in run(plain, cfg)]
    rules = validate(Scenario(config=cfg, workload=wl))
    assert any(v.rule_id == "job" and v.level == "warning" for v in rules)


def test_unset_fields_are_off_the_wire():
    wl = Workload().model_dump(by_alias=True)
    assert "jobEndpoints" not in wl and "placement" not in wl
    assert "job" not in run(Workload(), X800_FABRIC)[0].model_dump(by_alias=True)
    assert run(job(16))[0].model_dump(by_alias=True)["job"]["leafEndpoints"] == [16, 0, 0, 0]


def test_the_guided_scenario_reads_as_its_narration_says():
    scenario = next(g for g in GUIDED_SCENARIOS if g.id == "placement").scenario
    trace = simulate(scenario)[0]
    packed, spread = trace[200], trace[400]
    assert packed.worst_link_pct == 0.0
    assert spread.job.leaf_uplink_gbps == [1280.0] * 4
    assert spread.job.crossing_gbps == 5120.0
    assert spread.worst_link_pct == pytest.approx(80, abs=1)
    assert all(s.pause_events_s == 0 and s.lost_gbps == 0 for s in trace)
