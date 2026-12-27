"""Full-trace invariants for the C6600 engine: assert over the whole
simulate() trace, no HTTP layer. The two hero counters are zero on every
step, and each is shown to count when handed something to count."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import (
    FAILED_SLED,
    OS_W,
    PSU_WATTS,
    SLEDS,
    count_disturbed,
    count_shared_beyond_plant,
    fan_percent_for,
    fan_watts_for,
    regions_for,
    simulate,
    sled_watts,
)
from app.models import PLANT_KINDS
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "off", "standby", "first", "staggered", "running",
    "fault", "service", "rejoin", "steady",
]

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)

BYSTANDERS = [s for s in SLEDS if s != FAILED_SLED]
PLANT = {r.id for r in ANATOMY.regions if r.kind in PLANT_KINDS}


def _first(trace, phase):
    return next(i for i, s in enumerate(trace) if s.phase == phase)


def _sled_regions(active, sled):
    return {r for r in active if r.endswith(f"-s{sled}")}


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, the clock advancing,
    only real regions lit, every step at least one cycle, and deterministic.
    The shared definitions live in twinkit.testing."""
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


def test_nothing_is_shared_beyond_the_plant_on_any_step():
    """Hero counter one. It exists to be zero, and it is the number the
    engine counts from the map, not a literal."""
    counted = count_shared_beyond_plant(ANATOMY.regions)
    assert counted == 0
    for s in simulate():
        assert s.shared_beyond_plant == counted == 0, s.step


def test_no_neighbour_is_ever_disturbed():
    """Hero counter two: zero on every step, through a fault, a pull and a
    rejoin."""
    for s in simulate():
        assert s.neighbours_disturbed == 0, f"step {s.step} ({s.phase})"


def test_the_disturbed_counter_would_count_a_disturbance():
    """Not a vacuous zero: if a neighbour's draw moved when sled 3 failed,
    the counter would say so; and it stays quiet when nobody changes state."""
    before_p, after_p = ["os"] * 4, ["os", "os", "failed", "os"]
    before_w = [260, 140, 330, 190]
    assert count_disturbed(before_p, before_w, after_p, [260, 140, 12, 190]) == 0
    assert count_disturbed(before_p, before_w, after_p, [300, 140, 12, 190]) == 1
    assert count_disturbed(before_p, before_w, after_p, [300, 150, 12, 200]) == 3
    assert count_disturbed(before_p, before_w, before_p, [300, 140, 330, 190]) == 0


def test_the_bystanders_do_not_change_from_running_to_the_end():
    """The claim, checked directly on the trace: from the running step on,
    sleds 1, 2 and 4 stay in their operating systems at the same watts and
    light the same regions, whatever happens to sled 3."""
    trace = simulate()
    base = trace[_first(trace, "running")]
    for s in trace[_first(trace, "running"):]:
        for sled in BYSTANDERS:
            i = sled - 1
            assert s.sled_phases[i] == "os", (s.step, sled)
            assert s.sled_watts[i] == base.sled_watts[i] == OS_W[sled], (s.step, sled)
            assert _sled_regions(s.active_regions, sled) == _sled_regions(
                base.active_regions, sled
            ), (s.step, sled)


def test_only_one_sled_changes_state_from_the_fault_on():
    trace = simulate()
    start = _first(trace, "running")
    for a, b in zip(trace[start:], trace[start + 1:]):
        changed = [s for s in SLEDS if a.sled_phases[s - 1] != b.sled_phases[s - 1]]
        assert changed == [FAILED_SLED], (b.step, changed)


def test_a_sleds_draw_depends_only_on_its_own_phase():
    """No sled's watts are a function of a neighbour's state."""
    seen: dict[tuple[int, str], int] = {}
    for s in simulate():
        for sled, phase, watts in zip(SLEDS, s.sled_phases, s.sled_watts):
            assert watts == sled_watts(sled, phase)
            assert seen.setdefault((sled, phase), watts) == watts, (s.step, sled)


def test_the_sleds_never_boot_in_lockstep():
    """Between AC and four running servers, no step has the four sleds in
    one state; and the number in an operating system never jumps 0 to 4."""
    trace = simulate()
    for s in trace:
        if s.phase in {"first", "staggered", "rejoin"}:
            assert len(set(s.sled_phases)) >= 2, f"step {s.step}: {s.sled_phases}"
    for s in trace:
        if s.phase == "staggered":
            assert len(set(s.sled_phases)) >= 2
    counts = [s.sleds_in_os for s in trace[: _first(trace, "running") + 1]]
    assert counts == sorted(counts)
    assert len(set(counts)) >= 3, "the sleds reached their OS as a set"
    booted_at = {
        sled: next(i for i, s in enumerate(trace) if s.sled_phases[sled - 1] == "os")
        for sled in SLEDS
    }
    assert len(set(booted_at.values())) >= 2
    posted_at = {
        sled: next(i for i, s in enumerate(trace) if s.sled_phases[sled - 1] == "post")
        for sled in SLEDS
    }
    assert len(set(posted_at.values())) >= 3, "power-on was sequenced"


def test_standby_is_the_only_shared_state_and_its_cause_is_the_cord():
    trace = simulate()
    s = trace[_first(trace, "standby")]
    assert s.sled_phases == ["standby"] * 4
    assert s.psus_online == 2 and s.bmcs_up == 4 and s.sleds_in_os == 0


def test_the_staggered_boot_is_the_longest_stage():
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    assert trace[_first(trace, "staggered")].cycle_cost == max_cost
    assert sum(1 for s in trace if s.cycle_cost == max_cost) == 1


def test_wall_power_is_the_four_sleds_plus_the_plant_exactly():
    for s in simulate():
        assert s.power_watts == sum(s.sled_watts) + s.plant_watts, s.step
        assert (s.plant_watts == 0) == (s.psus_online == 0), s.step


def test_one_supply_can_carry_the_enclosure():
    """1+1 redundancy means the draw fits inside one supply, always."""
    trace = simulate()
    assert max(s.power_watts for s in trace) <= PSU_WATTS
    for s in trace[1:]:
        assert s.psus_online == 2, s.step


def test_the_fans_follow_the_hottest_sled():
    """The one honest coupling. Fan speed is a function of the hottest
    sled's draw alone, it never falls as that draw rises, and when the
    hottest sled fails the fans slow down."""
    trace = simulate()
    for s in trace:
        assert s.fan_percent == fan_percent_for(s.sled_watts), s.step
    by_heat = sorted(trace, key=lambda s: max(s.sled_watts))
    speeds = [s.fan_percent for s in by_heat]
    assert speeds == sorted(speeds)
    running, fault = trace[_first(trace, "running")], trace[_first(trace, "fault")]
    assert running.sled_watts.index(max(running.sled_watts)) == FAILED_SLED - 1
    assert fault.fan_percent < running.fan_percent
    assert fault.plant_watts < running.plant_watts


def test_the_coupling_costs_plant_watts_and_no_compute():
    """With sled 3 hot, the neighbours' fans spin faster than they would
    need alone, and their own draw is what it would be anyway."""
    trace = simulate()
    running = trace[_first(trace, "running")]
    alone = fan_percent_for([OS_W[1], 0, 0, 0])
    assert running.fan_percent > alone
    assert running.sled_watts[0] == OS_W[1]


def test_the_failed_sleds_own_bmc_stays_up_and_logs_it():
    """A fault takes the host down, not its management controller: four
    controllers still answer, and sled 3's iDRAC is the only sled-3 region
    lit."""
    trace = simulate()
    s = trace[_first(trace, "fault")]
    assert s.sled_phases[FAILED_SLED - 1] == "failed"
    assert s.bmcs_up == 4 and s.sleds_in_os == 3
    assert _sled_regions(s.active_regions, FAILED_SLED) == {f"idrac-s{FAILED_SLED}"}


def test_a_pulled_sled_takes_its_controller_and_orphans_its_bays():
    """Management is a property of the sled: pull the sled and three
    controllers answer. Its drive bays go dark and no neighbour adopts
    them."""
    trace = simulate()
    s = trace[_first(trace, "service")]
    assert s.sled_phases[FAILED_SLED - 1] == "removed"
    assert s.bmcs_up == 3
    assert _sled_regions(s.active_regions, FAILED_SLED) == set()
    assert f"drives-s{FAILED_SLED}" not in s.active_regions
    assert s.sled_watts[FAILED_SLED - 1] == 0


def test_one_controller_per_sled_present():
    for s in simulate():
        present = sum(1 for p in s.sled_phases if p not in {"off", "removed"})
        assert s.bmcs_up == present, s.step
        lit = {r for r in s.active_regions if r.startswith("idrac-")}
        assert len(lit) == present, s.step


def test_the_replacement_boots_alone_and_the_end_matches_running():
    trace = simulate()
    rejoin = trace[_first(trace, "rejoin")]
    assert rejoin.sled_phases == ["os", "os", "post", "os"]
    running, steady = trace[_first(trace, "running")], trace[-1]
    assert steady.phase == "steady"
    assert steady.sled_phases == running.sled_phases == ["os"] * 4
    assert steady.sled_watts == running.sled_watts
    assert steady.power_watts == running.power_watts
    assert set(steady.active_regions) == set(running.active_regions)


def test_a_sled_lights_only_its_own_lane():
    """The lit set is derived from the four sled phases, and one sled's
    phase adds or removes regions in that sled's lane only."""
    for s in simulate():
        assert s.active_regions == regions_for(s.sled_phases), s.step
    base = set(regions_for(["os", "os", "os", "os"]))
    for sled in SLEDS:
        phases = ["os"] * 4
        phases[sled - 1] = "removed"
        gone = base - set(regions_for(phases))
        assert gone and all(r.endswith(f"-s{sled}") for r in gone), sled


def test_the_plant_is_lit_whenever_anything_is_powered():
    trace = simulate()
    assert not trace[0].active_regions and trace[0].power_watts == 0
    for s in trace[1:]:
        assert PLANT <= set(s.active_regions), s.step
        assert s.fan_percent > 0, s.step


def test_a_sled_serves_from_its_own_bays_and_ports_only_in_its_os():
    for s in simulate():
        for sled, phase in zip(SLEDS, s.sled_phases):
            lit = _sled_regions(s.active_regions, sled)
            serving = {f"drives-s{sled}", f"nic-s{sled}"} <= lit
            assert serving == (phase == "os"), (s.step, sled)


# -- who sets the shared fans, and what that costs (DCI-196) --------------------

#: step: (requests, winner, fan %, fan W, fan W without the winner, supply %)
_FAN_TABLE = {
    1: ([22, 22, 22, 22], 1, 22, 1, 1, 2.5),
    2: ([45, 22, 22, 22], 1, 45, 11, 1, 9.0),
    3: ([63, 45, 45, 22], 1, 63, 30, 11, 26.8),
    4: ([63, 43, 75, 45], 3, 75, 51, 30, 41.3),
    5: ([63, 43, 75, 52], 3, 75, 51, 30, 43.1),
    6: ([63, 43, 22, 52], 1, 63, 30, 17, 28.2),
    7: ([63, 43, 0, 52], 1, 63, 30, 17, 27.6),
    8: ([63, 43, 45, 52], 1, 63, 30, 17, 34.3),
    9: ([63, 43, 75, 52], 3, 75, 51, 30, 43.1),
}


def test_the_fan_table():
    trace = simulate()
    off = trace[0]
    assert (off.fan_requests, off.fan_winner, off.fan_watts_without_winner,
            off.supply_load_percent) == ([0, 0, 0, 0], None, 0, 0.0)
    for step, (requests, winner, fan, watts, without, supply) in _FAN_TABLE.items():
        s = trace[step]
        assert s.fan_requests == requests, step
        assert (s.fan_winner, s.fan_percent) == (winner, fan), step
        assert s.fan_watts == fan_watts_for(s.fan_percent) == watts, step
        assert s.fan_watts_without_winner == without, step
        assert s.supply_load_percent == supply, step


def test_each_request_is_the_engines_own_fan_rule():
    for s in simulate():
        assert s.fan_requests == [fan_percent_for([w]) for w in s.sled_watts]
        assert max(s.fan_requests) == s.fan_percent


def test_the_hottest_sled_alone_costs_21_watts_of_fan_when_all_run():
    s = simulate()[5]
    assert fan_watts_for(s.fan_percent) - s.fan_watts_without_winner == 21
