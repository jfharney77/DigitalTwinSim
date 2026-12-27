"""A desktop power supply on three timescales (DCI-333).

A steady power budget says whether a supply can carry a build's average
draw. It does not say whether the supply shuts the PC down, because a
graphics card draws short spikes well above its rated power, and a supply's
over-power protection (OPP) trips on a filtered value, not an instantaneous
one. This module models three things, each on its own timescale:

1. **Microseconds to tens of milliseconds.** Spikes arrive at random on top
   of a steady base load; the protection is a low-pass filter on output
   power with a trip point. ``trip_rate_per_hour`` is the closed form for
   spikes that do not overlap; ``simulate`` is an event-driven run that lets
   them overlap.
2. **Tens of milliseconds.** The bulk capacitor carries the load through a
   mains dropout: ``hold_up_ms``.
3. **Seconds and longer.** Efficiency, wall watts and the supply's own heat:
   ``wall_and_heat``.

Nothing here belongs to one product. A twin passes its own rating, load and
card power. The tables below are the only fixed figures, and each names the
page it was read from on 2026-12-19:

- ``EIGHTY_PLUS_115V``: the 80 PLUS programme's 115 V efficiency points, as
  tabled in Wikipedia's "80 Plus" article.
- ``EXCURSION_TABLE`` and ``HOLD_UP_REQUIRED_MS``: Intel's ATX12VO Desktop
  Power Supply Design Guide, revision 2.0 (Table 3-3 and "Voltage Hold-Up
  Time"). The ATX 3.0 guide carries the same excursion rows.
- ``cem_excursion_limit``: the PCI Express CEM 5.0 limit on a card's
  excursions, as reproduced in the same Intel guide (Table 3-1).

Everything a caller supplies about a real supply's trip point, filter and
bulk capacitor is an estimate unless the caller has a source: no desktop
maker publishes them. The first-order filter is itself a simplification;
``stages=2`` runs two equal first-order stages in series with the same total
time constant, to show how much the answer depends on the filter's shape.

Pure: no IO and no clock. ``simulate`` and ``sample_spikes`` draw from a
``random.Random`` seeded by the caller, so the same seed gives the same run.
"""

from __future__ import annotations

import heapq
import math
import random
from dataclasses import dataclass, replace
from typing import Literal, NamedTuple, Sequence

Tier = Literal["gold", "platinum", "titanium"]

#: 80 PLUS, 115 V internal non-redundant: (load fraction, efficiency percent).
EIGHTY_PLUS_115V: dict[str, tuple[tuple[float, float], ...]] = {
    "gold": ((0.20, 87.0), (0.50, 90.0), (1.00, 87.0)),
    "platinum": ((0.20, 90.0), (0.50, 92.0), (1.00, 89.0)),
    "titanium": ((0.10, 90.0), (0.20, 92.0), (0.50, 94.0), (1.00, 90.0)),
}


class ExcursionRow(NamedTuple):
    """One row of Intel's power-excursion test: the supply must hold
    regulation while the load alternates between ``percent`` of rated power
    for ``seconds`` and a lower level for the rest of the cycle."""

    percent: float     # of the supply's rated power
    seconds: float     # how long each excursion lasts
    duty: float        # share of the cycle spent at the excursion level


#: Intel ATX12VO guide 2.0, Table 3-3, supplies over 450 W with a 12VHPWR
#: connector. (Supplies of 450 W or less, or without the connector, have
#: lower rows: 110 / 135 / 145 / 150 %.)
EXCURSION_TABLE: tuple[ExcursionRow, ...] = (
    ExcursionRow(120.0, 0.100, 0.50),
    ExcursionRow(160.0, 0.010, 0.25),
    ExcursionRow(180.0, 0.001, 0.20),
    ExcursionRow(200.0, 0.0001, 0.10),
)

#: Intel ATX12VO guide 2.0: output held in regulation for at least this long
#: after input power is lost, at maximum continuous load.
HOLD_UP_REQUIRED_MS = 17.0


@dataclass(frozen=True)
class SupplySpec:
    rated_w: float
    tier: Tier
    opp_ratio: float      # trip point as a multiple of rated power (estimate unless sourced)
    opp_tau_s: float      # the protection filter's time constant (estimate unless sourced)
    bulk_uf: float        # bulk capacitor, microfarads
    v_bulk: float         # boost output the capacitor sits at, volts
    v_min: float          # where the DC-DC stage drops out, volts
    dc_eff: float         # DC-DC stage efficiency, 0 to 1


@dataclass(frozen=True)
class SpikeStats:
    """Spikes arrive as a Poisson process; each has a peak ratio ``a``
    (card power during the spike over its rated power) and a duration, both
    log-normal and independent."""

    rate_hz: float
    a_median: float
    a_sigma: float
    tau_median_s: float
    tau_sigma: float
    source: str


class SimResult(NamedTuple):
    seconds: float
    spikes: int
    trips: int
    #: Trips in which no spike since the filter last sat near the base load
    #: could have tripped a settled filter on its own: the ones the closed
    #: form cannot see.
    trips_with_company: int
    trips_per_hour: float
    max_filtered_w: float


class Spike(NamedTuple):
    a: float
    tau_s: float
    trips: bool


# --- the protection filter -------------------------------------------------

def filter_gain(tau_s: float, opp_tau_s: float, stages: int = 1) -> float:
    """The filter's peak response to a rectangular pulse of unit height and
    length ``tau_s``, between 0 and 1.

    One stage: ``1 - exp(-tau/tau_opp)``, reached as the pulse ends. Two
    equal stages of ``tau_opp / 2`` each: the second stage goes on rising
    after the pulse ends until the first has fallen to meet it, so the peak
    comes later and is found from that crossing."""
    if tau_s <= 0.0:
        return 0.0
    if stages == 1:
        return -math.expm1(-tau_s / opp_tau_s)
    if stages != 2:
        raise ValueError("stages must be 1 or 2")
    ts = opp_tau_s / 2.0
    x = tau_s / ts
    e = math.exp(-x)
    y1 = 1.0 - e
    y2 = 1.0 - e * (1.0 + x)
    # After the pulse the input is 0: y1 decays, y2 peaks where y1 == y2.
    rest = (y1 - y2) / y1          # in units of ts
    er = math.exp(-rest)
    return y2 * er + y1 * rest * er


def spike_threshold(supply: SupplySpec, base_w: float, tgp_w: float, tau_s: float,
                    stages: int = 1) -> float:
    """``A*(tau)``: the peak ratio above which one spike of length ``tau_s``
    trips the supply, starting from a filter settled at ``base_w``.

        A* = 1 + (k * P_R - P_0) / (TGP * g(tau))

    Infinite when the pulse is too short to move the filter at all."""
    head = supply.opp_ratio * supply.rated_w - base_w
    if head <= 0.0:
        return 1.0
    g = filter_gain(tau_s, supply.opp_tau_s, stages)
    if g <= 0.0:
        return math.inf
    return 1.0 + head / (tgp_w * g)


def tolerance_envelope(supply: SupplySpec, base_w: float, tgp_w: float,
                       taus: Sequence[float], stages: int = 1) -> list[float]:
    """Total output power, as a multiple of rated power, that one spike of
    each length may reach before it trips: ``(P_0 + TGP (A* - 1)) / P_R``.
    It does not depend on ``tgp_w`` (the product cancels); the argument is
    kept so the call reads like the others. Falls from very large for short
    spikes to the trip point ``k`` for long ones."""
    out = []
    for tau in taus:
        a = spike_threshold(supply, base_w, tgp_w, tau, stages)
        out.append(math.inf if math.isinf(a) else (base_w + tgp_w * (a - 1.0)) / supply.rated_w)
    return out


def _upper_tail(x: float) -> float:
    return 0.5 * math.erfc(x / math.sqrt(2.0))


def trip_probability(supply: SupplySpec, spikes: SpikeStats, base_w: float, tgp_w: float,
                     stages: int = 1, points: int = 4000, within_cem: bool = False) -> float:
    """The share of spikes that trip the supply on their own:

        p = integral over ln(tau) of  pdf(ln tau) * P(a > A*(tau))

    by the midpoint rule over six standard deviations either side of the
    median duration.

    A log-normal has no ceiling, so a few drawn spikes are larger than
    PCI-SIG lets a card draw. ``within_cem`` clips each spike's ratio to
    ``cem_excursion_limit`` of its length: a spike then trips only where
    ``A*(tau)`` lies under that limit."""
    if supply.opp_ratio * supply.rated_w <= base_w:
        return 1.0
    mu_a = math.log(spikes.a_median)
    mu_t = math.log(spikes.tau_median_s)
    span = 12.0 * spikes.tau_sigma
    h = span / points
    total = 0.0
    for i in range(points):
        ln_tau = mu_t - span / 2.0 + (i + 0.5) * h
        z = (ln_tau - mu_t) / spikes.tau_sigma
        need = spike_threshold(supply, base_w, tgp_w, math.exp(ln_tau), stages)
        if math.isinf(need):
            continue
        if within_cem and need >= cem_excursion_limit(math.exp(ln_tau)):
            continue
        density = math.exp(-0.5 * z * z) / (spikes.tau_sigma * math.sqrt(2.0 * math.pi))
        total += density * _upper_tail((math.log(need) - mu_a) / spikes.a_sigma)
    return total * h


def trip_rate_per_hour(supply: SupplySpec, spikes: SpikeStats, base_w: float, tgp_w: float,
                       stages: int = 1, within_cem: bool = False) -> float:
    """Trips per hour if every spike met a settled filter: rate x p x 3600.

    This is a lower bound once spikes arrive often. Two moderate spikes that
    overlap, or follow each other inside the filter's memory, can trip a
    supply neither would trip alone, and because the single-spike trip is a
    rare tail event the pairs can outnumber it even when spikes overlap only
    a few percent of the time. ``simulate`` counts both."""
    return spikes.rate_hz * 3600.0 * trip_probability(
        supply, spikes, base_w, tgp_w, stages, within_cem=within_cem)


def margin_map(supply: SupplySpec, spikes: SpikeStats, base_w: float, tgp_w: float,
               opp_ratios: Sequence[float], opp_taus: Sequence[float],
               stages: int = 1, within_cem: bool = False) -> list[list[float]]:
    """Trips per hour for each (filter time constant, trip point): one row
    per entry of ``opp_taus``, one column per entry of ``opp_ratios``."""
    return [
        [
            trip_rate_per_hour(replace(supply, opp_ratio=k, opp_tau_s=tau), spikes, base_w, tgp_w,
                               stages, within_cem)
            for k in opp_ratios
        ]
        for tau in opp_taus
    ]


def min_opp_ratio(supply: SupplySpec, spikes: SpikeStats, base_w: float, tgp_w: float,
                  target_per_h: float, stages: int = 1, ceiling: float = 4.0,
                  within_cem: bool = False) -> float:
    """The lowest trip point, as a multiple of rated power, that keeps the
    single-spike trip rate at or under ``target_per_h``, by bisection.
    ``math.inf`` if even ``ceiling`` times rated power is not enough."""
    def rate(k: float) -> float:
        return trip_rate_per_hour(replace(supply, opp_ratio=k), spikes, base_w, tgp_w, stages, within_cem)

    lo = base_w / supply.rated_w
    hi = ceiling
    if rate(hi) > target_per_h:
        return math.inf
    for _ in range(60):
        mid = (lo + hi) / 2.0
        if rate(mid) > target_per_h:
            lo = mid
        else:
            hi = mid
    return hi


# --- the published limits ---------------------------------------------------

def cem_excursion_limit(seconds: float) -> float:
    """PCI Express CEM 5.0: the most a card's power, averaged over any
    interval of this length, may be as a multiple of its sustained power.
    3 up to 100 microseconds, ``4 - 0.2171 ln(T in microseconds)`` up to one
    second, 1 from there."""
    micro = seconds * 1e6
    if micro <= 100.0:
        return 3.0
    if micro >= 1e6:
        return 1.0
    return 4.0 - 0.2171 * math.log(micro)


def excursion_rest_fraction(row: ExcursionRow) -> float:
    """The lower level of Intel's test cycle as a share of rated power, set
    so the cycle's RMS power is the rating:
    ``sqrt((1 - d e^2) / (1 - d))`` with ``e`` the excursion multiple."""
    e = row.percent / 100.0
    return math.sqrt((1.0 - row.duty * e * e) / (1.0 - row.duty))


def excursion_test_peak(supply: SupplySpec, row: ExcursionRow) -> float:
    """The highest value a one-stage filter reaches, as a multiple of rated
    power, once Intel's test cycle for this row has repeated long enough to
    settle: a square wave between the excursion level for ``T_E`` and the
    rest level for ``T_C = T_E (1 - d) / d``.

        peak = rest + (excursion - rest) (1 - e^(-T_E/tau)) / (1 - e^(-(T_E+T_C)/tau))
    """
    e = row.percent / 100.0
    rest = excursion_rest_fraction(row)
    period = row.seconds / row.duty
    rise = -math.expm1(-row.seconds / supply.opp_tau_s)
    cycle = -math.expm1(-period / supply.opp_tau_s)
    return rest + (e - rest) * rise / cycle


def excursion_test_margins(supply: SupplySpec,
                           table: Sequence[ExcursionRow] = EXCURSION_TABLE) -> list[float]:
    """Trip point minus the filter's settled peak, per row, in multiples of
    rated power. A negative figure means a supply with this trip point and
    filter would shut down during that row of the test."""
    return [supply.opp_ratio - excursion_test_peak(supply, row) for row in table]


def min_opp_ratio_for_excursions(supply: SupplySpec,
                                 table: Sequence[ExcursionRow] = EXCURSION_TABLE) -> float:
    """The lowest trip point that survives every row of the test with this
    filter time constant."""
    return max(excursion_test_peak(supply, row) for row in table)


# --- hold-up ----------------------------------------------------------------

def bulk_joules(supply: SupplySpec) -> float:
    """Energy the bulk capacitor gives up between its working voltage and
    the converter's dropout: ``C (V0^2 - Vmin^2) / 2``."""
    return 0.5 * supply.bulk_uf * 1e-6 * (supply.v_bulk ** 2 - supply.v_min ** 2)


def hold_up_ms(supply: SupplySpec, dc_w: float) -> float:
    """How long the output holds after the mains stops, at ``dc_w`` of load:
    ``E_b * eta_dc / P``."""
    if dc_w <= 0.0:
        return math.inf
    return bulk_joules(supply) * supply.dc_eff / dc_w * 1000.0


def bulk_uf_for_hold_up(rated_w: float, ms: float, v_bulk: float, v_min: float,
                        dc_eff: float) -> float:
    """The smallest bulk capacitor, in microfarads, that holds ``rated_w``
    for ``ms``. A way to size an unpublished capacitor from a published
    requirement; the result is still an estimate."""
    return 2.0 * rated_w * (ms / 1000.0) / (dc_eff * (v_bulk ** 2 - v_min ** 2)) * 1e6


def spike_joules(tgp_w: float, a: float, tau_s: float) -> float:
    """The extra energy one spike draws: ``TGP (a - 1) tau``."""
    return tgp_w * (a - 1.0) * tau_s


# --- efficiency -------------------------------------------------------------

def efficiency_percent(tier: str, load_fraction: float) -> float:
    """Straight lines through the tier's 80 PLUS points, flat below the
    lowest and above the highest. The points are minimums a certified unit
    must meet, not a measured curve."""
    points = EIGHTY_PLUS_115V[tier]
    if load_fraction <= points[0][0]:
        return points[0][1]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if load_fraction <= x1:
            return y0 + (y1 - y0) * (load_fraction - x0) / (x1 - x0)
    return points[-1][1]


def wall_and_heat(supply: SupplySpec, dc_w: float) -> tuple[float, float]:
    """(watts drawn from the wall, watts the supply turns to heat)."""
    wall = dc_w / (efficiency_percent(supply.tier, dc_w / supply.rated_w) / 100.0)
    return wall, wall - dc_w


# --- sampling and simulation ------------------------------------------------

def sample_spikes(supply: SupplySpec, spikes: SpikeStats, base_w: float, tgp_w: float,
                  count: int, seed: int, stages: int = 1, within_cem: bool = False) -> list[Spike]:
    """``count`` spikes drawn from the statistics, each marked with whether
    it would trip a settled filter. For drawing dots against the envelope."""
    rng = random.Random(seed)
    mu_a = math.log(spikes.a_median)
    mu_t = math.log(spikes.tau_median_s)
    out = []
    for _ in range(count):
        a = math.exp(rng.gauss(mu_a, spikes.a_sigma))
        tau = math.exp(rng.gauss(mu_t, spikes.tau_sigma))
        if within_cem:
            a = min(a, cem_excursion_limit(tau))
        out.append(Spike(a, tau, a > spike_threshold(supply, base_w, tgp_w, tau, stages)))
    return out


def simulate(supply: SupplySpec, spikes: SpikeStats, base_w: float, tgp_w: float,
             seconds: float, seed: int, stages: int = 1, within_cem: bool = False) -> SimResult:
    """Run the filter through ``seconds`` of random spikes, event by event.

    Between events the output power is constant, so the filter is advanced
    exactly; spikes that overlap add. After a trip the PC is taken to have
    restarted: the filter goes back to the base load and spikes in progress
    are dropped."""
    if stages not in (1, 2):
        raise ValueError("stages must be 1 or 2")
    rng = random.Random(seed)
    mu_a = math.log(spikes.a_median)
    mu_t = math.log(spikes.tau_median_s)
    limit = supply.opp_ratio * supply.rated_w
    ts = supply.opp_tau_s / stages
    quiet = 1e-3 * max(limit - base_w, 1.0)
    head = limit - base_w

    ends: list[tuple[float, float]] = []   # (end time, extra watts)
    extra = 0.0
    y1 = y2 = base_w                       # y2 is unused with one stage
    t = 0.0
    count = trips = company = 0
    alone = False                          # could a spike in this cluster trip by itself?
    peak = base_w
    next_start = rng.expovariate(spikes.rate_hz) if spikes.rate_hz > 0.0 else math.inf

    while True:
        t_next = min(next_start, ends[0][0] if ends else math.inf, seconds)
        dt = t_next - t
        p = base_w + extra
        tripped = False
        if dt > 0.0:
            e = math.exp(-dt / ts)
            if stages == 1:
                y1 = p + (y1 - p) * e
                top = y1
            else:
                top = None
                if y1 > y2 and y1 != p:
                    rest = ts * (y1 - y2) / (y1 - p)
                    if 0.0 < rest < dt:
                        er = math.exp(-rest / ts)
                        top = p + (y2 - p) * er + (y1 - p) * (rest / ts) * er
                y2 = p + (y2 - p) * e + (y1 - p) * (dt / ts) * e
                y1 = p + (y1 - p) * e
                top = y2 if top is None else max(top, y2)
            peak = max(peak, top)
            tripped = top > limit
        t = t_next
        if tripped:
            trips += 1
            if not alone:
                company += 1
            ends.clear()
            extra = 0.0
            y1 = y2 = base_w
            alone = False
        if t >= seconds:
            break
        if ends and ends[0][0] <= t:
            _, gone = heapq.heappop(ends)
            extra = extra - gone if ends else 0.0
        elif next_start <= t:
            level = y1 if stages == 1 else max(y1, y2)
            if not ends and level - base_w <= quiet:
                alone = False
            a = math.exp(rng.gauss(mu_a, spikes.a_sigma))
            tau = math.exp(rng.gauss(mu_t, spikes.tau_sigma))
            if within_cem:
                a = min(a, cem_excursion_limit(tau))
            watts = tgp_w * (a - 1.0)
            heapq.heappush(ends, (t + tau, watts))
            extra += watts
            count += 1
            if watts * filter_gain(tau, supply.opp_tau_s, stages) > head:
                alone = True
            next_start = t + rng.expovariate(spikes.rate_hz)

    return SimResult(seconds, count, trips, company, trips / seconds * 3600.0, peak)
