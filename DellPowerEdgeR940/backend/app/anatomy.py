"""The R940 drawn as blocks, and Dell's two pictures of it to compare with.

The module with the third and fourth processors sits on top of the first two, so no picture
from above can show all four. Dell drew the machine twice, and the page has both. In the
drawing here the two floors stand side by side. It is placed by hand for that reason.
"""

from __future__ import annotations

from twinkit.poweredge import ChassisAnatomy, LivePicture, Part, SourceLink, Stat, Trace, build_regions, build_spots, describer

from .leveling import L
from .machine import FULL

FOUR = Trace(frame=(334, 157, 1060, 708), chassis=(384, 250, 1005, 612), front="left", map_height=58)
TWO = Trace(frame=(349, 157, 1045, 708), chassis=(368, 250, 1000, 614), front="left", map_height=58)

_PEM = L(
    novice="The second floor. It is a tray with two more processors and 24 more memory places on it, and it lies on top of the first two. Without it the R940 is a "
           "two-processor server. With it, the same box is a four-processor one.",
    standard="The processor expansion module (PEM): a second board that is lowered over the first and carries processors 3 and 4 with 12 memory slots each. Dell's "
             "manual lowers it by its handle until it clicks into place.",
    expert="PEM: CPU3, CPU4 and 24 DIMM slots on a mezzanine over the system board.")
_EXP = L(novice="A helper board that lets one storage controller talk to many more drives than it has connections for.",
         standard="The expander board: fans one controller's SAS lanes out to 24 drive bays.", expert="SAS expander for the 24-bay backplane.")
_NV = L(novice="A battery for special memory sticks that remember what they held when the power fails.",
        standard="The NVDIMM-N battery. It powers those modules for the seconds they need to copy themselves to their own flash after a power cut.",
        expert="NVDIMM-N battery: holds up the save-to-flash.")
_BOSS = L(novice="The start-up drive, on a small card under the lid, so the front bays stay free for data.",
          standard="The BOSS card: two mirrored M.2 drives on an internal card. Dell does not label it in these pictures.", expert="Internal BOSS card.")

_FY = (0.6, 15.1, 29.6, 44.1)
_FANS = [(20.2, y) for y in _FY] + [(26.9, y) for y in _FY]
_FOUR_FANS = [(523, a, 558, b) for a, b in ((268, 348), (352, 432), (437, 517), (521, 604))] + [(561, a, 596, b) for a, b in ((268, 348), (352, 432), (437, 517), (521, 604))]
_TWO_FANS = [(509, a, 543, b) for a, b in ((268, 348), (352, 432), (437, 517), (521, 604))] + [(546, a, 582, b) for a, b in ((268, 348), (352, 432), (437, 517), (521, 604))]

#: One entry a part: its place in the drawing, and what it is.
PARTS = [
    Part("bay", "storage", "Drive bay", (387, 256, 486, 612), box=(0.5, 0.6, 12.4, 56.8)),
    Part("backplane", "storage", "Backplane", (487, 262, 496, 608), box=(13.5, 0.6, 2.6, 56.8), callout=1, vendor="Hard drive/SSD backplane with expander board"),
    Part("expander", "storage", "Expander board", (411, 338, 482, 512), box=(16.7, 10, 3, 24), desc=_EXP, note="Part of the same numbered item as the backplane."),
    Part("nvbattery", "power", "NVDIMM battery", (408, 550, 465, 602), box=(16.7, 40, 3, 17.4), callout=13, vendor="NVDIMM-N battery", desc=_NV),
    *[Part(f"fan-{i}", "cooling", f"Fan {i + 1}", _FOUR_FANS[i], box=(x, y, 6.1, 13.3), callout=2, vendor="Cooling fan (8)") for i, (x, y) in enumerate(_FANS)],
    Part("dimm-1a", "memory", "DIMMs, CPU 1", box=(33.8, 0.6, 18, 6)), Part("cpu1", "cpu", "CPU 1", box=(33.8, 7.2, 18, 13.8)),
    Part("dimm-1b", "memory", "DIMMs, CPU 1", box=(33.8, 21.6, 18, 6)), Part("dimm-2a", "memory", "DIMMs, CPU 2", box=(33.8, 30.4, 18, 6)),
    Part("cpu2", "cpu", "CPU 2", box=(33.8, 37, 18, 13.8)), Part("dimm-2b", "memory", "DIMMs, CPU 2", box=(33.8, 51.4, 18, 6)),
    Part("pem", "board", "Expansion module", (764, 351, 830, 515), box=(52.6, 0.6, 3.4, 56.8), callout=9, vendor="Processor expansion module (PEM)", desc=_PEM),
    Part("dimm-3a", "memory", "DIMMs, CPU 3", (650, 270, 695, 312), box=(56.6, 0.6, 18, 6)),
    Part("cpu3", "cpu", "CPU 3", (667, 318, 711, 384), box=(56.6, 7.2, 18, 13.8), callout=4, vendor="Heat sink (CPU3)"),
    Part("dimm-3b", "memory", "DIMMs, CPU 3", (650, 392, 695, 435), box=(56.6, 21.6, 18, 6), callout=12, vendor="Memory module (48)"),
    Part("dimm-4a", "memory", "DIMMs, CPU 4", (650, 437, 695, 480), box=(56.6, 30.4, 18, 6)),
    Part("cpu4", "cpu", "CPU 4", (667, 485, 711, 550), box=(56.6, 37, 18, 13.8), callout=11, vendor="Heat sink (CPU4)"),
    Part("dimm-4b", "memory", "DIMMs, CPU 4", (650, 560, 695, 600), box=(56.6, 51.4, 18, 6)),
    Part("shroud", "cooling", "Air shroud", (604, 262, 647, 606), box=(75.4, 0.6, 2.6, 56.8), callout=3, vendor="Air shroud",
         note="In the drawing it stands behind the processors. In the machine it covers them."),
    Part("psu2", "power", "PSU 2", box=(78.8, 0.6, 10, 8.4)),
    Part("riser-left", "expansion", "Left riser", (766, 262, 995, 349), box=(78.8, 9.6, 20.6, 9), callout=5, vendor="Left expansion card riser"),
    Part("perc", "storage", "PERC card", (850, 361, 988, 381), box=(78.8, 19.2, 20.6, 5), callout=6, vendor="Storage controller card"),
    Part("ndc", "expansion", "Network card", (880, 383, 990, 402), box=(78.8, 24.8, 20.6, 5), callout=7, vendor="Network daughter card riser"),
    Part("board", "board", "System board", (860, 408, 955, 512), box=(78.8, 30.4, 12, 8.6), callout=8, vendor="System board"),
    Part("idrac", "management", "iDRAC9", box=(91.4, 30.4, 8, 8.6)),
    Part("riser-right", "expansion", "Right riser", (766, 519, 995, 606), box=(78.8, 39.6, 20.6, 9), callout=10, vendor="Right expansion card riser"),
    Part("psu1", "power", "PSU 1", box=(78.8, 49.2, 10, 8.2)), Part("boss", "storage", "BOSS card", box=(89.6, 49.2, 9.8, 8.2), desc=_BOSS),
]

#: The same parts where Dell's other picture shows them.
_SEEN = [
    ("bay", (370, 256, 471, 612), None, ""), ("backplane", (472, 262, 481, 608), 1, "Hard drive/SSD backplane with expander board"),
    ("nvbattery", (393, 548, 450, 605), 9, "NVDIMM-N battery"),
    *[(f"fan-{i}", b, 2, "Cooling fan (8)") for i, b in enumerate(_TWO_FANS)],
    ("dimm-1a", (628, 270, 735, 315), None, ""), ("cpu1", (653, 320, 740, 385), 3, "Heat sink (CPU1)"),
    ("dimm-1b", (628, 390, 735, 433), 8, "Memory module (24)"), ("dimm-2a", (628, 435, 735, 478), None, ""),
    ("cpu2", (653, 482, 740, 548), 7, "Heat sink (CPU2)"), ("dimm-2b", (628, 553, 735, 600), None, ""),
    ("perc", (835, 364, 985, 382), 4, "Storage controller card"), ("ndc", (888, 384, 985, 404), 5, "Network daughter card riser"),
    ("board", (866, 408, 950, 512), 6, "System board"),
]
_BY_ID = {p.id: p for p in PARTS}
_TWO_PARTS = [Part(i, _BY_ID[i].kind, _BY_ID[i].label, pic, callout=n, vendor=v) for i, pic, n, v in _SEEN]

_MANUAL = "https://www.dell.com/support/manuals/en-uk/poweredge-r940/per940_ism_pub/inside-the-system?guid=guid-eff4c9a5-2f73-4054-aae0-64a31f4a6fb7&lang=en-us"
_OVERVIEW = "https://www.dell.com/support/manuals/en-us/poweredge-r940/per940_ism_pub/dell-emc-poweredge-r940-system-overview?guid=guid-9a2dcec7-835d-4e36-a13f-09bc81deead8&lang=en-us"
_SHARED = dict(page_url=_MANUAL, page_label="Inside the system, Dell PowerEdge R940 Installation and Service Manual", front="left",
               credit="Dell Technologies, shown from dell.com")
LIVE_PICTURES = [
    LivePicture(id="four", label="With four processors", image_url="https://dl.dell.com/content/guides/public/Html/per940_ism_pub/images/GUID-A4AC3CC5-99AD-46CD-B52D-D250BB06BD37-low.jpg", width=833, height=633,
                caption="The R940 from above with the expansion module in: drives on the left, eight fans in two columns, the module with processors 3 and 4, and the "
                        "risers at the rear. Processors 1 and 2 are underneath and cannot be seen.",
                hotspots=build_spots(PARTS, FOUR), **_SHARED),
    LivePicture(id="two", label="With two processors", image_url="https://dl.dell.com/content/guides/public/Html/per940_ism_pub/images/GUID-A5C97B4F-EA0E-4178-938E-93F21C26F27A-low.jpg", width=799, height=633,
                caption="The same machine without the expansion module: processors 1 and 2 and their 24 memory slots on the system board.",
                hotspots=build_spots(_TWO_PARTS, TWO), **_SHARED),
]

ANATOMY = ChassisAnatomy(
    id="r940", name="PowerEdge R940", form_factor="3U rack server", generation="14th generation (14G)", year=2017, width=100, height=58,
    overview=L(
        novice="Four processors take up a lot of floor. The R940 is only three shelves tall, so it does what cities do: it builds upwards. Two processors sit on the main board. "
               "Two more sit on a tray that is lowered on top of them. Dell sells it both ways, and this page starts with the ground floor and then adds the second.",
        plain="The R940 fits four processors in three rack units by putting two of them on a second level. This page starts with two and lowers in the module with the "
              "others.",
        standard="The PowerEdge R940 is Dell's 14th-generation four-socket server, in 3U. Two processors and 24 memory slots are on the system board. The other two "
                 "processors, with 24 more slots, are on a processor expansion module that lies over them. Dell sells the machine with and without it. The ledger counts "
                 "memory slots by floor: 24 and none, then 24 and 24.",
        technical="14G 4S 3U: CPU1 and CPU2 on the planar, CPU3 and CPU4 on the PEM above, 12 DIMM slots each, 48 in all. Dell's overview ties the 8-drive build to two "
                  "processors and the 24-drive build to four.",
        expert="14G 4S 3U. Planar 2S/24 DIMM + PEM 2S/24 DIMM. UPI between floors."),
    regions=build_regions(PARTS, FOUR, describer(L, FULL)),
    stats=[Stat(label="Processors", value="2, or 4 with the expansion module"), Stat(label="Memory", value="24 DDR4 slots, or 48 with the module"),
           Stat(label="Most memory", value="3 TB with two processors, 6 TB with four"), Stat(label="Front drives", value="8 or 24 × 2.5-inch"),
           Stat(label="Fans", value="8, in two rows"), Stat(label="Height", value="3U")],
    sources=[SourceLink(label="Dell PowerEdge R940 service manual: Inside the system", url=_MANUAL),
             SourceLink(label="Dell PowerEdge R940 service manual: System overview (two and four processors, 24 and 48 slots), read as a search excerpt", url=_OVERVIEW)],
    live_pictures=LIVE_PICTURES,
)
