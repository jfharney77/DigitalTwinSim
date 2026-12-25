"""The PowerEdge R7515 as facts. Read from Dell for this twin: the parts Dell labels inside the machine and the picture
they are labelled on. Limits are Dell's and AMD's published figures as the author knows
them, not opened again (``sources.json``). Watts and seconds are typical values."""

from __future__ import annotations

from twinkit.poweredge import Chassis

C = Chassis(
    short="R7515", units=2, sockets=1,
    cpu="2nd- or 3rd-generation AMD EPYC", cpu_limit="up to 64 cores",
    memory="DDR4", dimms=16, channels=8, dimm_limit="up to 2 TB",
    fans=6, fan_note="six hot-swap fans",
    bay="up to 24 2.5-inch drives, or twelve 3.5-inch drives", psu="750 to 1,600 W",
    idrac="iDRAC9", boot="a BOSS card", raid="a small internal PERC card",
    network="a LOM riser card",
    roles={
        "psu": ("psu-a", "psu-b"), "idrac": ("idrac",), "backplane": ("backplane",), "bay": ("bay",), "raid": ("perc",), "boot": ("boss",),
        "board": ("board",), "fans": tuple(f"fan-{i}" for i in range(6)), "shroud": ("shroud",), "cpus": ("cpu1",),
        "dimms": ("dimm-far", "dimm-near"), "risers": ("riser1",), "network": ("lom",),
    },
    watts=(0, 14, 19, 21, 70, 250, 150, 175, 190, 235, 240, 175),
    seconds=(0, 3, 40, 17, 8, 10, 9, 46, 20, 28, 44, 10),
)

#: PCIe Gen4 lanes one EPYC processor offers, and what each device here takes.
LANES, DRIVES, LANES_PER_DRIVE, LANES_PER_CARD = 128, 24, 4, 16
