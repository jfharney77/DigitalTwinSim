"""Use-case build sheets for the S5212F-ON twin — backend data. Every
``category_id``/``option_id`` resolves against catalog.py (enforced in
tests/test_catalog.py). Capacities come from the twin's own arithmetic
(engine.py); deployments are illustrative, not named customers."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="branch-room",
        title="A branch office's server room",
        summary="Up to twelve servers, one rack, and nobody on site who can swap a switch in a hurry.",
        narrative=[
            L(
                novice=(
                    "A branch office has a handful of servers in a cupboard: "
                    "file shares, a domain controller, a few virtual "
                    "machines. Nobody there is a network engineer. Two of "
                    "these small switches in one slot give every server two "
                    "cables, so when a switch fails the office keeps "
                    "working at half speed until a replacement is couriered "
                    "in."
                ),
                standard=(
                    "A branch room of up to twelve servers, each with two "
                    "25 GbE ports, one to each S5212F-ON in a tandem tray. "
                    "With a one-port pair link the room has 200 Gb/s up per "
                    "switch, 1.5:1, which a branch's north-south traffic "
                    "rarely approaches. When a fixed fan fails, the remedy "
                    "is a whole switch, and the pair keeps every server up "
                    "at 25 Gb/s until it arrives."
                ),
                expert=(
                    "≤12 hosts, 2 x 25G each, VLT pair in one tray, 1.5:1. "
                    "Fixed-fan fault = RMA swap under N+0."
                ),
            ),
            (
                "The design point the twin's trace walks is the hours "
                "between the fault and the swap: no server down, every "
                "server at half bandwidth, and no second chance if switch "
                "A fails too."
            ),
        ],
        config=[
            UseCaseItem(category_id="platform", option_id="s5212f-on", qty=2,
                        rationale="Two switches: one per server port, so either can be replaced whole."),
            UseCaseItem(category_id="mounting", option_id="tandem-tray", qty=1,
                        rationale="Both switches in one rack unit."),
            UseCaseItem(category_id="power-supply", option_id="psu-ac", qty=2,
                        rationale="Ordinary mains power; two supplies per switch, fixed."),
            UseCaseItem(category_id="airflow", option_id="airflow-psu-to-io", qty=2,
                        rationale="Ports at the back of the rack beside the server cabling (illustrative)."),
            UseCaseItem(category_id="pair-link", option_id="vlti-1x100", qty=1,
                        rationale="Keeps 200 Gb/s up per switch; 1.5:1."),
            UseCaseItem(category_id="nos", option_id="os10", qty=2,
                        rationale="VLT gives each server one bond across both switches."),
        ],
        outcomes=[
            Stat(label="Servers", value="12, dual-homed at 50 Gb/s each"),
            Stat(label="Oversubscription", value="1.5:1 per switch (computed)"),
            Stat(label="Servers down during a switch swap", value="0, at 25 Gb/s each"),
        ],
    ),
    UseCase(
        id="two-node-edge",
        title="A two-node edge cluster that talks mostly to itself",
        summary="Two hyperconverged nodes whose storage traffic stays inside the room.",
        narrative=[
            L(
                novice=(
                    "Some small sites run two servers that copy each "
                    "other's data constantly, so either can keep running "
                    "if the other stops. Most of their traffic goes between "
                    "the two servers, not out of the room. Here the "
                    "upward links matter less, and a wider cable between "
                    "the two switches can make sense."
                ),
                standard=(
                    "A two-node cluster with storage replication between "
                    "the nodes: east-west traffic dominates. A two-port "
                    "pair link per switch leaves 100 Gb/s up, 3:1, which "
                    "such a room can afford, and keeps the pair joined if "
                    "one pair-link cable fails."
                ),
                expert="2-node HCI, east-west heavy: VLTi 2 x 100G, 3:1 acceptable.",
            ),
            (
                "Change the pair-link width on the trace page to 2 and the "
                "same trace runs at 3:1: the redundancy has spent two "
                "thirds of each switch's uplink."
            ),
        ],
        config=[
            UseCaseItem(category_id="platform", option_id="s5212f-on", qty=2,
                        rationale="A pair, each node cabled to both."),
            UseCaseItem(category_id="mounting", option_id="tandem-tray", qty=1,
                        rationale="One rack unit for the whole network."),
            UseCaseItem(category_id="power-supply", option_id="psu-dc", qty=2,
                        rationale="An edge room on DC distribution (illustrative)."),
            UseCaseItem(category_id="airflow", option_id="airflow-io-to-psu", qty=2,
                        rationale="Ports face the cold aisle (illustrative)."),
            UseCaseItem(category_id="pair-link", option_id="vlti-2x100", qty=1,
                        rationale="A redundant pair link; 3:1 is affordable east-west."),
            UseCaseItem(category_id="nos", option_id="os10", qty=2,
                        rationale="VLT across both switches."),
        ],
        outcomes=[
            Stat(label="Uplink per switch", value="100 Gb/s (3:1, computed)"),
            Stat(label="Pair link", value="2 x 100 GbE per switch"),
        ],
    ),
]
