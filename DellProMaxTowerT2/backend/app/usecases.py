"""Three orders for the same tower, as data: three supplies, three ceilings.

Each config line resolves against ``catalog.py`` (``tests/test_catalog.py``),
and every build here passes the engine's own ``fit()`` (also tested), so no
use case describes a machine the arithmetic rejects. Peak figures are the
engine's sums of published limits plus its illustrative allowance.
"""

from __future__ import annotations

from .engine import fit
from .leveling import L
from .models import Stat, UseCase, UseCaseItem

#: (supply, processor, card) for each use case, checked against ``fit()``.
BUILDS: dict[str, tuple[str, str, str]] = {
    "render-and-train": ("psu-1500", "ultra9-285k", "rtx-pro-6000"),
    "cad-seat": ("psu-360", "ultra9-285", "rtx-pro-2000"),
    "grow-later": ("psu-750", "ultra9-285k", "rtx-pro-5000"),
}


def _peak(uc_id: str) -> str:
    row = fit(*BUILDS[uc_id])
    return f"{row.peak_dc_watts:,} W of {row.psu_rating_watts:,} W"


def _spare(uc_id: str) -> str:
    return f"{fit(*BUILDS[uc_id]).headroom_watts} W"


USE_CASES: list[UseCase] = [
    UseCase(
        id="render-and-train",
        title="Rendering and model training on the 600 W card",
        summary=(
            "A visual-effects artist and a machine-learning engineer both "
            "need the largest card, for hours at a time."
        ),
        narrative=[
            L(
                standard=(
                    "The work is GPU path tracing by day and fine-tuning by night, "
                    "and both run the graphics card at full board power for hours "
                    "while the processor prepares scenes or batches beside it. This "
                    "is the build the trace plays: the 1,500 W supply, a Core Ultra "
                    "9 285K and an RTX PRO 6000 Blackwell Workstation Edition."
                ),
                novice=(
                    "The work here is making film-quality images on the graphics card "
                    "by day, a method called path tracing, and adjusting AI models by "
                    "night, called fine-tuning. Both keep the graphics card at its "
                    "full power for hours, while the processor beside it prepares the "
                    "scenes or the batches of data. This is the machine the trace "
                    "plays: the 1,500 W power supply, a Core Ultra 9 285K processor "
                    "and an RTX PRO 6000 Blackwell Workstation Edition graphics card."
                ),
                expert=(
                    "GPU path tracing by day, fine-tuning by night: hours at full "
                    "board power with the CPU preparing scenes or batches. The "
                    "trace's build: 1,500 W supply, Core Ultra 9 285K, RTX PRO 6000 "
                    "Blackwell Workstation Edition."
                ),
            ),
            L(
                standard=(
                    "The sum that sizes it is 250 W + 600 W + 90 W = 940 W, held as "
                    "a continuous load because Dell lets the processor hold its "
                    "turbo power indefinitely. Only the 1,500 W supply's rating "
                    "exceeds it. The buyer's decision was therefore made when the "
                    "card was chosen: the card implies the supply."
                ),
                novice=(
                    "The sum that decides the power supply is simple. The processor "
                    "can draw 250 watts, the graphics card 600 watts, and the twin "
                    "allows 90 watts for everything else: 250 + 600 + 90 = 940 watts. "
                    "That counts as a constant load, because Dell lets the processor "
                    "stay at its highest power for as long as it likes. Only the "
                    "1,500 W supply is rated above 940. So the buyer's decision was "
                    "really made at the moment the graphics card was chosen. Choosing "
                    "that card means choosing that supply."
                ),
                expert=(
                    "250 W + 600 W + 90 W = 940 W continuous, since turbo is "
                    "unlimited. Only the 1,500 W rating exceeds it: the card implies "
                    "the supply."
                ),
            ),
            L(
                standard=(
                    "What the buyer gives up is efficiency when the machine is "
                    "idle, where a 1,500 W supply is barely loaded, and a wall "
                    "circuit: at the peak the tower takes a little over 1 kW from "
                    "the wall, which is most of what a shared 15 A office circuit "
                    "should carry continuously."
                ),
                novice=(
                    "The buyer gives up two things. One is efficiency when the "
                    "machine is doing nothing. A 1,500 W supply is then barely "
                    "loaded, and power supplies waste a larger share of their power "
                    "at very light loads. The other is a wall socket. At its peak the "
                    "tower takes a little over 1 kilowatt from the wall. That is most "
                    "of what an ordinary 15-amp office circuit, shared with other "
                    "equipment, should carry for long periods."
                ),
                expert=(
                    "The costs: idle efficiency, with a 1,500 W supply barely loaded, "
                    "and a wall circuit. Peak draw is a little over 1 kW at the wall, "
                    "most of a shared 15 A circuit's continuous allowance."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="power-supply", option_id="psu-1500", qty=1,
                        rationale="The only rating above the 940 W continuous sum."),
            UseCaseItem(category_id="processor", option_id="ultra9-285k", qty=1,
                        rationale="250 W of turbo power for scene preparation and data loading."),
            UseCaseItem(category_id="graphics", option_id="rtx-pro-6000", qty=1,
                        rationale="600 W and 96 GB of card memory: the reason for the build."),
            UseCaseItem(category_id="memory", option_id="ddr5-128", qty=1,
                        rationale="Large scenes and datasets are staged in system memory first."),
            UseCaseItem(category_id="storage", option_id="nvme-gen5", qty=1,
                        rationale="The job starts with a read; make it a fast one."),
        ],
        outcomes=[
            Stat(label="Peak DC load", value=_peak("render-and-train")),
            Stat(label="Headroom at the peak", value=_spare("render-and-train")),
            Stat(label="Watts over budget", value="0 on every step"),
        ],
    ),
    UseCase(
        id="cad-seat",
        title="A CAD seat that will never need the big card",
        summary=(
            "An engineering office orders forty towers for mechanical "
            "design, where single-thread speed matters and graphics load is "
            "light."
        ),
        narrative=[
            L(
                standard=(
                    "Mechanical CAD (computer-aided design) is mostly "
                    "single-threaded modelling with a modest viewport load. The "
                    "office orders the 360 W supply, a Core Ultra 9 285 and an RTX "
                    "PRO 2000 Blackwell: 182 W + 70 W + 90 W = 342 W, 18 W inside "
                    "the rating by the twin's conservative sum."
                ),
                novice=(
                    "CAD, computer-aided design, is software for drawing mechanical "
                    "parts. Most of its work runs on just one core of the processor, "
                    "and it asks little of the graphics card. So the office orders "
                    "the 360 W power supply, a Core Ultra 9 285 processor and an RTX "
                    "PRO 2000 Blackwell graphics card. The sum is 182 watts for the "
                    "processor, 70 for the card and 90 for everything else: 342 "
                    "watts. That is 18 watts inside the supply's limit, by the twin's "
                    "cautious way of adding up."
                ),
                expert=(
                    "Mechanical CAD is mostly single-threaded with a light viewport "
                    "load. 360 W supply, Core Ultra 9 285, RTX PRO 2000 Blackwell: "
                    "182 W + 70 W + 90 W = 342 W, 18 W inside the rating by the "
                    "twin's conservative sum."
                ),
            ),
            L(
                standard=(
                    "The 360 W supply is the efficient choice for this work. At an "
                    "idle draw near 85 W it runs at about a quarter of its rating, "
                    "inside the range where 80 PLUS Platinum certifies 90%, while "
                    "the 1,500 W supply would idle far below that range."
                ),
                novice=(
                    "For this work the 360 W supply is the efficient choice. When the "
                    "machine sits idle it draws about 85 watts, roughly a quarter of "
                    "what the supply can deliver. That is inside the range where its "
                    "80 PLUS Platinum certificate, a standard efficiency rating, "
                    "promises 90% efficiency. The 1,500 W supply, at the same idle "
                    "draw, would be running far below that range."
                ),
                expert=(
                    "The efficient choice: idle near 85 W is about a quarter of "
                    "rating, inside the range where 80 PLUS Platinum certifies 90%. "
                    "The 1,500 W supply would idle far below it."
                ),
            ),
            L(
                standard=(
                    "The office should know what it has decided. With this supply "
                    "the largest card that fits beside this processor is a 70 W "
                    "one. A 145 W card would be 57 W over. If a seat is later moved "
                    "to simulation or rendering, the supply has to change before "
                    "the card can."
                ),
                novice=(
                    "The office should understand what it has decided. With this "
                    "supply and this processor, the largest graphics card that fits "
                    "is a 70-watt one. A 145-watt card would put the total 57 watts "
                    "over the limit. If one of these desks is later given simulation "
                    "or image-rendering work, the power supply has to be changed "
                    "before the graphics card can be."
                ),
                expert=(
                    "The decision made: beside this processor the supply's ceiling is "
                    "a 70 W card; a 145 W card is 57 W over. Moving a seat to "
                    "simulation or rendering means changing the supply first."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="power-supply", option_id="psu-360", qty=40,
                        rationale="Sized to the work; efficient at the load these seats actually run."),
            UseCaseItem(category_id="processor", option_id="ultra9-285", qty=40,
                        rationale="Full core count at a 182 W turbo limit that leaves room for a card."),
            UseCaseItem(category_id="graphics", option_id="rtx-pro-2000", qty=40,
                        rationale="70 W: inside the slot's 75 W and inside the budget."),
            UseCaseItem(category_id="memory", option_id="ddr5-64", qty=40,
                        rationale="Two modules keep memory at its fastest listed speed."),
            UseCaseItem(category_id="software", option_id="windows-11", qty=40,
                        rationale="The CAD vendors certify on Windows."),
        ],
        outcomes=[
            Stat(label="Peak DC load", value=_peak("cad-seat")),
            Stat(label="Headroom at the peak", value=_spare("cad-seat")),
            Stat(label="Largest card this supply fits with this processor", value="70 W class"),
        ],
    ),
    UseCase(
        id="grow-later",
        title="Buying the ceiling first",
        summary=(
            "A small studio cannot afford the top card today and wants to "
            "know what to buy so that it can add one later."
        ),
        narrative=[
            L(
                standard=(
                    "The studio starts with an RTX PRO 5000 Blackwell (300 W) and "
                    "a Core Ultra 9 285K. On the 750 W supply that is 250 W + "
                    "300 W + 90 W = 640 W, 110 W inside the rating. It works, and "
                    "it is the cheaper order."
                ),
                novice=(
                    "The studio starts with an RTX PRO 5000 Blackwell graphics card, "
                    "which draws 300 watts, and a Core Ultra 9 285K processor. With "
                    "the 750 W power supply the sum is 250 watts for the processor, "
                    "300 for the card and 90 for everything else: 640 watts, which is "
                    "110 watts inside the supply's limit. It works, and it costs less "
                    "to order."
                ),
                expert=(
                    "RTX PRO 5000 Blackwell (300 W) with a Core Ultra 9 285K on the "
                    "750 W supply: 250 W + 300 W + 90 W = 640 W, 110 W inside the "
                    "rating. The cheaper order."
                ),
            ),
            L(
                standard=(
                    "The question is the upgrade. Swapping in the 600 W card later "
                    "makes the sum 940 W, which is 190 W over the 750 W supply. The "
                    "card can be bought later; the ceiling cannot be raised later "
                    "without replacing the supply, and Dell does not publish "
                    "whether a larger supply and its cables can be fitted to a "
                    "tower ordered with a smaller one."
                ),
                novice=(
                    "The question is what happens at upgrade time. Putting in the "
                    "600-watt card later raises the sum to 940 watts, which is 190 "
                    "watts more than the 750 W supply can give. The card can be "
                    "bought later. The limit cannot be raised later without replacing "
                    "the power supply. And Dell does not say whether a bigger supply "
                    "and its cables can be fitted into a tower that was ordered with "
                    "a smaller one."
                ),
                expert=(
                    "The upgrade: the 600 W card makes it 940 W, 190 W over the 750 W "
                    "supply. The ceiling moves only with the supply, and Dell does "
                    "not publish whether a larger supply and cables retrofit."
                ),
            ),
            L(
                standard=(
                    "So the honest advice is to decide the largest card the "
                    "machine will ever hold and order the supply for that card on "
                    "day one. A studio that means to reach the 600 W card should "
                    "order the 1,500 W supply now and accept its light-load "
                    "efficiency in the meantime."
                ),
                novice=(
                    "So the honest advice is this. Decide what the biggest graphics "
                    "card is that the machine will ever hold, and order the power "
                    "supply for that card on the first day. A studio that means to "
                    "reach the 600-watt card should order the 1,500 W supply now, and "
                    "accept that it will be less efficient at light loads until then."
                ),
                expert=(
                    "Decide the largest card the machine will ever hold and order its "
                    "supply on day one: 1,500 W now for an eventual 600 W card, "
                    "accepting light-load efficiency meanwhile."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="power-supply", option_id="psu-750", qty=1,
                        rationale="Covers today's 640 W sum; does not cover the 940 W upgrade."),
            UseCaseItem(category_id="processor", option_id="ultra9-285k", qty=1,
                        rationale="The processor will outlast the first card."),
            UseCaseItem(category_id="graphics", option_id="rtx-pro-5000", qty=1,
                        rationale="300 W today."),
            UseCaseItem(category_id="chassis", option_id="tower-fct2250", qty=1,
                        rationale="The Gen5 x16 slot takes either card; the supply is what differs."),
        ],
        outcomes=[
            Stat(label="Peak DC load today", value=_peak("grow-later")),
            Stat(label="Headroom today", value=_spare("grow-later")),
            Stat(label="Same supply with the 600 W card", value="190 W over budget"),
        ],
    ),
]
