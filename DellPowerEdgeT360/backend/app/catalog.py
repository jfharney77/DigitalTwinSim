"""What a T360 can be ordered with, from the PowerEdge T360 Technical Guide
(Rev. A03, April 2024, mirrored copy). The first category is the room, because
it decides which of the others make sense. Text in every option is the twin's
summary of the guide; where it judges, it says so."""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption


def _o(oid: str, name: str, summary: str, details: str) -> CatalogOption:
    return CatalogOption(id=oid, name=name, summary=summary, details=details)


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="placement", name="Where it stands", region_ids=["room-intake", "room-exhaust", "wall-outlet"],
        blurb=L(
            standard="A tower is configured twice: as parts, and as a place to stand.",
            novice="Before choosing parts, decide where the server will stand, because that limits what may go in it.",
            expert="Room first; parts follow.",
        ),
        limits="Dell's five acoustical categories; 10-35 °C in ASHRAE A2.",
        options=[
            _o("beside-a-desk", "On or beside a desk", "Categories 1 and 2.", "A build at or under 4.7 bels idle and 5.0 working may sit on a desk; 5.1 and 5.4 on the floor beside a person. Every tested build without the card qualifies for the desk, by the twin's placing."),
            _o("closet-or-shared-space", "Closet or shared space", "Category 3.", "A ventilated closet or open-plan corner, away from any one person: up to 5.5 bels idle and 5.8 working."),
            _o("equipment-room", "Equipment room", "Categories 4 and 5.", "A room people visit and do not sit in. The GPU build needs it: category 5 uncapped, category 4 with power capping."),
        ],
    ),
    CatalogCategory(
        id="processor", name="Processor", region_ids=["cpu"],
        blurb="One socket. A 95 W part takes a high-performance heat sink.",
        limits="One Intel Xeon E-2400 (up to 8 cores, 95 W) or Pentium G7400/G7400T.",
        options=[
            _o("e-2400-65w", "Xeon E-2400, 65 W", "The processor of Dell's three quieter tested builds.", "For example the E-2436, six cores. Standard heat sink and standard fan."),
            _o("e-2400-95w", "Xeon E-2400, 95 W", "The processor of the two Feature Rich builds.", "E-2486 or E-2488, six or eight cores. High-performance heat sink with the standard fan (Table 46)."),
            _o("pentium-g7400", "Pentium G7400 or G7400T", "Two cores, 46 W or 35 W.", "The entry processor. Not part of any build Dell published acoustics for."),
        ],
    ),
    CatalogCategory(
        id="memory", name="Memory", region_ids=["dimm-1", "dimm-2", "dimm-3", "dimm-4"],
        blurb="Four DDR5 ECC UDIMM slots.",
        limits="128 GB at most; 4400 MT/s with one module per channel.",
        options=[
            _o("udimm-16", "16 GB module", "One rank.", "Runs at 4400 MT/s with one per channel, 4000 MT/s with two."),
            _o("udimm-32", "32 GB module", "Two ranks.", "Runs at 4400 MT/s with one per channel, 3600 MT/s with two."),
        ],
    ),
    CatalogCategory(
        id="storage", name="Drives and controller", region_ids=["drive-bay", "slot-1"],
        blurb="Front drives and the card or software that runs them.",
        limits="Up to 8 x 3.5-inch SAS or SATA; 4 x 3.5-inch SATA version.",
        options=[
            _o("sata-hdd-2tb", "2 TB SATA hard drive", "The drive of Dell's quieter builds.", "3.5-inch, 7,200 rpm."),
            _o("sas-25", "600 GB 2.5-inch SAS", "Eight of them make the Max Storage build.", "Fitted in adapters in the 3.5-inch bay."),
            _o("perc-h355", "PERC H355", "Entry RAID controller.", "PERC is Dell's RAID controller family: it combines drives so that one can fail without data loss."),
            _o("perc-h755", "PERC H755", "Performance RAID controller.", "Used in both Feature Rich builds."),
        ],
    ),
    CatalogCategory(
        id="cards", name="Cards", region_ids=["slot-1", "slot-2", "slot-3", "slot-4", "fan-card"],
        blurb=L(
            standard="Four slots, none hot-swap. One card changes which room the server can live in.",
            novice="Extra parts go in four slots. One of them, a graphics card, changes where the server can stand.",
            expert="4 PCIe; A2 moves category 1 to 5.",
        ),
        limits="Slots 1 x8 Gen4, 2 x16 Gen5, 3 x1 Gen4, 4 x8 Gen4, all full height, half length.",
        options=[
            _o("nvidia-a2", "NVIDIA A2, 60 W", "The one supported GPU.", "Single width, slot 2, with the HPR PCI fan and shroud. 7.5 bels working, category 5; with power capping, which limits GPU performance by up to 20%, 5.9 bels, category 4. Not supported under ASHRAE A3 or A4. Dell does not recommend it for an acoustically sensitive room."),
            _o("nic-1gbe", "1 GbE network card", "In the two Feature Rich builds.", "Beyond the two ports on the board."),
            _o("nic-10gbe", "10 GbE network card", "Two or four ports, Intel or Broadcom.", "A Broadcom 10 GbE card with a card over 25 W or BOSS is among the cases Table 46's note names for the card fan."),
        ],
    ),
    CatalogCategory(
        id="power", name="Power supplies", region_ids=["psu-1", "psu-2"],
        blurb="The office socket rules one of them out.",
        limits="The 700 W Titanium has no 100-120 V rating.",
        options=[
            _o("psu-450", "450 W Platinum, cabled", "Single, not redundant.", "450 W at low and high line; up to 6.5 A in."),
            _o("psu-600", "600 W Platinum, hot-swap", "1+1 redundant.", "600 W at low and high line; up to 7.1 A in."),
            _o("psu-700", "700 W Titanium, hot-swap", "200-240 V or HVDC only.", "Not available at low line, so it cannot run from a 120 V office socket."),
        ],
    ),
]
