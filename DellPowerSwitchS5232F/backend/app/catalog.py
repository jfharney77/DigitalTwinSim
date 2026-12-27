"""Component catalog for the PowerSwitch S5232F-ON twin — backend data.
Categories map onto the map's regions via ``region_ids`` so the UI can light
where an option lives. Port counts, capacity, buffer and latency come from
Dell's pages read 2026-12-19; supply, fan, airflow and wattage statements
come from Dell's S5200-ON spec sheet as quoted in DCI-232 (the sheet refused
this project's request) and say so; the spine-layer options are design
choices with the twin's arithmetic, computed from ``app.fabric``."""

from __future__ import annotations

from .fabric import (
    BUFFER_MB,
    CAPACITY_GBPS,
    LATENCY_NS,
    MAX_WATTS,
    SPINE_PORTS,
    TYPICAL_WATTS,
    design,
)
from .leveling import L
from .models import CatalogCategory, CatalogOption

_SPINES = ["spine-a", "spine-b", "spine-c", "spine-d"]
_PAIRS = [f"pair-{i:02d}" for i in range(1, 17)]
_TWO, _FOUR = design(2), design(4)

_QUOTED = "S5200-ON spec sheet as quoted in DCI-232; the sheet was not re-read"


def _layer(d, option_id: str, name: str, novice: str) -> CatalogOption:
    links = "1 link" if d.links == 1 else f"{d.links} links"
    return CatalogOption(
        id=option_id,
        name=name,
        summary=(
            f"{d.leaves} leaves and {d.server_ports:,} server ports at 3:1; one spine away "
            f"costs each leaf {d.share_lost_pct:.0f}% of its uplink."
        ),
        details=L(
            novice=novice,
            standard=(
                f"{d.spines} spines, {links} per leaf per spine: "
                f"{SPINE_PORTS} / {d.links} = {d.leaves} leaves "
                f"({d.pairs} VLT pairs, {d.server_ports:,} server ports at "
                "25 GbE), 3:1 per leaf. With one spine away each leaf has "
                f"{d.up_gbps_one_down} Gb/s up, {d.ratio_one_down:g}:1. "
                f"Typical draw for the spine layer {d.typical_watts:,} W "
                f"({d.spines} x {TYPICAL_WATTS} W, quoted, not re-read). "
                "Computed; the leaf design is illustrative."
            ),
            expert=(
                f"{d.spines} spines, {links} each: {d.leaves} leaves, 3:1; "
                f"N-1 {d.ratio_one_down:g}:1."
            ),
        ),
    )


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Switch platform",
        blurb=(
            "One 1RU switch with 32 ports of 100 GbE. Dell's product page calls it a "
            "spine/leaf switch and lists it as Contact Sales, with no price."
        ),
        limits="One model: 32 x 100 GbE QSFP28 + 2 x 10 GbE SFP+. Ports are fixed; nothing is added later",
        region_ids=_SPINES,
        options=[
            CatalogOption(
                id="s5232f-on",
                name="PowerSwitch S5232F-ON",
                summary=(
                    f"{SPINE_PORTS} x 100 GbE in one rack unit; as a spine, its port count "
                    "is the number of leaf links the row can have."
                ),
                details=L(
                    novice=(
                        "The switch itself: a flat box one rack slot high "
                        f"with {SPINE_PORTS} ports, each carrying 100 "
                        "gigabits per second, and two slower ports. Used "
                        "as a spine, every one of those ports goes down "
                        "to a rack's switch, and none goes to a server. "
                        "So the number of ports is the number of "
                        "connections to racks the row can have. Dell "
                        "also lists how much traffic it can hold for a "
                        f"moment when a port is too busy: {BUFFER_MB} "
                        "megabytes, shared by all the ports."
                    ),
                    standard=(
                        f"{SPINE_PORTS} x QSFP28 at 100 GbE and 2 x SFP+ "
                        "at 10 GbE, 1RU (Dell). Dell's comparison page "
                        "lists a Broadcom Trident3-X7, "
                        f"{CAPACITY_GBPS / 1000:g} Tbps, a {BUFFER_MB} MB "
                        f"packet buffer and {LATENCY_NS} ns latency. "
                        "Dell's pages print 4.8, 2.4 and 1.5 Bpps for its "
                        "packet rate; see the open questions. Typical "
                        f"draw {TYPICAL_WATTS} W, maximum {MAX_WATTS} W "
                        f"({_QUOTED}). Breakouts are not modelled."
                    ),
                    expert=(
                        f"{SPINE_PORTS} x 100G QSFP28 + 2 x 10G SFP+, TD3-X7, "
                        f"{CAPACITY_GBPS / 1000:g} Tbps, {BUFFER_MB} MB, {LATENCY_NS} ns."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="spine-layer",
        name="Spine layer",
        blurb=(
            "How many spines the row has. Each leaf spreads four 100 GbE uplinks "
            "evenly over them, so the spine count sets the links per spine, and "
            "with them the leaf count and the cost of one failure."
        ),
        limits=(
            "Four uplinks per leaf in this twin, so one, two or four spines. "
            "The leaf design is illustrative"
        ),
        region_ids=[*_SPINES, *_PAIRS],
        options=[
            _layer(
                _TWO, "two-spines", "Two spines",
                "Two spines. Every leaf sends two of its four cables to "
                "each, so a leaf takes two ports on a spine and the "
                f"spine's 32 ports hold {_TWO.leaves} leaves: eight racks. "
                "It is the cheaper layer. The cost shows when a spine is "
                "restarted or fails: every rack loses half of its way out "
                "to the other racks until it is back.",
            ),
            _layer(
                _FOUR, "four-spines", "Four spines",
                "Four spines. Every leaf sends one cable to each, so a "
                "leaf takes one port on a spine and 32 ports hold "
                f"{_FOUR.leaves} leaves: sixteen racks, twice as many. "
                "When a spine is restarted or fails, every rack loses a "
                "quarter of its way out, not half. It is four switches "
                "to buy, power and update where two would do for a "
                "small row.",
            ),
        ],
    ),
    CatalogCategory(
        id="power-and-air",
        name="Power and airflow",
        blurb=(
            "Supplies, fans and airflow direction. Dell's spec sheet refused this "
            "project's request, so everything here is quoted from DCI-232, not re-read."
        ),
        limits="Quoted, not re-read: two AC supplies, four fan modules, one airflow direction per switch",
        region_ids=_SPINES,
        options=[
            CatalogOption(
                id="psu-ac-pair",
                name="Two AC supplies",
                summary=f"Two supplies; {TYPICAL_WATTS} W typical and {MAX_WATTS} W maximum draw (quoted, not re-read).",
                details=L(
                    novice=(
                        "The spine has two power supplies so that one "
                        "can fail, or one power feed can be switched "
                        "off, without the spine stopping. It usually "
                        f"draws about {TYPICAL_WATTS} watts and at most "
                        f"{MAX_WATTS}. This project could not open "
                        "Dell's sheet for these figures today, so they "
                        "are copied from the project's own notes and "
                        "marked as such."
                    ),
                    standard=(
                        f"Two AC supplies, {TYPICAL_WATTS} W typical and "
                        f"{MAX_WATTS} W maximum draw ({_QUOTED}). Input "
                        "100-240 VAC 50/60 Hz (Dell product page). The "
                        "twin multiplies the typical figure by the spine "
                        "count and does nothing else with it."
                    ),
                    expert=f"2 x AC PSU; {TYPICAL_WATTS} W typ / {MAX_WATTS} W max (quoted).",
                ),
            ),
            CatalogOption(
                id="airflow-either",
                name="Airflow, either direction",
                summary="Four fan modules; ports-to-supplies or supplies-to-ports, chosen at order (quoted, not re-read).",
                details=L(
                    novice=(
                        "Fans pull air through the switch from one end "
                        "to the other. It can be ordered to blow either "
                        "way, so that it matches the servers around it "
                        "and does not breathe their hot air. The fans "
                        "and supplies in one switch must all blow the "
                        "same way. These statements are copied from the "
                        "project's notes, not read from Dell today."
                    ),
                    standard=(
                        "Four fan modules, I/O-to-PSU or PSU-to-I/O "
                        f"airflow ({_QUOTED}). Operating range 0 to "
                        "45 °C and 10 to 85% RH (Dell product page). "
                        "The twin does not model the thermals."
                    ),
                    expert="4 fan modules, either airflow (quoted). 0-45 °C.",
                ),
            ),
        ],
    ),
]
