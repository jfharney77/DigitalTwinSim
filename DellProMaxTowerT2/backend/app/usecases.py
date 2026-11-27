"""Three orders for the same tower, as data: three supplies, three ceilings.

Each config line resolves against ``catalog.py`` (``tests/test_catalog.py``),
and every build here passes the engine's own ``fit()`` (also tested), so no
use case describes a machine the arithmetic rejects. Peak figures are the
engine's sums of published limits plus its illustrative allowance.
"""

from __future__ import annotations

from .engine import fit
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
            "The work is GPU path tracing by day and fine-tuning by night, "
            "and both run the graphics card at full board power for hours "
            "while the processor prepares scenes or batches beside it. This "
            "is the build the trace plays: the 1,500 W supply, a Core Ultra "
            "9 285K and an RTX PRO 6000 Blackwell Workstation Edition.",
            "The sum that sizes it is 250 W + 600 W + 90 W = 940 W, held as "
            "a continuous load because Dell lets the processor hold its "
            "turbo power indefinitely. Only the 1,500 W supply's rating "
            "exceeds it. The buyer's decision was therefore made when the "
            "card was chosen: the card implies the supply.",
            "What the buyer gives up is efficiency when the machine is "
            "idle, where a 1,500 W supply is barely loaded, and a wall "
            "circuit: at the peak the tower takes a little over 1 kW from "
            "the wall, which is most of what a shared 15 A office circuit "
            "should carry continuously.",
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
            "Mechanical CAD (computer-aided design) is mostly "
            "single-threaded modelling with a modest viewport load. The "
            "office orders the 360 W supply, a Core Ultra 9 285 and an RTX "
            "PRO 2000 Blackwell: 182 W + 70 W + 90 W = 342 W, 18 W inside "
            "the rating by the twin's conservative sum.",
            "The 360 W supply is the efficient choice for this work. At an "
            "idle draw near 85 W it runs at about a quarter of its rating, "
            "inside the range where 80 PLUS Platinum certifies 90%, while "
            "the 1,500 W supply would idle far below that range.",
            "The office should know what it has decided. With this supply "
            "the largest card that fits beside this processor is a 70 W "
            "one. A 145 W card would be 57 W over. If a seat is later moved "
            "to simulation or rendering, the supply has to change before "
            "the card can.",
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
            "The studio starts with an RTX PRO 5000 Blackwell (300 W) and "
            "a Core Ultra 9 285K. On the 750 W supply that is 250 W + "
            "300 W + 90 W = 640 W, 110 W inside the rating. It works, and "
            "it is the cheaper order.",
            "The question is the upgrade. Swapping in the 600 W card later "
            "makes the sum 940 W, which is 190 W over the 750 W supply. The "
            "card can be bought later; the ceiling cannot be raised later "
            "without replacing the supply, and Dell does not publish "
            "whether a larger supply and its cables can be fitted to a "
            "tower ordered with a smaller one.",
            "So the honest advice is to decide the largest card the "
            "machine will ever hold and order the supply for that card on "
            "day one. A studio that means to reach the 600 W card should "
            "order the 1,500 W supply now and accept its light-load "
            "efficiency in the meantime.",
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
