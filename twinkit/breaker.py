"""A breaker that remembers: the two-body thermal model of a miniature circuit
breaker's thermal release (DCI-113). Pure; ``math`` only.

Let x = I / In. Two first-order bodies, in units where a steady x gives a
combined rise of x^2:

    the bimetal (fast):          tau_1 d theta_1/dt = a x^2 - theta_1
    the housing, terminals:      tau_2 d theta_2/dt = (1 - a) x^2 - theta_2

The thermal release trips when theta_1 + theta_2 >= k^2; the magnetic release
trips at once when x >= m. In steady state theta = x^2, so ``k`` is the
ultimate tripping current as a multiple of In. One body cannot both answer a
large overload quickly and remember a day of preload; two can.

At constant x, from (theta_10, theta_20):

    theta(t) = x^2 - (a x^2 - theta_10) e^(-t/tau_1) - ((1-a) x^2 - theta_20) e^(-t/tau_2)

Writing d_i for each body's distance below its share, theta'(t) is
d_1/tau_1 e^(-t/tau_1) + d_2/tau_2 e^(-t/tau_2), which changes sign at most once.
So theta is monotone, or rises to one maximum and falls, or falls to one
minimum and rises; ``trip_eta`` finds the turning point in closed form and
bisects the one bracket that can hold the first crossing. Constants and the
IEC 60898-1 bands they sit in: ``PhysicsRackPower/spec_breaker.md``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

__all__ = ["Breaker", "equilibrium", "step", "theta_at", "trip_eta", "pulse_orbit"]


@dataclass(frozen=True)
class Breaker:
    fast_share: float          # a
    tau_fast_s: float          # tau_1
    tau_slow_s: float          # tau_2
    ultimate: float            # k, multiple of In
    magnetic: float = math.inf  # m, multiple of In

    @property
    def limit(self) -> float:
        return self.ultimate * self.ultimate


def equilibrium(b: Breaker, x: float) -> tuple[float, float]:
    """Both bodies settled at a steady current x."""
    return b.fast_share * x * x, (1.0 - b.fast_share) * x * x


def step(b: Breaker, theta: tuple[float, float], x: float, dt_s: float) -> tuple[float, float]:
    """Exact update over ``dt_s`` at constant x (no Euler error)."""
    s1 = b.fast_share * x * x
    s2 = (1.0 - b.fast_share) * x * x
    return (s1 + (theta[0] - s1) * math.exp(-dt_s / b.tau_fast_s),
            s2 + (theta[1] - s2) * math.exp(-dt_s / b.tau_slow_s))


def theta_at(b: Breaker, theta0: tuple[float, float], x: float, t_s: float) -> float:
    t1, t2 = step(b, theta0, x, t_s)
    return t1 + t2


def _bisect(b: Breaker, theta0: tuple[float, float], x: float, lo: float, hi: float) -> float:
    """theta(lo) < k^2 <= theta(hi); 60 halvings."""
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if theta_at(b, theta0, x, mid) >= b.limit:
            hi = mid
        else:
            lo = mid
    return hi


def trip_eta(b: Breaker, theta0: tuple[float, float], x: float) -> float | None:
    """Seconds until the breaker trips if x holds from state ``theta0``;
    0 if it trips now (magnetic, or already over the line); None if never."""
    if x >= b.magnetic or theta0[0] + theta0[1] >= b.limit:
        return 0.0
    s1 = b.fast_share * x * x
    s2 = (1.0 - b.fast_share) * x * x
    d1, d2 = s1 - theta0[0], s2 - theta0[1]
    tau1, tau2 = b.tau_fast_s, b.tau_slow_s
    # The single turning point, if theta' changes sign (d1, d2 of opposite sign).
    turn = None
    if d1 * d2 < 0.0:
        ratio = -(d1 / tau1) / (d2 / tau2)
        if ratio > 0.0:
            t = math.log(ratio) / (1.0 / tau1 - 1.0 / tau2)
            if t > 0.0:
                turn = t
    if turn is not None and d1 > 0.0:
        # Rises to a maximum at ``turn``, then falls towards x^2.
        if theta_at(b, theta0, x, turn) >= b.limit:
            return _bisect(b, theta0, x, 0.0, turn)
        return None
    # Monotone, or falls to a minimum and then rises towards x^2: a crossing
    # exists only if the limit x^2 is above k^2.
    if x * x <= b.limit:
        return None
    lo = turn or 0.0
    hi = max(lo, 1.0) * 2.0
    while theta_at(b, theta0, x, hi) < b.limit:
        hi *= 2.0
    return _bisect(b, theta0, x, lo, hi)


def pulse_orbit(b: Breaker, x_hi: float, x_lo: float, duty: float, period_s: float) -> dict[str, float]:
    """The periodic orbit a square-wave current settles into: x_hi for
    ``duty`` of ``period_s``, then x_lo. Per body with share s and time
    constant tau, the peak at the end of the high phase is

        M = [u_hi (1 - A) + u_lo A (1 - B)] / (1 - A B),
        A = e^(-D P / tau), B = e^(-(1 - D) P / tau), u = s x^2,

    and the trough is m = u_lo + (M - u_lo) B. Both bodies peak at the same
    instant, so the breaker's peak rise is the sum of their peaks."""
    out: dict[str, float] = {}
    peak = 0.0
    ripple = 0.0
    for name, share, tau in (("fast", b.fast_share, b.tau_fast_s),
                             ("slow", 1.0 - b.fast_share, b.tau_slow_s)):
        a = math.exp(-duty * period_s / tau)
        bb = math.exp(-(1.0 - duty) * period_s / tau)
        u_hi, u_lo = share * x_hi * x_hi, share * x_lo * x_lo
        m_hi = (u_hi * (1.0 - a) + u_lo * a * (1.0 - bb)) / (1.0 - a * bb)
        m_lo = u_lo + (m_hi - u_lo) * bb
        out[f"ripple_{name}"] = m_hi - m_lo
        peak += m_hi
        ripple += m_hi - m_lo
    out["peak"] = peak
    out["ripple"] = ripple
    out["mean_square"] = duty * x_hi * x_hi + (1.0 - duty) * x_lo * x_lo
    out["mean"] = duty * x_hi + (1.0 - duty) * x_lo
    return out
