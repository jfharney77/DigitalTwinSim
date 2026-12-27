"""Three builds, each with the ceiling it actually meets. Build sheets use the
catalog's ids; ``BUILDS`` lets the tests run each through the engine."""

from __future__ import annotations

from .engine import CPUS, GPUS, REST_W, build_row, rail_cap_w
from .leveling import L
from .models import Stat, UseCase, UseCaseItem

#: use case id -> (cpu, cooler, gpu)
BUILDS: dict[str, tuple[str, str, str]] = {
    "k-series-in-a-small-box": ("ultra9-285k", "125", "rtx-pro-4000-sff"),
    "cad-seat": ("ultra7-265", "65", "rtx-pro-2000"),
    "office-2d": ("ultra5-235", "65", "rtx-a400"),
}


def _config(case: str, why: tuple[str, str, str]) -> list[UseCaseItem]:
    cpu, cooler, gpu = BUILDS[case]
    return [
        UseCaseItem(category_id="processor", option_id=cpu, qty=1, rationale=why[0]),
        UseCaseItem(category_id="cooler", option_id=cooler, qty=1, rationale=why[1]),
        UseCaseItem(category_id="graphics", option_id=gpu, qty=1, rationale=why[2]),
        UseCaseItem(category_id="power-supply", option_id="psu-360", qty=1,
                    rationale="The one supply the US configurator listed."),
    ]


def _outcomes(case: str) -> list[Stat]:
    row = build_row(*BUILDS[case])
    return [
        Stat(label="Card, against the slot's 75 W", value=f"{row.gpu_watts} W"),
        Stat(label="Processor watts after hours", value=f"{row.sustained_cpu_watts} W"),
        Stat(label="Peak with nothing capped", value=f"{row.peak_dc_watts} of 360 W"),
    ]


_K = build_row(*BUILDS["k-series-in-a-small-box"])

USE_CASES: list[UseCase] = [
    UseCase(
        id="k-series-in-a-small-box",
        title="I need the 285K and a 70 W card in a small box",
        summary=L(
            standard="The top processor and the top card the chassis takes, and both open questions.",
            novice="The most powerful parts this small box can be ordered with, and what is still unknown.",
        ),
        narrative=[
            L(
                standard=(
                    f"The card is easy: {GPUS['rtx-pro-4000-sff'].board_w} W from the slot. The processor is "
                    f"not. Uncapped, the build asks {_K.peak_dc_watts} W of a 360 W supply (using a "
                    f"{REST_W} W estimate for the rest), and one 18 A rail would hold the processor to "
                    f"{rail_cap_w('one-rail'):g} W before the total mattered."
                ),
                novice=(
                    f"The graphics card is no trouble. The processor is: if it took everything it can, the "
                    f"machine would ask for {_K.peak_dc_watts} watts from a 360 watt supply. Something has "
                    "to hold it back, and Dell has not said what."
                ),
            ),
            L(
                standard=(
                    f"Order the {CPUS['ultra9-285k'].base_w} W cooler with it. For long jobs that is the "
                    "figure that counts. If a job needs the 285K's full 250 W for hours, this is the wrong "
                    "box; the Tower T2 is the one Dell states that for."
                ),
                novice=(
                    "Choose the bigger cooler. If your work needs the processor flat out all day, choose "
                    "Dell's larger tower instead, which Dell says can do it."
                ),
            ),
        ],
        config=_config("k-series-in-a-small-box", (
            "Intel's top desktop part.",
            "Sets 125 W after hours.",
            "24 GB, 70 W, half-height.",
        )),
        outcomes=_outcomes("k-series-in-a-small-box"),
    ),
    UseCase(
        id="cad-seat",
        title="A CAD seat on the 65 W cooler",
        summary=L(
            standard="A 65 W processor on a 65 W cooler and a 70 W card: no ceiling is in the way for long.",
            novice="A design workstation where none of the three limits causes much trouble.",
        ),
        narrative=[
            L(
                standard="The processor and cooler match, so hours of work run at the processor's base power.",
                novice="The processor and its cooler are the same size, so long jobs run as expected.",
            ),
            L(
                standard="A short burst to 182 W sits under one rail's cap, and the peak sum is inside 360 W.",
                novice="Even the short sprint at the start of a job stays within what the supply can give.",
            ),
        ],
        config=_config("cad-seat", (
            "20 cores at 65 W.", "Matches the processor's label.", "16 GB, 70 W.",
        )),
        outcomes=_outcomes("cad-seat"),
    ),
    UseCase(
        id="office-2d",
        title="A quiet 2D seat",
        summary=L(
            standard="The smallest parts: every ceiling is far away.",
            novice="A modest machine for everyday drawing and office work.",
        ),
        narrative=[
            L(
                standard="A 50 W card and a 65 W processor leave the slot, the rail and the total all idle.",
                novice="These parts ask for little, so none of the limits matters.",
            ),
            L(
                standard="Here the reason to buy the Slim is its width, not its limits.",
                novice="The reason to choose this computer here is that it takes up little space.",
            ),
        ],
        config=_config("office-2d", (
            "Enough for office work.", "Matches the processor.", "4 GB, 50 W, single slot.",
        )),
        outcomes=_outcomes("office-2d"),
    ),
]
