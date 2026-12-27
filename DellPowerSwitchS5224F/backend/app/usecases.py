"""Use-case build sheets for the S5224F-ON twin — backend data. Every
``category_id``/``option_id`` resolves against catalog.py (enforced in
tests/test_catalog.py). Capacities come from the twin's own arithmetic
(budget.py); deployments are illustrative, not named customers."""

from __future__ import annotations

from .budget import BUILD_BY_ID, SFP28_GBPS, build_budget
from .engine import ratio_text
from .leveling import L
from .models import Stat, UseCase, UseCaseItem

_PAIR = build_budget(BUILD_BY_ID["vlt-pair-100g"])
_ONE = build_budget(BUILD_BY_ID["one-switch"])
_RP, _R1 = ratio_text(_PAIR.ratio), ratio_text(_ONE.ratio)

USE_CASES: list[UseCase] = [
    UseCase(
        id="hci-block",
        title="A 24-node hyperconverged block",
        summary="One rack of nodes whose storage traffic mostly stays inside the rack, and which cannot go offline for a switch upgrade.",
        narrative=[
            L(
                novice=(
                    "A rack of 24 servers that share their disks with each "
                    "other, so most of what they send goes to another "
                    "server in the same rack and never leaves it. For a "
                    "rack like that, how much can leave matters less than "
                    "never being cut off. Two switches as a pair give "
                    "every server two cables, and the pair link takes two "
                    "of each switch's four upward ports so that it has a "
                    "spare cable of its own."
                ),
                standard=(
                    "A 24-node hyperconverged block: east-west storage "
                    "traffic dominates and stays on the two switches. A VLT "
                    "pair with the pair link on two QSFP28 ports per switch "
                    f"leaves {_PAIR.up_gbps} Gb/s up per switch, {_RP}:1, "
                    "which such a rack can afford, and keeps the pair "
                    "joined if one pair-link cable fails. An upgrade "
                    "reloads one switch at a time with no node offline."
                ),
                expert=(
                    f"24-node HCI, east-west heavy: VLTi 2 x 100G, {_RP} "
                    "acceptable; rolling reloads with 0 hosts down."
                ),
            ),
            (
                f"The design point the trace walks is the reload: no server "
                f"down, every server at {SFP28_GBPS} Gb/s instead of "
                f"{2 * SFP28_GBPS}, and the rack leaving through "
                f"{_PAIR.up_gbps} Gb/s until the switch is back."
            ),
        ],
        config=[
            UseCaseItem(category_id="platform", option_id="s5224f-on", qty=2,
                        rationale="Two switches: one per server port, so either can reload."),
            UseCaseItem(category_id="power-supply", option_id="psu-ac", qty=2,
                        rationale="Two AC supplies per switch."),
            UseCaseItem(category_id="airflow", option_id="airflow-psu-to-io", qty=2,
                        rationale="Ports at the back of the rack beside the server cabling (illustrative)."),
            UseCaseItem(category_id="pair-link", option_id="vlt-pair-100g", qty=1,
                        rationale=f"A two-member pair link; {_RP}:1 is affordable when traffic stays in the rack."),
            UseCaseItem(category_id="nos", option_id="os10", qty=2,
                        rationale="VLT gives each server one bond across both switches."),
        ],
        outcomes=[
            Stat(label="Servers", value=f"{_PAIR.servers}, dual-homed at {2 * SFP28_GBPS} Gb/s each"),
            Stat(label="Oversubscription", value=f"{_RP}:1 per switch (computed)"),
            Stat(label="Uplink out of the rack", value=f"{2 * _PAIR.up_gbps} Gb/s, {_PAIR.up_gbps} during a reload (computed)"),
            Stat(label="Servers down during a reload", value=f"0, at {SFP28_GBPS} Gb/s each"),
        ],
    ),
    UseCase(
        id="lab-rack",
        title="A lab rack that can take an outage",
        summary="One switch, every uplink port on the spines, and a maintenance window when it needs a reload.",
        narrative=[
            L(
                novice=(
                    "A test lab has a rack of servers that nobody outside "
                    "the lab depends on. If the network goes away for ten "
                    "minutes on a Tuesday evening, work pauses and then "
                    "carries on. A lab like that can use one switch. It "
                    "costs half as much, and all four upward ports lead "
                    "out, which is the best sum this switch gives."
                ),
                standard=(
                    "A lab rack whose owners can schedule downtime. One "
                    f"S5224F-ON with all four QSFP28 ports on the spines is "
                    f"{_ONE.down_gbps} / {_ONE.up_gbps} = {_R1}:1, the "
                    "lowest ratio a full rack gets on this model. Servers "
                    "are single-homed, so every reload is an outage for "
                    "the rack."
                ),
                expert=f"Lab: single ToR, {_R1}, reload = scheduled outage.",
            ),
            (
                "Open the one-switch build on the first page to watch the "
                "reload: servers down reads 24 for as long as it lasts."
            ),
        ],
        config=[
            UseCaseItem(category_id="platform", option_id="s5224f-on", qty=1,
                        rationale="One switch for the rack."),
            UseCaseItem(category_id="power-supply", option_id="psu-ac", qty=1,
                        rationale="Two AC supplies cover a failed feed, not a reload."),
            UseCaseItem(category_id="airflow", option_id="airflow-io-to-psu", qty=1,
                        rationale="Ports face the cold aisle (illustrative)."),
            UseCaseItem(category_id="pair-link", option_id="one-switch", qty=1,
                        rationale=f"No pair link: all four ports up, {_R1}:1."),
            UseCaseItem(category_id="nos", option_id="os10", qty=1,
                        rationale="Dell's OS on an open-networking switch."),
        ],
        outcomes=[
            Stat(label="Servers", value=f"{_ONE.servers}, single-homed at {SFP28_GBPS} Gb/s each"),
            Stat(label="Oversubscription", value=f"{_R1}:1 (computed)"),
            Stat(label="Servers down during a reload", value=f"{_ONE.servers}"),
        ],
    ),
]
