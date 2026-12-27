"""Module-anatomy data: one DDR5 RDIMM as a block map.

The front face of a 64 GB dual-rank x4 RDIMM, gold edge at the bottom. The
left half is subchannel A, the right half subchannel B, and the RCD sits
between them. Width and height are the module's outline in millimetres
(about 133 x 31), but the positions of the chips are a logical drawing: the
pages read for this twin give the parts, not a layout.
"""

from __future__ import annotations

from .engine import channel_gbs, peak_gbs
from .leveling import L
from .models import ModuleAnatomy, ModuleRegion, SourceLink, Stat
from .product import (
    DATA_DEVICES_PER_RANK_PER_SUB,
    DEFAULT_MTS,
    DEVICES,
    DIE_GBIT,
    ECC_DEVICES_PER_RANK_PER_SUB,
    JEDEC_JESD79_5,
    MODULE_GB,
    RAMBUS_BLOG,
    RAMBUS_CHIPSET,
    RANKS,
    VDD_V,
)

__all__ = ["ANATOMY", "INTRO", "INTRO_TITLE"]

SUB = channel_gbs(DEFAULT_MTS)
PEAK = peak_gbs(DEFAULT_MTS)
DATA_PER_SIDE = DATA_DEVICES_PER_RANK_PER_SUB * RANKS
ECC_PER_SIDE = ECC_DEVICES_PER_RANK_PER_SUB * RANKS


def _data(side: str, x: float) -> ModuleRegion:
    other = "B" if side == "A" else "A"
    return ModuleRegion(
        id=f"dram-{side.lower()}", kind="memory", label=f"Subchannel {side}: data DRAMs", x=x, y=6, w=46, h=14,
        description=L(
            novice=(
                f"The memory chips that hold the data for this half of the stick. They answer requests on their "
                f"own 32 wires, separately from the chips on the {('right' if side == 'A' else 'left')} half, "
                f"so this half is a small memory in its own right."
            ),
            standard=(
                f"Subchannel {side}'s data DRAMs: {DATA_PER_SIDE} x4 devices of {DIE_GBIT} Gb, "
                f"{DATA_DEVICES_PER_RANK_PER_SUB} per rank on each of {RANKS} ranks, 32 data bits wide. They "
                f"are read and written independently of subchannel {other}, at up to {SUB:g} GB/s."
            ),
            expert=f"Sub {side}: {DATA_PER_SIDE} x4 {DIE_GBIT} Gb, 32b, {SUB:g} GB/s.",
        ),
    )


def _ecc(side: str, x: float) -> ModuleRegion:
    return ModuleRegion(
        id=f"ecc-{side.lower()}", kind="ecc-memory", label=f"ECC {side}", x=x, y=6, w=11, h=14,
        description=L(
            novice=(
                "Extra memory chips that store check bits, not data. With them the server can find and fix "
                "a flipped bit before the processor ever sees it."
            ),
            standard=(
                f"Subchannel {side}'s ECC DRAMs: {ECC_PER_SIDE} x4 devices carrying its 8 ECC bits. Each subchannel has its own, "
                f"so a DDR5 RDIMM spends 8 ECC bits per 32 data bits where DDR4 spent 8 per 64."
            ),
            expert=f"Sub {side}: {ECC_PER_SIDE} x4, 8b ECC per 32b.",
        ),
    )


def _edge(side: str, x: float) -> ModuleRegion:
    return ModuleRegion(
        id=f"edge-{side.lower()}", kind="connector", label=f"Edge pins, side {side}", x=x, y=25, w=60, h=6,
        description=L(
            novice=(
                f"The gold contacts along the bottom of the stick. This half carries subchannel {side}'s data "
                f"wires into the slot; power and the side bus also come in through these pins."
            ),
            standard=(
                f"Half of the 288-pin edge: subchannel {side}'s 40 data and ECC bits and their strobes. The "
                f"12 V input and the I3C sideband also enter through the edge."
            ),
            expert=f"Edge, side {side}: 40b DQ + strobes.",
        ),
    )


ANATOMY = ModuleAnatomy(
    id="ddr5-rdimm",
    name="DDR5 RDIMM, 64 GB",
    vendor="JEDEC standard module",
    form_factor="288-pin registered DIMM",
    generation="DDR5",
    year=2021,
    width=134,
    height=32,
    regions=[
        ModuleRegion(
            id="ts-0", kind="management", label="TS0", x=2, y=1, w=8, h=4,
            description=L(
                novice="Temperature sensor 0: a tiny thermometer at one end of the stick, so the server knows how hot the memory runs.",
                standard="Temperature sensor 0, one of the RDIMM's two, read over the I3C sideband with the SPD hub.",
                expert="TS0, on I3C.",
            ),
        ),
        ModuleRegion(
            id="pmic", kind="power", label="PMIC", x=38, y=0.5, w=14, h=5,
            description=L(
                novice=(
                    f"The stick's own power supply. It takes 12 volts from the slot and turns it into the "
                    f"{VDD_V:g} volts the memory chips run on. In DDR4 memory this job was done on the "
                    f"motherboard."
                ),
                standard=(
                    f"The power management IC. It takes 12 V from the board and makes the {VDD_V:g} V VDD for "
                    f"every DRAM on the module, plus the other rails the module needs. DDR4 took its rails "
                    f"ready-made from the motherboard."
                ),
                expert=f"PMIC: 12 V in, {VDD_V:g} V VDD out.",
            ),
        ),
        ModuleRegion(
            id="spd-hub", kind="management", label="SPD hub", x=82, y=0.5, w=12, h=5,
            description=L(
                novice=(
                    "A small chip that tells the server what this stick is: how big, how fast, and the exact "
                    "timings to use. It also has a thermometer inside."
                ),
                standard=(
                    "The SPD hub holds the module's configuration and timings, has its own temperature sensor, "
                    "and connects the sensors and PMIC to the host over the I3C sideband."
                ),
                expert="SPD hub, I3C, integrated TS.",
            ),
        ),
        ModuleRegion(
            id="ts-1", kind="management", label="TS1", x=124, y=1, w=8, h=4,
            description=L(
                novice="Temperature sensor 1: the second thermometer, at the other end of the stick.",
                standard="Temperature sensor 1, the RDIMM's second, at the far end from the first.",
                expert="TS1, on I3C.",
            ),
        ),
        _data("A", 2),
        _ecc("A", 49),
        ModuleRegion(
            id="rcd", kind="buffer", label="RCD", x=61.5, y=7, w=11, h=11,
            description=L(
                novice=(
                    "The traffic officer in the middle of the stick. The server's commands arrive here first, "
                    "and this chip passes them on to the left half and the right half separately."
                ),
                standard=(
                    "The registering clock driver. It buffers command, address and clock from the controller "
                    "and drives them separately to the two halves of the module, which share it."
                ),
                expert="RCD: buffered CA/CK, one output side per subchannel.",
            ),
        ),
        _ecc("B", 74),
        _data("B", 86),
        _edge("A", 2),
        _edge("B", 72),
    ],
    stats=[
        Stat(label="Capacity", value=f"{MODULE_GB} GB, {RANKS} ranks of x4 DRAMs"),
        Stat(label="DRAMs", value=f"{DEVICES} x {DIE_GBIT} Gb ({DEVICES - 8} data, 8 ECC)"),
        Stat(label="Channels", value="2 subchannels x 40 bits (32 data + 8 ECC)"),
        Stat(label="Burst", value="16 beats, 64 bytes per subchannel"),
        Stat(label="Power", value=f"12 V in, {VDD_V:g} V VDD made by the on-module PMIC"),
        Stat(label="Peak at DDR5-5600", value=f"{PEAK:g} GB/s ({SUB:g} per subchannel)"),
    ],
    sources=[
        SourceLink(label="Rambus: Get ready for DDR5 DIMM chipsets (read 2026-12-21)", url=RAMBUS_BLOG),
        SourceLink(label="Rambus: DDR5 server DIMM chipset (read 2026-12-21)", url=RAMBUS_CHIPSET),
        SourceLink(label="JEDEC JESD79-5C, DDR5 SDRAM (refused the fetch; not read)", url=JEDEC_JESD79_5),
    ],
    overview=L(
        novice=(
            "This is one stick of server memory of the newest common kind, DDR5. It looks like the older "
            "sticks, but two things have changed inside. It makes its own power: the board hands it 12 volts "
            "and a chip on the stick turns that into the low voltage the memory needs. And it is really two "
            "memories side by side. The left half and the right half each answer their own requests and each "
            "deliver a complete block of 64 bytes, so the stick can work on two jobs at once. That does not "
            "make its top speed any higher. It means less time spent waiting."
        ),
        plain=(
            "A DDR5 server memory stick. It makes its own low voltage from the board's 12 V, and it is two "
            "independent halves, each delivering a full 64-byte block by itself. Two jobs at once, the same "
            "top speed."
        ),
        standard=(
            f"A 64 GB DDR5 RDIMM. Two changes from DDR4 shape it. Power regulation moved onto the module: the "
            f"board supplies 12 V and the PMIC makes the {VDD_V:g} V rail. And the module is two independent "
            f"40-bit subchannels sharing one RCD, each returning a whole 64-byte cache line in a 16-beat burst. "
            f"At DDR5-5600 that is {SUB:g} GB/s each and {PEAK:g} GB/s together, the same peak one 64-bit bus "
            f"would have; what doubles is the number of requests in flight."
        ),
        technical=(
            f"64 GB 2Rx4 RDIMM, {DEVICES} x {DIE_GBIT} Gb. On-DIMM PMIC (12 V to {VDD_V:g} V), SPD hub on I3C, "
            f"2 TS, shared RCD. 2 x 40b subchannels, BL16 = 64 B each; {PEAK:g} GB/s at 5600."
        ),
        expert=f"DDR5 RDIMM: on-DIMM PMIC, 2 x 32b + 8b ECC, BL16, {PEAK:g} GB/s at 5600.",
    ),
)

INTRO_TITLE = L(
    novice="One memory stick that is really two",
    standard="One module, two channels",
    expert="2 x 40b subchannels, BL16",
)

INTRO = L(
    novice=(
        "Follow one memory stick from the moment it gets power to the moment it delivers data. Watch where its "
        "power is made, who tells the server what the stick is, and then how two requests are answered at the "
        "same time by the two halves of the stick. Two more stories show the older DDR4 stick doing the same "
        "job, and what happens when every request lands on one half."
    ),
    plain=(
        "Power on, the stick's own power chip, the information chip, then two requests answered at once by "
        "the two halves. Two more stories: DDR4 doing the same, and every request on one half."
    ),
    standard=(
        f"Seven steps from slot power to the module's {PEAK:g} GB/s peak: the 12 V input, the PMIC's rail, the "
        f"SPD hub, the shared RCD, then one cache line per subchannel in the same burst. Two more stories put "
        f"the same line on a DDR4 RDIMM and send a whole stream to one subchannel."
    ),
    technical=f"12 V to PMIC to SPD to RCD, then BL16 on A and B: {PEAK:g} GB/s. Plus DDR4 and a one-sided stream.",
    expert=f"Power-up, then 2 x BL16: {PEAK:g} GB/s.",
)
