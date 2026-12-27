"""Three orders for the same tower, as data: three supplies, three menus.

Each config line resolves against ``catalog.py`` (``tests/test_catalog.py``),
every build is an option Dell lists, and every build's sum fits its supply by
``budget.py``'s arithmetic (also tested). Totals use the twin's allowance for
the rest of the machine, which is an estimate.
"""

from __future__ import annotations

from .budget import MENU, REST_W, SUPPLIES, build_watts
from .leveling import L
from .models import Stat, UseCase, UseCaseItem

_MENU = {o.id: o for o in MENU}

#: (supply, processor, Dell graphics option) for each use case.
BUILDS: dict[str, tuple[str, str, str]] = {
    "two-cards-192gb": ("psu-1500", "xeon-658x", "dual-pro-6000-max-q"),
    "simulation-seat": ("psu-750", "xeon-656", "pro-4500"),
    "entry-seat": ("psu-500", "xeon-634", "a400"),
}


def total(uc_id: str) -> int:
    _, cpu, option = BUILDS[uc_id]
    return build_watts(cpu, _MENU[option].cards)


def _of(uc_id: str) -> str:
    rating = SUPPLIES[BUILDS[uc_id][0]].rating_w
    return f"{total(uc_id):,} W of {rating:,} W ({round(100 * total(uc_id) / rating)}%)"


def _spare(uc_id: str) -> str:
    return f"{SUPPLIES[BUILDS[uc_id][0]].rating_w - total(uc_id)} W"


USE_CASES: list[UseCase] = [
    UseCase(
        id="two-cards-192gb",
        title="Two cards and 192 GB of graphics memory",
        summary=(
            "A team fine-tuning models needs more card memory than one card "
            "has, and reads Dell's list to see how a second card is sold."
        ),
        narrative=[
            L(
                novice=(
                    "The team's models no longer fit in one graphics card's "
                    "96 GB of memory, so they want two cards. Their first "
                    "thought is two of the 600 watt card they already know. "
                    "Dell's order page does not offer that. It offers two of "
                    "the Max-Q version, which has the same 96 GB each and "
                    "draws 300 watts instead of 600."
                ),
                standard=(
                    "The models have outgrown one card's 96 GB. The team "
                    "looks for two RTX PRO 6000 cards and finds that Dell "
                    "lists the 600 W card only as a single. The pair on the "
                    "list is the Max-Q version: 96 GB each, 300 W each."
                ),
                expert="Need 192 GB. 600 W card is single-only; the listed pair is Max-Q, 2 x 300 W.",
            ),
            (
                f"The sum says why that pair works: 250 W + 300 W + 300 W + "
                f"{REST_W} W = {total('two-cards-192gb')} W, the same as one "
                "600 W card, on a supply rated 1,500 W. Two 600 W cards would "
                "have been 1,590 W by the same sum."
            ),
            (
                "What the team gives up is whatever a 300 W card loses to a "
                "600 W one on their workload. That is a question for their "
                "own benchmark; this twin models the watts and nothing about "
                "speed."
            ),
        ],
        config=[
            UseCaseItem(category_id="power-supply", option_id="psu-1500", qty=1,
                        rationale="The only supply that holds 600 W of cards."),
            UseCaseItem(category_id="processor", option_id="xeon-658x", qty=1,
                        rationale="24 cores to prepare data for two cards."),
            UseCaseItem(category_id="graphics", option_id="rtx-pro-6000-max-q", qty=2,
                        rationale="The pair Dell lists: 300 W and 96 GB each."),
            UseCaseItem(category_id="memory", option_id="rdimm-1tb", qty=1,
                        rationale="Datasets are staged in system memory first."),
        ],
        outcomes=[
            Stat(label="Sum at listed watts", value=_of("two-cards-192gb")),
            Stat(label="Spare on the supply", value=_spare("two-cards-192gb")),
            Stat(label="Same sum with two 600 W cards", value="1,590 W, not listed by Dell"),
        ],
    ),
    UseCase(
        id="simulation-seat",
        title="A simulation seat on the default supply",
        summary=(
            "An engineer wants cores and one mid-range card, and leaves "
            "Dell's default 750 W supply selected."
        ),
        narrative=[
            (
                "The work is processor-bound simulation with a card for "
                "visualisation: a 20-core Xeon 656 (210 W on Dell's list) and "
                "one RTX PRO 4500 Blackwell (200 W, NVIDIA)."
            ),
            (
                f"The sum is 210 W + 200 W + {REST_W} W = "
                f"{total('simulation-seat')} W, inside the 750 W supply Dell "
                "selects by default. A second RTX PRO 4500 beside this "
                "processor would sum to exactly 750 W, the whole rating with "
                "no margin, and with the 250 W processor the sum passes it."
            ),
            (
                "So the default supply is a decision about the future as "
                "well: by this twin's sums it holds single cards up to "
                "300 W and the smaller pairs, and nothing larger."
            ),
        ],
        config=[
            UseCaseItem(category_id="power-supply", option_id="psu-750", qty=1,
                        rationale="Dell's default; holds this build with room."),
            UseCaseItem(category_id="processor", option_id="xeon-656", qty=1,
                        rationale="20 cores for the solver."),
            UseCaseItem(category_id="graphics", option_id="rtx-pro-4500", qty=1,
                        rationale="200 W for visualisation."),
            UseCaseItem(category_id="memory", option_id="rdimm-128", qty=1,
                        rationale="Four modules for the solver's working set."),
        ],
        outcomes=[
            Stat(label="Sum at listed watts", value=_of("simulation-seat")),
            Stat(label="Spare on the supply", value=_spare("simulation-seat")),
        ],
    ),
    UseCase(
        id="entry-seat",
        title="The entry build on the 500 W supply",
        summary=(
            "A drafting seat that needs a Xeon and ECC memory, not graphics "
            "power."
        ),
        narrative=[
            (
                "The smallest processor and the smallest card: a 12-core "
                "Xeon 634 (150 W) and an RTX A400 (50 W, NVIDIA). This is "
                "the configuration Dell's page opens on, except that the "
                "page selects the 750 W supply."
            ),
            (
                f"The sum is 150 W + 50 W + {REST_W} W = "
                f"{total('entry-seat')} W, which the 500 W supply holds. "
                "Choosing it closes most of the graphics list for good: "
                "beside this processor the 500 W supply holds cards that "
                "add up to 210 W or less."
            ),
        ],
        config=[
            UseCaseItem(category_id="power-supply", option_id="psu-500", qty=1,
                        rationale="Enough for the sum, and for little more."),
            UseCaseItem(category_id="processor", option_id="xeon-634", qty=1,
                        rationale="12 cores at 150 W."),
            UseCaseItem(category_id="graphics", option_id="rtx-a400", qty=1,
                        rationale="50 W; four display outputs."),
            UseCaseItem(category_id="storage", option_id="nvme-gen5", qty=1,
                        rationale="A fast boot and project drive."),
        ],
        outcomes=[
            Stat(label="Sum at listed watts", value=_of("entry-seat")),
            Stat(label="Spare on the supply", value=_spare("entry-seat")),
        ],
    ),
]
