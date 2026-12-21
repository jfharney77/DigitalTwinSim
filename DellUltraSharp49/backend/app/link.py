"""One USB-C cable, four fast pairs, two ways to spend them. Pure arithmetic
(DCI-362).

A USB-C cable that carries a picture by DisplayPort Alternate Mode splits its
four high-speed pairs between DisplayPort lanes and USB 3: either all four are
DisplayPort lanes and the hub is left the cable's separate USB 2.0 pair, or
two are lanes and two carry USB 3. Dell's menu item for that choice on the
U4924DW is **USB-C Prioritization** (High Resolution / High Data Speed).

Nothing here knows the monitor. The lane rates (5.4 and 8.1 Gb/s), the split
(four lanes, or two beside SuperSpeed USB) and USB 2.0's separate pins are as
VESA's announcements state them, read 2026-12-18 (``catalog.VESA_ALT_MODE_URL``,
``catalog.VESA_DP14_URL``). The 8b/10b and 128b/132b codings and USB 2.0's
0.48 Gb/s are the standards' figures, written from memory and not re-read.
``USB2_PRACTICAL_GBPS`` is an **estimate**.

A stream is ``pixel clock x bits per pixel``; a link carries its line rate
less its coding.
"""

from __future__ import annotations

import math

#: DisplayPort lane rates, Gb/s on the wire (VESA; HBR2 is DisplayPort 1.2's
#: fastest, HBR3 DisplayPort 1.3/1.4's).
LANE_GBPS = {"HBR2": 5.4, "HBR3": 8.1}
#: 8b/10b coding: eight data bits in every ten sent.
_CODING = 8 / 10

#: What each USB-C Prioritization setting does with the four pairs.
SETTINGS = {
    "high_resolution": {"dp_lanes": 4, "usb": "usb2"},
    "high_data_speed": {"dp_lanes": 2, "usb": "usb3"},
}

#: USB 2.0 signals at 0.48 Gb/s. **Estimate**: about 0.3 Gb/s of bulk data in
#: practice (35 to 40 MB/s), shared by everything on the hub.
USB2_SIGNALLING_GBPS = 0.48
USB2_PRACTICAL_GBPS = 0.3
#: USB 3.2 Gen 2: 10 Gb/s on the wire, 128b/132b coding.
USB3_GEN2_GBPS = round(10 * 128 / 132, 2)  # 9.7

_CVT_H_BLANK = 80
_CVT_MIN_V_BLANK_US = 460.0


def cvt_rb2(width: int, height: int, hz: int) -> float:
    """The pixel clock of a mode under VESA CVT reduced blanking v2 (80-pixel
    horizontal blank, at least 460 us of vertical blank), MHz. An estimate of
    a monitor's timing where none is published; the U4924DW's guide does
    publish one, so the twin uses this only for comparison."""
    line_us = (1e6 / hz - _CVT_MIN_V_BLANK_US) / height
    v_blank = math.floor(_CVT_MIN_V_BLANK_US / line_us) + 1
    return (width + _CVT_H_BLANK) * (height + v_blank) * hz / 1e6


def stream_gbps(clock_mhz: float, bits_per_pixel: int) -> float:
    """What a mode puts on the wire, Gb/s, before the link's own coding."""
    return clock_mhz * bits_per_pixel / 1000


def dp_capacity_gbps(lanes: int, rate: str = "HBR3") -> float:
    """The picture data a number of DisplayPort lanes carries, Gb/s."""
    if lanes not in (0, 1, 2, 4):
        raise ValueError(f"DisplayPort runs on 1, 2 or 4 lanes, not {lanes}")
    if rate not in LANE_GBPS:
        raise ValueError(f"unknown lane rate {rate!r}")
    return round(lanes * LANE_GBPS[rate] * _CODING, 2)


def usb_usable_gbps(mode: str) -> float:
    """What the hub has to share, Gb/s. ``usb2`` is an estimate of practical
    bulk throughput, not the signalling rate; ``usb3`` is USB 3.2 Gen 2 after
    coding; ``none`` is no USB path."""
    if mode == "usb2":
        return USB2_PRACTICAL_GBPS
    if mode == "usb3":
        return USB3_GEN2_GBPS
    if mode == "none":
        return 0.0
    raise ValueError(f"unknown USB mode {mode!r}")


def ethernet_usable_gbps(port_gbps: float, usb_mode: str) -> float:
    """A network port behind the hub can carry no more than the hub's own
    upstream link, and no more than its rating."""
    return min(port_gbps, usb_usable_gbps(usb_mode))


def share(gbps: float, capacity: float) -> float:
    """Share of the lanes' capacity a stream takes; over 1.0 does not fit."""
    return gbps / capacity


def pairs(setting: str) -> list[str]:
    """What each of the four fast pairs carries: ``dp`` or ``usb3``."""
    lanes = SETTINGS[setting]["dp_lanes"]
    return ["dp"] * lanes + ["usb3"] * (4 - lanes)


def prioritization_table(clock_mhz: float, port_gbps: float = 2.5, rate: str = "HBR3") -> list[dict]:
    """The two settings on one lane rate, for a 60 Hz mode of this pixel
    clock: lanes, capacity, whether 8 and 10 bits per colour fit, and what is
    left for the hub and a network port behind it."""
    rows = []
    for setting in ("high_resolution", "high_data_speed"):
        lanes = SETTINGS[setting]["dp_lanes"]
        usb = SETTINGS[setting]["usb"]
        capacity = dp_capacity_gbps(lanes, rate)
        need8 = stream_gbps(clock_mhz, 24)
        need10 = stream_gbps(clock_mhz, 30)
        rows.append({
            "setting": setting,
            "rate": rate,
            "dp_lanes": lanes,
            "dp_gbps": capacity,
            "share_8": share(need8, capacity),
            "share_10": share(need10, capacity),
            "fits_8": need8 <= capacity,
            "fits_10": need10 <= capacity,
            "usb": usb,
            "ethernet_gbps": ethernet_usable_gbps(port_gbps, usb),
        })
    return rows
