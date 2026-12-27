"""twinkit.psuloss: the fixed + proportional + I²R loss fit (DCI-369)."""

from fractions import Fraction

import pytest

from twinkit import psuloss
from twinkit.psuloss import (
    efficiency,
    fit_loss,
    loss_at_point,
    loss_watts,
    peak_efficiency_watts,
    residuals,
    wall_watts,
)
from twinkit.testing import assert_engine_is_pure

BRONZE = (300, [(20.0, 82.0), (50.0, 85.0), (100.0, 82.0)])
PLATINUM = (500, [(20.0, 90.0), (50.0, 92.0), (100.0, 89.0)])


def exact_three_point_solve(rated, points):
    """The curve through three points by Cramer's rule in fractions: a
    second route to the coefficients, sharing nothing with the module."""
    p = [Fraction(rated) * Fraction(load) / 100 for load, _ in points]
    y = [pi * (Fraction(100) / Fraction(eta) - 1) for pi, (_, eta) in zip(p, points)]

    def det(m):
        return (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
                - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
                + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))

    base = [[Fraction(1), pi, pi * pi] for pi in p]
    d = det(base)
    out = []
    for col in range(3):
        m = [row[:] for row in base]
        for r in range(3):
            m[r][col] = y[r]
        out.append(det(m) / d)
    return out


def test_the_module_is_pure():
    assert_engine_is_pure(psuloss)


def test_bronze_passes_through_all_three_targets():
    fit = fit_loss(*BRONZE)
    assert fit.exact and fit.held_at_zero == ()
    assert (round(fit.a, 2), round(fit.b, 4), round(fit.c, 6)) == (8.61, 0.0473, 0.000478)
    a, b, c = exact_three_point_solve(*BRONZE)
    assert fit.a == pytest.approx(float(a), rel=1e-9)
    assert fit.b == pytest.approx(float(b), rel=1e-9)
    assert fit.c == pytest.approx(float(c), rel=1e-9)
    assert all(abs(r.gap_points) < 1e-9 for r in residuals(*BRONZE, fit))


def test_platinum_needs_the_proportional_term_held_at_zero():
    # The curve through all three targets has a negative proportional term,
    # which no supply has.
    a, b, c = exact_three_point_solve(*PLATINUM)
    assert float(b) == pytest.approx(-0.0074, abs=5e-5) and a > 0 and c > 0
    fit = fit_loss(*PLATINUM)
    assert not fit.exact and fit.held_at_zero == ("b",)
    assert (round(fit.a, 2), fit.b, round(fit.c, 6)) == (8.78, 0.0, 0.000212)
    gaps = [round(r.gap_points, 2) for r in residuals(*PLATINUM, fit)]
    assert gaps == [0.18, -0.09, 0.01]


def test_the_least_squares_answer_is_the_best_with_b_at_zero():
    """Normal equations for a + cP² by hand, in fractions."""
    rated, points = PLATINUM
    p = [Fraction(rated) * Fraction(load) / 100 for load, _ in points]
    y = [pi * (Fraction(100) / Fraction(eta) - 1) for pi, (_, eta) in zip(p, points)]
    q = [pi * pi for pi in p]
    n, sq, sqq, sy, sqy = 3, sum(q), sum(x * x for x in q), sum(y), sum(a * b for a, b in zip(q, y))
    c = (n * sqy - sq * sy) / (n * sqq - sq * sq)
    a = (sy - c * sq) / n
    fit = fit_loss(rated, points)
    assert fit.a == pytest.approx(float(a), rel=1e-9)
    assert fit.c == pytest.approx(float(c), rel=1e-9)

    def sse(aa, bb, cc):
        return sum((aa + bb * float(pi) + cc * float(pi) ** 2 - float(yi)) ** 2 for pi, yi in zip(p, y))

    best = sse(fit.a, fit.b, fit.c)
    # No nearby non-negative curve does better.
    for da in (-0.05, 0.0, 0.05):
        for db in (0.0, 0.0005, 0.002):
            for dc in (-2e-6, 0.0, 2e-6):
                assert sse(fit.a + da, fit.b + db, fit.c + dc) >= best - 1e-12


@pytest.mark.parametrize("supply", [BRONZE, PLATINUM], ids=["bronze", "platinum"])
def test_no_coefficient_is_negative_and_every_target_is_within_a_quarter_point(supply):
    fit = fit_loss(*supply)
    assert min(fit.a, fit.b, fit.c) >= 0.0
    assert max(abs(r.gap_points) for r in residuals(*supply, fit)) < 0.25


@pytest.mark.parametrize("supply", [BRONZE, PLATINUM], ids=["bronze", "platinum"])
def test_efficiency_rises_with_load_below_the_first_published_point(supply):
    rated, points = supply
    fit = fit_loss(rated, points)
    first = rated * points[0][0] / 100.0
    assert peak_efficiency_watts(fit) > first
    watts = [first * i / 400 for i in range(1, 401)]
    effs = [efficiency(w, fit) for w in watts]
    assert all(b > a for a, b in zip(effs, effs[1:]))
    assert 0.0 < effs[0] < effs[-1] < 100.0


def test_wall_watts_is_output_plus_loss_and_zero_when_off():
    fit = fit_loss(*BRONZE)
    assert wall_watts(0, fit) == 0.0 and efficiency(0, fit) == 0.0
    for w in (6, 60, 100, 300):
        assert wall_watts(w, fit) == pytest.approx(w + loss_watts(w, fit))
        assert efficiency(w, fit) == pytest.approx(100 * w / wall_watts(w, fit))
    assert loss_at_point(60, 82.0) == pytest.approx(60 / 0.82 - 60)


def test_the_table_of_the_spec():
    """Efficiency and wall watts at the twin's three loads, from the curve
    alone (the twin uses it below 20% load only)."""
    bronze, platinum = fit_loss(*BRONZE), fit_loss(*PLATINUM)
    got = {
        (name, w): (round(efficiency(w, fit), 1), round(wall_watts(w, fit), 1))
        for name, fit in (("300", bronze), ("500", platinum)) for w in (6, 60, 100)
    }
    assert got == {
        ("300", 6): (40.2, 14.9), ("300", 60): (82.0, 73.2), ("300", 100): (84.7, 118.1),
        ("500", 6): (40.6, 14.8), ("500", 60): (86.3, 69.5), ("500", 100): (90.2, 110.9),
    }


def test_a_curve_needs_three_points_and_a_real_efficiency():
    with pytest.raises(ValueError):
        fit_loss(300, [(20.0, 82.0), (50.0, 85.0)])
    with pytest.raises(ValueError):
        fit_loss(300, [(20.0, 0.0), (50.0, 85.0), (100.0, 82.0)])


def test_more_than_three_points_are_fitted_by_least_squares():
    fit = fit_loss(1000, [(10.0, 90.0), (20.0, 92.0), (50.0, 94.0), (100.0, 91.0)])
    assert min(fit.a, fit.b, fit.c) >= 0.0
    assert not fit.exact
    assert max(abs(r.gap_points) for r in residuals(
        1000, [(10.0, 90.0), (20.0, 92.0), (50.0, 94.0), (100.0, 91.0)], fit)) < 1.5
