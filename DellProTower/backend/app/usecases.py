"""Three orders, each run through the same sum. Build sheets use the catalog's
ids; ``BUILDS`` lets the tests run each through ``budget.py``."""

from __future__ import annotations

from . import budget as b
from .leveling import L
from .models import Stat, UseCase, UseCaseItem

#: use case id -> (cpu, card, supply)
BUILDS: dict[str, tuple[str, str, str]] = {
    "office-seat": ("i5-14500", "integrated", "180"),
    "four-displays": ("ultra5-235", "rtx-a400", "180"),
    "light-graphics-cooler-supply": ("i7-14700", "rx-7400", "360"),
}


def _config(case: str, why: tuple[str, str, str]) -> list[UseCaseItem]:
    cpu, card, supply = BUILDS[case]
    return [
        UseCaseItem(category_id="processor", option_id=cpu, qty=1, rationale=why[0]),
        UseCaseItem(category_id="graphics", option_id=card, qty=1, rationale=why[1]),
        UseCaseItem(category_id="power-supply", option_id=supply, qty=1, rationale=why[2]),
    ]


def _outcomes(case: str) -> list[Stat]:
    cpu, card, supply = BUILDS[case]
    planned = b.planned_dc_w(cpu, card)
    o = b.other(supply)
    return [
        Stat(label="Order at full load", value=f"{planned:g} of {b.SUPPLIES[supply].rated_w} W"),
        Stat(label="From the wall at full load", value=f"{b.wall_w(planned, supply):g} W"),
        Stat(label="Heat left in the supply", value=f"{b.supply_heat_w(planned, supply):g} W"),
        Stat(label=f"Heat on the {b.SUPPLIES[o].name} supply instead",
             value=f"{b.supply_heat_w(planned, o):g} W" if b.fits(cpu, card, o) else "order refused"),
    ]


_OFFICE = b.planned_dc_w(*BUILDS["office-seat"][:2])
_FOUR = b.planned_dc_w(*BUILDS["four-displays"][:2])
_LIGHT = b.planned_dc_w(*BUILDS["light-graphics-cooler-supply"][:2])

USE_CASES: list[UseCase] = [
    UseCase(
        id="office-seat",
        title="An office seat with no graphics card",
        summary=L(
            standard="The default build: the smaller supply carries it with room to spare.",
            novice="An everyday office computer. The small power supply is plenty.",
        ),
        narrative=[
            L(
                standard=(
                    f"With no card the order is {_OFFICE:g} W at full load, a little over half of the 180 W "
                    "supply. The supply is not a limit here."
                ),
                novice=(
                    f"Without a graphics card the parts need {_OFFICE:g} watts at most, and the supply can "
                    "give 180."
                ),
            ),
            L(
                standard=(
                    "What the choice of supply still changes is the heat: the 360 W Platinum unit would "
                    "waste fewer watts on the same work, by this twin's 80 PLUS minimums."
                ),
                novice=(
                    "The bigger supply would still waste a little less power as heat while doing the same "
                    "job."
                ),
            ),
        ],
        config=_config("office-seat", (
            "Dell's default processor for this tower.",
            "Two displays from the rear HDMI and DisplayPort.",
            "100 W is asked of 180 W.",
        )),
        outcomes=_outcomes("office-seat"),
    ),
    UseCase(
        id="four-displays",
        title="Four displays from a 50 W card",
        summary=L(
            standard="An RTX A400 for four Mini DisplayPort outputs, on the 180 W supply.",
            novice="A small graphics card that can run four screens, on the small power supply.",
        ),
        narrative=[
            L(
                standard=(
                    f"The RTX A400 is 50 W (NVIDIA) and takes it through the slot. The order is {_FOUR:g} W, "
                    "inside the 180 W supply's 80 W card allowance."
                ),
                novice=(
                    f"This card needs 50 watts and gets all of it from its slot. The whole order is "
                    f"{_FOUR:g} watts, which the 180 watt supply can give."
                ),
            ),
            L(
                standard=(
                    "Dell's US configurator lists the card with four Mini DisplayPort outputs. Nothing on "
                    "the page says it needs the larger supply."
                ),
                novice=(
                    "Dell lists this card with four screen outputs. Its page does not say whether the card "
                    "needs the bigger supply."
                ),
            ),
        ],
        config=_config("four-displays", (
            "A 65 W Core Ultra part.",
            "Four Mini DisplayPort outputs, 50 W.",
            "150 W is asked of 180 W.",
        )),
        outcomes=_outcomes("four-displays"),
    ),
    UseCase(
        id="light-graphics-cooler-supply",
        title="A card that fits either supply, on the Platinum one",
        summary=L(
            standard="The RX 7400 fits on 180 W; ordering 360 W buys lower supply heat and room for a bigger card.",
            novice="This order would work on the small supply. The big one wastes less and leaves room to grow.",
        ),
        narrative=[
            L(
                standard=(
                    f"The order is {_LIGHT:g} W. On the 180 W Bronze supply that is 86% of the rating; on the "
                    "360 W Platinum supply it is 43%, near where a supply is most efficient."
                ),
                novice=(
                    f"The parts need {_LIGHT:g} watts. The small supply would be working close to its limit. "
                    "The big one would be working at less than half, which is where supplies waste least."
                ),
            ),
            L(
                standard=(
                    "The 360 W supply also leaves 260 W for a card, so a 145 W card could replace this one "
                    "later. Whether Dell's 360 W unit ships with the cable such a card needs is not on the "
                    "pages read."
                ),
                novice=(
                    "The big supply also has room for a much stronger graphics card later. Ask Dell whether "
                    "it comes with the extra power cable such a card needs."
                ),
            ),
        ],
        config=_config("light-graphics-cooler-supply", (
            "Twenty cores at 65 W.",
            "8 GB, 55 W, four DisplayPort outputs.",
            "155 W is asked of 360 W.",
        )),
        outcomes=_outcomes("light-graphics-cooler-supply"),
    ),
]
