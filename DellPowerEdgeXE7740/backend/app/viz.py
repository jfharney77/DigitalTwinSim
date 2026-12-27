"""What the shared chart components draw for DellPowerEdgeXE7740.

Declarations only: every value the frontend draws is read from the trace by
the field names given here (``twinkit.viz``), or, for the counterfactual
ledger, computed by the engine's own ``budget`` function for the other card
population under the same line voltage and failures. The ledger is held to
``accelerators + fans + baseboard + network cards == GPU zone budget`` on
every step by ``tests/test_viz.py``."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    LedgerFlowSpec,
    LedgerRowSpec,
    LedgerTotalSpec,
    TimelineSpec,
    Viz,
)

from .engine import BASEBOARD_WATTS, GPU_FAN_WATTS, NIC_WATTS, POPULATIONS, budget, simulate

ZONE = "GPU zone budget"
_SINKS = ("Accelerator cards", "12 GPU fans", "Baseboard", "8 network cards")


def _other_population() -> tuple[list[float], list[float]]:
    """Accelerator watts and GPU-zone budget, per step, had the cage held the
    other population (full) under that step's voltage and failures."""
    accel: list[float] = []
    load: list[float] = []
    for state in simulate():
        other = "sw" if state.population == "dw" else "dw"
        b = budget(other, POPULATIONS[other].cards, state.line_volts, tuple(state.failed_regions))
        accel.append(b.accel_watts)
        load.append(b.gpu_zone_load_watts)
    return accel, load


_CF_ACCEL, _CF_LOAD = _other_population()
_STEPS = len(_CF_ACCEL)

BUDGET_LEDGER = LedgerFlowSpec(
    id="gpu-zone-budget",
    title="What the GPU zone's budget is made of",
    unit="W",
    label="The cards fitted at this step",
    rows=[
        LedgerRowSpec(source=ZONE, sink=_SINKS[0], field="accelWatts"),
        LedgerRowSpec(source=ZONE, sink=_SINKS[1], field="gpuFanWatts"),
        LedgerRowSpec(source=ZONE, sink=_SINKS[2], field="baseboardWatts"),
        LedgerRowSpec(source=ZONE, sink=_SINKS[3], field="nicWatts"),
    ],
    totals=[LedgerTotalSpec(node=ZONE, side="source", field="gpuZoneLoadWatts")],
    counterfactual_label="The other population, full, in the same chassis",
    counterfactual_rows=[
        LedgerRowSpec(source=ZONE, sink=_SINKS[0], values=_CF_ACCEL),
        LedgerRowSpec(source=ZONE, sink=_SINKS[1], values=[float(GPU_FAN_WATTS)] * _STEPS),
        LedgerRowSpec(source=ZONE, sink=_SINKS[2], values=[float(BASEBOARD_WATTS)] * _STEPS),
        LedgerRowSpec(source=ZONE, sink=_SINKS[3], values=[float(NIC_WATTS)] * _STEPS),
    ],
    counterfactual_totals=[LedgerTotalSpec(node=ZONE, side="source", values=_CF_LOAD)],
    note=(
        "Budgets at nameplate from Dell's manual, not measurements. The fan, "
        "baseboard and network-card figures are Dell's and do not change with "
        "the cards."
    ),
)

CHARTS = [
    ChartSpec(
        fields=["accelWatts", "gpuFanWatts", "baseboardWatts", "nicWatts"],
        kind="stack",
        total="gpuZoneLoadWatts",
        unit="W",
        title="GPU zone budget",
        labels=["accelerator cards", "12 GPU fans", "baseboard", "8 network cards"],
    ),
    ChartSpec(
        fields=["gpuZoneGuaranteedWatts", "gpuZoneHeadroomWatts"],
        unit="W",
        title="GPU zone, with either grid lost",
        labels=["guaranteed power", "headroom"],
    ),
    ChartSpec(
        fields=["psuWatts", "installedCapacityWatts"],
        unit="W",
        title="Supplies",
        labels=["rating of one supply", "installed capacity"],
    ),
    ChartSpec(fields=["maxInletC"], unit="C", labels=["Dell's inlet-air limit"]),
]

VIZ = Viz(
    ledgers=[BUDGET_LEDGER],
    charts=CHARTS,
    timeline=TimelineSpec(
        longest_reason=(
            "the cage is refitted with the server powered down: eight cards "
            "out, sixteen in"
        ),
    ),
)
