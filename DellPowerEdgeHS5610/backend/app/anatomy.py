"""Server-anatomy data: the Dell PowerEdge HS5610, drawn as a block map
between its two aisles.

The layout is data: regions in a normalized space the frontend renders as
SVG. It is a logical top view, not a photograph of the board.

Read it from the top to the bottom. The top strip is the **hot aisle**,
where every server's exhaust goes; the bottom strip is the **cold aisle**,
where the supply air and the technician normally are. Between them, rear to
front: the rear row (the two power supplies, the blind-mate rail brackets at
either side, risers, OCP card, BMC, BOSS-N1 and rear bays), then the two
processors with their sixteen DIMM slots, the fan wall, and the front bays.

The aisles are regions so that the trace can light where the technician
stands. The rail brackets belong to the cold-aisle-service build only; the
rear-I/O build has no brackets, and the description says so.
"""

from __future__ import annotations

from .engine import INLET_C, hot_aisle_floor_c
from .leveling import L
from .models import ServerAnatomy, ServerRegion, SourceLink, Stat

__all__ = ["ANATOMY", "SERVICE_INTRO", "SERVICE_INTRO_TITLE", "DIMM_IDS", "dimm_id"]

WIDTH = 112.0
HEIGHT = 66.0

PRODUCT = "https://www.dell.com/en-us/shop/ipovw/poweredge-hs5610"
RAILS = "https://www.dell.com/en-us/infohub/articles/dell-poweredge-hs5610-cold-aisle-service-blind-mate-rail-kit"
OSM = "https://www.dell.com/support/manuals/en-ca/open-server-manager/open_server_manager_2.0/url-support"

# --- The DIMM field: eight slots per processor, four either side ----------
DIMM_W = 2.6
DIMM_GAP = 0.6
DIMM_Y = 18.0
DIMM_H = 24.0
CPU_W = 14.0
_BANK = 4 * DIMM_W + 3 * DIMM_GAP           # 12.2
_GROUP = 2 * _BANK + 2 * 1.0 + CPU_W         # 40.4
_X0 = (WIDTH - (2 * _GROUP + 6.0)) / 2       # 12.6


def dimm_id(socket: str, n: int) -> str:
    """Region id of DIMM slot <socket><n>, e.g. dimm-a1."""
    return f"dimm-{socket.lower()}{n}"


def _dimm(socket: str, n: int, x: float) -> ServerRegion:
    cpu = "1" if socket == "A" else "2"
    return ServerRegion(
        id=dimm_id(socket, n),
        kind="dimm",
        label=f"{socket}{n}",
        x=round(x, 2), y=DIMM_Y, w=DIMM_W, h=DIMM_H,
        description=L(
            novice=(
                f"Memory slot {socket}{n}, one of the eight beside processor "
                f"{cpu}. The server has sixteen in all. Changing a memory "
                f"stick means switching the server off and taking it out of "
                f"the rack, in either build."
            ),
            standard=(
                f"DDR5 RDIMM slot {socket}{n}, on processor {cpu}. Dell lists "
                f"16 slots, up to 5,600 MT/s and 2 TB. A DIMM is not "
                f"hot-swappable: the swap in the trace powers the server "
                f"down in both builds."
            ),
            expert=f"{socket}{n}: CPU{cpu} DDR5 RDIMM slot (16 total, 5,600 MT/s, 2 TB max).",
        ),
    )


def _socket_regions(socket: str, x0: float) -> list[ServerRegion]:
    regions = [_dimm(socket, n + 1, x0 + n * (DIMM_W + DIMM_GAP)) for n in range(4)]
    cpu_x = x0 + _BANK + 1.0
    cpu = "1" if socket == "A" else "2"
    regions.append(
        ServerRegion(
            id=f"cpu-{cpu}", kind="cpu", label=f"CPU {cpu}",
            x=round(cpu_x, 2), y=DIMM_Y + 5, w=CPU_W, h=DIMM_H - 10,
            description=L(
                novice=(
                    f"Processor {cpu}, one of two: the chips that do the "
                    f"computing. Dell offers 4th and 5th generation Intel "
                    f"Xeon Scalable processors here, with up to 32 cores "
                    f"each. Its heat goes out of the back of the server, "
                    f"into the hot aisle."
                ),
                standard=(
                    f"Processor {cpu}: 4th or 5th Gen Intel Xeon Scalable, "
                    f"up to 32 cores (Dell product page). The server's power "
                    f"leaves as heat in the exhaust; the trace's 800 W is "
                    f"illustrative."
                ),
                expert=f"CPU{cpu}: 4th/5th Gen Xeon Scalable, <=32 cores.",
            ),
        )
    )
    regions += [
        _dimm(socket, n + 5, cpu_x + CPU_W + 1.0 + n * (DIMM_W + DIMM_GAP)) for n in range(4)
    ]
    return regions


_SOCKETS = _socket_regions("A", _X0) + _socket_regions("B", _X0 + _GROUP + 6.0)
DIMM_IDS = [r.id for r in _SOCKETS if r.kind == "dimm"]


def _bracket(n: int, x: float) -> ServerRegion:
    return ServerRegion(
        id=f"rail-bracket-{n}", kind="rail", label=f"Rail bracket {n}",
        x=x, y=7, w=5, h=9,
        description=L(
            novice=(
                "Part of the cold-aisle build's special rails. The power "
                "lead from the building plugs into this bracket at the back "
                "of the rack, and the server's own power supply connects to "
                "it automatically when the server is pushed home. Pull the "
                "server forward and the connection opens; push it back and "
                "it closes. The ordinary build has no bracket: its leads "
                "plug straight into the power supplies."
            ),
            standard=(
                "A power pass-through bracket of the blind-mate rails: Dell "
                "calls them \"static rails that include extra power "
                "pass-through bracket assemblies\". External power plugs "
                "into the outer bracket's receptacles; the PSU pigtails "
                "plug in at chassis assembly; the two meet as the chassis "
                "is stabbed in. Cold-aisle-service build only; not "
                "compatible with SRBs or CMAs."
            ),
            expert="Blind-mate power pass-through bracket (cold-aisle build only). No SRB/CMA.",
        ),
    )


ANATOMY = ServerAnatomy(
    id="poweredge-hs5610",
    name="Dell PowerEdge HS5610 · 1U cloud-scale server",
    vendor="Dell Technologies + Intel",
    form_factor="1U rack server, two sockets",
    generation="16th-generation PowerEdge, 4th and 5th Gen Intel Xeon Scalable",
    year=2023,
    width=WIDTH,
    height=HEIGHT,
    overview=L(
        novice=(
            "This is a server built for large cloud operators, one rack "
            "unit tall, about 4.3 centimetres, with two processors. What "
            "makes it interesting is not what is inside but where you stand "
            "to look after it. Data centres put racks in rows facing each "
            "other. Cool air is blown into the aisle in front, the cold "
            "aisle, and every server breathes it in and pushes it out of "
            "the back, warmer, into the hot aisle behind. The hot aisle is "
            "an unpleasant place to work and often a crowded one. An "
            "ordinary server has its power plugged in at the back, so every "
            "repair sends someone round there. Dell sells a version of this "
            "server on special rails that carry the power through to the "
            "front, so it can be pulled out, repaired and pushed back "
            "without going round. This twin follows one memory repair in "
            "both versions and counts the trips into the hot aisle. It also "
            "shows the one trip Dell's own instructions still ask for, on "
            "the very first day."
        ),
        standard=(
            "The Dell PowerEdge HS5610 is a 1U two-socket server for cloud "
            "operators: 4th or 5th Gen Intel Xeon Scalable with up to 32 "
            "cores each, 16 DDR5 slots to 2 TB, and a choice of iDRAC9 or "
            "Open Server Manager built on OpenBMC (Dell product page). Its "
            "cold-aisle-service build rides blind-mate power rails, static "
            "rails with power pass-through brackets, so that power can be "
            "connected and the server removed or serviced without "
            "hot-aisle access (Dell InfoHub). The trace follows one server "
            "from racking to a DIMM replacement in that build and in the "
            "ordinary rear-I/O build and counts the walks into the hot "
            "aisle: three against one. The one is Dell's own step 3, \"Go "
            "around to the hot aisle and plug in the PSUs to power on the "
            "server\", which the twin shows and does not explain away. "
            "Honest limits: the rear-I/O procedure, every duration, and the "
            "800 W and 80 CFM behind the 41.6 C exhaust are the twin's; "
            "network cabling is left out of both builds because no source "
            "read says how the cold-aisle build's runs; Dell's thermal "
            "tables for this server could not be read."
        ),
        expert=(
            "HS5610: 1U 2S Xeon Scalable (4th/5th Gen, <=32C), 16 DIMMs, "
            "2 TB, iDRAC9 or OSM (OpenBMC). Blind-mate power rails: service "
            "from the cold aisle; Dell's install step 3 still goes to the "
            "hot aisle. Story: hot-aisle entries 3 (rear-I/O) vs 1."
        ),
    ),
    regions=[
        ServerRegion(
            id="hot-aisle", kind="airflow", label="Hot aisle (rear of the rack)",
            x=0, y=0, w=WIDTH, h=5,
            description=L(
                novice=(
                    "The aisle behind the rack, where every server pushes "
                    "its warm air. The twin works out that one server like "
                    f"this one makes it at least {hot_aisle_floor_c():.1f} "
                    "degrees, from its example numbers. A technician lit "
                    "here is standing in that air."
                ),
                standard=(
                    "The hot aisle: the exhaust side of the row. While "
                    "servers like this one run it is at least "
                    f"{hot_aisle_floor_c():.1f} C on the twin's illustrative "
                    "800 W and 80 CFM; neighbours add heat. Lit when the "
                    "technician of either build is here."
                ),
                expert=f"Hot aisle, >= {hot_aisle_floor_c():.1f} C (illustrative P, Vdot).",
            ),
        ),
        _bracket(1, 2),
        ServerRegion(
            id="psu-1", kind="power", label="PSU 1",
            x=8, y=7, w=12, h=9,
            description=L(
                novice=(
                    "One of two power supplies at the back. In the ordinary "
                    "build its power lead plugs in right here, which is why "
                    "a repair sends someone round the back. In the "
                    "cold-aisle build a short lead runs from it to the rail "
                    "bracket instead."
                ),
                standard=(
                    "Power supply 1 of 2. Dell lists units from 700 W to "
                    "1,800 W, including an 1,100 W -48 to -60 VDC unit. "
                    "Rear-I/O build: the cord plugs in here, in the hot "
                    "aisle. Cold-aisle build: a pigtail runs to the rail "
                    "bracket."
                ),
                expert="PSU 1/2 (700-1,800 W options). Cord here (rear-I/O) or pigtail to bracket.",
            ),
        ),
        ServerRegion(
            id="risers", kind="riser", label="PCIe risers",
            x=22, y=7, w=20, h=9,
            description=L(
                novice=(
                    "Places for plug-in cards, such as extra network cards, "
                    "at the back of the server. Two processors give three "
                    "places; one processor gives two."
                ),
                standard=(
                    "PCIe expansion: with two processors up to three Gen4 "
                    "slots (1 x16 plus 2 x8), with one up to two (1 x16 "
                    "Gen4 plus 1 x8 Gen5), per Dell's product page."
                ),
                expert="PCIe: 2S up to 3 Gen4 (x16 + 2 x8); 1S up to 2 (x16 Gen4 + x8 Gen5).",
            ),
        ),
        ServerRegion(
            id="ocp", kind="network", label="OCP 3.0",
            x=44, y=7, w=10, h=9,
            description=L(
                novice=(
                    "A slot for a network card in a standard size called "
                    "OCP 3.0. Dell's page says some builds put such slots "
                    "at the front. This twin does not count network cables "
                    "at all, because no page read says how the cold-aisle "
                    "build's network cables run."
                ),
                standard=(
                    "Optional OCP 3.0 card. Dell's page: \"2 slots on the "
                    "front and 1 slot on rear for 6 x 2.5-inch "
                    "configuration\". How the cold-aisle build's network "
                    "is cabled is not stated in what was read, so the "
                    "trace counts power cords only."
                ),
                expert="OCP 3.0 (front x2 or rear x1 by chassis). Network cabling not modelled.",
            ),
        ),
        ServerRegion(
            id="bmc", kind="management", label="BMC",
            x=56, y=7, w=10, h=9,
            description=L(
                novice=(
                    "The management chip: a small computer of its own that "
                    "lets the operator watch and control the server over "
                    "the network. It is what reports the bad memory stick "
                    "in the story. Dell offers two kinds of software for "
                    "it: its own, called iDRAC9, or one built on an open "
                    "project called OpenBMC."
                ),
                standard=(
                    "The baseboard management controller. Dell lists "
                    "iDRAC9 and \"Open Server Manager built on OpenBMC\" "
                    "for this server; Dell's OSM guide calls OSM \"a Dell "
                    "implementation of OpenBMC for PowerEdge servers\". The "
                    "twin claims no feature difference between them."
                ),
                expert="BMC: iDRAC9 or OSM (Dell's OpenBMC). No feature delta modelled.",
            ),
        ),
        ServerRegion(
            id="boss", kind="boot", label="BOSS-N1",
            x=68, y=7, w=8, h=9,
            description=L(
                novice="A small holder for the two tiny drives the server starts up from, so the big drive bays stay free for data.",
                standard="BOSS-N1: hardware RAID 1 across two M.2 NVMe SSDs, for the boot volume.",
                expert="BOSS-N1, HW RAID 1, 2x M.2 NVMe.",
            ),
        ),
        ServerRegion(
            id="rear-bays", kind="storage", label="Rear bays",
            x=78, y=7, w=12, h=9,
            description=L(
                novice="Room for two more drives at the back of the server, beside the power supply.",
                standard="Up to 2 x 2.5-inch SAS, SATA or NVMe drives at the rear (Dell product page).",
                expert="Rear: up to 2x 2.5-inch SAS/SATA/NVMe.",
            ),
        ),
        ServerRegion(
            id="psu-2", kind="power", label="PSU 2",
            x=92, y=7, w=12, h=9,
            description=L(
                novice=(
                    "The second power supply. Both need their power "
                    "connected, so a trip round the back plugs in two leads."
                ),
                standard=(
                    "Power supply 2 of 2. The trace counts two cord actions "
                    "for every plug or unplug in the rear-I/O build."
                ),
                expert="PSU 2/2.",
            ),
        ),
        _bracket(2, 105),
        *_SOCKETS,
        ServerRegion(
            id="fans", kind="fan", label="Fan wall",
            x=2, y=44, w=108, h=6,
            description=L(
                novice=(
                    "A row of fans that pull cool air in at the front and "
                    "push it out of the back, warmer. How much warmer "
                    "depends on how much power the server uses and how much "
                    "air the fans move."
                ),
                standard=(
                    "The fan wall. The exhaust rise is P / (rho c_p Vdot): "
                    "800 W through 80 CFM gives 17.6 K in the twin's "
                    "illustrative example. Dell's fan count and thermal "
                    "tables for this server could not be read on Dell's "
                    "site, so none is quoted."
                ),
                expert="Fans. dT = P/(rho c_p Vdot); 800 W, 80 CFM -> 17.6 K (illustrative).",
            ),
        ),
        ServerRegion(
            id="front-bays", kind="storage", label="Front drive bays",
            x=2, y=52, w=108, h=7,
            description=L(
                novice=(
                    "The front of the server, facing the cold aisle, with "
                    "room for up to ten drives. This is the side the "
                    "technician works from."
                ),
                standard=(
                    "Up to 10 x 2.5-inch SAS/SATA/NVMe or 4 x 3.5-inch "
                    "SAS/SATA drives, or none (Dell product page). The face "
                    "the technician works from in the cold aisle."
                ),
                expert="Front: up to 10x 2.5-inch or 4x 3.5-inch, or 0.",
            ),
        ),
        ServerRegion(
            id="cold-aisle", kind="airflow", label="Cold aisle (front of the rack)",
            x=0, y=61, w=WIDTH, h=5,
            description=L(
                novice=(
                    "The aisle in front of the rack, where cool air comes "
                    f"in. The twin uses {INLET_C:.0f} degrees as an "
                    "example. A technician lit here is working in the cool "
                    "air."
                ),
                standard=(
                    f"The cold aisle: supply air, {INLET_C:.0f} C in the "
                    "twin's illustrative example. Lit when the technician "
                    "of either build is here."
                ),
                expert=f"Cold aisle, {INLET_C:.0f} C inlet (illustrative).",
            ),
        ),
    ],
    stats=[
        Stat(label="Height", value="1U, 42.8 mm"),
        Stat(label="Depth (no bezel)", value="712.95 mm"),
        Stat(label="Processors", value="2 x 4th/5th Gen Xeon Scalable, up to 32 cores"),
        Stat(label="Memory", value="16 DDR5 slots, up to 5,600 MT/s, 2 TB"),
        Stat(label="Management", value="iDRAC9 or Open Server Manager (OpenBMC)"),
        Stat(label="Hot-aisle entries in the story", value="3 rear-I/O, 1 cold-aisle"),
    ],
    sources=[
        SourceLink(label="Dell: PowerEdge HS5610 product page", url=PRODUCT),
        SourceLink(label="Dell InfoHub: HS5610 cold aisle service blind mate rail kit", url=RAILS),
        SourceLink(label="Dell: Open Server Manager 2.0 documentation", url=OSM),
    ],
)

SERVICE_INTRO_TITLE = "Where the technician stands"
SERVICE_INTRO = L(
    novice=(
        "Follow one server through its first day and one memory repair, in "
        "two versions at once. Watch the two counters of trips into the hot "
        "aisle behind the rack. In the ordinary version every repair sends "
        "someone round the back twice. In the cold-aisle version the repair "
        "never does, and the only trip is one Dell's own instructions ask "
        "for on the first day."
    ),
    standard=(
        "One HS5610 from racking to a replaced DIMM, in the rear-I/O build "
        "and the cold-aisle-service build side by side. The counters are "
        "hot-aisle entries, minutes and power-cord actions; the map lights "
        "the aisle each technician is in. The cold-aisle build's one entry "
        "is Dell's step 3, shown as Dell wrote it."
    ),
    expert=(
        "Two builds, one story: hot-aisle entries, minutes, cord actions "
        "per step. Cold-aisle build's single entry is Dell's step 3."
    ),
)
