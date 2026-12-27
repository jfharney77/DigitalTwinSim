"""``twinkit.harmonics`` (DCI-088): the three facts, Parseval, the K-factor of a
sine, and the spec's balanced table reproduced to 3 decimals.

The neutral here is summed with complex arithmetic; the fundamental-only case
is checked against PhysicsRackPower's real-valued closed form, rewritten below
so this file does not import a component.
"""

from __future__ import annotations

import math
import random

import pytest

from twinkit import harmonics as H


def closed_form(a: float, b: float, c: float) -> float:
    """PhysicsRackPower engine.neutral_current, restated."""
    return math.sqrt(0.5 * ((a - b) ** 2 + (b - c) ** 2 + (c - a) ** 2))


def test_fundamental_only_reproduces_the_closed_form():
    rng = random.Random(88)
    for _ in range(200):
        a, b, c = (rng.uniform(0, 40) for _ in range(3))
        n = H.neutral(({1: a}, {1: b}, {1: c}))[1]
        assert abs(n - closed_form(a, b, c)) <= 1e-9


def test_fact_1_triplens_add_exactly():
    for h in (3, 9, 15, 21, 27, 33, 39):
        n = H.neutral(({h: 1.7}, {h: 1.7}, {h: 1.7}))[h]
        assert abs(n - 3 * 1.7) <= 1e-12
        n = H.neutral(({h: 1.0}, {h: 2.0}, {h: 0.5}))[h]
        assert abs(n - 3.5) <= 1e-12


def test_fact_2_balanced_non_triplens_cancel_and_unbalanced_use_the_closed_form():
    for h in H.ORDERS:
        if h % 3 == 0:
            continue
        assert H.neutral(({h: 2.5}, {h: 2.5}, {h: 2.5}))[h] < 1e-12
        n = H.neutral(({h: 4.0}, {h: 3.0}, {h: 2.0}))[h]
        assert abs(n - closed_form(4.0, 3.0, 2.0)) <= 1e-9


@pytest.mark.parametrize("width,ratio", [
    (30, 1.732), (50, 1.732), (59, 1.732), (70, 1.464), (90, 1.000), (120, 0.000),
])
def test_fact_3_narrow_pulses_put_root_3_phases_on_the_neutral(width, ratio):
    """Rectangular pulses, two per phase per cycle, in the time domain only:
    i_N = i_A + i_B + i_C. Below 60 degrees the six pulses never overlap."""
    n = 36000
    ph = [H.pulse_wave(width, 120.0 * x, n) for x in range(3)]
    i_n = [a + b + c for a, b, c in zip(*ph)]

    def r(v):
        return math.sqrt(sum(x * x for x in v) / len(v))

    assert round(r(i_n) / r(ph[0]), 3) == ratio
    if width < 60:
        assert abs(r(i_n) / r(ph[0]) - math.sqrt(3)) < 1e-9


def test_cauchy_schwarz_bound_is_reached_by_a_pure_third():
    spectra = ({3: 1.0}, {3: 1.0}, {3: 1.0})
    assert abs(H.neutral_rms(spectra) - 3.0) < 1e-12


def test_parseval_time_domain_rms_matches_the_spectrum():
    spec = H.scaled({h: r * 4.0 for h, r in H.class_d_shape(230.0).items()}, 0.6)
    samples = H.synth(spec, 0.0, 400, phases={3: 0.4, 5: 1.1})
    t_rms = math.sqrt(sum(x * x for x in samples) / len(samples))
    assert abs(t_rms - H.rms(spec)) < 1e-6


def test_k_factor_of_a_sine_is_one_and_thd_zero():
    assert H.k_factor({1: 7.0}) == 1.0
    assert H.thd({1: 7.0}) == 0.0
    assert H.true_pf({1: 7.0}, 0.9) == 0.9


def test_class_d_limit_is_the_lower_of_per_watt_and_cap():
    lim = H.class_d_limit(1000.0)
    assert lim[3] == 2.30 and lim[5] == 1.14
    small = H.class_d_limit(500.0)
    assert all(abs(small[h] - H.CLASS_D_MA_PER_W[h] * 0.5) < 1e-12 for h in small)


# The spec's balanced table: 600 W per phase, 230 V, cos phi_1 = 1, Class D
# shape scaled by s. Columns: THD %, true PF, I_phase, I_N, I_N/I_phase, K.
BALANCED = [
    (1.0, 94.7, 0.726, 3.593, 6.221, 1.732, 13.73),
    (0.5, 47.3, 0.904, 2.886, 3.110, 1.078, 5.93),
    (0.25, 23.7, 0.973, 2.681, 1.555, 0.580, 2.43),
    (0.1, 9.5, 0.996, 2.620, 0.622, 0.237, 1.24),
    (0.0, 0.0, 1.000, 2.609, 0.000, 0.000, 1.00),
]


@pytest.mark.parametrize("s,thd,pf,i_ph,i_n,ratio,k", BALANCED)
def test_the_balanced_table(s, thd, pf, i_ph, i_n, ratio, k):
    i1 = 600.0 / 230.0
    spec = {h: r * i1 for h, r in H.scaled(H.class_d_shape(230.0), s).items()}
    assert round(100 * H.thd(spec), 1) == thd
    assert round(H.true_pf(spec, 1.0), 3) == pf
    assert round(H.rms(spec), 3) == i_ph
    n = H.neutral_rms((spec, spec, spec))
    assert round(n, 3) == i_n
    assert round(n / H.rms(spec), 3) == ratio
    assert round(H.k_factor(spec), 2) == k


def test_pf_consistent_scale_is_0_2144():
    s = H.scale_for_pf(H.class_d_shape(230.0), 0.98)
    assert round(s, 4) == 0.2144
    spec = H.scaled(H.class_d_shape(230.0), s)
    assert abs(H.true_pf(spec, 1.0) - 0.98) < 1e-12
    assert round(100 * H.thd(spec), 1) == 20.3
    assert round(H.k_factor(spec), 2) == 2.07
