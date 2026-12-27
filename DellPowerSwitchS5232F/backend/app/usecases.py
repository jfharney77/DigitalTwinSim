"""Use-case build sheets for the S5232F-ON twin — backend data. Every
``category_id``/``option_id`` resolves against catalog.py (enforced in
tests/test_catalog.py). Capacities come from the twin's own arithmetic
(fabric.py); deployments are illustrative, not named customers."""

from __future__ import annotations

from .fabric import TYPICAL_WATTS, design
from .leveling import L
from .models import Stat, UseCase, UseCaseItem

_TWO, _FOUR = design(2), design(4)

USE_CASES: list[UseCase] = [
    UseCase(
        id="eight-rack-row",
        title="An eight-rack row that will not grow",
        summary="Two spines, sixteen leaves, and a maintenance plan that accepts half the uplink during a spine reload.",
        narrative=[
            L(
                novice=(
                    "A company has room for eight racks and no plan for "
                    "a ninth. Two spines are enough to join them: each "
                    "rack's two switches send two cables to each spine, "
                    "and that uses every port the spines have. The row "
                    "is full on the day it is built, and that is fine "
                    "here."
                ),
                standard=(
                    f"Eight racks, {_TWO.leaves} leaves in VLT pairs, "
                    "two S5232F-ON spines with two links from every "
                    "leaf: all 32 ports on each spine used, "
                    f"{_TWO.server_ports} server ports at 3:1."
                ),
                expert=f"2 spines, {_TWO.leaves} leaves, 32/32 ports, 3:1.",
            ),
            L(
                novice=(
                    "The price is paid on the day a spine is restarted "
                    "for new software. Every rack drops to half of its "
                    "way out to the others while it is away. So the "
                    "team does that work at night, one spine at a time, "
                    "and never both."
                ),
                standard=(
                    "A spine reload leaves every leaf "
                    f"{_TWO.up_gbps_one_down} Gb/s up, 6:1, so reloads "
                    "go in a window and one spine at a time. No server "
                    "port is cut off."
                ),
                expert="Reload = 6:1 row-wide; windowed, serial.",
            ),
        ],
        config=[
            UseCaseItem(category_id="platform", option_id="s5232f-on", qty=2,
                        rationale="Two spines: the smallest layer that survives one."),
            UseCaseItem(category_id="spine-layer", option_id="two-spines", qty=1,
                        rationale=f"Two links per leaf per spine: {_TWO.leaves} leaves fill the ports."),
            UseCaseItem(category_id="power-and-air", option_id="psu-ac-pair", qty=2,
                        rationale="Two supplies in each spine (quoted, not re-read)."),
            UseCaseItem(category_id="power-and-air", option_id="airflow-either", qty=2,
                        rationale="Direction matched to the rack the spines sit in (illustrative)."),
        ],
        outcomes=[
            Stat(label="Leaves", value=f"{_TWO.leaves} ({_TWO.pairs} pairs)"),
            Stat(label="Server ports", value=f"{_TWO.server_ports} at 25 GbE (computed)"),
            Stat(label="Leaf ratio", value="3:1; 6:1 with one spine away (computed)"),
            Stat(label="Spine layer, typical draw",
                 value=f"{_TWO.typical_watts} W (2 x {TYPICAL_WATTS} W, quoted, not re-read)"),
        ],
    ),
    UseCase(
        id="sixteen-rack-row",
        title="A row that starts at eight racks and ends at sixteen",
        summary="Four spines from the start, so the second eight racks need no re-cabling and a failure costs a quarter.",
        narrative=[
            L(
                novice=(
                    "Another company starts with eight racks and "
                    "expects sixteen. If it bought two spines, it would "
                    "fill them with the first eight racks, and adding "
                    "more would mean pulling and moving a cable on "
                    "every existing rack. So it buys four spines on day "
                    "one and sends one cable from each leaf to each. "
                    "Half the spine ports wait empty for the racks to "
                    "come."
                ),
                standard=(
                    "Four S5232F-ON spines from day one, one link per "
                    "leaf per spine. The first 16 leaves use 16 of 32 "
                    "ports on each spine; the next 16 fill them. "
                    "Nothing is re-cabled, which the trace's grow step "
                    "has to do."
                ),
                expert="4 spines day one, 1 link each; 16/32 then 32/32, no re-cable.",
            ),
            L(
                novice=(
                    "The second gain is on a bad day. When one of four "
                    "spines stops, each rack loses a quarter of its way "
                    "out, where two spines would have lost half. The "
                    "company pays for four switches to get that, and "
                    "for their power all year."
                ),
                standard=(
                    f"N-1 leaves every leaf {_FOUR.up_gbps_one_down} "
                    "Gb/s up, 4:1, against 6:1 on two spines. The cost "
                    "is two more switches and their draw."
                ),
                expert="N-1 4:1 vs 6:1, for 2 more spines.",
            ),
        ],
        config=[
            UseCaseItem(category_id="platform", option_id="s5232f-on", qty=4,
                        rationale="Four spines: one link from every leaf to each."),
            UseCaseItem(category_id="spine-layer", option_id="four-spines", qty=1,
                        rationale=f"One link per leaf per spine: room for {_FOUR.leaves} leaves."),
            UseCaseItem(category_id="power-and-air", option_id="psu-ac-pair", qty=4,
                        rationale="Two supplies in each spine (quoted, not re-read)."),
            UseCaseItem(category_id="power-and-air", option_id="airflow-either", qty=4,
                        rationale="Direction matched to the rack the spines sit in (illustrative)."),
        ],
        outcomes=[
            Stat(label="Leaves", value=f"{_FOUR.leaves} ({_FOUR.pairs} pairs)"),
            Stat(label="Server ports", value=f"{_FOUR.server_ports:,} at 25 GbE (computed)"),
            Stat(label="Leaf ratio", value="3:1; 4:1 with one spine away (computed)"),
            Stat(label="Spine layer, typical draw",
                 value=f"{_FOUR.typical_watts:,} W (4 x {TYPICAL_WATTS} W, quoted, not re-read)"),
        ],
    ),
]
