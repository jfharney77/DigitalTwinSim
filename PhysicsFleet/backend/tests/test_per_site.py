"""TI-077: a fault strikes one site, and only that site's nodes can answer it.

Outage minutes and exposure days are per average site, so two fleets that
differ only in size must report the same figures.
"""

import pytest

from app.constants import value as C
from app.engine import simulate
from app.models import FleetConfig, Scenario, SimEvent, Workload
from app.presets import EDGE_HA, EDGE_WL


def fleet(sites: int, faults: int = 0, **kw) -> Scenario:
    return Scenario(
        config=EDGE_HA.model_copy(update={"sites": sites}),
        workload=kw.pop("workload", EDGE_WL),
        duration_d=kw.pop("duration_d", 30),
        events=[SimEvent(at_d=2, action="node-fault") for _ in range(faults)],
    )


def test_doubling_the_fleet_does_not_change_outage_per_site():
    small, big = (simulate(fleet(n, duration_d=365))[2] for n in (500, 1000))
    assert small.faults * 2 == pytest.approx(big.faults, abs=1)
    assert big.outage_minutes == pytest.approx(small.outage_minutes, rel=0.03)
    assert big.exposure_days == pytest.approx(small.exposure_days, rel=0.03)
    # Every fault is a failover: 2 minutes, shared over the sites.
    assert small.outage_minutes == pytest.approx(
        small.faults * C("ha_failover_minutes") / 500, abs=0.001)


def test_two_faults_at_different_sites_are_two_failovers():
    trace, _, summary = simulate(fleet(2, faults=2, duration_d=10))
    day = next(s for s in trace if s.t_d == 2)
    assert day.nodes_healthy == 2 and day.exposed_sites == 2
    assert summary.outage_minutes == 2 * C("ha_failover_minutes") / 2


def test_two_faults_at_one_site_are_the_no_headroom_outage():
    # One site, both of its nodes.
    one = simulate(fleet(1, faults=2, duration_d=10))[2]
    assert one.outage_minutes == C("no_headroom_outage_minutes")
    # Three faults rotate over two sites: the third returns to the first,
    # which now has no node left. The other site's failover is unaffected.
    two = simulate(fleet(2, faults=3, duration_d=10))[2]
    assert two.outage_minutes == pytest.approx(
        (C("no_headroom_outage_minutes") + C("ha_failover_minutes")) / 2)


def test_another_sites_spare_capacity_serves_nothing():
    # 15 VMs on a two-node site of 10-VM nodes: the survivor holds 10.
    crowded = Workload(vms_per_site=15, growth_pct_month=0, vm_size_capacity=10)
    trace, _, summary = simulate(fleet(10, faults=1, duration_d=10, workload=crowded))
    day = next(s for s in trace if s.t_d == 2)
    assert day.capacity_vms == 190 and day.vms_demand == 150
    assert day.vms_running == 145, "five VMs are lost, not moved to another site"
    assert summary.outage_minutes == C("no_headroom_outage_minutes") / 10


def test_availability_counts_the_average_sites_minutes():
    ungated = Scenario(
        config=FleetConfig(product="privatecloud", sites=10, nodes_per_site=8),
        workload=Workload(vms_per_site=20, growth_pct_month=0),
        duration_d=10,
        events=[SimEvent(at_d=3, action="bad-change")],
    )
    trace, _, summary = simulate(ungated)
    assert summary.availability_pct == pytest.approx(
        100.0 * (1 - summary.outage_minutes / (11 * 1440)), abs=0.0001)
    assert trace[0].exposed_sites == 0


def test_one_site_keeps_its_old_shape():
    state = simulate(fleet(1, faults=1, duration_d=10))[0][2].model_dump(by_alias=True)
    assert "exposedSites" not in state
    assert isinstance(state["exposureDaysCum"], int)
