"""Full-trace invariants for the Pro Max Micro render engine. The ledger is
recomputed here from each step's loads, never read back from a total."""

from __future__ import annotations

import math

import pytest

import app.constants as constants
import app.engine as engine
from app.anatomy import ANATOMY
from app.engine import (
    SCENARIOS,
    cpu_heat_cap_w,
    internal_power_supplies,
    job_seconds,
    share,
    simulate,
    time_cost,
    value_baseline,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

RENDER = ["idle", "viewport", "burst", "sustained", "done"]
COMPILE = ["idle", "burst", "sustained", "done"]
TRACES = {name: simulate(name) for name in SCENARIOS}
TOL = 1e-9


def step(name, phase):
    (s,) = [s for s in TRACES[name] if s.phase == phase]
    return s


def loads(s):
    return [s.cpu_watts, s.gpu_watts, s.memory_watts, s.storage_watts, s.platform_watts, s.ports_watts]


@pytest.mark.parametrize("name", list(SCENARIOS))
def test_trace_invariants(name):
    phases = COMPILE if SCENARIOS[name]["work"] == "compile" else RENDER
    assert_trace_invariants(TRACES[name], TraceProfile(phases=phases, anatomy=ANATOMY))
    assert_deterministic(lambda: simulate(name))


def test_engine_and_constants_are_pure():
    assert_engine_is_pure(engine)
    assert_engine_is_pure(constants)


def test_unknown_scenario_is_refused():
    with pytest.raises(ValueError):
        simulate("render-90")


@pytest.mark.parametrize("name", list(SCENARIOS))
def test_the_ledger_closes_every_step(name):
    """Delivered loads sum to the system draw and never pass the rating, and
    for each chip delivered + cut by heat + given back = demand."""
    for s in TRACES[name]:
        assert math.isclose(sum(loads(s)), s.system_watts, abs_tol=TOL)
        assert s.system_watts <= s.adapter_rating_watts + TOL
        assert math.isclose(s.headroom_watts, s.adapter_rating_watts - s.system_watts, abs_tol=TOL)
        assert math.isclose(s.cpu_watts + s.cpu_heat_cut_watts + s.cpu_given_back_watts, s.cpu_demand_watts, abs_tol=TOL)
        assert math.isclose(s.gpu_watts + s.gpu_heat_cut_watts + s.gpu_given_back_watts, s.gpu_demand_watts, abs_tol=TOL)
        # the rule removes exactly what the loads asked beyond the rating
        assert math.isclose(s.cpu_given_back_watts + s.gpu_given_back_watts, s.over_budget_watts, abs_tol=TOL)


def test_over_budget_is_zero_on_every_step_of_the_default_on_280w():
    for s in TRACES["render-280"]:
        assert s.adapter_rating_watts == 280.0
        asked = sum(loads(s)) + s.cpu_given_back_watts + s.gpu_given_back_watts
        assert max(0.0, asked - 280.0) == 0.0 == s.over_budget_watts
        assert s.cpu_given_back_watts == 0 == s.gpu_given_back_watts


def test_on_180w_cpu_first_takes_the_burst_back_from_the_processor():
    burst = step("render-180", "burst")
    assert burst.adapter_rating_watts == 180.0
    assert burst.gpu_demand_watts == 70.0
    assert burst.cpu_given_back_watts > 0 and burst.gpu_given_back_watts == 0
    assert burst.cpu_watts >= 65.0 - TOL, "cpu-first stops at PL1 before it touches the card"
    assert TRACES["render-180"][-1].cpu_given_back_wh_total > 0


def test_gpu_first_moves_the_cut_to_the_card():
    cpu_first = step("render-180", "burst")
    gpu_first = step("render-180-gpu-first", "burst")
    assert gpu_first.cpu_given_back_watts == 0 and gpu_first.gpu_given_back_watts > 0
    assert math.isclose(gpu_first.gpu_given_back_watts, cpu_first.cpu_given_back_watts)
    prop = step("render-180-proportional", "burst")
    assert prop.cpu_given_back_watts > 0 and prop.gpu_given_back_watts > 0


def test_a_70w_card_has_no_burst_to_give_back():
    """Once the processor is at PL1, cpu-first takes the rest from the card:
    the ports-loaded run is still over budget after the burst."""
    s = step("ports-loaded", "sustained")
    assert s.cpu_watts == 65.0 and s.cpu_given_back_watts == 0
    assert s.gpu_given_back_watts > 0 and s.over_budget_watts > 0


def test_share_never_takes_more_than_over_and_respects_the_order():
    assert share(121.0, 70.0, 0.0, "cpu-first") == (0.0, 0.0)
    c, g = share(121.0, 70.0, 30.0, "cpu-first")
    assert (c, g) == (30.0, 0.0)
    c, g = share(121.0, 70.0, 70.0, "cpu-first")
    assert c == 56.0 and math.isclose(g, 14.0)
    c, g = share(121.0, 70.0, 30.0, "gpu-first")
    assert (c, g) == (0.0, 30.0)


def test_heat_caps_the_burst_and_the_card_costs_the_processor_some_of_it():
    """On 280 W the ledger has room, so what trims the burst is heat; and
    with the card busy the processor's cap is lower than with it idle."""
    busy = step("render-280", "burst")
    idle_card = step("burst-only", "burst")
    assert busy.cpu_limited_by == "heat" and busy.over_budget_watts == 0
    assert busy.cpu_heat_cut_watts > idle_card.cpu_heat_cut_watts > 0
    assert math.isclose(busy.cpu_watts, cpu_heat_cap_w(70.0))
    for name in SCENARIOS:
        for s in TRACES[name]:
            assert s.cpu_c <= 105.0 + TOL and s.gpu_c <= 87.0 + TOL


def test_no_power_supply_is_inside_the_chassis_and_that_is_counted():
    assert internal_power_supplies() == 0
    assert {s.internal_power_supplies for n in SCENARIOS for s in TRACES[n]} == {0}
    moved = ANATOMY.model_copy(deep=True)
    for r in moved.regions:
        if r.kind == "adapter":
            r.zone = "chassis"
    assert internal_power_supplies(moved) == 1


def test_the_render_lasts_ten_minutes():
    render = [s for s in TRACES["render-280"] if s.phase in ("burst", "sustained")]
    assert sum(s.duration_seconds for s in render) == 600


def test_volume_is_computed_from_dell_dimensions():
    assert math.isclose(engine.VOLUME_L, 206 * 79.3 * 178 / 1e6)
    assert 2.90 < engine.VOLUME_L < 2.92


# --- watts into seconds --------------------------------------------------------

EXPONENTS = [1 / 3, 0.5, 0.75, 1.0]


def cost(name, exponent):
    return time_cost(TRACES[name], value_baseline(name), exponent)


@pytest.mark.parametrize("name", list(SCENARIOS))
def test_a_run_compared_with_itself_costs_nothing(name):
    for e in EXPONENTS:
        assert time_cost(TRACES[name], TRACES[name], e) == {"cpu": 0.0, "gpu": 0.0}


def test_the_render_180_processor_cost_at_exponent_one():
    burst = step("render-280", "burst").cpu_watts
    got = cost("render-180", 1.0)
    assert math.isclose(got["cpu"], (burst - 76.0) / 65.0 * 28)
    assert round(got["cpu"], 1) == 15.3
    assert got["gpu"] == 0, "a GPU job loses nothing under cpu-first"
    assert round(cost("render-180", 1 / 3)["cpu"], 1) == 4.0
    assert got["cpu"] / job_seconds(TRACES["render-180"]) < 0.03


def test_gpu_first_moves_the_time_to_the_card():
    got = cost("render-180-gpu-first", 1.0)
    assert got["cpu"] == 0 and got["gpu"] > 0
    both = cost("render-180-proportional", 1.0)
    assert both["cpu"] > 0 and both["gpu"] > 0


def test_ports_loaded_costs_the_card_for_the_whole_job():
    """59 W for 70 W over all 600 s, made up afterwards at 59 W."""
    for e in EXPONENTS:
        assert math.isclose(cost("ports-loaded", e)["gpu"], 600 * ((70 / 59) ** e - 1))
    assert (round(cost("ports-loaded", 1 / 3)["gpu"]), round(cost("ports-loaded", 1.0)["gpu"])) == (35, 112)


def test_on_280w_the_loaded_ports_cost_the_card_nothing():
    for s in value_baseline("ports-loaded"):
        if s.phase in ("burst", "sustained"):
            assert s.gpu_watts == 70.0


@pytest.mark.parametrize("name", list(SCENARIOS))
def test_cost_rises_with_the_exponent_and_is_never_negative(name):
    for chip in ("cpu", "gpu"):
        values = [cost(name, e)[chip] for e in EXPONENTS]
        assert values[0] >= 0 and values == sorted(values)
    if SCENARIOS[name]["adapter"] == 280.0:
        assert cost(name, 1.0) == {"cpu": 0.0, "gpu": 0.0}


def test_different_workloads_are_not_compared():
    with pytest.raises(ValueError):
        time_cost(TRACES["burst-only"], TRACES["render-280"], 1.0)
