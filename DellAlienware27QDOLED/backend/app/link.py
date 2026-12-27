"""Does a mode fit a cable without compression? Pure arithmetic (DCI-352).

A stream is ``pixel clock x bits per pixel``; a link carries its line rate
less its coding. The functions that do that are the ones in
``DellUltraSharp49/backend/app/link.py``, copied (engines are shared by copy
in this repo, not by import); HDMI's link and the fit table are added here.

Where the figures come from:

* DisplayPort 1.4: four lanes at 8.1 Gb/s, 32.4 Gb/s, and Display Stream
  Compression "up to 3:1" are VESA's announcement, read 2026-12-18
  (``VESA_DP14_URL``).
* HDMI 2.1: "up to 48Gbps" is HDMI Licensing Administrator's page, read
  2026-12-18 (``HDMI_URL``).
* The codings (8b/10b on DisplayPort 1.4, 16b/18b on HDMI 2.1 FRL) are the
  standards' figures, **written from memory and not re-read**.
* A pixel clock is Dell's own where its guide's timing table was read (the
  AW2725D) and an **estimate** where it was not (the AW2725Q): VESA's reduced
  blanking rule, 460 microseconds of vertical blank at least, with 80 pixels
  of horizontal blank (version 2, DCI-352's assumption) or 160 (version 1,
  which reproduces Dell's AW2725D row to the 0.25 MHz step).

Forward error correction, which DisplayPort adds under DSC, is not counted.
"""

from __future__ import annotations

import math

VESA_DP14_URL = "https://vesa.org/featured-articles/vesa-publishes-displayport-standard-version-1-4/"
HDMI_URL = "https://www.hdmi.org/spec21sub/ultrahighspeedcable"

#: DisplayPort 1.4's fastest lane, Gb/s on the wire (VESA), and its lanes.
HBR3_LANE_GBPS = 8.1
DP_LANES = 4
#: 8b/10b: eight data bits in every ten sent. From memory, not re-read.
_DP_CODING = 8 / 10
#: HDMI 2.1's fastest link, Gb/s on the wire (HDMI LA).
HDMI_FRL_GBPS = 48.0
#: 16b/18b. From memory, not re-read.
_HDMI_CODING = 16 / 18
#: The most VESA says DSC 1.2 compresses.
DSC_MAX_RATIO = 3.0

_CVT_MIN_V_BLANK_US = 460.0
#: Horizontal blank, pixels, under the two versions of reduced blanking.
H_BLANK_RB2 = 80
H_BLANK_RB1 = 160

PORTS = ("dp14", "hdmi21")
PORT_LABEL = {"dp14": "DisplayPort 1.4 (4 x HBR3)", "hdmi21": "HDMI 2.1 (48 Gb/s FRL)"}


def v_total(height: int, hz: int) -> int:
    """Lines per frame under reduced blanking: the picture's lines plus the
    fewest whole lines that last at least 460 microseconds."""
    line_us = (1e6 / hz - _CVT_MIN_V_BLANK_US) / height
    return height + math.floor(_CVT_MIN_V_BLANK_US / line_us) + 1


def cvt_rb(width: int, height: int, hz: int, h_blank: int = H_BLANK_RB2) -> float:
    """The pixel clock of a mode under VESA reduced blanking, MHz. An
    estimate of a monitor's timing where none is published."""
    return (width + h_blank) * v_total(height, hz) * hz / 1e6


def cvt_rb2(width: int, height: int, hz: int) -> float:
    """Reduced blanking version 2 (80-pixel horizontal blank), MHz."""
    return cvt_rb(width, height, hz, H_BLANK_RB2)


def stream_gbps(clock_mhz: float, bits_per_pixel: float) -> float:
    """What a mode puts on the wire, Gb/s, before the link's own coding."""
    return clock_mhz * bits_per_pixel / 1000


def capacity_gbps(port: str) -> float:
    """The picture data a port's link carries at its fastest, Gb/s."""
    if port == "dp14":
        return round(DP_LANES * HBR3_LANE_GBPS * _DP_CODING, 2)
    if port == "hdmi21":
        return round(HDMI_FRL_GBPS * _HDMI_CODING, 2)
    raise ValueError(f"unknown port {port!r}")


def max_bits_per_pixel(clock_mhz: float, port: str) -> float:
    """The most bits a pixel can have and still fit the port uncompressed."""
    return capacity_gbps(port) * 1000 / clock_mhz


def fit(clock_mhz: float, port: str, bits_per_colour: int) -> dict:
    """One mode on one port at full colour (three samples a pixel)."""
    need = stream_gbps(clock_mhz, 3 * bits_per_colour)
    cap = capacity_gbps(port)
    return {
        "port": port,
        "bits_per_colour": bits_per_colour,
        "gbps": need,
        "capacity_gbps": cap,
        "share": need / cap,
        "fits": need <= cap,
        # What the stream would be at DSC's largest ratio, and whether that fits.
        "gbps_at_dsc_max": need / DSC_MAX_RATIO,
        "fits_with_dsc": need / DSC_MAX_RATIO <= cap,
    }


def fit_table(clock_mhz: float) -> list[dict]:
    """Both ports at 8 and 10 bits per colour, in a fixed order."""
    return [fit(clock_mhz, port, bits) for port in PORTS for bits in (8, 10)]
