"""What the shared chart components draw for NvidiaA100.

Declarations only (``twinkit.viz``): for the path each step is about, the
significant bits kept, the peak rate and the error."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(fields=["significandBits"], unit="bits", title="Significant bits kept per input",
              labels=["significant bits"]),
    ChartSpec(fields=["peakTflops"], unit="TFLOPS", title="Peak rate of the path", labels=["peak TFLOPS"]),
    ChartSpec(fields=["errorPpm"], unit="ppm", title="Normwise error of the path, parts per million",
              labels=["error"]),
]

TIMELINE = TimelineSpec(
    longest_reason="The trade itself is the beat the twin lingers on (the times are illustrative).",
)

VIZ = Viz(charts=CHARTS, timeline=TIMELINE)
