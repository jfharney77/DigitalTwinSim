"""``twinkit.breaker`` (DCI-113): the two-body thermal release.

The closed form against a fine Euler simulation, the IEC 60898-1 conventional
checks, both monotonicities, the first-crossing case, the constant-current
table and the four pulse rows of the spec. Constants are PhysicsRackPower's
(a = 0.4, tau = 40 s and 1,200 s, k = 1.3, m = 5), restated here so this file
does not import a component.
"""

from __future__ import annotations

import math

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from twinkit.breaker import Breaker, equilibrium, pulse_orbit, step, theta_at, trip_eta

B = Breaker(fast_share=0.4, tau_fast_s=40.0, tau_slow_s=1200.0, ultimate=1.3, magnetic=5.0)
HEAVY = 4 * 800 / (230 * 0.98) / 16   # PhysicsRackPower's HEAVY_PHASE, 0.8873 In


def euler_trip(theta, x, dt=0.01, horizon=7200.0):
    t1, t2 = theta
    t = 0.0
    while t < horizon:
        if t1 + t2 >= B.limit:
            return t
        t1 += dt * (B.fast_share * x * x - t1) / B.tau_fast_s
        t2 += dt * ((1 - B.fast_share) * x * x - t2) / B.tau_slow_s
        t += dt
    return None


def test_one_body_closed_form():
    one = Breaker(fast_share=1.0, tau_fast_s=60.0, tau_slow_s=1e9, ultimate=1.2)
    for x, th0 in ((1.5, 0.0), (2.0, 0.5), (1.3, 1.0)):
        expect = 60.0 * math.log((x * x - th0) / (x * x - 1.44))
        assert abs(trip_eta(one, (th0, 0.0), x) - expect) < 1e-6


@pytest.mark.parametrize("x,theta", [(1.45, (0.0, 0.0)), (2.0, equilibrium(B, HEAVY)),
                                     (3.0, equilibrium(B, 0.99))])
def test_closed_form_matches_simulation(x, theta):
    assert abs(trip_eta(B, theta, x) - euler_trip(theta, x)) < 1.0


def test_iec_60898_conventional_currents():
    # 1.13 In from cold: never trips (steady theta 1.2769 < 1.69), and after an
    # hour it reads 1.2388.
    assert trip_eta(B, (0.0, 0.0), 1.13) is None
    hot = step(B, (0.0, 0.0), 1.13, 3600.0)
    assert round(sum(hot), 4) == 1.2388
    # 1.45 In trips within the hour from cold and from that hot state.
    assert trip_eta(B, (0.0, 0.0), 1.45) < 3600.0
    assert round(trip_eta(B, hot, 1.45)) == 309
    assert round(trip_eta(B, (0.0, 0.0), 1.45)) == 1341


# I/In -> trip seconds: cold, from HEAVY_PHASE steady (88.7 %), from 99 % steady.
TABLE = [
    (1.01, None, None, None), (1.10, None, None, None), (1.13, None, None, None),
    (1.25, None, None, None), (1.33, 3119, 2412, 2150), (1.40, 1766, 1149, 934),
    (1.45, 1341, 778, 588), (2.00, 106, 42, 32), (3.00, 23, 12, 9), (5.00, 0, 0, 0),
]


@pytest.mark.parametrize("x,cold,warm,hot", TABLE)
def test_the_constant_current_table(x, cold, warm, hot):
    for theta, want in (((0.0, 0.0), cold), (equilibrium(B, HEAVY), warm),
                        (equilibrium(B, 0.99), hot)):
        got = trip_eta(B, theta, x)
        if want is None:
            assert got is None
        else:
            assert abs(got - want) <= 1.0


@settings(max_examples=60, deadline=None, derandomize=True, database=None)
@given(st.floats(1.31, 4.9), st.floats(0.0, 0.3), st.floats(0.0, 1.0))
def test_trip_time_falls_with_current_and_with_preload(x, dx, pre):
    cold = trip_eta(B, (0.0, 0.0), x)
    assert trip_eta(B, (0.0, 0.0), min(4.99, x + dx)) <= cold + 1e-6
    warm = trip_eta(B, equilibrium(B, pre), x)
    assert warm <= cold + 1e-6


def test_first_crossing_when_the_bimetal_starts_above_its_share():
    """Right after a big overload drops to 1.25 In: the bimetal is hot, the
    housing cool. theta rises to a maximum and falls back to 1.5625 < 1.69, so
    the release trips only if that maximum reaches the line."""
    theta0 = (1.15, 0.55)  # fast above its share (0.625), slow below (0.9375)
    eta = trip_eta(B, theta0, 1.25)
    sim = euler_trip(theta0, 1.25)
    assert eta is not None and sim is not None and abs(eta - sim) < 1.0
    # A cooler start stays under the line all the way.
    assert trip_eta(B, (0.9, 0.55), 1.25) is None
    assert euler_trip((0.9, 0.55), 1.25) is None


# Four 1-kW-class boxes on 16 A at 230 V x 0.98: mean, RMS, peak, ripple.
PULSES = [
    ((1100, 500, 30, 30), 0.887, 0.948, 0.987, 0.1781),
    ((1300, 700, 30, 30), 1.109, 1.158, 1.452, 0.2227),
    ((1300, 700, 2, 2), 1.109, 1.158, 1.349, 0.0155),
    ((1250, 700, 90, 30), 1.234, 1.262, 1.701, 0.2770),
]


@pytest.mark.parametrize("pulse,mean,rms,peak,ripple", PULSES)
def test_the_pulse_rows(pulse, mean, rms, peak, ripple):
    hi, lo, on, off = pulse
    x_hi, x_lo = 4 * hi / 225.4 / 16, 4 * lo / 225.4 / 16
    o = pulse_orbit(B, x_hi, x_lo, on / (on + off), on + off)
    assert round(o["mean"], 3) == mean
    assert round(math.sqrt(o["mean_square"]), 3) == rms
    assert abs(o["peak"] - peak) < 0.001
    assert abs(o["ripple"] - ripple) < 0.0001
    assert o["mean"] <= math.sqrt(o["mean_square"])
    # The orbit, simulated with the exact step until it repeats.
    th = equilibrium(B, math.sqrt(o["mean_square"]))
    top = 0.0
    for cycle in range(math.ceil(24000 / (on + off))):
        th = step(B, th, x_hi, on)
        top = sum(th)
        th = step(B, th, x_lo, off)
    assert abs(top - o["peak"]) < 1e-6


def test_theta_at_is_the_exact_step():
    assert abs(theta_at(B, (0.2, 0.3), 1.1, 50.0) - sum(step(B, (0.2, 0.3), 1.1, 50.0))) < 1e-15
