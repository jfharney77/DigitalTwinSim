"""The PowerEdge R740xd as facts. Read from Dell for this twin: the parts Dell labels inside the machine and the picture
they are labelled on. Limits are Dell's published figures as the author knows them, not
opened again (``sources.json``). Watts and seconds are typical values."""

from __future__ import annotations

from twinkit.poweredge import Chassis

C = Chassis(
    short="R740xd", units=2, sockets=2,
    cpu="1st- or 2nd-generation Intel Xeon Scalable", cpu_limit="with a lower wattage limit when drives sit above them",
    memory="DDR4", dimms=24, channels=6, dimm_limit="up to 3 TB of ordinary memory",
    fans=6, fan_note="six hot-swap fans",
    bay="twelve 3.5-inch drives here, or up to 24 2.5-inch drives", psu="495 to 2,400 W",
    idrac="iDRAC9", boot="a BOSS card", raid="a PERC controller in its own slot on the board",
    network="a network daughter card (NDC)",
    roles={
        "psu": ("psu-outer", "psu-inner"), "idrac": ("idrac",), "backplane": ("backplane", "expander"), "bay": ("bay",),
        "raid": ("perc",), "boot": ("boss",), "board": ("board",), "fans": tuple(f"fan-{i}" for i in range(6)),
        "cpus": ("cpu1", "cpu2"), "dimms": ("dimm-a1", "dimm-a2", "dimm-b1", "dimm-b2"), "risers": ("riser1",), "network": ("ndc",),
    },
    watts=(0, 14, 19, 21, 75, 280, 200, 235, 250, 265, 275, 220),
    seconds=(0, 3, 45, 17, 8, 10, 9, 52, 20, 28, 45, 10),
)

#: Bays for 3.5-inch drives, by where they are.
FRONT_BAYS, MID_BAYS, REAR_BAYS = 12, 4, 2
#: A typical 3.5-inch hard drive at work.
DRIVE_W = 8
