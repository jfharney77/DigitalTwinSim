"""A wall cabinet from above, with two servers drawn to one scale, and Dell's pictures of the shorter one.

One map unit is a little over 7 mm from front to back. Outlines were traced by eye
on Dell's pictures on 2026-12-29.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, LivePicture, Stat, outline, sources_of

from .facts import CABINET_MM, CABLE_MM, FACTS, R250_MM, R260_CABLED_MM, R260_MM
from .leveling import L

#: The front rail is at RAIL_X and the back wall at the right end of the map.
RAIL_X, WALL_X = 13.0, 98.0
PER_MM = (WALL_X - RAIL_X) / CABINET_MM


def _x(mm: float) -> float:
    return round(RAIL_X + mm * PER_MM, 2)


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=round(w, 2), h=h, description=L(**desc), **kw)


def _span(a: float, b: float, y: float, h: float) -> tuple[float, float, float, float]:
    """A block from ``a`` to ``b`` millimetres behind the rail."""
    return _x(a), y, _x(b) - _x(a), h


_TOP, _LOW, _LOW_H = 1.5, 21.5, 31
_FAN = dict(novice="One of the fans that pull cool air in past the drives and push it over the processor.",
            standard="One of the fans between the drives and the processor. Dell lists up to five standard ones and one stronger one.",
            expert="Chassis fan. Up to five standard, one HPR optional.")

REGIONS = [
    _r("door", "cabinet", "Door", (1.5, _TOP, 5.6, 51), dict(
        novice="The front door of the cabinet. It closes only when the server sits far enough back.",
        standard="The cabinet's front door. A server that cannot go all the way back stands out in front and keeps it open.",
        expert="Front door; needs the chassis fully home.")),
    _r("rail", "cabinet", "Front rail", (8, _TOP, 4.8, 51), dict(
        novice="The upright metal strip at the front that a server is lined up with. All lengths here are measured from it to the back.",
        standard="The upright that the server's ears touch. Every depth on this map is counted from here to the back.",
        expert="EIA front flange; datum for all depths.")),
    _r("r250", "older", f"PowerEdge R250, the older server: {R250_MM:.0f} mm", _span(0, R250_MM, _TOP, 17), dict(
        novice="The server Dell sold before this one. It does the same job and is 102 millimetres longer.",
        standard="The PowerEdge R250, 1U, the model before the R260. It reaches 563 mm behind the front rail.",
        expert="R250, 1U, Zc 563 mm.")),
    _r("old-disks", "disks", "Large disks, sliding", (14, 5, 18, 12.5), dict(
        novice="Four large disks side by side at the front. In this version each slides out like a drawer while the server keeps working.",
        standard="Four 3.5-inch disks that are changed from the front while the server runs. The R250 was also sold with cabled disks.",
        expert="4 × 3.5-inch hot-swap; cabled variants existed."), parent="r250", grid=[1, 4]),
    _r("old-inside", "board", "Fans, processor, cards and supply", (34, 5, 57.6, 12.5), dict(
        novice="Everything else in the older server, drawn as one block because only its length matters here.",
        standard="The rest of the R250, drawn as one block. Only its length counts in this story.",
        expert="R250 internals, not broken out."), parent="r250"),
    _r("old-gap", "room", "Left", _span(R250_MM, CABINET_MM, _TOP, 17), dict(
        novice="What the older server leaves behind it: 37 millimetres, about two fingers wide. A plug alone is longer than that.",
        standard="The 37 mm between the R250 and the back wall. The cables need about 75.",
        expert="37 mm behind the R250.")),
    _r("r260", "server", f"PowerEdge R260, the shorter server: {R260_CABLED_MM:.0f} or {R260_MM:.0f} mm", _span(0, R260_CABLED_MM, _LOW, _LOW_H), dict(
        novice="The newer server. It is as flat as the older one and does the same kind of work, in a shorter case.",
        standard="The PowerEdge R260, 1U: one processor of up to eight cores, four memory slots, two card slots and one supply. Its case ends 427 mm behind the front rail.",
        expert="R260, 1U, 1S E-2400. Rear wall at 426.6 mm.")),
    _r("drives", "disks", "Drives at the front", (14, 25, 13.5, 26.5), dict(
        novice="The place for the disks, right behind the front. It holds either six small drives or two large ones, and that is decided when the server is ordered.",
        standard="Six 2.5-inch drives, of which at least four can be changed while the server runs, or two 3.5-inch disks on cables. Chosen at the order.",
        expert="6 × 2.5-inch or 2 × 3.5-inch cabled. Fixed at order."), parent="r260"),
    _r("join", "disks", "Held by", (29.5, 25, 8, 26.5), dict(
        novice="What joins the disks to the rest. A small drive pushes into a plug on a board and can be pulled out again. A large disk hangs on cables.",
        standard="With small drives, a board of plugs that they slide into. With large disks, cables, and those cannot be reached from the front.",
        expert="Backplane for SFF; cables for LFF."), parent="r260"),
    *[_r(f"fan-{i + 1}", "fan", f"Fan {i + 1}", (39.5, 25 + 9.1 * i, 6.5, 8.3), _FAN, parent="r260") for i in range(3)],
    _r("supply", "power", "Power supply", (48, 25, 24.4, 7), dict(
        novice="It turns the power from the wall into what the parts need. There is only one, so if it fails the server stops.",
        standard="One supply and no second: 700 W, sliding in from the back, or 450 W, fixed inside on a cable. The fixed one ends at the rear wall.",
        expert="Single PSU: 700 W slide-in or 450 W cabled. No redundancy."), parent="r260"),
    _r("riser", "cards", "Two card slots", (48, 33.3, 14, 5.6), dict(
        novice="Room for two extra cards, such as a faster network connection.",
        standard="A riser that holds two PCIe cards.", expert="Butterfly riser, 2 × PCIe."), parent="r260"),
    _r("boot", "cards", "Boot card", (63.4, 33.3, 9, 5.6), dict(
        novice="A small card with the software the server starts from.",
        standard="Dell's BOSS card: two small drives that hold the operating system, apart from the data disks.", expert="BOSS-N1, 2 × M.2."), parent="r260"),
    _r("processor", "board", "Processor", (48, 40.2, 24.4, 5.4), dict(
        novice="The part that does the computing, under a block of metal that carries its heat away.",
        standard="One Xeon E-2400 with up to eight cores, under its heat sink.", expert="1 × Xeon E-2400, up to 8 cores."), parent="r260"),
    _r("memory", "board", "Four memory slots", (48, 46.9, 24.4, 4.6), dict(
        novice="Four places for memory, where the server keeps what it is working on.",
        standard="Four slots for up to 128 GB of memory, beside the processor.", expert="4 × DDR5 UDIMM, 128 GB."), parent="r260"),
    _r("last-34", "room", "Last 34 mm", _span(R260_CABLED_MM, R260_MM, _LOW, _LOW_H), dict(
        novice="With the power supply that slides out, something still stands out behind the back of the case, 34 millimetres long. With the fixed supply this strip is free.",
        standard="The difference between the two builds: the case ends at 427 mm and the build with the sliding supply reaches 461.",
        expert="Zc less Zb, 34 mm: the slide-in PSU's overhang.")),
    _r("cables", "room", "Cables turn here", _span(R260_MM, R260_MM + CABLE_MM, _LOW, _LOW_H), dict(
        novice="Plugs and cables come out of the back and have to turn towards the side. If they are bent more sharply than this, they strain or break.",
        standard="75 mm for plugs and the bend of the cables. The figure is an assumption of this twin; thick power cords can need more.",
        expert="Bend allowance, 75 mm assumed.")),
    _r("spare", "room", "To spare, mm", _span(R260_MM + CABLE_MM, CABINET_MM, _LOW, _LOW_H), dict(
        novice="What is left before the back wall. Nothing needs it. It is what makes the difference between a door that closes and one that does not.",
        standard="What is left between the cables and the back wall. When the strip of 34 mm is free as well, its length is counted in here.",
        expert="Residual depth, including the PSU strip when free.")),
]

_PAGE = "https://www.dell.com/support/manuals/en-us/poweredge-r260/r260_ism/inside-the-system?guid=guid-59b7fa82-f062-4da4-ae07-7cf34e8b2f4b&lang=en-us"
_LABEL = "Inside the system, Dell PowerEdge R260 Installation and Service Manual"
#: When the pictures were last looked at, and their edges on that screen.
PICTURES_SEEN = "2026-12-29"
_FRAME = (223, 0, 1217, 813)
_FANS = [outline("fan-3", (830, 525, 1005, 572), _FRAME, 4, "Standard (STD) cooling fans"),
         outline("fan-2", (680, 502, 797, 550), _FRAME, 4, "Standard (STD) cooling fans")]

LIVE_PICTURES = [
    LivePicture(
        id="small-drives", label="Six small drives",
        image_url="https://dl.dell.com/content/guides/public/Html/r260_ism/images/GUID-3EA404E3-00AA-4913-93F6-68B7094DF25E-low.jpg", page_url=_PAGE, page_label=_LABEL,
        width=1500, height=1226, front="bottom", credit="Dell Technologies, shown from dell.com",
        caption="The R260 from above with small drives and the fixed supply. The front is at the bottom here, and on the left on the map.",
        hotspots=[outline("drives", (490, 588, 825, 727), _FRAME, 6, "Front drives"),
                  outline("join", (490, 575, 825, 588), _FRAME, 7, "Drive backplane"),
                  *_FANS,
                  outline("fan-1", (603, 438, 660, 520), _FRAME, 8, "High Performance (HPR) fan - Optional"),
                  outline("processor", (848, 256, 950, 415), _FRAME, 3, "Processor heatsink"),
                  outline("memory", (953, 238, 998, 432), _FRAME, 2, "DIMM slots"),
                  outline("supply", (440, 178, 583, 488), _FRAME, 9, "Power supply unit (cabled)"),
                  outline("riser", (650, 155, 845, 392), _FRAME, 11, "Butterfly Riser with 2x PCIe slots"),
                  outline("boot", (602, 148, 648, 350), _FRAME, 12, "BOSS N1 module")]),
    LivePicture(
        id="large-disks", label="Two large disks",
        image_url="https://dl.dell.com/content/guides/public/Html/r260_ism/images/GUID-D9D994DB-DCB5-4EF9-9C46-636AF4DDC026-low.jpg", page_url=_PAGE, page_label=_LABEL,
        width=1500, height=1226, front="bottom", credit="Dell Technologies, shown from dell.com",
        caption="The same server with two large disks. They sit in a cage behind the front panel, with cables where the board of plugs was.",
        hotspots=[outline("drives", (533, 522, 825, 727), _FRAME, 6, "Front drives"),
                  *_FANS,
                  outline("fan-1", (603, 438, 660, 485), _FRAME, 7, "Standard (STD) cooling fan"),
                  outline("supply", (440, 178, 583, 488), _FRAME, 8, "Power supply unit (cabled)")]),
]

ANATOMY = IdeaAnatomy(
    id="r260", name="PowerEdge R260", tagline="A flat server, short enough for a cabinet on the wall",
    height=54, left_caption="Front of the cabinet, seen from above", right_caption="Back wall",
    kind_labels={"cabinet": "the cabinet", "older": "the older server", "server": "the shorter server", "disks": "disks and what holds them", "board": "processor and memory",
                 "fan": "fans", "power": "power supply", "cards": "cards", "room": "room behind the server"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS), live_pictures=LIVE_PICTURES,
    overview=L(
        novice="This is a small, flat server for an office with no server room. Such an office often keeps it in a shallow cabinet on the wall. The model before it was so long that there was "
               "hardly any room left for the cables behind it, and the cabinet door would not close. This one is 102 millimetres shorter. In return, it no longer has four large disks that "
               "slide out of the front. It takes two, held by cables inside, and to change one of those the server has to be switched off.",
        plain="A small server that is 102 mm shorter than the one before it, so a shallow cabinet can close over it and its cables. What it lost is the large disks that could be changed "
              "while it ran. Small drives can still be changed that way.",
        standard="The PowerEdge R260 reaches 461 mm behind the front rail, where the R250 reached 563. In a cabinet of 600 mm that is the difference between 37 mm for the cables and room to spare. "
                 "The R250 could have four large disks that slide out. The R260 takes two on cables, so changing one stops the server. Small drives still slide out.",
        technical="1U, one Xeon E-2400. 461.14 mm to the furthest point, 426.6 mm with the cabled supply, against 563 mm for the R250. 3.5-inch bays go from four hot-swap to two cabled; "
                  "2.5-inch bays stay hot-swap.",
        expert="R260: 102 mm shorter than the R250; pays with 4 × LFF hot-swap down to 2 × LFF cabled."),
    stats=[Stat(label="Behind the front rail", value="461 mm, or 427 with the fixed supply"), Stat(label="The R250 before it", value="563 mm"), Stat(label="Height", value="1U, 43 mm"),
           Stat(label="Small drives", value="up to six, sliding"), Stat(label="Large disks", value="two, on cables"), Stat(label="Power supply", value="one, 450 or 700 W"),
           Stat(label="Processor", value="one, up to eight cores")],
)
