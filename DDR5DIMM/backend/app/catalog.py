"""What a DDR5 RDIMM is made of and the speeds it is sold at, as catalog data.

The parts are the ones Rambus's DDR5 pages name (read 2026-12-21). The speed
bins beside 4800 are JEDEC's as commonly published and were not read.
"""

from __future__ import annotations

from .engine import EDGES, SENSORS, SIDE_A, SIDE_B, burst_ns, peak_gbs
from .leveling import L
from .models import CatalogCategory, CatalogOption
from .product import SPEEDS_MTS, VDD_V


def _speed(mts: int) -> CatalogOption:
    launch = " The rate the first DDR5 DIMMs launched at." if mts == 4800 else " A JEDEC bin; not read for this twin."
    return CatalogOption(
        id=str(mts), name=f"DDR5-{mts}",
        summary=f"{peak_gbs(mts):g} GB/s peak, {burst_ns(mts):g} ns a burst.",
        details=f"Each subchannel moves {peak_gbs(mts) / 2:g} GB/s.{launch}",
    )


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="speed", name="Speed bin",
        blurb=L(
            novice="How many times a second each data wire changes. Faster sticks deliver each 64-byte block sooner.",
            standard="The transfer rate sets the burst time and the peak. The subchannel layout is the same at every speed.",
            expert="MT/s sets t(BL16) and peak; layout fixed.",
        ),
        limits="A processor runs memory at the speed it supports, which may be below the module's label.",
        region_ids=[*SIDE_A, *SIDE_B],
        options=[_speed(m) for m in SPEEDS_MTS],
    ),
    CatalogCategory(
        id="parts", name="On the module",
        blurb=L(
            novice="Beyond the memory chips, four kinds of helper chip live on the stick. Two of them are new with DDR5.",
            standard="The power, management and buffer chips Rambus's DDR5 pages name for a server RDIMM.",
            expert="PMIC, SPD hub, 2 x TS, RCD.",
        ),
        limits="The chip positions on this twin's map are a logical drawing, not a layout.",
        region_ids=["pmic", "rcd", *SENSORS],
        options=[
            CatalogOption(id="pmic", name="PMIC", summary=f"12 V in, {VDD_V:g} V out.", details="New with DDR5: regulation moved from the motherboard onto the module."),
            CatalogOption(id="spd-hub", name="SPD hub", summary="Configuration, timings and a temperature sensor.", details="Talks to the host over I3C, which Rambus describes as ten times faster than DDR4's I2C."),
            CatalogOption(id="ts", name="Two temperature sensors", summary="One at each end of the module.", details="Read over the same sideband as the SPD hub."),
            CatalogOption(id="rcd", name="RCD", summary="Buffers command, address and clock.", details="One per module, shared by both subchannels, with an output side for each."),
        ],
    ),
    CatalogCategory(
        id="generation", name="Generation",
        blurb=L(
            novice="The stick DDR5 replaced did the same job as one wide path, with power made on the motherboard.",
            standard="DDR4 RDIMMs were one 72-bit channel with BL8 and board-made power; DDR5 splits the module in two.",
            expert="DDR4: 1 x 72b, BL8. DDR5: 2 x 40b, BL16.",
        ),
        limits="The two are keyed differently and do not fit each other's slots.",
        region_ids=list(EDGES),
        options=[
            CatalogOption(id="ddr5", name="DDR5 RDIMM", summary="2 x 40-bit subchannels, BL16, on-module PMIC.", details="Two cache lines in flight per module."),
            CatalogOption(id="ddr4", name="DDR4 RDIMM", summary="1 x 72-bit channel, BL8, power from the board.", details="One cache line in flight per module; 25.6 GB/s at DDR4-3200."),
        ],
    ),
]
