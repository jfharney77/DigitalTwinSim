"""Memory width as arithmetic. Pure: no imports beyond ``__future__``.

One SODIMM is one 64-bit channel. Two channels are the 128 bits Intel's
footnote asks for before the graphics may be called Iris Xe. Everything here
is a function of the module count, the transfer rate and the workload; no
figure is typed twice.

Units: MT/s is million transfers a second, GB is 10^9 bytes, GFLOP is 10^9
single-precision floating-point operations.
"""

from __future__ import annotations

#: Data bits on one DDR4 or DDR5 channel. Dell's manual prints "DRAM bus
#: width: 64-bit" for this laptop; Intel's footnote calls two of them
#: "128-bit (dual channel)".
CHANNEL_BITS = 64

#: Memory channels on the Core i7-1355U (Intel's specification page).
MAX_CHANNELS = 2

BRAND_SINGLE = "Intel UHD Graphics"
BRAND_DUAL = "Intel Iris Xe Graphics"


def channels(modules: int) -> int:
    """Channels in use. Each of the two SODIMM slots is taken to sit on its
    own channel, so one module is one channel and two are two."""
    if modules < 1:
        raise ValueError("a laptop that boots has at least one module")
    return min(modules, MAX_CHANNELS)


def width_bits(channel_count: int) -> int:
    return channel_count * CHANNEL_BITS


def peak_gbps(channel_count: int, mts: float) -> float:
    """Peak bandwidth: transfers a second times bytes a transfer, per channel."""
    return channel_count * mts * (CHANNEL_BITS // 8) / 1000.0


def graphics_brand(channel_count: int) -> str:
    """Intel's rule for this processor: Iris Xe needs 128-bit memory,
    otherwise the UHD brand is used."""
    return BRAND_DUAL if width_bits(channel_count) >= 128 else BRAND_SINGLE


def peak_gflops(execution_units: int, flop_per_unit_cycle: float, ghz: float) -> float:
    """The graphics' own ceiling. The first and last factors are Intel's; the
    middle one is the twin's estimate."""
    return execution_units * flop_per_unit_cycle * ghz


def ridge_flop_per_byte(peak_flops: float, gbps: float) -> float:
    """The workload intensity at which memory stops being the limit."""
    return peak_flops / gbps


def attainable(flops_per_byte: float, peak_flops: float, gbps: float) -> float:
    """The roofline: a pass gets what memory can feed it or what the graphics
    can compute, whichever is less."""
    return min(peak_flops, flops_per_byte * gbps)


def bound(flops_per_byte: float, peak_flops: float, gbps: float) -> str:
    return "memory" if flops_per_byte * gbps < peak_flops else "compute"


def scanout_gbps(width_px: int, height_px: int, bytes_per_pixel: int, hz: float) -> float:
    """Bytes read to show the picture: every pixel once a refresh."""
    return width_px * height_px * bytes_per_pixel * hz / 1e9


def scanout_share(scan_gbps: float, gbps: float) -> float:
    return scan_gbps / gbps


def left_on_the_table_gbps(modules: int, mts: float) -> float:
    """Bandwidth the processor could read and the installed modules do not
    connect: the empty channel."""
    return peak_gbps(MAX_CHANNELS, mts) - peak_gbps(channels(modules), mts)
