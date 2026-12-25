"""The R6525 drawn as blocks, and Dell's own photograph of it to compare with.

Outlines traced by eye on Dell's figure "Inside the system", where both processors, all 32
memory slots and the xGMI cables between the processors can be seen.
"""

from __future__ import annotations

from twinkit.poweredge import ChassisAnatomy, LivePicture, Part, SourceLink, Stat, Trace, build_regions, build_spots, describer

from .leveling import L
from .machine import C

TRACE = Trace(frame=(335, 172, 1059, 691), chassis=(366, 248, 1015, 620), front="left", map_height=58)
_FAN_Y = ((268, 342), (344, 418), (450, 522), (526, 598))

_XGMI = L(novice="Blue cables that join the two processors, so that each can use the other's memory. It works, but it is the long way round.",
          standard="The xGMI cables: links between the two processors, over which one reaches memory that belongs to the other.", expert="Cabled xGMI between sockets.")

PARTS = [
    Part("bay", "storage", "Drive bay", (368, 262, 461, 606)),
    Part("backplane", "storage", "Backplane", (462, 262, 473, 602), box=(15.1, 1.6, 2.8, 54), callout=1, vendor="Drive backplane"),
    Part("perc", "storage", "Front PERC", (468, 350, 528, 465), box=(18.4, 15.8, 6.6, 18), callout=2, vendor="Rear mounting front PERC module"),
    *[Part(f"fan-{i}", "cooling", f"Fan pair {i + 1}", (532, a, 605, b), callout=3, vendor="Dual fan module (4)") for i, (a, b) in enumerate(_FAN_Y)],
    Part("board", "board", "System board", (608, 255, 660, 312), callout=4, vendor="System board"),
    Part("dimm-b1", "memory", "DIMMs, CPU 2", (663, 260, 790, 312), callout=5, vendor="Memory DIMM socket for processor 2 (B1)"),
    Part("cpu2", "cpu", "CPU 2", (642, 314, 780, 381), callout=6, vendor="Heat sink for processor 2"),
    Part("dimm-b2", "memory", "DIMMs, CPU 2", (663, 384, 790, 433)),
    Part("dimm-a1", "memory", "DIMMs, CPU 1", (663, 435, 790, 484), callout=15, vendor="Memory DIMM socket for processor 1 (A1)"),
    Part("xgmi", "expansion", "xGMI cables", (606, 384, 658, 486), callout=16, vendor="xGMI cables", desc=_XGMI),
    Part("cpu1", "cpu", "CPU 1", (642, 488, 780, 556), callout=14, vendor="Heat sink for processor 1"),
    Part("dimm-a2", "memory", "DIMMs, CPU 1", (663, 558, 790, 608)),
    Part("riser3", "expansion", "Riser 3", (793, 326, 1000, 388), callout=7, vendor="Riser 3"),
    Part("riser2", "expansion", "Riser 2", (793, 406, 1010, 518), box=(66, 24.8, 33.2, 10.2), callout=13, vendor="Riser 2"),
    Part("idrac", "management", "iDRAC9", box=(66, 35.8, 13.4, 9)), Part("ocp", "expansion", "OCP network card", box=(80, 35.8, 19.2, 9)),
    Part("psu2", "power", "PSU 2", (823, 253, 1013, 308), callout=9, vendor="Power supply unit (PSU 2)"),
    Part("psu1", "power", "PSU 1", (823, 541, 1013, 592), callout=10, vendor="Power supply unit (PSU 1)"),
    Part("boss", "storage", "BOSS boot card", (834, 594, 892, 616), box=(70.6, 54, 28.8, 3.7), callout=12, vendor="BOSS slot"),
]

_MANUAL = "https://www.dell.com/support/manuals/en-gb/poweredge-r6525/r6525_ism_pub/inside-the-system?guid=guid-63eaddd2-61e7-4a37-af1f-551225ff8274&lang=en-us"
_MEMORY = "https://www.dell.com/support/manuals/en-us/poweredge-r6525/r6525_ism_pub/system-memory-guidelines?guid=guid-9e1fff44-fb33-4a66-8d3b-8c1410aa5088&lang=en-us"
LIVE_PICTURES = [LivePicture(
    id="inside", label="Inside the system",
    image_url="https://dl.dell.com/content/guides/public/Html/r6525_ism_pub/images/GUID-B1357F10-B77B-4BA3-A6AF-6131018AF9EB-low.jpg",
    page_url=_MANUAL, page_label="Inside the system, Dell PowerEdge R6525 Installation and Service Manual",
    width=830, height=596, front="left",
    caption="The R6525 from above with its lid off: drive bay on the left, four pairs of fans, two processors between their memory banks, the blue xGMI cables that "
            "join them, two risers and a power supply in each rear corner.",
    credit="Dell Technologies, shown from dell.com", hotspots=build_spots(PARTS, TRACE))]

ANATOMY = ChassisAnatomy(
    id="r6525", name="PowerEdge R6525", form_factor="1U rack server", generation="15th generation (15G)", year=2019, width=100, height=58,
    overview=L(
        novice="A processor with 64 cores is really a small town. Some cores live close to some of the memory and far from the rest. Normally the processor hides this and "
               "treats all its memory as one place. The R6525 has a setting that stops hiding it, and draws borders inside each processor: two halves, or four quarters. "
               "Nothing is added or taken away. This page changes the setting and watches what moves.",
        plain="Each EPYC processor in the R6525 can be presented as one, two or four memory neighbourhoods, by a firmware setting. The page steps through all three.",
        standard="The PowerEdge R6525 is a 1U server with two AMD EPYC processors and 32 memory slots. Its firmware offers a setting, NUMA nodes per socket, that presents each "
                 "processor as one, two or four regions, each with its own share of the eight memory channels. The sixteen channels never change; the ledger shows how "
                 "they are grouped. Smaller groups mean shorter trips and less bandwidth for a program that stays inside one.",
        technical="2S 1U EPYC 7002/7003. NPS1, 2 and 4 regroup eight channels per socket into nodes of 8, 4 or 2. Total bandwidth is constant; per-node bandwidth and latency "
                  "both fall.",
        expert="2S 1U EPYC. NPS1/2/4: 8, 4 or 2 channels per node; 16 in total, always."),
    regions=build_regions(PARTS, TRACE, describer(L, C)),
    stats=[Stat(label="Processors", value="2 × AMD EPYC, up to 64 cores each"), Stat(label="Memory", value="32 DDR4 slots on 16 channels"),
           Stat(label="NUMA nodes per socket", value="1, 2 or 4, set in firmware"), Stat(label="Front drives", value="10 × 2.5-inch or 4 × 3.5-inch"),
           Stat(label="Expansion", value="up to 3 PCIe Gen4 slots"), Stat(label="Power", value="two supplies, 800 to 1,400 W"), Stat(label="Height", value="1U")],
    sources=[SourceLink(label="Dell PowerEdge R6525 service manual: Inside the system", url=_MANUAL),
             SourceLink(label="Dell PowerEdge R6525 service manual: System memory guidelines (eight channels a processor, 32 slots), read as a search excerpt", url=_MEMORY)],
    live_pictures=LIVE_PICTURES,
)
