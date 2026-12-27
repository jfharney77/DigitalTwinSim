"""The R660 drawn as blocks, and Dell's own picture of it to compare with.

Outlines traced by eye on Dell's second figure, which has the risers out so that the rear of
the board can be seen, and the shroud pushed back off the heat sinks.
"""

from __future__ import annotations

from twinkit.poweredge import ChassisAnatomy, LivePicture, Part, SourceLink, Stat, Trace, build_regions, build_spots, describer

from .leveling import L
from .machine import C

TRACE = Trace(frame=(376, 0, 1018, 864), chassis=(496, 75, 912, 828), front="bottom", map_height=58)
_FAN_X = ((518, 600), (603, 686), (724, 805), (808, 890))

_REAR_IO = L(novice="A small board at the back with the sockets a person plugs into: the management port, a USB port and a screen.",
             standard="The rear I/O board: the dedicated iDRAC port, USB and video on a board of their own, so a damaged connector does not cost the system board.",
             expert="Rear I/O board: iDRAC port, USB, VGA.")
_LOM = L(novice="An optional card with two ordinary network sockets, or the part that connects a smart network card to the management computer.",
         standard="The place for a LOM card with two 1 GbE ports, or for the MIC card that links a DPU to iDRAC.",
         expert="LOM (2 × 1 GbE) or MIC for a DPU.")

PARTS = [
    Part("bay", "storage", "Drive bay", (499, 704, 910, 800)),
    Part("backplane", "storage", "Backplane", (498, 686, 910, 703), box=(17, 0.6, 3.2, 56.8), callout=12, vendor="Backplane"),
    Part("perc", "storage", "Front PERC", box=(20.8, 36, 6.6, 18)),
    *[Part(f"fan-{i}", "cooling", f"Fan pair {i + 1}", (a, 536, b, 618), callout=1, vendor="Cooling fans") for i, (a, b) in enumerate(_FAN_X)],
    Part("shroud", "cooling", "Air shroud", (498, 469, 912, 533), callout=2, vendor="Air shroud"),
    Part("dimm-b1", "memory", "DIMMs, CPU 2", (504, 322, 562, 467)),
    Part("cpu2", "cpu", "CPU 2", (566, 336, 643, 455), callout=3, vendor="Heat sink for processor 2"),
    Part("dimm-b2", "memory", "DIMMs, CPU 2", (648, 322, 703, 467)), Part("dimm-a1", "memory", "DIMMs, CPU 1", (704, 322, 759, 467)),
    Part("cpu1", "cpu", "CPU 1", (765, 336, 843, 455), callout=10, vendor="Heat sink for processor 1"),
    Part("dimm-a2", "memory", "DIMMs, CPU 1", (848, 322, 906, 467), callout=11, vendor="Memory DIMM sockets"),
    Part("board", "board", "System board", (590, 198, 818, 318), box=(68, 13.2, 15.6, 22)),
    Part("idrac", "management", "iDRAC9", box=(68, 35.8, 15.6, 9)),
    Part("rear-io", "expansion", "Rear I/O board", (589, 88, 676, 188), callout=5, vendor="Rear I/O board", desc=_REAR_IO),
    Part("ocp", "expansion", "OCP network card", (680, 86, 761, 192), callout=8, vendor="OCP NIC ports (optional)"),
    Part("lom", "expansion", "LOM or MIC card", (765, 90, 818, 186), callout=9, vendor="LOM card or MIC card", desc=_LOM),
    Part("psu2", "power", "PSU 2", (499, 80, 562, 294), callout=6, vendor="Power supply unit (PSU1 and PSU2)"),
    Part("psu1", "power", "PSU 1", (822, 80, 880, 294), callout=6, vendor="Power supply unit (PSU1 and PSU2)"),
    Part("boss", "storage", "BOSS-N1 boot card", (882, 70, 910, 290), box=(71.2, 54, 27.8, 3.8), callout=7, vendor="BOSS-N1 module"),
]

_MANUAL = "https://www.dell.com/support/manuals/en-us/poweredge-r660/r660_ism_pub/inside-the-system?guid=guid-3f3f3a56-352d-47e8-b9ea-08467e6f73ba&lang=en-us"
LIVE_PICTURES = [LivePicture(
    id="inside", label="Inside the system view",
    image_url="https://dl.dell.com/content/guides/public/Html/r660_ism_pub/images/GUID-8E17D007-7F79-48EB-9BD6-C14FD1EDC983-low.jpg",
    page_url=_MANUAL, page_label="Inside the system, Dell PowerEdge R660 Installation and Service Manual",
    width=1226, height=1651, front="bottom",
    caption="The R660 from above with its lid off and no risers: drive bay at the bottom, four pairs of fans, two tall heat sinks between the memory "
            "banks, and the rear I/O, OCP and LOM cards between the two power supplies.",
    credit="Dell Technologies, shown from dell.com", hotspots=build_spots(PARTS, TRACE))]

ANATOMY = ChassisAnatomy(
    id="r660", name="PowerEdge R660", form_factor="1U rack server", generation="16th generation (16G)", year=2023, width=100, height=58,
    overview=L(
        novice="The R660 is the thin brother of the R760. It takes the same processors, and each of those can turn 350 watts of electricity into heat: about as "
               "much as three and a half old light bulbs, from a chip the size of a playing card. Two of them sit in a box one shelf tall. This page counts "
               "where every watt goes when the server works flat out, and what it takes to blow the heat away.",
        plain="The R660 is the R760's one-unit sibling, with the same two processors of up to 350 W. The page counts where every watt goes under full load, the "
              "fans' own share included.",
        standard="The PowerEdge R660 is Dell's 16th-generation two-socket 1U server: the R760's processors and 32 DDR5 slots in half the height. Two 350 W "
                 "processors put 700 W of heat into one rack unit. The act loads it in steps and keeps a ledger of watts that adds to the server's power on "
                 "every one. The row that grows fastest is the fans' own.",
        technical="16G 2S 1U, 32 DDR5 slots, up to 2 × 350 W. The ledger splits server power by part and closes on every load step; fan power follows the cube of "
                  "speed and is the fastest-growing row.",
        expert="16G 2S 1U, SPR/EMR to 350 W. Per-part watts close on every step; fan power goes as rpm cubed."),
    regions=build_regions(PARTS, TRACE, describer(L, C)),
    stats=[Stat(label="Processors", value="2 × 4th- or 5th-gen Xeon Scalable, up to 350 W each"), Stat(label="Memory", value="32 DDR5 slots, up to 8 TB"),
           Stat(label="Front drives", value="10 × 2.5-inch, or E3.S flash"), Stat(label="Expansion", value="up to 3 PCIe slots, Gen5 included"),
           Stat(label="Boot", value="BOSS-N1, two NVMe drives, rear hot-plug"), Stat(label="Power", value="two supplies, 800 to 1,800 W"), Stat(label="Height", value="1U")],
    sources=[SourceLink(label="Dell PowerEdge R660 service manual: Inside the system", url=_MANUAL)],
    live_pictures=LIVE_PICTURES,
)
