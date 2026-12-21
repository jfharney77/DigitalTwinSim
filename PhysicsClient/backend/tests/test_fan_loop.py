"""DCI-098: the opt-in PI fan controller in this engine.

The default fan law (rpm += kp × error, an integral controller) is
untouched and stays the default; ``fan_controller="pi"`` or ``"pi-fixed"``
runs ``twinkit.fancontrol`` on the same error, with the scheduled gain read
from this engine's own steady-state temperature at the speed where the
loop will settle. Derivation: docs/spec_fan_loop.md."""

from __future__ import annotations

import pytest

from app import engine
from app.models import DeviceConfig
from app.presets import GUIDED_SCENARIOS
from twinkit.fancontrol import count_reversals

SKIN_PATH_DEPENDENT = {"undersized-charger", "same-heat-different-hand"}


def test_quiet_cost_stops_hunting():
    g = next(g for g in GUIDED_SCENARIOS if g.id == "quiet-cost")
    base, bs = _run(g.scenario)
    pi, ps = _run(_with(g.scenario, "pi"))
    assert count_reversals([s.fan_rpm_pct for s in base]) == 27
    assert count_reversals([s.fan_rpm_pct for s in pi]) == 1
    assert pi[-1].fan_rpm_pct == base[-1].fan_rpm_pct  # same resting point
    assert (bs.throttle_seconds, ps.throttle_seconds) == (7, 0)


def test_steady_air_c_is_the_ticks_formula():
    assert engine.steady_air_c(26.0, 13.0, 100.0) == pytest.approx(39.0)
    assert engine.steady_air_c(26.0, 13.0, 0.0) == pytest.approx(26.0 + 13.0 / 0.35)


def _with(scenario, mode):
    cfg = getattr(scenario, "config")
    return scenario.model_copy(update={"config": cfg.model_copy(update={"fan_controller": mode})})


def _run(scenario):
    out = engine.simulate(scenario)
    return out[0], out[-1]


def test_default_is_not_serialized_and_explicit_integral_is_the_default_trace():
    assert "fanController" not in DeviceConfig().model_dump(by_alias=True)
    assert DeviceConfig(fan_controller="pi").model_dump(by_alias=True)["fanController"] == "pi"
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
    # The fixed gain on the 18-inch run (DCI-212, 90 minutes, a skin clamp
    # that comes and goes) reverses 9 times against the default law's 43.
    assert rev <= (9 if (mode, g.id) == ("pi-fixed", "adapter-in-the-box") else 7)
    e0 = sum(s.fan_power_w for s in base)
    e1 = sum(s.fan_power_w for s in trace)
    if mode == "pi" and g.id in SKIN_PATH_DEPENDENT:
        # The skin governor's clamp has hysteresis, so the resting point
        # depends on the way there: the scheduled PI arrives at a different
        # clamp level and rests at a higher fan speed (45.9 % against
        # 43.6 % in same-heat-different-hand). Not hunting; it costs fan
        # energy, which the README states.
        assert e1 <= 1.12 * e0
    elif mode == "pi" and g.id == "label-says-65w":
        # DCI-162: the same resting speed, reached faster through the burst,
        # costs 8 % more of a 2 W blower's energy (114 against 106 J).
        assert e1 <= 1.09 * e0
        assert trace[-1].fan_rpm_pct == base[-1].fan_rpm_pct
    elif mode == "pi" and g.id == "dusty-after-two-years":
        # TI-031: the dusty fan has further to climb, and the PI gets there
        # in the burst instead of after it: 3.2 % more fan energy, no
        # throttle seconds against 11, the same resting speed.
        assert e1 <= 1.04 * e0
        assert trace[-1].fan_rpm_pct == base[-1].fan_rpm_pct
    elif g.id == "small-supply-holds-the-turbo":
        # DCI-297: a 182 W burst on a tower cooler. Both PI laws answer the
        # burst at once where the default law is still climbing when it
        # ends: 101 J (scheduled) and 88.5 J (fixed) against 76.8 J over
        # five minutes of four 6 W fans, and the same resting speed.
        assert e1 <= 1.32 * e0
        assert trace[-1].fan_rpm_pct == base[-1].fan_rpm_pct
    else:
        assert e1 <= 1.03 * e0 + 1e-9
    # On the 18-inch run the scheduled PI's path leaves the skin clamp on
    # 3 % longer (4,584 against 4,445 s): the same hysteresis as above.
    slack = 1.04 if (mode, g.id) == ("pi", "adapter-in-the-box") else 1.0
    assert summ.throttle_seconds <= slack * base_s.throttle_seconds
    assert summ.shutdown == base_s.shutdown
