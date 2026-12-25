"""The R650 drawn as blocks, and Dell's own photograph of it to compare with.

Outlines traced by eye on Dell's figure "Inside the system with front mounting fPERC". One
socket is empty and the shroud is off. The network card is under the risers.
"""

from __future__ import annotations

from twinkit.poweredge import ChassisAnatomy, LivePicture, Part, SourceLink, Stat, Trace, build_regions, build_spots, describer

from .leveling import L
from .machine import C

TRACE = Trace(frame=(385, 0, 1009, 864), chassis=(486, 45, 915, 810), front="bottom", map_height=58)
_FAN_X = ((510, 592), (598, 682), (719, 803), (807, 891))

_PERC = L(
    novice="The storage controller, and the point of this twin. It looks after the drives as a team, so one can fail without losing anything. Look where "
           "it is: at the front, right beside the drives, in a space no other card could use. In many servers this card sits at the back and takes one of "
           "the few places for add-in cards.",
    standard="The front PERC (fPERC): a RAID controller mounted beside the drive bay and plugged straight into the backplane. It reaches the processor by "
             "cable, so it uses none of the three riser slots. Dell also offers it mounted behind the backplane.",
    expert="fPERC on the backplane, cabled to the CPU. Zero riser slots.")

PARTS = [
    Part("bay", "storage", "Drive bay", (487, 676, 735, 800)),
    Part("perc", "storage", "Front PERC", (738, 676, 868, 772), callout=13, vendor="fPERC", desc=_PERC),
    Part("backplane", "storage", "Backplane", (487, 658, 912, 674), box=(18, 0.6, 3.2, 56.8), callout=12, vendor="Drive backplane"),
    *[Part(f"fan-{i}", "cooling", f"Fan pair {i + 1}", (a, 552, b, 640), callout=1, vendor="Cooling fan") for i, (a, b) in enumerate(_FAN_X)],
    Part("board", "board", "System board", (488, 486, 758, 536)),
    Part("dimm-b1", "memory", "DIMMs, CPU 2", (488, 332, 550, 482), callout=2, vendor="Memory DIMM socket for processor 2 (B2)"),
    Part("cpu2", "cpu", "CPU 2", (555, 342, 631, 458), note="Empty in Dell's photograph: the frame has no processor or heat sink in it."),
    Part("dimm-b2", "memory", "DIMMs, CPU 2", (640, 332, 697, 482)),
    Part("dimm-a1", "memory", "DIMMs, CPU 1", (699, 332, 756, 482), callout=11, vendor="Memory DIMM socket for processor 1 (A6)"),
    Part("cpu1", "cpu", "CPU 1", (762, 342, 842, 508), callout=10, vendor="Heat sink for processor 1"),
    Part("dimm-a2", "memory", "DIMMs, CPU 1", (846, 332, 912, 482)),
    Part("riser3", "expansion", "Riser 3", (572, 62, 646, 325), callout=3, vendor="Riser 3"),
    Part("riser2", "expansion", "Riser 2", (650, 62, 800, 322), box=(63.8, 22.4, 33.8, 13.8), callout=4, vendor="Riser 2"),
    Part("ocp", "expansion", "OCP network card", box=(71, 36.8, 26.6, 7.4)),
    Part("idrac", "management", "iDRAC9", box=(63.8, 36.8, 6.6, 7.4)),
    Part("psu2", "power", "PSU 2", (487, 65, 552, 292), callout=6, vendor="Power supply unit (PSU 2)"),
    Part("psu1", "power", "PSU 1", (820, 65, 884, 292), callout=7, vendor="Power supply unit (PSU 1)"),
    Part("boss", "storage", "BOSS-S2 boot card", (886, 206, 909, 274), box=(68, 54.2, 29.6, 3.6), callout=9, vendor="BOSS S2 module",
         note="It slides in beside PSU 1 and opens at the rear."),
]

_MANUAL = "https://www.dell.com/support/manuals/en-us/poweredge-r650/per650_ism_pub/inside-the-system?guid=guid-66eea213-2bf5-4f02-a8c5-f73e17eb0b93&lang=en-us"
LIVE_PICTURES = [LivePicture(
    id="front-perc", label="Front-mounted PERC",
    image_url="https://dl.dell.com/content/guides/public/Html/per650_ism_pub/images/GUID-C3249F75-447B-4509-A447-081CB0A10DC8-low.jpg",
    page_url=_MANUAL, page_label="Inside the system, Dell PowerEdge R650 Installation and Service Manual",
    width=1207, height=1670, front="bottom",
    caption="The R650 from above with its lid and shroud off: drive bay and front PERC at the bottom, four pairs of fans, one processor fitted, two "
            "risers and a power supply in each rear corner.",
    credit="Dell Technologies, shown from dell.com", hotspots=build_spots(PARTS, TRACE))]

ANATOMY = ChassisAnatomy(
    id="r650", name="PowerEdge R650", form_factor="1U rack server", generation="15th generation (15G)", year=2021, width=100, height=58,
    overview=L(
        novice="The R650 is one shelf tall and does the same work as the R750, which is two. In a server this thin there is room for only three add-in cards. "
               "So it matters a great deal which parts use one up. The card that looks after the drives used to. In this server it moved to the front, next "
               "to the drives, and all three places stay free.",
        plain="The R650 is Dell's 2021 one-unit, two-processor server. It has only three card slots, so its RAID controller was moved to the front, beside "
              "the drives, where it uses none of them.",
        standard="The PowerEdge R650 is Dell's 15th-generation two-socket 1U server: the R750's processors and 32 memory slots in half the height. It offers up "
                 "to three PCIe Gen4 slots. The one idea here is the front PERC: a RAID controller mounted beside the drives and cabled to the board, so "
                 "protecting the drives costs no slot. The ledger spends the three slots one card at a time.",
        technical="15G 2S 1U, 32 DDR4 slots, up to three Gen4 x16 slots. The fPERC mounts on the backplane and cables to the CPU, leaving every riser slot "
                  "for I/O.",
        expert="15G 2S 1U, Ice Lake-SP. fPERC on the backplane: 3 of 3 riser slots free."),
    regions=build_regions(PARTS, TRACE, describer(L, C)),
    stats=[Stat(label="Processors", value="2 × 3rd-gen Xeon Scalable, up to 40 cores each"), Stat(label="Memory", value="32 DDR4 slots, up to 8 TB"),
           Stat(label="Front drives", value="10 × 2.5-inch or 4 × 3.5-inch"), Stat(label="Expansion", value="up to 3 PCIe Gen4 slots"),
           Stat(label="RAID", value="front-mounted PERC 11, no slot used"), Stat(label="Boot", value="BOSS-S2, rear hot-plug"),
           Stat(label="Power", value="two supplies, 800 to 1,400 W"), Stat(label="Height", value="1U")],
    sources=[SourceLink(label="Dell PowerEdge R650 service manual: Inside the system", url=_MANUAL),
             SourceLink(label="Dell PowerEdge R650 service manual: BOSS S2 kit (two M.2 SSDs), read as a search excerpt",
                        url="https://www.dell.com/support/manuals/en-us/poweredge-r650/per650_ism_pub/boss-s2-kit?guid=guid-cc5c02d4-2645-491f-b49d-4dc5ceb4ca97&lang=en-us")],
    live_pictures=LIVE_PICTURES,
)
