"""The R750 drawn as blocks, and Dell's own picture of it to compare with.

The outlines were traced by eye on Dell's figure "Inside the system", drawn 864
pixels high. The figure shows the machine with its air shroud on and three
risers over the power supplies, so the memory, the front PERC and the network
card cannot be seen in it; those blocks are placed by the service manual's
description and carry no outline.
"""

from __future__ import annotations

from twinkit.poweredge import ChassisAnatomy, LivePicture, Part, SourceLink, Stat, Trace, build_regions, build_spots, describer

from .leveling import L
from .machine import C

TRACE = Trace(frame=(365, 0, 1030, 864), chassis=(470, 45, 925, 815), front="bottom", map_height=58)

_DUCT = "The heat sink is under this duct of the shroud, which carries the processor's number."
_FAN_X = ((488, 552), (556, 618), (622, 685), (708, 771), (775, 838), (841, 904))

_BOSS = L(
    novice="The start-up drive, and the reason this twin exists. It is a slim card with two small memory sticks that hold the "
           "same copy of the operating system. Its slot opens at the back of the server, so either stick can be pulled out and "
           "replaced while everything keeps running.",
    standard="The BOSS-S2 boot card: two M.2 drives in a hardware mirror, in a bay that opens at the rear. It is hot-plug, so a "
             "failed boot drive is replaced from the hot aisle with the lid on and the system running. The R740's BOSS card sat "
             "on a riser under the lid.",
    expert="BOSS-S2, mirrored M.2, rear-access and hot-plug. The R740's BOSS was an internal card.",
)
PARTS = [
    Part("bay", "storage", "Drive bay", (472, 684, 924, 806)),
    Part("backplane", "storage", "Backplane", (472, 630, 924, 678), callout=9, vendor="Drive backplane cover",
         note="Dell shows the cover; the backplane is under it."),
    Part("perc", "storage", "Front PERC", box=(24.4, 19, 6, 20)),
    *[Part(f"fan-{i}", "cooling", f"Fan {i + 1}", (a, 515, b, 578), callout=8, vendor="Cooling fan")
      for i, (a, b) in enumerate(_FAN_X)],
    Part("shroud", "cooling", "Air shroud", [(472, 330), (680, 330), (680, 298), (722, 298), (722, 330), (920, 330), (920, 502), (472, 502)],
         box=(61, 0.5, 3.4, 57), callout=7, vendor="Air shroud"),
    Part("dimm-b1", "memory", "DIMMs, CPU 2", box=(41.2, 0.4, 19.4, 9)),
    Part("cpu2", "cpu", "CPU 2", (546, 348, 637, 500), note=_DUCT),
    Part("dimm-b2", "memory", "DIMMs, CPU 2", box=(41.2, 21.8, 19.4, 7.1)),
    Part("dimm-a1", "memory", "DIMMs, CPU 1", box=(41.2, 29.2, 19.4, 7.1)),
    Part("cpu1", "cpu", "CPU 1", (756, 348, 848, 500), note=_DUCT),
    Part("dimm-a2", "memory", "DIMMs, CPU 1", box=(41.2, 48.5, 19.4, 9)),
    Part("board", "board", "System board", (757, 232, 795, 330), box=(65, 10, 6.4, 24), callout=6, vendor="System board"),
    Part("idrac", "management", "iDRAC9", box=(65, 35, 6.4, 9)),
    Part("riser4", "expansion", "Riser 4", (473, 68, 605, 298), box=(72, 0.5, 13, 19.4), callout=14, vendor="Riser 4"),
    Part("psu2", "power", "PSU 2", (480, 232, 560, 296), box=(85.6, 0.5, 13.9, 11), callout=12, vendor="Power supply unit (PSU 2)",
         note="Most of it is under riser 4."),
    Part("riser3", "expansion", "Riser 3", (630, 68, 758, 298), box=(78, 20.5, 21.5, 8), callout=13, vendor="Riser 3"),
    Part("ocp", "expansion", "OCP network card", box=(78, 29, 21.5, 7)),
    Part("riser2", "expansion", "Riser 2", (665, 232, 755, 326), box=(72, 20.5, 5.4, 15.5), callout=5, vendor="Riser 2 cage"),
    Part("boss", "storage", "BOSS-S2 boot card", (760, 40, 793, 230), box=(72, 37, 27.5, 4.2), callout=2, vendor="BOSS S2 module bay", desc=_BOSS,
         note="The end nearest the rear wall opens to the outside."),
    Part("riser1", "expansion", "Riser 1", (796, 68, 922, 298), box=(72, 42, 13, 15.5), callout=3, vendor="Riser 1"),
    Part("psu1", "power", "PSU 1", (852, 232, 918, 298), box=(85.6, 46.5, 13.9, 11), callout=4, vendor="Power supply unit (PSU 1)",
         note="Most of it is under riser 1."),
]

_MANUAL = "https://www.dell.com/support/manuals/en-us/poweredge-r750/per750_ism_pub/inside-the-system?guid=guid-86215914-c63d-48ee-9978-9eb22ee2149c&lang=en-us"

LIVE_PICTURES = [
    LivePicture(
        id="inside", label="Inside the system",
        image_url="https://dl.dell.com/content/guides/public/Html/per750_ism_pub/images/GUID-D84468AA-3809-4124-9470-60552547E06A-low.jpg",
        page_url=_MANUAL, page_label="Inside the system, Dell PowerEdge R750 Installation and Service Manual",
        width=1500, height=1950, front="bottom",
        caption="The R750 from above with its lid off and its air shroud on: drive bay at the bottom, six fans, the shroud over "
                "both processors and the memory, and risers 1, 3 and 4 over the two power supplies.",
        credit="Dell Technologies, shown from dell.com", hotspots=build_spots(PARTS, TRACE)),
]

ANATOMY = ChassisAnatomy(
    id="r750", name="PowerEdge R750", form_factor="2U rack server", generation="15th generation (15G)", year=2021,
    width=100, height=58,
    overview=L(
        novice="The R750 is the server that came just before the R760. It is two shelves tall and holds two processors. From the "
               "outside the two look like twins. This page is about one small thing that changed when the R750 replaced the R740: "
               "the little card that holds the operating system moved from under the lid to a slot at the back. That sounds "
               "minor. It means a common repair no longer needs the server switched off.",
        plain="The R750 is Dell's 2021 two-processor, two-unit server, the one before the R760. The change to watch is the boot "
              "card, which moved from under the lid to a slot in the back, so a failed boot drive no longer stops the server.",
        standard="The PowerEdge R750 is Dell's 15th-generation two-socket 2U server, from 2021: two 3rd-generation Xeon Scalable "
                 "processors, 32 DDR4 slots and PCIe Gen4. It sits between the R740 and the R760. Its one idea is in the rear "
                 "wall: the BOSS-S2 boot card is hot-plug from outside, so replacing a failed boot drive costs no downtime. The "
                 "R740 twin does the same job on a card under the lid and counts what it costs.",
        technical="15G two-socket 2U on 3rd-generation Xeon Scalable: 32 DDR4 slots, PCIe Gen4. The boot mirror becomes "
                  "rear-access and hot-plug (BOSS-S2), removing the R740's outage for a boot-drive swap.",
        expert="15G, 2S 2U, Ice Lake-SP, DDR4, Gen4. BOSS-S2 is rear hot-plug: zero-downtime boot-drive swap."),
    regions=build_regions(PARTS, TRACE, describer(L, C)),
    stats=[
        Stat(label="Processors", value="2 × 3rd-gen Xeon Scalable, up to 40 cores each"),
        Stat(label="Memory", value="32 DDR4 slots, up to 8 TB"),
        Stat(label="Front drives", value="24 × 2.5-inch or 12 × 3.5-inch"),
        Stat(label="Expansion", value="up to 8 PCIe Gen4 slots"),
        Stat(label="Boot", value="BOSS-S2, two M.2 drives, rear hot-plug"),
        Stat(label="Power", value="two supplies, 800 to 2,400 W"),
        Stat(label="Height", value="2U"),
    ],
    sources=[
        SourceLink(label="Dell PowerEdge R750 service manual: Inside the system", url=_MANUAL),
        SourceLink(label="Dell PowerEdge R750 technical guide (PDF), not opened for this twin",
                   url="https://i.dell.com/sites/csdocuments/product_docs/en/poweredge-r750-technical-guide.pdf"),
    ],
    live_pictures=LIVE_PICTURES,
)
