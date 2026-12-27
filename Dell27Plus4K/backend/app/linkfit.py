"""Does a video mode fit a cable? Pure arithmetic (DCI-227).

The same model as DellUltraSharp52's ``raw_gbps``, with the three inputs it
did not have: the blanking of the timing, the bits per colour, and the chroma
format. A stream is ``pixel clock x bits per pixel``; a link carries its line
rate less its coding. Nothing here knows the monitor.

Timings:

* ``active``  - visible pixels only, no blanking;
* ``cvt_rb2`` - VESA CVT reduced blanking v2 (80-pixel horizontal blank, at
  least 460 us of vertical blank), computed below. An **estimate** of what a
  monitor might advertise on DisplayPort;
* ``cta861``  - the CTA-861 raster for 3840 x 2160 (4400 x 2250).
"""

from __future__ import annotations

import math

#: DisplayPort 1.4 HBR3: four lanes of 8.1 Gb/s, 8b/10b coding (VESA).
DP14_HBR3_GBPS = round(4 * 8.1 * 8 / 10, 2)  # 25.92

#: HDMI 2.1 Fixed Rate Link: (lanes, Gb/s a lane), 16b/18b coding.
FRL_RATES = ((4, 6), (4, 8), (4, 10), (4, 12))

_CVT_H_BLANK = 80
_CVT_MIN_V_BLANK_US = 460.0
_CTA_TOTALS = {(3840, 2160): (4400, 2250)}

#: Bits per pixel: (chroma, bits per colour). 4:2:2 carries two samples a pixel.
_SAMPLES = {"rgb": 3, "422": 2}


def pixel_clock_mhz(width: int, height: int, hz: int, timing: str) -> float:
    """The pixel clock of a mode under one of the three timings, MHz."""
    if timing == "active":
        return width * height * hz / 1e6
    if timing == "cvt_rb2":
        line_us = (1e6 / hz - _CVT_MIN_V_BLANK_US) / height
        v_blank = math.floor(_CVT_MIN_V_BLANK_US / line_us) + 1
        return (width + _CVT_H_BLANK) * (height + v_blank) * hz / 1e6
    if timing == "cta861":
        if (width, height) not in _CTA_TOTALS:
            raise ValueError(f"no CTA-861 raster held for {width} x {height}")
        h_total, v_total = _CTA_TOTALS[(width, height)]
        return h_total * v_total * hz / 1e6
    raise ValueError(f"unknown timing {timing!r}")


def bits_per_pixel(bits: int, chroma: str = "rgb") -> int:
    return _SAMPLES[chroma] * bits


def stream_gbps(clock_mhz: float, bits: int, chroma: str = "rgb") -> float:
    """What a mode puts on the wire, Gb/s, before the link's own coding."""
    return clock_mhz * bits_per_pixel(bits, chroma) / 1000


def link_gbps(input_: str, frl: tuple[int, int] | None = None) -> float:
    """The payload of a link, Gb/s: DisplayPort 1.4 at HBR3, or HDMI 2.1 at a
    **named** FRL rate. HDMI has no default, because the S2725QS's rate is not
    published."""
    if input_ == "dp14":
        return DP14_HBR3_GBPS
    if input_ == "hdmi21":
        if frl not in FRL_RATES:
            raise ValueError("HDMI 2.1 needs one of the FRL rates, e.g. (4, 10)")
        lanes, rate = frl
        return round(lanes * rate * 16 / 18, 3)
    raise ValueError(f"unknown input {input_!r}")


def share(gbps: float, link: float) -> float:
    """Share of a link's payload a stream takes; over 1.0 does not fit."""
    return gbps / link


def fits(
    width: int, height: int, hz: int, bits: int, *, timing: str,
    input_: str = "dp14", frl: tuple[int, int] | None = None, chroma: str = "rgb",
    clock_mhz: float | None = None,
) -> dict:
    """Whether a mode fits, the share used, and if it does not, the first
    fallback that does, tried in order: 8 bits, then 60 Hz, then 4:2:2.
    ``clock_mhz`` overrides the computed clock with a published one (for the
    asked mode only; a 60 Hz fallback is computed from ``timing``)."""
    link = link_gbps(input_, frl)

    def need(h: int, b: int, c: str) -> float:
        clock = clock_mhz if clock_mhz is not None and h == hz else pixel_clock_mhz(width, height, h, timing)
        return stream_gbps(clock, b, c)

    asked = need(hz, bits, chroma)
    fallback = None
    if asked > link:
        for label, h, b, c in (
            ("8 bits", hz, 8, chroma),
            ("60 Hz", 60, bits, chroma),
            ("4:2:2", hz, bits, "422"),
        ):
            if (h, b, c) != (hz, bits, chroma) and need(h, b, c) <= link:
                fallback = {"label": label, "hz": h, "bits": b, "chroma": c, "gbps": need(h, b, c)}
                break
    return {
        "gbps": asked,
        "link_gbps": link,
        "share": share(asked, link),
        "fits": asked <= link,
        "fallback": fallback,
    }
