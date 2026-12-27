"""A power supply's loss as a curve: fixed + proportional + I²R (DCI-369).

A vendor's efficiency table usually stops at 20% load. Below that a supply's
efficiency falls quickly, and a twin that holds the 20% figure flatters it.
The losses of a switching supply have a standard shape,

    L(P) = a + b·P + c·P²        (watts lost at P watts of DC output)

``a`` is the fixed part (control, housekeeping, switching and core losses),
``b·P`` the part that follows output (rectifier and diode drops), and ``c·P²``
the part that follows the square of the current (copper and MOSFET I²R).
None of the three can be negative in a real supply.

``fit_loss`` fits that shape to published (load, efficiency) points. With
three points it first solves for the curve through all three; if a
coefficient comes out negative it falls back to non-negative least squares on
the losses in watts. The result below the lowest published point is an
extrapolation of a physical shape, not a measurement, and callers must label
it so. ``residuals`` gives the gap at each published point, to show beside
any figure taken from the curve.

Pure: no IO, no clock, no randomness. Efficiencies are percentages, as in the
tables they come from.
"""

from __future__ import annotations

from itertools import combinations
from math import sqrt
from typing import NamedTuple, Sequence


class LossFit(NamedTuple):
    """``L(P) = a + b·P + c·P²`` in watts, with P in watts of DC output."""

    a: float          # W
    b: float          # W per W
    c: float          # W per W²
    #: True when the curve passes through every point (the exact solve gave
    #: no negative coefficient); False when a coefficient was held at zero
    #: and the rest fitted by least squares.
    exact: bool
    #: Names of the coefficients held at zero, in order: a subset of a, b, c.
    held_at_zero: tuple[str, ...]


class Residual(NamedTuple):
    load_percent: float
    dc_watts: float
    published_percent: float
    fitted_percent: float
    #: fitted minus published, in percentage points.
    gap_points: float


def loss_at_point(dc_watts: float, efficiency_percent: float) -> float:
    """Watts lost at a published point: P(1/η − 1)."""
    if not 0.0 < efficiency_percent <= 100.0:
        raise ValueError(f"efficiency {efficiency_percent}% is not in (0, 100]")
    return dc_watts * (100.0 / efficiency_percent - 1.0)


def _solve(matrix: list[list[float]], rhs: list[float]) -> list[float] | None:
    """Gaussian elimination with partial pivoting; None when singular."""
    n = len(rhs)
    m = [row[:] + [rhs[i]] for i, row in enumerate(matrix)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[pivot][col]) < 1e-300:
            return None
        m[col], m[pivot] = m[pivot], m[col]
        for r in range(col + 1, n):
            f = m[r][col] / m[col][col]
            for k in range(col, n + 1):
                m[r][k] -= f * m[col][k]
    out = [0.0] * n
    for r in range(n - 1, -1, -1):
        out[r] = (m[r][n] - sum(m[r][k] * out[k] for k in range(r + 1, n))) / m[r][r]
    return out


def _least_squares(basis: list[list[float]], losses: list[float]) -> list[float] | None:
    """Minimise Σ (Σ_j x_j·basis[i][j] − losses[i])² by the normal equations."""
    k = len(basis[0])
    ata = [[sum(row[i] * row[j] for row in basis) for j in range(k)] for i in range(k)]
    atb = [sum(row[i] * y for row, y in zip(basis, losses)) for i in range(k)]
    return _solve(ata, atb)


def fit_loss(rated_watts: float, points: Sequence[tuple[float, float]]) -> LossFit:
    """Fit ``a + b·P + c·P²`` with a, b, c ≥ 0 to published points.

    ``points`` are ``(load as a percentage of the rating, efficiency in
    percent)``. At least three are needed. The answer is the non-negative
    least-squares fit to the losses in watts, found by trying every set of
    coefficients held at zero (there are seven) and keeping the feasible one
    with the smallest squared error; for a convex problem this small that is
    the exact optimum, with no iteration.
    """
    if len(points) < 3:
        raise ValueError("a three-coefficient loss curve needs at least three points")
    watts = [rated_watts * load / 100.0 for load, _ in points]
    losses = [loss_at_point(p, eta) for p, (_, eta) in zip(watts, points)]
    names = ("a", "b", "c")
    best: tuple[float, int, tuple[float, float, float], tuple[str, ...]] | None = None
    for size in (3, 2, 1):
        for free in combinations(range(3), size):
            basis = [[(1.0, p, p * p)[j] for j in free] for p in watts]
            solved = _least_squares(basis, losses)
            if solved is None or any(x < 0.0 for x in solved):
                continue
            coeffs = [0.0, 0.0, 0.0]
            for j, x in zip(free, solved):
                coeffs[j] = x
            sse = sum(
                (coeffs[0] + coeffs[1] * p + coeffs[2] * p * p - y) ** 2
                for p, y in zip(watts, losses)
            )
            held = tuple(names[j] for j in range(3) if j not in free)
            # Smallest error wins; on a tie, the fit with more free terms.
            key = (sse, len(held))
            if best is None or key < (best[0], best[1]):
                best = (sse, len(held), (coeffs[0], coeffs[1], coeffs[2]), held)
    if best is None:  # every loss is non-negative, so a alone always fits
        raise ValueError("no non-negative loss curve fits these points")
    sse, _, (a, b, c), held = best
    scale = max(losses) or 1.0
    exact = not held and sqrt(sse) < 1e-9 * scale
    return LossFit(a, b, c, exact, held)


def loss_watts(dc_watts: float, fit: LossFit) -> float:
    return fit.a + fit.b * dc_watts + fit.c * dc_watts * dc_watts


def wall_watts(dc_watts: float, fit: LossFit) -> float:
    """Watts at the wall for this DC load. Zero output is taken as off."""
    if dc_watts <= 0.0:
        return 0.0
    return dc_watts + loss_watts(dc_watts, fit)


def efficiency(dc_watts: float, fit: LossFit) -> float:
    """Efficiency in percent at this DC load."""
    if dc_watts <= 0.0:
        return 0.0
    return 100.0 * dc_watts / wall_watts(dc_watts, fit)


def peak_efficiency_watts(fit: LossFit) -> float | None:
    """The DC load at which the curve's efficiency peaks: √(a/c). Below it
    efficiency rises with load; above it it falls. None with no I²R term."""
    if fit.c <= 0.0:
        return None
    return sqrt(fit.a / fit.c)


def residuals(
    rated_watts: float, points: Sequence[tuple[float, float]], fit: LossFit,
) -> list[Residual]:
    """The fitted curve against each published point."""
    out = []
    for load, eta in points:
        p = rated_watts * load / 100.0
        fitted = efficiency(p, fit)
        out.append(Residual(load, p, eta, fitted, fitted - eta))
    return out
