"""The XR8000r from the front above, one sled opened below, and Dell's pictures of both.

Outlines were traced by eye on Dell's pictures on 2026-12-29.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, LivePicture, Stat, outline, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_PLACE = dict(novice="One of four places in the box. A flat sled takes one of them. A tall sled takes two, one above the other. Yellow is a flat sled, blue a tall one, orange one that has stopped.",
              standard="One of the four places. A flat sled fills one, a tall sled the upper and the lower one together. Yellow stands for flat, blue for tall, orange for stopped.",
              expert="Half-width 1U position; a 2U sled spans two.")
_PSU = dict(novice="One of two power supplies. They feed all the servers in the box. If one fails, the other is meant to carry on alone.",
            standard="One of two supplies shared by all sleds, 800 to 1,800 W. Whether one alone carries four sleds at full load isn't stated on the pages read. Ask Dell for the sum.",
            expert="Shared PSU, 800 to 1,800 W. Check single-PSU load for four sleds.")

REGIONS = [
    _r("box", "box", "The box, from the front", (1.5, 1.5, 97, 23.5), dict(
        novice="The metal box the servers slide into. It stands in a cabinet at the foot of a mast, or in a small room behind a shop.",
        standard="The XR8000r chassis, 2U high and 430 mm deep, short enough for a cabinet outdoors.",
        expert="XR8000r, 2U, short depth.")),
    _r("place-1", "place", "Upper left", (3, 4.8, 38, 9.3), _PLACE, parent="box"),
    _r("place-2", "place", "Lower left", (3, 14.5, 38, 9.3), _PLACE, parent="box"),
    _r("place-3", "place", "Upper right", (42.5, 4.8, 38, 9.3), _PLACE, parent="box"),
    _r("place-4", "place", "Lower right", (42.5, 14.5, 38, 9.3), _PLACE, parent="box"),
    _r("psu-1", "power", "Supply 1", (83, 4.8, 14, 9.3), _PSU, parent="box"),
    _r("psu-2", "power", "Supply 2", (83, 14.5, 14, 9.3), _PSU, parent="box"),

    _r("sled", "box", "One sled, opened", (1.5, 28, 65, 25), dict(
        novice="One server out of the box, with its parts laid side by side. The upper row is what can be reached from the front, the lower row is inside. The strip on top exists only in the tall kind.",
        standard="A sled with its parts laid out: the front in the upper row, the inside in the lower one. The strip on top is what a tall sled has more.",
        expert="Sled, exploded. Top strip: 2U variant only.")),
    _r("extra-slots", "slots", "Card slots 2 and 3, in a tall sled only", (3, 31.3, 62, 5), dict(
        novice="Two more places for cards. They need height, and that is why the tall sled is tall.",
        standard="The two slots that a flat sled does without. They are the reason for the second unit of height.",
        expert="Slots 2 and 3, XR8620t only."), parent="sled"),
    _r("button", "front", "Power button", (3, 37.8, 9.5, 6.4), dict(
        novice="Each server has its own switch.", standard="Each sled is switched on and off by itself.", expert="Per-sled power button."), parent="sled"),
    _r("idrac", "front", "Remote control port", (14, 37.8, 13, 6.4), dict(
        novice="A socket through which somebody far away can look after this server, even when it is switched off.",
        standard="The port of Dell's iDRAC, for looking after the sled from a distance. Every sled has its own.",
        expert="iDRAC9 dedicated RJ45."), parent="sled"),
    _r("handle", "front", "Handle", (28.5, 37.8, 8.5, 6.4), dict(
        novice="The handle for pulling the server out of the box.", standard="Pulls the sled out to the front, where the cables are too.", expert="Sled handle."), parent="sled"),
    _r("network", "front", "Two network ports", (38.5, 37.8, 11.5, 6.4), dict(
        novice="Two sockets for fast network cables, if they were ordered.",
        standard="Two 25 Gb/s ports on the board, an option.", expert="2 × 25 GbE SFP28 LOM, optional."), parent="sled"),
    _r("slot-1", "slots", "Card slot 1", (51.5, 37.8, 13.5, 6.4), dict(
        novice="A place for one extra card, for instance a faster network. In a flat sled it is the only one, and the card must be a modest one.",
        standard="An x16 slot. In a flat sled it is the only one, for a card of up to 45 W.",
        expert="x16 Gen5 FHHL, 45 W in the XR8610t."), parent="sled"),
    _r("processor", "inside", "Processor", (3, 45.6, 13, 6.4), dict(
        novice="The part that does the computing. The flat and the tall sled take the same ones.",
        standard="One processor with up to 32 cores, the same choice as in the tall sled.", expert="1 × Xeon SP, up to 32 cores, 205 W."), parent="sled"),
    _r("memory", "inside", "Eight memory slots", (17.5, 45.6, 17, 6.4), dict(
        novice="Eight places for memory, as many as in the tall sled.",
        standard="Eight slots for up to 512 GB, as in the tall sled.", expert="8 × DDR5 RDIMM, 512 GB."), parent="sled"),
    _r("boot", "inside", "Start-up drives", (36, 45.6, 14, 6.4), dict(
        novice="Two small drives with the software the server starts from. There are no other places for drives in the flat sled.",
        standard="Two small drives on a card. The flat sled has no bays for more.", expert="BOSS-N1, 2 × M.2 2280."), parent="sled"),
    _r("fans", "inside", "Its own fans", (51.5, 45.6, 13.5, 6.4), dict(
        novice="Each server has its own fans, so it doesn't depend on its neighbor for air.",
        standard="Up to four fans in the flat sled and eight in the tall one. They are not shared.", expert="4 × cabled fans, 8 in the 2U sled."), parent="sled"),

    _r("servers", "count", "Servers at work", (70.5, 28, 28, 11.5), dict(
        novice="A count, not a part. Green are the servers that work, orange one that has stopped.",
        standard="Drawn here, not a part: the servers in the box, green at work and orange stopped.", expert="Hosts up and down."), grid=[4, 1]),
    _r("slots", "count", "Card slots at work", (70.5, 41.5, 28, 11.5), dict(
        novice="A count, not a part. Every slot in a working server is green. Those in a server that has stopped are orange. Six is the most that this box can have.",
        standard="Drawn here, not a part: the card slots in the sleds that are fitted. Six is the most the box can hold.", expert="Usable PCIe slots, six at most."), grid=[6, 1]),
]

_SLED_PAGE = "https://www.dell.com/support/manuals/en-us/poweredge-xr8610t/pexr8610t_ism_pub/system-configurations-front-view-for-poweredge-xr8610t?guid=guid-96501511-2c50-46fa-af4a-4ba45ebc2dad&lang=en-us"
_BOX_PAGE = "https://www.dell.com/support/manuals/en-gb/oth-xr8000r/xr8000r_ism_pub/system-configurations-front-view-for-poweredge-xr8000r?guid=guid-97f8c8a5-5a60-4ae4-b262-6277098fe0b7&lang=en-us"
#: When the pictures were last looked at, and their edges on that screen.
PICTURES_SEEN = "2026-12-29"
_FLAT, _TWO = (181, 162, 1259, 652), (0, 171, 1440, 642)
_BOTH = "One tall sled covers the upper and the lower place."

LIVE_PICTURES = [
    LivePicture(
        id="flat-sled", label="A flat sled",
        image_url="https://dl.dell.com/content/guides/public/Html/pexr8610t_ism_pub/images/GUID-7DF09D23-8E20-4885-B913-841DAA7D0428-low.jpg", page_url=_SLED_PAGE,
        page_label="Front view, Dell PowerEdge XR8610t Installation and Service Manual",
        width=1078, height=490, front="angled", credit="Dell Technologies, shown from dell.com",
        caption="The front of the XR8610t. The wide opening at the upper right is its one card slot.",
        hotspots=[outline("slot-1", (652, 333, 1046, 386), _FLAT, 1, "PCIe expansion card slot 1"),
                  outline("network", (868, 430, 1015, 470), _FLAT, 4, "SFP28 LAN on Motherboard (LOM) ports (optional)"),
                  outline("handle", (613, 475, 717, 497), _FLAT, 7, "Sled handle"),
                  outline("button", (346, 432, 389, 476), _FLAT, 11, "Sled power button"),
                  outline("idrac", (400, 350, 482, 400), _FLAT, 12, "iDRAC9 RJ45 dedicated port")]),
    LivePicture(
        id="two-tall", label="The box with two tall sleds",
        image_url="https://dl.dell.com/content/guides/public/Html/xr8000r_ism_pub/images/GUID-122297B9-726A-41C7-B4DB-BCB00948C9A2-low.png", page_url=_BOX_PAGE,
        page_label="Front view, Dell PowerEdge XR8000r Installation and Service Manual",
        width=1612, height=528, front="angled", credit="Dell Technologies, shown from dell.com",
        caption="The XR8000r filled with two tall sleds. No picture of Dell's with four flat ones was found.",
        hotspots=[outline("place-1", (140, 296, 628, 406), _TWO, 1, "XR8620t 2U sled", _BOTH), outline("place-2", (140, 407, 628, 517), _TWO, 1, "XR8620t 2U sled", _BOTH),
                  outline("place-3", (647, 296, 1135, 406), _TWO, 2, "XR8620t 2U sled", _BOTH), outline("place-4", (647, 407, 1135, 517), _TWO, 2, "XR8620t 2U sled", _BOTH),
                  outline("psu-1", (1150, 303, 1303, 403), _TWO, 3, "Power supply 1"), outline("psu-2", (1150, 417, 1303, 517), _TWO, 4, "Power supply 2")]),
]

ANATOMY = IdeaAnatomy(
    id="xr8610t", name="PowerEdge XR8610t", tagline="A flat server that slides into a box, four to a box",
    height=54.5, left_caption="Above: the box from the front. Below: one sled, opened", right_caption="What the box has at work",
    kind_labels={"box": "the box and a sled", "place": "places for sleds", "power": "power supplies", "slots": "card slots", "front": "on a sled's front", "inside": "inside a sled",
                 "count": "a count, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS), live_pictures=LIVE_PICTURES,
    overview=L(
        novice="This is a server shaped like a flat drawer. It slides into a metal box that can stand at the foot of a radio mast. The box takes two tall drawers or four of these flat ones. Each flat one computes as "
               "much as a tall one, so the box does twice the work, and when one breaks the site loses a quarter and not half. The price is room for extra cards. A tall one takes three, a flat one takes one.",
        plain="A half-height server for a small box. Four fit where two tall ones did, with the same processor and memory each. Each has one card slot and not three.",
        standard="The PowerEdge XR8610t is a sled 1U high for the 2U box XR8000r. Four fit in place of two tall ones, with the same processor socket and eight memory slots each. The box then has four servers and "
                 "four card slots, and with tall sleds two servers and six slots.",
        technical="Half-width 1U sled, one Xeon of up to 32 cores, 8 DIMMs, one x16 Gen5 slot for 45 W. Four to an XR8000r: 128 cores, 2 TB, 4 slots, against 64 cores, 1 TB and 6 slots with two XR8620t.",
        expert="4 × (1S, 8 DIMM, 1 slot) against 2 × (1S, 8 DIMM, 3 slots) in 2U. Fault domain 25% against 50%."),
    stats=[Stat(label="In one box", value="4 flat or 2 tall sleds"), Stat(label="Processor", value="one, up to 32 cores"), Stat(label="Memory", value="8 slots, 512 GB"),
           Stat(label="Card slots", value="1, for up to 45 W"), Stat(label="The tall sled", value="3 card slots"), Stat(label="Temperature", value="-5 to 55 °C"),
           Stat(label="The box", value="2U, 430 mm deep")],
)
