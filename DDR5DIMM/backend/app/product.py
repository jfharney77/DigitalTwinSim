"""What the twin knows about one DDR5 RDIMM, and where each figure came from.

The module is a 64 GB, dual-rank, x4 registered DIMM: the common server
part. Figures are of three kinds, and each constant says which:

* ``read``: stated on a page read on 2026-12-21 (Rambus's DDR5 chipset blog
  and product page, ``RAMBUS_BLOG`` and ``RAMBUS_CHIPSET``).
* ``arithmetic``: follows from ``read`` figures by multiplication alone.
* ``not read``: the JEDEC standard's figure as commonly published. JEDEC,
  Micron and Kingston refused the fetch on 2026-12-21, so these were not
  checked and the engine never builds a headline on them.

Pure: no IO, no clock (AST-checked with the engine).
"""

from __future__ import annotations

RAMBUS_BLOG = "https://www.rambus.com/blogs/get-ready-for-ddr5-dimm-chipsets/"
RAMBUS_CHIPSET = "https://www.rambus.com/memory-interface-chips/ddr5-dimm-chipset/"
JEDEC_JESD79_5 = "https://www.jedec.org/standards-documents/docs/jesd79-5c"
READ_ON = "2026-12-21"

# --- DDR5: read ---------------------------------------------------------------
#: "Each of these channels will be 40-bits wide: 32 data bits with eight ECC bits."
SUBCHANNELS = 2
DATA_BITS = 32               # per subchannel
ECC_BITS = 8                 # per subchannel, on an RDIMM
#: "Burst length of sixteen (BL16), allows a single burst to access 64 Bytes of data"
BURST_LENGTH = 16
#: "DDR5 DIMMs will have a 12-V power management IC (PMIC) on DIMM"
BULK_V = 12.0
#: "The PMIC distributes the 1.1 V VDD supply"
VDD_V = 1.1
#: "the first DDR5 DIMMs launched at 4800 MT/s"
LAUNCH_MTS = 4800
#: "adds two temperature sensor (TS) ICs"; "communication via the I3C bus"
TEMP_SENSORS = 2
#: "the left and right side of the DIMM ... share the RCD"
RCDS = 1

# --- DDR4, the generation it replaced: read -------------------------------------
#: "DDR4 DIMMs have a 72-bit bus, comprised of 64 data bits plus eight ECC bits."
DDR4_DATA_BITS = 64
DDR4_ECC_BITS = 8
#: "DDR4 burst chop length is four and burst length is eight."
DDR4_BURST_LENGTH = 8

# --- not read: JEDEC figures as commonly published -------------------------------
#: Speed bins offered for selection beside the launch rate.
SPEEDS_MTS = (4800, 5600, 6400)
DEFAULT_MTS = 5600
DDR4_MTS = 3200              # the top DDR4 bin, for the side-by-side
DDR4_VDD_V = 1.2

# --- the module: arithmetic on a 64 GB 2Rx4 part with 16 Gb dies ------------------
MODULE_GB = 64
RANKS = 2
DEVICE_WIDTH = 4             # x4 DRAMs
DIE_GBIT = 16
DATA_DEVICES_PER_RANK_PER_SUB = DATA_BITS // DEVICE_WIDTH        # 8
ECC_DEVICES_PER_RANK_PER_SUB = ECC_BITS // DEVICE_WIDTH          # 2
DEVICES = SUBCHANNELS * RANKS * (DATA_DEVICES_PER_RANK_PER_SUB + ECC_DEVICES_PER_RANK_PER_SUB)  # 40
DATA_DEVICES = SUBCHANNELS * RANKS * DATA_DEVICES_PER_RANK_PER_SUB                              # 32

CACHE_LINE_BYTES = 64

BASIS = {
    "subchannels": "read",
    "burst": "read",
    "bulk-12v": "read",
    "vdd-1.1v": "read",
    "launch-4800": "read",
    "sensors": "read",
    "shared-rcd": "read",
    "ddr4-bus": "read",
    "speed-bins": "not read",
    "ddr4-vdd": "not read",
    "devices": "arithmetic",
    "bandwidth": "arithmetic",
}
