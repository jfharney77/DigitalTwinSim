"""What the shared chart components draw for DellPowerSwitchSN6000.

Declarations only: every value the frontend draws is read from the trace by
the field names given here (``twinkit.viz``). This trace has per-step
series but no ledger whose rows sum to a stated total on every step, so no
ledger is declared: its numbers are rates and percentages."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(fields=["fabricTbps"], unit="Tb/s", labels=["traffic across the fabric"]),
    ChartSpec(fields=["peakLinkPercent"], unit="%", labels=["busiest link"]),
    ChartSpec(fields=["ecnMarkedPercent"], unit="%", labels=["packets marked for congestion"]),
    ChartSpec(fields=["pfcPausesPerSec"], unit="/s", labels=["pause frames"]),
    ChartSpec(fields=["droppedPackets"], labels=["dropped packets"]),
    ChartSpec(fields=["symbolErrorsPerSec"], unit="/s", labels=["symbols corrected on the sick link"]),
    ChartSpec(fields=["uncorrectableCodewordsPerSec"], unit="/s",
              labels=["codewords the FEC could not repair"]),
    ChartSpec(fields=["retransmitsPerSec"], unit="/s", labels=["retransmits"]),
    ChartSpec(fields=["collectiveMs"], unit="ms", labels=["time for one collective operation"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())
