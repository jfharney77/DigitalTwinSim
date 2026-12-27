"""What the shared chart components draw for DellAlienware27QDOLED: every value is read
from the trace by the field names given here (``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(
        fields=["qDetailMm", "dDetailMm"],
        unit="mm",
        title="Finest detail on each monitor as the pan speeds up (smaller is finer)",
        labels=["AW2725Q, 4K at 240 Hz", "AW2725D, QHD at 280 Hz"],
    ),
    ChartSpec(
        fields=["qMotionMm", "dMotionMm"],
        unit="mm",
        labels=["movement in one frame, AW2725Q", "movement in one frame, AW2725D"],
    ),
    ChartSpec(fields=["speedMmS"], unit="mm/s", labels=["speed of the pan (this twin's choice)"]),
    ChartSpec(fields=["wrongCalls"], unit="", labels=["steps where the crossover rule and the arithmetic disagree"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())
