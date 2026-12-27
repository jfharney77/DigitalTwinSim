"""Full-trace invariants for the XPS 14 day engine: assert over the whole
simulate() trace, no HTTP layer. The test names state the claims."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import (
    BATTERY_WH_FULL,
    BURST_PHASES,
    LIGHT_PACKAGE_CEILING_W,
    LIGHT_PHASES,
    simulate,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = ["lid", "boot", "idle", "call", "burst", "settle", "standby"]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
PCORES = {r.id for r in ANATOMY.regions if r.kind == "pcore"}
ECORES = {r.id for r in ANATOMY.regions if r.kind == "ecore"}
FANS = {r.id for r in ANATOMY.regions if r.kind == "cooling"}


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=("random",))


def test_the_big_cores_sleep_in_every_light_phase():
    """The one idea: in idle, the call, playback and standby, pCoresAwake is
    zero and no P-core or E-core region is lit — the island carries it."""
    for s in simulate():
        if s.phase in LIGHT_PHASES:
            assert s.p_cores_awake == 0, f"step {s.step} ({s.phase})"
            assert s.e_cores_awake == 0, f"step {s.step} ({s.phase})"
            assert not (PCORES | ECORES) & set(s.active_regions), s.step
            assert s.foreground_cluster in ("lp-island", "none"), s.step


def test_p_cores_wake_only_for_bursts():
    """P-cores are awake in the compile burst (and the boot, which is a burst
    too) and nowhere else; and in those steps every P-core is lit together."""
    trace = simulate()
    awake_phases = {s.phase for s in trace if s.p_cores_awake > 0}
    assert awake_phases == set(BURST_PHASES)
    for s in trace:
        lit = PCORES & set(s.active_regions)
        assert lit in (set(), PCORES), f"step {s.step}: partial P-core set lit"
        assert bool(lit) == (s.p_cores_awake > 0), s.step
    assert all(s.p_cores_awake == 4 for s in trace if s.phase == "burst")


def test_the_ring_is_lit_only_when_a_ring_core_is_awake():
    """The ring and L3 power down with the big cores: they light only on
    steps where a P-core or E-core is awake."""
    for s in simulate():
        ring_lit = "ring-l3" in s.active_regions
        assert ring_lit == (s.p_cores_awake + s.e_cores_awake > 0), s.step


def test_light_phase_package_power_stays_under_the_ceiling():
    for s in simulate():
        if s.phase in LIGHT_PHASES:
            assert s.package_watts < LIGHT_PACKAGE_CEILING_W, s.step


def test_the_island_carries_the_light_foreground():
    for s in simulate():
        if s.phase in ("idle", "call", "settle"):
            assert s.foreground_cluster == "lp-island"
            assert s.lp_cores_awake > 0 and "lp-island" in s.active_regions


def test_the_energy_ledger_closes():
    """Battery Wh drawn equals the integral of package + platform watts over
    each step's duration, step by step and in total."""
    trace = simulate()
    drawn = 0.0
    for s in trace:
        assert abs(s.system_watts - (s.package_watts + s.platform_watts)) < 1e-9
        drawn += s.system_watts * s.duration_seconds / 3600.0
        assert abs((BATTERY_WH_FULL - s.battery_wh_remaining) - drawn) < 2e-3, s.step
    assert trace[-1].battery_wh_remaining > 0, "the day must fit on one charge"


def test_runtime_is_charge_divided_by_draw():
    for s in simulate():
        assert abs(s.hours_remaining - s.battery_wh_remaining / s.system_watts) < 0.01, s.step


def test_the_clock_is_the_sum_of_the_durations():
    trace = simulate()
    for a, b in zip(trace, trace[1:]):
        assert b.elapsed_seconds == a.elapsed_seconds + a.duration_seconds


def test_battery_only_falls():
    wh = [s.battery_wh_remaining for s in simulate()]
    assert all(b < a for a, b in zip(wh, wh[1:]))
    assert wh[0] < BATTERY_WH_FULL


def test_the_burst_is_the_honest_cost():
    """The PL2 burst holds the unique longest dwell, draws the most power,
    and one minute of it costs at least ten minutes of idle."""
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == max_cost]
    assert len(longest) == 1 and longest[0].phase == "burst"
    assert longest[0].system_watts == max(s.system_watts for s in trace)
    idle = next(s for s in trace if s.phase == "idle")
    assert longest[0].system_watts / idle.system_watts >= 10


def test_the_whole_burst_costs_more_than_the_idle_half_hour():
    trace = simulate()
    wh = lambda ss: sum(s.system_watts * s.duration_seconds / 3600 for s in ss)  # noqa: E731
    burst = wh([s for s in trace if s.phase == "burst"])
    idle = wh([s for s in trace if s.phase == "idle"])
    assert burst > idle


def test_battery_life_lives_on_the_island():
    """Runtime at the draw of any island step is long; at PL2 it is short."""
    trace = simulate()
    for s in trace:
        if s.phase in ("idle", "call", "settle"):
            assert s.hours_remaining >= 9, s.step
    pl2 = max(trace, key=lambda s: s.package_watts)
    assert pl2.hours_remaining < 2


def test_big_cores_are_awake_under_four_minutes_of_the_day():
    trace = simulate()
    awake = sum(s.duration_seconds for s in trace if s.p_cores_awake > 0)
    total = sum(s.duration_seconds for s in trace)
    assert awake < 240 and awake / total < 0.01


def test_fans_spin_only_with_the_big_cores():
    for s in simulate():
        fans_lit = FANS & set(s.active_regions)
        assert fans_lit in (set(), FANS), s.step
        assert bool(fans_lit) == (s.p_cores_awake > 0), s.step


def test_the_npu_carries_the_call():
    trace = simulate()
    for s in trace:
        assert ("npu" in s.active_regions) == (s.phase == "call"), s.step
