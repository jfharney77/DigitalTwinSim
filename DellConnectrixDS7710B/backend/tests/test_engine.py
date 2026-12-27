"""Full-trace invariants for the DS-7710B two-fabric engine, plus the four
functions the one idea rests on, pinned directly."""

from __future__ import annotations

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    ARITHMETIC,
    BUILDS,
    HOSTS,
    LATE_HOST,
    PORT_OF,
    SWITCH_A,
    SWITCH_B,
    Port,
    Switch,
    fabric_event_outage,
    outage,
    paths,
    paths_up,
    pod_needed,
    port_online,
    ports_licensed,
    simulate,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "off", "boot", "login", "zoning", "io", "grow",
    "pod", "io2", "unitfail", "failover", "steady",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)


def _phase(trace, name):
    return next(s for s in trace if s.phase == name)


def _switches(kits=1, cabled=9, a_ok=True, b_ok=True):
    return (
        Switch(SWITCH_A, "A", ports_licensed(kits), cabled, a_ok),
        Switch(SWITCH_B, "B", ports_licensed(kits), cabled, b_ok),
    )


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


def test_every_phase_is_visited_once():
    assert [s.phase for s in simulate()] == PHASE_ORDER


# --- the four functions ---------------------------------------------------------


@pytest.mark.parametrize("devices,kits", [
    (0, 0), (8, 0), (9, 1), (16, 1), (17, 2), (24, 2), (25, 2),
])
def test_pod_needed(devices, kits):
    assert pod_needed(devices) == kits


def test_ports_licensed_grows_in_eights_to_24():
    assert [ports_licensed(k) for k in range(4)] == [8, 16, 24, 24]


def test_port_online_needs_cable_licence_and_unit():
    sw = Switch(SWITCH_A, "A", 8, 9, True)
    assert port_online(Port(SWITCH_A, 8, "host-6"), sw)
    assert not port_online(Port(SWITCH_A, 9, "host-7"), sw)          # unlicensed
    assert not port_online(Port(SWITCH_A, 10, "x"), Switch(SWITCH_A, "A", 16, 9, True))  # not cabled
    assert not port_online(Port(SWITCH_A, 1, "array-1"), sw._replace(unit_ok=False))


def test_paths_up_counts_one_per_fabric():
    assert paths_up("host-1", _switches()) == 2
    assert paths_up("host-1", _switches(a_ok=False)) == 1
    assert paths_up("host-1", _switches(a_ok=False, b_ok=False)) == 0
    assert paths_up("host-1", _switches(), zoned=False) == 0
    assert paths_up(LATE_HOST, _switches(kits=0)) == 0
    assert [p.switch for p in paths("host-5", _switches(a_ok=False))] == [SWITCH_B]


def test_the_three_build_table():
    """One switch: a switch failure takes every host. Two fabrics: no host.
    ISL: no host on a switch failure, every host on a fabric event."""
    hosts = len(HOSTS)
    assert outage("one-switch", SWITCH_A) == hosts
    assert outage("two-fabric", SWITCH_A) == 0
    assert outage("isl", SWITCH_A) == 0
    assert outage("one-switch", None) == 0
    assert fabric_event_outage("two-fabric") == 0
    assert fabric_event_outage("isl") == hosts
    assert fabric_event_outage("one-switch") == hosts
    rows = {b.build: b for b in ARITHMETIC.builds}
    assert set(rows) == set(BUILDS)
    assert (rows["one-switch"].ports_lost_per_host, rows["one-switch"].paths_left_per_lun) == (2, 0)
    assert (rows["two-fabric"].ports_lost_per_host, rows["two-fabric"].paths_left_per_lun) == (1, 1)
    assert (rows["isl"].ports_lost_per_host, rows["isl"].paths_left_per_lun) == (1, 1)
    with pytest.raises(ValueError):
        outage("three-fabric", SWITCH_A)


# --- the trace -----------------------------------------------------------------


def test_no_host_is_ever_without_a_path():
    for s in simulate():
        assert s.hosts_without_a_path == 0, s.step


def test_the_counterfactual_is_every_host_at_unitfail():
    trace = simulate()
    fail = _phase(trace, "unitfail")
    assert fail.hosts_without_a_path_one_switch == fail.hosts_in_service == len(HOSTS) == 7
    for s in trace:
        expected = s.hosts_in_service if SWITCH_A not in s.switches_up else 0
        assert s.hosts_without_a_path_one_switch == expected, s.step


def test_the_claim_is_tested_with_switch_a_really_stopped():
    trace = simulate()
    down = [s for s in trace if s.hosts_in_service and SWITCH_A not in s.switches_up]
    assert [s.phase for s in down] == ["unitfail", "failover"]
    for s in down:
        assert s.online_ports_a == [] and s.min_paths_per_lun == 1
        assert s.paths_up == s.hosts_in_service


def test_the_ninth_device_port_is_offline_until_pod_and_online_after():
    port = PORT_OF[LATE_HOST]
    assert port == 9
    trace = simulate()
    pod = PHASE_ORDER.index("pod")
    for i, s in enumerate(trace):
        if s.ports_cabled >= port and i < pod:
            assert port not in s.online_ports_a and port not in s.online_ports_b, s.step
            assert s.ports_licensed == 8 and s.hosts_waiting == 1
        if i >= pod and SWITCH_A in s.switches_up:
            assert port in s.online_ports_a and port in s.online_ports_b, s.step
    grow = _phase(trace, "grow")
    assert (grow.ports_cabled, grow.ports_licensed, grow.pod_needed, grow.pod_kits) == (9, 8, 1, 0)
    assert _phase(trace, "pod").ports_licensed == 16


def test_licensed_and_cabled_are_two_counters():
    trace = simulate()
    assert any(s.ports_cabled > s.ports_licensed for s in trace)
    for s in trace:
        assert s.ports_licensed == ports_licensed(s.pod_kits)
        assert s.pod_needed == pod_needed(s.ports_cabled)
        for ports in (s.online_ports_a, s.online_ports_b):
            assert all(p <= min(s.ports_cabled, s.ports_licensed) for p in ports)


def test_every_counter_follows_from_the_ports_online():
    for s in simulate():
        assert s.logins == len(s.online_ports_a) + len(s.online_ports_b)
        if s.hosts_in_service:
            assert s.min_paths_per_lun == (2 if len(s.switches_up) == 2 else 1)
            assert s.paths_up == s.hosts_in_service * s.min_paths_per_lun


def test_each_fabric_is_zoned_on_its_own():
    s = _phase(simulate(), "zoning")
    assert s.zones_a == s.zones_b == 6
    assert _phase(simulate(), "login").zones_a == 0


def test_the_wait_for_the_repair_is_the_longest_stage():
    trace = simulate()
    top = max(s.cycle_cost for s in trace)
    assert [s.phase for s in trace if s.cycle_cost == top] == ["failover"]


def test_lit_regions_agree_with_the_switch_states():
    for s in simulate():
        lit = set(s.active_regions)
        if SWITCH_A not in s.switches_up:
            assert SWITCH_A not in lit, s.step
        if s.phase in ("io", "io2", "unitfail", "failover", "steady"):
            assert {f"host-{i}" for i in range(1, s.hosts_in_service + 1)} <= lit, s.step
    assert "no-isl" not in {r for s in simulate() for r in s.active_regions}


def test_elapsed_time_is_monotonic():
    ts = [s.elapsed_seconds for s in simulate()]
    assert ts == sorted(ts) and ts[0] == 0
