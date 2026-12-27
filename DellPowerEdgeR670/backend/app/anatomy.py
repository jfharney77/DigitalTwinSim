"""Server-anatomy data: the Dell PowerEdge R670, drawn as a block map.

A logical top view, rear at the top: the two power supplies at either end,
the riser slots, the OCP slots, iDRAC and the two rear E3.S bays; the two
processors in the middle with their DIMM banks and the UPI links between
them; the fan wall; twenty E3.S bays across the front. ``ocp-b`` exists only
with Riser Config 6. Every drive bay is its own region so the trace can light
the processor each one rides on.
"""

from __future__ import annotations

from .engine import (
    DRIVE_LANES,
    FRONT_BAYS,
    LANES_PER_SOCKET,
    NIC_GBPS,
    bay_id,
    link_gbps,
    rear_bay_id,
)
from .leveling import L
from .models import ServerAnatomy, ServerRegion, SourceLink, Stat

__all__ = ["ANATOMY", "LANE_INTRO", "LANE_INTRO_TITLE"]

WIDTH = 112.0
HEIGHT = 62.0

PRODUCT_US = "https://www.dell.com/en-us/shop/ipovw/poweredge-r670"
PRODUCT_UK = "https://www.dell.com/en-gb/shop/ipovw/poweredge-r670"
ARK_6787P = "https://www.intel.com/content/www/us/en/products/sku/241844/intel-xeon-6787p-processor-336m-cache-2-00-ghz/specifications.html"
ARK_6780E = "https://www.intel.com/content/www/us/en/products/sku/240362/intel-xeon-6780e-processor-108m-cache-2-20-ghz/specifications.html"
RISER_RC5 = "https://expresscomputersystems.com/products/dell-poweredge-r670-riser-configuration-rc5"
RISER_RC6 = "https://expresscomputersystems.com/products/dell-poweredge-r670-riser-configuration-rc6"

_X4 = link_gbps(DRIVE_LANES)


def _bay(n: int, x: float) -> ServerRegion:
    return ServerRegion(
        id=bay_id(n), kind="storage", label=f"{n}",
        x=round(x, 2), y=46, w=5.0, h=13,
        description=L(
            novice=(
                f"Front drive bay {n}, for a slim flash drive of the E3.S "
                f"shape. Its wires to a processor are not described in any "
                f"Dell page the twin could read, so the twin assumes four "
                f"lanes, which can carry at most {_X4:.2f} gigabytes a second "
                f"each way, and picks a processor for it."
            ),
            standard=(
                f"E3.S NVMe bay {n}. Which processor it rides and how many "
                f"lanes it gets are not published; the twin assumes x{DRIVE_LANES} "
                f"Gen5 ({_X4:.2f} GB/s ceiling each way) and puts bays 1 to 11 "
                f"on processor 0 and the rest on processor 1."
            ),
            expert=f"E3.S bay {n}: lanes/socket unpublished; assumed x{DRIVE_LANES} Gen5.",
        ),
    )


def _rear_bay(n: int, x: float) -> ServerRegion:
    return ServerRegion(
        id=rear_bay_id(n), kind="storage", label=f"R{n}",
        x=x, y=2, w=5, h=9,
        description=L(
            novice=(
                f"Rear drive bay {n}: Dell offers two more E3.S flash drives "
                f"at the back of the 20-bay build. Like the front ones, the "
                f"twin has to assume its wiring."
            ),
            standard=(
                f"Rear E3.S bay {n}: Dell's \"2xE3.S Rear Direct Drives "
                f"(NVMe Gen5)\" option. Lanes and processor assumed as for "
                f"the front bays."
            ),
            expert=f"Rear E3.S Gen5 bay {n}; wiring assumed.",
        ),
    )


def _slot(rid: str, label: str, x: float, w: float, novice: str, standard: str, expert: str, kind: str = "riser") -> ServerRegion:
    return ServerRegion(id=rid, kind=kind, label=label, x=x, y=2, w=w, h=9,  # type: ignore[arg-type]
                        description=L(novice=novice, standard=standard, expert=expert))


def _cpu(n: int, x: float) -> ServerRegion:
    return ServerRegion(
        id=f"cpu-{n}", kind="cpu", label=f"Processor {n}",
        x=x, y=16, w=18, h=18,
        description=L(
            novice=(
                f"Processor {n}, one of two Intel Xeon 6 chips. Each brings "
                f"{LANES_PER_SOCKET} PCIe lanes, the wires every drive and "
                f"card talks over. A part wired to processor {n} uses its "
                f"lanes and no one else's. Dell numbers the processors 0 and 1."
            ),
            standard=(
                f"Processor {n}: Intel Xeon 6, up to 86 P-cores or 144 "
                f"E-cores (Dell). Intel lists {LANES_PER_SOCKET} PCIe 5.0 "
                f"lanes and four UPI links for the 6787P and 6780E. Its "
                f"lanes serve only the devices wired to it."
            ),
            expert=f"CPU{n}: Xeon 6, {LANES_PER_SOCKET} Gen5 lanes, 4 UPI.",
        ),
    )


def _dimms(rid: str, x: float, cpu: int) -> ServerRegion:
    return ServerRegion(
        id=rid, kind="dimm", label="8 DIMMs",
        x=x, y=14, w=12, h=22,
        description=L(
            novice=(
                f"Eight memory slots on processor {cpu}. The server has 32 "
                f"in all. Memory is not part of the lane story."
            ),
            standard=(
                f"Eight of processor {cpu}'s sixteen DDR5 slots. Dell lists "
                f"32 slots, 6,400 MT/s and 8 TB in all. Not on the PCIe lanes."
            ),
            expert=f"8 of 32 DDR5 slots (CPU{cpu}).",
        ),
    )


_BAYS = [_bay(n, 2.2 + (n - 1) * 5.4) for n in range(1, FRONT_BAYS + 1)]

ANATOMY = ServerAnatomy(
    id="poweredge-r670",
    name="Dell PowerEdge R670 · 1U two-socket server",
    vendor="Dell Technologies + Intel",
    form_factor="1U rack server, two sockets",
    generation="17th-generation PowerEdge, Intel Xeon 6",
    year=2025,
    width=WIDTH,
    height=HEIGHT,
    overview=L(
        novice=(
            "This is a server one rack unit tall, about 4.3 centimetres, "
            "with two Intel Xeon 6 processors. Its front can hold twenty "
            "slim flash drives, and two more fit at the back. Every drive, "
            "every plug-in card and every network card talks to a processor "
            "over its own bundle of wires called PCIe lanes, and each bundle "
            "goes to one processor only. Each processor has 88 lanes. So an "
            "order is not just a list of parts: it decides which processor "
            "each part hangs off and whether each processor has the lanes "
            "for its share. It also decides where data travels. If a drive "
            "is on one processor and the network card on the other, every "
            "byte read from that drive has to cross between the processors "
            "on its way out. A second network card on the other processor "
            "stops that only if each card sends the data from its own "
            "processor's drives. This twin follows one order and one read and "
            "shows the sums. Some of the wiring Dell does not publish, and "
            "the twin says where it had to guess."
        ),
        standard=(
            "The Dell PowerEdge R670 is a 1U two-socket Xeon 6 server: up "
            "to 86 P-cores or 144 E-cores per processor, 32 DDR5 slots, up "
            "to 20 front and 2 rear E3.S NVMe drives, and Riser Config 5 (two "
            "x16 slots and an OCP slot) or 6 (two low-profile x16 slots and "
            "two OCP slots). The one idea is the PCIe lane budget: Intel "
            "lists 88 Gen5 lanes per processor, every device rides one "
            "processor's lanes, and a remote read crosses UPI when a drive "
            "and the network card sit on different processors. The trace "
            "builds an order to 136 of 176 lanes, then runs a read: 22 "
            "drives can read 346.6 GB/s against an illustrative 50 GB/s "
            "card, and half of what is served crosses UPI. A second card on "
            "the other processor leaves that share at half while the data is "
            "striped over every drive; it reaches zero only when each card "
            "serves its own processor's drives. Honest limits: Dell's manual "
            "and guides could not be read, so slot wiring is a third "
            "party's copy of Dell's table, and drive lanes, drive placement "
            "and the card's rate are the twin's assumptions."
        ),
        expert=(
            "R670: 1U 2S Xeon 6, 88 Gen5 lanes/socket. 22 E3.S (x4 assumed) "
            "+ RC5 = 136/176 lanes; RC6 = 152/176. Remote read: 346.6 GB/s "
            "drive ceiling vs 50 GB/s NIC; striped data crosses UPI at 50% "
            "with one NIC or two, aligned or local placement at 0%."
        ),
    ),
    regions=[
        ServerRegion(
            id="psu-1", kind="power", label="PSU 1", x=2, y=2, w=9, h=9,
            description=L(
                novice="One of the power supplies, at one end of the back.",
                standard="Power supply. Dell lists 800 W to 1,800 W units and a 1,400 W -48 VDC unit; default a single 1,100 W.",
                expert="PSU; 800-1,800 W options.",
            ),
        ),
        _slot("slot-1", "Slot 1 x16", 13, 15,
              "A slot for a plug-in card, with sixteen lanes, wired to processor 1 according to a seller's copy of Dell's table.",
              "Riser slot 1, PCIe Gen5 x16 (full-height in RC5, low-profile in RC6). Processor 1, per a reseller's copy of Dell's riser table (third-party).",
              "Slot 1: Gen5 x16, CPU1 (third-party)."),
        _slot("slot-4", "Slot 4 x16", 30, 15,
              "Another sixteen-lane card slot, wired to processor 0 according to the same seller's table.",
              "Riser slot 4, PCIe Gen5 x16. Processor 0, per a reseller's copy of Dell's riser table (third-party).",
              "Slot 4: Gen5 x16, CPU0 (third-party)."),
        _slot("ocp-a", "OCP A", 47, 13,
              f"The network card slot, in a standard shape called OCP. It is wired to processor 0. The twin fits a card with two 200-gigabit ports, at most {NIC_GBPS:.0f} gigabytes a second, as an example.",
              f"OCP 3.0 slot, \"1x8/x16\" in Dell's riser names, fitted at x16. Processor 0 (third-party). The twin's card: 2 x 200 GbE, {NIC_GBPS:.0f} GB/s, illustrative.",
              "OCP A: x8/x16, CPU0 (third-party). NIC 50 GB/s illustrative.", kind="network"),
        _slot("ocp-b", "OCP B (RC6)", 62, 13,
              "A second network card slot that only Riser Config 6 adds. The seller's table puts it on processor 1, so a card here can send the drives on processor 1 without crossing, if the software hands it those requests.",
              "Second OCP 3.0 slot, x16, Riser Config 6 only. Processor 1 (third-party). A read crosses nothing only when each card serves its own processor's drives.",
              "OCP B: x16, RC6 only, CPU1 (third-party).", kind="network"),
        ServerRegion(
            id="idrac", kind="management", label="iDRAC", x=77, y=2, w=8, h=9,
            description=L(
                novice="The management chip that lets an operator look after the server over the network.",
                standard="iDRAC, the baseboard management controller.",
                expert="iDRAC.",
            ),
        ),
        _rear_bay(1, 87),
        _rear_bay(2, 93),
        ServerRegion(
            id="psu-2", kind="power", label="PSU 2", x=100, y=2, w=10, h=9,
            description=L(
                novice="The second power supply, at the other end of the back.",
                standard="Second power supply; 1+1 redundancy is offered.",
                expert="PSU 2.",
            ),
        ),
        _dimms("dimms-0a", 4, 0),
        _cpu(0, 17),
        _dimms("dimms-0b", 36.5, 0),
        ServerRegion(
            id="upi", kind="link", label="UPI", x=50, y=20, w=12, h=10,
            description=L(
                novice=(
                    "The links between the two processors. Data from a drive "
                    "on one processor that leaves through a network card on "
                    "the other has to cross here, and that crossing traffic "
                    "is what the trace measures."
                ),
                standard=(
                    "UPI, the processor-to-processor links (Intel lists four "
                    "on the 6787P and 6780E). The trace counts the bytes of a "
                    "remote read that cross it."
                ),
                expert="UPI (4 links). Cross-socket read traffic.",
            ),
        ),
        _dimms("dimms-1a", 63.5, 1),
        _cpu(1, 77),
        _dimms("dimms-1b", 96, 1),
        ServerRegion(
            id="fans", kind="fan", label="Fans", x=2, y=38, w=108, h=6,
            description=L(
                novice="A row of fans that pull air in at the front and push it out of the back.",
                standard="Fan wall; standard or high-performance fans, liquid cooling offered (Dell product page).",
                expert="Fans.",
            ),
        ),
        *_BAYS,
    ],
    stats=[
        Stat(label="Height", value="1U, 42.8 mm"),
        Stat(label="Processors", value="2 x Intel Xeon 6, up to 86 P-cores or 144 E-cores"),
        Stat(label="PCIe lanes", value=f"{LANES_PER_SOCKET} Gen5 per processor (Intel)"),
        Stat(label="Memory", value="32 DDR5 slots, 6,400 MT/s, 8 TB"),
        Stat(label="Drives", value="up to 20 front + 2 rear E3.S"),
        Stat(label="Riser configs", value="RC5: 2 x16 + OCP; RC6: 2 x16 LP + 2 OCP"),
    ],
    sources=[
        SourceLink(label="Dell: PowerEdge R670 product page (US)", url=PRODUCT_US),
        SourceLink(label="Dell: PowerEdge R670 product page (UK), technical specifications", url=PRODUCT_UK),
        SourceLink(label="Intel: Xeon 6787P specifications", url=ARK_6787P),
        SourceLink(label="Intel: Xeon 6780E specifications", url=ARK_6780E),
        SourceLink(label="Express Computer Systems (third-party reseller, search excerpt): R670 Riser Config 5 table", url=RISER_RC5),
        SourceLink(label="Express Computer Systems (third-party reseller, search excerpt): R670 Riser Config 6 table", url=RISER_RC6),
    ],
)

LANE_INTRO_TITLE = "Whose lanes each device rides"
LANE_INTRO = L(
    novice=(
        "Follow one order for this server, then one big read from its "
        "drives. Watch the lanes each processor is asked for, and then how "
        "much of the data has to cross between the processors on its way "
        "to the network card."
    ),
    standard=(
        "One R670 order from chassis to lane map, then a remote read. "
        "The telemetry shows lane demand per processor and where the bytes "
        "go; every figure says whether it is Dell's, a third party's or the "
        "twin's."
    ),
    expert="Order -> per-socket lane demand -> remote-read flow and UPI share.",
)
