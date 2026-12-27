"""The PowerEdge R770AP's memory arithmetic, pure and small.

Every bandwidth, per-core and capacity figure the twin shows is computed
here and nowhere else. Pure: no I/O, no clock, no randomness; it imports
only ``typing`` so the engine that calls it stays pure (AST-checked).

Sourced figures (README.md and sources.json name the pages and dates):

* Dell, R770AP product page (read 2026-12-10): two Xeon 6 6900-series
  P-core processors, up to 128 cores; 24 DDR5 DIMM slots; RDIMM only;
  up to 6,400 MT/s; RDIMM 3 TB maximum.
* Intel, Xeon 6980P specifications page (read 2026-12-10): 128 cores,
  2.0 GHz base, 3.2 GHz all-core turbo, 500 W TDP, 12 memory channels,
  DDR5 6,400 MT/s and MRDIMM 8,800 MT/s, two AVX-512 FMA units.
* The R770 row is this repo's DellPowerEdgeR770 twin's own figures: 16
  channels on two sockets (eight a socket), 32 slots, up to 6,400 MT/s, up
  to 86 P-cores a processor.

Estimates, each flagged ``ESTIMATE`` below and listed in the README's
estimated table: the bandwidth one core can pull alone (``B_CORE_GBPS``),
the sustained fraction of the peak (``ETA``), the clock the FLOP ceiling
uses (``AVX_CLOCK_GHZ``), and the share of TDP the active cores draw.
"""

from __future__ import annotations

from typing import NamedTuple

# --- Sourced ---------------------------------------------------------------

#: A DDR5 channel carries 64 data bits, 8 bytes, per transfer.
BYTES_PER_TRANSFER = 8
SOCKETS = 2                      # Dell product page
CHANNELS_PER_SOCKET = 12         # Intel 6980P page: 12 memory channels
SLOTS_TOTAL = 24                 # Dell product page: 24 DDR5 DIMM slots
RDIMM_MTS = 6400                 # Dell product page: up to 6400 MT/s
MRDIMM_MTS = 8800                # Intel 6980P page; NOT on Dell's R770AP page
CORES_PER_SOCKET = 128           # Dell "up to 128 cores"; Intel 6980P: 128
TDP_W = 500                      # Intel 6980P page
MAX_CAPACITY_GB = 3 * 1024       # Dell product page: "RDIMM 3 TB"
#: The module the trace fills with: Dell's 3 TB over 24 slots. Dell's page
#: names no module size; 128 GB is what its two figures imply.
TRACE_DIMM_GB = MAX_CAPACITY_GB // SLOTS_TOTAL
FMA_UNITS = 2                    # Intel 6980P page: AVX-512 FMA units

# The R770 twin's figures (DellPowerEdgeR770/backend/app/engine.py, README.md).
R770_CHANNELS_PER_SOCKET = 8     # 16 channels on two sockets
R770_SLOTS_TOTAL = 32            # two DIMMs per channel
R770_CORES_PER_SOCKET = 86       # up to 86 P-cores
R770_MTS = 6400

# --- Estimates ----------------------------------------------------------------

#: ESTIMATE. Bandwidth one core can pull from DRAM on its own, GB/s. One core
#: is limited by the misses it can keep in flight, not by the channels.
#: Neither Dell nor Intel publishes it for the 6980P.
B_CORE_GBPS = 12.0
#: ESTIMATE. Sustained share of the arithmetic peak a STREAM-triad-like
#: kernel reaches. Refresh, read-write turnarounds and page misses keep a
#: real kernel below the peak; no vendor figure for this part was read.
ETA = 0.80
#: ESTIMATE. All-core AVX-512 clock for the FLOP ceiling. Intel's page gives
#: 2.0 GHz base and 3.2 GHz all-core turbo but no AVX-512 all-core clock;
#: the base clock stands in for it.
AVX_CLOCK_GHZ = 2.0
#: FP64 FLOP per cycle per core: two FMA units x 8 FP64 lanes x 2 (multiply
#: and add). Arithmetic from Intel's unit count.
FLOP_PER_CYCLE = FMA_UNITS * 8 * 2
#: STREAM triad a[i] = b[i] + s * c[i]: 2 FLOP per 24 bytes moved (two reads
#: and a write of 8-byte doubles). Textbook arithmetic, not a measurement.
TRIAD_FLOP_PER_BYTE = 2 / 24

ESTIMATES = {
    "B_CORE_GBPS": "bandwidth one core pulls alone; no vendor figure",
    "ETA": "sustained share of peak for a triad-like kernel; no vendor figure",
    "AVX_CLOCK_GHZ": "all-core AVX-512 clock; Intel publishes base and all-core turbo only",
    "processor_watts": "cores x TDP / 128: an even split of TDP over cores, illustrative",
}
ESTIMATE_VALUES = {
    "B_CORE_GBPS": f"{B_CORE_GBPS:g} GB/s",
    "ETA": f"{ETA:g}",
    "AVX_CLOCK_GHZ": f"{AVX_CLOCK_GHZ:g} GHz",
    "processor_watts": f"{TDP_W} W x cores / {CORES_PER_SOCKET}",
}


def peak_gbps(channels: int, mts: int) -> float:
    """Arithmetic peak, GB/s: channels x MT/s x 8 bytes / 1000."""
    return round(channels * mts * BYTES_PER_TRANSFER / 1000, 2)


def per_core(channels: int, mts: int, cores: int) -> float:
    """Peak GB/s per core, rounded to two places; 0 with no cores."""
    if cores <= 0:
        return 0.0
    return round(channels * mts * BYTES_PER_TRANSFER / 1000 / cores, 2)


def sustained_gbps(channels: int, mts: int) -> float:
    """The ceiling a memory-bound kernel can reach: ETA x peak."""
    return round(ETA * channels * mts * BYTES_PER_TRANSFER / 1000, 2)


def delivered_gbps(cores: int, channels: int, mts: int) -> float:
    """B(n) = min(n x b_core, ETA x peak): each core adds its own pull until
    the channels are saturated, then nothing."""
    return round(min(max(cores, 0) * B_CORE_GBPS, ETA * channels * mts * BYTES_PER_TRANSFER / 1000), 2)


def knee_cores(channels: int, mts: int) -> float:
    """The core count past which a memory-bound kernel gains nothing."""
    return round(ETA * channels * mts * BYTES_PER_TRANSFER / 1000 / B_CORE_GBPS, 2)


def peak_gflops(cores: int) -> float:
    """ESTIMATE: FP64 GFLOP/s of ``cores`` at AVX_CLOCK_GHZ."""
    return round(cores * AVX_CLOCK_GHZ * FLOP_PER_CYCLE, 2)


def ridge_flop_per_byte(cores: int, channels: int, mts: int) -> float:
    """Roofline ridge: peak FLOP/s over sustained bytes/s. A kernel below it
    is memory-bound."""
    sustained = ETA * channels * mts * BYTES_PER_TRANSFER / 1000
    if sustained <= 0:
        return 0.0
    return round(peak_gflops(cores) / sustained, 2)


def roof(cores: int, channels: int, mts: int, intensity: float,
         clock_ghz: float = AVX_CLOCK_GHZ) -> float:
    """ESTIMATE-based roofline, GFLOP/s of one socket at ``intensity`` FLOP
    per byte: min(peak arithmetic, intensity x sustained bandwidth). Not
    rounded, so that ratios of two roofs are exact."""
    peak = cores * clock_ghz * FLOP_PER_CYCLE
    slope = ETA * channels * mts * BYTES_PER_TRANSFER / 1000
    return min(peak, max(intensity, 0.0) * slope)


class Roof(NamedTuple):
    """One socket's roofline: a slope (bandwidth) and a flat (arithmetic)."""

    id: str
    label: str
    cores: int
    channels: int
    mts: int
    clock_ghz: float
    flop_per_cycle: int
    peak_gflops: float
    sustained_gbps: float
    ridge_flop_per_byte: float
    basis: str          # "twin" | "sourced" | "counterfactual"


def rooflines() -> list[Roof]:
    """One roof a socket: the R770, the R770AP, and the MRDIMM
    counterfactual. All three take AVX_CLOCK_GHZ, an estimate for the AP;
    applying it to the R770's part as well is this twin's assumption."""
    def one(rid: str, label: str, cores: int, channels: int, mts: int, basis: str) -> Roof:
        return Roof(rid, label, cores, channels, mts, AVX_CLOCK_GHZ, FLOP_PER_CYCLE,
                    peak_gflops(cores), sustained_gbps(channels, mts),
                    ridge_flop_per_byte(cores, channels, mts), basis)

    return [
        one("r770", "R770 socket", R770_CORES_PER_SOCKET, R770_CHANNELS_PER_SOCKET, R770_MTS, "twin"),
        one("r770ap", "R770AP socket", CORES_PER_SOCKET, CHANNELS_PER_SOCKET, RDIMM_MTS, "sourced"),
        one("mrdimm", "R770AP with MRDIMM 8800 (Dell does not sell it)", CORES_PER_SOCKET,
            CHANNELS_PER_SOCKET, MRDIMM_MTS, "counterfactual"),
    ]


def capacity_tb(dimm_gb: int, dimms: int = SLOTS_TOTAL) -> float:
    """Capacity in TB (1 TB = 1024 GB), held to Dell's 3 TB ceiling: a
    module that would exceed it is not a build Dell lists."""
    if dimm_gb * dimms > MAX_CAPACITY_GB:
        raise ValueError(f"{dimms} x {dimm_gb} GB exceeds Dell's {MAX_CAPACITY_GB // 1024} TB ceiling")
    return round(dimm_gb * dimms / 1024, 3)


def processor_watts(cores: int) -> float:
    """ILLUSTRATIVE: TDP split evenly over the cores, times the active ones."""
    return round(TDP_W * max(0, min(cores, CORES_PER_SOCKET)) / CORES_PER_SOCKET, 1)


class Row(NamedTuple):
    """One line of the per-socket and per-core table."""

    id: str
    machine: str
    channels: int
    mts: int
    cores: int
    peak_gbps: float
    gbps_per_core: float
    basis: str          # "twin" | "sourced" | "counterfactual"
    note: str


def table() -> list[Row]:
    """The spec's table, every number from the functions above."""
    return [
        Row("r770", "PowerEdge R770 (the R770 twin's figures)", R770_CHANNELS_PER_SOCKET, R770_MTS,
            R770_CORES_PER_SOCKET, peak_gbps(R770_CHANNELS_PER_SOCKET, R770_MTS),
            per_core(R770_CHANNELS_PER_SOCKET, R770_MTS, R770_CORES_PER_SOCKET), "twin",
            "Eight channels a socket, two slots each; up to 86 P-cores."),
        Row("r770ap", "PowerEdge R770AP (Dell's figures)", CHANNELS_PER_SOCKET, RDIMM_MTS,
            CORES_PER_SOCKET, peak_gbps(CHANNELS_PER_SOCKET, RDIMM_MTS),
            per_core(CHANNELS_PER_SOCKET, RDIMM_MTS, CORES_PER_SOCKET), "sourced",
            "Twelve channels a socket, one slot each; up to 128 cores."),
        Row("mrdimm", "R770AP with MRDIMM 8800 (not on Dell's spec sheet)", CHANNELS_PER_SOCKET,
            MRDIMM_MTS, CORES_PER_SOCKET, peak_gbps(CHANNELS_PER_SOCKET, MRDIMM_MTS),
            per_core(CHANNELS_PER_SOCKET, MRDIMM_MTS, CORES_PER_SOCKET), "counterfactual",
            "Intel lists MRDIMM 8800 for the 6980P; Dell's R770AP page lists RDIMM only. "
            "Not a buyable option."),
    ]
