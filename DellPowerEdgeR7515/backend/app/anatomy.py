"""The R7515 drawn as blocks, and Dell's own picture of it to compare with.

Dell shows this machine from an angle, with the shroud and a riser lifted out above it, so the
outlines follow the perspective and the drawing is placed by hand from the order of the parts.
"""

from __future__ import annotations

from twinkit.poweredge import ChassisAnatomy, LivePicture, Part, SourceLink, Stat, Trace, build_regions, build_spots, describer

from .leveling import L
from .machine import C

TRACE = Trace(frame=(336, 96, 1058, 769), chassis=(336, 96, 1058, 769), front="angled", map_height=58)
_FAN = ((540, 453), (580, 472), (621, 494), (676, 525), (716, 547), (757, 569))
_LIFTED = "Dell shows it lifted out above the machine."

_LOM = L(novice="A small card with the server's own network sockets.", standard="The LOM riser card: the server's built-in network ports on a card of their own.",
         expert="LOM riser: onboard NIC ports.")
_BOSS = L(novice="The start-up drive, on a small card under the lid, so the front bays stay free for data.",
          standard="The BOSS card: two mirrored M.2 drives on an internal PCIe card. Not visible in Dell's picture.", expert="Internal BOSS card, mirrored M.2.")
_CPU = L(
    novice="The only processor, and the reason for this twin. There is no second one, not even an empty place for it. That sounds like less. But this one chip "
           "has enough connections for every drive and every card in the machine, and everything is equally close to it.",
    standard="The one processor socket: a 2nd- or 3rd-generation AMD EPYC of up to 64 cores. It owns all 16 memory slots and all 128 PCIe lanes, so nothing in "
             "the machine depends on a second processor being bought.",
    expert="1S EPYC 7002/7003, up to 64 cores, 8 channels, 128 Gen4 lanes. No remote anything.")

PARTS = [
    Part("bay", "storage", "Drive bay", [(353, 487), (664, 655), (664, 725), (355, 552)], box=(0.5, 0.5, 16, 57)),
    Part("backplane", "storage", "Backplane", [(366, 480), (470, 430), (758, 592), (660, 652)], box=(17.2, 0.5, 3.8, 57), callout=2,
         vendor="Drive backplane cover", note="Dell shows the cover; the backplane is under it."),
    *[Part(f"fan-{i}", "cooling", f"Fan {i + 1}", [(x - 20, y - 24), (x + 20, y - 4), (x + 20, y + 24), (x - 20, y + 4)], box=(22, 0.6 + 9.6 * i, 7.6, 8.8),
           callout=3, vendor="Fan (6)") for i, (x, y) in enumerate(_FAN)],
    Part("shroud", "cooling", "Air shroud", [(556, 226), (695, 226), (695, 248), (745, 214), (898, 312), (898, 330), (808, 398), (782, 385), (780, 350), (560, 276)],
         box=(30.4, 0.5, 3.2, 57), callout=8, vendor="Air shroud", note=_LIFTED),
    Part("dimm-far", "memory", "DIMMs", [(706, 480), (778, 434), (803, 447), (730, 496)], box=(34.4, 7.5, 20.6, 12.5)),
    Part("cpu1", "cpu", "The processor", [(735, 497), (800, 452), (862, 476), (798, 528)], box=(34.4, 20.6, 20.6, 16.8), callout=5, vendor="Heat sink", desc=_CPU),
    Part("dimm-near", "memory", "DIMMs", [(800, 540), (872, 492), (886, 500), (815, 552)], box=(34.4, 38, 20.6, 12.5), callout=4, vendor="Memory module sockets"),
    Part("board", "board", "System board", [(672, 468), (742, 428), (765, 440), (703, 478)], box=(56, 20.6, 14.4, 16.8), callout=11, vendor="System board"),
    Part("idrac", "management", "iDRAC9", box=(56, 9, 14.4, 11)),
    Part("perc", "storage", "PERC", [(872, 456), (908, 432), (962, 456), (905, 490), (885, 490)], box=(56, 38, 14.4, 12.5), callout=6,
         vendor="Internal PERC mini card and air shroud"),
    Part("psu-a", "power", "Power supply", [(648, 350), (682, 330), (758, 372), (742, 400), (706, 410)], box=(71.4, 0.6, 28, 9.4),
         note="Dell's picture shows the cage both supplies slide into."),
    Part("psu-b", "power", "Power supply", box=(71.4, 10.6, 28, 9.4)),
    Part("lom", "expansion", "LOM card", [(815, 405), (872, 388), (902, 402), (850, 438)], box=(71.4, 20.6, 28, 8), callout=7, vendor="LOM riser card", desc=_LOM),
    Part("riser1", "expansion", "Riser 1", [(785, 205), (850, 165), (852, 125), (1014, 205), (1010, 237), (915, 205), (915, 232), (830, 268), (820, 225)],
         box=(71.4, 29.2, 28, 18), callout=9, vendor="Riser 1B", note=_LIFTED),
    Part("boss", "storage", "BOSS card", box=(71.4, 47.8, 28, 9.4), desc=_BOSS),
]

_MANUAL = "https://www.dell.com/support/manuals/en-us/poweredge-r7515/per7515_ism_pub/inside-the-system?guid=guid-596ff001-4545-48e9-868e-bed545953db3&lang=en-us"
LIVE_PICTURES = [LivePicture(
    id="inside", label="Inside the system",
    image_url="https://dl.dell.com/content/guides/public/Html/per7515_ism_pub/images/GUID-8D0DF0B8-BD19-4A2A-A886-1CDD6E7ADF59-low.jpg",
    page_url=_MANUAL, page_label="Inside the system, Dell PowerEdge R7515 Installation and Service Manual",
    width=828, height=773, front="angled",
    caption="The R7515 from its front corner with the lid off: 24 drives across the front, six fans, one processor between its memory banks, and the air "
            "shroud and a riser lifted out above.",
    credit="Dell Technologies, shown from dell.com", hotspots=build_spots(PARTS, TRACE))]

ANATOMY = ChassisAnatomy(
    id="r7515", name="PowerEdge R7515", form_factor="2U rack server", generation="15th generation (15G)", year=2019, width=100, height=58,
    overview=L(
        novice="Most servers this size hold two processors. The R7515 holds one. A processor talks to drives and cards through tiny wires called lanes, and this "
               "one has 128 of them, more than two of its rivals put together had at the time. So one chip can feed twenty-four fast drives and still have "
               "some left for cards. This page spends those 128 lanes one group at a time.",
        plain="The R7515 is a two-unit server with a single AMD processor. That processor has 128 PCIe lanes, enough for 24 NVMe drives and two full cards. The page "
              "spends them.",
        standard="The PowerEdge R7515 is a 2U server with one socket for a 2nd- or 3rd-generation AMD EPYC. Its idea is in the PCIe lanes: one EPYC offers 128 of "
                 "them, where a two-socket Xeon server of the same years had 96 in all. Twenty-four NVMe drives at four lanes each take 96, and the last 32 feed "
                 "two full-width cards. The ledger always adds to 128, and none of it depends on a second processor.",
        technical="1S 2U on EPYC 7002/7003: 8 channels, 16 DIMMs, 128 Gen4 lanes. 24 × x4 NVMe is 96 lanes, leaving two x16. All I/O and memory are local.",
        expert="1S 2U EPYC: 128 lanes = 24 × x4 + 2 × x16. No NUMA hop across sockets."),
    regions=build_regions(PARTS, TRACE, describer(L, C)),
    stats=[Stat(label="Processor", value="1 × AMD EPYC, up to 64 cores"), Stat(label="Memory", value="16 DDR4 slots, up to 2 TB"),
           Stat(label="PCIe lanes", value="128, all from one processor"), Stat(label="Front drives", value="24 × 2.5-inch or 12 × 3.5-inch"),
           Stat(label="Power", value="two supplies, 750 to 1,600 W"), Stat(label="Height", value="2U")],
    sources=[SourceLink(label="Dell PowerEdge R7515 service manual: Inside the system", url=_MANUAL)],
    live_pictures=LIVE_PICTURES,
)
