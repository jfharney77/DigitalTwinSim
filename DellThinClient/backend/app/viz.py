"""What the shared chart components draw for DellThinClient.

Declarations only: every value the frontend draws is read from the trace by
the field names given here (``twinkit.viz``). This trace carries per-step
series, each with a unit, and no ledger whose rows sum to a stated total, so
there are charts and no ledger flow. A field that never changes over the
trace is printed as text, not drawn."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(fields=["pixelsDownMbps"], unit="Mb/s", labels=["pixels down"]),
    ChartSpec(fields=["inputUpKbps"], unit="kb/s", labels=["input up"]),
    ChartSpec(fields=["roundTripMs"], unit="ms", labels=["round trip, key to pixel"]),
    ChartSpec(fields=["sessionDataMb"], unit="MB", labels=["session data in the datacentre"]),
    ChartSpec(fields=["framesInRamMb"], unit="MB", labels=["frame held in device memory"]),
    ChartSpec(fields=["unsavedKeystrokesHeld"], unit="keystrokes", labels=["unsaved keystrokes held in the session"]),
    ChartSpec(fields=["workPausedSeconds"], unit="s", labels=["work paused by the link"]),
    ChartSpec(fields=["userDataOnDeviceMb"], unit="MB", labels=["user data on device"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())
