"""What the fans can push against pressure and a filling filter (DCI-309).

The session trace in ``engine.py`` treats every fan as a fixed flow: at full
speed 480 CFM goes in whatever the case pressure is, so the case reaches
(480 / 120)^2 = 16 Pa. A real fan delivers less as the pressure it works
against rises, and the filter in front of it takes a share of that pressure
that grows as dust collects. This module solves the same balance with both:

    fan curve      Q = Q_free s (1 - dP / (P_max s^2))      a straight line
    filter         drop = R Q^2,  R = 10 Pa x loading / Q_free^2
    rear openings  Q = K sqrt(p)                             the engine's K

``solve_case(speed, loading, layout)`` finds the case pressure ``p`` at which
what the fans bring in equals what the fans and the openings let out. An
intake fan works against the case pressure plus its filter; an exhaust fan is
helped by the case pressure and, if it sits behind one of the three filters,
hindered by that filter.

It is a second answer beside the trace, not a replacement: ``/api/airflow``
and every figure the tour, the course and the layout rows quote are unchanged.

Estimates, all of them. Dell publishes no fan curve, static pressure or
filter resistance for this machine. The free flows are the engine's
illustrative full-speed figures; the maximum pressures (20, 25 and 15 Pa),
the 10 Pa clean-filter drop and the loading steps are this module's.
``loading`` 0 is a bank with no filter at all, 1 a clean filter, and 6 and
10 a filter that would drop 60 and 100 Pa at the bank's free flow. A straight
line is a poor model of a fan near stall; the operating points here sit in
the middle of the line, where it holds best.

Pure: no IO, no clock, no randomness.
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit.models import CamelModel

from .engine import (
    AIR_W_PER_CFM_K,
    FANS,
    FULL_SPEED_CFM,
    LAYOUTS,
    PEAK_HEAT_W,
    REAR_FAN_CFM,
    VENT_K,
    exhaust_rise,
    pressure,
)
from .leveling import L

# Pressure each bank makes against a blocked outlet at full speed, in pascals
# (estimates). The top bank's is lowest because the radiator sits in its path.
P_MAX_PA: dict[str, float] = {"fans-front": 20.0, "fans-bottom": 25.0, "fans-top": 15.0}
# The added rear fan of the what-if layout: a 120 mm fan with nothing in its
# path, given the floor fans' figure (estimate).
REAR_FAN_P_MAX_PA = 25.0
REAR_FAN_ID = "fan-rear"

# What a clean filter drops at its bank's free flow (estimate).
CLEAN_FILTER_PA = 10.0
LOADINGS: tuple[int, ...] = (0, 1, 3, 6, 10)
LOADING_NAME: dict[int, str] = {
    0: "No filter fitted",
    1: "Clean filter",
    3: "Dusty",
    6: "Loaded",
    10: "Heavily loaded",
}
SPEEDS: tuple[float, ...] = (1.0, 0.6, 0.3)   # full, the session's peak step, quiet


class Fan(NamedTuple):
    id: str
    direction: str      # "in" or "out"
    q_free: float       # CFM at full speed against no pressure
    p_max: float        # Pa at full speed against a blocked outlet
    filtered: bool


class BankFlow(CamelModel):
    id: str
    direction: str
    cfm: float
    filter_drop_pa: float


class CaseBalance(CamelModel):
    layout: str
    speed_percent: int
    loading: int
    loading_name: str
    pressure_pa: float
    fan_in_cfm: float
    fan_out_cfm: float
    passive_out_cfm: float
    unfiltered_in_cfm: float
    through_cfm: float          # air that crosses the case and carries heat out
    exhaust_rise_k: float       # at the session's peak heat
    banks: list[BankFlow]
    positive: bool


class TodayRow(CamelModel):
    """The trace's own fixed-flow answer at the same fan speed."""

    speed_percent: int
    pressure_pa: float
    intake_cfm: int
    exhaust_rise_k: float


class CurvePoint(CamelModel):
    pressure_pa: float
    cfm: float


class IntakeCurve(CamelModel):
    """All three banks together at full speed: flow against case pressure."""

    loading: int
    loading_name: str
    points: list[CurvePoint]
    operating: CurvePoint


class Assumption(CamelModel):
    label: str
    value: str
    basis: str


class FanCurveResponse(CamelModel):
    title: str
    intro: str
    lesson: str
    heat_w: int
    vent_k: float
    today: list[TodayRow]
    as_built: list[CaseBalance]       # every speed and loading, as Dell builds it
    layouts: list[CaseBalance]        # the three layouts at full speed, every loading
    curves: list[IntakeCurve]
    vent_curve: list[CurvePoint]
    assumptions: list[Assumption]
    caveat: str


def fans_for(layout_id: str) -> list[Fan]:
    layout = next(l for l in LAYOUTS if l.id == layout_id)
    out: list[Fan] = []
    for i, (count, cfm_each, direction) in enumerate(layout.fans):
        if i < len(FANS):
            bank = FANS[i]
            out.append(Fan(bank.id, direction, float(count * cfm_each), P_MAX_PA[bank.id], True))
        else:
            out.append(Fan(REAR_FAN_ID, direction, float(count * cfm_each), REAR_FAN_P_MAX_PA, False))
    return out


def filter_r(fan: Fan, loading: float) -> float:
    """Pa per CFM squared."""
    if not fan.filtered:
        return 0.0
    return CLEAN_FILTER_PA * loading / fan.q_free ** 2


def fan_flow(fan: Fan, speed: float, loading: float, case_pa: float) -> float:
    """The fan's flow at a case pressure, by bisection on

        Q = Q_free s (1 - (back + R Q^2) / (P_max s^2))

    where ``back`` is the case pressure for an intake and minus it for an
    exhaust. Never negative: a stalled fan is taken to pass nothing."""
    if speed <= 0.0:
        return 0.0
    free = fan.q_free * speed
    head = fan.p_max * speed * speed
    back = case_pa if fan.direction == "in" else -case_pa
    r = filter_r(fan, loading)

    def excess(q: float) -> float:
        return free * (1.0 - (back + r * q * q) / head) - q

    if excess(0.0) <= 0.0:
        return 0.0
    lo, hi = 0.0, free * (1.0 + max(0.0, -back) / head)
    for _ in range(80):
        mid = (lo + hi) / 2.0
        if excess(mid) > 0.0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def passive_flow(case_pa: float) -> float:
    """Through the rear openings and every gap: out when positive."""
    magnitude = VENT_K * abs(case_pa) ** 0.5
    return magnitude if case_pa >= 0.0 else -magnitude


def case_pressure(fans: list[Fan], speed: float, loading: float) -> float:
    """The pressure at which fans in equal fans out plus the openings."""
    def net(p: float) -> float:
        total = -passive_flow(p)
        for fan in fans:
            q = fan_flow(fan, speed, loading, p)
            total += q if fan.direction == "in" else -q
        return total

    bound = max(f.p_max for f in fans) + 1.0
    lo, hi = -bound, bound      # net falls as p rises
    for _ in range(80):
        mid = (lo + hi) / 2.0
        if net(mid) > 0.0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def solve_case(speed: float, loading: int, layout_id: str = "as-built") -> CaseBalance:
    fans = fans_for(layout_id)
    p = case_pressure(fans, speed, loading) if speed > 0.0 else 0.0
    flows = [(fan, fan_flow(fan, speed, loading, p)) for fan in fans]
    fan_in = sum(q for fan, q in flows if fan.direction == "in")
    fan_out = sum(q for fan, q in flows if fan.direction == "out")
    passive = passive_flow(p)
    passive_out = max(0.0, passive)
    unfiltered = max(0.0, -passive)
    through = fan_in + unfiltered
    return CaseBalance(
        layout=layout_id,
        speed_percent=round(speed * 100),
        loading=loading,
        loading_name=LOADING_NAME.get(loading, f"Loading {loading}"),
        pressure_pa=round(p, 3) + 0.0,
        fan_in_cfm=round(fan_in, 1),
        fan_out_cfm=round(fan_out, 1),
        passive_out_cfm=round(passive_out, 1),
        unfiltered_in_cfm=round(unfiltered, 1),
        through_cfm=round(through, 1),
        exhaust_rise_k=round(PEAK_HEAT_W / (AIR_W_PER_CFM_K * through), 1) if through > 0 else 0.0,
        banks=[
            BankFlow(
                id=fan.id, direction=fan.direction, cfm=round(q, 1),
                filter_drop_pa=round(filter_r(fan, loading) * q * q, 2),
            )
            for fan, q in flows
        ],
        positive=p > 0.0,
    )


def today_row(speed: float) -> TodayRow:
    """The engine's fixed-flow figures at this speed, for the comparison."""
    cfm = round(FULL_SPEED_CFM * speed)
    return TodayRow(
        speed_percent=round(speed * 100),
        pressure_pa=pressure(cfm),
        intake_cfm=cfm,
        exhaust_rise_k=exhaust_rise(PEAK_HEAT_W, cfm),
    )


def intake_curve(loading: int, steps: int = 12) -> IntakeCurve:
    fans = fans_for("as-built")
    top = max(f.p_max for f in fans)
    points = []
    for i in range(steps + 1):
        p = top * i / steps
        points.append(CurvePoint(
            pressure_pa=round(p, 2),
            cfm=round(sum(fan_flow(f, 1.0, loading, p) for f in fans), 1),
        ))
    at = solve_case(1.0, loading)
    return IntakeCurve(
        loading=loading,
        loading_name=LOADING_NAME[loading],
        points=points,
        operating=CurvePoint(pressure_pa=at.pressure_pa, cfm=at.fan_in_cfm),
    )


def vent_curve(steps: int = 12) -> list[CurvePoint]:
    top = max(P_MAX_PA.values())
    return [
        CurvePoint(pressure_pa=round(top * i / steps, 2), cfm=round(passive_flow(top * i / steps), 1))
        for i in range(steps + 1)
    ]


TITLE = "What the fans can push"

INTRO = L(
    standard=(
        "The session on the airflow page gives each fan a fixed flow: 480 CFM "
        "at full speed, whatever it is pushing against. A real fan moves less "
        "air as the pressure in front of it rises, and its filter uses up part "
        "of that pressure. Give each bank a straight-line fan curve and each "
        "filter a resistance, and full speed with clean filters makes about "
        "5.2 Pa and 274 CFM, not 16 Pa and 480. Every fan figure here is an "
        "estimate: Dell publishes no fan curve for this machine."
    ),
    novice=(
        "A fan does not move the same amount of air no matter what. Hold your "
        "hand close in front of a desk fan and less air gets past: the fan is "
        "pushing against something. Inside this case the fans push against "
        "two things, the air already packed into the case and the dust "
        "filters in front of them. The airflow page ignores that and says the "
        "fans move 480 cubic feet of air a minute at full speed. This page "
        "does the sum again with the pushing-back included, and with clean "
        "filters the answer is about 274. The numbers for the fans are our "
        "guesses, because Dell does not publish them."
    ),
    plain=(
        "On the airflow page each fan moves a set amount of air, 480 CFM in "
        "all at full speed. Real fans move less when they have to push "
        "against pressure, and a filter in front of a fan takes some of the "
        "fan's push for itself. This page works the case out again with both "
        "effects. With clean filters the fans move about 274 CFM and the case "
        "sits about 5.2 Pa above the room. The fan and filter figures are "
        "estimates, since Dell does not give any."
    ),
    technical=(
        "The trace models each bank as a constant-flow source (480 CFM at "
        "100%), which puts the case at (480 / 120)^2 = 16 Pa. Here each bank "
        "has a linear P-Q curve scaled by the affinity laws and a quadratic "
        "filter drop, and the case pressure is solved against the same "
        "orifice constant. Clean filters at full speed: about 5.2 Pa and "
        "274 CFM. Shut-off pressures and filter resistance are estimates."
    ),
    expert=(
        "Linear P-Q per bank (affinity-scaled), R Q^2 per filter, same vent "
        "K. Clean filters, 100%: about 5.2 Pa, 274 CFM, against the trace's "
        "constant-flow 16 Pa and 480. All fan and filter constants estimated."
    ),
)

LESSON = L(
    standard=(
        "The case stays above room pressure at every filter loading, as built "
        "and with a rear fan added, so the lesson of the trace holds. What "
        "the filters cost is air: the pressure the fans spend on a dirty "
        "filter is pressure they cannot spend moving air through the case, so "
        "the exhaust runs hotter well before the case stops being positive."
    ),
    novice=(
        "Two things to take from the table. First, the case always ends up "
        "with slightly more air pressure inside than the room has, even with "
        "very dirty filters, so dust still gets pushed out of the gaps and "
        "not sucked in. Second, dirty filters do cost something, and it is "
        "cooling. The fans use up their strength dragging air through the "
        "dust, less air crosses the case, and the air that comes out of the "
        "back is hotter. You lose cooling long before you lose the "
        "dust-proofing."
    ),
    plain=(
        "The case stays above room pressure however dirty the filters get, "
        "so air still leaks outward and dust stays out. What dirty filters "
        "take away is airflow. The fans spend their push on the filter, less "
        "air goes through the case, and the air leaving the back is hotter. "
        "Cooling suffers long before the pressure does."
    ),
    technical=(
        "Case pressure stays positive at every loading for the as-built and "
        "rear-fan layouts. Filter drop comes out of the fans' available "
        "pressure, so through-flow falls and exhaust rise climbs while the "
        "case is still positive: loading costs cooling before it costs "
        "pressure."
    ),
    expert=(
        "Positive at all loadings (as built, and with the rear fan). Filter "
        "drop trades directly against through-flow: exhaust rise climbs "
        "first, sign of p never changes."
    ),
)

CAVEAT = (
    "Fan free flows are the airflow page's illustrative figures. Shut-off "
    "pressures, filter resistance and loading steps are estimates made for "
    "this page. A straight-line fan curve is least accurate near stall, which "
    "is where a heavily loaded filter pushes a fan."
)


def assumptions() -> list[Assumption]:
    rows = [
        Assumption(
            label=f"{bank.name}: free flow, shut-off pressure",
            value=f"{bank.count * bank.cfm_each} CFM, {P_MAX_PA[bank.id]:.0f} Pa",
            basis="Estimate. Dell publishes neither.",
        )
        for bank in FANS
    ]
    rows += [
        Assumption(
            label="Added rear fan (what-if layout)",
            value=f"{REAR_FAN_CFM} CFM, {REAR_FAN_P_MAX_PA:.0f} Pa",
            basis="Estimate.",
        ),
        Assumption(
            label="Clean filter",
            value=f"{CLEAN_FILTER_PA:.0f} Pa at its bank's free flow",
            basis="Estimate. Loading multiplies it: 3, 6 and 10 times.",
        ),
        Assumption(
            label="Rear openings",
            value=f"Q = {VENT_K:.0f} x sqrt(Pa) CFM",
            basis="The airflow page's illustrative constant.",
        ),
        Assumption(
            label="Heat for the exhaust rise",
            value=f"{PEAK_HEAT_W} W",
            basis="The session's peak step: 120 W processor, 575 W card, 75 W for the rest.",
        ),
    ]
    return rows


def fan_curve_response() -> FanCurveResponse:
    return FanCurveResponse(
        title=TITLE,
        intro=INTRO,
        lesson=LESSON,
        heat_w=PEAK_HEAT_W,
        vent_k=VENT_K,
        today=[today_row(s) for s in SPEEDS],
        as_built=[solve_case(s, n) for s in SPEEDS for n in LOADINGS],
        layouts=[solve_case(1.0, n, layout.id) for layout in LAYOUTS for n in LOADINGS],
        curves=[intake_curve(n) for n in LOADINGS],
        vent_curve=vent_curve(),
        assumptions=assumptions(),
        caveat=CAVEAT,
    )
