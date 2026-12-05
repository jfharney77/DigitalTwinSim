"""What the shared chart components draw for DellQuantumX800.

Declarations only: every value the frontend draws is read from the trace by
the field names given here (``twinkit.viz``). This trace carries per-step
series, each with a unit, and no ledger whose rows sum to a stated total, so
there are charts and no ledger flow. A field that never changes over the
trace is printed as text, not drawn."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(fields=["fabricTbps"], unit="Tb/s", labels=["fabric traffic"]),
    ChartSpec(fields=["allreduceGbps"], unit="Gb/s", labels=["effective all-reduce"]),
    ChartSpec(fields=["peakLinkPercent"], unit="%", labels=["busiest link"]),
    ChartSpec(fields=["stallMicrosPerSec"], unit="µs/s", labels=["sender stalls"]),
    ChartSpec(fields=["packetsSentWithoutCredit"], unit="packets", labels=["sent without credit"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())
