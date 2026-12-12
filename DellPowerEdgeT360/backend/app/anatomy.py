"""A PowerEdge T360 from the side, panel off, front at the left, on a 100 x 52
canvas. Stylized: a correct mental model over millimetres.

Outside the chassis are the two things that are the building: the room's air
(in at the front, out at the rear) and one wall socket. Inside, front to rear:
the drive bay, the one system fan, the board with its one processor and four
memory slots, and a rear column with the power supplies above the management
port, the network ports and four card slots. The card fan and shroud sit
beside the slots and matter only when a card asks for them.
"""

from __future__ import annotations

from .leveling import L
from .models import Photo, SourceLink, Stat, TowerAnatomy, TowerRegion

GUIDE_URL = "https://edshop.edsystem.cz/fileshare/products/datasheet/del/poweredge-t360-technical-guide(757281).pdf"

TOWER_ILLO = Photo(
    url="/t360-tower.svg",
    caption="The tower schematically: room air through the case, one wall socket, and a card slot with its own fan.",
    credit="Schematic illustration by this project, not a Dell product image",
)


def _r(rid, kind, label, x, y, w, h, description) -> TowerRegion:
    return TowerRegion(id=rid, kind=kind, label=label, x=x, y=y, w=w, h=h, description=description)


def _dimm(i: int) -> TowerRegion:
    return _r(f"dimm-{i}", "memory", f"DIMM {i}", 38 + (i - 1) * 6, 29, 4.6, 17, L(
        standard="One of four DDR5 ECC UDIMM slots. Modules are 16 GB (one rank) or 32 GB (two ranks), 128 GB in all. They run at 4400 MT/s with one per channel, and at 4000 or 3600 MT/s with two.",
        novice="One of four slots for memory, the server's short-term working space. Filled with the largest modules they hold 128 gigabytes. Using two modules on the same channel makes them run a little slower.",
        expert="UDIMM, 16 GB 1R or 32 GB 2R, max 128 GB; 4400 at 1DPC, 4000/3600 at 2DPC.",
    ))


ANATOMY = TowerAnatomy(
    id="t360",
    name="PowerEdge T360 · one-socket tower server",
    vendor="Dell Technologies",
    form_factor="Tower, 382.5 x 175.0 x 579.72 mm with feet and bezel, up to 25.10 kg",
    generation="16th generation PowerEdge, Intel Xeon E-2400",
    year=2024,
    width=100,
    height=52,
    overview=L(
        standard="The T360 is a one-socket tower for a small office: a processor of up to 95 W, four memory slots, up to eight drives, four card slots and room for one 60 W graphics card. The twin's subject is what one choice does to the room: every build Dell tested without the card is a table-top office machine by the twin's placing, and the one with the card is not.",
        novice="The T360 is a small server shaped like a tall PC, made for an office that has no server room. It has one processor, space for memory and drives, and a few slots for extra cards. This twin asks one question: what you put inside decides which rooms you can put it in.",
        expert="1S tower: E-2400 to 95 W, 4 UDIMM, 8 x LFF, 4 PCIe, one 60 W SW GPU. Category by build.",
    ),
    regions=[
        _r("room-intake", "room", "Room air in", 0, 4, 8, 44, L(
            standard="The office air the tower draws in at the front. Dell allows 10 to 35 °C continuously up to 900 m, falling 1 °C for every 300 m above that.",
            novice="The air of the room, which the server pulls in at the front to cool itself. It should be between 10 and 35 degrees.",
            expert="A2: 10-35 °C to 900 m, then 1 °C/300 m.",
        )),
        _r("drive-bay", "storage", "Drive bay", 10, 6, 14, 40, L(
            standard="Up to eight 3.5-inch drives, hot-swap from the front, or 2.5-inch drives in adapters. A four-drive SATA version also exists.",
            novice="Where the storage drives sit. Up to eight can be swapped from the front while the server runs.",
            expert="4 x 3.5 SATA or 8 x 3.5 SAS/SATA hot-swap.",
        )),
        _r("fan-system", "cooling", "System fan", 26, 14, 8, 30, L(
            standard="The one system fan that moves air from the drives over the board. The guide lists it as a cabled fan, not a hot-swap one, and notes that cooling redundancy is not supported with a single fan.",
            novice="The fan that pulls air through the case. It is wired in place, so it cannot be swapped while the server runs, and there is no spare.",
            expert="Single cabled system fan; no cooling redundancy.",
        )),
        _r("cpu", "cpu", "Processor", 40, 8, 18, 18, L(
            standard="One Intel Xeon E-2400 (up to eight cores, 95 W) or Pentium G7400, under a heat sink. A 95 W part takes a high-performance heat sink with the standard fan.",
            novice="The one processor, the part that does the computing, under a metal heat sink. The most powerful choice needs a bigger heat sink.",
            expert="1S E-2400/G7400. 95 W: HPR heat sink, STD fan (Table 46).",
        )),
        _dimm(1), _dimm(2), _dimm(3), _dimm(4),
        _r("psu-1", "power", "PSU 1", 68, 4, 18, 7, L(
            standard="The first supply: the 450 W cabled unit, or a 600 W or 700 W hot-swap unit. The 700 W Titanium runs only from 200-240 V.",
            novice="The power supply, which turns wall power into what the server uses. The smallest and middle sizes work from an ordinary office socket; the largest does not.",
            expert="450 W cabled / 600 W / 700 W (200-240 V only).",
        )),
        _r("psu-2", "power", "PSU 2", 68, 12, 18, 7, L(
            standard="The second hot-swap supply, giving 1+1 redundancy. A second supply added while running is enabled only if its wattage matches the first.",
            novice="A second power supply, so that one can fail without the server stopping. It must be the same size as the first.",
            expert="1+1; hot-added mismatched PSU stays disabled.",
        )),
        _r("idrac", "management", "iDRAC9", 68, 21, 8, 5, L(
            standard="The management controller with its own network port; it runs whenever the server has power.",
            novice="A small computer inside that lets an administrator look after the server from elsewhere.",
            expert="iDRAC9, dedicated port.",
        )),
        _r("lom", "network", "2 x 1 GbE", 78, 21, 8, 5, L(
            standard="Two 1 Gb Ethernet ports on the board.",
            novice="The two network sockets built into the server.",
            expert="BCM5720 2 x 1 GbE LOM.",
        )),
        _r("slot-1", "expansion", "Slot 1 x8", 68, 28, 18, 4.5, L(
            standard="PCIe Gen4 x8, full height, half length. The drive controller usually sits here when slot 2 is taken. Cards are not hot-swappable.",
            novice="A slot for an extra card, often the card that runs the drives.",
            expert="Gen4 x8 FHHL; no hot-swap.",
        )),
        _r("slot-2", "expansion", "Slot 2 x16", 68, 33.5, 18, 4.5, L(
            standard="PCIe Gen5 x16, full height, half length: the slot the single 60 W GPU (NVIDIA A2) goes in, first by the guide's slot priority.",
            novice="The fast slot. This is where the one graphics card goes if the office adds one.",
            expert="Gen5 x16 FHHL; A2 slot priority.",
        )),
        _r("slot-3", "expansion", "Slot 3 x1", 68, 39, 18, 4.5, L(
            standard="PCIe Gen4 x1, full height, half length.",
            novice="A small, slower slot for a simple card.",
            expert="Gen4 x1 FHHL, PCH.",
        )),
        _r("slot-4", "expansion", "Slot 4 x8", 68, 44.5, 18, 4.5, L(
            standard="PCIe Gen4 x8, full height, half length, on the chipset.",
            novice="Another slot for an extra card, such as a second network card.",
            expert="Gen4 x8 FHHL, PCH.",
        )),
        _r("fan-card", "cooling", "Card fan", 61.5, 33.5, 5, 15.5, L(
            standard="The optional high-performance PCI fan and its shroud. Table 46 requires both when the A2 is fitted (and for BOSS, or some heavier cards). It is most of what the card adds that you can hear.",
            novice="An extra fan with a plastic duct, fitted only when certain cards are added. The graphics card requires it.",
            expert="HPR PCI fan + shroud; required with A2 (Table 46 note).",
        )),
        _r("wall-outlet", "outlet", "Socket", 90, 4, 8, 7, L(
            standard="One 120 V office socket on a 15 A breaker, which carries 12 A continuously by North American wiring practice.",
            novice="An ordinary wall socket. It can safely give about 12 amps for hours on end.",
            expert="120 V, 15 A, 12 A continuous.",
        )),
        _r("room-exhaust", "room", "Air out", 90, 13, 8, 35, L(
            standard="The same office air, warmed, leaving at the rear, along with the sound a person nearby hears.",
            novice="Warm air leaving the back of the server, back into the same room you sit in.",
            expert="Exhaust to the office.",
        )),
    ],
    stats=[
        Stat(label="Processor", value="One Xeon E-2400 or Pentium G7400, up to 95 W"),
        Stat(label="Memory", value="4 DDR5 UDIMM slots, 128 GB"),
        Stat(label="Card slots", value="4, not hot-swap"),
        Stat(label="GPU", value="One 60 W single-width NVIDIA A2"),
        Stat(label="Supplies", value="450 W cabled, 600 W or 700 W hot-swap"),
        Stat(label="Size", value="382.5 x 175.0 x 579.72 mm"),
    ],
    sources=[
        SourceLink(label="Dell: PowerEdge T360 Technical Guide, Rev. A03, April 2024 (mirrored copy, read 2026-12-11)", url=GUIDE_URL),
    ],
    photo=TOWER_ILLO,
)


DAY_INTRO_TITLE = L(
    novice="What you put inside decides which room it can live in",
    standard="In a tower, one card can choose the room",
    expert="T360: acoustic category by build",
)

DAY_INTRO = L(
    novice=(
        "Follow a small office as it chooses what goes into its new server. Each step adds or "
        "changes a part and shows how loud Dell says the result is. Watch the counter called rooms "
        "ruled out: of the five kinds of place Dell describes, how many this version can no longer "
        "live in. It stays at zero until one small graphics card goes in."
    ),
    standard=(
        "Follow a small office configuring a one-socket tower. Each step is one of Dell's tested "
        "builds, judged against Dell's five acoustical categories. Rooms ruled out counts the "
        "categories the build can no longer live in. A second ledger keeps the amperes at the wall "
        "socket. Every figure is Dell's or arithmetic on Dell's, with its table named; the category "
        "of a build without the card is this twin's placing."
    ),
    expert="Dell's acoustic configs against ENG category limits; roomsRuledOut = category - 1; socket amps from Table 18.",
)
