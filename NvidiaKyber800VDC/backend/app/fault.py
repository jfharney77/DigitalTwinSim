"""A bolted short on the 800 V DC bus (TI-044): closed forms, no IO.

The circuit is the smallest one that can answer the question. The bus
capacitance ``C``, charged to ``V``, discharges into a short through the loop
inductance ``L`` and resistance ``R``. Time zero is the instant of the short.

- While the capacitors still hold the bus, ``i(t)`` rises as
  ``(V/R)(1 - exp(-tR/L))`` to a very good approximation, with initial slope
  ``V/L``. That formula assumes a bus that never sags, so it is kept here as
  ``stiff_bus_amps``, an upper bound.
- ``current_amps`` and ``bus_volts_at`` solve the series RLC exactly, so the
  bus sags as the capacitors empty. When the capacitor voltage reaches zero
  it stays there (the converters' diodes carry the loop current), and the
  current decays as ``exp(-tR/L)``.
- The neighbouring racks are tapped part-way along the loop. Both parts of
  the loop are given the same L/R ratio, so the tap voltage is exactly
  ``BRANCH_SHARE * v_bus`` while the fault current flows.
- A device clears the fault at its trip time. Arcing and interruption time
  are ignored.

Left out on purpose: source current fed by the rectifiers, converter current
limiting, arc resistance, the racks' own input capacitance. This is a
first-order bound and not a protection study.
"""

from __future__ import annotations

import cmath
import math
from typing import NamedTuple


class Constant(NamedTuple):
    """One input of the model, with its unit and whether it is an estimate."""

    label: str
    value: float
    unit: str
    estimate: bool
    source: str


_EST = "This twin's estimate; no data sheet was opened."

LOOP_INDUCTANCE_UH = Constant("Fault loop inductance (default)", 2.0, "uH", True, _EST)
LOOP_RESISTANCE_MOHM = Constant("Fault loop resistance", 4.0, "mOhm", True, _EST)
BUS_CAPACITANCE_MF = Constant("Bus capacitance", 20.0, "mF", True, _EST)
BRANCH_SHARE = Constant(
    "Share of the loop's L and R beyond the row's tap point", 0.5, "ratio", True, _EST
)
CONVERTER_MIN_VOLTS = Constant("Converter minimum input", 600.0, "V", True, _EST)
RECHARGE_AMPS = Constant(
    "Current available to recharge a sagged bus", 2000.0, "A", True, _EST
)
SSCB_TRIP_S = Constant(
    "Solid-state branch breaker, time to open", 10e-6, "s", True,
    "This twin's estimate. NVIDIA's 2026 white paper says only that "
    "solid-state breakers can isolate faults in under a millisecond.",
)
MCCB_TRIP_S = Constant(
    "Moulded-case branch breaker, clearing time", 20e-3, "s", False,
    "NVIDIA's 2026 white paper: up to approximately 20 ms at the 125 A "
    "branch, depending on device and fault conditions. The upper figure is used.",
)
FUSE_I2T_A2S = Constant("Fuse, total clearing I2t", 5.0e4, "A2s", True, _EST)
ROW_FAST_TRIP_S = Constant("Row feeder, solid-state, trip delay", 200e-6, "s", True, _EST)
ROW_SLOW_TRIP_S = Constant("Row feeder, delayed mechanical, trip delay", 50e-3, "s", True, _EST)
NEIGHBOUR_RACKS = Constant("Healthy racks sharing the row", 3, "racks", True,
                           "This twin's assumption: a row of four racks.")

CONSTANTS: tuple[Constant, ...] = (
    LOOP_INDUCTANCE_UH, LOOP_RESISTANCE_MOHM, BUS_CAPACITANCE_MF, BRANCH_SHARE,
    CONVERTER_MIN_VOLTS, RECHARGE_AMPS, SSCB_TRIP_S, MCCB_TRIP_S, FUSE_I2T_A2S,
    ROW_FAST_TRIP_S, ROW_SLOW_TRIP_S, NEIGHBOUR_RACKS,
)

BRANCH_DEVICES = ("sscb", "fuse", "mccb")
ROW_DEVICES = ("delayed", "solid-state")


class Loop(NamedTuple):
    """One fault circuit in SI units."""

    volts: float
    henries: float
    ohms: float
    farads: float


def loop_for(volts: float, inductance_uh: float) -> Loop:
    return Loop(
        float(volts),
        inductance_uh * 1e-6,
        LOOP_RESISTANCE_MOHM.value * 1e-3,
        BUS_CAPACITANCE_MF.value * 1e-3,
    )


def initial_slope_a_per_s(loop: Loop) -> float:
    return loop.volts / loop.henries


def stiff_bus_amps(t: float, loop: Loop) -> float:
    """(V/R)(1 - exp(-tR/L)): the current if the bus never sagged."""
    return loop.volts / loop.ohms * -math.expm1(-t * loop.ohms / loop.henries)


def _rates(loop: Loop) -> tuple[float, complex]:
    alpha = loop.ohms / (2.0 * loop.henries)
    wd = cmath.sqrt(1.0 / (loop.henries * loop.farads) - alpha * alpha)
    return alpha, wd if abs(wd) > 1e-9 else complex(1e-9)


def _ringing(t: float, loop: Loop) -> tuple[float, float]:
    """(current, capacitor voltage) of the series RLC, ignoring the diodes."""
    alpha, wd = _rates(loop)
    decay = math.exp(-alpha * t)
    s, c = cmath.sin(wd * t), cmath.cos(wd * t)
    i = loop.volts / (loop.henries * wd) * decay * s
    v = loop.volts * decay * (c + alpha / wd * s)
    return i.real, v.real


def bus_empty_seconds(loop: Loop) -> float:
    """When the capacitor voltage reaches zero; infinity if it never does."""
    alpha, wd = _rates(loop)
    if wd.imag:  # overdamped: the voltage decays and never crosses zero
        return math.inf
    return (math.pi - math.atan2(wd.real, alpha)) / wd.real


def peak_seconds(loop: Loop) -> float:
    alpha, wd = _rates(loop)
    if wd.imag:
        return math.atanh(wd.imag / alpha) / wd.imag
    return math.atan2(wd.real, alpha) / wd.real


def current_amps(t: float, loop: Loop) -> float:
    t0 = bus_empty_seconds(loop)
    if t <= t0:
        return _ringing(t, loop)[0]
    return _ringing(t0, loop)[0] * math.exp(-(t - t0) * loop.ohms / loop.henries)


def bus_volts_at(t: float, loop: Loop) -> float:
    if t >= bus_empty_seconds(loop):
        return 0.0
    return _ringing(t, loop)[1]


def i2t_a2s(t: float, loop: Loop) -> float:
    """Integral of i squared, from the energy balance: what left the
    capacitors and is not now in the inductance was burnt in R."""
    v, i = bus_volts_at(t, loop), current_amps(t, loop)
    spent = 0.5 * loop.farads * (loop.volts**2 - v**2) - 0.5 * loop.henries * i**2
    return max(0.0, spent / loop.ohms)


def peak_through(t_clear: float, loop: Loop) -> float:
    """The highest current reached before the fault is cleared."""
    return current_amps(min(t_clear, peak_seconds(loop)), loop)


def _first_time(predicate, hi: float = 1.0) -> float:
    """First t in [0, hi] where a monotone predicate turns true (bisection)."""
    lo = 0.0
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        if predicate(mid):
            hi = mid
        else:
            lo = mid
    return hi


def fuse_clear_seconds(loop: Loop) -> float:
    return _first_time(lambda t: i2t_a2s(t, loop) >= FUSE_I2T_A2S.value)


def branch_trip_seconds(device: str, loop: Loop) -> float:
    if device == "sscb":
        return SSCB_TRIP_S.value
    if device == "mccb":
        return MCCB_TRIP_S.value
    return fuse_clear_seconds(loop)


def row_trip_seconds(row: str) -> float:
    return ROW_FAST_TRIP_S.value if row == "solid-state" else ROW_SLOW_TRIP_S.value


class Outcome(NamedTuple):
    device: str
    row: str
    ride_ms: float
    clear_seconds: float
    cleared_by: str  # "branch" or "row"
    selective: bool
    peak_amps: float
    i2t: float
    bus_volts: float  # capacitor voltage when the fault is cleared (its lowest)
    row_volts: float  # lowest voltage at the neighbours' tap
    below_min_ms: float
    racks_down: int


def clear(device: str, row: str, ride_ms: float, inductance_uh: float, volts: float) -> Outcome:
    """What happens when ``device`` protects the faulty branch and ``row``
    protects the feeder above it."""
    loop = loop_for(volts, inductance_uh)
    t_branch = branch_trip_seconds(device, loop)
    t_row = row_trip_seconds(row)
    selective = t_branch < t_row
    t = min(t_branch, t_row)
    share, v_min = BRANCH_SHARE.value, CONVERTER_MIN_VOLTS.value
    v_end = bus_volts_at(t, loop)

    below = 0.0
    if share * v_end < v_min:
        if share * volts < v_min:
            first = 0.0
        else:
            first = _first_time(lambda s: share * bus_volts_at(s, loop) < v_min, t)
        below = t - first
    if v_end < v_min:  # the bus stays low until it is recharged
        below += loop.farads * (v_min - v_end) / RECHARGE_AMPS.value
    below_ms = below * 1e3

    # A row device that opens takes the whole row's feed with it: no hold-up
    # time brings it back.
    down = not selective or below_ms > ride_ms
    return Outcome(
        device, row, ride_ms, t, "branch" if selective else "row", selective,
        peak_through(t, loop), i2t_a2s(t, loop), v_end, share * v_end,
        below_ms, int(NEIGHBOUR_RACKS.value) if down else 0,
    )
