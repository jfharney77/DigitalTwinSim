"""Component catalog for the PowerSwitch S5224F-ON twin — backend data.
Categories map onto the map's regions via ``region_ids`` so the UI can light
where an option lives. Port counts come from Dell's pages read 2026-12-18;
supply, fan and airflow statements come from Dell's S5200-ON spec sheet as
quoted in DCI-392 (the sheet refused this project's request) and say so; the
pair-link options are design choices with the twin's arithmetic, computed
from ``app.budget``."""

from __future__ import annotations

from .budget import (
    BUFFER_MB,
    BUILD_BY_ID,
    LATENCY_NS,
    MAX_WATTS,
    TYPICAL_WATTS,
    build_budget,
)
from .engine import ratio_text
from .leveling import L
from .models import CatalogCategory, CatalogOption

_SWITCHES = ["switch-a", "switch-b"]
_POWER = ["power-a", "power-b"]

_B = {i: build_budget(b) for i, b in BUILD_BY_ID.items()}
_R = {i: ratio_text(b.ratio) for i, b in _B.items()}
_ONE, _TWO, _LINK1, _SFP = "one-switch", "vlt-pair-100g", "vlt-pair-100g-one-link", "vlt-pair-25g"

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Switch platform",
        blurb=(
            "One 1RU switch, the 24-port member of Dell's S5200-ON 25/100GbE "
            "family. Dell lists it as Contact Sales, with no price."
        ),
        limits="One model: 24 x 25 GbE SFP28 + 4 x 100 GbE QSFP28. Ports are fixed; nothing is added later",
        region_ids=_SWITCHES,
        options=[
            CatalogOption(
                id="s5224f-on",
                name="PowerSwitch S5224F-ON",
                summary=(
                    f"A 25GbE top-of-rack switch: {_B[_ONE].down_gbps} Gb/s of server ports "
                    f"and {_B[_ONE].up_gbps} Gb/s of uplink."
                ),
                details=L(
                    novice=(
                        "The switch itself. It has 24 ports for servers, "
                        "each 25 gigabits per second, and four ports leading "
                        f"up and out, each 100. That is {_B[_ONE].down_gbps} "
                        f"coming in against {_B[_ONE].up_gbps} going out, so "
                        "if every server sent out of the rack at full speed "
                        "at once, a third of the traffic would have to wait. "
                        "Engineers call that 1.5 to 1. It takes one slot in "
                        "a rack."
                    ),
                    standard=(
                        "24 x SFP28 at 25 GbE and 4 x QSFP28 at 100 GbE, 1RU "
                        "(Dell). Oversubscription is the ratio of "
                        f"server-facing to uplink capacity: {_B[_ONE].down_gbps} "
                        f"/ {_B[_ONE].up_gbps} = {_R[_ONE]}:1 standalone. "
                        "Dell's comparison page lists a Broadcom Trident3-X5, "
                        f"a {BUFFER_MB} MB buffer and {LATENCY_NS} ns latency."
                    ),
                    expert=(
                        f"24 x 25G + 4 x 100G, TD3-X5, {BUFFER_MB} MB, "
                        f"{LATENCY_NS} ns; {_R[_ONE]} standalone."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power-supply",
        name="Power supplies and fans",
        blurb="Two supplies and four fan modules per switch.",
        limits=(
            f"{TYPICAL_WATTS} W typical, {MAX_WATTS} W maximum (S5200-ON sheet as quoted in "
            "DCI-392; not re-read). Product page: 100-240 VAC 50/60 Hz"
        ),
        region_ids=_POWER,
        options=[
            CatalogOption(
                id="psu-ac",
                name="AC supplies",
                summary="Two AC supplies, 100-240 VAC 50/60 Hz (Dell product page).",
                details=L(
                    novice=(
                        "Power supplies that take ordinary mains "
                        "electricity, the kind from a rack power strip. "
                        "There are two in each switch, so one can fail or "
                        "lose its feed and the switch keeps running. Dell's "
                        f"sheet gives about {TYPICAL_WATTS} watts in typical "
                        f"use and {MAX_WATTS} at most; those figures are "
                        "copied from notes on the sheet, which could not be "
                        "opened today."
                    ),
                    standard=(
                        "Two AC supplies at 100-240 VAC (Dell product page). "
                        f"Dell's sheet gives {TYPICAL_WATTS} W typical and "
                        f"{MAX_WATTS} W maximum (as quoted in DCI-392; not "
                        "re-read). The sheet does not split the difference "
                        "between optics, fans and traffic, and the twin does "
                        "not invent a per-optic wattage."
                    ),
                    expert=(
                        f"2 x AC, 100-240 VAC; {TYPICAL_WATTS} W typ / "
                        f"{MAX_WATTS} W max (quoted, not re-read)."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="airflow",
        name="Airflow direction",
        blurb="Which way air moves through the box, so it matches the rack's cold and hot aisles.",
        limits="Either direction is offered (S5200-ON sheet as quoted in DCI-392; not re-read)",
        region_ids=_POWER,
        options=[
            CatalogOption(
                id="airflow-io-to-psu",
                name="I/O panel to PSU",
                summary="Cold air in at the port side, out at the power-supply side.",
                details=L(
                    novice=(
                        "Racks are usually set up so cold air arrives on one "
                        "side and hot air leaves on the other. This build "
                        "pulls cool air in at the side with the ports and "
                        "pushes warm air out the back where the power "
                        "supplies are. Use it when the ports face the cold "
                        "aisle."
                    ),
                    standard=(
                        "Port-side intake, PSU-side exhaust: for racks whose "
                        "switch ports face the cold aisle."
                    ),
                    expert="Port-side intake.",
                ),
            ),
            CatalogOption(
                id="airflow-psu-to-io",
                name="PSU to I/O panel",
                summary="Cold air in at the power-supply side, out at the port side.",
                details=L(
                    novice=(
                        "The reverse build: cool air comes in at the power "
                        "supply side and leaves past the ports. Top-of-rack "
                        "switches are often mounted with their ports facing "
                        "the back of the rack, where the server cables are, "
                        "and this build suits that."
                    ),
                    standard=(
                        "PSU-side intake, port-side exhaust: for racks whose "
                        "switch ports face the hot aisle, as top-of-rack "
                        "switches often do next to server cabling."
                    ),
                    expert="PSU-side intake.",
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="pair-link",
        name="Where the pair link goes",
        blurb=(
            "A switch has four QSFP28 ports. Every one given to the VLT pair "
            "link is a quarter of that switch's way out of the rack."
        ),
        limits=(
            "Design choices with the twin's arithmetic, not Dell guidance. Up = (4 - pair-link "
            "QSFP28 ports) x 100. Each option is also a trace: see Other builds on the first page"
        ),
        region_ids=["vlt-link", "uplinks"],
        options=[
            CatalogOption(
                id=_TWO,
                name="Two QSFP28 per switch (the default trace)",
                summary=f"{_B[_TWO].up_gbps} Gb/s up per switch against {_B[_TWO].down_gbps} down: {_R[_TWO]}:1.",
                details=L(
                    novice=(
                        "Two of the four upward ports on each switch become "
                        "the cables between the two. The pair link then has "
                        "two cables, so one can fail. Each switch keeps two "
                        f"ports, {_B[_TWO].up_gbps} gigabits, for the way "
                        f"out, against {_B[_TWO].down_gbps} coming in from "
                        f"its servers. That is {_R[_TWO]} to 1."
                    ),
                    standard=(
                        "VLTi on two 100 GbE ports per switch: a pair link "
                        "with a second member. Up = (4 - 2) x 100 = "
                        f"{_B[_TWO].up_gbps} Gb/s; {_B[_TWO].down_gbps} / "
                        f"{_B[_TWO].up_gbps} = {_R[_TWO]}:1. The rack as a "
                        f"whole has {2 * _B[_TWO].up_gbps} Gb/s of uplink, "
                        "the same as one switch alone."
                    ),
                    expert=f"VLTi 2 x 100G: {_B[_TWO].up_gbps}G up, {_R[_TWO]}.",
                ),
            ),
            CatalogOption(
                id=_LINK1,
                name="One QSFP28 per switch",
                summary=f"{_B[_LINK1].up_gbps} Gb/s up per switch: {_R[_LINK1]}:1, on a single pair-link cable.",
                details=L(
                    novice=(
                        "Only one upward port on each switch goes to the "
                        "cable between them. Three are left for the way "
                        f"out, so each switch is {_R[_LINK1]} to 1. The "
                        "catch: the pair now depends on one cable. If it "
                        "fails, the switches can no longer keep in step."
                    ),
                    standard=(
                        "VLTi on one 100 GbE port per switch. Up = (4 - 1) x "
                        f"100 = {_B[_LINK1].up_gbps} Gb/s, {_R[_LINK1]}:1. "
                        "The pair link has no second member. Whether OS10 "
                        "accepts a single-member VLTi was not read for this "
                        "twin."
                    ),
                    expert=f"VLTi 1 x 100G: {_B[_LINK1].up_gbps}G up, {_R[_LINK1]}; single member.",
                ),
            ),
            CatalogOption(
                id=_SFP,
                name="Two SFP28 server ports per switch (to confirm)",
                summary=(
                    f"All four uplinks kept: {_B[_SFP].servers} servers, {_R[_SFP]}:1. "
                    "Not checked against the OS10 VLT guide."
                ),
                details=L(
                    novice=(
                        "The cables between the two switches use two of "
                        "the small server ports on each, so all four upward "
                        "ports still lead out of the rack. The price is two "
                        f"fewer servers per switch: {_B[_SFP].servers}, not "
                        "24. This project has not read Dell's rules on "
                        "whether those ports may carry the pair link, so "
                        "check before building it."
                    ),
                    standard=(
                        "VLTi on two 25 GbE ports per switch. Down = "
                        f"{_B[_SFP].servers} x 25 = {_B[_SFP].down_gbps} "
                        f"Gb/s, up = 4 x 100 = {_B[_SFP].up_gbps}: "
                        f"{_R[_SFP]}:1. The pair link is 50 Gb/s. To "
                        "confirm: the OS10 VLT guide's port rules were not "
                        "read."
                    ),
                    expert=(
                        f"VLTi 2 x 25G (unconfirmed): {_B[_SFP].down_gbps}/"
                        f"{_B[_SFP].up_gbps} = {_R[_SFP]}, {_B[_SFP].servers} hosts."
                    ),
                ),
            ),
            CatalogOption(
                id=_ONE,
                name="No pair: one switch",
                summary=f"All four ports up: {_R[_ONE]}:1, and a reload takes every server down.",
                details=L(
                    novice=(
                        "One switch, no partner, and all four upward ports "
                        f"used for the way out. That gives {_R[_ONE]} to 1, "
                        "the best sum this switch offers a full rack. But "
                        "when the switch restarts for an update, every "
                        "server in the rack is cut off until it is back."
                    ),
                    standard=(
                        f"One S5224F-ON: {_B[_ONE].down_gbps} / "
                        f"{_B[_ONE].up_gbps} = {_R[_ONE]}:1, servers "
                        "single-homed. No pair link and no redundancy: "
                        "every reload is an outage for the rack."
                    ),
                    expert=f"Single ToR: {_R[_ONE]}, no redundancy.",
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="nos",
        name="Network operating system",
        blurb="Dell lists the S5224F-ON under Open Networking: the OS is a separate choice.",
        limits="This twin runs SmartFabric OS10; other open-networking OS options are not modelled",
        region_ids=_SWITCHES,
        options=[
            CatalogOption(
                id="os10",
                name="SmartFabric OS10",
                summary="Dell's network OS; VLT is its two-switch pairing.",
                details=L(
                    novice=(
                        "The software that runs the switch. Dell's own, "
                        "called OS10, can join two switches into a pair "
                        "called VLT, so servers can use a cable to each as "
                        "one connection."
                    ),
                    standard=(
                        "OS10 with VLT (Virtual Link Trunking): two peers "
                        "share one LACP identity, so a server's two cables "
                        "form one bond. The S5448F-ON twin follows a VLT "
                        "pair's formation and upgrade in detail."
                    ),
                    expert="OS10 VLT; see the S5448F-ON twin for domain mechanics.",
                ),
            ),
        ],
    ),
]
