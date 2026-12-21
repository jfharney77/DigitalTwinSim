"""What the command hold costs, manoeuvre by manoeuvre (DCI-354).

The trace's fault step holds the actuators on the last valid command for
``HANDOVER_GAP_MS`` and turns that into road covered (3.0 m at 90 km/h). This
module asks what that road is worth: it depends on what the car was doing
when the hold began. A held command keeps the steering angle, and so the
path's curvature, and keeps the longitudinal request. The error is whatever
the road or the traffic changes meanwhile.

Three formulas, each derived in ``spec_hold_cost.md``:

* a steering command held while the wanted sideways acceleration changes at a
  rate ``j`` (the lateral jerk) leaves the car ``j t^3 / 6`` off its line;
* entering a clothoid of parameter ``A`` at speed ``v`` is that case with
  ``j = v^3 / A^2``;
* a cruise request held while the car ahead starts to brake costs ``v t`` of
  the gap, whatever the braking, if the car then brakes as hard as the lead.

The sideways error grows with the cube of the hold and the lost gap with the
hold itself, which is the whole result.

Everything here is an estimate except the arithmetic. The speed, the 120 ms
hold and the 200 ms budget are the trace's own illustrative figures; the
clothoid parameter, the lane change and the following gap are this module's.
NVIDIA publishes no hold, no handover time and no arbitration. The hold is
ideal: real steering drifts and real brakes may ramp to a safe state.

Same purity rule as the engine (AST-checked in ``tests/test_hold_cost.py``):
no FastAPI, no IO, no timers, no randomness. The trace is not touched.
"""

from __future__ import annotations

from math import pi

from .engine import (
    CRUISE_KPH,
    HANDOVER_BUDGET_MS,
    HANDOVER_GAP_MS,
    SELFTEST_MS,
    gap_millimetres,
)
from .leveling import L
from .models import HoldCostResponse, HoldCostRow, SourceLink, Stat
from .wrongoutput import LANE_MARGIN_MM, LANE_WIDTH_MM

#: Estimate: the clothoid (transition curve) parameter of a motorway bend, in
#: metres. At 25 m/s it asks for 0.25 m/s3 of lateral jerk. No design standard
#: was read for it.
CLOTHOID_A_M = 250
#: Estimate: a lane change takes this long. Brisk on purpose, so the row errs
#: high: the two studies cited below measured means of 4.3 s and 7.6 s.
LANE_CHANGE_S = 4
#: Estimate: the following gap, in seconds. The common two-second rule; no
#: source was read for it.
HEADWAY_S = 2

_HUANG = SourceLink(
    label=(
        "Huang, Zhang and Peng, 2018 (arXiv 1808.00869): mean lane change on "
        "a highway 4.3 s"
    ),
    url="https://arxiv.org/abs/1808.00869",
)
_LI = SourceLink(
    label=(
        "Li, Yang, Pan and Ma, 2022 (arXiv 2108.06640): passenger cars on "
        "German motorways, mean lane change to the left 7.568 s, shortest 3.56 s"
    ),
    url="https://arxiv.org/abs/2108.06640",
)


def speed_mps(speed_kph: int) -> float:
    """Kilometres an hour as metres a second."""
    return speed_kph / 3.6


def lateral_offset_jerk_mm(jerk_mps3: float, hold_ms: int) -> float:
    """Sideways error after a steering command is held for ``hold_ms`` while
    the wanted sideways acceleration changes at ``jerk_mps3``: j t^3 / 6."""
    t = hold_ms / 1000
    return jerk_mps3 * t**3 / 6 * 1000


def clothoid_jerk(speed_mps_: float, clothoid_a_m: float) -> float:
    """The lateral jerk a clothoid asks for at a constant speed: v^3 / A^2."""
    return speed_mps_**3 / clothoid_a_m**2


def lateral_offset_clothoid_mm(
    speed_mps_: float, hold_ms: int, clothoid_a_m: float
) -> float:
    """Off the line after holding straight into a clothoid: v^3 t^3 / (6 A^2)."""
    return lateral_offset_jerk_mm(clothoid_jerk(speed_mps_, clothoid_a_m), hold_ms)


def lane_change_peak_jerk(width_m: float, duration_s: float) -> float:
    """Largest lateral jerk of a lane change whose sideways acceleration is one
    sine wave: (2 pi)^2 W / T^3. It occurs at the start, the middle and the end."""
    return (2 * pi) ** 2 * width_m / duration_s**3


def headway_lost_mm(speed_mps_: float, hold_ms: int) -> int:
    """Gap lost to a car ahead that starts braking as the hold begins, if the
    car then brakes as hard as the lead does: v t. Metres a second times
    milliseconds is millimetres."""
    return round(speed_mps_ * hold_ms)


def _mm(value: float) -> float:
    return round(value, 3)


def hold_cost_table(
    speed_kph: int = CRUISE_KPH,
    hold_ms: int = HANDOVER_GAP_MS,
    budget_ms: int = HANDOVER_BUDGET_MS,
) -> list[HoldCostRow]:
    """The four manoeuvres, at the hold and at the budget."""
    v = speed_mps(speed_kph)
    lane_width_m = LANE_WIDTH_MM / 1000
    j_curve = clothoid_jerk(v, CLOTHOID_A_M)
    j_change = lane_change_peak_jerk(lane_width_m, LANE_CHANGE_S)
    gap_mm = round(v * HEADWAY_S * 1000)

    def lateral(jerk: float) -> dict:
        error = lateral_offset_jerk_mm(jerk, hold_ms)
        at_budget = lateral_offset_jerk_mm(jerk, budget_ms)
        return dict(
            error_kind="lateral",
            error_mm=_mm(error),
            at_budget_mm=_mm(at_budget),
            of_mm=LANE_MARGIN_MM,
            share=round(error / LANE_MARGIN_MM, 6),
            share_at_budget=round(at_budget / LANE_MARGIN_MM, 6),
        )

    lost = headway_lost_mm(v, hold_ms)
    lost_at_budget = headway_lost_mm(v, budget_ms)
    return [
        HoldCostRow(
            id="straight",
            manoeuvre="Cruising on a straight road",
            frozen="Straight-ahead steering, on a road that stays straight.",
            assumption="This is the trace's own case. Nothing changes during the hold.",
            **lateral(0.0),
        ),
        HoldCostRow(
            id="curve-entry",
            manoeuvre="Entering a motorway bend",
            frozen=(
                "Straight-ahead steering, while the road starts to curve "
                f"(lateral jerk {j_curve:.2f} m/s³)."
            ),
            assumption=(
                f"Estimate: a transition curve (clothoid) of parameter "
                f"{CLOTHOID_A_M} m, held from its first metre. No design "
                "standard was read for it."
            ),
            **lateral(j_curve),
        ),
        HoldCostRow(
            id="lane-change",
            manoeuvre="In the middle of a lane change",
            frozen=(
                "The steering angle of that instant, while the plan's "
                f"sideways acceleration changes fastest ({j_change:.2f} m/s³)."
            ),
            assumption=(
                f"Estimates: {lane_width_m:g} m sideways in {LANE_CHANGE_S} s, "
                "with the sideways acceleration one sine wave. Measured lane "
                "changes average 4.3 s to 7.6 s in the two studies cited, so "
                "this row errs high."
            ),
            **lateral(j_change),
        ),
        HoldCostRow(
            id="lead-brakes",
            manoeuvre="The car ahead starts to brake",
            frozen="The cruise request, while the car ahead slows.",
            assumption=(
                f"Estimates: a {HEADWAY_S} s following gap, {gap_mm / 1000:g} m "
                f"at {speed_kph} km/h, and a car that then brakes as hard as "
                "the one ahead. If it cannot, the loss is larger."
            ),
            error_kind="headway",
            error_mm=lost,
            at_budget_mm=lost_at_budget,
            of_mm=gap_mm,
            share=round(lost / gap_mm, 6),
            share_at_budget=round(lost_at_budget / gap_mm, 6),
        ),
    ]


SUMMARY = L(
    novice=(
        "For about an eighth of a second after the fault, nobody is "
        "steering or braking: the car keeps doing the last thing it was "
        "told. On a straight road that changes nothing. In a bend or a lane "
        "change the car ends up less than a millimetre from where it should "
        "be, far too little to matter. The real cost shows up behind "
        "another car. If that car starts braking at that moment, this car "
        "reacts an eighth of a second late and ends up 3 metres closer to "
        "it. So the pause is paid for in following distance, not in "
        "staying in the lane. Every figure here is an estimate."
    ),
    plain=(
        "While the last command is held, the steering and the speed request "
        "stay where they were for 120 ms. On a straight road that costs "
        "nothing. Entering a bend or half way through a lane change it puts "
        "the car under a millimetre off its line. Behind a car that starts "
        "to brake it costs 3.0 m of the gap, which is 0.12 s of a 2 s "
        "following time. The hold is paid for in the gap ahead, not in lane "
        "position. All of it is estimated."
    ),
    standard=(
        "A held command keeps the steering angle and the cruise request for "
        "the 120 ms hold. On a straight road the hold costs nothing "
        "sideways. Entering a motorway bend it costs 0.07 mm, and in the "
        "middle of a lane change 0.62 mm, because sideways error grows with "
        "the cube of the hold. Behind a car that starts braking it costs "
        "0.12 s of headway, 3.0 m of a 50 m gap, because that loss grows "
        "with the hold itself. The price of the hold is paid in headway, "
        "not in lane position. The road, the lane change and the gap are "
        "estimates, and the hold is ideal."
    ),
    technical=(
        "Ideal hold of curvature and longitudinal request for 120 ms at "
        "25 m/s. Lateral error is j t^3 / 6 with j the lateral jerk the "
        "plan wanted: 0 on a straight, 0.07 mm entering a clothoid of "
        "A = 250 m (j = v^3 / A^2), 0.62 mm at the jerk peak of a 3.5 m, "
        "4 s sine lane change. Longitudinal loss behind a lead that brakes "
        "at the fault is v t = 3.0 m, 0.12 s of time headway, for any "
        "equal deceleration. Cubic against linear: the hold is paid in "
        "headway. All inputs but the arithmetic are estimates."
    ),
    expert=(
        "Ideal 120 ms hold at 25 m/s: lateral j t^3 / 6 (0, 0.07, 0.62 mm); "
        "longitudinal v t (3.0 m, 0.12 s headway) behind a braking lead. "
        "Paid in headway, not lane position. Estimates."
    ),
)

NOTE = L(
    novice=(
        "These are not NVIDIA's numbers. NVIDIA does not say how long the "
        "pause is or how the second computer takes over. The bend, the lane "
        "change and the 2-second gap are this model's guesses, and it "
        "assumes the car holds perfectly still on its last instruction, "
        "which real steering and brakes do not quite do."
    ),
    standard=(
        "None of this is NVIDIA's. NVIDIA publishes no hold, no handover "
        "time and no arbitration; the 120 ms and the 200 ms budget are the "
        "trace's illustrative figures. The bend, the lane change and the "
        "2 s gap are estimates. The hold is ideal: real steering drifts, "
        "and brakes may ramp to a safe state. The braking row assumes the "
        "car can then match the lead's deceleration."
    ),
    expert=(
        "Not NVIDIA's: no hold, handover time or arbitration is published. "
        "Inputs are estimates; the hold is ideal; equal deceleration assumed."
    ),
)


def cold_standby_contrast(speed_kph: int = CRUISE_KPH) -> Stat:
    """The trace's cold-standby counterfactual as road, for scale. The
    small-hold formulas above do not apply to a hold this long."""
    metres = gap_millimetres(speed_kph, SELFTEST_MS) // 1000
    return Stat(
        label=f"Cold standby, {SELFTEST_MS // 1000} s with nobody acting",
        value=f"{metres} m of road",
    )


def hold_cost_response() -> HoldCostResponse:
    v = speed_mps(CRUISE_KPH)
    return HoldCostResponse(
        speed_kph=CRUISE_KPH,
        speed_mps=v,
        hold_ms=HANDOVER_GAP_MS,
        budget_ms=HANDOVER_BUDGET_MS,
        headway_s=HEADWAY_S,
        headway_gap_mm=round(v * HEADWAY_S * 1000),
        lane_margin_mm=LANE_MARGIN_MM,
        rows=hold_cost_table(),
        summary=SUMMARY,
        note=NOTE,
        contrast=cold_standby_contrast(),
        sources=[_HUANG, _LI],
    )
