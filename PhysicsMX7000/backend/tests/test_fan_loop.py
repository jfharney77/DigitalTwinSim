"""DCI-098: the opt-in PI fan controller in this engine.

The default fan law (rpm += kp × error, an integral controller) is
untouched and stays the default; ``fan_controller="pi"`` or ``"pi-fixed"``
runs ``twinkit.fancontrol`` on the same error, with the scheduled gain read
from this engine's own steady-state temperature at the speed where the
loop will settle. Derivation: docs/spec_fan_loop.md."""

from __future__ import annotations

import pytest

from app import engine
from app.models import ChassisConfig
from app.presets import GUIDED_SCENARIOS
from twinkit.fancontrol import count_reversals



def test_noisy_neighbor_stops_hunting():
    g = next(g for g in GUIDED_SCENARIOS if g.id == "noisy-neighbor")
    base, _ = _run(g.scenario)
    pi, _ = _run(_with(g.scenario, "pi"))
    assert count_reversals([s.fan_rpm_pct for s in base]) == 13
    assert count_reversals([s.fan_rpm_pct for s in pi]) == 1
    assert pi[-1].fan_rpm_pct == base[-1].fan_rpm_pct  # same resting point
    assert sum(s.fan_power_w for s in pi) < sum(s.fan_power_w for s in base)


def test_steady_sled_c_falls_with_fan_speed():
    a = engine.steady_sled_c(25.0, 600.0, 20.0, 9, 30.0)
    b = engine.steady_sled_c(25.0, 600.0, 20.0, 9, 60.0)
    assert a > b > 45.0


def _with(scenario, mode):
    cfg = getattr(scenario, "config")
    return scenario.model_copy(update={"config": cfg.model_copy(update={"fan_controller": mode})})


def _run(scenario):
    out = engine.simulate(scenario)
    return out[0], out[-1]


def test_default_is_not_serialized_and_explicit_integral_is_the_default_trace():
    assert "fanController" not in ChassisConfig().model_dump(by_alias=True)
    assert ChassisConfig(fan_controller="pi").model_dump(by_alias=True)["fanController"] == "pi"
    for g in GUIDED_SCENARIOS:
        a, _ = _run(g.scenario)
        b, _ = _run(_with(g.scenario, "integral"))
        assert a == b, g.id


@pytest.mark.parametrize("g", GUIDED_SCENARIOS, ids=[g.id for g in GUIDED_SCENARIOS])
@pytest.mark.parametrize("mode", ["pi", "pi-fixed"])
def test_pi_never_hunts_more_and_costs_no_more_fan_energy(g, mode):
    base, base_s = _run(g.scenario)
    trace, summ = _run(_with(g.scenario, mode))
    rev = count_reversals([s.fan_rpm_pct for s in trace])
    assert rev <= max(5, count_reversals([s.fan_rpm_pct for s in base]))
    assert rev <= 5
    e0 = sum(s.fan_power_w for s in base)
    e1 = sum(s.fan_power_w for s in trace)
    # Within 3 %: composability spends 0.03 kJ more under the PI.
    assert e1 <= 1.03 * e0 + 1e-9
    assert summ.throttle_seconds <= base_s.throttle_seconds
    assert summ.shutdown == base_s.shutdown
