"""Full-trace invariants for the DRIVE Hyperion engine: assert over the
whole simulate() trace, no HTTP layer. The two hero counters are zero on
every step, the fault is shown to be really present, and each counter is
shown to count when handed something to count."""

from __future__ import annotations

import copy

from app.anatomy import ANATOMY
from app.engine import (
    CHANNELS,
    CRUISE_KPH,
    FAULTED_CHANNEL,
    HANDOVER_BUDGET_MS,
    HANDOVER_GAP_MS,
    HOT,
    SELFTEST_MS,
    _script,
    count_safe,
    count_single_points_of_failure,
    counterfactuals,
    failed_for,
    gap_millimetres,
    regions_for,
    simulate,
    unsafe_ms,
)
from app.models import SENSOR_KINDS
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "parked", "selftest", "ready", "engage", "cruise",
    "fault", "handover", "mrm", "stopped",
]

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)

SENSORS = {r.id for r in ANATOMY.regions if r.kind in SENSOR_KINDS}


def _first(trace, phase):
    return next(i for i, s in enumerate(trace) if s.phase == phase)


def _lane(active, ch):
    return {r for r in active if r.endswith(f"-{ch}")}


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, the clock advancing,
    only real regions lit, every step at least one cycle, and deterministic.
    The shared definitions live in twinkit.testing."""
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


# --- the hero counter, and the fault it is zero in spite of ---------------


def test_never_a_second_without_a_safe_controller():
    """Hero counter one: zero on every step, and it is the number the
    ledger function returns, not a literal."""
    rows = _script()
    for i, s in enumerate(simulate()):
        assert s.seconds_without_a_safe_controller == unsafe_ms(rows[: i + 1]) / 1000
        assert s.seconds_without_a_safe_controller == 0, f"step {s.step} ({s.phase})"


def test_the_fault_is_really_there():
    """The other half. The zero is not earned by nothing going wrong: at the
    fault step the driving computer is down, its commands have stopped, its
    column of the ledger has stopped growing, and one safe controller of
    two is gone, while the vehicle is still moving under automation."""
    trace = simulate()
    i = _first(trace, "fault")
    before, fault = trace[i - 1], trace[i]
    assert before.channel_states == ["driving", "standby"]
    assert before.authority == FAULTED_CHANNEL and before.safe_controllers == 2
    assert fault.channel_states == ["faulted", "standby"]
    assert fault.failed_regions == [f"thor-{FAULTED_CHANNEL}"]
    assert f"thor-{FAULTED_CHANNEL}" not in fault.active_regions
    assert f"os-{FAULTED_CHANNEL}" not in fault.active_regions
    assert f"link-{FAULTED_CHANNEL}" not in fault.active_regions
    assert fault.automated and fault.speed_kph == CRUISE_KPH > 0
    assert fault.safe_controllers == 1
    assert fault.authority == "held"
    assert fault.authority_ms_a == before.authority_ms_a
    for s in trace[i:]:
        assert s.channel_states[0] == "faulted", s.step
        assert s.authority_ms_a == before.authority_ms_a, s.step
        assert s.safe_controllers == 1, s.step


def test_the_counter_would_count_a_gap():
    """Not a vacuous zero. Keep the standby cold, remove it, or let it be
    mid-boot when the fault lands, and the same ledger counts."""
    rows = _script()
    assert unsafe_ms(rows, "hot") == 0
    assert unsafe_ms(rows, "cold") == SELFTEST_MS == 20_000
    after_fault = sum(r["dur"] for r in rows if r["automated"] and r["channels"][0] == "faulted")
    assert unsafe_ms(rows, "single") == after_fault == 47_120
    doctored = copy.deepcopy(rows)
    i = next(n for n, r in enumerate(doctored) if r["phase"] == "fault")
    doctored[i]["channels"] = ["faulted", "selftest"]
    assert unsafe_ms(doctored, "hot") == HANDOVER_GAP_MS
    doctored[i + 1]["channels"] = ["faulted", "faulted"]
    assert unsafe_ms(doctored, "hot") == HANDOVER_GAP_MS + doctored[i + 1]["dur"]


def test_time_parked_or_secured_is_not_counted_as_unsafe():
    """The counter measures automated driving only; a parked car with its
    computers off is not a hazard."""
    trace = simulate()
    assert trace[0].safe_controllers == 0 and not trace[0].automated
    assert trace[_first(trace, "selftest")].safe_controllers == 0
    rows = [dict(dur=1000, channels=["off", "off"], automated=False)]
    assert unsafe_ms(rows) == 0
    rows[0]["automated"] = True
    assert unsafe_ms(rows) == 1000


def test_the_counterfactuals_served_are_the_ledgers_numbers():
    stats = counterfactuals()
    assert len(stats) == 3
    assert stats[0].value.startswith("0 s")
    assert stats[1].value.startswith("20 s") and "500 m" in stats[1].value
    assert stats[2].value.startswith("47.12 s")


def test_no_region_is_a_single_point_of_failure():
    """Hero counter two, counted from the map."""
    counted = count_single_points_of_failure(ANATOMY.regions)
    assert counted == 0
    for s in simulate():
        assert s.single_points_of_failure == counted == 0, s.step


# --- the authority ledger -----------------------------------------------


def test_the_authority_ledger_sums_to_the_clock_exactly():
    """Every millisecond belongs to exactly one column: A, B, held, nobody."""
    trace = simulate()
    prev = 0
    for s in trace:
        total = (
            s.authority_ms_a + s.authority_ms_b
            + s.authority_ms_held + s.authority_ms_nobody
        )
        assert total == s.elapsed_ms, s.step
        assert s.elapsed_ms - prev == s.duration_ms, s.step
        prev = s.elapsed_ms
    end = trace[-1]
    assert (end.authority_ms_a, end.authority_ms_b) == (660_000, 57_000)
    assert (end.authority_ms_held, end.authority_ms_nobody) == (120, 25_000)
    assert end.elapsed_ms == 742_120


def test_each_column_grows_only_while_its_holder_holds():
    trace = simulate()
    cols = {
        "a": "authority_ms_a", "b": "authority_ms_b",
        "held": "authority_ms_held", "none": "authority_ms_nobody",
    }
    prev = {name: 0 for name in cols.values()}
    for s in trace:
        for holder, name in cols.items():
            grew = getattr(s, name) - prev[name]
            assert grew == (s.duration_ms if s.authority == holder else 0), (s.step, name)
            prev[name] = getattr(s, name)


def test_authority_is_only_ever_held_by_a_healthy_computing_channel():
    for s in simulate():
        for ch, state in zip(CHANNELS, s.channel_states):
            assert (s.authority == ch) == (state == "driving"), (s.step, ch)
        assert s.channel_states.count("driving") <= 1, s.step
        if s.automated:
            assert s.authority != "none", s.step


def test_safe_controllers_is_counted_from_the_channel_states():
    for s in simulate():
        assert s.safe_controllers == count_safe(s.channel_states), s.step
        assert s.safe_controllers == sum(1 for c in s.channel_states if c in HOT)


def test_automation_engages_only_with_two_safe_controllers():
    """The gate: the vehicle does not leave on one computer, and after the
    fault it is stopped, not re-engaged."""
    trace = simulate()
    engage = _first(trace, "engage")
    assert trace[engage - 1].safe_controllers == 2
    assert trace[engage - 1].phase == "ready"
    for s in trace[:engage]:
        assert not s.automated and s.authority == "none" and s.speed_kph == 0
    assert trace[engage].automated and trace[engage].safe_controllers == 2
    assert not trace[-1].automated and trace[-1].safe_controllers == 1


def test_both_channels_test_themselves_together_before_anything_moves():
    trace = simulate()
    s = trace[_first(trace, "selftest")]
    assert s.channel_states == ["selftest", "selftest"]
    assert s.duration_ms == SELFTEST_MS
    assert _lane(s.active_regions, "a") == {"feed-a", "thor-a", "os-a"}
    assert _lane(s.active_regions, "b") == {"feed-b", "thor-b", "os-b"}


# --- the handover gap: not zero, bounded, and shown ----------------------


def test_the_handover_gap_is_real_bounded_and_exactly_three_metres():
    trace = simulate()
    i = _first(trace, "fault")
    for s in trace[:i]:
        assert s.handover_gap_ms == 0 and s.handover_gap_metres == 0
    for s in trace[i:]:
        assert s.handover_gap_ms == HANDOVER_GAP_MS == s.authority_ms_held
        assert 0 < s.handover_gap_ms <= HANDOVER_BUDGET_MS
        assert s.handover_gap_metres == 3.0
    assert gap_millimetres(CRUISE_KPH, HANDOVER_GAP_MS) == 3000
    assert gap_millimetres(CRUISE_KPH, 1000) == 25_000
    assert trace[i].duration_ms == HANDOVER_GAP_MS


def test_the_held_stretch_is_the_only_time_nobody_new_commands_a_moving_car():
    for s in simulate():
        assert (s.authority == "held") == (s.phase == "fault"), s.step


def test_the_standby_takes_authority_straight_after_the_hold():
    trace = simulate()
    i = _first(trace, "handover")
    assert trace[i - 1].phase == "fault"
    assert trace[i].authority == "b" and trace[i].channel_states == ["faulted", "driving"]
    assert "link-b" in trace[i].active_regions
    for s in trace[:i]:
        assert "link-b" not in s.active_regions, s.step
        assert s.authority_ms_b == 0, s.step


# --- the cost ---------------------------------------------------------------


def test_the_standby_computes_unused_for_the_whole_drive_before_the_fault():
    """The standing price: the standby's time is counted, and at the moment
    of handover it equals every automated millisecond so far."""
    trace = simulate()
    h = _first(trace, "handover")
    automated_before = sum(s.duration_ms for s in trace[:h] if s.automated)
    assert trace[h - 1].shadow_ms == automated_before == 660_120
    for s in trace[h:]:
        assert s.shadow_ms == automated_before, s.step
    shadows = [s.shadow_ms for s in trace]
    assert shadows == sorted(shadows)


def test_the_minimal_risk_manoeuvre_is_the_longest_stage():
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    assert trace[_first(trace, "mrm")].cycle_cost == max_cost
    assert sum(1 for s in trace if s.cycle_cost == max_cost) == 1


def test_the_survivor_stops_the_vehicle_and_does_not_continue_the_trip():
    """With one safe controller the speed never rises again: it holds for
    the two seconds of planning, then falls to zero and stays there."""
    trace = simulate()
    i = _first(trace, "fault")
    speeds = [s.speed_kph for s in trace[i:]]
    assert speeds == sorted(speeds, reverse=True)
    mrm = trace[_first(trace, "mrm")]
    assert mrm.speed_kph == 0 and mrm.automated and mrm.authority == "b"
    assert trace[-1].phase == "stopped" and trace[-1].speed_kph == 0
    assert trace[-1].authority == "b", "the surviving channel still holds the brakes"


# --- the lit regions --------------------------------------------------------


def test_lit_and_failed_regions_are_derived_from_the_channel_states():
    for s in simulate():
        assert s.active_regions == regions_for(s.channel_states, s.authority), s.step
        assert s.failed_regions == failed_for(s.channel_states), s.step
        assert not set(s.failed_regions) & set(s.active_regions), s.step


def test_a_channel_lights_only_its_own_lane():
    base = set(regions_for(["driving", "standby"], "a"))
    gone = base - set(regions_for(["faulted", "standby"], "held"))
    assert gone == {"thor-a", "os-a", "link-a"}
    gone_b = base - set(regions_for(["driving", "off"], "a"))
    assert gone_b == {"feed-b", "thor-b", "os-b", "crosscheck"}


def test_a_command_path_is_lit_only_while_its_channel_holds_authority():
    for s in simulate():
        for ch in CHANNELS:
            assert (f"link-{ch}" in s.active_regions) == (s.authority == ch), (s.step, ch)


def test_the_cross_check_is_lit_only_while_a_standby_is_watching():
    trace = simulate()
    lit = [s.phase for s in trace if "crosscheck" in s.active_regions]
    assert lit == ["ready", "engage", "cruise", "fault"]


def test_every_sensor_group_feeds_the_drive_from_power_on():
    trace = simulate()
    assert not trace[0].active_regions
    for s in trace[1:]:
        assert SENSORS <= set(s.active_regions), s.step


def test_the_vehicle_is_acted_on_whenever_anyone_or_the_hold_has_authority():
    for s in simulate():
        assert ("actuation" in s.active_regions) == (s.authority != "none"), s.step
