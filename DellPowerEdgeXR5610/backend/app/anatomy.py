"""Server-anatomy data: the Dell PowerEdge XR5610, drawn as a block map.

A logical top view of the 1U short-depth chassis, not a photograph and not
a board layout: Dell's slot-location figures were not read, so positions are
the twin's. The bottom strip is the bezel with its dust filter; above it the
drive bays and the fans; the processor and its two banks of four DIMM slots
in the middle; the supplies, the two PCIe slots holding 75 W accelerators,
the OCP slot and iDRAC along the top. Which edge carries the cables and the
service access depends on the chassis ordered; the map's ``ServiceEdge``
overlay draws it, and each part is ringed with its ceiling for the chassis
chosen (``GET /api/order`` carries both).
"""

from __future__ import annotations

from .leveling import L
from .models import ServerAnatomy, ServerRegion, SourceLink, Stat
from .rules import BUILDS, DEFAULT_BUILD, ceiling, orientation_cost

__all__ = ["ANATOMY", "ORDER_INTRO", "ORDER_INTRO_TITLE", "OPEN_QUESTIONS"]

WIDTH = 112.0
HEIGHT = 60.0

_INF = BUILDS[DEFAULT_BUILD].parts
_FRONT = ceiling(_INF, "front").limit_c
_REAR = ceiling(_INF, "rear").limit_c
_COST = orientation_cost(_INF)


def _r(id_: str, kind: str, label: str, x: float, y: float, w: float, h: float,
       novice: str, standard: str, expert: str) -> ServerRegion:
    return ServerRegion(id=id_, kind=kind, label=label, x=x, y=y, w=w, h=h,
                        description=L(novice=novice, standard=standard, expert=expert))


ANATOMY = ServerAnatomy(
    id="poweredge-xr5610",
    name="Dell PowerEdge XR5610 · 1U short-depth edge server",
    vendor="Dell Technologies + Intel",
    form_factor="1U rack, short depth, front or rear accessed",
    generation="16th-generation PowerEdge XR, Intel Xeon Scalable",
    year=2023,
    width=WIDTH,
    height=HEIGHT,
    overview=L(
        novice=(
            "This is a small, tough server for places that are not data "
            "centres: telephone cabinets, factory floors, ships. It is one "
            "rack unit tall and short enough for a shallow cabinet. Dell sells "
            "it in two versions. In one, every cable, the power supplies and "
            "the service access are at the front. In the other, they are at "
            "the back. You pick one when you order, and it can never be "
            "turned into the other. The surprise is that the same parts are "
            "allowed to run in a hotter room in one version than the other. "
            f"An NVIDIA L4 graphics card is supported up to {_FRONT:g} °C in "
            f"the front version and only {_REAR:g} °C in the back version. So "
            "which way the server faces is a decision about heat, made on the "
            "order form."
        ),
        standard=(
            "The PowerEdge XR5610 is Dell's 1U short-depth single-socket edge "
            "server: one Xeon Scalable processor of up to 32 cores, eight DDR5 "
            "slots (1 TB), up to four 2.5-inch drives, two PCIe Gen5 x16 slots "
            "for 75 W single-width accelerators, and AC, 240 V DC or -48 V DC "
            "supplies. It is sold front accessed or rear accessed, and Dell "
            "says the two cannot be converted. Dell's thermal restriction "
            "matrix gives the same parts different ceilings in the two: an "
            f"NVIDIA A2 or L4 to {_FRONT:g} °C front accessed and {_REAR:g} °C "
            f"rear accessed, a {_COST:g} °C orientation cost decided at order "
            "time. Ceilings are lookups in Dell's tables, read through a "
            "summary of the manual's web page; nothing is computed from "
            "physics."
        ),
        expert=(
            f"XR5610: 1U short-depth 1S Xeon (to 32C), 8x DDR5, 4x 2.5-inch, "
            f"2x Gen5 x16 (75 W SW). Front vs rear accessed, not convertible. "
            f"L4/A2: {_FRONT:g} vs {_REAR:g} °C."
        ),
    ),
    regions=[
        _r("psu-1", "power", "PSU 1", 2, 2, 14, 10,
           "One of two power supplies. They can take ordinary AC, 240 V DC, or the -48 V DC that telecom sites use.",
           "Power supply 1. Dell lists 800 W to 1,800 W AC or 240 V DC units and 800 W and 1,100 W -48 V DC units, in normal- and reverse-airflow versions; front and rear chassis supplies are keyed and not interchangeable.",
           "PSU 1: 800 to 1,800 W AC/240 VDC, or 800/1,100 W -48 VDC; NAF/RAF; keyed per chassis."),
        _r("psu-2", "power", "PSU 2", 18, 2, 14, 10,
           "The second power supply. Above 50 °C Dell requires both, sharing the work.",
           "Power supply 2. Dell's matrix: a redundant pair is required above 50 °C; a single supply is not supported there.",
           "PSU 2; pair required above 50 °C."),
        _r("gpu-1", "gpu", "PCIe 1 · 75 W GPU", 34, 2, 24, 10,
           "A slot for a small graphics card, such as an NVIDIA L4, used for AI at the edge. Its heat limit depends on which version of the server it is in.",
           f"PCIe Gen5 x16 slot 1, for a 75 W single-width, full-height, half-length card. NVIDIA A2 and L4: to {_FRONT:g} °C front accessed, {_REAR:g} °C rear accessed (Dell's matrix).",
           f"Gen5 x16 #1; A2/L4 {_FRONT:g}/{_REAR:g} °C front/rear."),
        _r("gpu-2", "gpu", "PCIe 2 · 75 W GPU", 60, 2, 24, 10,
           "A second slot for a small graphics card.",
           "PCIe Gen5 x16 slot 2: the second of up to two 75 W accelerators.",
           "Gen5 x16 #2."),
        _r("ocp", "network", "OCP 3.0", 86, 2, 12, 10,
           "The slot for the network card, and the optical modules that plug into it.",
           "Up to one OCP 3.0 card. Rear accessed: OCP cards to 35 °C, 70 °C-rated optics to 35 °C, 85 °C-rated to 45 °C. Front accessed: only 85 °C-rated transceivers above 2.5 W. Non-Dell OCP cards are not supported.",
           "OCP 3.0; rear OCP 35 °C, optics 35/45 °C by rating."),
        _r("idrac", "management", "iDRAC", 100, 2, 10, 10,
           "A small management computer for looking after the server from far away.",
           "iDRAC, the baseboard management controller.",
           "iDRAC BMC."),
        _r("boss", "boot", "BOSS-N1", 2, 15, 16, 20,
           "A holder for the small drives the server starts from.",
           "BOSS-N1 with M.2 NVMe drives. Rear accessed: Micron 7400, 7450 and Hynix PE8010, PE9010 to 35 °C. The front-accessed tables read have no BOSS row.",
           "BOSS-N1 M.2 NVMe; rear 35 °C; no front row."),
        _r("dimms-1", "dimm", "DDR5 × 4", 22, 15, 18, 20,
           "Four memory slots on one side of the processor. Very large memory sticks are only allowed in cooler rooms.",
           "Four of the eight DDR5 RDIMM slots, up to 4,800 MT/s (product page). Dell's matrix: 16, 32 and 64 GB to 55 °C; 96 and 128 GB at A2 (35 °C) only, in both chassis.",
           "4 of 8 DDR5; 16-64 GB to 55 °C, 96/128 GB 35 °C."),
        _r("cpu", "cpu", "Xeon · heat sink", 42, 15, 26, 20,
           "The one processor, under its heat sink. Hotter rooms can need a bigger heat sink.",
           "One Intel Xeon Scalable processor, up to 32 cores. Dell's matrix names a standard (STD) or high-performance (HPR) heat sink for each processor at each class; the Silver 4514Y is not supported at 55 °C rear accessed.",
           "1S Xeon, to 32C; STD/HPR heat sink by class; 4514Y rear: no Edge2."),
        _r("dimms-2", "dimm", "DDR5 × 4", 70, 15, 18, 20,
           "Four more memory slots on the other side.",
           "The other four DDR5 slots; 1 TB RDIMM maximum across eight.",
           "4 of 8 DDR5; 1 TB max."),
        _r("drive-bays", "storage", "4 × 2.5-inch", 90, 15, 20, 20,
           "Up to four drives for data. Fast NVMe drives are the most heat-sensitive part of the server.",
           "Up to four 2.5-inch SATA, SAS or NVMe SSDs, 61 TB. Dell's matrix: NVMe to 35 °C and SAS to 45 °C in both chassis. SATA has no row in the tables read.",
           "4x 2.5-inch; NVMe 35 °C, SAS 45 °C."),
        _r("fans", "cooling", "Six cold-swap fans", 2, 38, 108, 8,
           "Six fans pull air through the box. They are swapped with the server off.",
           "Up to six cold-swap fans; Dell's matrix page notes hot-swap fans are not supported.",
           "6 cold-swap fans."),
        _r("bezel-filter", "filter", "Bezel · dust filter", 2, 49, 108, 9,
           "A cover over the front with a dust filter, for dirty places like factory floors.",
           "Optional bezel or security bezel with a dust filter (product page). The front-accessed bezel has a pressure sensor that says when to replace the filter.",
           "Bezel + dust filter; pressure sensor on the front-accessed bezel."),
    ],
    stats=[
        Stat(label="Form factor", value="1U, 42.8 mm high; depth 463 mm rear accessed and 472.7 mm front accessed, without bezel"),
        Stat(label="Chassis", value="Front accessed or rear accessed, chosen at order; Dell says they cannot be converted"),
        Stat(label="Processor", value="One Intel Xeon Scalable, up to 32 cores (generation: see the open question)"),
        Stat(label="Memory", value="Eight DDR5 slots, up to 4,800 MT/s, 1 TB RDIMM"),
        Stat(label="Storage", value="Up to four 2.5-inch SATA, SAS or NVMe SSDs, 61 TB"),
        Stat(label="Accelerators", value="Up to two 75 W single-width, full-height, half-length"),
        Stat(label="Power", value="1,800, 1,400, 1,100, 800 W AC or 240 V DC; 1,100 and 800 W -48 V DC"),
        Stat(label="Thermal classes", value="A2 35 °C, A3 40 °C, A4 45 °C, Edge1 50 °C, Edge2 55 °C; operating -5 to 55 °C; cold boot from 5 °C"),
        Stat(label="L4 / A2 ceiling", value=f"{_FRONT:g} °C front accessed, {_REAR:g} °C rear accessed"),
    ],
    photo=None,
    sources=[
        SourceLink(
            label="Dell: PowerEdge XR5610 product page, UK (processor, memory, storage, PCIe, accelerators, PSU list, depth by chassis, bezel with dust filter)",
            url="https://www.dell.com/en-uk/shop/ipovw/poweredge-xr5610",
        ),
        SourceLink(
            label="Dell: XR5610 Installation and Service Manual, Thermal restriction matrix (Tables 1 to 6, front and rear accessed; operating range; cold boot; fans; PSU redundancy above 50 °C)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-xr5610/pexr5610_ism_pub/thermal-restriction-matrix?guid=guid-2be68e60-c101-4a96-a15c-9531b7bc43bb&lang=en-us",
        ),
        SourceLink(
            label="Dell: PowerEdge XR5610 Technical Guide, Rev. A02 (not opened: the server returned 403; the altitude slope, the conversion and keying statements and the filter interval are the spec's reading of it)",
            url="https://www.delltechnologies.com/asset/en-nz/products/servers/technical-support/poweredge-xr5610-technical-guide.pdf",
        ),
    ],
)

OPEN_QUESTIONS = [
    "Generation: Dell's product page says one 4th Generation Intel Xeon Scalable processor; the same "
    "manual's thermal tables list the Xeon Silver 4514Y, 4510 and 4509Y, which are 5th Generation parts. "
    "The twin shows both statements and picks neither.",
    "Brand names: Table 1 calls the 5423N and 3408U Gold; Table 4 calls them Bronze. The twin keeps the "
    "model numbers.",
    "Rear SAS SSD: the summary read was ambiguous at A3 and A4; the twin uses the front table's 45 °C.",
]

ORDER_INTRO_TITLE = L(
    novice="Which way it faces is decided on the order form",
    standard="Which way it faces is a thermal choice",
    expert="XR5610: chassis sets the line",
)

ORDER_INTRO = L(
    novice=(
        "Follow one order for this edge server. First the parts are picked, "
        "then the box: cables at the front or at the back. That choice is "
        "permanent, and it sets how hot the room may get. Then the server is "
        "racked, powered from a telecom -48 volt supply, and the cabinet "
        "warms step by step to the limit. Watch one counter: parts running "
        "above their limit. It stays at zero in the box that was ordered. "
        "Beside it, the same parts in the other box go over."
    ),
    standard=(
        "One order: the inference build (Gold 6421N, 4 x 64 GB, a -48 V DC "
        f"supply pair, two NVIDIA L4s), front accessed. Dell's matrix gives it "
        f"{_FRONT:g} °C here and {_REAR:g} °C rear accessed; the chassis cannot "
        "be converted, so the difference is fixed at order. The cabinet warms "
        "to the line with partsRunningAboveTheirLine at 0, while the rear "
        "chassis's count goes positive from 45 °C. Every ceiling is a table "
        "lookup with its table named."
    ),
    expert=(
        f"Inference build, front: {_FRONT:g} °C (L4); rear {_REAR:g} °C (L4). "
        "Warm to the line; 0 over here, 1 over in rear from 45 °C."
    ),
)
