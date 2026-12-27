"""What the shared chart components draw for DellPowerEdgeXE9780.

Declarations only: every value the frontend draws is read from the trace by
the field names given here (``twinkit.viz``). This trace carries per-step
series, each with a unit, and no ledger whose rows sum to a stated total, so
there are charts and no ledger flow. A field that never changes over the
trace is printed as text, not drawn."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(fields=["powerWatts"], unit="W", labels=["server power"]),
    ChartSpec(fields=["fanWatts"], unit="W", labels=["of which fans"]),
    ChartSpec(fields=["fanPercent"], unit="%", labels=["fan speed"]),
    ChartSpec(fields=["hbmGbOnline"], unit="GB", labels=["HBM online"]),
    ChartSpec(fields=["gpusInDomain"], unit="GPUs", labels=["GPUs in the NVLink domain"]),
    ChartSpec(fields=["gpuFabricPortsUp"], unit="ports", labels=["GPU fabric ports up, on the GPU board"]),
    ChartSpec(fields=["pcieSlotsUsedForGpuNetworking"], unit="slots", labels=["PCIe slots used for GPU networking"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())

# The port-down scenario: order only, so no timeline, and only fields that are
# numbers on every step (the factor is absent while the job is stopped).
SCENARIO_VIZ = Viz(
    charts=[
        ChartSpec(fields=["gpuFabricPortsUp"], unit="ports", labels=["GPU fabric ports up"]),
        ChartSpec(fields=["gpusInDomain"], unit="GPUs", labels=["GPUs in the NVLink domain"]),
        ChartSpec(fields=["pcieSlotsUsedForGpuNetworking"], unit="slots", labels=["PCIe slots used for GPU networking"]),
    ],
)
