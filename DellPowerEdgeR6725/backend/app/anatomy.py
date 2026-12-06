"""Server-anatomy data: the Dell PowerEdge R6725, drawn as a block map.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. The drawing is a
logical top view, not a photograph of the board: favor a correct mental
model over millimetres (project scope guardrail).

Read it bottom to top, the way the air goes. The front of the server is the
bottom edge: the drive bays, where room air comes in. Behind them the fan
wall spans the whole width, so every bit of air passes through it. Then the
row that makes the heat: two processors, each with its memory beside it and,
drawn directly on it, the thing that takes its heat away, which is a heat
sink on an air build and a DLC module on a liquid one. Above that row a
single band crosses the chassis: the coolant tubes, the only way liquid gets
from a cold plate to the rear, and present only on DLC builds. The top edge
is the rear: supplies, riser slots, boot module, network card, management.

Geometry lessons, all pinned by tests: each cooler sits directly on its own
processor with nothing between; the fan wall lies between the front bays and
everything that makes heat, and is as wide as all of it; the coolant band
lies between the coolers and the rear and covers both coolers; the DIMM
banks are twins.
"""

from __future__ import annotations

from .engine import (
    CHANNELS_PER_SOCKET,
    CHASSIS_HEIGHT_M,
    CHASSIS_WIDTH_M,
    DIMM_SLOTS,
    SOCKETS,
)
from .leveling import L
from .matrix import MANUAL_PDF_URL, MANUAL_URL, STORE_HEATSINK_LINE_WATTS, STORE_URL
from .models import ServerAnatomy, ServerRegion, SourceLink, Stat

__all__ = [
    "ANATOMY", "COOLING_INTRO", "COOLING_INTRO_TITLE", "CHANNELS_PER_SOCKET",
    "DIMM_SLOTS", "SOCKETS",
]



def _cooler(n: int, x: float) -> ServerRegion:
    return ServerRegion(
        id=f"cooler-cpu{n}", kind="coldplate", label="Heat sink or DLC module",
        x=x, y=18, w=22, h=7,
        description=L(
            novice=(
                f"This is whatever sits on top of processor {n} to take its heat "
                f"away, and it is the part this twin is about. On most orders it is "
                f"a heat sink: a block of thin metal fins that the fans blow air "
                f"through. On some orders Dell's table says air is not enough. Then "
                f"a DLC module sits here instead. DLC means direct liquid cooling: a "
                f"metal plate with liquid flowing through it, two tubes that lead to "
                f"the back of the server, and a sensor that watches for leaks. You "
                f"do not pick between them freely. The processor you pick, together "
                f"with the drive layout, decides which one you get."
            ),
            standard=(
                f"What sits on processor {n}: a heat sink on an air-cooled order, a "
                f"DLC (direct liquid cooling) module on a liquid-cooled one. Dell's "
                f"manual lists one T-type heat sink that supports all TDPs, and a "
                f"DLC module with its own leak sensor cabled to the board and tubes "
                f"routed to the rear. Which of the two is fitted is not a free "
                f"option: the thermal restriction matrix decides it from the "
                f"processor and the drive chassis."
            ),
            expert=(
                f"CPU {n} cooler: T-type heat sink, or a DLC module (cold plate, leak "
                f"sensor, tubes to the rear) where Table 37 reads Require DLC."
            ),
        ),
    )


def _cpu(n: int, x: float) -> ServerRegion:
    return ServerRegion(
        id=f"cpu{n}", kind="cpu", label=f"EPYC 9005 · CPU {n}",
        x=x, y=25, w=22, h=13,
        description=L(
            novice=(
                f"Processor {n}, one of two. A processor does the computing, and "
                f"almost all the electricity it uses comes back out as heat. Dell "
                f"sells this server with AMD EPYC 9005 processors that give off "
                f"anything from 125 to 500 watts each when working flat out. That "
                f"figure is called TDP, thermal design power. A 500 watt processor "
                f"can have up to 192 cores, which are the units that do the work, "
                f"but it also puts four times the heat of a 125 watt one into the "
                f"same thin box."
            ),
            standard=(
                f"Processor {n} of two: a 5th-generation AMD EPYC 9005, up to 192 "
                f"Zen 5 cores. Dell's store lists parts from 125 W to 500 W TDP for "
                f"this server. TDP (thermal design power) is the heat the cooling "
                f"must remove at full load, and it is the number Dell's thermal "
                f"tables are written against."
            ),
            expert=f"CPU {n}: EPYC 9005, up to 192 cores, 125 to 500 W TDP on Dell's list.",
        ),
    )


def _dimms(n: int, x: float) -> ServerRegion:
    return ServerRegion(
        id=f"dimms-cpu{n}", kind="dimm", label="12 DDR5 DIMMs",
        x=x, y=18, w=20, h=20,
        description=L(
            novice=(
                f"The memory for processor {n}: twelve slots, each holding one "
                f"memory module, called a DIMM. Each processor has twelve lanes to "
                f"memory, called channels, and this server gives every channel "
                f"exactly one slot, so there are 24 slots in all. Memory makes heat "
                f"too, and it is always cooled by air, even on a build where the "
                f"processors are cooled by liquid. That is one reason the fans "
                f"never go away."
            ),
            standard=(
                f"Processor {n}'s twelve DDR5 RDIMM slots, one per memory channel "
                f"(one DIMM per channel, up to 6,400 MT/s). The manual lists "
                f"modules from 16 GB to 256 GB. DIMMs are air-cooled on every "
                f"build, DLC included, and in the hotter ASHRAE classes Dell does "
                f"not support modules of 64 GB or more."
            ),
            expert=f"CPU {n} DIMM bank: 12 slots at 1DPC, DDR5-6400, air-cooled on every build.",
        ),
    )


ANATOMY = ServerAnatomy(
    id="poweredge-r6725",
    name="Dell PowerEdge R6725 · 1U two-socket server",
    vendor="Dell Technologies + AMD",
    form_factor="1U rack server, two sockets",
    generation="17th-generation PowerEdge, AMD EPYC 9005",
    year=2025,
    width=100,
    height=62,
    overview=L(
        novice=(
            "This is a server: a computer built to live in a rack in a data "
            "center. It is one rack unit tall, which is about 43 millimetres, "
            "the thinnest standard size, and it holds two large processors. "
            "Every watt of electricity a processor uses turns into heat, and "
            "that heat has to be carried out of the box or the processor will "
            "overheat. The usual way is air: fans at the front push room air "
            "over metal fins on the processors and out of the back. A thin "
            "server has small fans and a small opening for air, so there is a "
            "limit to how much heat air can carry out of it. Dell sells this "
            "server with processors from 125 watts to 500 watts each. For "
            "each processor, in each version of the server, Dell's manual "
            "has a table that says what cooling is needed. For the cooler "
            "processors it names a type of fan. For the hottest ones in some "
            "versions it says Require DLC, which means liquid: a plate with "
            "liquid running through it sits on each processor and tubes "
            "carry the heat out of the back. So when you choose the "
            "processor you are also choosing how the box is cooled, and "
            "sometimes what your building has to supply. This twin follows "
            "one order from that choice to a running server and shows where "
            "every watt of heat goes."
        ),
        standard=(
            "The Dell PowerEdge R6725 is a 1U two-socket server on AMD EPYC "
            "9005: up to 192 cores per socket, 24 DDR5 DIMM slots at one DIMM "
            "per channel, and processors from 125 W to 500 W TDP on Dell's "
            "list. The one idea here is that in 1U the processor choice is "
            "also the cooling choice. Dell's thermal restriction matrix has "
            "a row for each processor and a column for each drive chassis, "
            "and each cell names a fan type (Standard, HPR Silver or HPR "
            "Platinum), sometimes with a 30 °C inlet mark, or reads Require "
            "DLC. In the 10 x 2.5-inch chassis the ladder is plain: the "
            "125 W and 200 W parts take the Standard fan, 280 W takes HPR "
            "Silver, most parts from 320 W to 400 W take HPR Silver with "
            "the inlet held to 30 °C, and the two 500 W parts require direct "
            "liquid cooling. The answer belongs to the processor and the "
            "chassis together: the same 500 W parts are supported on air, "
            "at 30 °C with the HPR Platinum fan, in four of the eight "
            "chassis columns. The twin walks one order from the pick to the "
            "verdict and then runs it, with heat to liquid plus heat to air "
            "equal to the draw on every step. The verdicts are "
            "transcriptions of Dell's manual (Rev. A06). The watts of "
            "everything that is not a processor, the airflow sizing and the "
            "assumption that a cold plate takes all of its processor's heat "
            "are the twin's, and are labelled so. Dell's own two tables "
            "disagree in a few cells; the twin follows the matrix and lists "
            "the disagreements in VERIFICATION.md."
        ),
        expert=(
            "R6725: 1U, 2x EPYC 9005 (125 to 500 W TDP), 24 DIMMs at 1DPC. "
            "Table 37 (ISM Rev. A06) maps CPU x chassis to a fan tier, a "
            "30 °C mark, or Require DLC; A3 and A4 limits come from the air "
            "tables. Asserted: liquid + air = system watts every step; DLC "
            "iff the matrix says so. Non-CPU watts, the 20 K rise and 100% "
            "plate capture are illustrative."
        ),
    ),
    regions=[
        ServerRegion(
            id="psus", kind="power", label="Two hot-plug power supplies",
            x=4, y=3, w=20, h=7,
            description=L(
                novice=(
                    "Two power supplies turn the electricity from the wall into "
                    "the kind the server's parts use. There are two so that the "
                    "server keeps running if one fails or is pulled out. They "
                    "slide out of the back without tools. Dell's UK shop offers "
                    "800, 1,100 and 1,500 watt supplies for this server. A "
                    "server with two 500 watt processors needs the big ones."
                ),
                standard=(
                    "Two redundant hot-plug supplies at the rear, 60 mm wide. "
                    "Dell's UK store lists 800 W, 1,100 W and 1,500 W AC units "
                    "and a 1,400 W -48 V DC unit; the manual also lists an "
                    "1,800 W unit it marks as not available at launch. On 100 "
                    "to 120 V input the 1,100 W and 1,500 W units are derated "
                    "to 1,050 W each."
                ),
                expert="2 hot-plug PSUs: 800, 1,100, 1,500 W AC or 1,400 W -48 V DC on the UK store.",
            ),
        ),
        ServerRegion(
            id="risers", kind="riser", label="PCIe Gen5 riser slots",
            x=26, y=3, w=22, h=7,
            description=L(
                novice=(
                    "Slots for plug-in cards, reached from the back of the "
                    "server. A card adds something the server does not have "
                    "built in, such as extra network ports or a small graphics "
                    "processor. This server takes up to three of them. Cards "
                    "make heat as well, and they sit at the back where the air "
                    "has already been warmed by the processors, which is why "
                    "Dell limits them in hot rooms."
                ),
                standard=(
                    "Up to three PCIe Gen5 x16 slots on risers at the rear. "
                    "Dell's store offers riser configurations with two or "
                    "three low-profile slots, and the manual supports up to "
                    "three 75 W single-width GPUs. In ASHRAE A3 and A4 the "
                    "air tables rule out GPUs and any card over 25 W."
                ),
                expert="Up to 3 PCIe Gen5 x16 slots; up to 3x 75 W single-width GPUs; none at A3 or A4.",
            ),
        ),
        ServerRegion(
            id="boss", kind="boot", label="BOSS-N1",
            x=50, y=3, w=12, h=7,
            description=L(
                novice=(
                    "A small module that holds the drives the server starts up "
                    "from, kept separate from the drives at the front that hold "
                    "the data. It can be pulled out of the back of the server. "
                    "In the hottest class of room Dell does not support it."
                ),
                standard=(
                    "BOSS-N1 DC-MHS, Dell's boot-optimized storage module, in a "
                    "rear slot of its own so the front bays stay free for data. "
                    "Not supported at ASHRAE A4."
                ),
                expert="BOSS-N1 DC-MHS boot module, rear slot; unsupported at A4.",
            ),
        ),
        ServerRegion(
            id="ocp-nic", kind="network", label="OCP NIC 3.0",
            x=64, y=3, w=14, h=7,
            description=L(
                novice=(
                    "The network card: the server's connection to everything "
                    "else. It follows a shared standard called OCP 3.0, so it "
                    "slides in from the back without opening the lid. In hot "
                    "rooms Dell asks for cables or optics that can stand 85 °C, "
                    "and in the hottest class it does not support the card at "
                    "all."
                ),
                standard=(
                    "An OCP NIC 3.0 card at the rear. At ASHRAE A3 Dell "
                    "requires 85 °C active optics or DAC cables on it; at A4 "
                    "OCP cards are not supported."
                ),
                expert="OCP NIC 3.0; 85 °C optics or DAC at A3, unsupported at A4.",
            ),
        ),
        ServerRegion(
            id="idrac", kind="management", label="DC-SCM · iDRAC",
            x=80, y=3, w=16, h=7,
            description=L(
                novice=(
                    "A small computer inside the server that looks after the "
                    "server itself. It is called iDRAC and it lives on a card "
                    "at the back. It wakes as soon as the power cords go in, "
                    "before the main processors, and lets a person far away "
                    "watch temperatures and fan speeds and switch the server "
                    "on."
                ),
                standard=(
                    "The Datacenter-Secure Control Module (DC-SCM) carries "
                    "iDRAC, the baseboard management controller, and the "
                    "dedicated 1 GbE management port. It runs on standby power "
                    "before the host. Dell's store sells iDRAC10 in Core, "
                    "Enterprise and Datacenter tiers."
                ),
                expert="DC-SCM with iDRAC10 and the dedicated BMC port; up on standby.",
            ),
        ),
        ServerRegion(
            id="coolant-tubes", kind="coolant", label="Coolant tubes to the rear · DLC builds only",
            x=4, y=12, w=92, h=4,
            description=L(
                novice=(
                    "These tubes exist only on a liquid-cooled build. Cool "
                    "liquid comes into the server from the rack through one "
                    "tube, runs through the plate on each processor, picks up "
                    "the heat, and leaves through another tube. Dell's manual "
                    "says the only liquid it allows is a mix called PG25. On "
                    "an air-cooled build this band is empty, and the map draws "
                    "it faintly to show that."
                ),
                standard=(
                    "Present only on DLC builds: tubes routed from the DLC "
                    "modules to the rear of the chassis. Per Dell's manual, "
                    "cold coolant flows into the system through one tube and "
                    "hot coolant leaves through another, and the only "
                    "authorized coolant is PG25. Drawn ghosted on an air "
                    "build."
                ),
                expert="DLC only: coolant in and out at the rear, PG25. Ghosted on air builds.",
            ),
        ),
        _cooler(1, 4),
        _cpu(1, 4),
        _dimms(1, 28),
        _cooler(2, 52),
        _cpu(2, 52),
        _dimms(2, 76),
        ServerRegion(
            id="fans", kind="cooling", label="Four dual-fan modules",
            x=4, y=41, w=92, h=6,
            description=L(
                novice=(
                    "A wall of fans across the whole width of the server. They "
                    "pull room air in through the front and push it over "
                    "everything behind them and out of the back. A server this "
                    "thin can only fit small fans, so to move a lot of air they "
                    "have to spin very fast. Dell makes three strengths for "
                    "this server, called Standard, HPR Silver and HPR Platinum, "
                    "and its table tells you which one a given processor needs. "
                    "The fans stay even on a liquid-cooled build, because the "
                    "memory, drives and cards still need air."
                ),
                standard=(
                    "Up to four sets of hot-swappable fans, each a dual-fan "
                    "module, in one of three types: Standard (STD), "
                    "high-performance Silver (HPR SLVR) and high-performance "
                    "Platinum (HPR PLTM). The thermal restriction matrix names "
                    "the type each processor needs in each chassis. The fans "
                    "turn at low speed even in standby, and they stay on DLC "
                    "builds to cool everything that is not a processor."
                ),
                expert="4 dual-fan modules, STD / HPR Silver / HPR Platinum per Table 37; present on DLC builds.",
            ),
        ),
        ServerRegion(
            id="drives", kind="storage", label="Front drive bays · eight layouts",
            x=4, y=50, w=92, h=8,
            description=L(
                novice=(
                    "The front of the server, where the drives that hold data "
                    "slide in, and where the room's air comes in. Dell builds "
                    "this server with several different drive layouts, from "
                    "none at all to 20 small fast drives. The layout matters "
                    "for cooling because the drives stand in the way of the "
                    "air and warm it before it reaches the processors. That is "
                    "why Dell's table has a separate column for each layout, "
                    "and why the same processor can need liquid in one layout "
                    "and not in another."
                ),
                standard=(
                    "The front bays, and the air inlet. The manual lists no "
                    "backplane, 4 x 3.5-inch, 8 x 2.5-inch, 10 x 2.5-inch, and "
                    "8, 16 or 20 EDSFF E3.S NVMe drives (the last with two more "
                    "at the rear). The chassis is a column of the thermal "
                    "restriction matrix: the 500 W processors require DLC in "
                    "the 4 x 3.5-inch, 10 x 2.5-inch and 20 x E3.S chassis and "
                    "in one of the two 8 x 2.5-inch columns, and are supported "
                    "on air at 30 °C in the other four."
                ),
                expert="Front bays and inlet: 0 to 20 drives in eight matrix columns; the column changes the verdict.",
            ),
        ),
    ],
    stats=[
        Stat(label="Form factor", value=f"1U, {CHASSIS_HEIGHT_M * 1000:.1f} mm tall and {CHASSIS_WIDTH_M * 1000:.0f} mm wide"),
        Stat(label="Processors", value=f"{SOCKETS}x AMD EPYC 9005, up to 192 cores each; 125 W to 500 W TDP on Dell's UK store"),
        Stat(label="Memory", value=f"{DIMM_SLOTS} DDR5 RDIMM slots, one DIMM per channel, 6,400 MT/s; modules from 16 GB to 256 GB"),
        Stat(label="Cooling", value="Up to four dual-fan modules (Standard, HPR Silver or HPR Platinum); optional direct liquid cooling"),
        Stat(label="Heat sink on the store", value=f"Labelled for processors of {STORE_HEATSINK_LINE_WATTS} W or less (Dell UK configurator)"),
        Stat(label="Liquid", value="Table 37: required for the 500 W processors in four of eight chassis columns, and for 320 W to 400 W in the 4 x 3.5-inch chassis"),
        Stat(label="Inlet air", value="ASHRAE A2 10 to 35 °C, A3 5 to 40 °C, A4 5 to 45 °C at or below 900 m; less 1 °C per 300 m above"),
        Stat(label="Drives", value="No backplane, 4 x 3.5-inch, 8 or 10 x 2.5-inch, or 8, 16 or 20 E3.S NVMe plus 2 at the rear"),
        Stat(label="Expansion", value="Up to three PCIe Gen5 x16 slots; up to three 75 W single-width GPUs; OCP NIC 3.0"),
        Stat(label="Power", value="Two hot-plug supplies: 800 W, 1,100 W or 1,500 W AC, or 1,400 W -48 V DC"),
        Stat(label="Management", value="iDRAC10 on a DC-SCM card"),
        Stat(label="The twin's build", value="Illustrative: 24 x 64 GB DIMMs at 6 W each, 120 W for fans, board and cards, a 20 K air rise"),
        Stat(label="Availability", value="On sale: Dell's UK store, 2026-12-05, from £26,926.21 including VAT"),
    ],
    sources=[
        SourceLink(
            label=(
                "Dell PowerEdge R6725 Installation and Service Manual, online (Rev. A06): "
                "system configurations, chassis dimensions (Table 12), memory, PSU, cooling "
                "fan and environmental specifications, the thermal restriction matrix "
                "(Table 37) and the thermal air restrictions (Tables 38 to 44)"
            ),
            url=MANUAL_URL,
        ),
        SourceLink(
            label="Dell UK store: PowerEdge R6725 configurator (processors, heat sink, fans, ASHRAE classes, supplies)",
            url=STORE_URL,
        ),
        SourceLink(
            label=(
                "Copy of the manual's Rev. A06 PDF (November 2025) the table cells were "
                "transcribed from; a third-party mirror, not dell.com"
            ),
            url=MANUAL_PDF_URL,
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
COOLING_INTRO_TITLE = L(
    novice="Pick a processor, and find out whether the server needs liquid",
    standard="The processor you pick is the cooling you pick",
    expert="R6725: CPU pick, matrix verdict, heat split",
)

COOLING_INTRO = L(
    novice=(
        "Follow one order for a very thin server. Two processors are picked. "
        "Dell's table then says how they must be cooled: with a certain type "
        "of fan, or with liquid. The room the server will live in is checked. "
        "Then the server is switched on and put to work, and you can watch "
        "where every watt of heat goes: into liquid, or into air. The two "
        "always add up to what the server draws. Change the processor below "
        "and the answer changes with it."
    ),
    standard=(
        "One order, from configurator to steady state. Two EPYC 9005 "
        "processors are picked; Dell's thermal restriction matrix answers "
        "with a fan type, a 30 °C inlet mark, or Require DLC; the ASHRAE "
        "class is applied; then the box powers on and ramps to TDP. Heat to "
        "liquid plus heat to air equals the draw on every step. The default "
        "order is two 500 W EPYC 9755 in the 10 x 2.5-inch chassis, which "
        "requires liquid. Pick another processor and the same chassis "
        "answers differently. Verdicts are Dell's; the watts of everything "
        "but the processors, and the airflow, are illustrative."
    ),
    expert=(
        "Pick, Table 37 verdict, ASHRAE class, power-on, load, steady. "
        "Liquid + air = draw throughout. Default: 2x 9755 in 10 x 2.5-inch, "
        "DLC required."
    ),
)
