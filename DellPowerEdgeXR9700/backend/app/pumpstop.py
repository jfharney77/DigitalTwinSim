"""The ``pump-stop`` scenario (DCI-240): the loop stops under load. Pure.

A pump-on step of the trace is replayed second by second with no flow, twice:
once with only the processor's own throttle acting, and once with the
controller shedding the processor to its boot level at 5 s. Each is run at
both ends of the coolant bracket in ``ridethrough.py``.

The throttle rule: when the silicon reaches the limit, processor watts are cut
to whatever holds it there, ``(limit - coolant) / R_plate``. When that reaches
zero the throttle has nothing left to give and the box switches off.
"""

from __future__ import annotations

from .engine import (_BOOT, _HOT, _LOAD, _ON_AIR, MAX_SECTORS, R_PLATE_K_PER_W,
                     SILICON_LIMIT_C, WARMED_MASS_J_PER_K, simulate)
from .leveling import L
from .models import PumpStopMoment, PumpStopResponse, PumpStopRun
from .ridethrough import PLATE_ONLY_J_PER_K, SILICON_J_PER_K, bracket

BUDGETS = {"load": _LOAD, "hotday": _HOT, "evening": _HOT}
SHED_AT_S = 5
END_S = 120
#: Integration steps per second.
_PER_S = 50


def sectors_for(soc_watts: float) -> int:
    """Sectors the processor can carry, from the trace's own budgets: none at
    its boot level, all of them at the on-air level, in proportion between."""
    share = (soc_watts - _BOOT["soc"]) / (_ON_AIR["soc"] - _BOOT["soc"])
    return int(MAX_SECTORS * min(1.0, max(0.0, share)) + 1e-9)


def _run(phase: str, coolant: float, silicon: float, c_bulk: float,
         shed: bool) -> PumpStopRun:
    budget = BUDGETS[phase]
    others = sum(budget.values()) - budget["soc"]
    soc = float(budget["soc"])
    tau = SILICON_J_PER_K * R_PLATE_K_PER_W
    dt = 1 / _PER_S
    sectors = MAX_SECTORS
    limit_at = off_at = None
    points: list[PumpStopMoment] = []
    for n in range(END_S * _PER_S + 1):
        t = n * dt
        if shed and n == SHED_AT_S * _PER_S:
            soc = min(soc, float(_BOOT["soc"]))
        if off_at is None:
            sectors = min(sectors, sectors_for(soc))
        if n % _PER_S == 0:
            points.append(PumpStopMoment(
                seconds=n // _PER_S, coolant_c=round(coolant, 1),
                silicon_c=round(silicon, 1), processor_watts=round(soc),
                sectors_on_air=sectors, throttling=limit_at is not None and off_at is None,
                switched_off=off_at is not None))
        if off_at is not None:
            silicon += (coolant - silicon) / tau * dt
            continue
        coolant += (others + soc) / c_bulk * dt
        silicon += (coolant + soc * R_PLATE_K_PER_W - silicon) / tau * dt
        if silicon >= SILICON_LIMIT_C:
            silicon = SILICON_LIMIT_C
            limit_at = limit_at if limit_at is not None else round(t + dt, 1)
            soc = min(soc, (SILICON_LIMIT_C - coolant) / R_PLATE_K_PER_W)
            if soc <= 0:
                soc, others, sectors = 0.0, 0, 0
                coolant = min(coolant, SILICON_LIMIT_C)
                off_at = round(t + dt, 1)
    return PumpStopRun(
        shed=shed, coolant_j_per_k=c_bulk, limit_seconds=limit_at,
        off_seconds=off_at, points=points)


def _note() -> str:
    return L(
        novice=(
            "This box has no fan to fall back on. If the liquid stops moving, "
            "the heat stays next to the chip and the chip gets hotter until "
            "something cuts the power it uses. How fast depends on how much "
            "of the still liquid soaks up heat, and nobody outside Dell knows "
            "that, so we show two answers: a fast one, where only the liquid "
            "right at the chip helps, and a slow one, where all of it does. "
            "The real time should lie between them. Those heat figures are "
            "our assumptions. Dell publishes nothing about a spare pump or "
            "what the box does when its pump fails, so read this as what "
            "happens if the liquid stops, whatever the cause."
        ),
        standard=(
            "If the loop stops there is no fan to fall back on. Two runs "
            "bracket the answer: only the coolant and metal in the cold plate "
            "warm up (400 J/K, an assumption), or the whole warmed mass does "
            "(3,600 J/K, the twin's cold-start estimate). The 150 J/K of the "
            "processor and plate base is an assumption too. Heat reaching the "
            "shell through still coolant is ignored, which makes the "
            "mild-day times too short. Dell publishes nothing about the "
            "pump's redundancy or failure behaviour."
        ),
        expert=(
            "Two nodes, no flow. C = 400 to 3,600 J/K and C_si = 150 J/K are "
            "assumed; natural convection ignored. Dell publishes no pump "
            "redundancy or failure behaviour."
        ),
    )


def _verdict() -> str:
    return L(
        novice=(
            "What saves the chip is its own built-in protection, which slows "
            "it down the moment it gets too hot. It does that without asking "
            "anyone, and phone service drops as it slows. A separate "
            "controller that notices the pump has stopped can do something "
            "kinder: hand the traffic over and cut the work early. On the "
            "hottest afternoon it may have only about 15 seconds. If the heat "
            "keeps building, slowing down is not enough and the box has to "
            "switch off."
        ),
        standard=(
            "The processor's own throttle holds the silicon at the limit, not "
            "the controller. The controller's job is to shed sectors in good "
            "order first, and on the hottest afternoon it may have only "
            "about 15 seconds to notice and act. The throttle only buys time: the coolant "
            "keeps warming, and when no processor power is left to cut the "
            "box must switch off."
        ),
        expert=(
            "Throttle holds T_si; controller only sheds cleanly. Throttling "
            "ends at T_coolant = limit: power off."
        ),
    )


def pump_stop(phase: str = "hotday") -> PumpStopResponse:
    """One pump-on step with the loop stopped, both branches, both ends."""
    state = next(s for s in simulate() if s.phase == phase)
    soc = BUDGETS[phase]["soc"]
    shed_w = soc - _BOOT["soc"]
    return PumpStopResponse(
        phase=phase, ambient_c=state.ambient_c, headroom_c=state.headroom_c,
        limit_c=SILICON_LIMIT_C, load_watts=state.inside_watts,
        shed_at_seconds=SHED_AT_S, shed_to_watts=_BOOT["soc"],
        throttle_only_seconds=state.pump_stop_seconds,
        shed_at_once_seconds=bracket(state.headroom_c, state.inside_watts - shed_w,
                                     R_PLATE_K_PER_W, WARMED_MASS_J_PER_K, shed_w),
        runs=[_run(phase, state.coolant_c, state.silicon_c, c, shed)
              for shed in (False, True)
              for c in (PLATE_ONLY_J_PER_K, WARMED_MASS_J_PER_K)],
        note=_note(), verdict=_verdict(),
    )
