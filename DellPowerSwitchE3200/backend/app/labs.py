"""The E3200 twin's graded lab: where do 90 W go (DCI-163).

Pure like the engine. The "scenario" a learner builds is the planner's own
``PoeRequest``; ``twinkit.labs.grade`` does the scoring.
"""

from __future__ import annotations

from twinkit.labs import Criterion, Lab, LabGoal, LabResult, Objective, grade

from .leveling import L
from .poe import EXPLAINS, PortGroup, PoeReport, PoeRequest, report

_EQ = {e.id: e.equation for e in EXPLAINS}


def measure(request: PoeRequest, result: PoeReport) -> dict[str, float]:
    ports = result.plan.ports
    bundles = result.plan.bundles
    # A bundle with no solution on the pessimistic estimate counts as very hot.
    high = [999.0 if b.core_c_high is None else b.core_c_high for b in bundles]
    return {
        "class8Ports": float(sum(p.granted_class == 8 for p in ports)),
        "deviceW": round(result.plan.pd_total_w, 1),
        "cableW": round(result.plan.cable_total_w, 1),
        "sourcedW": round(result.plan.pse_total_w, 1),
        "shortestRunM": min((p.cable_m for p in ports), default=0.0),
        "ambientC": request.ambient_c,
        "ratingC": request.rating_c,
        "hottestCoreC": round(max((b.core_c for b in bundles), default=request.ambient_c), 2),
        "hottestCoreHighC": round(max(high, default=request.ambient_c), 2),
    }


def _criterion(cid, label, metric, op, threshold, unit, explain, why, guards=False) -> Criterion:
    return Criterion(
        id=cid, label=label, metric=metric, op=op, threshold=threshold, unit=unit,
        guards_work=guards, explain_id=explain, equation=_EQ[explain], why=why,
    )


WHERE_90_W_GO = Lab(
    id="where-90-watts-go",
    title="Where do 90 W go?",
    difficulty=2,
    goal=LabGoal(
        statement=L(
            standard=(
                "Power 48 access points at Class 8, each 100 m away, through a 50 C "
                "ceiling, and keep every bundle under 60 C even if the bundle "
                "estimates are pessimistic."
            ),
            novice=(
                "Give 48 wireless access points their full power. Each is 100 metres "
                "of cable away, and the space above the ceiling is at 50 C. No bundle "
                "of cables may pass 60 C, even if our guesses about how bundles cool "
                "are on the gloomy side."
            ),
            expert="48 x Class 8 at 100 m, 50 C ambient, high-band core <= 60 C.",
        ),
        constraints=[
            L(
                standard="The runs stay 100 m: the access points are where they are.",
                novice="Every cable stays 100 metres long, because the access points cannot move.",
                expert="Runs fixed at 100 m.",
            ),
            L(
                standard="The plenum stays at 50 C or warmer, and the cable rating at 60 C or lower.",
                novice="The space stays at least 50 C, and the cable may not be swapped for a hotter-rated one (60 C at most).",
                expert="Ambient >= 50 C; rating <= 60 C.",
            ),
        ],
        delivered_work=L(
            standard="All 48 ports at Class 8, at least 3,420 W arriving at the devices.",
            novice="All 48 access points get full power: at least 3,420 watts must arrive at them.",
            expert="48 x Class 8; >= 3420 W at PDs.",
        ),
    ),
    criteria=[
        _criterion(
            "all-class-8", "Every port at Class 8", "class8Ports", ">=", 48, "ports", "poe-budget",
            L(
                standard="A port drops a class when the supplies run out or its bundle gets too warm.",
                novice="A socket is turned down when there is not enough power, or when its cables would get too warm.",
                expert="Demotion comes from budget or bundle rating.",
            ),
            guards=True,
        ),
        _criterion(
            "delivered", "Power arriving at the devices", "deviceW", ">=", 3420, "W", "port-current",
            L(
                standard="The goal is power at the far end, which is less than what the ports source.",
                novice="What counts is the power that arrives, which is less than what the switch sends.",
                expert="Work is PD watts, not sourced watts.",
            ),
            guards=True,
        ),
        _criterion(
            "full-runs", "Runs stay 100 m", "shortestRunM", ">=", 100, "m", "port-current",
            L(
                standard="Shorter cable loses less, but it would move the access points.",
                novice="A shorter cable wastes less, but the access points would have to move.",
                expert="Run length is a constraint.",
            ),
        ),
        _criterion(
            "warm-plenum", "Plenum at 50 C or warmer", "ambientC", ">=", 50, "C", "bundle-rise",
            L(
                standard="The room is given; cooling it is not the lab.",
                novice="The warm ceiling space is part of the problem and may not be cooled.",
                expert="Ambient fixed.",
            ),
        ),
        _criterion(
            "cable-rating", "Cable rating 60 C or lower", "ratingC", "<=", 60, "C", "copper-temperature",
            L(
                standard="The installed cable is rated 60 C.",
                novice="The cable in the ceiling is only safe up to 60 C.",
                expert="Rating 60 C.",
            ),
        ),
        _criterion(
            "pessimistic-core", "Core under 60 C on the gloomy estimate", "hottestCoreHighC", "<=", 60, "C",
            "bundle-rise",
            L(
                standard=(
                    "The nominal figure can pass while the pessimistic end of the band "
                    "does not. Fewer cables in each bundle lowers both."
                ),
                novice=(
                    "Our middle guess may say the cables are fine while the gloomy "
                    "guess says they are too warm. Fewer cables tied together helps "
                    "with both."
                ),
                expert="High band governs; split the bundle.",
            ),
        ),
    ],
    objective=Objective(
        label="Gloomy-estimate core temperature of the warmest bundle",
        metric="hottestCoreHighC",
        direction="minimize",
        par=57.99,
        worst=60.0,
        unit="C",
        explain_id="bundle-rise",
        equation=_EQ["bundle-rise"],
    ),
    hints=[
        L(
            standard="Look at which limit demoted each port: the budget or the bundle.",
            novice="First find out why sockets were turned down: not enough power, or cables too warm.",
            expert="Read limitedBy.",
        ),
        L(
            standard="48 Class 8 ports need more than the two internal supplies give.",
            novice="The two supplies inside the switch are not enough for all 48 at full power. Look at the external shelf.",
            expert="Needs shelf PSUs.",
        ),
        L(
            standard="The loss per cable barely changes with bundle size; the temperature does. Split the run into more bundles.",
            novice="Each cable wastes about the same amount however they are tied. Tying fewer together lets the heat get out.",
            expert="Split into more bundles.",
        ),
    ],
    start=PoeRequest(
        groups=[PortGroup(count=48, requested_class=8, cable_m=100)],
        ambient_c=50, bundles=1, internal_psus=2, shelf_psus=0,
    ).model_dump(by_alias=True),
)

LABS = [WHERE_90_W_GO]
LABS_BY_ID = {lab.id: lab for lab in LABS}


def _full(**kwargs) -> PoeRequest:
    group = dict(count=48, requested_class=8, cable_m=100)
    group.update(kwargs.pop("group", {}))
    base = dict(ambient_c=50, bundles=4, shelf_psus=1)
    base.update(kwargs)
    return PoeRequest(groups=[PortGroup(**group)], **base)


# Server-side only: never served.
REFERENCE_SOLUTIONS = {"where-90-watts-go": _full()}

GAMING_ATTEMPTS = {
    "where-90-watts-go": {
        "zero ports": PoeRequest(groups=[], ambient_c=50, bundles=4),
        "short runs": _full(group={"cable_m": 30}),
        "cool the room": _full(ambient_c=30),
        "ask for Class 6": _full(group={"requested_class": 6}),
        "half the ports": _full(group={"count": 24}),
        "hotter-rated cable": _full(bundles=1, rating_c=90),
        "two bundles, nominal only": _full(bundles=2),
        "cold reading": _full(reading="cold"),
    }
}


def grade_scenario(lab_id: str, request: PoeRequest) -> LabResult:
    lab = LABS_BY_ID[lab_id]
    return grade(lab, measure(request, report(request)))
