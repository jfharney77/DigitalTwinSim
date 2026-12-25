"""The PowerEdge R7525 as facts. Read from Dell for this twin: the parts Dell labels inside the machine and the picture
they are labelled on. Limits are Dell's and AMD's published figures as the author knows
them, not opened again (``sources.json``). Watts and seconds are typical values."""

from __future__ import annotations

from twinkit.poweredge import Chassis

C = Chassis(
    short="R7525", units=2, sockets=2,
    cpu="2nd- or 3rd-generation AMD EPYC", cpu_limit="up to 64 cores and 280 W each",
    memory="DDR4", dimms=32, channels=8, dimm_limit="up to 4 TB",
    fans=6, fan_note="six hot-swap fans",
    bay="up to 24 2.5-inch drives, or twelve 3.5-inch drives", psu="800 to 2,400 W",
    idrac="iDRAC9", boot="a BOSS-S2 card", raid="a front PERC controller",
    network="an OCP 3.0 card beside two built-in 1 GbE ports",
    roles={
        "psu": ("psu1", "psu2"), "idrac": ("idrac",), "backplane": ("backplane",), "bay": ("bay",), "raid": ("perc",), "boot": ("boss",),
        "board": ("board",), "fans": tuple(f"fan-{i}" for i in range(6)), "cpus": ("cpu1", "cpu2"),
        "dimms": ("dimm-a1", "dimm-a2", "dimm-b1", "dimm-b2"), "risers": ("riser1", "riser2", "riser3", "riser4"), "network": ("ocp",),
    },
    watts=(0, 15, 20, 22, 80, 310, 230, 270, 290, 335, 340, 255),
    seconds=(0, 3, 40, 17, 8, 10, 9, 68, 20, 28, 45, 10),
)

#: AMD's arithmetic: lanes per processor, and lanes each processor gives to one link.
LANES_PER_CPU, LANES_PER_LINK = 128, 16
LINKS_FULL, LINKS_REDUCED = 4, 3
DRIVES, LANES_PER_DRIVE, LANES_PER_CARD = 24, 4, 16
