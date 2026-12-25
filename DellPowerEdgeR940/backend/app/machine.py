"""The PowerEdge R940 as facts.

Read from Dell for this twin: the parts Dell labels in two pictures of the machine, one with
two processors and one with four. Read as a search excerpt of Dell's overview page: 3U; two
processors and 24 memory slots without the processor expansion module, four and 48 with it.
Other limits are Dell's published figures as the author knows them, not opened again
(``sources.json``). Watts and seconds are typical values.
"""

from __future__ import annotations

from dataclasses import replace

from twinkit.poweredge import Chassis

#: The machine as it starts in the trace: the system board alone, two processors.
C = Chassis(
    short="R940", units=3, sockets=2,
    cpu="1st- or 2nd-generation Intel Xeon Scalable", cpu_limit="up to 28 cores and 205 W each",
    memory="DDR4", dimms=24, channels=6, dimm_limit="up to 6 TB with all four processors",
    fans=8, fan_note="eight hot-swap fans in two rows of four",
    bay="8 or 24 2.5-inch drives", psu="1,100 to 2,400 W",
    idrac="iDRAC9", boot="a BOSS card under the lid", raid="a PERC card on the system board",
    network="a network daughter card on its own riser",
    roles={
        "psu": ("psu1", "psu2"), "idrac": ("idrac",), "backplane": ("backplane",), "bay": ("bay",), "raid": ("perc",), "boot": ("boss",),
        "board": ("board",), "fans": tuple(f"fan-{i}" for i in range(8)), "cpus": ("cpu1", "cpu2"),
        "dimms": ("dimm-1a", "dimm-1b", "dimm-2a", "dimm-2b"), "risers": ("riser-left", "riser-right"), "network": ("ndc",),
    },
    watts=(0, 18, 24, 26, 95, 430, 260, 300, 310, 330, 345, 270),
    seconds=(0, 3, 40, 20, 8, 10, 10, 60, 24, 32, 45, 10),
)

#: The same machine with the second floor in. Only the counts change.
FULL = replace(C, sockets=4, dimms=48)
SLOTS_PER_CPU = 12
#: Typical: twice the memory to train, and two more processors to bring up.
FULL_RESTART_SECONDS, FULL_IDLE_W = 285, 455
