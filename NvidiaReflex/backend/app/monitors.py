"""Monitors for the scanout what-if (DCI-339). Pure data.

The trace's scanout is a constant, ``engine.SCANOUT_MS = 2.0``: "about half
of a 4.17 ms refresh, rounded". Here it is derived from a monitor's video
timing instead, through ``twinkit.displaytiming``::

    scanout to mid-screen = (v_active / 2) x line time
    line time             = 1 / (v_total x max refresh)

Under variable refresh the panel waits for the frame, and then draws it at
its maximum line rate whatever the frame rate. So the figure depends on the
monitor's top mode and not on how fast the game runs.

**Every timing is an estimate**: 1920 x 1080 under VESA's reduced-blanking
rule, or for the AW2525HM over HDMI the tightest fit under TMDS's 600 MHz
ceiling (``DellAlienware25``). It is the timing's floor. A monitor may scan
below its top line rate in variable-refresh mode or add processing delay;
none of that is modelled, and nothing here is a measurement.
"""

from __future__ import annotations

from dataclasses import dataclass

from twinkit import displaytiming as dt
from twinkit.displaytiming import HDMI_TMDS, Timing

from .engine import SCANOUT_MS

WIDTH, HEIGHT = 1920, 1080

#: Dell's page for the AW2525HM, read 2026-12-19: "1920 x 1080 at 255Hz
#: (HDMI)", "1920 x 1080 at 320Hz (DisplayPort)", HDMI ports in "TMDS" mode.
AW2525HM_URL = "https://www.dell.com/en-us/shop/monitors/apd/alienware-25-320hz-gaming-monitor-aw2525hm/aw2525hm_monitor/-"

RB = "reduced blanking"
TIGHT = "tightest fit"

DEFAULT_MONITOR_ID = "constant"


@dataclass(frozen=True)
class Monitor:
    id: str
    label: str
    #: None for the trace's constant.
    timing: Timing | None
    basis: str
    note: str

    @property
    def scanout_ms(self) -> float:
        if self.timing is None:
            return SCANOUT_MS
        return self.timing.mid_screen_s * 1e3


def _tight_255() -> Timing:
    timing = dt.tightest_fit(HDMI_TMDS, WIDTH, HEIGHT, 255)
    if timing is None:  # pragma: no cover - 1080 lines fit 600 MHz at 255 Hz
        raise ValueError("255 Hz does not fit TMDS")
    return timing


MONITORS: tuple[Monitor, ...] = (
    Monitor(
        DEFAULT_MONITOR_ID, "The trace's constant", None, "constant",
        "The 2 ms the trace uses: about half of a 240 Hz refresh, rounded.",
    ),
    Monitor(
        "144", "144 Hz", dt.cvt_rb2(WIDTH, HEIGHT, 144), RB,
        "A 1920 x 1080 panel whose top mode is 144 Hz.",
    ),
    Monitor(
        "240", "240 Hz", dt.cvt_rb2(WIDTH, HEIGHT, 240), RB,
        "The monitor the trace describes, with its timing worked out instead of rounded.",
    ),
    Monitor(
        "aw2525hm-hdmi", "Alienware AW2525HM over HDMI, 255 Hz", _tight_255(), TIGHT,
        "Dell lists 255 Hz on HDMI in TMDS mode; the timing is the tightest fit under 600 MHz.",
    ),
    Monitor(
        "aw2525hm-dp", "Alienware AW2525HM over DisplayPort, 320 Hz", dt.cvt_rb2(WIDTH, HEIGHT, 320), RB,
        "Dell lists 320 Hz on DisplayPort 1.4.",
    ),
)

BY_ID: dict[str, Monitor] = {m.id: m for m in MONITORS}
