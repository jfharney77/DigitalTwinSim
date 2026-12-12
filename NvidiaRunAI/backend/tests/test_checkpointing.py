"""The interval formulas (DCI-104): Young's first-order optimum, Daly's
higher-order one, the switch between them, and a numerical check of both
against the renewal model they approximate."""

from __future__ import annotations

import math

import pytest

from app import checkpointing as ck
from twinkit.testing import assert_engine_is_pure

#: The spec's table: (interruption mean in minutes, Young's interval, waste at
#: 45 min, waste at 60 min, waste at the optimum), at a 2-minute write.
TABLE = [
    (250, 31.6, 0.134, 0.153, 0.127),               # borrowing
    (50_000 * 60 / 8, 1225, 0.045, 0.033, 0.0033),  # in quota, 8 GPUs
    (50_000 * 60 / 4, 1732, 0.045, 0.033, 0.0023),  # in quota, 4 GPUs
    (50_000 * 60 / 2, 2449, 0.045, 0.033, 0.0016),  # in quota, 2 GPUs
]


def test_the_module_is_pure():
    assert_engine_is_pure(ck)


@pytest.mark.parametrize("delta,m", [(2, 250), (2, 375_000), (5, 90), (0.5, 1e6)])
def test_youngs_optimum_equalises_the_two_terms(delta, m):
    tau = ck.young_interval(delta, m)
    writing, losing = delta / tau, tau / (2 * m)
    assert writing == pytest.approx(losing, rel=1e-12)
    assert writing == pytest.approx(math.sqrt(delta / (2 * m)), rel=1e-12)
    assert ck.waste_rate(tau, delta, m) == pytest.approx(writing + losing, rel=1e-12)


@pytest.mark.parametrize("delta,m", [(2, 250), (2, 375_000), (5, 90)])
def test_youngs_interval_is_the_minimum_of_the_first_order_waste(delta, m):
    tau = ck.young_interval(delta, m)
    best = ck.waste_rate(tau, delta, m)
    for factor in (0.5, 0.9, 0.99, 1.01, 1.1, 2.0):
        assert ck.waste_rate(tau * factor, delta, m) > best


@pytest.mark.parametrize("m,tau,at45,at60,at_opt", TABLE)
def test_the_specs_table_reproduces(m, tau, at45, at60, at_opt):
    """To 0.1 % of the interval and 0.1 percentage point of waste."""
    assert ck.young_interval(2, m) == pytest.approx(tau, rel=1e-3)
    assert ck.waste_rate(45, 2, m) == pytest.approx(at45, abs=1e-3)
    assert ck.waste_rate(60, 2, m) == pytest.approx(at60, abs=1e-3)
    assert ck.waste_rate(ck.young_interval(2, m), 2, m) == pytest.approx(at_opt, abs=1e-3)


def test_the_two_intervals_differ_about_fortyfold():
    borrowing = ck.young_interval(2, 250)
    in_quota = ck.young_interval(2, 50_000 * 60 / 8)
    assert borrowing == pytest.approx(31.62, abs=0.01)   # about half an hour
    assert in_quota / 60 == pytest.approx(20.4, abs=0.05)  # about a day
    assert 38 < in_quota / borrowing < 40


def _numerical_optimum(delta: float, m: float) -> float:
    """The renewal model's best interval by golden-section search."""
    lo, hi = delta / 100, 20 * math.sqrt(2 * delta * m) + m
    g = (math.sqrt(5) - 1) / 2
    for _ in range(200):
        a, b = hi - g * (hi - lo), lo + g * (hi - lo)
        if ck.exact_waste(a, delta, m) < ck.exact_waste(b, delta, m):
            hi = b
        else:
            lo = a
    return (lo + hi) / 2


def test_young_and_daly_against_the_renewal_model_at_the_twins_numbers():
    """The check the module's docstring reports. At a 2-minute write and 250
    minutes between reclaims: Young 31.6, Daly 30.3, numerical optimum 30.3.
    Young's interval is 1.3 minutes long and costs 0.01 point of waste."""
    best = _numerical_optimum(2, 250)
    assert best == pytest.approx(30.26, abs=0.05)
    assert ck.daly_interval(2, 250) == pytest.approx(best, abs=0.1)
    assert ck.young_interval(2, 250) - best == pytest.approx(1.36, abs=0.05)
    cost = ck.exact_waste(ck.young_interval(2, 250), 2, 250) - ck.exact_waste(best, 2, 250)
    assert 0 < cost < 2e-4
    # The first-order waste reads half a point high beside the renewal model.
    assert ck.waste_rate(ck.young_interval(2, 250), 2, 250) == pytest.approx(0.1265, abs=5e-4)
    assert ck.exact_waste(ck.young_interval(2, 250), 2, 250) == pytest.approx(0.1213, abs=5e-4)


@pytest.mark.parametrize("delta,m", [(2, 10), (2, 20), (2, 60), (2, 960), (25, 250), (2, 375_000)])
def test_daly_tracks_the_renewal_optimum_where_young_drifts(delta, m):
    best = _numerical_optimum(delta, m)
    assert ck.daly_interval(delta, m) == pytest.approx(best, rel=0.01)
    assert abs(ck.daly_interval(delta, m) - best) <= abs(ck.young_interval(delta, m) - best) + 1e-6
    # Whatever interval the twin uses, its waste is within 1 % (relative) of
    # the renewal model's best.
    used = ck.exact_waste(ck.optimal_interval(delta, m), delta, m)
    assert used <= ck.exact_waste(best, delta, m) * 1.01


def test_the_switch_to_daly_is_at_a_tenth():
    assert ck.DALY_ABOVE == 0.1
    assert ck.approximation_for(2, 20) == "young"   # ratio exactly 0.1
    assert ck.approximation_for(2, 19) == "daly"
    assert ck.approximation_for(2, 250) == "young"
    assert ck.optimal_interval(2, 250) == ck.young_interval(2, 250)
    assert ck.optimal_interval(2, 10) == ck.daly_interval(2, 10)
    assert ck.optimal_interval(2, 10) < ck.young_interval(2, 10)
    # Daly's own limit: a write longer than two interruption intervals.
    assert ck.daly_interval(30, 10) == 10


def test_whole_minutes_rounds_halves_up_and_never_to_zero():
    assert ck.whole_minutes(31.62) == 32
    assert ck.whole_minutes(30.5) == 31
    assert ck.whole_minutes(30.49) == 30
    assert ck.whole_minutes(0.2) == 1
