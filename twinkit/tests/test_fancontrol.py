"""DCI-098: the fan-loop algebra in twinkit/fancontrol.py.

The integral law's pole modulus is √(1 − DT/τ) for every gain; the PI with
Ti = τ is first order on the linearised plant; the margins reproduce the
hand-derived table in docs/spec_fan_loop.md."""

from __future__ import annotations

import math
import random

import pytest

from twinkit import fancontrol as fc
from twinkit.testing import assert_engine_is_pure


def test_module_is_pure():
    assert_engine_is_pure(fc)


def test_determinant_does_not_depend_on_the_gain():
    rng = random.Random(98)
    for _ in range(500):
        k = rng.uniform(0.01, 20.0)
        g = rng.uniform(0.01, 10.0)
        tau = rng.uniform(2.0, 300.0)
        (a, b), (c, d) = fc.loop_matrix(k, g, tau)
        assert a * d - b * c == pytest.approx(1.0 - 1.0 / tau, rel=1e-9, abs=1e-12)
        p1, p2 = fc.loop_poles(k, g, tau)
        assert p1 * p2 == pytest.approx(1.0 - 1.0 / tau, rel=1e-9)
        if abs(p1.imag) > 1e-12:  # ringing: both poles on the √det circle
            assert abs(p1) == pytest.approx(math.sqrt(1.0 - 1.0 / tau), rel=1e-9)
            assert abs(p2) == pytest.approx(math.sqrt(1.0 - 1.0 / tau), rel=1e-9)


def test_settling_time_is_the_same_for_every_ringing_gain():
    times = {round(fc.ring(k, 0.8, 20.0)["settle_2pct_s"], 6) for k in (0.5, 1, 3, 6, 12)}
    assert len(times) == 1
    assert next(iter(times)) == pytest.approx(152.5, abs=0.1)


def test_real_pole_bound():
    bound = fc.real_pole_gain_bound(20.0)
    assert bound == pytest.approx(0.0128, abs=1e-4)
    assert fc.ring(bound * 0.99, 1.0, 20.0)["period_s"] is None
    assert fc.ring(bound * 1.5, 1.0, 20.0)["period_s"] is not None


def test_simulated_integral_loop_rings_at_the_predicted_period():
    """The linearised plant in the engines' order of operations."""
    k, g, tau = 3.0, 0.805, 20.0
    x, v = 5.0, 0.0
    xs = []
    for _ in range(200):
        x = x + (-x - g * v) / tau
        v = v + k * x
        xs.append(x)
    period = fc.ring_period(list(range(200)), xs, 0.0)
    assert period == pytest.approx(fc.ring(k, g, tau)["period_s"], rel=0.02)


@pytest.mark.parametrize("lam", [1.0, 2.0, 3.0])
def test_pi_step_response_is_first_order_with_tau_over_kc_g(lam):
    """Setpoint step on the linearised plant, advanced the engines' way (one
    Euler step of the thermal mass per tick). With Ti = τ the PI's zero sits
    on the plant's pole, so the error decays geometrically: each tick it
    falls by DT / τ_cl, τ_cl = τ / (Kc g), within 5 %."""
    g, tau = 0.8, 20.0
    loop = fc.FanLoop(mode="pi", lam=lam, kc_min=0.01, kc_max=100.0, ti_s=tau)
    temp_dev, u, target = 0.0, 50.0, -4.0
    e_prev = 0.0       # the error just before the setpoint moved
    errs = []
    for _ in range(40):
        temp_dev += (-g * (u - 50.0) - temp_dev) / tau
        err = temp_dev - target
        u = fc.step(loop, u, err, e_prev, g, 0.0, 100.0)
        e_prev = err
        errs.append(err)
    tau_cl = tau / (fc.scheduled_gain(loop, g) * g)
    assert tau_cl == pytest.approx(tau / lam)
    for i in range(2, 15):
        assert 1.0 - errs[i + 1] / errs[i] == pytest.approx(1.0 / tau_cl, rel=0.05)
    # No overshoot: the error never changes sign.
    assert min(errs) > 0


def test_spec_margin_table():
    m = fc.margins("integral", 3.0, 0.805, 20.0)
    assert m["crossover_rad_s"] == pytest.approx(0.346, abs=0.001)
    assert m["phase_margin_deg"] == pytest.approx(8.2, abs=0.1)
    m = fc.margins("integral", 3.0, 0.805, 20.0, sensor_lag_s=2, fan_lag_s=3)
    assert m["phase_margin_deg"] == pytest.approx(-59.5, abs=0.1)
    assert m["gain_margin_db"] == pytest.approx(-20.6, abs=0.1)
    m = fc.margins("pi", 2.5, 0.805, 20.0, sensor_lag_s=2, fan_lag_s=3)
    assert m["phase_margin_deg"] == pytest.approx(63.3, abs=0.1)
    assert m["gain_margin_db"] == pytest.approx(18.4, abs=0.1)
    m = fc.margins("pi", 2.5, 3.308, 20.0, sensor_lag_s=2, fan_lag_s=3)
    assert m["phase_margin_deg"] == pytest.approx(21.1, abs=0.1)


@pytest.mark.parametrize("g", [0.02, 0.1, 0.5, 1.0, 3.0, 10.0])
def test_scheduled_gain_keeps_the_margin_at_every_plant_gain(g):
    loop = fc.FanLoop(mode="pi", lam=2.0, kc_min=0.2, kc_max=40.0)
    kc = fc.scheduled_gain(loop, g)
    m = fc.margins("pi", kc, g, 20.0, sensor_lag_s=2, fan_lag_s=3)
    assert m["phase_margin_deg"] >= 59.0


def test_step_laws():
    integ = fc.FanLoop(mode="integral", kp=3.0)
    assert fc.step(integ, 50.0, 2.0, 0.0, 0.0, 15.0, 100.0) == 56.0
    assert fc.step(integ, 99.0, 2.0, 0.0, 0.0, 15.0, 100.0) == 100.0
    assert fc.step(integ, 16.0, -2.0, 0.0, 0.0, 15.0, 100.0) == 15.0
    fixed = fc.FanLoop(mode="pi-fixed", kc_fixed=1.5, ti_s=20.0)
    # P on the change, I on the error: 1.5·(2 − 1) + 1.5·(1/20)·2 = 1.65
    assert fc.step(fixed, 50.0, 2.0, 1.0, 123.0, 15.0, 100.0) == pytest.approx(51.65)
    with pytest.raises(ValueError):
        fc.FanLoop(mode="proportional")


def test_settling_speed_and_central_difference():
    f = lambda u: 100.0 + 2000.0 / u  # convex, falling
    u = fc.settling_speed(f, 140.0, 15.0, 100.0)
    assert u == pytest.approx(50.0, abs=1e-6)
    assert fc.settling_speed(f, 300.0, 15.0, 100.0) == 15.0
    assert fc.settling_speed(f, 110.0, 15.0, 100.0) == 100.0
    assert fc.central_difference(f, 50.0, 0.5) == pytest.approx(2000.0 / 2500.0, rel=1e-3)


def test_reversals_and_lag_factor():
    assert fc.count_reversals([1, 2, 3, 2, 1, 1.02, 2]) == 2
    assert fc.count_reversals([1, 1.01, 1.0, 1.02]) == 0
    assert fc.lag_factor(0.0) == 1.0
    assert fc.lag_factor(3.0) == pytest.approx(1 - math.exp(-1 / 3))
