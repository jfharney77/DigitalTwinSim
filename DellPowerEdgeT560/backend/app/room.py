"""After six: how much of the evening's warming is the server's (DCI-379). Pure.

The same one-node room as ``thermal.py``::

    C dT/dt = Q - UA (T - T_start)
    rise(t) = (Q / UA) (1 - exp(-t / tau)),   tau = C / UA

asked three questions the heat-sink card does not ask:

* ``time_to_rise``: how long until the room is ``dT`` warmer, which is finite
  only when ``dT`` is less than the settled rise ``Q / UA``;
* ``heat_for_rise``: the steady heat that would warm the room by ``dT`` in a
  given time, so that a scripted "28 °C two hours later" can be split into the
  server's share and everything else's;
* ``crossing_c``: the temperature at which a sound figure crosses a limit, on
  the straight line between two published points. The line is a reading: a
  vendor that prints two points has not printed a curve.

Nothing here knows the T560. It imports ``math`` and ``thermal`` only.
"""

from __future__ import annotations

from math import exp

from .thermal import hours_to_limit, temp_after

_EPS = 1e-9


def time_constant_hours(ua_w_k: float, capacity_j_k: float) -> float:
    if ua_w_k <= 0 or capacity_j_k <= 0:
        raise ValueError("UA and capacity must be positive")
    return capacity_j_k / ua_w_k / 3600


def rise(hours: float, watts: float, ua_w_k: float, capacity_j_k: float) -> float:
    """Kelvin above the starting temperature after ``hours``."""
    return temp_after(hours, watts, ua_w_k, 0.0, capacity_j_k)


def time_to_rise(
    rise_k: float, watts: float, ua_w_k: float, capacity_j_k: float
) -> float | None:
    """Hours until the room is ``rise_k`` warmer; None when it never is,
    because the settled rise ``watts / UA`` does not exceed it."""
    if rise_k <= 0:
        return 0.0
    return hours_to_limit(watts, ua_w_k, 0.0, capacity_j_k, rise_k)


def heat_for_rise(
    rise_k: float, hours: float, ua_w_k: float, capacity_j_k: float
) -> float:
    """The steady watts that warm the room by ``rise_k`` in exactly ``hours``:
    ``UA dT / (1 - exp(-t / tau))``. Always more than ``UA dT``, the heat that
    would only hold that rise once reached."""
    if hours <= 0:
        raise ValueError("hours must be positive")
    if rise_k < 0:
        raise ValueError("rise must not be negative")
    tau = time_constant_hours(ua_w_k, capacity_j_k)
    return ua_w_k * rise_k / (1 - exp(-hours / tau))


def crossing_c(
    cold_c: float, cold_bels: float, warm_c: float, warm_bels: float, limit_bels: float
) -> float | None:
    """Where the straight line from ``(cold_c, cold_bels)`` to
    ``(warm_c, warm_bels)`` meets ``limit_bels``.

    None when the limit is not between the two figures: the build is already
    over it at the cold point, or still under it at the warm one. The line is
    never extended past either point.
    """
    if warm_c <= cold_c:
        raise ValueError("the warm point must be warmer than the cold one")
    if cold_bels > limit_bels + _EPS or warm_bels < limit_bels - _EPS:
        return None
    if warm_bels - cold_bels <= _EPS:
        # A flat line sitting on the limit never leaves it.
        return None
    share = (limit_bels - cold_bels) / (warm_bels - cold_bels)
    return cold_c + share * (warm_c - cold_c)
