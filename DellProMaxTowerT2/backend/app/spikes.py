"""When a build that fits on average trips on a spike (DCI-273).

``engine.fit()`` compares a build's peak sum with the supply's rating. A
graphics card does not draw a flat figure: its power moves in excursions
from microseconds to tens of milliseconds, and a supply does not shut down
on the average. It shuts down when its over-power protection has seen too
much for too long. This module gives the fit test a time axis. Additive: the
power trace and ``/api/budget`` do not use it. Pure.

**The protection as a filter.** The sense signal ``y`` follows output power
``P`` through a first-order low-pass, ``dy/dt = (P - y) / tau``, and the
supply trips when ``y > k R`` (``R`` the rating). From steady load
``B = CPU + rest + G`` a rectangular spike that takes the card to ``h G`` for
``d`` leaves

    y(d) = B + (h - 1) G (1 - e^(-d/tau)),

so the largest multiple that survives (the trip curve) and the time a given
height lasts are

    h*(d) = 1 + (k R - B) / (G (1 - e^(-d/tau)))
    d*(h) = -tau ln(1 - (k R - B) / ((h - 1) G)),  finite only if (h - 1) G > k R - B.

``d -> infinity`` gives the steady margin ``1 + (k R - B) / G``; ``d -> 0``
gives no limit at all.

**Spike trains.** A card that spikes to ``h`` for ``d`` every ``T`` and rests
at ``l = (T - h d) / (T - d)`` keeps its average at ``G``. Started from the
steady load, the first spike reaches the single-spike peak above. Once the
cycle has repeated the filter rides lower and peaks at

    y = L + (S - L) (1 - e^(-d/tau)) / (1 - e^(-T/tau)),

with ``S`` and ``L`` the build's total at the two card levels.

**Two published references**, both read on 2026-12-19 from Intel's ATX
Version 3 Multi Rail Desktop Platform Power Supply Design Guide, revision
2.1a: Table 3-3, what a supply must deliver and for how long, and Table 3-1,
which reproduces what PCI Express CEM 5.1 lets a card draw.

**What is an estimate.** ``k`` and ``tau`` are: Dell publishes neither for
this tower's supplies, and Intel's guide does not set them. So is the
first-order filter itself; a real supply also has a fast cycle-by-cycle
current limit this does not cover. So is the 12 V capacitance in the droop
bound except the 3,300 uF row, which is the capacitive load Intel's Table 4-7
tests with, not a property of any supply. Nothing here says a Dell supply
meets or misses the ATX guide: Dell's pages do not say.

``twinkit.psu`` (DCI-333) supplies the filter's gain and the CEM formula for
cards over 75 W; the tables and the per-build arithmetic are here.
"""

from __future__ import annotations

import math

from twinkit import psu

from .engine import (
    CPUS,
    FITTED_CPU,
    FITTED_GPU,
    FITTED_PSU,
    GPUS,
    MATRIX_BUILDS,
    PSUS,
    REST_ALLOWANCE_W,
    fit,
)
from .leveling import L
from .models import (
    CriticalDuration,
    SpikeCurvePoint,
    DroopRow,
    EnvelopeRow,
    ExcursionTestPeak,
    MinimumThreshold,
    SpikeBuild,
    SpikeColumn,
    SpikeEstimate,
    SpikesResponse,
    SurgeExample,
    SweepCell,
    SweepRow,
    TrainPeak,
)

#: The protection. Both are estimates; the sweep shows what moves with them.
OPP_THRESHOLD = 1.2
OPP_TAU_MS = 1.0
SWEEP_THRESHOLDS = (1.1, 1.2, 1.3)
SWEEP_TAUS_MS = (0.5, 1.0, 5.0)

#: The four spike lengths of Intel's table, used as the table's columns.
COLUMNS_MS = (0.1, 1.0, 10.0, 100.0)
#: 33 points from 0.05 ms to 1 s, evenly spaced in the logarithm.
CURVE_MS = tuple(0.05 * (1000.0 / 0.05) ** (i / 32) for i in range(33))

INTEL_PSU_EXCURSION_URL = "https://edc.intel.com/content/www/us/en/design/ipla/software-development-platforms/client/platforms/alder-lake-desktop/atx-version-3-0-multi-rail-desktop-platform-power-supply-design-guide/2.1a/psu-power-excursion/"
INTEL_CARD_EXCURSION_URL = "https://edc.intel.com/content/www/us/en/design/ipla/software-development-platforms/client/platforms/alder-lake-desktop/atx-version-3-0-multi-rail-desktop-platform-power-supply-design-guide/2.1a/pcie-add-in-card-power-excursions/"
INTEL_REGULATION_URL = "https://edc.intel.com/content/www/us/en/design/ipla/software-development-platforms/client/platforms/alder-lake-desktop/atx-version-3-0-multi-rail-desktop-platform-power-supply-design-guide/2.1a/dc-voltage-regulation-required/"
INTEL_CAPACITIVE_LOAD_URL = "https://edc.intel.com/content/www/us/en/design/ipla/software-development-platforms/client/platforms/alder-lake-desktop/atx-version-3-0-multi-rail-desktop-platform-power-supply-design-guide/2.1a/capacitive-load-recommended/"

#: Intel ATX 3 guide rev. 2.1a, Table 3-3: (excursion ms, percent of rating
#: for supplies of 450 W or less or without a 12V-2x6 connector, percent for
#: supplies over 450 W with one, testing duty cycle in percent).
ENVELOPE: tuple[tuple[float, float, float, float], ...] = (
    (0.1, 150.0, 200.0, 5.0),
    (1.0, 145.0, 180.0, 8.0),
    (10.0, 135.0, 160.0, 12.5),
    (100.0, 110.0, 120.0, 25.0),
)
#: The rating above which the guide expects a 12V-2x6 connector.
ENVELOPE_SPLIT_W = 450
#: Table 3-1 has one column for a card's total power when the card is over
#: 75 W and one for the 12 V rail of the slot, which is all a card of 75 W or
#: less has to draw on.
CARD_TOTAL_ABOVE_W = 75

#: Intel ATX 3 guide rev. 2.1a, Table 4-2: +12 V may sit 7% low, 11.20 V.
RAIL_VOLTS = 12.0
RAIL_MIN_VOLTS = 11.20
#: Table 4-7: the capacitive load on each 12 V output the guide tests with.
TEST_CAPACITANCE_UF = 3300.0
DROOP_CAPACITANCES_UF = (2000.0, TEST_CAPACITANCE_UF, 4000.0)
DROOP_SURPLUS_W = 200.0
DROOP_MS = 0.1

#: The surge the fitted build is shown riding through.
SURGE_MULTIPLE = 1.3
SURGE_MS = 20.0


# --- the filter ------------------------------------------------------------------


def base_watts(cpu_w: float, gpu_w: float, rest_w: float = REST_ALLOWANCE_W) -> float:
    """Steady load with every part at its limit: the fit test's peak sum."""
    return cpu_w + rest_w + gpu_w


def filtered_peak(base_w: float, gpu_w: float, multiple: float, d_ms: float,
                  tau_ms: float = OPP_TAU_MS) -> float:
    """What the protection sees as one spike ends."""
    return base_w + (multiple - 1.0) * gpu_w * psu.filter_gain(d_ms / 1000.0, tau_ms / 1000.0)


def trip_multiple(rating_w: float, base_w: float, gpu_w: float, d_ms: float,
                  k: float = OPP_THRESHOLD, tau_ms: float = OPP_TAU_MS) -> float | None:
    """``h*(d)``: the largest card multiple one spike of ``d_ms`` may reach.
    None when no height trips (a spike of no length). 1.0 when the build is
    already over the trip point at rest."""
    margin = k * rating_w - base_w
    if margin <= 0.0:
        return 1.0
    gain = psu.filter_gain(d_ms / 1000.0, tau_ms / 1000.0)
    if gain <= 0.0:
        return None
    return 1.0 + margin / (gpu_w * gain)


def steady_multiple(rating_w: float, base_w: float, gpu_w: float,
                    k: float = OPP_THRESHOLD) -> float:
    """The limit of ``h*`` as the spike outlasts the filter."""
    return 1.0 + max(0.0, k * rating_w - base_w) / gpu_w


def critical_duration(rating_w: float, base_w: float, gpu_w: float, multiple: float,
                      k: float = OPP_THRESHOLD, tau_ms: float = OPP_TAU_MS) -> float | None:
    """``d*(h)`` in milliseconds; None when a spike of this height never
    trips, however long it lasts."""
    margin = k * rating_w - base_w
    if margin <= 0.0:
        return 0.0
    step = (multiple - 1.0) * gpu_w
    if step <= margin:
        return None
    return -tau_ms * math.log(1.0 - margin / step)


def train_low_multiple(multiple: float, d_ms: float, period_ms: float) -> float:
    """Where the card must rest between spikes for its average to stay at
    board power. Raises if the spike alone is more than the average allows."""
    low = (period_ms - multiple * d_ms) / (period_ms - d_ms)
    if low < 0.0:
        raise ValueError("a spike this tall and long is more than the card's average")
    return low


def train_peak(low_w: float, high_w: float, d_ms: float, period_ms: float,
               tau_ms: float = OPP_TAU_MS) -> float:
    """The filter's peak once a square wave between two levels has settled."""
    rise = -math.expm1(-d_ms / tau_ms)
    cycle = -math.expm1(-period_ms / tau_ms)
    return low_w + (high_w - low_w) * rise / cycle


# --- the published references ----------------------------------------------------


def envelope_column(rating_w: float) -> str:
    return "large" if rating_w > ENVELOPE_SPLIT_W else "small"


def envelope_percent(d_ms: float, column: str) -> float:
    """Percent of rating Intel's table requires for a spike of this length.

    The table has four rows. A supply that carries a level for the listed
    time carries it for any shorter time, so a spike is covered by the first
    row at least as long as it is; past the longest row only the rating
    itself is required. That reading of the gaps between rows is this
    twin's, and it is the cautious one."""
    index = 1 if column == "small" else 2
    for row in ENVELOPE:
        if d_ms <= row[0] * (1.0 + 1e-9):
            return row[index]
    return 100.0


def envelope_multiple(rating_w: float, cpu_w: float, gpu_w: float, d_ms: float,
                      column: str | None = None, rest_w: float = REST_ALLOWANCE_W) -> float:
    """Largest card multiple that keeps the build inside the envelope."""
    percent = envelope_percent(d_ms, column or envelope_column(rating_w))
    return (percent / 100.0 * rating_w - cpu_w - rest_w) / gpu_w


def card_column(gpu_w: float) -> str:
    return "total" if gpu_w > CARD_TOTAL_ABOVE_W else "slot"


def card_allowance(gpu_w: float, d_ms: float) -> float:
    """PCI Express CEM 5.1, as Intel's Table 3-1 reproduces it: the most a
    card's power averaged over any interval of this length may be, as a
    multiple of its sustained power. A rectangular spike of length ``d`` has
    that average over its own length, so this is also its greatest height.

    Cards over 75 W: 3 up to 100 us, ``4 - 0.2171 ln(T us)`` up to a second.
    The slot's 12 V rail, for the rest: 2.5, then ``3.25 - 0.1628 ln(T us)``.
    Both are 1 from one second."""
    if gpu_w > CARD_TOTAL_ABOVE_W:
        return psu.cem_excursion_limit(d_ms / 1000.0)
    micro = d_ms * 1000.0
    if micro <= 100.0:
        return 2.5
    if micro >= 1e6:
        return 1.0
    return 3.25 - 0.1628 * math.log(micro)


def test_rest_fraction(percent: float, duty_percent: float) -> float:
    """The rest level of Intel's test cycle, as a share of rating, chosen so
    the cycle's RMS power is the rating (the guide's Table 3-4)."""
    return psu.excursion_rest_fraction(
        psu.ExcursionRow(percent, 0.0, duty_percent / 100.0)
    )


def test_peak(percent: float, d_ms: float, duty_percent: float,
              tau_ms: float = OPP_TAU_MS) -> float:
    """What the modelled protection sees, in multiples of rating, once one
    row of Intel's test has settled."""
    rest = test_rest_fraction(percent, duty_percent)
    return train_peak(rest, percent / 100.0, d_ms, d_ms / (duty_percent / 100.0), tau_ms)


def minimum_threshold(tau_ms: float, column: str) -> float:
    """The lowest trip point, as a multiple of rating, that rides through
    every row of Intel's test with this filter."""
    index = 1 if column == "small" else 2
    return max(test_peak(row[index], row[0], row[3], tau_ms) for row in ENVELOPE)


def passes_test(k: float, tau_ms: float, column: str) -> bool:
    return minimum_threshold(tau_ms, column) <= k


# --- stored charge ---------------------------------------------------------------


def droop_bound(surplus_w: float, d_ms: float, capacitance_uf: float,
                volts: float = RAIL_VOLTS) -> float:
    """Fall of the 12 V output if its capacitance alone supplied a constant
    surplus power for ``d_ms``: from ``C V dV/dt = -P``,
    ``V0 - sqrt(V0^2 - 2 P d / C)``. For a small fall this is ``P d / (C V)``.
    A bound, not a prediction: the supply's control loop answers within the
    spike, and nothing published says how fast."""
    c = capacitance_uf * 1e-6
    left = volts * volts - 2.0 * surplus_w * (d_ms / 1000.0) / c
    return volts if left <= 0.0 else volts - math.sqrt(left)


# --- the table -------------------------------------------------------------------


def fitting_builds() -> list[tuple[str, str, str]]:
    """The rows of the fit matrix whose peak sum is within the rating."""
    return [b for b in MATRIX_BUILDS if fit(*b).fits]


def _r(value: float | None, places: int = 2) -> float | None:
    return None if value is None else round(value, places)


def _column(psu_id: str, cpu_id: str, gpu_id: str, d_ms: float,
            k: float, tau_ms: float) -> SpikeColumn:
    rating, cpu, gpu = PSUS[psu_id].rating_w, CPUS[cpu_id].turbo_w, GPUS[gpu_id].board_w
    base = base_watts(cpu, gpu)
    protection = trip_multiple(rating, base, gpu, d_ms, k, tau_ms)
    column = envelope_column(rating)
    envelope = envelope_multiple(rating, cpu, gpu, d_ms, column)
    allowance = card_allowance(gpu, d_ms)
    other = None
    if column == "large":
        other = envelope_multiple(rating, cpu, gpu, d_ms, "small")
    return SpikeColumn(
        duration_ms=d_ms,
        protection_multiple=_r(protection),
        envelope_percent=envelope_percent(d_ms, column),
        envelope_multiple=round(envelope, 2),
        envelope_other_percent=envelope_percent(d_ms, "small") if other is not None else None,
        envelope_other_multiple=_r(other),
        card_allowance=round(allowance, 2),
        binding="protection" if protection is not None and protection <= envelope else "envelope",
        allowance_trips_protection=protection is not None and allowance > protection,
        allowance_outside_envelope=allowance > envelope,
    )


def _ms(value: float) -> str:
    return f"{value:g} ms"


def _finding(name: str, rating: int, steady: float, columns: list[SpikeColumn]) -> str:
    """One sentence per build: does a card using its whole CEM allowance trip
    the modelled protection, and at which of the four lengths."""
    hit = [c for c in columns if c.allowance_trips_protection]
    if not hit:
        return L(
            novice=(
                f"On the {rating} W supply this build has room to spare. The rules for "
                "graphics cards allow a card to draw several times its normal power for "
                f"an instant. Even a card that used all of that allowance would not shut "
                f"this supply down, at any of the four lengths, as long as the protection "
                f"is set the way this page guesses. Held for a long time, the card could "
                f"draw {steady:.2f} times its normal power."
            ),
            plain=(
                f"On the {rating} W supply, a card that used its whole PCI Express "
                "allowance would not trip the modelled protection at any of the four "
                f"spike lengths. A long surge may reach {steady:.2f} times the card's "
                "board power."
            ),
            standard=(
                f"{rating} W with the {name}: the card's whole CEM allowance stays under the trip curve "
                f"at all four lengths. Steady limit {steady:.2f} times board power."
            ),
            technical=(
                f"{rating} W: CEM 5.1 R(T) < h*(d) at 0.1, 1, 10 and 100 ms; "
                f"h*(inf) = {steady:.2f}."
            ),
            expert=f"{rating} W: R(T) < h* throughout; h*(inf) {steady:.2f}.",
        )
    lengths = " and ".join(_ms(c.duration_ms) for c in hit)
    worst = min(hit, key=lambda c: c.protection_multiple / c.card_allowance)
    return L(
        novice=(
            f"On the {rating} W supply this build fits on average and still has a weak "
            "spot. The rules for graphics cards allow a card to draw several times its "
            f"normal power for an instant. For a spike lasting {_ms(worst.duration_ms)} "
            f"those rules allow {worst.card_allowance:.2f} times, and the supply's "
            f"protection, set the way this page guesses, would shut the PC down at "
            f"{worst.protection_multiple:.2f} times. That happens at {lengths}. Nothing "
            "says the card in this build spikes that high; the rules only say it may."
        ),
        plain=(
            f"On the {rating} W supply, a card that used its whole PCI Express "
            f"allowance would trip the modelled protection at {lengths}. At "
            f"{_ms(worst.duration_ms)} the allowance is {worst.card_allowance:.2f} times "
            f"board power and the trip curve is at {worst.protection_multiple:.2f}. That "
            "is the allowance, not a measurement of this card."
        ),
        standard=(
            f"{rating} W with the {name}: the card's CEM allowance crosses the trip curve at {lengths} "
            f"({worst.card_allowance:.2f} allowed against {worst.protection_multiple:.2f} "
            f"at {_ms(worst.duration_ms)}). An allowance, not a measured spike."
        ),
        technical=(
            f"{rating} W: CEM 5.1 R(T) > h*(d) at {lengths}; at {_ms(worst.duration_ms)} "
            f"R = {worst.card_allowance:.2f}, h* = {worst.protection_multiple:.2f}; "
            f"h*(inf) = {steady:.2f}."
        ),
        expert=(
            f"{rating} W: R > h* at {lengths} ({worst.card_allowance:.2f} vs "
            f"{worst.protection_multiple:.2f}); h*(inf) {steady:.2f}."
        ),
    )


def _trains(rating: int, cpu: int, gpu: int, k: float, tau_ms: float) -> list[TrainPeak]:
    out = []
    base = base_watts(cpu, gpu)
    for multiple in (2.0, 3.0):
        for spike_ms, duty in ((0.1, 10.0), (0.1, 5.0)):
            period = spike_ms / (duty / 100.0)
            low = train_low_multiple(multiple, spike_ms, period)
            settled = train_peak(cpu + REST_ALLOWANCE_W + low * gpu,
                                 cpu + REST_ALLOWANCE_W + multiple * gpu,
                                 spike_ms, period, tau_ms)
            first = filtered_peak(base, gpu, multiple, spike_ms, tau_ms)
            out.append(TrainPeak(
                multiple=multiple, spike_ms=spike_ms, period_ms=round(period, 6),
                low_multiple=round(low, 4),
                first_peak_watts=round(first, 1),
                settled_peak_watts=round(settled, 1),
                settled_percent_of_rating=round(100.0 * settled / rating, 1),
                trips=max(first, settled) > k * rating,
            ))
    return out


def spike_build(psu_id: str, cpu_id: str, gpu_id: str,
                k: float = OPP_THRESHOLD, tau_ms: float = OPP_TAU_MS) -> SpikeBuild:
    p, c, g = PSUS[psu_id], CPUS[cpu_id], GPUS[gpu_id]
    base = base_watts(c.turbo_w, g.board_w)
    steady = steady_multiple(p.rating_w, base, g.board_w, k)
    columns = [_column(psu_id, cpu_id, gpu_id, d, k, tau_ms) for d in COLUMNS_MS]
    passing = minimum_threshold(tau_ms, envelope_column(p.rating_w))
    passing_multiples = [
        trip_multiple(p.rating_w, base, g.board_w, d, passing, tau_ms) for d in COLUMNS_MS
    ]
    return SpikeBuild(
        psu_id=p.id, psu_name=p.name, psu_rating_watts=p.rating_w,
        cpu_id=c.id, cpu_name=c.name, cpu_peak_watts=c.turbo_w,
        gpu_id=g.id, gpu_name=g.name, gpu_peak_watts=g.board_w,
        rest_watts=REST_ALLOWANCE_W,
        base_watts=int(base),
        load_percent=round(100.0 * base / p.rating_w, 1),
        margin_watts=round(k * p.rating_w - base, 1),
        steady_multiple=round(steady, 2),
        envelope_column=envelope_column(p.rating_w),
        card_column=card_column(g.board_w),
        fitted=(psu_id, cpu_id, gpu_id) == (FITTED_PSU, FITTED_CPU, FITTED_GPU),
        columns=columns,
        curve=[
            SpikeCurvePoint(
                duration_ms=round(d, 4),
                protection_multiple=_r(trip_multiple(p.rating_w, base, g.board_w, d, k, tau_ms), 3),
                envelope_multiple=round(envelope_multiple(p.rating_w, c.turbo_w, g.board_w, d), 3),
                card_allowance=round(card_allowance(g.board_w, d), 3),
            )
            for d in CURVE_MS
        ],
        critical=[
            CriticalDuration(
                multiple=h,
                duration_ms=_r(critical_duration(p.rating_w, base, g.board_w, h, k, tau_ms)),
            )
            for h in (2.0, 3.0)
        ],
        trains=_trains(p.rating_w, c.turbo_w, g.board_w, k, tau_ms),
        passing_threshold=round(passing, 3),
        passing_multiples=[_r(m) for m in passing_multiples],
        passing_allowance_trips=any(
            m is not None and card_allowance(g.board_w, d) > m
            for d, m in zip(COLUMNS_MS, passing_multiples)
        ),
        finding=_finding(g.name, p.rating_w, steady, columns),
    )


def sweep() -> list[SweepRow]:
    rows = []
    for k in SWEEP_THRESHOLDS:
        for tau in SWEEP_TAUS_MS:
            rows.append(SweepRow(
                threshold=k, tau_ms=tau,
                is_default=(k, tau) == (OPP_THRESHOLD, OPP_TAU_MS),
                passes_small_test=passes_test(k, tau, "small"),
                passes_large_test=passes_test(k, tau, "large"),
                cells=[
                    SweepCell(
                        psu_id=b[0], cpu_id=b[1], gpu_id=b[2],
                        multiples=[
                            _r(trip_multiple(
                                PSUS[b[0]].rating_w,
                                base_watts(CPUS[b[1]].turbo_w, GPUS[b[2]].board_w),
                                GPUS[b[2]].board_w, d, k, tau))
                            for d in COLUMNS_MS
                        ],
                    )
                    for b in fitting_builds()
                ],
            ))
    return rows


def excursion_test_peaks(k: float = OPP_THRESHOLD, tau_ms: float = OPP_TAU_MS) -> list[ExcursionTestPeak]:
    out = []
    for d, small, large, duty in ENVELOPE:
        s, g = test_peak(small, d, duty, tau_ms), test_peak(large, d, duty, tau_ms)
        out.append(ExcursionTestPeak(
            duration_ms=d, duty_percent=duty,
            small_peak=round(s, 3), large_peak=round(g, 3),
            # A hair under the level itself is the level: the 100 ms row
            # settles at its own percentage.
            small_trips=s > k + 1e-9, large_trips=g > k + 1e-9,
        ))
    return out


def surge() -> SurgeExample:
    p, c, g = PSUS[FITTED_PSU], CPUS[FITTED_CPU], GPUS[FITTED_GPU]
    base = base_watts(c.turbo_w, g.board_w)
    spike = c.turbo_w + REST_ALLOWANCE_W + SURGE_MULTIPLE * g.board_w
    seen = filtered_peak(base, g.board_w, SURGE_MULTIPLE, SURGE_MS)
    limit = OPP_THRESHOLD * p.rating_w
    n = lambda v: f"{v:,.0f}"
    return SurgeExample(
        psu_rating_watts=p.rating_w, multiple=SURGE_MULTIPLE, duration_ms=SURGE_MS,
        base_watts=int(base), spike_watts=round(spike, 1),
        filtered_peak_watts=round(seen, 1), threshold_watts=round(limit, 1),
        trips=seen > limit,
        text=L(
            novice=(
                f"Take the build the trace plays, on the {n(p.rating_w)} W supply. "
                f"Suppose its graphics card draws {SURGE_MULTIPLE} times its normal power "
                f"for {SURGE_MS:g} thousandths of a second. The whole PC then draws "
                f"{n(spike)} W in place of {n(base)} W. The protection, as this page "
                f"guesses it, acts at {n(limit)} W, so the PC keeps running with a wide "
                "margin."
            ),
            plain=(
                f"The fitted build on the {n(p.rating_w)} W supply, with the card held at "
                f"{SURGE_MULTIPLE} times board power for {SURGE_MS:g} ms: the load goes "
                f"from {n(base)} W to {n(spike)} W, the protection sees {n(seen)} W, and "
                f"the modelled trip point is {n(limit)} W. It holds."
            ),
            standard=(
                f"Fitted build, card at {SURGE_MULTIPLE}x for {SURGE_MS:g} ms: "
                f"{n(base)} W rises to {n(spike)} W, the filter reads {n(seen)} W, the "
                f"trip point is {n(limit)} W. No trip."
            ),
            technical=(
                f"Fitted build, h = {SURGE_MULTIPLE}, d = {SURGE_MS:g} ms: y(d) = "
                f"{n(seen)} W against kR = {n(limit)} W (B = {n(base)} W)."
            ),
            expert=f"h {SURGE_MULTIPLE}, d {SURGE_MS:g} ms: y {n(seen)} W < kR {n(limit)} W.",
        ),
    )


_TITLE = "Spikes and the trip curve"

_INTRO = L(
    novice=(
        "The sums above use one number for the graphics card. A real card does not "
        "draw a steady amount: for instants it draws well over its rating. A power "
        "supply protects itself by shutting the PC down when it has seen too much for "
        "too long. So a build can fit on paper and still shut down under load. This "
        "table shows, for each build that fits, how far above its rating the card may "
        "go for a ten-thousandth, a thousandth, a hundredth and a tenth of a second. "
        "How this tower's supplies are set is not published, so the protection here is "
        "a guess and is labelled as one."
    ),
    plain=(
        "The fit test uses each card's board power, but a card's draw moves in short "
        "spikes above it. A supply shuts down when its over-power protection has seen "
        "too much for too long. For each build that fits, this table gives the largest "
        "multiple of board power the card may reach for four spike lengths before a "
        "modelled protection trips. The protection's trip point and response time are "
        "estimates: Dell does not publish them."
    ),
    standard=(
        "The margin has a time axis. For each fitting build: the largest card "
        "multiple one spike may reach before a modelled over-power protection trips, "
        "beside Intel's ATX excursion table and the PCI Express card allowance. The "
        "protection (trip point and filter) is an estimate."
    ),
    technical=(
        "Trip curve h*(d) per fitting build for a first-order OPP filter (k, tau "
        "estimated), against Intel ATX 3 rev. 2.1a Table 3-3 and CEM 5.1 R(T)."
    ),
    expert="h*(d) for a first-order OPP (k, tau estimated) vs ATX Table 3-3 and CEM 5.1 R(T).",
)

_NOTES = L(
    novice=(
        "What is a guess and what is not. The supply sizes, the processors' and "
        "cards' power figures are the ones the rest of this page uses. The two tables "
        "the result is compared with are Intel's, read from Intel's design guide for "
        "PC power supplies. The setting of the protection is a guess, and so is the "
        "idea that it reacts like a simple smoothing filter. Dell does not say "
        "whether these supplies are built to Intel's guide, and this page does not "
        "say so either. No measurement of any card's spikes is used."
    ),
    plain=(
        "Sourced: the supply ratings, processor limits and card board powers used "
        "above, Intel's excursion table for supplies and the PCI Express allowance "
        "for cards as Intel's guide reproduces it. Estimated: the protection's trip "
        "point and time constant, the first-order filter, and the 12 V capacitance "
        "apart from the load Intel tests with. Dell does not state whether these "
        "supplies follow Intel's guide. No card's spikes were measured."
    ),
    standard=(
        "Sourced: ratings, turbo limits, board powers; Intel ATX 3 guide rev. 2.1a "
        "Tables 3-1, 3-3, 4-2 and 4-7. Estimated: trip point, time constant, the "
        "first-order filter, the capacitance other than Intel's test load. Dell does "
        "not state ATX 3 conformance for these supplies. No card spike is measured."
    ),
    technical=(
        "Sourced: R, PL2, board power; ATX 3 rev. 2.1a Tables 3-1/3-3/4-2/4-7. "
        "Estimated: k, tau, filter order, C. ATX conformance of the Dell units "
        "unstated. No measured excursions."
    ),
    expert="Sourced: R, PL2, TGP, ATX 3 r2.1a tables. Estimated: k, tau, filter order, C.",
)


def _estimates() -> list[SpikeEstimate]:
    return [
        SpikeEstimate(name="protection trip point", value=OPP_THRESHOLD, unit="x rating",
                      estimated=True, source="estimate: Dell publishes no over-power setting for these supplies"),
        SpikeEstimate(name="protection time constant", value=OPP_TAU_MS, unit="ms",
                      estimated=True, source="estimate: a first-order filter is itself a simplification"),
        SpikeEstimate(name="rest of the system", value=REST_ALLOWANCE_W, unit="W",
                      estimated=True, source="estimate: the allowance the fit test uses"),
        SpikeEstimate(name="12 V output capacitance", value=DROOP_CAPACITANCES_UF[0], unit="uF",
                      estimated=True, source="estimate: no figure is published for these supplies"),
        SpikeEstimate(name="12 V output capacitance, upper", value=DROOP_CAPACITANCES_UF[2], unit="uF",
                      estimated=True, source="estimate: no figure is published for these supplies"),
        SpikeEstimate(name="12 V capacitive test load", value=TEST_CAPACITANCE_UF, unit="uF",
                      estimated=False, source="Intel ATX 3 guide rev. 2.1a, Table 4-7 (a test load, not a supply's own capacitance)"),
        SpikeEstimate(name="12 V lower limit", value=RAIL_MIN_VOLTS, unit="V",
                      estimated=False, source="Intel ATX 3 guide rev. 2.1a, Table 4-2 (+5% / -7%)"),
        SpikeEstimate(name="card excursion allowance", value=3.0, unit="x sustained, up to 100 us",
                      estimated=False, source="PCI Express CEM 5.1 as reproduced in Intel ATX 3 guide rev. 2.1a, Table 3-1; an allowance, not a measurement of these cards"),
    ]


def spikes_response() -> SpikesResponse:
    limit = RAIL_VOLTS - RAIL_MIN_VOLTS
    return SpikesResponse(
        title=_TITLE,
        intro=_INTRO,
        threshold=OPP_THRESHOLD,
        tau_ms=OPP_TAU_MS,
        durations_ms=list(COLUMNS_MS),
        builds=[spike_build(*b) for b in fitting_builds()],
        envelope=[
            EnvelopeRow(duration_ms=d, small_percent=s, large_percent=g, duty_percent=duty)
            for d, s, g, duty in ENVELOPE
        ],
        envelope_source=INTEL_PSU_EXCURSION_URL,
        card_source=INTEL_CARD_EXCURSION_URL,
        sweep=sweep(),
        test_peaks=excursion_test_peaks(),
        minimum_thresholds=[
            MinimumThreshold(tau_ms=tau,
                             small=round(minimum_threshold(tau, "small"), 3),
                             large=round(minimum_threshold(tau, "large"), 3))
            for tau in SWEEP_TAUS_MS
        ],
        surge=surge(),
        droop_surplus_watts=DROOP_SURPLUS_W,
        droop_duration_ms=DROOP_MS,
        droop_limit_volts=round(limit, 2),
        droop=[
            DroopRow(
                capacitance_microfarads=c,
                volts=round(droop_bound(DROOP_SURPLUS_W, DROOP_MS, c), 2),
                within_regulation=droop_bound(DROOP_SURPLUS_W, DROOP_MS, c) <= limit,
                estimated=c != TEST_CAPACITANCE_UF,
            )
            for c in DROOP_CAPACITANCES_UF
        ],
        estimates=_estimates(),
        notes=_NOTES,
    )


SPIKES_RESPONSE = spikes_response()
