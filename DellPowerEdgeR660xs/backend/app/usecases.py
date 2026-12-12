"""Three sites an R660xs is bought for, as data.

Each is a representative scenario, not a Dell customer. Every outcome is
read from the engine for the build the use case names
(``tests/test_catalog.py`` re-derives them), so a use case cannot promise a
margin the tables do not give.
"""

from __future__ import annotations

from .engine import build_model, to_rules
from .leveling import L
from .models import BuildRequest, Stat, UseCase, UseCaseItem
from .rules import build_ceiling_c, extended_rating_worth_c

#: use case id -> the build, as the page's option values.
BUILDS: dict[str, dict[str, str]] = {
    "sea-level-a3": {},
    "denver": {"altitudeM": "1600"},
    "the-high-site": {"config": "none", "tdp": "125", "altitudeM": "3000"},
}


def request(case_id: str) -> BuildRequest:
    return BuildRequest.model_validate({**BuildRequest().model_dump(by_alias=True), **BUILDS[case_id]})


def _wire(case_id: str) -> dict[str, str]:
    return {k: str(v) for k, v in request(case_id).model_dump(by_alias=True).items()}


def _outcomes(case_id: str) -> list[Stat]:
    b = to_rules(request(case_id))
    m = build_model(b)
    hotter = build_ceiling_c(b.config, 165, b.altitude_m) if b.tdp < 165 else None
    out = [
        Stat(label="Rated to", value=m.classes_allowed[-1]),
        Stat(label="Ceiling at the site", value=f"{m.ceiling_c:.2f} °C"),
        Stat(label="What the extended rating buys over A2",
             value=f"{extended_rating_worth_c(b.config, b.tdp, b.altitude_m):.2f} °C"),
    ]
    if hotter is not None:
        out.append(Stat(label="The same chassis at 165 W", value=f"{hotter[0]:.2f} °C"))
    return out


def _item(cat: str, opt: str, why: str) -> UseCaseItem:
    return UseCaseItem(category_id=cat, option_id=opt, qty=1, rationale=why)


USE_CASES: list[UseCase] = [
    UseCase(
        id="sea-level-a3",
        title="A3 at sea level",
        summary="8 x 2.5-inch SAS3 at 150 W: the A3 rating buys 5 °C over a 165 W build.",
        narrative=[
            L(
                novice=(
                    "A buyer near the coast picks 150 watt processors instead of 165 watt ones. That keeps "
                    "the server inside Dell's A3 list, so it may run in a room up to 40 °C instead of 35."
                ),
                standard=(
                    "At sea level the 150 W build is rated to A3 (40 °C) and the 165 W build to A2 "
                    "(35 °C): the smaller processor buys 5 °C."
                ),
                expert="0 m: 150 W → A3 40 °C; 165 W → A2 35 °C.",
            ),
            L(
                novice="The trade is worth making here. Carry the same server up a mountain and it shrinks.",
                standard="The trade is a sea-level number; the climb shows what is left of it higher up.",
                expert="Worth is altitude-dependent.",
            ),
        ],
        config=[
            _item("storage", "config-8x25-sas3", "A backplane build: A3 up to 150 W, no A4."),
            _item("processor", "tdp-150", "The highest TDP the A3 list allows with a backplane."),
        ],
        outcomes=_outcomes("sea-level-a3"),
        build=_wire("sea-level-a3"),
    ),
    UseCase(
        id="denver",
        title="The same build in Denver",
        summary="At 1,600 m the 150 W choice buys 3.33 °C, two thirds of what it bought at sea level.",
        narrative=[
            L(
                novice=(
                    "The same server ships to an office 1,600 metres up. Dell lowers every class's limit "
                    "there, and the warm classes faster, so the 150 watt choice now buys a third less."
                ),
                standard=(
                    "At 1,600 m A2 is 32.67 °C and A3 36.00 °C: the A3 rating is worth 3.33 °C, against 5 "
                    "at sea level."
                ),
                expert="1,600 m: A2 32.67, A3 36.00; worth 3.33 °C.",
            ),
            L(
                novice="Still worth something, but less than the price list implies.",
                standard="Whether that is worth the slower processor is a site question, not a catalogue one.",
                expert="Site-dependent trade.",
            ),
        ],
        config=[_item("processor", "tdp-150", "Chosen to keep A3.")],
        outcomes=_outcomes("denver"),
        build=_wire("denver"),
    ),
    UseCase(
        id="the-high-site",
        title="A high site, rated to A4",
        summary="No backplane at 125 W is rated to A4, and at 3,000 m that buys 0.20 °C.",
        narrative=[
            L(
                novice=(
                    "At a mountain site a buyer gives up local drives and picks 125 watt processors to "
                    "earn class A4, the 45 °C class. At 3,000 metres the A4 limit is only a fifth of a degree "
                    "above the ordinary one."
                ),
                standard=(
                    "No backplane, 125 W: rated to A4. At 3,000 m A2 and A3 are both 28.00 °C and A4 is "
                    "28.20 °C; at 3,042.9 m A4 meets A2 too."
                ),
                expert="3,000 m: 28.00/28.00/28.20; A4 worth 0.20 °C.",
            ),
            L(
                novice="Above about 3,043 metres even that is gone.",
                standard="At 3,048 m the build keeps A2's line, 27.84 °C, like any A2 build.",
                expert="3,048 m: A2 line 27.84 °C.",
            ),
        ],
        config=[
            _item("storage", "config-none", "The only configuration with A4."),
            _item("processor", "tdp-125", "Inside A4's 135 W limit."),
        ],
        outcomes=_outcomes("the-high-site"),
        build=_wire("the-high-site"),
    ),
]
