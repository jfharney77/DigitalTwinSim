"""Pure helpers for the synchronous-training pace model (DCI-012).

Derivations, limits and what the model leaves out are in
``PhysicsCompute/MODEL.md``. Times are in units of ``t0``, the step time of
an unclamped GPU, so a pace is a plain fraction of full speed.

Nothing here reads a clock, a file or a random number: the expected maximum
is a deterministic quadrature and the optimizer is a fixed grid followed by
a fixed number of golden-section steps.
"""

from __future__ import annotations

import math

# Half-width of the quadrature window in standard deviations of the slowest
# GPU's step time. Outside it the integrand differs from 0 or 1 by less than
# Phi(-8) = 6e-16 per GPU.
WINDOW_SIGMAS = 8.0
QUAD_INTERVALS = 512
GRID_POINTS = 81
GOLDEN_STEPS = 30
_INV_PHI = (math.sqrt(5.0) - 1.0) / 2.0


def clock_fraction(clamp: float, alpha: float) -> float:
    """Clock as a fraction of full, from a power clamp: power goes as
    clock**alpha, so clock = clamp**(1/alpha)."""
    return clamp ** (1.0 / alpha)


def step_time(phi: float, mem_bound: float) -> float:
    """Step time over t0 at clock fraction ``phi``: the memory-bound share
    ``mem_bound`` of the step does not stretch when the clock slows."""
    return (1.0 - mem_bound) / phi + mem_bound


def norm_cdf(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def expected_max(times: list[float], counts: list[int], sigma: float) -> float:
    """E[max] of independent normal step times.

    ``counts[p]`` GPUs share mean ``times[p]`` and standard deviation
    ``sigma * times[p]``. With F the CDF of the maximum,

        E[max] = lo + integral_lo^hi (1 - F(x)) dx

    for any ``lo`` with F(lo) = 0 and ``hi`` with F(hi) = 1. F is below
    Phi(-8) under ``t_max (1 - 8 sigma)`` (the slowest GPU alone holds it
    there) and every factor is above Phi(8) over ``t_max (1 + 8 sigma)``, so
    the window is the slowest GPU's own spread. The result is floored at
    ``t_max``, which the true value never goes below (the maximum is at least
    the slowest GPU, whose mean is ``t_max``).
    """
    merged: dict[float, int] = {}
    for t, g in zip(times, counts):
        if g > 0:
            merged[t] = merged.get(t, 0) + g
    live = sorted(merged.items())
    if not live:
        return 0.0
    t_max = max(t for t, _ in live)
    if sigma <= 0.0 or sum(g for _, g in live) == 1:
        return t_max
    lo = t_max * (1.0 - WINDOW_SIGMAS * sigma)
    hi = t_max * (1.0 + WINDOW_SIGMAS * sigma)
    h = (hi - lo) / QUAD_INTERVALS
    total = 0.0
    for k in range(QUAD_INTERVALS + 1):
        x = lo + k * h
        f = 1.0
        for t, g in live:
            f *= norm_cdf((x - t) / (sigma * t)) ** g
        w = 0.5 if k in (0, QUAD_INTERVALS) else 1.0
        total += w * (1.0 - f)
    return max(t_max, lo + h * total)


def t_comm(n: int, grad_bytes: float, bandwidth_bytes_s: float, hop_latency_s: float) -> float:
    """Ring all-reduce time in seconds: two passes of (n - 1) hops, each
    moving a 1/n share of the gradient."""
    if n <= 1:
        return 0.0
    return 2.0 * (n - 1) / n * grad_bytes / bandwidth_bytes_s + 2.0 * (n - 1) * hop_latency_s


def sync_step(
    clamps: list[float], counts: list[int], alpha: float, mem_bound: float, sigma: float,
) -> tuple[list[float], list[float], float]:
    """Clock fractions, mean step times and the expected synchronous step
    time, all over t0, for positions at the given power clamps."""
    phis = [clock_fraction(c, alpha) for c in clamps]
    times = [step_time(phi, mem_bound) for phi in phis]
    return phis, times, expected_max(times, counts, sigma)


def pace_independent(times: list[float], counts: list[int]) -> float:
    """Mean of each GPU's own rate: replicas that never wait for each other."""
    n = sum(counts)
    return sum(g / t for t, g in zip(times, counts)) / n if n else 0.0


def barrier_power(
    times: list[float], counts: list[int], run_w: list[float], wait_w: list[float], t_step: float,
) -> tuple[list[float], float]:
    """Each position's GPU power averaged over one step, and the total watts
    spent waiting at the barrier.

    A GPU computes for its own step time at ``run_w`` and then busy-waits to
    the end of the step at ``wait_w``. The split is linear in the step time,
    so the mean step time gives the expected energy exactly.
    """
    per_gpu = []
    waiting = 0.0
    for t, g, p, pw in zip(times, counts, run_w, wait_w):
        wait_share = max(0.0, t_step - t) / t_step
        per_gpu.append(p * (1.0 - wait_share) + pw * wait_share)
        waiting += g * pw * wait_share
    return per_gpu, waiting


def steer(clamps: list[float]) -> list[float]:
    """Pace steering: cap every position to the slowest one's power, which
    at equal TDP is the slowest one's clock."""
    low = min(clamps)
    return [low] * len(clamps)


def cooling_factor(rpm_pct: float) -> float:
    """The engine's fan law: conductance relative to full speed."""
    return 0.35 + 0.65 * (rpm_pct / 100.0)


def sustainable_clamp(
    limit_c: float, margin_c: float, inlet_c: float, preheat_c: float,
    r_th: float, demand_w: float, rpm_pct: float, clamp_floor: float,
) -> float:
    """Largest clamp the worst seat holds at steady state without crossing
    ``limit - margin``: inlet + preheat + clamp * demand * R / cool = limit -
    margin, solved for the clamp and held to [floor, 1]."""
    if demand_w <= 0.0:
        return 1.0
    c = (limit_c - margin_c - inlet_c - preheat_c) * cooling_factor(rpm_pct) / (r_th * demand_w)
    return max(clamp_floor, min(1.0, c))


def fan_for_clamp(
    clamp: float, limit_c: float, margin_c: float, inlet_c: float, preheat_c: float,
    r_th: float, demand_w: float, fan_floor_pct: float,
) -> float:
    """The lowest fan speed at which the worst seat sustains ``clamp``."""
    headroom = limit_c - margin_c - inlet_c - preheat_c
    if headroom <= 0.0:
        return 100.0
    cool = r_th * demand_w * clamp / headroom
    return max(fan_floor_pct, min(100.0, (cool - 0.35) / 0.65 * 100.0))


def maximize(f, lo: float, hi: float) -> tuple[float, float]:
    """Global maximum of ``f`` on [lo, hi] to grid resolution, then refined.

    An 81-point grid finds the best cell without assuming ``f`` has one
    peak; 30 golden-section steps then narrow the two cells around the best
    grid point. The better of the grid point and the refined point is
    returned, so the answer is never below any grid value.
    """
    if hi <= lo:
        return lo, f(lo)
    step = (hi - lo) / (GRID_POINTS - 1)
    xs = [lo + i * step for i in range(GRID_POINTS)]
    ys = [f(x) for x in xs]
    best = max(range(GRID_POINTS), key=lambda i: (ys[i], -i))
    a = xs[max(best - 1, 0)]
    b = xs[min(best + 1, GRID_POINTS - 1)]
    c = b - _INV_PHI * (b - a)
    d = a + _INV_PHI * (b - a)
    fc, fd = f(c), f(d)
    for _ in range(GOLDEN_STEPS):
        if fc >= fd:
            b, d, fd = d, c, fc
            c = b - _INV_PHI * (b - a)
            fc = f(c)
        else:
            a, c, fc = c, d, fd
            d = a + _INV_PHI * (b - a)
            fd = f(d)
    x = (a + b) / 2.0
    y = f(x)
    return (x, y) if y > ys[best] else (xs[best], ys[best])
