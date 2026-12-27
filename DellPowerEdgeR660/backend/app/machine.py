"""The PowerEdge R660 as facts. Read from Dell for this twin: the parts Dell labels inside the machine and the picture
they are labelled on. Limits are Dell's published figures as the author knows them, not
opened again (``sources.json``). Watts and seconds are typical values."""

from __future__ import annotations

from twinkit.poweredge import Chassis

C = Chassis(
    short="R660", units=1, sockets=2,
    cpu="4th- or 5th-generation Intel Xeon Scalable", cpu_limit="up to 64 cores and 350 W each",
    memory="DDR5", dimms=32, channels=8, dimm_limit="up to 8 TB with the largest modules",
    fans=4, fan_note="four hot-swap modules with two small fans in each",
    bay="up to ten 2.5-inch drives, or E3.S flash drives", psu="800 to 1,800 W",
    idrac="iDRAC9", boot="a BOSS-N1 card", raid="a PERC controller at the front",
    network="an OCP 3.0 card",
    roles={
        "psu": ("psu1", "psu2"), "idrac": ("idrac",), "backplane": ("backplane",), "bay": ("bay",), "raid": ("perc",), "boot": ("boss",),
        "board": ("board",), "fans": tuple(f"fan-{i}" for i in range(4)), "shroud": ("shroud",), "cpus": ("cpu1", "cpu2"),
        "dimms": ("dimm-a1", "dimm-a2", "dimm-b1", "dimm-b2"), "risers": ("rear-io",), "network": ("ocp", "lom"),
    },
    watts=(0, 16, 21, 23, 90, 420, 260, 300, 310, 325, 345, 289),
    seconds=(0, 3, 40, 17, 8, 10, 9, 110, 20, 28, 45, 10),
)

#: The build whose watts the act counts, and one of its two supplies.
CPU_W, DRIVES, SUPPLY_W = 350, 10, 1400
