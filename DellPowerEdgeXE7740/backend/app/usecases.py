"""Use-case build sheets for the XE7740 twin, as data.

Dell's product page frames this server as "flexible air-cooled PCIe GPU
configurations for inferencing and model fine-tuning", and the two main build
sheets follow that framing. Every ``category_id``/``option_id`` resolves
against ``catalog.py`` (enforced in ``tests/test_catalog.py``). The outcomes
are the engine's own budget figures: no performance claim is made, because
Dell makes none on the pages read. The buyers are invented.
"""

from __future__ import annotations

from .engine import LINE_HIGH, LINE_LOW, MAX_INLET_C, budget
from .leveling import L
from .models import Stat, UseCase, UseCaseItem


def _w(watts: int) -> str:
    return f"{watts:,} W"


def _outcomes(population: str, cards: int, card_watts: int, inlet_c: int | None) -> list[Stat]:
    hi = budget(population, cards, LINE_HIGH, card_watts=card_watts)
    lo = budget(population, cards, LINE_LOW, card_watts=card_watts)
    fail = budget(population, cards, LINE_LOW, ("psu-3",), card_watts=card_watts)
    stats = [
        Stat(label="Accelerator budget", value=_w(hi.accel_watts)),
        Stat(label="GPU zone budget", value=_w(hi.gpu_zone_load_watts)),
        Stat(label=f"Headroom at {LINE_HIGH} V, 3+3", value=_w(hi.gpu_zone_headroom_watts)),
        Stat(label=f"Headroom at {LINE_LOW} V, 3+3", value=_w(lo.gpu_zone_headroom_watts)),
        Stat(
            label=f"Headroom at {LINE_LOW} V, one supply failed",
            value=_w(fail.gpu_zone_headroom_watts),
        ),
        Stat(label="Supplies the GPU zone needs", value=str(lo.gpu_zone_psus_needed)),
    ]
    if inlet_c is not None:
        # Dell's thermal table gives limits for a full cage only.
        stats.append(Stat(label="Dell's inlet-air limit, cage full", value=f"{inlet_c} C"))
    return stats


USE_CASES: list[UseCase] = [
    UseCase(
        id="fine-tuning-eight-wide",
        title="Fine-tuning on eight 600 W cards in an air-cooled room",
        summary=L(
            standard=(
                "The full double-wide population: eight H200 NVL cards, all "
                "eight supplies, A/B grid. The budget closes on a 208 V feed "
                "with 540 W to spare, and one failed supply ends grid "
                "redundancy."
            ),
            novice=(
                "This build fills the server with eight of the most "
                "power-hungry cards it takes, for adjusting an existing AI "
                "model with a company's own data. It works in an ordinary "
                "air-cooled room, but with little power to spare. On a "
                "208-volt supply the spare power is only 540 watts, and after "
                "one power supply fails the server can no longer survive "
                "losing one of its two power feeds at full speed."
            ),
            expert=(
                "8 x H200 NVL, 8 PSUs, A/B grid. Headroom 540 W at 208 V; "
                "one PSU down ends grid redundancy."
            ),
        ),
        narrative=[
            (
                "An invented buyer: a research group with one air-cooled "
                "room, no liquid loop, and a model to fine-tune on data that "
                "may not leave the building. They fill every odd-numbered "
                "GPU slot with a double-wide card and fit all eight power "
                "supplies, which is what Dell's manual asks for when it says "
                "maximum performance with full redundancy needs all eight."
            ),
            (
                "The budget is the thing to plan around. Eight cards at "
                "600 W, twelve fans, the baseboard and eight network cards "
                "add up to 8,160 W in the GPU zone. Three supplies guarantee "
                "9,600 W on a feed above 220 V and 8,700 W on a 208 V feed. "
                "So the site's voltage is a design input here: the same "
                "hardware has 1,440 W of headroom in one building and 540 W "
                "in another."
            ),
            (
                "The room matters as well. With eight H200 NVL cards Dell "
                f"caps the inlet air at {MAX_INLET_C['dw']} C, five degrees "
                "under the limit for the processors and memory alone. And "
                "when a GPU-zone supply fails on a 208 V feed, the zone still "
                "runs but two supplies on one grid cannot carry it alone, so "
                "the replacement is worth doing promptly."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="accelerators", option_id="h200-nvl", qty=8,
                rationale="The full double-wide population, one card in every odd slot.",
            ),
            UseCaseItem(
                category_id="power-supplies", option_id="psu-3200-mixed", qty=8,
                rationale="Dell's matrix does not support eight 600 W cards on 2400 W supplies under A/B Grid.",
            ),
            UseCaseItem(
                category_id="redundancy", option_id="ab-grid", qty=1,
                rationale="Two feeds, three GPU-zone supplies on each.",
            ),
            UseCaseItem(
                category_id="processors", option_id="xeon-6787p", qty=2,
                rationale="Each processor serves four of the eight cards.",
            ),
            UseCaseItem(
                category_id="memory", option_id="rdimm-64", qty=32,
                rationale="An illustrative choice: 2 TB with every slot filled.",
            ),
            UseCaseItem(
                category_id="storage", option_id="e3s-nvme", qty=8,
                rationale="Local working space for the training data.",
            ),
            UseCaseItem(
                category_id="storage", option_id="boss-n1", qty=1,
                rationale="Boot drives off the data bays.",
            ),
            UseCaseItem(
                category_id="networking", option_id="nic-400g", qty=8,
                rationale="The eight network cards Dell's power matrix budgets for.",
            ),
        ],
        outcomes=_outcomes("dw", 8, 600, MAX_INLET_C["dw"]),
    ),
    UseCase(
        id="inference-sixteen-thin",
        title="Inference on sixteen 72 W cards with room to spare",
        summary=L(
            standard=(
                "The full single-wide population: sixteen L4 cards in the "
                "same chassis. A quarter of the accelerator budget, a GPU "
                "zone that fits inside two supplies, and grid redundancy "
                "that survives a failed supply on a 208 V feed."
            ),
            novice=(
                "This build fills the same server with sixteen small cards "
                "for answering requests with a model that is already "
                "trained. There are twice as many cards as in the other "
                "build, but together they are allowed only a quarter of the "
                "power. That leaves a lot of power to spare. The server can "
                "lose a power supply, and then a whole power feed as well, "
                "and still keep every card running at full speed."
            ),
            expert=(
                "16 x L4 at the 75 W slot cap. GPU zone fits in two "
                "supplies; grid redundant at 208 V with one PSU down."
            ),
        ),
        narrative=[
            (
                "An invented buyer: an operations team serving many small "
                "inference requests, in a room that runs warm and is fed at "
                "208 V. They fit a single-wide card in every one of the "
                "sixteen GPU slots. Each card takes all its power from the "
                "slot, 75 W at most."
            ),
            (
                "The chassis, fans and supplies are the ones the 600 W build "
                "uses, so the fixed part of the GPU zone's budget is the "
                "same 3,360 W. The cards add 1,200 W at the slot limit, "
                "where eight double-wide cards added 4,800 W. The zone's "
                "4,560 W fits inside two supplies at either voltage, and "
                "three are guaranteed."
            ),
            (
                f"Dell's inlet limit with sixteen L4 cards is "
                f"{MAX_INLET_C['sw']} C. The twin budgets the cards at the "
                "75 W slot limit; the L4 itself is a 72 W card, so sixteen "
                "draw 1,152 W at nameplate."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="accelerators", option_id="l4", qty=16,
                rationale="One card in every GPU slot, odd and even.",
            ),
            UseCaseItem(
                category_id="power-supplies", option_id="psu-3200-mixed", qty=8,
                rationale="The same supplies as the 600 W build, to compare like with like.",
            ),
            UseCaseItem(
                category_id="redundancy", option_id="ab-grid", qty=1,
                rationale="Two feeds, three GPU-zone supplies on each.",
            ),
            UseCaseItem(
                category_id="processors", option_id="xeon-6747p", qty=2,
                rationale="An illustrative choice: the smallest processor Dell's thermal table lists.",
            ),
            UseCaseItem(
                category_id="memory", option_id="rdimm-64", qty=16,
                rationale="An illustrative choice: one DIMM per channel for 6400 MT/s.",
            ),
            UseCaseItem(
                category_id="storage", option_id="boss-n1", qty=1,
                rationale="Boot drives off the data bays.",
            ),
            UseCaseItem(
                category_id="networking", option_id="ocp-nic", qty=1,
                rationale="Host networking without spending a PCIe slot.",
            ),
        ],
        outcomes=_outcomes("sw", 16, 75, MAX_INLET_C["sw"]),
    ),
    UseCase(
        id="half-now-full-later",
        title="Four cards now, eight later, on the supplies you start with",
        summary=L(
            standard=(
                "Dell supports half populations. Four 600 W cards budget "
                "2,400 W, and the GPU zone's 5,760 W leaves room on three "
                "supplies for the second four."
            ),
            novice=(
                "The server does not have to be filled on day one. This "
                "build starts with four of the large cards and leaves four "
                "positions empty. The power supplies fitted at the start are "
                "already enough for all eight, so adding the other four "
                "later needs no change to the power."
            ),
            expert=(
                "4 x 600 W now: GPU zone 5,760 W. The 3+3 guarantee already "
                "covers eight."
            ),
        ),
        narrative=[
            (
                "An invented buyer: a team that can fund four accelerators "
                "this year. Dell's manual lists four-card configurations for "
                "every double-wide card and gives them their own slot order."
            ),
            (
                "The supplies are sized for the end state from the start. "
                "With four cards the GPU zone budgets 5,760 W against a "
                "guarantee of 9,600 W above 220 V. When the second four "
                "arrive the budget becomes the 8,160 W of the full build, "
                "which the same three supplies still cover."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="accelerators", option_id="h200-nvl", qty=4,
                rationale="A half population; Dell lists slots 21, 23, 25 and 27 with the four-way bridge.",
            ),
            UseCaseItem(
                category_id="power-supplies", option_id="psu-3200-mixed", qty=8,
                rationale="Fitted for eight cards from day one.",
            ),
            UseCaseItem(
                category_id="redundancy", option_id="ab-grid", qty=1,
                rationale="Two feeds, three GPU-zone supplies on each.",
            ),
            UseCaseItem(
                category_id="processors", option_id="xeon-6767p", qty=2,
                rationale="An illustrative middle choice.",
            ),
        ],
        outcomes=_outcomes("dw", 4, 600, None),
    ),
]
