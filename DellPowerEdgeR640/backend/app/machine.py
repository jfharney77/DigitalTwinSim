"""The PowerEdge R640 as facts. Read from Dell for this twin: the parts Dell labels inside the machine and the picture
they are labelled on. Limits are Dell's published figures as the author knows them, not
opened again (``sources.json``). Watts and seconds are typical values."""

from __future__ import annotations

from twinkit.poweredge import Chassis

C = Chassis(
    short="R640", units=1, sockets=2,
    cpu="1st- or 2nd-generation Intel Xeon Scalable", cpu_limit="up to 28 cores and 205 W each",
    memory="DDR4", dimms=24, channels=6, dimm_limit="up to 3 TB of ordinary memory",
    fans=8, fan_note="eight small hot-swap fans",
    bay="up to ten 2.5-inch drives, or four 3.5-inch drives", psu="495 to 1,600 W",
    idrac="iDRAC9", boot="a BOSS card", raid="a PERC controller in its own slot on the board",
    network="a network daughter card (NDC)",
    roles={
        "psu": ("psu-a", "psu-b"), "idrac": ("idrac",), "backplane": ("backplane",), "bay": ("bay",), "raid": ("perc",), "boot": ("boss",),
        "board": ("board",), "fans": tuple(f"fan-{i}" for i in range(8)), "shroud": ("shroud",), "cpus": ("cpu1", "cpu2"),
        "dimms": ("dimm-a1", "dimm-a2", "dimm-b1", "dimm-b2"), "risers": ("riser1",), "network": ("ndc",),
    },
    watts=(0, 14, 19, 21, 75, 330, 210, 240, 250, 265, 280, 215),
    seconds=(0, 3, 45, 17, 8, 10, 9, 52, 20, 28, 45, 10),
)

#: PCIe card slots at most, in this server and in the 2U server with the same sockets.
SLOTS_1U, SLOTS_2U = 3, 8
#: The job the act sizes.
PROCESSORS = 40
