"""Three owners of the same desktop, as data.

Each config line resolves against ``catalog.py`` and each use case names the
build it runs, whose budget the tests check against ``engine.builds()``.
Every watt figure is the engine's; the estimates among them are the
engine's estimates.
"""

from __future__ import annotations

from .engine import GPU_REQUIRED_SYSTEM_W, PSU_RATED_W, builds, simulate
from .leveling import L
from .models import Stat, UseCase, UseCaseItem

#: The engine build each use case runs.
BUILD_OF: dict[str, str] = {
    "an-evening-of-play": "265f-5060ti",
    "the-stress-test": "265f-5060ti",
    "a-bigger-card-later": "265f-5080",
}

_B = {b.id: b for b in builds()}
_GAME = next(s for s in simulate() if s.phase == "game-load")
_BOTH = next(s for s in simulate() if s.phase == "both-limits")
_BIG = _B["265f-5080"]

USE_CASES: list[UseCase] = [
    UseCase(
        id="an-evening-of-play",
        title="An evening of play on the listed build",
        summary="Someone buys the RTX 5060 Ti build and plays games on it for a few hours a night.",
        narrative=[
            L(
                novice=(
                    "This buyer read on NVIDIA's website that the graphics "
                    "card needs a 600 watt power supply, and then saw that "
                    "the computer comes with 500. In a game the card works "
                    "flat out and the processor does not. The whole "
                    f"computer then takes about {_GAME.dc_load_watts} watts "
                    "from its supply, by our estimate, which is about two "
                    "thirds of what the supply can give."
                ),
                standard=(
                    "The buyer has seen NVIDIA's 600 W figure and Dell's "
                    "500 W supply. In a game the card sits at its 180 W "
                    "limit and the processor at an estimated 90 W, so the "
                    f"supply delivers about {_GAME.dc_load_watts} W, "
                    f"{_GAME.load_percent:.0f}% of its rating."
                ),
                expert=f"Gaming load ~{_GAME.dc_load_watts} W of 500 ({_GAME.load_percent:.0f}%).",
            ),
            L(
                novice=(
                    "The supply wastes a little of what it takes from the "
                    "wall as heat. At this load it takes about "
                    f"{_GAME.wall_watts:.0f} watts from the socket and "
                    f"about {_GAME.supply_heat_watts:.0f} of those become "
                    "heat inside the supply. That is close to the load "
                    "where a supply of this grade wastes the least."
                ),
                standard=(
                    f"At that load the Platinum minimum is "
                    f"{_GAME.efficiency_percent:.1f}%, so the wall supplies "
                    f"about {_GAME.wall_watts:.0f} W and the supply sheds "
                    f"about {_GAME.supply_heat_watts:.0f} W. A supply is "
                    "most efficient near half load, and this build games "
                    "not far above it."
                ),
                expert=(
                    f"Wall ~{_GAME.wall_watts:.0f} W, supply heat "
                    f"~{_GAME.supply_heat_watts:.0f} W at the Platinum minimum."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="graphics", option_id="rtx-5060-ti", qty=1,
                        rationale="The card on the build whose supply Dell lists."),
            UseCaseItem(category_id="processor", option_id="core-ultra-7-265f", qty=1,
                        rationale="The processor that build ships with."),
            UseCaseItem(category_id="power-supply", option_id="psu-500-platinum", qty=1,
                        rationale=f"Covers the gaming load with {_GAME.headroom_watts} W to spare (estimate)."),
            UseCaseItem(category_id="cooling", option_id="air-cooler", qty=1,
                        rationale="What the listed build has."),
        ],
        outcomes=[
            Stat(label="Load while gaming", value=f"{_GAME.dc_load_watts} W, {_GAME.load_percent:.0f}% of the supply (estimate)"),
            Stat(label="Headroom", value=f"{_GAME.headroom_watts} W (estimate)"),
            Stat(label="From the wall", value=f"About {_GAME.wall_watts:.0f} W (estimate, at the Platinum minimum)"),
        ],
    ),
    UseCase(
        id="the-stress-test",
        title="A stress test on both parts at once",
        summary="An owner runs a processor benchmark and a graphics benchmark together to see whether the supply holds.",
        narrative=[
            L(
                novice=(
                    "Some owners like to test a new computer by making "
                    "every part work as hard as it can at the same time. "
                    "That is the most the computer will ever ask of its "
                    f"power supply. Our sum comes to {_BOTH.dc_load_watts} "
                    f"watts, which leaves {_BOTH.headroom_watts} of the "
                    "500 unspent."
                ),
                standard=(
                    "Both benchmarks together put the processor at its "
                    "182 W limit and the card at 180 W. The budget is "
                    f"{_BOTH.cpu_rail_watts} + {_BOTH.gpu_watts} + "
                    f"{_BOTH.rest_watts} = {_BOTH.dc_load_watts} W, "
                    f"{_BOTH.load_percent:.0f}% of the rating, with "
                    f"{_BOTH.headroom_watts} W of headroom."
                ),
                expert=(
                    f"Both limits: {_BOTH.dc_load_watts} W "
                    f"({_BOTH.load_percent:.0f}%), {_BOTH.headroom_watts} W spare."
                ),
            ),
            L(
                novice=(
                    "Two of the numbers in that sum are our estimates: how "
                    "much the small converters on the main board waste, and "
                    "how much the fans, memory, drive and lights use. If "
                    "both were worse than we think, the unspent part would "
                    "shrink to about 46 watts, and it would still not run "
                    "out. This sum is about steady power. Very short surges "
                    "from the graphics card are a separate question, on the "
                    "supply page."
                ),
                standard=(
                    "The headroom rests on two estimates. With regulators "
                    "at 85% and 60 W for the rest it falls to 46 W; with "
                    "95% and 30 W it rises to 98 W. It stays positive "
                    "across that range. The budget counts steady watts and "
                    "says nothing about millisecond spikes, which the "
                    "supply page takes up."
                ),
                expert="Headroom 46 to 98 W across VRM 85 to 95% and rest 30 to 60 W. Steady state only.",
            ),
        ],
        config=[
            UseCaseItem(category_id="graphics", option_id="rtx-5060-ti", qty=1,
                        rationale="Held at its 180 W total graphics power by the graphics benchmark."),
            UseCaseItem(category_id="processor", option_id="core-ultra-7-265f", qty=1,
                        rationale="Held at its 182 W maximum turbo power by the processor benchmark."),
            UseCaseItem(category_id="power-supply", option_id="psu-500-platinum", qty=1,
                        rationale=f"Carries {_BOTH.dc_load_watts} W with {_BOTH.headroom_watts} W to spare (estimate)."),
        ],
        outcomes=[
            Stat(label="Load at both limits", value=f"{_BOTH.dc_load_watts} W, {_BOTH.load_percent:.0f}% of the supply (estimate)"),
            Stat(label="Headroom", value=f"{_BOTH.headroom_watts} W (estimate); 46 to 98 W across the estimates' range"),
            Stat(label="What NVIDIA's figure would add", value=f"{GPU_REQUIRED_SYSTEM_W - _BOTH.dc_load_watts} W beyond this load"),
        ],
    ),
    UseCase(
        id="a-bigger-card-later",
        title="A bigger card later",
        summary="An owner of the 500 W build thinks about fitting an RTX 5080 in a year or two.",
        narrative=[
            L(
                novice=(
                    "The owner wonders whether a much stronger graphics "
                    "card could go into the same computer later. The "
                    "stronger card can use 360 watts, twice what the "
                    "present one uses. Do the same sum again and it comes "
                    f"to {_BIG.dc_load_watts} watts, which is "
                    f"{-_BIG.headroom_on_supply_watts} more than the 500 "
                    "watt supply can give. The card would need a bigger "
                    "supply as well."
                ),
                standard=(
                    "The RTX 5080's total graphics power is 360 W. With "
                    "the same processor the budget is "
                    f"{_BIG.cpu_rail_watts} + {_BIG.card_watts} + "
                    f"{_BIG.rest_watts} = {_BIG.dc_load_watts} W, "
                    f"{-_BIG.headroom_on_supply_watts} W over the "
                    f"{PSU_RATED_W} W supply. A card swap alone does not "
                    "work; the supply has to change with it."
                ),
                expert=(
                    f"RTX 5080 on this build: {_BIG.dc_load_watts} W, "
                    f"{-_BIG.headroom_on_supply_watts} W over 500."
                ),
            ),
            L(
                novice=(
                    "Dell sells this computer with that stronger card too, "
                    "so a bigger supply for it must exist. But Dell's page "
                    "does not say how big it is, and nothing we read says "
                    "whether it can be fitted to a computer that was "
                    "bought with the 500 watt one. This is a thing to ask "
                    "Dell before buying the card."
                ),
                standard=(
                    "Dell lists three RTX 5080 builds of this desktop, so "
                    "a larger supply exists for the chassis, but the page "
                    "shows no supply for them and nothing read says "
                    "whether the 500 W unit's form factor allows a swap. "
                    "The twin counts those builds and does not model them."
                ),
                expert="Dell sells 5080 builds; their supply and the form factor are unpublished.",
            ),
        ],
        config=[
            UseCaseItem(category_id="graphics", option_id="rtx-5080", qty=1,
                        rationale="The card being considered: 360 W, where the present one is 180 W."),
            UseCaseItem(category_id="processor", option_id="core-ultra-7-265f", qty=1,
                        rationale="Unchanged."),
        ],
        outcomes=[
            Stat(label="Budget with the RTX 5080", value=f"{_BIG.dc_load_watts} W (estimate)"),
            Stat(label="Against the 500 W supply", value=f"{-_BIG.headroom_on_supply_watts} W over"),
            Stat(label="Supply Dell fits with that card", value="Not shown on Dell's page"),
        ],
    ),
]
