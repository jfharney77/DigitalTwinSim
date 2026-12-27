"""The PowerEdge R650 as facts. Read from Dell for this twin: the parts Dell labels inside the machine and the picture
they are labelled on. Limits are Dell's published figures as the author knows them, not
opened again (``sources.json``). Watts and seconds are typical values."""

from __future__ import annotations

from twinkit.poweredge import Chassis

C = Chassis(
    short="R650", units=1, sockets=2,
    cpu="3rd-generation Intel Xeon Scalable", cpu_limit="up to 40 cores and 270 W each",
    memory="DDR4", dimms=32, channels=8, dimm_limit="up to 8 TB with the largest modules",
    fans=4, fan_note="four hot-swap modules with two small fans in each",
    bay="up to ten 2.5-inch drives, or four 3.5-inch drives", psu="800 to 1,400 W",
    idrac="iDRAC9", boot="a BOSS-S2 card", raid="a PERC 11 controller at the front, beside the drives",
    network="an OCP 3.0 card beside two built-in 1 GbE ports",
    roles={
        "psu": ("psu1", "psu2"), "idrac": ("idrac",), "backplane": ("backplane",), "bay": ("bay",), "raid": ("perc",), "boot": ("boss",),
        "board": ("board",), "fans": tuple(f"fan-{i}" for i in range(4)), "cpus": ("cpu1", "cpu2"),
        "dimms": ("dimm-a1", "dimm-a2", "dimm-b1", "dimm-b2"), "risers": ("riser2", "riser3"), "network": ("ocp",),
    },
    watts=(0, 15, 20, 22, 80, 340, 225, 262, 280, 290, 305, 238),
    seconds=(0, 3, 40, 17, 8, 10, 9, 68, 20, 28, 45, 10),
)

#: PCIe Gen4 card slots, at most.
SLOTS = 3
