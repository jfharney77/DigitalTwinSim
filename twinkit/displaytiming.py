"""Video timing: from a mode to a pixel clock, a line time and a link share
(DCI-337, reused by DCI-339).

A monitor is sent a picture as lines. Each frame is ``v_total`` lines, of
which ``v_active`` carry picture and the rest are the vertical blank; each
line is ``h_active + h_blank`` pixel periods. Everything else follows::

    pixel_clock = (h_active + h_blank) x v_total x refresh
    line_time   = 1 / (v_total x refresh)
    mid_screen  = (v_active / 2) x line_time      # time to draw the top half
    active_scan = v_active x line_time

Pure arithmetic: it imports ``math`` and ``dataclasses`` and nothing else, so
an engine can use it and stay pure.

Where the rules come from:

* **Reduced blanking.** ``cvt_rb2`` uses VESA's reduced-blanking rule: a
  vertical blank of at least 460 microseconds, in whole lines, and 80 pixels
  of horizontal blank (version 2; version 1 uses 160). The 460 microseconds
  and the "whole lines, plus one" rounding are as implemented in the Linux
  kernel's ``drm_cvt_mode`` (``CVT_RB_MIN_VBLANK``), read 2026-12-19; the
  80-pixel figure is Wikipedia's summary of CVT 1.2, read the same day. VESA's
  own document was not read. A timing made this way is an **estimate** of a
  monitor's timing wherever its maker publishes none.
* **HDMI in TMDS mode** carries at most a 600 MHz character rate (HDMI 2.0's
  18 Gb/s), which is the pixel clock at 8 bits per colour; deeper colour
  raises the character rate by bits/8. From Wikipedia's HDMI article, read
  2026-12-19. HDMI 2.1's faster FRL mode is not modelled here.
* **DisplayPort 1.4** at HBR3: four lanes at 8.1 Gb/s (VESA's announcement).
  The 8b/10b coding that leaves 25.92 Gb/s for the picture is the standard's
  figure, written from memory.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

#: VESA reduced blanking: the vertical blank lasts at least this long.
CVT_RB_MIN_V_BLANK_US = 460.0
#: Horizontal blank, pixels, under reduced blanking version 2 and version 1.
H_BLANK_RB2 = 80
H_BLANK_RB1 = 160

LINUX_CVT_URL = "https://raw.githubusercontent.com/torvalds/linux/master/drivers/gpu/drm/drm_modes.c"
CVT_WIKI_URL = "https://en.wikipedia.org/wiki/Coordinated_Video_Timings"
HDMI_WIKI_URL = "https://en.wikipedia.org/wiki/HDMI"
VESA_DP14_URL = "https://vesa.org/featured-articles/vesa-publishes-displayport-standard-version-1-4/"


@dataclass(frozen=True)
class Timing:
    """One video mode as the cable carries it."""

    h_active: int
    v_active: int
    h_blank: int
    v_total: int
    refresh_hz: float

    def __post_init__(self) -> None:
        if min(self.h_active, self.v_active) <= 0 or self.h_blank < 0:
            raise ValueError("a timing needs a picture and a non-negative blank")
        if self.v_total < self.v_active:
            raise ValueError("v_total cannot be less than v_active")
        if not self.refresh_hz > 0:
            raise ValueError("refresh rate must be positive")

    @property
    def h_total(self) -> int:
        return self.h_active + self.h_blank

    @property
    def v_blank(self) -> int:
        """Lines of vertical blank in each frame."""
        return self.v_total - self.v_active

    @property
    def pixel_clock_hz(self) -> float:
        return self.h_total * self.v_total * self.refresh_hz

    @property
    def line_time_s(self) -> float:
        return 1.0 / (self.v_total * self.refresh_hz)

    @property
    def frame_time_s(self) -> float:
        return 1.0 / self.refresh_hz

    @property
    def active_scan_s(self) -> float:
        """Time to draw every picture line, top to bottom."""
        return self.v_active * self.line_time_s

    @property
    def mid_screen_s(self) -> float:
        """Time from the first picture line to the middle of the screen."""
        return self.v_active / 2 * self.line_time_s

    @property
    def v_blank_s(self) -> float:
        return self.v_blank * self.line_time_s


@dataclass(frozen=True)
class Port:
    """A video link's ceiling, with where the figure was read."""

    id: str
    label: str
    #: "tmds": a ceiling on the character rate. "dp": a ceiling on payload bits.
    kind: str
    #: TMDS: the highest character rate, Hz. 0 for a DisplayPort link.
    max_character_rate_hz: float
    #: DisplayPort: picture payload after coding, bits a second. 0 for TMDS.
    payload_bps: float
    source: str


HDMI_TMDS = Port(
    id="hdmi-tmds",
    label="HDMI, TMDS mode (600 MHz)",
    kind="tmds",
    max_character_rate_hz=600e6,
    payload_bps=0.0,
    source=HDMI_WIKI_URL,
)

DP14_HBR3 = Port(
    id="dp14-hbr3",
    label="DisplayPort 1.4 (4 x HBR3)",
    kind="dp",
    max_character_rate_hz=0.0,
    #: 4 lanes x 8.1 Gb/s x 8/10.
    payload_bps=4 * 8.1e9 * 8 / 10,
    source=VESA_DP14_URL,
)

PORTS: dict[str, Port] = {p.id: p for p in (HDMI_TMDS, DP14_HBR3)}


def cvt_rb_v_total(v_active: int, refresh_hz: float) -> int:
    """Lines per frame under reduced blanking: the picture's lines plus the
    fewest whole lines that last more than 460 microseconds (the kernel's
    ``460 / line period + 1``)."""
    frame_us = 1e6 / refresh_hz
    if frame_us <= CVT_RB_MIN_V_BLANK_US:
        raise ValueError(f"{refresh_hz} Hz leaves no time for a 460 us blank")
    line_us = (frame_us - CVT_RB_MIN_V_BLANK_US) / v_active
    return v_active + math.floor(CVT_RB_MIN_V_BLANK_US / line_us) + 1


def cvt_rb2(h_active: int, v_active: int, refresh_hz: float) -> Timing:
    """A mode under reduced blanking version 2. An estimate where a monitor's
    own timing is not published."""
    return Timing(h_active, v_active, H_BLANK_RB2, cvt_rb_v_total(v_active, refresh_hz), refresh_hz)


def max_pixel_clock_hz(port: Port, bits_per_colour: int = 8) -> float:
    """The fastest pixel clock a port carries at full colour (three samples a
    pixel) and this depth."""
    if port.kind == "tmds":
        return port.max_character_rate_hz * 8 / bits_per_colour
    return port.payload_bps / (3 * bits_per_colour)


def stream_bps(timing: Timing, bits_per_colour: int = 8) -> float:
    """What the mode puts on a DisplayPort link before coding, bits a second:
    every pixel period, blank included, at three samples a pixel."""
    return timing.pixel_clock_hz * 3 * bits_per_colour


def link_use(port: Port, timing: Timing, bits_per_colour: int = 8) -> float:
    """The share of the port's ceiling this mode takes; over 1 does not fit."""
    return timing.pixel_clock_hz / max_pixel_clock_hz(port, bits_per_colour)


def fits(port: Port, timing: Timing, bits_per_colour: int = 8) -> bool:
    return timing.pixel_clock_hz <= max_pixel_clock_hz(port, bits_per_colour)


def max_v_total(port: Port, h_total: int, refresh_hz: float, bits_per_colour: int = 8) -> int:
    """The most lines a frame can have at this width and rate on this port."""
    return math.floor(max_pixel_clock_hz(port, bits_per_colour) / (h_total * refresh_hz))


def tightest_fit(port: Port, h_active: int, v_active: int, refresh_hz: float,
                 h_blank: int = H_BLANK_RB2, bits_per_colour: int = 8) -> Timing | None:
    """The timing with the longest vertical blank that still fits the port at
    this rate, or None when not even the picture lines fit. Not a rule any
    standard states: it is the bound a ceiling puts on a mode."""
    v_total = max_v_total(port, h_active + h_blank, refresh_hz, bits_per_colour)
    if v_total < v_active:
        return None
    return Timing(h_active, v_active, h_blank, v_total, refresh_hz)


def max_refresh_hz_rb2(port: Port, h_active: int, v_active: int, bits_per_colour: int = 8) -> int:
    """The highest whole refresh rate whose reduced-blanking (version 2)
    timing fits the port. The pixel clock rises with the rate, so the search
    stops at the first rate that does not fit."""
    hz = 1
    while 1e6 / (hz + 1) > CVT_RB_MIN_V_BLANK_US and fits(port, cvt_rb2(h_active, v_active, hz + 1), bits_per_colour):
        hz += 1
    if not fits(port, cvt_rb2(h_active, v_active, hz), bits_per_colour):
        raise ValueError("no whole refresh rate fits this port")
    return hz
