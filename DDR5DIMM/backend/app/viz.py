"""What the shared chart components draw for DDR5DIMM: requests in flight and
the bandwidth they deliver. Declarations only (``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(fields=["linesInFlight"], labels=["cache lines in flight"]),
    ChartSpec(fields=["deliveredGbs", "peakGbs"], unit="GB/s", labels=["delivered", "peak"]),
    ChartSpec(fields=["dramVolts"], unit="V", labels=["DRAM rail"]),
]
STREAM_CHARTS = [*CHARTS[:2], ChartSpec(fields=["channelsBusy"], labels=["channels busy"])]

VIZ = Viz(
    charts=CHARTS,
    timeline=TimelineSpec(longest_reason="The step to stop on is the second subchannel: two lines in the time of one."),
)
STREAM_VIZ = Viz(
    charts=STREAM_CHARTS,
    timeline=TimelineSpec(longest_reason="The longest step is the one where a channel does the work alone."),
)
