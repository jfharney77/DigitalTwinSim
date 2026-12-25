"""The R740 drawn as blocks, and Dell's own photograph of it to compare with.

Outlines traced by eye on Dell's figure "Inside the system". It shows one processor
under its heat sink, the other socket under a yellow dust cover, and the shroud off.
The power supplies are under riser 3, so only their handles show.
"""

from __future__ import annotations

from twinkit.poweredge import ChassisAnatomy, LivePicture, Part, SourceLink, Stat, Trace, build_regions, build_spots, describer

from .leveling import L
from .machine import C

TRACE = Trace(frame=(337, 82, 1057, 782), chassis=(388, 240, 1000, 632), front="left", map_height=58)
_FAN_Y = ((262, 314), (318, 370), (374, 427), (446, 496), (500, 552), (556, 610))

_BOSS = L(
    novice="The start-up drive: a card with two small memory sticks that hold the same copy of the operating system. It is plugged "
           "in like any other card, under the lid. If one stick breaks the other carries on, but to replace the broken one the "
           "server has to be switched off and opened.",
    standard="The BOSS card: two M.2 drives in a hardware mirror on an ordinary PCIe card, in a riser under the lid. The mirror "
             "survives one failure, but the drives are not hot-plug, so replacing one means shutting the server down. The R750 "
             "moved this card to the rear wall. It is not visible in Dell's picture, and which slot it takes depends on the build.",
    expert="BOSS-S1, mirrored M.2 on an internal PCIe card. Not hot-plug: a swap needs the host down.")
_EXPANDER = L(
    novice="A helper board next to the backplane. It lets one storage controller talk to many drives by sharing its connections "
           "between them.",
    standard="The backplane expander: it fans the controller's few SAS links out to all the front bays.",
    expert="SAS expander for the front backplane.")

PARTS = [
    Part("bay", "storage", "Drive bay", (390, 247, 503, 628)),
    Part("backplane", "storage", "Backplane", (504, 250, 517, 500), box=(19, 1.4, 3, 37), callout=1, vendor="Drive backplane"),
    Part("expander", "storage", "Expander", (519, 262, 566, 497), box=(22.4, 3.2, 7.4, 34.6), callout=2, vendor="Backplane expander card", desc=_EXPANDER),
    *[Part(f"fan-{i}", "cooling", f"Fan {i + 1}", (584, a, 628, b), callout=3, vendor="Cooling fan in the cooling fan assembly")
      for i, (a, b) in enumerate(_FAN_Y)],
    Part("dimm-b1", "memory", "DIMMs, CPU 2", (636, 266, 758, 319), callout=4, vendor="Memory module"),
    Part("cpu2", "cpu", "CPU 2", (668, 324, 752, 392), callout=5, vendor="CPU2 processor and heat sink module socket (with dust cover)",
         note="Empty in Dell's photograph: the yellow cover protects the bare socket."),
    Part("dimm-b2", "memory", "DIMMs, CPU 2", (636, 396, 758, 442)),
    Part("dimm-a1", "memory", "DIMMs, CPU 1", (636, 444, 758, 490)),
    Part("cpu1", "cpu", "CPU 1", (658, 492, 770, 562), callout=12, vendor="CPU1 processor and heat sink module"),
    Part("dimm-a2", "memory", "DIMMs, CPU 1", (636, 565, 758, 613)),
    Part("perc", "storage", "PERC", (778, 510, 836, 612), callout=11, vendor="Integrated storage controller card"),
    Part("idrac", "management", "iDRAC9", box=(63.6, 29, 8.6, 8)),
    Part("riser3", "expansion", "Riser 3", (826, 252, 992, 412), box=(72.4, 0.6, 13.6, 19), callout=6, vendor="Expansion card riser 3"),
    Part("psu-outer", "power", "Power supply", (1002, 294, 1032, 338), box=(86.6, 0.6, 12.9, 9.2), note="Only the handle shows; the supply is under riser 3."),
    Part("psu-inner", "power", "Power supply", (1002, 368, 1032, 412), box=(86.6, 10.4, 12.9, 9.2), note="Only the handle shows; the supply is under riser 3."),
    Part("boss", "storage", "BOSS card", box=(72.4, 20.4, 27.1, 6.4), desc=_BOSS),
    Part("ndc", "expansion", "Network card (NDC)", (902, 432, 990, 482), callout=7, vendor="Network daughter card"),
    Part("riser2", "expansion", "Riser 2", (868, 482, 992, 508), box=(78.6, 36.1, 20.8, 3.9), callout=8, vendor="Expansion card riser 2"),
    Part("board", "board", "System board", (846, 512, 990, 600), callout=9, vendor="System board"),
    Part("riser1", "expansion", "Riser 1", (850, 602, 986, 624), box=(75, 53.9, 23.4, 3.6), callout=10, vendor="Expansion card riser 1"),
]

_MANUAL = "https://www.dell.com/support/manuals/en-us/oth-r740/per740_ism_pub/inside-the-system?guid=guid-f95c16ad-8559-4dbe-96aa-f2c61da09fe0&lang=en-us"
LIVE_PICTURES = [LivePicture(
    id="inside", label="Inside the system",
    image_url="https://dl.dell.com/content/guides/public/Html/per740_ism_pub/images/GUID-3867CDAC-53C6-468B-B0D3-B144B3C7F80E-low.jpg",
    page_url=_MANUAL, page_label="Inside the system, Dell PowerEdge R740 Installation and Service Manual",
    width=826, height=804, front="left",
    caption="The R740 from above with its lid and air shroud off: drive bay on the left, six fans, one processor fitted and one socket "
            "covered, and both power supplies at the top right under riser 3.",
    credit="Dell Technologies, shown from dell.com", hotspots=build_spots(PARTS, TRACE))]

ANATOMY = ChassisAnatomy(
    id="r740", name="PowerEdge R740", form_factor="2U rack server", generation="14th generation (14G)", year=2017,
    width=100, height=58,
    overview=L(
        novice="The R740 is the grandparent of the R760: two shelves tall, two processors, and for several years the server most "
               "companies meant when they said \"a server\". This page follows a small breakdown. One of its two start-up drives "
               "fails. The server keeps running, but to replace the broken part somebody has to switch it off, open it and start it "
               "again. The next generation changed exactly that.",
        plain="The R740 is Dell's 2017 two-processor, two-unit server. Its boot card sits under the lid, so replacing a failed boot "
              "drive means a shutdown, an open lid and a full restart. The page counts what that costs.",
        standard="The PowerEdge R740 is Dell's 14th-generation two-socket 2U server, from 2017: two Xeon Scalable processors, 24 DDR4 "
                 "slots on six channels each, and PCIe Gen3. Both power supplies sit in one rear corner. Its boot mirror is an ordinary "
                 "card on a riser, so the ledger here counts what replacing one of its drives costs in time switched off. The R750 "
                 "twin does the same job for nothing.",
        technical="14G two-socket 2U: Xeon Scalable, 24 DDR4 slots, six channels a socket, PCIe Gen3. Internal, cold-swap BOSS card: "
                  "a boot-drive swap costs shutdown, service and a full POST.",
        expert="14G, 2S 2U, Skylake/Cascade Lake-SP, Gen3. Internal BOSS-S1: cold swap, full POST."),
    regions=build_regions(PARTS, TRACE, describer(L, C)),
    stats=[Stat(label="Processors", value="2 × Xeon Scalable, up to 28 cores each"), Stat(label="Memory", value="24 DDR4 slots, up to 3 TB"),
           Stat(label="Front drives", value="16 × 2.5-inch or 8 × 3.5-inch"), Stat(label="Expansion", value="up to 8 PCIe Gen3 slots"),
           Stat(label="Boot", value="BOSS card, two M.2 drives, under the lid"), Stat(label="Power", value="two supplies, 495 to 2,400 W"),
           Stat(label="Height", value="2U")],
    sources=[SourceLink(label="Dell PowerEdge R740 service manual: Inside the system", url=_MANUAL),
             SourceLink(label="Dell PowerEdge R740 owner's manual (PDF), not opened for this twin",
                        url="https://downloads.dell.com/topicspdf/poweredge-r740_Owners-Manual2_en-us.pdf")],
    live_pictures=LIVE_PICTURES,
)
