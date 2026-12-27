"""The office as a heat sink: a one-node room (TI-119). Pure.

With the air conditioning off, every watt the server takes from the wall ends
up as heat in the room, and the room loses it only through its walls, glass,
door gaps and whatever air changes it has::

    C dT/dt = P - UA (T - T_out)

``C`` is the room's heat capacity (J/K), ``UA`` what it sheds per kelvin of
difference (W/K), ``P`` the server's wall watts, and ``T_out`` the
temperature of the surroundings. This model holds ``T_out`` at the
temperature the room started at, so with no server the room would not move.
The solution is closed form::

    T(t) = T_start + (P / UA) (1 - exp(-t UA / C))

so the settled rise is ``P / UA`` whatever ``C`` is: the capacity changes how
soon the room gets there, never where.

One node means one temperature for the whole room. Sun, people, open doors
and the server's own fans changing speed are all left out.

Air density is from The Engineering ToolBox, "Air - Thermophysical
Properties" (1.205 kg/m3 at 20 °C; its specific heat there is printed at 0 °C,
1.006 kJ/(kg K)), opened 2026-12-12. The furniture multiplier and every UA
are estimates with no source.

A copy-able unit: it imports only ``math`` and knows nothing about the T560.
"""

from __future__ import annotations

from math import exp, log

AIR_PROPERTIES_URL = "https://www.engineeringtoolbox.com/air-properties-d_156.html"
AIR_DENSITY_KG_M3 = 1.205
AIR_CP_J_KG_K = 1006.0

#: Furniture, plaster and paper warm with the air. Counting them as twice the
#: air again is an estimate; it moves the times, not the settled temperature.
FURNITURE_MULTIPLIER = 3.0

#: Slack for floating point when a settled temperature sits exactly on a limit.
_EPS = 1e-9


def air_capacity_j_k(volume_m3: float) -> float:
    """Heat capacity of the room's air alone."""
    return volume_m3 * AIR_DENSITY_KG_M3 * AIR_CP_J_KG_K


def room_capacity_j_k(volume_m3: float, multiplier: float = FURNITURE_MULTIPLIER) -> float:
    return air_capacity_j_k(volume_m3) * multiplier


def _check(watts: float, ua_w_k: float) -> None:
    if watts < 0:
        raise ValueError("watts must not be negative")
    if ua_w_k <= 0:
        raise ValueError("UA must be positive")


def steady_rise_k(watts: float, ua_w_k: float) -> float:
    _check(watts, ua_w_k)
    return watts / ua_w_k


def steady_c(watts: float, ua_w_k: float, start_c: float) -> float:
    return start_c + steady_rise_k(watts, ua_w_k)


def temp_after(hours: float, watts: float, ua_w_k: float, start_c: float, capacity_j_k: float) -> float:
    """Room temperature ``hours`` after the air conditioning stops."""
    if hours < 0:
        raise ValueError("hours must not be negative")
    _check(watts, ua_w_k)
    return start_c + (watts / ua_w_k) * (1 - exp(-hours * 3600 * ua_w_k / capacity_j_k))


def hours_to_limit(
    watts: float, ua_w_k: float, start_c: float, capacity_j_k: float, limit_c: float
) -> float | None:
    """Hours until the room passes ``limit_c``; None if it never does."""
    _check(watts, ua_w_k)
    if start_c > limit_c:
        return 0.0
    needed = limit_c - start_c
    rise = watts / ua_w_k
    if rise <= needed + _EPS:
        return None
    return -capacity_j_k / ua_w_k * log(1 - needed / rise) / 3600


def ua_to_hold(watts: float, start_c: float, limit_c: float) -> float | None:
    """The least UA that keeps the room at or under ``limit_c`` for ever:
    ``P / (limit - start)``. None when the room starts at the limit or over."""
    if start_c >= limit_c:
        return None
    return watts / (limit_c - start_c)
