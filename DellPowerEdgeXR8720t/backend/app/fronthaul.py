"""Bits per fronthaul link (DCI-239): what one 25 GbE port carries for one radio.

Pure arithmetic for an O-RAN split 7.2x user plane with block floating point
(BFP) compression. One spatial stream at full load is

    resource blocks x (12 subcarriers x 2 x bits + 8) x symbols a second,

plus framing overhead. The 8 is the compression parameter octet each resource
block carries: 4 reserved bits and a 4-bit exponent.

Read for this module:

* the resource block counts, 3GPP TS 38.101-1 V17.5.0 (ETSI TS 138 101-1),
  Table 5.3.2-1;
* the one-octet compression parameter per resource block, O-RAN CUS-plane
  v12.01 (ETSI TS 103 859 V12.0.1), Table 8.3.3.15-1 and Annex D.

Estimates and choices of this twin: the framing overhead, the 90% ceiling on a
port, and (in ``engine.SITE``) the carrier, the streams per radio and the bit
width. The model sizes the larger direction, every symbol full. Control-plane
and synchronization traffic is left out.
"""

from __future__ import annotations

import math

from .leveling import L
from .models import FronthaulCell, FronthaulRow, SourceLink

SUBCARRIERS_PER_RB = 12
SYMBOLS_PER_SLOT = 14  # normal cyclic prefix

#: Compression parameter per resource block: one octet for BFP.
BFP_PARAM_BITS = 8

#: Ethernet, eCPRI and section headers over the samples, for frames of about
#: 1,500 bytes. Estimate; jumbo frames lower it.
OVERHEAD = 0.044

#: SFP28 line rate (Dell lists the ports at 25 GbE).
PORT_GBPS = 25.0

#: The share of a port this twin is willing to fill. Its own choice.
MAX_UTIL = 0.9

_BW_MHZ = (5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 60, 70, 80, 90, 100)
_RB_ROWS: dict[int, tuple[int | None, ...]] = {
    15: (25, 52, 79, 106, 133, 160, 188, 216, 242, 270, None, None, None, None, None),
    30: (11, 24, 38, 51, 65, 78, 92, 106, 119, 133, 162, 189, 217, 245, 273),
    60: (None, 11, 18, 24, 31, 38, 44, 51, 58, 65, 79, 93, 107, 121, 135),
}

#: (carrier MHz, subcarrier spacing kHz) -> maximum resource blocks.
MAX_RB: dict[tuple[int, int], int] = {
    (bw, scs): rb
    for scs, row in _RB_ROWS.items()
    for bw, rb in zip(_BW_MHZ, row, strict=True)
    if rb is not None
}


def symbols_per_second(scs_khz: int) -> int:
    """14 symbols a slot, and one slot a millisecond per 15 kHz of spacing."""
    return SYMBOLS_PER_SLOT * 1000 * scs_khz // 15


def stream_gbps(
    bw_mhz: int = 100,
    scs_khz: int = 30,
    bfp_bits: int = 9,
    param_bits: int = BFP_PARAM_BITS,
    overhead: float = OVERHEAD,
) -> float:
    """One spatial stream on the wire, every symbol full."""
    if (bw_mhz, scs_khz) not in MAX_RB:
        raise ValueError(f"no 3GPP entry for {bw_mhz} MHz at {scs_khz} kHz")
    if not 1 <= bfp_bits <= 16 or param_bits < 0 or overhead < 0:
        raise ValueError("bit widths and overhead out of range")
    block = SUBCARRIERS_PER_RB * 2 * bfp_bits + param_bits
    bits = MAX_RB[bw_mhz, scs_khz] * block * symbols_per_second(scs_khz)
    return bits * (1 + overhead) / 1e9


def radio_gbps(streams: int, **stream) -> float:
    if streams < 1:
        raise ValueError("a radio has at least one stream")
    return streams * stream_gbps(**stream)


def ports_for(
    gbps: float, port_gbps: float = PORT_GBPS, max_util: float = MAX_UTIL
) -> int:
    """Ports one radio needs, none filled past ``max_util``."""
    if gbps <= 0 or port_gbps <= 0 or not 0 < max_util <= 1:
        raise ValueError("rates must be positive and max_util in (0, 1]")
    return math.ceil(gbps / (port_gbps * max_util) - 1e-9)


#: The radios and bit widths the page compares.
RADIOS = (("4 streams", 4), ("8 streams", 8), ("16 streams", 16))
BIT_WIDTHS = (9, 8, 7)


def rows(carrier_mhz: int) -> list[FronthaulRow]:
    out = []
    for label, streams in RADIOS:
        cells = []
        for bits in BIT_WIDTHS:
            gbps = radio_gbps(streams, bw_mhz=carrier_mhz, bfp_bits=bits)
            cells.append(
                FronthaulCell(
                    bfp_bits=bits,
                    gbps=round(gbps, 2),
                    port_share_percent=round(100 * gbps / PORT_GBPS, 1),
                    ports=ports_for(gbps),
                )
            )
        out.append(FronthaulRow(label=label, streams=streams, cells=cells))
    return out


NOTE = L(
    novice=(
        "Every radio sends the server a constant flood of measurements of the "
        "radio signal. This table estimates how much, in billions of bits a "
        "second, when the cell is completely full. A stream is one separate "
        "signal sharing the same airwaves; bigger antennas carry more of them. "
        "A quiet cell sends less, but the link has to be big enough for the "
        "full load, because a measurement that arrives late is lost. The "
        "measurements are squeezed by rounding them to fewer bits. Fewer bits "
        "fit more on the cable and make the signal a little less exact; this "
        "twin does not work out by how much."
    ),
    standard=(
        "These are estimates of the peak with every symbol full, in the larger "
        "direction. Real traffic is lower when the cell is not busy, but the "
        "link is sized for the peak because a late symbol is lost. The bit "
        "width is the block floating point compression. Fewer bits fit more "
        "streams on a port and cost signal quality, which this twin does not "
        "calculate. Framing overhead of 4.4% and a 90% ceiling on a port are "
        "the twin's assumptions."
    ),
    expert=(
        "Split 7.2x U-plane, 30 kHz SCS, full load, larger direction, 8-bit "
        "udCompParam per PRB. 4.4% framing overhead and a 90% port ceiling are "
        "assumed. C-plane and S-plane excluded; EVM cost of narrower BFP not "
        "modelled."
    ),
)

SOURCES = [
    SourceLink(
        label="3GPP TS 38.101-1 V17.5.0, Table 5.3.2-1: resource blocks by carrier",
        url="https://www.etsi.org/deliver/etsi_ts/138100_138199/13810101/17.05.00_60/ts_13810101v170500p.pdf",
    ),
    SourceLink(
        label="O-RAN fronthaul CUS-plane v12.01, Table 8.3.3.15-1: one compression octet per block",
        url="https://www.etsi.org/deliver/etsi_ts/103800_103899/103859/12.00.01_60/ts_103859v120001p.pdf",
    ),
]
