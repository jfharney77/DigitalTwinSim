"""The R7525 drawn as blocks, and Dell's own photograph of it to compare with.

Outlines traced by eye on Dell's figure "Inside the system", which has the shroud off. The blue
cables on both sides are the subject of this twin: Dell's table of board connectors calls the
connectors they use "XGMI/NVMe".
"""

from __future__ import annotations

from twinkit.poweredge import ChassisAnatomy, LivePicture, Part, SourceLink, Stat, Trace, build_regions, build_spots, describer

from .leveling import L
from .machine import C

TRACE = Trace(frame=(365, 0, 1030, 864), chassis=(470, 45, 925, 815), front="bottom", map_height=58)
_FAN_X = ((488, 553), (556, 619), (622, 686), (709, 772), (775, 838), (841, 904))

_LINKS = L(
    novice="Blue ribbon cables, and the heart of this twin. The same kind of connector on the board can do one of two jobs. With one cable it joins the two "
           "processors together. With another it runs to the front and feeds drives. Which job each connector does is decided when the server is built.",
    standard="Cabled PCIe connectors. Dell's connector table names them \"XGMI/NVMe\": each can carry a link between the two processors or lanes to the front "
             "drives, depending on the cable. In Dell's photograph they are the blue ribbons along both sides.",
    expert="Slimline connectors, xGMI or NVMe by cabling.")
_BLANK = L(novice="An empty place for cards, closed with a metal plate so the air goes where it should.",
           standard="A riser position closed with a blank in Dell's photograph. Fitting the riser adds slots, if there are lanes left to feed them.",
           expert="Riser blank; populate if lanes allow.")

PARTS = [
    Part("bay", "storage", "Drive bay", (472, 692, 924, 806)),
    Part("backplane", "storage", "Backplane", (472, 676, 922, 692), box=(17.2, 0.6, 3.2, 56.8), callout=10, vendor="Drive backplane"),
    Part("perc", "storage", "Front PERC", box=(21.2, 19, 7.6, 20)),
    *[Part(f"fan-{i}", "cooling", f"Fan {i + 1}", (a, 522, b, 585), callout=8, vendor="Cooling fan assembly") for i, (a, b) in enumerate(_FAN_X)],
    Part("dimm-b1", "memory", "DIMMs, CPU 2", (490, 342, 549, 490), callout=12, vendor="Memory DIMM socket for processor 2 (A,B,C,D)"),
    Part("cpu2", "cpu", "CPU 2", (551, 350, 633, 480), callout=13, vendor="Heat sink for processor 2"),
    Part("dimm-b2", "memory", "DIMMs, CPU 2", (637, 342, 697, 490)), Part("dimm-a1", "memory", "DIMMs, CPU 1", (699, 342, 760, 490)),
    Part("cpu1", "cpu", "CPU 1", (762, 350, 844, 480), callout=6, vendor="Heat sink for processor 1"),
    Part("dimm-a2", "memory", "DIMMs, CPU 1", (846, 342, 912, 490), callout=7, vendor="Memory DIMM socket for processor 1 (E,F,G,H)"),
    Part("links-b", "expansion", "Link or drive cables", (486, 262, 602, 336), box=(62.4, 0.6, 9.8, 15.8), desc=_LINKS),
    Part("board", "board", "System board", (582, 196, 662, 335), box=(62.4, 17, 9.8, 14), callout=14, vendor="System board"),
    Part("idrac", "management", "iDRAC9", box=(62.4, 31.6, 9.8, 9)),
    Part("links-a", "expansion", "Link or drive cables", (797, 262, 916, 336), box=(62.4, 41.2, 9.8, 16.2), desc=_LINKS),
    Part("psu2", "power", "PSU 2", (476, 114, 578, 304), box=(72.8, 0.6, 20.4, 12), callout=15, vendor="Power supply unit (PSU 2)"),
    Part("riser4", "expansion", "Riser 4", (475, 50, 608, 112), box=(93.8, 0.6, 5.7, 19), callout=17, vendor="Riser 4 blank", desc=_BLANK),
    Part("ocp", "expansion", "OCP network card", box=(72.8, 13.2, 20.4, 10.4)),
    Part("riser2", "expansion", "Riser 2", (664, 112, 758, 330), box=(72.8, 24.2, 20.4, 12.2), callout=5, vendor="Riser 2"),
    Part("riser3", "expansion", "Riser 3", (626, 50, 757, 111), box=(93.8, 20.2, 5.7, 19), callout=16, vendor="Riser 3 blank", desc=_BLANK),
    Part("boss", "storage", "BOSS-S2 boot card", (762, 66, 796, 232), box=(72.8, 37, 20.4, 4.4), callout=4, vendor="BOSS S2 card slot"),
    Part("psu1", "power", "PSU 1", (824, 88, 916, 304), box=(72.8, 45.4, 20.4, 12), callout=3, vendor="Power supply unit (PSU 1)"),
    Part("riser1", "expansion", "Riser 1", (796, 50, 920, 87), box=(93.8, 39.8, 5.7, 17.6), callout=2, vendor="Riser 1 blank", desc=_BLANK),
]

_MANUAL = "https://www.dell.com/support/manuals/en-us/oth-r7525/r7525_ism_pub/inside-the-system?guid=guid-be52d6ae-537d-4fca-b982-7da2d7f9939e&lang=en-us"
_BOARD = "https://www.dell.com/support/manuals/en-us/poweredge-r7525/r7525_ism_pub/system-board-connectors?guid=guid-1a4063fa-f53f-4f8e-90ce-fe498c8911b1&lang=en-us"
LIVE_PICTURES = [LivePicture(
    id="inside", label="Inside the system",
    image_url="https://dl.dell.com/content/guides/public/Html/r7525_ism_pub/images/GUID-CAD1ABDC-C42E-463A-8918-AC76BD741064-low.jpg",
    page_url=_MANUAL, page_label="Inside the system, Dell PowerEdge R7525 Installation and Service Manual",
    width=1500, height=1950, front="bottom",
    caption="The R7525 from above with its lid and shroud off: drive bay at the bottom, six fans, two processors between their memory banks, blue cables down "
            "both sides, and riser 2 between the two power supplies.",
    credit="Dell Technologies, shown from dell.com", hotspots=build_spots(PARTS, TRACE))]

ANATOMY = ChassisAnatomy(
    id="r7525", name="PowerEdge R7525", form_factor="2U rack server", generation="15th generation (15G)", year=2020, width=100, height=58,
    overview=L(
        novice="The R7525 has two AMD processors, and they need to talk to each other. They do it over cables that use the same wires as the drives and cards. So the "
               "builder has a choice. Give the processors four links and they talk quickly, or give them three, and use the wires that are freed for more drives and "
               "cards. This page makes that choice and shows both sides of the bill.",
        plain="In the R7525 the links between the two processors use the same lanes as drives and cards. With four links, 128 lanes are left for devices. With three, 160 "
              "are. The page makes the trade.",
        standard="The PowerEdge R7525 is a 2U server with two AMD EPYC processors. Each has 128 lanes, and the links between them are made from those same lanes, 16 from "
                 "each side. With the full four links, half of the 256 go to the processors' own conversation and 128 reach devices. Build it with three, and 160 do. "
                 "The ledger always adds to 256; the act moves one link's worth across.",
        technical="2S EPYC 7002/7003. xGMI links are x16 per side out of 128 lanes per socket: 4 links leave 128 for I/O, 3 leave 160. The same board connectors carry "
                  "xGMI or NVMe depending on the cable.",
        expert="2S EPYC: 4 × xGMI = 128 I/O lanes, 3 × xGMI = 160, at 3/4 of the socket-to-socket bandwidth."),
    regions=build_regions(PARTS, TRACE, describer(L, C)),
    stats=[Stat(label="Processors", value="2 × AMD EPYC, up to 64 cores each"), Stat(label="Memory", value="32 DDR4 slots, up to 4 TB"),
           Stat(label="PCIe lanes for devices", value="128 with four links, 160 with three"), Stat(label="Front drives", value="24 × 2.5-inch or 12 × 3.5-inch"),
           Stat(label="Boot", value="BOSS-S2, rear hot-plug"), Stat(label="Power", value="two supplies, 800 to 2,400 W"), Stat(label="Height", value="2U")],
    sources=[SourceLink(label="Dell PowerEdge R7525 service manual: Inside the system", url=_MANUAL),
             SourceLink(label="Dell PowerEdge R7525 service manual: System board connectors (\"XGMI/NVMe connector\"), read as a search excerpt", url=_BOARD)],
    live_pictures=LIVE_PICTURES,
)
