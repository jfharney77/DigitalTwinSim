"""The two docks this twin draws, as data, and the display-fit arithmetic. Pure.

``SD25TB5`` holds the Thunderbolt 5 dock's constants exactly as ``engine.py``
used them before this module existed; ``WD25`` is the USB-C dock beside it
(DCI-202). The difference between them is what sets the limit: on Thunderbolt 5
the link is wide and the handshake sets the watts, on USB-C DisplayPort Alt
Mode the lane count sets the pixels.

WD25 figures are from the Dell Pro Dock WD25/WD25Z and Dell Pro Smart Dock
SD25 User's Guide (Rev. A00, March 2025), read from a mirrored copy on
2026-12-11: two HBR3 lanes ("HBR3 x 2 lanes - 12.9 Gbps"), 130 W adapter,
100 W to Dell computers and 96 W to others, the per-port budgets, 2.5 GbE, a
0.9 m cable and up to four external displays. The multi-stream slot budget
(63 of 64), the 1.006 pixel-rate margin and the monitor timings are
DisplayPort and VESA arithmetic, not Dell's figures. Display Stream
Compression is an input here: 3:1 (24 bits per pixel to 8) is assumed.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import floor

#: DisplayPort 1.4 HBR3 signalling rate per lane, and its 8b/10b coding.
HBR3_GBPS_PER_LANE = 8.1
CODING_EFFICIENCY = 0.8
#: A multi-stream link gives 63 of its 64 time slots to streams.
MST_SLOTS = 63 / 64
#: A stream reserves its pixel rate with this margin.
STREAM_MARGIN = 1.006
BITS_PER_PIXEL = 24
#: Display Stream Compression ratio assumed for the DSC rows (24 to 8 bpp).
#: An assumption: the ratio a monitor negotiates varies.
DSC_RATIO = 3.0


@dataclass(frozen=True)
class Dock:
    model: str
    name: str
    adapter_w: float
    dell_host_w: float
    other_host_w: float
    port_budgets_w: tuple[tuple[str, float], ...]
    #: DisplayPort lanes in the host cable; None where displays are tunnelled.
    dp_lanes: int | None = None
    hbr_gbps_per_lane: float = HBR3_GBPS_PER_LANE
    #: The USB 3.2 data rate beside the DisplayPort lanes, Gb/s.
    usb_data_gbps: float | None = None

    @property
    def downstream_budget_w(self) -> float:
        return sum(w for _, w in self.port_budgets_w)


SD25TB5 = Dock(
    model="sd25tb5",
    name="Dell Pro Thunderbolt 5 Smart Dock SD25TB5",
    adapter_w=330.0,
    dell_host_w=300.0,
    other_host_w=240.0,
    port_budgets_w=(
        ("usb-a-1", 4.5),
        ("usb-a-2", 4.5),
        ("usb-a-3", 4.5),
        ("usb-a-4", 4.5),
        ("usb-c-data", 15.0),
        ("usb-c-mfdp", 7.5),
        ("tb5-down-1", 15.0),
        ("tb5-down-2", 15.0),
    ),
)

WD25 = Dock(
    model="wd25",
    name="Dell Pro Dock WD25",
    adapter_w=130.0,
    dell_host_w=100.0,
    other_host_w=96.0,
    port_budgets_w=(
        ("usb-a-1", 4.5),
        ("usb-a-2", 4.5),
        ("usb-a-3", 4.5),
        ("usb-a-4", 4.5),
        ("usb-c-data", 15.0),
        ("usb-c-mfdp", 7.5),
    ),
    dp_lanes=2,
    usb_data_gbps=10.0,
)

DOCKS = {d.model: d for d in (SD25TB5, WD25)}


def stream_budget_gbps(lanes: int, per_lane: float = HBR3_GBPS_PER_LANE) -> float:
    """What a multi-stream link of ``lanes`` lanes can give to streams."""
    return lanes * per_lane * CODING_EFFICIENCY * MST_SLOTS


def cvt_rb2_clock_mhz(h_active: int, v_active: int, hz: int) -> float:
    """Pixel clock of VESA CVT reduced blanking version 2: 80 pixels of
    horizontal blanking, at least 460 microseconds of vertical."""
    line_us = (1e6 / hz - 460.0) / v_active
    v_blank = floor(460.0 / line_us) + 1
    return (h_active + 80) * (v_active + v_blank) * hz / 1e6


@dataclass(frozen=True)
class Mode:
    name: str
    pixel_clock_mhz: float
    timing: str


FHD60 = Mode("FHD 1920 x 1080 at 60 Hz", 138.5, "CVT reduced blanking")
QHD60 = Mode("QHD 2560 x 1440 at 60 Hz", 241.5, "CVT reduced blanking")
UHD60 = Mode("4K 3840 x 2160 at 60 Hz", 522.614, "CVT reduced blanking v2")
UHD60_RB = Mode("4K 3840 x 2160 at 60 Hz, older timing", 533.25, "CVT reduced blanking v1")
HD60 = Mode("HD 1280 x 720 at 60 Hz", 74.25, "CTA-861")
SXGA60 = Mode("SXGA 1280 x 1024 at 60 Hz", 108.0, "VESA DMT")
QHD120 = Mode("QHD 2560 x 1440 at 120 Hz", round(cvt_rb2_clock_mhz(2560, 1440, 120), 3), "CVT reduced blanking v2")
UW6K60 = Mode("6K 6144 x 3456 at 60 Hz", round(cvt_rb2_clock_mhz(6144, 3456, 60), 3), "CVT reduced blanking v2")
WUHD60 = Mode("5K2K 5120 x 2160 at 60 Hz", round(cvt_rb2_clock_mhz(5120, 2160, 60), 3), "CVT reduced blanking v2")
WQHD60 = Mode("WQHD 3440 x 1440 at 60 Hz", round(cvt_rb2_clock_mhz(3440, 1440, 60), 3), "CVT reduced blanking v2")


def mode_gbps(mode: Mode, dsc: bool = False, dsc_ratio: float = DSC_RATIO) -> float:
    """What one stream of this mode reserves."""
    gbps = mode.pixel_clock_mhz * BITS_PER_PIXEL * STREAM_MARGIN / 1000.0
    return gbps / dsc_ratio if dsc else gbps


@dataclass(frozen=True)
class Fit:
    need_gbps: float
    budget_gbps: float
    displays: int
    #: Enough bandwidth for every stream.
    fits_bandwidth: bool
    #: No more screens than the dock drives.
    fits_outputs: bool

    @property
    def fits(self) -> bool:
        return self.fits_bandwidth and self.fits_outputs


#: "External displays supported: Up to four" (user's guide, Table 6).
MAX_DISPLAYS = 4


def display_fit(
    dock: Dock,
    modes: list[Mode],
    *,
    lanes: int | None = None,
    dsc: bool = False,
    dsc_ratio: float = DSC_RATIO,
) -> Fit:
    """Do these screens fit the dock's DisplayPort lanes?"""
    lanes = lanes if lanes is not None else dock.dp_lanes
    if lanes is None:
        raise ValueError(f"{dock.model} tunnels DisplayPort; it has no fixed lane count")
    need = sum(mode_gbps(m, dsc, dsc_ratio) for m in modes)
    budget = stream_budget_gbps(lanes, dock.hbr_gbps_per_lane)
    return Fit(
        need_gbps=round(need, 3),
        budget_gbps=round(budget, 3),
        displays=len(modes),
        fits_bandwidth=need <= budget,
        fits_outputs=len(modes) <= MAX_DISPLAYS,
    )


@dataclass(frozen=True)
class TableRow:
    screens: int
    mode: Mode
    dsc: bool
    #: What Dell says: "offered", "not offered", or the brochure's row.
    dell: str


#: The rows the page shows and the tests pin.
TABLE: tuple[TableRow, ...] = (
    TableRow(1, UHD60, False, "offered"),
    TableRow(1, QHD120, False, "offered"),
    TableRow(2, QHD60, False, "offered"),
    TableRow(3, FHD60, False, "offered"),
    TableRow(4, SXGA60, False, "offered (user's guide)"),
    TableRow(4, HD60, False, "offered (family brochure)"),
    TableRow(2, UHD60, False, "not offered"),
    TableRow(3, QHD60, False, "not offered"),
    TableRow(4, FHD60, False, "not offered"),
    TableRow(1, UHD60_RB, False, "older monitor timing"),
    TableRow(1, UW6K60, True, "offered with DSC"),
    TableRow(2, WUHD60, True, "offered with DSC"),
    TableRow(3, WQHD60, True, "offered with DSC"),
    TableRow(4, WQHD60, True, "offered with DSC"),
)
