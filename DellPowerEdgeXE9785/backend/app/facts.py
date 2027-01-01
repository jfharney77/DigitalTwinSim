"""What the XE9785 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The server, from Dell's guide.
UNITS = 10
GPUS, GPU_W = 8, 1400
GPU_FANS, CPU_FANS = 15, 5
PSUS, PSU_W, PSUS_NEEDED = 12, 3200, 6
KG = 172.3
#: The version with liquid.
LOW_UNITS = 3

#: What the rest of the server draws, taken from the one figure Dell gives for a server of this kind.
CPUS, CPU_W = 2, 500
XE9680_W, XE9680_GPU_W, XE9680_CPU_W = 11_500, 8 * 700, 2 * 350
REST_W = XE9680_W - XE9680_GPU_W - XE9680_CPU_W
SERVER_W = GPUS * GPU_W + CPUS * CPU_W + REST_W

#: The rack and the room of the story.
RACK_UNITS, SWITCH_UNITS = 42, 2
ROOM_W, LATER_W = 40_000, 90_000

_GUIDE = ("PowerEdge XE9785 technical guide",
          "https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xe9785-technical-guide.pdf")
_PAGE = ("Dell's product page for the PowerEdge XE9785", "https://www.dell.com/en-us/shop/ipovw/poweredge-xe9785")
_LIQUID = ("Dell's product page for the PowerEdge XE9785L", "https://www.dell.com/en-us/shop/ipovw/poweredge-xe9785l")
_OLDER = ("Dell InfoHub, PowerEdge XE9680 rack integration", "https://www.dell.com/en-us/infohub/articles/poweredge-xe9680-rack-integration")
_OLD_GUIDE = ("PowerEdge XE9680 technical guide",
              "https://www.delltechnologies.com/asset/en-au/products/servers/technical-support/poweredge-xe9680-technical-guide.pdf")

FACTS = [
    from_dell("10 units high. Eight AMD MI355X of 1,400 W each, or eight NVIDIA B300 of 1,100 W. Weighs 172.3 kg with the AMD chips.", *_GUIDE, "2026-12-30"),
    from_dell("15 fans for the graphics chips and 5 for the processors. The server runs on with one fan out.", *_GUIDE, "2026-12-30"),
    from_dell("12 power supplies of 3,200 W, in two halves of six. Either half can carry the server.", *_GUIDE, "2026-12-30"),
    from_dell("Made for a room of 10 to 35 °C. The guide gives no figure for what the whole server draws and points to Dell's calculator.", *_GUIDE, "2026-12-30"),
    from_dell("On sale through Dell's sales people. Two EPYC processors of the 9005 series with up to 192 cores each.", *_PAGE, "2026-12-30"),
    from_dell("The version with liquid, XE9785L, is 3 units high, takes the same eight AMD chips and fits only a wider kind of rack (ORv3).", *_LIQUID, "2026-12-30"),
    from_dell("An older server with eight H100 chips, the XE9680, draws about 11.5 kW at most.", *_OLDER, "2026-12-30"),
    from_dell("Each of the XE9680's eight H100 chips draws 700 W, and each of its two processors up to 350 W.", *_OLD_GUIDE, "2026-12-31"),
    from_dell("The largest processors of the XE9785 draw 500 W each.", *_GUIDE, "2026-12-31"),
    worked_out("17.4 kW for one server, an estimate: 11.2 for the graphics chips, 1.0 for two processors, and 5.2 for all the rest. The 5.2 is what the XE9680 leaves "
               "when its own chips and processors are taken off 11.5 kW. Ask Dell's calculator for your build."),
    illustrative("The rack: 42 units, two of them for switches. The room gives the servers in it 40 kW, and 90 kW after a rebuild. Many rooms give less. "
                 "What the switches draw is left out."),
]

#: What was built differently from product_specs/DellPowerEdgeXE9785.md, and why.
CHANGES = [
    "One server is taken to draw 17.4 kW and not 15. The spec guessed 2.8 kW for everything besides chips and processors; Dell's figure for the XE9680 leaves 5.2 kW there. "
    "The panel still offers 15 kW.",
    "The room gives 40 kW in place of 35, and later 90 in place of 65. With 17.4 kW a server, two fit and a third does not, and in the end the height is the limit. "
    "With the spec's 15 kW both answers stay the same.",
    "A step was added in which two servers of three units stand in the same rack: they get no further, which is the idea in one picture.",
    "Left open: what Dell's calculator gives for a full load, how many of these servers Dell itself puts into a rack, and whether a floor carries four.",
]
