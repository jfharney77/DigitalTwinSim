"""What Dell's own pages say about the PowerEdge R6615, transcribed as data.

Read on 2026-12-19:

* the US shop page: the processor, memory, heat sink, fan, riser and power
  supply options of the configurator. DIMMs are offered at 5600 and 6400 MT/s
  and every processor line ends "DDR5-4800".
* the India shop page, which prints the full specification: "12 DDR5 DIMM
  slot", "RDIMM 3 TB", "Up to 4800 MT/s", the drive bays, the slots, the
  supplies, "Up to 4 hot plug fans" and "1U rack server".

Dell's Installation and Service Manual and technical guide refused the reader
(HTTP 403), so nothing here was read from them today. Two things come only
from a search engine's excerpt of the manual and say so wherever they appear:
how many DIMMs are allowed, and the sentence about unbalanced memory. The
96 and 128 GB modules are quoted from the catalogue item this twin was built
from, whose author read the manual on 2026-12-12; they were not read again.

The manual's thermal restriction matrix was not read, so this module holds no
ambient temperature, no liquid cooling verdict and no
``twinkit.restrictions.Matrix``. The one cooling rule it does hold is the shop
page's: which heat sink goes with which processor.

Pure: imports only ``typing``.
"""

from __future__ import annotations

from typing import NamedTuple

SHOP_URL = "https://www.dell.com/en-us/shop/ipovw/poweredge-r6615"
SPEC_URL = "https://www.dell.com/en-in/shop/ipovw/poweredge-r6615"
GUIDELINES_URL = "https://www.dell.com/support/manuals/en-si/oth-r6615/r6615_ism/general-memory-module-installation-guidelines?guid=guid-e4f852f0-dbbe-48ef-bbd4-5524cfba3e72&lang=en-us"  # noqa: E501
MATRIX_URL = "https://www.dell.com/support/manuals/en-us/oth-r6615/r6615_ism/thermal-restriction-matrix?guid=guid-d0ae2e2f-8333-40c8-b1b7-bda5d0226263&lang=en-us"  # noqa: E501

# --- Memory ---------------------------------------------------------------
SLOTS = 12               # "12 DDR5 DIMM slot"
CHANNELS = 12            # one slot per channel (search excerpt of the manual)
BUS_MTS = 4800           # "Up to 4800 MT/s"; every processor line: "DDR5-4800"
OFFERED_MTS = (5600, 6400)   # the labels on the DIMMs the US page sells
BYTES_PER_TRANSFER = 8   # a DDR5 channel's 64 data bits
MAX_CAPACITY_GB = 3072   # "RDIMM 3 TB"

UNBALANCED = (
    "A search excerpt of Dell's manual says an odd number of DIMMs is allowed, that unbalanced "
    "memory loses performance, and that all twelve channels filled alike is best. It gives no "
    "figure for the loss."
)


class Module(NamedTuple):
    gb: int
    basis: str    # "read" | "derived" | "quoted"
    note: str


MODULES = (
    Module(16, "read", "Offered on the US shop page, single rank, 5600 MT/s."),
    Module(32, "read", "Offered on the US shop page, dual rank, 5600 MT/s."),
    Module(64, "read", "The US shop page's selected module, dual rank, 5600 MT/s."),
    Module(96, "quoted", "From Dell's manual as quoted in this twin's specification; not read again."),
    Module(128, "quoted", "From Dell's manual as quoted in this twin's specification; not read again."),
    Module(
        256, "derived",
        "Dell's 3 TB maximum over twelve slots. The manual's table was quoted as saying 3,076 GB; "
        "12 x 256 is 3,072, so the twin shows 3,072.",
    ),
)
MODULE_BY_GB = {m.gb: m for m in MODULES}

# --- Processors -------------------------------------------------------------
SMALL_HEATSINK_MAX_W = 240   # "High Performance Heatsink (CPU less than or equal to 240W)"
SMALL_HEATSINK = "High Performance Heatsink"
LARGE_HEATSINK = "High Performance Heatsink, V2"


class Cpu(NamedTuple):
    id: str
    cores: int
    watts: int        # the wattage the US shop page prints
    listed: bool      # False: the page marks it "No longer available"


#: The US shop page's list on 2026-12-19. The list ends in a "more" link, so
#: there may be others (the EPYC 9124 was not among the lines read).
CPUS = (
    Cpu("9174F", 16, 320, True), Cpu("9184X", 16, 320, True),
    Cpu("9224", 24, 200, True), Cpu("9254", 24, 200, True), Cpu("9274F", 24, 320, True),
    Cpu("9334", 32, 210, True), Cpu("9354", 32, 280, False), Cpu("9374F", 32, 320, True),
    Cpu("9384X", 32, 320, True),
    Cpu("9454", 48, 290, True), Cpu("9454P", 48, 290, True), Cpu("9474F", 48, 360, True),
    Cpu("9534", 64, 280, True), Cpu("9554", 64, 360, True), Cpu("9554P", 64, 360, True),
    Cpu("9634", 84, 290, True),
    Cpu("9654", 96, 360, True), Cpu("9654P", 96, 360, False), Cpu("9684X", 96, 400, True),
    Cpu("9734", 112, 340, True), Cpu("9754", 128, 360, True),
)
CPU_BY_ID = {c.id: c for c in CPUS}
DEFAULT_CPU = "9224"     # the page's selected processor
FEWEST_CORES = "9174F"   # 16
MOST_CORES = "9754"      # 128

MATRIX_NOTE = (
    "Not answered here: how warm the room may be, or whether a processor needs liquid cooling. "
    "Dell's manual settles both in a thermal restriction matrix by processor and drive cage. "
    "Dell's site refused that page on 2026-12-19, so the twin holds no cell of it. A search "
    "excerpt shows some 400 W entries reading Require DLC (direct liquid cooling)."
)


def heatsinks(watts: int) -> tuple[str, ...]:
    """The heat sinks the shop page allows for a processor of this wattage."""
    return (LARGE_HEATSINK, SMALL_HEATSINK) if watts <= SMALL_HEATSINK_MAX_W else (LARGE_HEATSINK,)


# --- The successor, for the contrast -----------------------------------------
#: Copied from DellPowerEdgeR6715/backend/app/engine.py; tests/test_contrast.py
#: reads that engine and fails if any of these drifts.
SUCCESSOR_CHANNELS = 12
SUCCESSOR_SLOTS = 24
SUCCESSOR_ONE_DPC_MTS = 5200
SUCCESSOR_TWO_DPC_MTS = {16: 4400, 32: 4000, 64: 4000, 96: 4000, 128: 4000, 256: 4000}
