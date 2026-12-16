"""Seconds to the limit if the pump stops (DCI-240). Pure functions.

Two nodes. With no flow the coolant that the plate can still draw on warms at
``P / C``; the silicon follows it through the plate with the lag
``tau = C_si x R_plate``:

    T_si(t) - T_si(0) = (P/C)(t - tau(1 - e^(-t/tau))) - S R_plate (1 - e^(-t/tau))

where ``S`` is processor power shed at t = 0 (``P`` is what is left). Still
coolant mixes by an unknown amount, so ``C`` is bracketed and every answer is
a pair, never one number. Left out: heat reaching the shell through still
coolant, which would lengthen the mild-day times; and the heat the silicon
itself keeps, which would lengthen all of them a little.
"""

from __future__ import annotations

import math

#: Assumption, J/K: processor and plate base (a 12 s lag at 0.08 K/W).
SILICON_J_PER_K = 150.0
#: Assumption, J/K: only the coolant and metal in the plate itself warm up.
#: The other end of the bracket is the engine's whole warmed mass.
PLATE_ONLY_J_PER_K = 400.0


def rise_k(t: float, watts: float, c_bulk: float, r_plate: float,
           c_si: float = SILICON_J_PER_K, shed_watts: float = 0.0) -> float:
    """Silicon's change after ``t`` seconds without flow."""
    tau = c_si * r_plate
    followed = -math.expm1(-t / tau)
    return (watts / c_bulk) * (t - tau * followed) - shed_watts * r_plate * followed


def seconds_to_limit(headroom: float, watts: float, c_bulk: float, r_plate: float,
                     c_si: float = SILICON_J_PER_K, shed_watts: float = 0.0) -> float:
    """Seconds until the silicon has risen by ``headroom``. ``watts`` is the
    whole load after any shedding. Zero when already at the limit."""
    if headroom <= 0:
        return 0.0
    # At t = high the ramp alone has covered the headroom, the lag and the shed.
    low = 0.0
    high = (headroom + shed_watts * r_plate) * c_bulk / watts + c_si * r_plate
    for _ in range(60):
        mid = (low + high) / 2
        if rise_k(mid, watts, c_bulk, r_plate, c_si, shed_watts) < headroom:
            low = mid
        else:
            high = mid
    return (low + high) / 2


def bracket(headroom: float, watts: float, r_plate: float, c_mixed: float,
            shed_watts: float = 0.0) -> tuple[float, float]:
    """(pessimistic, optimistic) seconds: plate only, and the whole mass."""
    low, high = (round(seconds_to_limit(headroom, watts, c, r_plate,
                                        shed_watts=shed_watts), 1)
                 for c in (PLATE_ONLY_J_PER_K, c_mixed))
    return low, high
