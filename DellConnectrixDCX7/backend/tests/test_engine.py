"""Full-trace invariants for the ED-DCX7 fabric engine, plus the rule the one
idea rests on, pinned directly (house style: assert over the whole simulate()
trace, no HTTP layer)."""

from __future__ import annotations

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    BASE_GBPS,
    CHASSIS,
    CONTROL,
    CORES,
    DEVICES,
    HOSTS,
    MANAGER,
    PORT_BLADES,
    PROBE,
    SERVICES,
    SLOW_DEVICE,
    TARGETS,
    VICTIM,
    VICTIM_STALL_MICROS,
    ZONES,
    deliver,
    frames_per_second,
    sent_without_credit,
    simulate,
    stalled_rate,
    transmit,
    visible_targets,
    zoned,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "off", "boot", "link", "flogi", "nameserver", "zoning", "plogi",
    "io", "probe", "slowdrain", "quarantine", "steady",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
TRAFFIC_PHASES = {"io", "probe", "slowdrain", "quarantine", "steady"}
CONTROL_PLANE = {*CONTROL, *SERVICES, MANAGER}


def _phase(name: str):
    states = [s for s in simulate() if s.phase == name]
    assert states, name
    return states


def _pair(key: str) -> tuple[str, str]:
    a, b = key.split(">")
    return a, b


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


# --- the rule, pinned directly -----------------------------------------------


def test_two_ports_may_talk_only_if_a_zone_names_both():
    assert zoned("host-h1", "stor-s1")
    assert zoned("host-h2", "stor-s2")
    assert zoned("host-h3", "stor-s2")
    assert not zoned("host-h3", "stor-s1")
    assert not zoned("host-h1", "stor-s2")
    for a in DEVICES:
        assert not zoned(a, a)
        for b in DEVICES:
            assert zoned(a, b) == zoned(b, a)


def test_hosts_sharing_a_target_cannot_reach_each_other():
    """Zones are written per host: two hosts zoned to the same array port
    still share no zone, so neither can address the other."""
    assert zoned("host-h2", "stor-s2") and zoned("host-h3", "stor-s2")
    for a in HOSTS:
        for b in HOSTS:
            assert not zoned(a, b)


def test_default_zoning_is_no_access():
    """A port in no zone reaches nothing; an empty zone set reaches nothing."""
    assert not zoned("host-h9", "stor-s1")
    for a in DEVICES:
        for b in DEVICES:
            assert not zoned(a, b, zones={})


def test_the_name_server_answers_with_zone_members_only():
    assert visible_targets("host-h1") == ["stor-s1"]
    assert visible_targets("host-h2") == ["stor-s2"]
    assert visible_targets("host-h3") == ["stor-s2"]
    for h in HOSTS:
        hidden = set(TARGETS) - set(visible_targets(h))
        assert hidden, f"{h} sees every target: the filter is not being tested"


def test_enforcement_is_what_keeps_the_probe_out():
    """The same offer, with enforcement off, is delivered across the zone
    boundary. That is what makes the zero in the trace a tested zero."""
    assert not zoned(PROBE[0], PROBE[1])
    assert deliver([PROBE]) == {"in_zone": 0, "outside_zone": 0, "discarded": 1}
    assert deliver([PROBE], enforce=False)["outside_zone"] == PROBE[2]
    # One zone for everyone would have let it through as "in zone".
    flat = {"everyone": tuple(DEVICES)}
    assert deliver([PROBE], zones=flat)["in_zone"] == PROBE[2]


def test_every_offered_frame_is_delivered_or_discarded():
    offers = [(a, b, 7) for a in DEVICES for b in DEVICES if a != b]
    out = deliver(offers)
    assert out["in_zone"] + out["discarded"] == 7 * len(offers)
    assert out["outside_zone"] == 0
    assert out["in_zone"] == 7 * 2 * len(ZONES)  # each zoned pair, both directions


@pytest.mark.parametrize("credits", [0, 1, 8, 24_000])
@pytest.mark.parametrize("wanted", [0, 1, 9, 100_000])
def test_a_port_never_sends_more_than_its_credits(credits, wanted):
    sent, waiting = transmit(credits, wanted)
    assert sent <= credits
    assert sent + waiting == wanted
    assert sent_without_credit(credits, wanted) == 0


def test_no_credit_means_wait_not_send():
    assert transmit(0, 50) == (0, 50)


# --- the trace ---------------------------------------------------------------


def test_no_frame_is_ever_delivered_outside_a_zone():
    """The hero counter, on every step."""
    for s in simulate():
        assert s.frames_outside_zone == 0, s.step


def test_the_zero_is_tested_not_assumed():
    """Before the probe nothing has been discarded; at the probe exactly the
    probe frame is, and the count never falls afterwards."""
    trace = simulate()
    for s in trace:
        if PHASE_ORDER.index(s.phase) < PHASE_ORDER.index("probe"):
            assert s.frames_discarded_by_zoning == 0, s.step
        else:
            assert s.frames_discarded_by_zoning == PROBE[2], s.step
    (probe,) = _phase("probe")
    assert probe.blocked_path == [PROBE[0], PROBE[1]]
    assert all(not s.blocked_path for s in trace if s.phase != "probe")


def test_the_prober_is_genuinely_inside_the_fabric():
    """The claim is about a device that is cabled, logged in, registered and
    zoned elsewhere, attached like every other host. Not an outsider."""
    (probe,) = _phase("probe")
    src, dst = probe.blocked_path
    assert src in HOSTS and dst in TARGETS
    assert probe.devices_logged_in == len(DEVICES)
    assert probe.names_registered == len(DEVICES)
    assert visible_targets(src), "the prober has a legitimate zone"
    assert dst not in visible_targets(src)
    assert src in probe.active_regions and dst in probe.active_regions
    # Its legitimate flow is running at the same moment.
    assert probe.flow_gbps[f"{src}>{visible_targets(src)[0]}"] > 0


def test_the_probe_disturbs_nothing():
    (io,) = _phase("io")
    (probe,) = _phase("probe")
    assert probe.flow_gbps == io.flow_gbps


def test_every_flow_is_inside_a_zone():
    for s in simulate():
        for key, gbps in s.flow_gbps.items():
            assert zoned(*_pair(key)), (s.step, key)
            assert gbps >= 0
        assert s.io_gbps == pytest.approx(sum(s.flow_gbps.values()))


def test_no_frame_is_ever_sent_without_a_credit():
    for s in simulate():
        assert s.frames_sent_without_credit == 0, s.step


def test_permission_comes_in_order():
    """Link, then fabric login, then registration, then zoning, then port
    login, then I/O. Each counter is zero until its phase and full after."""
    seen = {s.phase: s for s in simulate()}
    assert seen["link"].devices_logged_in == 0
    assert seen["flogi"].devices_logged_in == len(DEVICES)
    assert seen["flogi"].names_registered == 0
    assert seen["nameserver"].names_registered == len(DEVICES)
    assert seen["nameserver"].zones_active == 0
    assert seen["zoning"].zones_active == len(ZONES)
    assert seen["zoning"].port_logins == 0
    assert seen["plogi"].port_logins == len(ZONES)
    assert seen["plogi"].io_gbps == 0
    assert seen["io"].io_gbps > 0


def test_counters_never_run_backwards():
    trace = simulate()
    for name in (
        "devices_logged_in", "names_registered", "zones_active", "port_logins",
        "frames_discarded_by_zoning",
    ):
        values = [getattr(s, name) for s in trace]
        assert values == sorted(values), name


def test_no_io_before_port_login():
    for s in simulate():
        if s.io_gbps > 0:
            assert s.port_logins == len(ZONES)
            assert s.phase in TRAFFIC_PHASES
        if s.phase in TRAFFIC_PHASES:
            assert s.io_gbps > 0


def test_port_logins_are_one_per_visible_target():
    expected = sum(len(visible_targets(h)) for h in HOSTS)
    assert simulate()[-1].port_logins == expected == len(ZONES)


def test_the_control_plane_grants_permission_and_carries_no_io():
    """Control processors, fabric services and SANnav are dark on every step
    from port login on: they are not in the path of any frame between
    devices."""
    for s in simulate():
        if s.phase == "plogi" or s.phase in TRAFFIC_PHASES:
            assert not CONTROL_PLANE & set(s.active_regions), s.step


def test_each_service_is_lit_in_its_own_phase():
    lit = {
        rid: {s.phase for s in simulate() if rid in s.active_regions}
        for rid in SERVICES
    }
    assert lit["svc-login"] == {"flogi"}
    assert lit["svc-nameserver"] == {"nameserver", "zoning"}
    assert lit["svc-zoning"] == {"zoning"}


def test_the_manager_writes_zones_and_is_never_in_a_frames_path():
    phases = {s.phase for s in simulate() if MANAGER in s.active_regions}
    assert phases == {"zoning"}


def test_device_to_device_frames_cross_blade_core_blade():
    """From port login on, both port blades and both core blades are lit:
    the two core blades are active/active."""
    for s in simulate():
        if s.phase == "plogi" or s.phase in TRAFFIC_PHASES:
            assert set(PORT_BLADES) | set(CORES) <= set(s.active_regions), s.step


def test_no_core_blade_before_a_device_to_device_frame():
    for s in simulate():
        if s.phase in {"link", "flogi", "nameserver", "zoning"}:
            assert not set(CORES) & set(s.active_regions), s.step


def test_devices_come_up_in_lockstep():
    for s in simulate():
        if s.phase == "zoning":
            assert set(HOSTS) <= set(s.active_regions)
            continue
        lit = set(DEVICES) & set(s.active_regions)
        assert not lit or lit == set(DEVICES), s.step


def test_the_chassis_is_powered_on_every_step_after_off():
    for s in simulate():
        assert (CHASSIS in s.active_regions) == (s.phase != "off"), s.step


def test_boot_is_the_unique_longest_stage():
    trace = simulate()
    top = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == top]
    assert len(longest) == 1 and longest[0].phase == "boot"


# --- the honest cost ---------------------------------------------------------


def test_the_stall_appears_only_while_the_slow_device_is_unquarantined():
    for s in simulate():
        if s.phase == "slowdrain":
            assert s.victim_stall_micros_per_sec == VICTIM_STALL_MICROS > 0
        else:
            assert s.victim_stall_micros_per_sec == 0, s.step


def test_the_victim_rate_is_the_stall_arithmetic():
    (slow,) = _phase("slowdrain")
    key = f"{VICTIM[0]}>{VICTIM[1]}"
    assert slow.flow_gbps[key] == stalled_rate(BASE_GBPS[VICTIM], VICTIM_STALL_MICROS)
    assert slow.flow_gbps[key] == pytest.approx(9.0)
    assert stalled_rate(30.0, 0) == 30.0 and stalled_rate(30.0, 1_000_000) == 0.0


def test_the_victim_shares_the_slow_devices_array_port():
    """Waiting spreads through the shared target port and no further."""
    slow_target = visible_targets(SLOW_DEVICE)
    assert VICTIM[1] in slow_target and VICTIM[0] != SLOW_DEVICE
    (io,) = _phase("io")
    (slow,) = _phase("slowdrain")
    for key in slow.flow_gbps:
        host, target = _pair(key)
        if target in slow_target:
            assert slow.flow_gbps[key] < io.flow_gbps[key], key
        else:
            assert slow.flow_gbps[key] == io.flow_gbps[key], key
    assert set(slow.stalled_regions) == {SLOW_DEVICE, *VICTIM}


def test_waiting_is_not_losing():
    """Under slow drain nothing is sent without a credit, nothing extra is
    discarded, and the stalled flow still moves."""
    (probe,) = _phase("probe")
    (slow,) = _phase("slowdrain")
    assert slow.frames_sent_without_credit == 0
    assert slow.frames_discarded_by_zoning == probe.frames_discarded_by_zoning
    assert all(g > 0 for g in slow.flow_gbps.values())


def test_quarantine_frees_the_victim_and_not_the_slow_device():
    (io,) = _phase("io")
    (q,) = _phase("quarantine")
    victim = f"{VICTIM[0]}>{VICTIM[1]}"
    assert q.flow_gbps[victim] == io.flow_gbps[victim]
    slow_keys = [k for k in q.flow_gbps if SLOW_DEVICE in k]
    assert slow_keys and all(q.flow_gbps[k] < io.flow_gbps[k] for k in slow_keys)
    assert q.stalled_regions == [SLOW_DEVICE]
    assert simulate()[-1].flow_gbps == q.flow_gbps


def test_frame_arithmetic():
    assert frames_per_second(0) == 0
    assert frames_per_second(64) == int(64e9 / 8 / 2148)
