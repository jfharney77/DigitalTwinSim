"""The PowerEdge R750 as facts: what the shared prose and trace are worded from.

Read from Dell for this twin: the parts Dell labels inside the machine and the
picture they are labelled on. Processor, memory, storage and power limits are
Dell's published figures as the author knows them and were not opened again;
``sources.json`` says which is which. Watts and seconds are typical values.
"""

from __future__ import annotations

from twinkit.poweredge import Chassis

FANS = tuple(f"fan-{i}" for i in range(6))

C = Chassis(
    short="R750", units=2, sockets=2,
    cpu="3rd-generation Intel Xeon Scalable", cpu_limit="up to 40 cores and 270 W each",
    memory="DDR4", dimms=32, channels=8, dimm_limit="up to 8 TB with the largest modules",
    fans=6, fan_note="six hot-swap fans",
    bay="up to 24 2.5-inch drives, or 12 3.5-inch drives", psu="800 to 2,400 W",
    idrac="iDRAC9", boot="a BOSS-S2 card", raid="a front-mounted PERC 11 controller",
    network="an OCP 3.0 card beside two built-in 1 GbE ports",
    roles={
        "psu": ("psu1", "psu2"), "idrac": ("idrac",), "backplane": ("backplane",), "bay": ("bay",), "raid": ("perc",),
        "boot": ("boss",), "board": ("board",), "fans": FANS, "shroud": ("shroud",), "cpus": ("cpu1", "cpu2"),
        "dimms": ("dimm-a1", "dimm-a2", "dimm-b1", "dimm-b2"), "risers": ("riser1", "riser2", "riser3", "riser4"),
        "network": ("ocp",),
    },
    watts=(0, 15, 20, 22, 80, 300, 220, 260, 280, 300, 310, 240),
    seconds=(0, 3, 40, 17, 8, 10, 9, 68, 20, 28, 45, 10),
)
