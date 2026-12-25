"""The R740xd drawn as blocks, and Dell's own photograph of it to compare with.

Outlines traced by eye on Dell's second figure, "mid drive tray and rear drive cage".
The tray hides the processors and memory and the rear cage hides the power supplies,
so those blocks carry no outline and are placed from the R740, which shares the board.
"""

from __future__ import annotations

from twinkit.poweredge import ChassisAnatomy, LivePicture, Part, SourceLink, Stat, Trace, build_regions, build_spots, describer

from .leveling import L
from .machine import C

TRACE = Trace(frame=(337, 82, 1057, 782), chassis=(388, 240, 1000, 632), front="left", map_height=58)
_FAN_Y = ((262, 314), (318, 370), (374, 427), (446, 496), (500, 552), (556, 610))

_MID = L(
    novice="Four more drives, on a tray that folds down over the processors and memory. It is clever and it has a price: these drives "
           "sit in the middle of the wind, so the air reaches the processors warmer and has less room to get through.",
    standard="The mid drive tray: up to four 3.5-inch drives on a hinged tray above the processors and memory. The drives stand in the air "
             "the processors need, so with this tray fitted Dell calls for lower heat sinks and limits processor wattage.",
    expert="Hinged mid tray, 4 × 3.5-inch, above CPUs and DIMMs. Low-profile heat sinks and a CPU wattage cap.")
_REAR = L(
    novice="Two more large drives, or four small ones, in a cage at the back. They are after the processors, so the air has already done "
           "its main job when it gets to them.",
    standard="The rear drive cage: two 3.5-inch or four 2.5-inch drives. It is downstream of the processors, so it takes card slots rather "
             "than cooling. Dell's photograph shows four 2.5-inch drives in it.",
    expert="Rear cage, 2 × 3.5-inch or 4 × 2.5-inch, downstream of the CPUs; costs riser space.")
_PLANE = L(
    novice="A small circuit board that these drives plug into.", standard="The backplane for these bays, cabled to the storage controller.",
    expert="Backplane for this cage.")
_EXPANDER = L(novice="A helper board that lets one storage controller talk to many drives by sharing its connections.",
              standard="The backplane expander: it fans the controller's few SAS links out to every bay in the machine.",
              expert="SAS expander for all three drive locations.")
_BOSS = L(novice="The start-up drive, on a card under the lid, so none of the big bays is spent on the operating system.",
          standard="The BOSS card: two mirrored M.2 drives on an internal PCIe card. Not visible in Dell's picture.",
          expert="Internal BOSS card, mirrored M.2.")

PARTS = [
    Part("bay", "storage", "Front drives", (390, 247, 503, 628)),
    Part("backplane", "storage", "Backplane", (504, 250, 517, 500), box=(19, 1.4, 3, 37), callout=1, vendor="Drive backplane"),
    Part("expander", "storage", "Expander", (519, 262, 566, 497), box=(22.4, 3.2, 7.4, 34.6), callout=2, vendor="Backplane expander card", desc=_EXPANDER),
    *[Part(f"fan-{i}", "cooling", f"Fan {i + 1}", (584, a, 628, b), callout=3, vendor="Cooling fan in the cooling fan assembly")
      for i, (a, b) in enumerate(_FAN_Y)],
    Part("mid-tray", "storage", "Mid drive tray", (642, 252, 784, 564), box=(40.6, 0.6, 6.4, 57), callout=4, vendor="Drives (4) in the mid drive tray",
         desc=_MID, note="Drawn beside the processors; in the machine it lies over them."),
    Part("dimm-b1", "memory", "DIMMs, CPU 2", box=(47.6, 0.6, 14.6, 9)), Part("cpu2", "cpu", "CPU 2", box=(47.6, 10, 14.6, 12)),
    Part("dimm-b2", "memory", "DIMMs, CPU 2", box=(47.6, 22.4, 14.6, 6.4)), Part("dimm-a1", "memory", "DIMMs, CPU 1", box=(47.6, 29.2, 14.6, 6.4)),
    Part("cpu1", "cpu", "CPU 1", box=(47.6, 36, 14.6, 12)), Part("dimm-a2", "memory", "DIMMs, CPU 1", box=(47.6, 48.4, 14.6, 9.2)),
    Part("mid-backplane", "storage", "Mid backplane", (785, 252, 794, 622), box=(62.8, 0.6, 2.8, 57), callout=5, vendor="Mid drive backplane", desc=_PLANE),
    Part("perc", "storage", "PERC", (796, 512, 838, 612), box=(66.4, 40.4, 7.4, 14.8), callout=10, vendor="Integrated storage controller card"),
    Part("idrac", "management", "iDRAC9", box=(66.4, 31.6, 7.4, 8)),
    Part("boss", "storage", "BOSS card", box=(66.4, 24.6, 12.8, 6), desc=_BOSS),
    Part("ndc", "expansion", "Network card (NDC)", box=(66.4, 17.6, 12.8, 6)),
    Part("psu-outer", "power", "Power supply", (1002, 294, 1032, 338), box=(66.4, 0.6, 12.8, 7.8), note="Only the handle shows; the supply is under the rear cage."),
    Part("psu-inner", "power", "Power supply", (1002, 368, 1032, 412), box=(66.4, 9, 12.8, 7.8), note="Only the handle shows; the supply is under the rear cage."),
    Part("rear-backplane", "storage", "Rear backplane", (886, 255, 896, 500), box=(79.9, 0.6, 2.8, 38), callout=6, vendor="Rear drive backplane", desc=_PLANE),
    Part("rear-drives", "storage", "Rear drives", (900, 268, 996, 490), callout=7, vendor="Drives (2 or 4) in the rear drive cage", desc=_REAR),
    Part("board", "board", "System board", (846, 512, 990, 600), callout=8, vendor="System board"),
    Part("riser1", "expansion", "Riser 1", (850, 602, 986, 624), box=(75, 53.9, 23.4, 3.6), callout=9, vendor="Expansion card riser 1"),
]

_MANUAL = "https://www.dell.com/support/manuals/en-us/poweredge-r740xd/per740xd_ism_pub/inside-the-system?guid=guid-00f928f9-b389-4317-950f-3666b64f69e9&lang=en-us"
LIVE_PICTURES = [LivePicture(
    id="three-places", label="Mid tray and rear cage",
    image_url="https://dl.dell.com/content/guides/public/Html/per740xd_ism_pub/images/GUID-3BF94F4E-9B46-4CAD-BA7F-F4A065B30AE3-low.jpg",
    page_url=_MANUAL, page_label="Inside the system, Dell EMC PowerEdge R740xd Installation and Service Manual",
    width=826, height=804, front="left",
    caption="The R740xd from above with drives in all three places: the front bay at the left, the tray over the processors in the middle and "
            "the cage at the back right.",
    credit="Dell Technologies, shown from dell.com", hotspots=build_spots(PARTS, TRACE))]

ANATOMY = ChassisAnatomy(
    id="r740xd", name="PowerEdge R740xd", form_factor="2U rack server", generation="14th generation (14G)", year=2017, width=100, height=58,
    overview=L(
        novice="The R740xd is an R740 with room for far more drives: \"xd\" stands for extreme disk. The front holds twelve large ones. When "
               "those are full there are two more places to put drives: a tray that folds down over the processors, and a cage at the back. "
               "Watch what each place costs, because they are not the same.",
        plain="The R740xd is an R740 with drives in three places: the front, a tray over the processors, and a cage at the rear. Each place "
              "costs the machine something different.",
        standard="The PowerEdge R740xd is the storage version of the R740: the same board, with 3.5-inch drives in three places. Twelve go in "
                 "the front, four on a tray above the processors and two in a cage at the rear, eighteen in all. The ledger counts bays; the "
                 "trace shows what each place asks of the fans.",
        technical="R740 board with 12 + 4 + 2 bays for 3.5-inch drives. The mid tray stands in the processors' airflow and brings a wattage "
                  "cap; the rear cage is downstream and costs riser space.",
        expert="14G 2S 2U storage chassis: 12 front, 4 mid, 2 rear LFF. Mid tray costs thermal headroom."),
    regions=build_regions(PARTS, TRACE, describer(L, C)),
    stats=[Stat(label="Drive bays (3.5-inch)", value="12 front + 4 middle + 2 rear = 18"), Stat(label="Processors", value="2 × Xeon Scalable"),
           Stat(label="Memory", value="24 DDR4 slots, up to 3 TB"), Stat(label="All-flash option", value="up to 24 × 2.5-inch NVMe at the front"),
           Stat(label="Power", value="two supplies, 495 to 2,400 W"), Stat(label="Height", value="2U")],
    sources=[SourceLink(label="Dell EMC PowerEdge R740xd service manual: Inside the system", url=_MANUAL)],
    live_pictures=LIVE_PICTURES,
)
