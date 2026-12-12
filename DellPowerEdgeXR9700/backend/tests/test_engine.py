"""Full-trace invariants for the sealed-box engine: assert over the whole
simulate() trace, no HTTP layer."""

from __future__ import annotations

from app.anatomy import ANATOMY, MAX_SECTORS, RATED_MAX_C, RATED_MIN_C
from app.engine import (
    COLD_BOOT_MIN_C,
    COOLANT_TARGET_C,
    LOOP,
    MIN_PUMP_FRACTION,
    SILICON_LIMIT_C,
    WARMED_MASS_J_PER_K,
    airflow_cfm,
    heat_ledger,
    loop_point,
    max_ambient_c,
    preheat_seconds,
    silicon_c,
    simulate,
)
from app.models import HEAT_KINDS, PowerOnState
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "off", "standby", "preheat", "boot", "onair", "load", "hotday", "evening",
]

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)

FULL = {"idrac": 10, "power-conv": 42, "soc": 240, "memory": 30,
        "fronthaul": 45, "storage": 8, "pump": 15}


def _first(trace: list[PowerOnState], phase: str) -> int:
    return next(i for i, s in enumerate(trace) if s.phase == phase)


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, the clock advancing,
    only real regions lit, every step at least one cycle, and deterministic.
    The shared definitions live in twinkit.testing."""
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


def test_no_outside_air_ever_passes_through_the_enclosure():
    """The one idea: the hero counter and the vented-heat term are zero on
    every step, from a -40 °C start to a 46 °C afternoon."""
    trace = simulate()
    assert min(s.ambient_c for s in trace) == RATED_MIN_C
    assert max(s.ambient_c for s in trace) == RATED_MAX_C
    for s in trace:
        assert s.outside_air_through_enclosure_cfm == 0, f"step {s.step} ({s.phase})"
        assert s.vented_watts == 0, f"step {s.step} ({s.phase})"


def test_the_ledger_closes_on_every_step():
    """inside == shell + warming + vented, exactly, with no tolerance."""
    for s in simulate():
        assert s.inside_watts == s.shell_watts + s.warming_watts + s.vented_watts, (
            f"step {s.step} ({s.phase})"
        )


def test_every_watt_leaves_at_the_shell_once_the_loop_runs():
    """With the pump running the heat rejected at the outer exchanger equals
    the power dissipated inside, exactly; with it off, nothing reaches the
    exchanger and the heat is soaking into the box."""
    trace = simulate()
    assert any(s.pump_percent > 0 for s in trace)
    for s in trace:
        if s.pump_percent > 0:
            assert s.shell_watts == s.inside_watts > 0, f"step {s.step}"
            assert s.warming_watts == 0
        else:
            assert s.shell_watts == 0, f"step {s.step}: heat at the shell with no flow"
            assert s.warming_watts == s.inside_watts


def test_the_ledger_routes_by_the_map_not_by_assertion():
    """The zero is computed. Every heat-producing region on the map goes to
    the shell (or to warming with the pump off); a load the map does not
    place inside the enclosure is vented, and shows up as airflow."""
    heat_ids = {r.id for r in ANATOMY.regions if r.kind in HEAT_KINDS}
    budget = {rid: 10 for rid in heat_ids}
    inside, shell, warming, vented = heat_ledger(budget, pump_on=True)
    assert (shell, warming, vented) == (inside, 0, 0)
    inside, shell, warming, vented = heat_ledger(budget, pump_on=False)
    assert (shell, warming, vented) == (0, inside, 0)
    # A fan the map does not have, and the outside air itself, are not sealed in.
    for stray in ("intake-fan", "outside-air", "exchanger"):
        inside, shell, _, vented = heat_ledger({"soc": 100, stray: 50}, pump_on=True)
        assert vented == 50 and shell == 100 and inside == 150, stray
    assert airflow_cfm(50) > 0
    assert airflow_cfm(0) == 0
    # The trace's budgets only ever name real heat sources.
    for s in simulate():
        assert s.outside_air_through_enclosure_cfm == airflow_cfm(s.vented_watts)


def test_the_host_does_not_start_until_the_board_is_warm():
    """Cold start: the SoC is dark while the board is below the start
    threshold, the heater runs only in the preheat, and the preheat ends at
    the threshold."""
    trace = simulate()
    boot = _first(trace, "boot")
    for i, s in enumerate(trace):
        if i < boot:
            assert "soc" not in s.active_regions, f"step {s.step}: SoC lit while cold"
        assert (s.heater_watts > 0) == (s.phase == "preheat"), f"step {s.step}"
        assert ("heater" in s.active_regions) == (s.phase == "preheat")
    assert trace[boot - 1].phase == "preheat"
    assert trace[boot - 1].silicon_c >= COLD_BOOT_MIN_C
    assert trace[_first(trace, "standby")].silicon_c < COLD_BOOT_MIN_C


def test_the_pump_stays_off_while_the_heater_runs():
    """Pumping during preheat would carry the heater's output to a -40 °C
    morning, so heater and pump are never on together."""
    for s in simulate():
        assert not (s.heater_watts > 0 and s.pump_percent > 0), f"step {s.step}"


def test_the_preheat_takes_as_long_as_the_arithmetic_says():
    """time = heat capacity x rise / power, recomputed here from the trace."""
    trace = simulate()
    standby, preheat = trace[_first(trace, "standby")], trace[_first(trace, "preheat")]
    took = preheat.elapsed_seconds - standby.elapsed_seconds
    expected = WARMED_MASS_J_PER_K * (COLD_BOOT_MIN_C - standby.silicon_c) / preheat.warming_watts
    assert abs(took - expected) <= 1
    assert took == preheat_seconds({"idrac": 8, "power-conv": 6, "heater": 120}, RATED_MIN_C)
    assert 5 * 60 <= took <= 60 * 60, "an implausible preheat"


def test_the_loop_runs_whenever_the_host_draws_power():
    """No fallback path: every step with the SoC lit has the plate, pump,
    exchanger and outside air lit, and the pump turning."""
    for s in simulate():
        if "soc" in s.active_regions:
            assert set(LOOP) <= set(s.active_regions), f"step {s.step}"
            assert s.pump_percent > 0


def test_temperatures_follow_the_model():
    """Coolant and silicon are recomputed from the ledger and the day, and
    heat flows downhill: silicon above coolant above the outside air."""
    budgets = {
        "boot": {"idrac": 10, "power-conv": 18, "soc": 110, "memory": 15,
                 "fronthaul": 10, "storage": 5, "pump": 2},
        "hotday": FULL,
        "evening": FULL,
    }
    for s in simulate():
        if s.pump_percent == 0:
            continue
        coolant, pump = loop_point(s.shell_watts, s.ambient_c, s.sun_on_shell)
        assert (s.coolant_c, s.pump_percent) == (coolant, pump), f"step {s.step}"
        assert s.silicon_c > s.coolant_c > s.ambient_c, f"step {s.step}"
        assert s.headroom_c == round(SILICON_LIMIT_C - s.silicon_c, 1)
        if s.phase in budgets:
            assert s.silicon_c == silicon_c(budgets[s.phase], s.ambient_c, s.sun_on_shell)


def test_the_hot_afternoon_is_the_honest_cost():
    """With ambient the only sink, the margin is smallest on the hottest
    rated day: minimum headroom of any powered step, still not negative,
    with the pump flat out and every sector still on air."""
    trace = simulate()
    hot = trace[_first(trace, "hotday")]
    assert hot.ambient_c == RATED_MAX_C and hot.sun_on_shell
    powered = [s for s in trace if s.pump_percent > 0]
    assert hot.headroom_c == min(s.headroom_c for s in powered)
    assert sum(1 for s in powered if s.headroom_c == hot.headroom_c) == 1
    assert 0 <= hot.headroom_c < 10
    assert hot.pump_percent == 100
    assert hot.sectors_on_air == MAX_SECTORS
    for s in trace:
        assert s.headroom_c >= 0, f"step {s.step} is over the limit"


def test_the_hot_day_limit_is_real():
    """The limit is a consequence of the model: there is a hottest design day
    for full load in sun, one degree past it is over the silicon limit, and
    shade or a lighter load raises it. Where it sits relative to Dell's 46 °C
    rating now depends on the paint and the wind (test_weather.py)."""
    ceiling = max_ambient_c(FULL, sun=True)
    assert RATED_MAX_C < ceiling < RATED_MAX_C + 10
    assert silicon_c(FULL, ceiling + 1.0, sun=True) > SILICON_LIMIT_C
    assert silicon_c(FULL, RATED_MAX_C, sun=True) <= SILICON_LIMIT_C
    assert max_ambient_c(FULL, sun=False) > ceiling
    lighter = dict(FULL, soc=150)
    assert max_ambient_c(lighter, sun=True) > ceiling


def test_the_margin_comes_back_with_the_weather_alone():
    """Evening: same load, same pump, cooler air, more margin."""
    trace = simulate()
    hot, evening = trace[_first(trace, "hotday")], trace[_first(trace, "evening")]
    assert evening.inside_watts == hot.inside_watts
    assert evening.pump_percent == hot.pump_percent == 100
    assert evening.ambient_c < hot.ambient_c and not evening.sun_on_shell
    assert evening.headroom_c > hot.headroom_c + 10


def test_the_pump_is_the_thermostat():
    """Slow in the cold, faster on a mild day, flat out in the heat; never
    below its minimum once running; and the coolant never exceeds its target
    unless the pump is already at 100%."""
    trace = simulate()
    boot, load, hot = (trace[_first(trace, p)] for p in ("boot", "load", "hotday"))
    assert boot.pump_percent < load.pump_percent < hot.pump_percent == 100
    for s in trace:
        if s.pump_percent > 0:
            assert s.pump_percent >= round(MIN_PUMP_FRACTION * 100)
            if s.coolant_c > COOLANT_TARGET_C:
                assert s.pump_percent == 100, f"step {s.step}"


def test_the_hot_afternoon_is_the_longest_stage():
    """The unique longest dwell is the step where the idea costs something."""
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    assert trace[_first(trace, "hotday")].cycle_cost == max_cost
    assert sum(1 for s in trace if s.cycle_cost == max_cost) == 1


def test_sectors_go_on_air_once_and_stay():
    """Zero until the on-air phase, then Dell's maximum of 15, through the
    hot afternoon included."""
    trace = simulate()
    onair = _first(trace, "onair")
    for i, s in enumerate(trace):
        assert s.sectors_on_air == (0 if i < onair else MAX_SECTORS), f"step {s.step}"
    assert "fronthaul" in trace[onair].active_regions
    assert MAX_SECTORS == 15


def test_the_management_controller_wakes_first_and_alone():
    trace = simulate()
    standby = trace[_first(trace, "standby")]
    kinds = {r.id: r.kind for r in ANATOMY.regions}
    lit_heat = {kinds[rid] for rid in standby.active_regions if kinds[rid] in HEAT_KINDS}
    assert lit_heat == {"management", "power"}
    assert 0 < standby.inside_watts <= 20


def test_the_signature_step_is_the_working_day():
    trace = simulate()
    load = trace[_first(trace, "load")]
    assert load.label == "A working day: every watt leaves through the sealed shell"
    assert "enclosure" in load.active_regions
    assert load.shell_watts == load.inside_watts > 300
    assert load.outside_air_through_enclosure_cfm == 0
