"""The plate heat exchanger as a counterflow effectiveness-NTU model.

Pure functions, no constants of their own: the engine passes every number in
from ``constants.py``, and ``tests/test_hx.py`` checks each function against a
closed form or an independent calculation. The derivation, the limiting cases
and what the model leaves out are in ``PhysicsCDU/MODEL.md``.

Notation (all capacity rates and conductances in kW/K, temperatures in °C,
heat in kW):

* ``c_s`` — secondary (rack coolant) capacity rate, mass flow × specific heat
* ``c_p`` — primary (facility water) capacity rate
* ``ua``  — overall conductance of the plate pack at the current flows
* ``ntu`` — number of transfer units, ``ua / min(c_s, c_p)``
* ``cr``  — capacity ratio, ``min / max``
* ``eps`` — effectiveness: heat moved ÷ the most a perfect exchanger could move
"""

from __future__ import annotations

from math import exp, log

BALANCED_TOL = 1e-6   # |1 − cr| below this uses the balanced-flow limit
BISECTIONS = 60       # halvings in the valve solve: 2^-60 of the span


def effectiveness(ntu: float, cr: float) -> float:
    """Counterflow effectiveness.

    ε = (1 − e^(−NTU(1−Cr))) / (1 − Cr·e^(−NTU(1−Cr))) for Cr < 1, and
    NTU / (1 + NTU) in the balanced limit Cr → 1. Cr → 0 gives 1 − e^(−NTU).
    """
    if ntu <= 0.0:
        return 0.0
    if abs(1.0 - cr) < BALANCED_TOL:
        return ntu / (1.0 + ntu)
    x = exp(-ntu * (1.0 - cr))
    return (1.0 - x) / (1.0 - cr * x)


def conductance(
    ua0: float,
    sec_ratio: float,
    pri_ratio: float,
    *,
    split: tuple[float, float, float],
    exponent: float,
    fouling_k_per_kw: float = 0.0,
) -> float:
    """UA at the current flows, from three resistances in series.

    1/UA = (1/UA₀)·[ s·(ṁs₀/ṁs)^n + p·(ṁp₀/ṁp)^n + w ] + R_f

    ``split`` = (s, p, w) is the share of the clean design resistance in the
    secondary film, the primary film and the plate wall; it sums to 1, so the
    clean exchanger at design flows has UA = UA₀. ``sec_ratio`` and
    ``pri_ratio`` are each side's flow over its design flow. A film
    coefficient goes like flow^n, so its resistance goes like flow^−n. Zero
    flow on either side means no conductance.
    """
    if sec_ratio <= 0.0 or pri_ratio <= 0.0 or ua0 <= 0.0:
        return 0.0
    s, p, w = split
    r = (s * sec_ratio ** -exponent + p * pri_ratio ** -exponent + w) / ua0
    return 1.0 / (r + fouling_k_per_kw)


def transfer_rate(c_s: float, c_p: float, ua: float) -> float:
    """ε·C_min in kW/K: heat moved per kelvin between the two inlets."""
    c_min = min(c_s, c_p)
    if c_min <= 0.0 or ua <= 0.0:
        return 0.0
    return effectiveness(ua / c_min, c_min / max(c_s, c_p)) * c_min


def approach(q: float, c_s: float, c_p: float, ua: float) -> float:
    """Steady approach (secondary out − primary in) while carrying ``q``.

    Q = ε·C_min·(T_s,ret − T_p,sup) and T_s,ret = T_s,sup + Q/C_s, so
    a = Q·(1/(ε·C_min) − 1/C_s). Never negative, because ε·C_min ≤ C_s.
    """
    g = transfer_rate(c_s, c_p, ua)
    if g <= 0.0 or c_s <= 0.0:
        return float("inf") if q > 0.0 else 0.0
    return q * (1.0 / g - 1.0 / c_s)


def lmtd(hot_in: float, hot_out: float, cold_in: float, cold_out: float) -> float:
    """Log-mean temperature difference of a counterflow exchanger.

    The two end gaps are hot-in − cold-out and hot-out − cold-in. Equal gaps
    give that gap (the limit of the formula). A gap at or below zero is a
    temperature cross, which has no log mean: returns 0.
    """
    d_hot = hot_in - cold_out
    d_cold = hot_out - cold_in
    if d_hot <= 0.0 or d_cold <= 0.0:
        return 0.0
    if abs(d_hot - d_cold) < 1e-9:
        return d_hot
    return (d_hot - d_cold) / log(d_hot / d_cold)


def solve_primary(
    g_wanted: float,
    c_s: float,
    c_p_max: float,
    rate_at,
) -> tuple[float, bool]:
    """The facility capacity rate whose transfer rate is ``g_wanted``.

    ``rate_at(c_p)`` is ε·C_min at that facility flow, including the flow's
    effect on UA; it rises with ``c_p`` (tested), so bisection finds the one
    crossing. Returns ``(c_p, saturated)``: saturated when even the whole
    branch flow ``c_p_max`` cannot reach ``g_wanted``, in which case the valve
    is wide open and the answer is ``c_p_max``.
    """
    if c_p_max <= 0.0 or c_s <= 0.0:
        return 0.0, True
    if g_wanted <= 0.0:
        return 0.0, False
    if rate_at(c_p_max) <= g_wanted:
        return c_p_max, True
    lo, hi = 0.0, c_p_max
    for _ in range(BISECTIONS):
        mid = 0.5 * (lo + hi)
        if rate_at(mid) < g_wanted:
            lo = mid
        else:
            hi = mid
    return hi, False


def design_ua0(
    q: float,
    c_s: float,
    c_p: float,
    target_approach: float,
) -> float:
    """The clean design conductance that gives ``target_approach`` at the
    design point. Used by the tests to check the constant, not by the engine.
    """
    lo, hi = 1e-6, 1e6
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if approach(q, c_s, c_p, mid) > target_approach:
            lo = mid
        else:
            hi = mid
    return hi
