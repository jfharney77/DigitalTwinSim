"""The R640 drawn as blocks, and Dell's own photograph of it to compare with.

Outlines traced by eye on Dell's figure "Inside the system - 1 PCIe expansion riser", which has
one processor fitted, one socket covered, and a cage for two drives at the rear.
"""

from __future__ import annotations

from twinkit.poweredge import ChassisAnatomy, LivePicture, Part, SourceLink, Stat, Trace, build_regions, build_spots, describer

from .leveling import L
from .machine import C

TRACE = Trace(frame=(68, 0, 1327, 864), chassis=(88, 92, 1250, 765), front="left", map_height=58)
_FAN_Y = ((135, 204), (207, 276), (280, 346), (350, 414), (447, 512), (520, 585), (592, 655), (660, 725))

_REAR = L(
    novice="Room for two more small drives at the back. In a server this thin, space at the back is precious: these drives sit where add-in cards "
           "could have gone.",
    standard="An optional rear cage for two 2.5-inch drives. In 1U it competes with the card slots for the same space.",
    expert="Optional 2 × 2.5-inch rear cage, at the cost of riser space.")
_BOSS = L(novice="The start-up drive, on a small card inside, so the front bays stay free for data.",
          standard="The BOSS card: two mirrored M.2 drives on an internal PCIe card. Not visible in Dell's picture.",
          expert="Internal BOSS card, mirrored M.2.")

PARTS = [
    Part("bay", "storage", "Drive bay", (120, 132, 360, 740), callout=2, vendor="Hard drive cage"),
    Part("backplane", "storage", "Backplane", (362, 125, 380, 755), box=(24, 2.6, 3.4, 54), callout=18, vendor="Hard drive backplane"),
    *[Part(f"fan-{i}", "cooling", f"Fan {i + 1}", (424, a, 542, b), callout=7, vendor="Cooling fan") for i, (a, b) in enumerate(_FAN_Y)],
    Part("shroud", "cooling", "Air shroud", (566, 98, 618, 762), callout=8, vendor="Air shroud"),
    Part("dimm-b1", "memory", "DIMMs, CPU 2", (622, 125, 820, 205)),
    Part("cpu2", "cpu", "CPU 2", (660, 214, 824, 342), callout=10, vendor="Processor 2 slot", note="Empty in Dell's photograph, under a cover and an air blank."),
    Part("dimm-b2", "memory", "DIMMs, CPU 2", (622, 352, 820, 430)), Part("dimm-a1", "memory", "DIMMs, CPU 1", (622, 434, 820, 512)),
    Part("cpu1", "cpu", "CPU 1", (643, 518, 842, 650), callout=15, vendor="Processor 1"),
    Part("dimm-a2", "memory", "DIMMs, CPU 1", (622, 655, 820, 742)),
    Part("board", "board", "System board", (845, 165, 908, 352)),
    Part("idrac", "management", "iDRAC9", box=(65.4, 23.4, 8, 6)),
    Part("boss", "storage", "BOSS card", box=(65.4, 30.2, 8, 7), desc=_BOSS),
    Part("perc", "storage", "PERC", (852, 535, 955, 698), callout=14, vendor="Integrated storage controller card"),
    Part("ndc", "expansion", "Network", box=(75.4, 26, 6.6, 20)),
    Part("psu-a", "power", "Power supply", (945, 100, 1248, 238), note="Dell shows it without a number."),
    Part("psu-b", "power", "Power supply", (945, 241, 1248, 380), note="Dell shows it without a number."),
    Part("rear-drives", "storage", "Rear drives", (1050, 387, 1246, 632), callout=11, vendor="Rear hard drive module", desc=_REAR),
    Part("riser1", "expansion", "Riser 1", (985, 645, 1245, 756), callout=12, vendor="Expansion riser 1"),
]

_MANUAL = "https://www.dell.com/support/manuals/en-us/oth-r640/per640_ism_pub/inside-the-system?guid=guid-3f3b99cc-d6ee-4d5c-9cc1-51f98e96b084&lang=en-us"
LIVE_PICTURES = [LivePicture(
    id="inside", label="Inside the system",
    image_url="https://dl.dell.com/content/guides/public/Html/per640_ism_pub/images/GUID-6978014C-97AE-4F03-BFBE-A381FD45D5EC-low.jpg",
    page_url=_MANUAL, page_label="Inside the system, Dell EMC PowerEdge R640 Installation and Service Manual",
    width=1636, height=1123, front="left",
    caption="The R640 from above: drive cage on the left, eight fans with orange clips, one processor fitted and one socket covered, both power "
            "supplies at the top right, and two drives at the rear.",
    credit="Dell Technologies, shown from dell.com", hotspots=build_spots(PARTS, TRACE))]

ANATOMY = ChassisAnatomy(
    id="r640", name="PowerEdge R640", form_factor="1U rack server", generation="14th generation (14G)", year=2017, width=100, height=58,
    overview=L(
        novice="The R640 is the R740 squashed to half its height. It takes the same processors and the same memory. So why does the taller one exist? "
               "This page sets both the same job, housing forty processors, and counts what the thin one saves and what it gives up.",
        plain="The R640 has the R740's processors and memory in half the height. The page houses forty processors both ways and counts the rack space "
              "saved and the card slots lost.",
        standard="The PowerEdge R640 is Dell's 14th-generation two-socket 1U server. It has the same two Xeon Scalable sockets and the same 24 DDR4 slots as "
                 "the 2U R740. What it does not have is height, and height is where cards and large drives go. The act houses forty processors in "
                 "R640s and in R740s and keeps both sums: rack units and card slots.",
        technical="14G 2S 1U with the R740's sockets and DIMM count. Density trade: half the rack units per socket, three slots against eight, eight small "
                  "fans against six large ones.",
        expert="R740 compute in 1U: half the U per socket, 3 slots against 8."),
    regions=build_regions(PARTS, TRACE, describer(L, C)),
    stats=[Stat(label="Processors", value="2 × Xeon Scalable, up to 28 cores each"), Stat(label="Memory", value="24 DDR4 slots, up to 3 TB"),
           Stat(label="Front drives", value="10 × 2.5-inch or 4 × 3.5-inch"), Stat(label="Expansion", value="up to 3 PCIe Gen3 slots"),
           Stat(label="Fans", value="8, where the R740 has 6"), Stat(label="Power", value="two supplies, 495 to 1,600 W"), Stat(label="Height", value="1U")],
    sources=[SourceLink(label="Dell EMC PowerEdge R640 service manual: Inside the system", url=_MANUAL)],
    live_pictures=LIVE_PICTURES,
)
