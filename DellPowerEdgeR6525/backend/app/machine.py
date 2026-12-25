"""The PowerEdge R6525 as facts. Read from Dell for this twin: the parts Dell labels inside the machine and the picture
they are labelled on. Limits are Dell's and AMD's published figures as the author knows
them, not opened again (``sources.json``). Watts and seconds are typical values. Eight channels a processor and two
slots a channel were read from Dell's memory guidelines, as a search excerpt."""

from __future__ import annotations

from twinkit.poweredge import Chassis

C = Chassis(
    short="R6525", units=1, sockets=2,
    cpu="2nd- or 3rd-generation AMD EPYC", cpu_limit="up to 64 cores and 280 W each",
    memory="DDR4", dimms=32, channels=8, dimm_limit="up to 4 TB",
    fans=4, fan_note="four hot-swap modules with two small fans in each",
    bay="up to ten 2.5-inch drives, or four 3.5-inch drives", psu="800 to 1,400 W",
    idrac="iDRAC9", boot="a BOSS card at the rear", raid="a front PERC controller, mounted behind the backplane",
    network="an OCP 3.0 card beside two built-in 1 GbE ports",
    roles={
        "psu": ("psu1", "psu2"), "idrac": ("idrac",), "backplane": ("backplane",), "bay": ("bay",), "raid": ("perc",), "boot": ("boss",),
        "board": ("board",), "fans": tuple(f"fan-{i}" for i in range(4)), "cpus": ("cpu1", "cpu2"),
        "dimms": ("dimm-a1", "dimm-a2", "dimm-b1", "dimm-b2"), "risers": ("riser2", "riser3"), "network": ("ocp",),
    },
    watts=(0, 15, 20, 22, 80, 340, 230, 270, 285, 300, 315, 250),
    seconds=(0, 3, 40, 17, 8, 10, 9, 68, 20, 28, 45, 10),
)

#: One DDR4-3200 channel moves 3,200 million transfers of 8 bytes a second.
CHANNEL_GBS = 25.6
