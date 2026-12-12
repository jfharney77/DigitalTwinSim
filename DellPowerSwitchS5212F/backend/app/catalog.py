"""Component catalog for the PowerSwitch S5212F-ON twin — backend data.
Categories map onto the map's regions via ``region_ids`` so the UI can light
where an option lives. Port counts come from Dell's pages read 2026-12-10;
supply, airflow and tandem-tray statements come from Dell's S5200-ON spec
sheet as quoted in DCI-142 (the sheet refused this project's request) and
say so; the pair-link width is a design choice with the twin's arithmetic."""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption

_SWITCHES = ["switch-a", "switch-b"]
_POWER = ["power-a", "power-b"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Switch platform",
        blurb=(
            "One half-width 1RU switch, the smallest in Dell's S5200-ON "
            "25/100GbE family. Two fit side by side in one rack unit."
        ),
        limits="One model: 12 x 25 GbE SFP28 + 3 x 100 GbE QSFP28. Ports are fixed; nothing is added later",
        region_ids=_SWITCHES,
        options=[
            CatalogOption(
                id="s5212f-on",
                name="PowerSwitch S5212F-ON",
                summary="A half-width 25GbE top-of-rack switch whose server ports and uplinks both add to 300 Gb/s.",
                details=L(
                    novice=(
                        "The switch itself. It has twelve ports for servers, "
                        "each 25 gigabits per second, and three ports leading "
                        "up and out, each 100. Twelve times 25 and three times "
                        "100 are both 300, so on its own the switch is never "
                        "the bottleneck between its servers and the rest of "
                        "the network. Engineers call that 1:1 or non-blocking. "
                        "It is half the width of a rack, so two fit in one "
                        "slot."
                    ),
                    standard=(
                        "12 x SFP28 at 25 GbE and 3 x QSFP28 at 100 GbE, "
                        "half-width 1RU (Dell). Oversubscription is the ratio "
                        "of server-facing to uplink capacity: 300 / 300 = 1:1 "
                        "standalone. Dell's comparison page lists a Broadcom "
                        "Trident3-X5, a 32 MB buffer and 906 ns latency."
                    ),
                    expert="12 x 25G + 3 x 100G, TD3-X5, 32 MB, 906 ns; 1.0 standalone.",
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="mounting",
        name="Mounting",
        blurb="A half-width switch needs something to hold it in a full-width rack.",
        limits="Dell's S5200-ON sheet says the S5212F-ON uses a tandem tray (as quoted in DCI-142; unverified here)",
        region_ids=["tray"],
        options=[
            CatalogOption(
                id="tandem-tray",
                name="Tandem tray, two switches per 1U",
                summary="Two S5212F-ON side by side in one rack unit: the usual home for a VLT pair.",
                details=L(
                    novice=(
                        "A shelf the width of the rack that holds two of "
                        "these switches side by side. A pair takes only one "
                        "slot, and either switch can be slid out on its own "
                        "while the other keeps running."
                    ),
                    standard=(
                        "Two half-width switches in one rack unit. Each half "
                        "comes out on its own, which is what makes a "
                        "whole-switch replacement possible while the other "
                        "half keeps forwarding. Statement from the S5200-ON "
                        "sheet as quoted in DCI-142; unverified here."
                    ),
                    expert="2 per 1U; independent removal (unverified, S5200-ON sheet).",
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power-supply",
        name="Power supplies",
        blurb="Two supplies per switch, chosen at order time and fixed after.",
        limits="AC or DC; fixed, so a supply fault replaces the switch (S5200-ON sheet as quoted in DCI-142; unverified). Product page: 100-240 VAC 50/60 Hz",
        region_ids=_POWER,
        options=[
            CatalogOption(
                id="psu-ac",
                name="AC supplies",
                summary="Two AC supplies, 100-240 VAC 50/60 Hz (Dell product page).",
                details=L(
                    novice=(
                        "Power supplies that take ordinary mains electricity, "
                        "the kind from a wall socket or a rack power strip. "
                        "There are two in each switch, but they are built in, "
                        "so if one fails the switch is replaced as a whole."
                    ),
                    standard=(
                        "Two AC supplies at 100-240 VAC (Dell product page). "
                        "Dell's sheet gives 140 W typical and 304 W maximum "
                        "(as quoted in DCI-142; unverified). Fixed: the "
                        "field-replaceable unit is the switch."
                    ),
                    expert="2 x AC, 100-240 VAC; 140 W typ / 304 W max (unverified); fixed.",
                ),
            ),
            CatalogOption(
                id="psu-dc",
                name="DC supplies",
                summary="Two DC supplies for telecom rooms that distribute direct current.",
                details=L(
                    novice=(
                        "Power supplies that take direct current, the kind "
                        "some telephone-company buildings and cell sites use "
                        "from big battery banks. The switch does the same "
                        "job either way; you pick the one that matches the "
                        "room's power."
                    ),
                    standard=(
                        "Two DC supplies, the build for rooms with DC "
                        "distribution (S5200-ON sheet as quoted in DCI-142; "
                        "unverified, and no voltage range is quoted here). "
                        "Fixed, like the AC build."
                    ),
                    expert="2 x DC (range not read); fixed.",
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="airflow",
        name="Airflow direction",
        blurb="Which way air moves through the box, so it matches the rack's cold and hot aisles.",
        limits="Chosen at order time; the fans are fixed, so the direction cannot be changed later (S5200-ON sheet as quoted in DCI-142; unverified)",
        region_ids=_POWER,
        options=[
            CatalogOption(
                id="airflow-io-to-psu",
                name="I/O to PSU",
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
                        "switch ports face the cold aisle. Fixed fans mean "
                        "the direction is a purchase decision."
                    ),
                    expert="Port-side intake. Fixed at order.",
                ),
            ),
            CatalogOption(
                id="airflow-psu-to-io",
                name="PSU to I/O",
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
                    expert="PSU-side intake. Fixed at order.",
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="pair-link",
        name="Pair-link width",
        blurb=(
            "How many of each switch's three QSFP28 ports tie the VLT pair "
            "together. Every port given to the pair link is 100 Gb/s that "
            "no longer leaves the room."
        ),
        limits="A design choice the twin exposes as a control, not Dell guidance. uplink_after_vlt(n) = (3 - n) x 100",
        region_ids=["vlt-link", "uplinks"],
        options=[
            CatalogOption(
                id="vlti-1x100",
                name="One QSFP28 per switch (the twin's default)",
                summary="200 Gb/s up per switch against 300 down: 1.5:1.",
                details=L(
                    novice=(
                        "One of the three upward ports on each switch becomes "
                        "the cable between the two. Each switch keeps two "
                        "ports, 200 gigabits, for the way out, against 300 "
                        "coming in from its servers. That is 1.5 to 1: if "
                        "every server sent out of the room at full speed at "
                        "once, a third of it would have to wait. Most of the "
                        "time servers do not do that."
                    ),
                    standard=(
                        "VLTi on one 100 GbE port per switch. Up = (3 - 1) x "
                        "100 = 200 Gb/s; 300 / 200 = 1.5:1. The pair link "
                        "carries table sync and traffic for any server whose "
                        "link to one switch is down; 100 Gb/s covers four "
                        "such 25 GbE servers at full rate."
                    ),
                    expert="VLTi 1 x 100G: 200G up, 1.5:1.",
                ),
            ),
            CatalogOption(
                id="vlti-2x100",
                name="Two QSFP28 per switch",
                summary="100 Gb/s up per switch against 300 down: 3:1.",
                details=L(
                    novice=(
                        "Two of the three upward ports on each switch go to "
                        "the cable between them, which makes that link "
                        "sturdier and faster but leaves only one port, 100 "
                        "gigabits, for the way out. With 300 coming in from "
                        "the servers that is 3 to 1. Choose it only when the "
                        "servers mostly talk to each other inside the room."
                    ),
                    standard=(
                        "VLTi on two 100 GbE ports per switch: a redundant "
                        "pair link, at the price of (3 - 2) x 100 = 100 Gb/s "
                        "up, 3:1. Sensible only for east-west-heavy rooms."
                    ),
                    expert="VLTi 2 x 100G: 100G up, 3.0.",
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="nos",
        name="Network operating system",
        blurb="Dell lists the S5212F-ON under Open Networking: the OS is a separate choice.",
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
