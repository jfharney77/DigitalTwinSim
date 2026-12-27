"""What the shared chart components draw for DellPowerEdgeR7625.

Declarations only: every value is read from the trace by field name
(``twinkit.viz``). Each step is a change to the order, so the charts show
what each change moved: slots and lanes per processor, usable DIMM sockets,
and how many GPUs Dell's rows allow."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

from .models import Build

CHARTS = [
    ChartSpec(fields=["slotsCpu1", "slotsCpu2"], unit="slots",
              title="Riser slots wired to each processor",
              labels=["processor 1", "processor 2"]),
    ChartSpec(fields=["dimmSlotsUsable"], unit="DIMMs", labels=["usable DIMM sockets"]),
    ChartSpec(fields=["dwGpusAllowed", "a2GpusAllowed"], unit="GPUs",
              labels=["double-wide GPUs allowed", "A2 GPUs allowed"]),
    ChartSpec(fields=["blockingRules"], unit="rows", labels=["Dell rows blocking the build"]),
]

TIMELINE = TimelineSpec(
    longest_reason=(
        "Adding a GPU, the second processor and the GPUs again are the long steps: "
        "each is checked against Table 2 and the configuration's card table."
    ),
)


def viz_for(build: Build) -> Viz:
    return Viz(charts=CHARTS, timeline=TIMELINE)
