"""The cold start with a leak to the shell (TI-037). Pure functions.

The trace's preheat is computed as if the warmed mass lost nothing while it
warmed. The shell is in the outside air, so here the mass leaks to it through
a conductance ``G``: one first-order node, ``C dT/dt = P - G (T - T_air)``,
starting at ``T_air``. Closed form:

    t = -(C/G) ln(1 - G (T_start - T_air) / P)

and there is no such time when ``G >= P / (T_start - T_air)``: the node
settles at ``T_air + P/G``, at or below the start threshold.

Dell publishes no heater power, warmed mass or internal thermal resistance.
``C``, ``P`` and ``G`` are this twin's estimates. A single node also ignores
the board warming faster than the cold plate and coolant.
"""

from __future__ import annotations

import math

from .engine import _PREHEAT, COLD_BOOT_MIN_C, RATED_MIN_C, WARMED_MASS_J_PER_K
from .leveling import L
from .models import ColdStartPoint, ColdStartResponse

#: The trace's heater draw, W, and everything else that is on beside it.
HEATER_W = _PREHEAT["heater"]
STANDBY_W = sum(w for rid, w in _PREHEAT.items() if rid != "heater")
#: Points on the curve, ends included.
CURVE_POINTS = 41
#: A start that never finishes is drawn for this many time constants.
NEVER_TAUS = 5.0


def limit_leak_w_per_k(power_w: float, rise_k: float) -> float | None:
    """The leak at and above which the threshold is never reached; ``None``
    when no warming is needed."""
    return power_w / rise_k if rise_k > 0 else None


def preheat_time(leak_w_per_k: float, power_w: float, rise_k: float,
                 c_j_per_k: float = WARMED_MASS_J_PER_K) -> float | None:
    """Seconds to warm the node by ``rise_k``; ``None`` if it never does."""
    if rise_k <= 0:
        return 0.0
    if power_w <= 0 or leak_w_per_k * rise_k >= power_w:
        return None
    if leak_w_per_k == 0:
        return c_j_per_k * rise_k / power_w
    return -(c_j_per_k / leak_w_per_k) * math.log1p(-leak_w_per_k * rise_k / power_w)


def point(t: float, leak_w_per_k: float, power_w: float, ambient_c: float,
          c_j_per_k: float = WARMED_MASS_J_PER_K) -> ColdStartPoint:
    """The node after ``t`` seconds. Stored energy comes from the temperature
    and leaked energy from the integral of the leak, so that stored plus
    leaked equalling supplied is a check and not a definition."""
    if leak_w_per_k == 0:
        rise = power_w * t / c_j_per_k
        leaked = 0.0
    else:
        tau = c_j_per_k / leak_w_per_k
        gone = -math.expm1(-t / tau)  # 1 - exp(-t/tau)
        rise = power_w / leak_w_per_k * gone
        leaked = power_w * (t - tau * gone)
    return ColdStartPoint(
        seconds=round(t, 3),
        temperature_c=round(ambient_c + rise, 3),
        leak_watts=round(leak_w_per_k * rise, 3),
        stored_joules=round(c_j_per_k * rise, 3),
        leaked_joules=round(leaked, 3),
        supplied_joules=round(power_w * t, 3),
    )


def _note() -> str:
    return L(
        novice=(
            "The trace warms the box as if none of the heater's warmth "
            "escaped. Here some of it does: it creeps from the warm parts "
            "into the metal case, which is as cold as the air. The slider "
            "sets how easily it creeps. None of these numbers come from "
            "Dell, which publishes no heater power, no warmed weight and no "
            "insulation figure. A trade report gives the whole box about 18 "
            "kilograms and mentions a heater module; the model warms only a "
            "part of it, as much as about 4 kilograms of aluminium. Dell "
            "rates the box to start in 40 degrees below zero, so the real "
            "design must leak little enough. The model shows why that "
            "matters."
        ),
        standard=(
            "The trace's preheat is the lossless floor: it assumes the warmed "
            "parts lose nothing to the shell. Here they leak to it through a "
            "conductance you set, in watts per kelvin. Dell publishes no "
            "heater power, warmed mass or internal thermal resistance, so "
            "all three are estimates: 3,600 J/K is about 4 kg of aluminium, "
            "not the whole box, which a trade report puts at about 18 kg "
            "with an intelligent heater module. Dell rates the box to -40 "
            "°C, so the real design has a small enough leak; the model shows "
            "why that matters. One node is a simplification: a real board "
            "would warm ahead of the cold plate and coolant."
        ),
        expert=(
            "Single node: C dT/dt = P - G(T - Tair). C, P, G estimated; Dell "
            "publishes none. The -40 °C rating implies the real G is below "
            "P/rise."
        ),
    )


def _verdict_text(verdict: str) -> str:
    if verdict == "never":
        return L(
            novice=(
                "The box never gets warm enough to start. The warmer the "
                "inside gets, the faster heat slips out to the cold case, "
                "until it slips out as fast as the heater puts it in. The "
                "temperature levels off and stays there."
            ),
            standard=(
                "The preheat never ends: the leak grows with the temperature "
                "difference until it equals the input, and the warmed mass "
                "levels off at or below the start threshold."
            ),
            expert="No solution: G ≥ P/rise; asymptote Tair + P/G.",
        )
    if verdict == "lossless":
        return L(
            novice=(
                "With no heat escaping, every bit of the heater's warmth "
                "stays in and the temperature climbs in a straight line. "
                "This is the fastest the warm-up can be, and it is the time "
                "the trace shows."
            ),
            standard=(
                "With no leak the temperature climbs in a straight line. This "
                "is the fastest possible preheat, and the trace's figure."
            ),
            expert="G = 0: linear ramp, t = C·rise/P (trace value).",
        )
    return L(
        novice=(
            "The box still gets warm enough to start, but it takes longer, "
            "because some of the heater's warmth keeps slipping out to the "
            "cold case. The climb slows down as the inside gets warmer."
        ),
        standard=(
            "The preheat still finishes, later than the lossless floor: the "
            "climb slows as the leak grows with the temperature difference."
        ),
        expert="Exponential approach; t = -(C/G) ln(1 - G·rise/P).",
    )


def coldstart(leak_w_per_k: float = 0.0, ambient_c: float = RATED_MIN_C,
              heater_w: int = HEATER_W) -> ColdStartResponse:
    """The preheat with a leak: the time, the limit and the curve."""
    power = STANDBY_W + heater_w
    rise = max(0.0, COLD_BOOT_MIN_C - ambient_c)
    took = preheat_time(leak_w_per_k, power, rise)
    if took is None:
        verdict = "never"
    elif leak_w_per_k == 0:
        verdict = "lossless"
    else:
        verdict = "reaches"
    # "never" implies a leak above zero (power always includes the standby).
    end = took if took is not None else NEVER_TAUS * WARMED_MASS_J_PER_K / leak_w_per_k
    floor = preheat_time(0.0, power, rise)
    limit = limit_leak_w_per_k(power, rise)
    return ColdStartResponse(
        leak_w_per_k=leak_w_per_k,
        ambient_c=ambient_c,
        heater_watts=heater_w,
        power_watts=power,
        threshold_c=COLD_BOOT_MIN_C,
        heat_capacity_j_per_k=WARMED_MASS_J_PER_K,
        verdict=verdict,
        preheat_seconds=None if took is None else round(took),
        lossless_seconds=round(floor),
        limit_leak_w_per_k=None if limit is None else round(limit, 3),
        settle_c=None if leak_w_per_k == 0 else round(ambient_c + power / leak_w_per_k, 2),
        curve=[point(end * i / (CURVE_POINTS - 1), leak_w_per_k, power, ambient_c)
               for i in range(CURVE_POINTS)],
        verdict_text=_verdict_text(verdict),
        note=_note(),
    )
