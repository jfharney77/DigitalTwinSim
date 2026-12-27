"""What the shared chart components draw for DellAlienware.

The power path is a ledger the engine already balances on every state:
``acW + batteryW == systemW + chargeW``. Drawn as a flow, the adapter and
the discharging battery are on the left, the system and the charging battery
on the right. Three bands join them: adapter to charging (``chargeW``),
battery to system (``batteryW``), and adapter to system, which is the part
of ``systemW`` the battery is not supplying. Each node's total is a trace
field stated independently (``acW``, ``systemW``), and ``tests/test_viz.py``
holds both to the bands on every state of every catalog scenario."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    LedgerFlowSpec,
    LedgerRowSpec,
    LedgerTotalSpec,
    TimelineSpec,
    Viz,
)

from .models import PowerState

ADAPTER = "AC adapter"
BATTERY_OUT = "Battery, discharging"
SYSTEM = "System (CPU, GPU, platform)"
BATTERY_IN = "Battery, charging"

CHARTS = [
    ChartSpec(fields=["acW"], unit="W", labels=["drawn from the adapter"]),
    ChartSpec(fields=["systemW"], unit="W", labels=["system load"]),
    ChartSpec(fields=["cpuW"], unit="W", labels=["CPU"]),
    ChartSpec(fields=["gpuW"], unit="W", labels=["GPU"]),
    ChartSpec(fields=["batteryPct"], unit="%", labels=["battery charge"]),
    ChartSpec(fields=["fanPct"], unit="%", labels=["fan speed"]),
]


def viz_for(trace: list[PowerState]) -> Viz:
    ledger = LedgerFlowSpec(
        id="power-path",
        title="Every watt in is a watt out: adapter and battery on the left, system and charging on the right",
        unit="W",
        rows=[
            LedgerRowSpec(
                source=ADAPTER, sink=SYSTEM,
                values=[round(s.system_w - s.battery_w, 1) for s in trace],
            ),
            LedgerRowSpec(source=ADAPTER, sink=BATTERY_IN, field="chargeW"),
            LedgerRowSpec(source=BATTERY_OUT, sink=SYSTEM, field="batteryW"),
        ],
        totals=[
            LedgerTotalSpec(node=ADAPTER, side="source", field="acW"),
            LedgerTotalSpec(node=SYSTEM, side="sink", field="systemW"),
        ],
        note="When the system asks for more than the adapter is rated for, the battery band appears: that is the hybrid supplement.",
    )
    return Viz(ledgers=[ledger], charts=CHARTS, timeline=TimelineSpec())
