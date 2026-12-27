"""Use cases for the PowerEdge T160 twin: three invented owners, each a row
of the engine's comparison table (``engine.build_rows``). The owners and
their offices are made up. Every number in ``outcomes`` is the engine's for
that build, pinned by ``tests/test_catalog.py``, and every hour and watt is
illustrative in the way the engine's ``CONSTANTS`` say."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="shop-with-no-it-person",
        title="A shop with one server and nobody who looks after it",
        summary=L(
            standard=(
                "The build the trace follows: a mirrored pair, the default "
                "supply, and a part by courier when something breaks."
            ),
            novice=(
                "The server the simulation follows. A small business buys "
                "one box, puts two disk drives in it so that one can fail "
                "safely, and relies on Dell to send a part when something "
                "else breaks."
            ),
            expert="The traced build: S160 RAID 1, 300 W Bronze, A2, next-business-day part.",
        ),
        narrative=[
            (
                "An invented example: a twelve-person builders' merchant "
                "keeps its stock system and shared files on one T160 under "
                "the counter in the back office. Nobody on the staff looks "
                "after computers. The firm that set it up is forty minutes "
                "away and manages it through iDRAC9."
            ),
            (
                "They made one good decision at order time, which was to buy "
                "two drives and mirror them. When a drive fails in the "
                "trace, nobody in the shop notices, and the only cost is a "
                "planned half hour to change it. They made no decision about "
                "the power supply, because there was none to make inside the "
                "box. When it fails, the shop writes orders on paper for a "
                "day, and the firm forty minutes away cannot see why, since "
                "the management controller went dark with the supply."
            ),
            (
                "The lesson of this build is where its 24.5 hours went. All "
                "but half an hour came from the one part with no spare."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="repair-plan", option_id="next-business-day", qty=1,
                rationale="The default. Nobody thought about it until day 200.",
            ),
            UseCaseItem(
                category_id="power-supply", option_id="psu-300-bronze", qty=1,
                rationale="The shop page's default, and at a 60 W idle it sits on its first published efficiency point.",
            ),
            UseCaseItem(
                category_id="ambient", option_id="a2-standard", qty=1,
                rationale="It was going to live in an office. It ended up in a closet for the summer.",
            ),
            UseCaseItem(
                category_id="fans", option_id="std-fan-only", qty=1,
                rationale="No card, no BOSS, no 2.5-inch drive, so no second fan is required.",
            ),
            UseCaseItem(
                category_id="processor", option_id="xeon-e-2400-55-65w", qty=1,
                rationale="A four-core E-2434 is plenty for a stock system and a file share.",
            ),
            UseCaseItem(
                category_id="memory", option_id="udimm-16", qty=2,
                rationale="32 GB, with two sockets left for later.",
            ),
            UseCaseItem(
                category_id="drives", option_id="sata-35-cabled", qty=2,
                rationale="Two, so that they can be a mirror.",
            ),
            UseCaseItem(
                category_id="storage-controller", option_id="s160-mirror", qty=1,
                rationale="The one redundancy in the build, and it costs no card.",
            ),
            UseCaseItem(
                category_id="boot", option_id="boot-from-data-drives", qty=1,
                rationale="The operating system shares the mirror.",
            ),
            UseCaseItem(
                category_id="management", option_id="idrac9-basic", qty=1,
                rationale="How the firm forty minutes away sees it, while the supply lives.",
            ),
            UseCaseItem(
                category_id="networking", option_id="lom-1gbe", qty=1,
                rationale="The two ports on the board.",
            ),
        ],
        outcomes=[
            Stat(label="Single points of failure", value="2, and 3 while the mirror is degraded"),
            Stat(label="Downtime over the year", value="24.5 hours: 24 unplanned, 0.5 planned (illustrative)"),
            Stat(label="Electricity", value="about 737 kWh a year at the wall (illustrative loads)"),
            Stat(label="Closet afternoon", value="3 °C over the A2 limit"),
        ],
    ),
    UseCase(
        id="branch-closet",
        title="Forty branches, each with a closet",
        summary=(
            "Ordered for where it will really sit: the 45 °C option, the "
            "larger supply, and no BOSS module because that class does not "
            "allow one."
        ),
        narrative=[
            (
                "An invented example: a chain of opticians puts one T160 in "
                "each of forty branches. Experience says the server ends up "
                "in whatever cupboard has a network socket, with the door "
                "shut. So the chain orders the ASHRAE A4 option, rated to "
                "45 °C, and stops pretending the box will stand in "
                "conditioned air."
            ),
            (
                "The option has a price that is not on the invoice. Dell "
                "does not support the BOSS-N1 boot module in an A3 or A4 "
                "environment, or any card above 25 W. So these servers boot "
                "from their mirrored data drives and carry no RAID card. "
                "The 500 W Platinum supply goes in for its efficiency class; "
                "at these loads it saves about 59 kWh a year per branch at "
                "best, since Dell publishes no figure for it below 20% load."
            ),
            (
                "On the closet afternoon of the trace this build has 7 °C in "
                "hand where the standard build is 3 °C over. Its supply "
                "still fails on day 200, and with a part by next business "
                "day each branch loses the same 24 hours. Across forty "
                "branches that is the argument for the next use case."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="repair-plan", option_id="next-business-day", qty=40,
                rationale="Unchanged from the shop, which is the weak point of this build.",
            ),
            UseCaseItem(
                category_id="power-supply", option_id="psu-500-platinum", qty=40,
                rationale="Platinum class; the saving is small and partly unpublished.",
            ),
            UseCaseItem(
                category_id="ambient", option_id="a4-45c", qty=40,
                rationale="The closet reaches 38 °C in the trace. A4 allows 45 °C.",
            ),
            UseCaseItem(
                category_id="fans", option_id="std-fan-only", qty=40,
                rationale="No card and no BOSS, so the standard fan is the whole cooling system.",
            ),
            UseCaseItem(
                category_id="processor", option_id="xeon-e-2400-55-65w", qty=40,
                rationale="A 55 W part keeps the heat in the closet down.",
            ),
            UseCaseItem(
                category_id="memory", option_id="udimm-16", qty=80,
                rationale="Two modules per branch.",
            ),
            UseCaseItem(
                category_id="drives", option_id="sata-35-cabled", qty=80,
                rationale="Two per branch, mirrored.",
            ),
            UseCaseItem(
                category_id="storage-controller", option_id="s160-mirror", qty=40,
                rationale="Software RAID needs no card, and a card above 25 W would not be supported here.",
            ),
            UseCaseItem(
                category_id="boot", option_id="boot-from-data-drives", qty=40,
                rationale="BOSS-N1 is not supported in A4, so the mirror carries the operating system.",
            ),
            UseCaseItem(
                category_id="management", option_id="idrac9-enterprise", qty=40,
                rationale="Forty sites and no staff at any of them.",
            ),
        ],
        outcomes=[
            Stat(label="Closet afternoon", value="7 °C inside the A4 limit"),
            Stat(label="Single points of failure", value="2 per branch"),
            Stat(label="Downtime over the year", value="24.5 hours per branch (illustrative)"),
            Stat(label="Electricity", value="about 678 kWh a year per branch, a best case"),
        ],
    ),
    UseCase(
        id="clinic-with-a-spare-on-the-shelf",
        title="A clinic that doubled everything it could",
        summary=(
            "BOSS-N1, a data mirror, the larger supply and a spare supply in "
            "a cupboard. The count still reads two; the outage is an hour."
        ),
        narrative=[
            (
                "An invented example: a veterinary clinic cannot take "
                "appointments without its server and decides to spend on "
                "resilience. It buys the BOSS-N1 module so the operating "
                "system has its own mirrored pair, mirrors the data drives, "
                "and orders the PCIe fan that Dell requires with BOSS."
            ),
            (
                "Then it reaches the part it cannot double. Dell lists one "
                "cabled supply for the T160 and no redundant option. So the "
                "clinic buys a second supply anyway and keeps it in the "
                "cupboard with a screwdriver, and the practice manager "
                "watches the procedure once. On day 200 the outage is the "
                "hour it takes to fit, not the day it takes to arrive."
            ),
            (
                "The hero counter reads two for this build as it does for "
                "the shop's. What changed is the other ledger: 1.5 hours "
                "down in the year against 24.5. A spare beside the box is "
                "worth nearly as much as a spare inside it, as long as "
                "someone is there to fit it. The clinic keeps the server in "
                "an air-conditioned room, because the BOSS module rules out "
                "the hot-room options."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="repair-plan", option_id="spare-psu-on-shelf", qty=1,
                rationale="The one spare that cannot go inside the chassis goes beside it.",
            ),
            UseCaseItem(
                category_id="power-supply", option_id="psu-500-platinum", qty=2,
                rationale="One fitted, one on the shelf.",
            ),
            UseCaseItem(
                category_id="ambient", option_id="a2-standard", qty=1,
                rationale="BOSS-N1 is supported only in the standard class.",
            ),
            UseCaseItem(
                category_id="fans", option_id="pcie-fan", qty=1,
                rationale="Required with the BOSS module.",
            ),
            UseCaseItem(
                category_id="processor", option_id="xeon-e-2400-55-65w", qty=1,
                rationale="A six-core E-2436 for the practice system.",
            ),
            UseCaseItem(
                category_id="memory", option_id="udimm-32", qty=2,
                rationale="64 GB.",
            ),
            UseCaseItem(
                category_id="drives", option_id="sata-35-cabled", qty=2,
                rationale="Mirrored data.",
            ),
            UseCaseItem(
                category_id="storage-controller", option_id="s160-mirror", qty=1,
                rationale="The data mirror.",
            ),
            UseCaseItem(
                category_id="boot", option_id="boss-n1", qty=1,
                rationale="The operating system on its own mirrored pair of M.2 SSDs.",
            ),
            UseCaseItem(
                category_id="management", option_id="idrac9-enterprise", qty=1,
                rationale="So the supplier can watch it between visits.",
            ),
        ],
        outcomes=[
            Stat(label="Single points of failure", value="2: the supply and the processor"),
            Stat(label="Downtime over the year", value="1.5 hours: 1 unplanned, 0.5 planned (illustrative)"),
            Stat(label="Electricity", value="about 678 kWh a year, a best case"),
            Stat(label="Closet afternoon", value="not applicable: this build stays in a cool room"),
        ],
    ),
]
