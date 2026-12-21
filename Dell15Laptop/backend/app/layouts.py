"""Every memory configuration Dell's manual lists, and the twin's two
what-ifs, run through ``app/memory.py``. Pure.

The graphics column applies Intel's rule for the Core i5 and i7 builds. The
ridge point and the pass use the Core i7-1355U's 96 execution units, the only
processor whose Intel page was read. The Core 3 100U build has graphics Dell
calls Intel Graphics, under a different rule, and is not in this table.
"""

from __future__ import annotations

from . import memory
from .anatomy import source
from .leveling import L
from .models import LayoutRow, LayoutsResponse, Stat
from .profiles import (
    CHASSIS_NAMES, CONFLICTS, ESTIMATE, INTEL, LISTED_CONFIGURATIONS, NOT_READ,
    WHAT_IF_CONFIGURATIONS,
)

PEAK_GFLOPS = memory.peak_gflops(
    INTEL["execution_units"], ESTIMATE["flop_per_unit_cycle"], INTEL["graphics_max_ghz"],
)
WORKLOAD = ESTIMATE["workload_flop_per_byte"]


def _row(config, listed: bool) -> LayoutRow:
    id, chassis, kind, modules, each, mts, note = config
    ch = memory.channels(modules)
    gbps = memory.peak_gbps(ch, mts)
    return LayoutRow(
        id=id,
        chassis=CHASSIS_NAMES[chassis],
        memory_type=kind,
        layout=f"{modules} x {each} GB",
        total_gb=modules * each,
        speed_mts=mts,
        channels=ch,
        peak_gbps=round(gbps, 4),
        graphics_brand=memory.graphics_brand(ch),
        ridge_flop_per_byte=round(memory.ridge_flop_per_byte(PEAK_GFLOPS, gbps), 2),
        attainable_gflops=round(memory.attainable(WORKLOAD, PEAK_GFLOPS, gbps), 2),
        listed_by_dell=listed,
        note=note,
    )


def rows() -> list[LayoutRow]:
    return [_row(c, True) for c in LISTED_CONFIGURATIONS] + [
        _row(c, False) for c in WHAT_IF_CONFIGURATIONS
    ]


def _by_id() -> dict[str, LayoutRow]:
    return {r.id: r for r in rows()}


def findings() -> list[Stat]:
    by = _by_id()
    sold, brazil, what_if = by["ddr5-5200-1x16"], by["ddr4-3200-2x8"], by["ddr5-5200-2x8"]
    listed_dual_ddr5 = [
        r for r in rows() if r.listed_by_dell and r.memory_type == "DDR5" and r.channels == 2
    ]
    return [
        Stat(
            label="Two-module DDR5 builds in Dell's list",
            value=str(len(listed_dual_ddr5)),
        ),
        Stat(
            label="1 x 16 GB DDR5 at 5200 MT/s",
            value=f"{sold.peak_gbps:g} GB/s, {sold.graphics_brand}",
        ),
        Stat(
            label="2 x 8 GB DDR4 at 3200 MT/s (Brazil only)",
            value=f"{brazil.peak_gbps:g} GB/s, {brazil.graphics_brand}",
        ),
        Stat(
            label="2 x 8 GB DDR5 at 5200 MT/s (not listed)",
            value=f"{what_if.peak_gbps:g} GB/s, {what_if.graphics_brand}",
        ),
    ]


LEAD = L(
    standard=(
        "Dell's manual lists nine memory configurations. Seven have one "
        "module. The two with a pair of modules are DDR4 and marked only for "
        "Brazil, and by this arithmetic the older DDR4 pair at 3200 MT/s "
        "has more peak bandwidth than the single DDR5 module at 5200. The "
        "last two rows are the twin's what-ifs and are in no Dell list."
    ),
    novice=(
        "Dell's manual lists nine ways this laptop's memory can be fitted. "
        "Seven of them are a single stick. The only two with a pair of "
        "sticks use the older DDR4 kind of memory and are marked for Brazil "
        "only. Working it through, that older pair can deliver more data a "
        "second than the single newer stick sold in the United States. The "
        "bottom two rows are this twin's own what-ifs, which Dell does not "
        "list."
    ),
    plain=(
        "The manual lists nine memory setups. Seven use one module. The two "
        "that use a pair are DDR4, for Brazil only, and that pair has more "
        "bandwidth than one faster DDR5 module. The last two rows are "
        "what-ifs Dell does not list."
    ),
    technical=(
        "Nine listed configurations: seven single-channel; two dual-channel "
        "(DDR4, Brazil only). Dual-channel DDR4-3200 peaks at 51.2 GB/s "
        "against 41.6 GB/s for single-channel DDR5-5200. Two unlisted "
        "dual-channel DDR5 rows are added as what-ifs."
    ),
    expert="9 listed: 7 single, 2 dual (DDR4, Brazil). 2 x DDR4-3200 > 1 x DDR5-5200. 2 what-ifs.",
)

ESTIMATE_NOTE = L(
    standard=(
        "Peak bandwidth is channels x MT/s x 8 bytes. The ridge point and "
        "the pass at 10 operations a byte use the Core i7-1355U's 96 units "
        "at 1.3 GHz (Intel) and the twin's estimate of 16 operations per "
        "unit per cycle. The Core i5-1334U's graphics were not read and "
        "would give a different ridge point."
    ),
    novice=(
        "The bandwidth column is worked out from the number of sticks and "
        "the memory speed. The last two columns use Intel's figures for the "
        "Core i7 processor and one guess of this twin's about how much work "
        "each graphics unit does. The Core i5 version would give different "
        "numbers in those two columns, and was not looked up."
    ),
    expert="GB/s = ch x MT/s x 8 B. Ridge and pass: i7-1355U, 16 FLOP/EU-cycle (estimate).",
)


def layouts() -> LayoutsResponse:
    return LayoutsResponse(
        lead=LEAD,
        rows=rows(),
        workload_flop_per_byte=WORKLOAD,
        peak_gflops=round(PEAK_GFLOPS, 4),
        estimate_note=ESTIMATE_NOTE,
        conflicts=list(CONFLICTS),
        not_read=list(NOT_READ),
        findings=findings(),
        sources=[source("dell-manual"), source("dell-product"), source("intel-spec")],
    )
