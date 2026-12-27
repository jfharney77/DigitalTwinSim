"""Energy storage on the DC bus: a training job's power swing, and how much
capacitor, supercapacitor and battery keeps it off the grid (DCI-043).

Pure functions, no IO, no clock, no randomness. The derivations, the limiting
cases and what the model leaves out are in ``NvidiaKyber800VDC/MODEL_SWING.md``;
the short form is here.

The load is periodic and piecewise constant (a rectangular wave is the two
segment case). The grid follows the load through a first-order low-pass
filter of time constant tau::

    tau * dy/dt = p(t) - y

Storage supplies the difference ``p - y``, so its energy obeys
``dE/dt = y - p = -tau * dy/dt`` and therefore

    E(t) = const - tau * y(t)            (exact, any waveform)
    swing of E = tau * (peak-to-peak of y)

Three layers are three such filters run on the same load, with time constants
``tau_1 < tau_2 < tau_g``. The capacitor supplies ``p - y_1``, the
supercapacitor ``y_1 - y_2``, the battery ``y_2 - y_g`` and the grid ``y_g``.
Each layer's energy is again a combination of the filter outputs::

    E_cap      = const - tau_1 * y_1
    E_supercap = const - (tau_2 * y_2 - tau_1 * y_1)
    E_battery  = const - (tau_g * y_g - tau_2 * y_2)

On a constant segment every filter output is ``p + c * exp(-t / tau)``, so
the periodic steady state is the fixed point of a linear map, and every
extreme of the quantities above is either at a segment boundary or at the
one interior point where two exponentials cross. Nothing here is integrated
numerically: ``steady_state`` is exact to rounding. ``simulate`` is a
separate forward-Euler integration kept only so the tests can check the
exact results against something that shares none of their algebra.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Segment:
    """A stretch of constant load."""

    seconds: float
    watts: float


@dataclass(frozen=True)
class SquareLoad:
    """A rectangular wave: ``p_hi_w`` for ``duty`` of each period, then
    ``p_lo_w``."""

    p_hi_w: float
    p_lo_w: float
    period_s: float
    duty: float

    @property
    def delta_w(self) -> float:
        return self.p_hi_w - self.p_lo_w

    @property
    def mean_w(self) -> float:
        return self.p_lo_w + self.duty * self.delta_w

    def segments(self) -> tuple[Segment, ...]:
        return (
            Segment(self.duty * self.period_s, self.p_hi_w),
            Segment((1.0 - self.duty) * self.period_s, self.p_lo_w),
        )


def period_of(segments) -> float:
    return math.fsum(s.seconds for s in segments)


def mean_watts(segments) -> float:
    return math.fsum(s.seconds * s.watts for s in segments) / period_of(segments)


# --- the rectangular wave's closed forms --------------------------------------


def harmonics(load: SquareLoad, n_max: int) -> list[tuple[float, float]]:
    """(frequency in Hz, amplitude in W) of harmonics 1..n_max:
    A_n = 2 * dP / (n * pi) * |sin(n * pi * D)|."""
    return [
        (n / load.period_s,
         2.0 * load.delta_w / (n * math.pi) * abs(math.sin(n * math.pi * load.duty)))
        for n in range(1, n_max + 1)
    ]


def harmonics_of(segments, n_max: int) -> list[tuple[float, float]]:
    """The same for any piecewise-constant period, from the Fourier
    integral done segment by segment: amplitude = 2 * |c_n| with
    c_n = (1/T) * sum_k p_k * (e^(-i w t_k) - e^(-i w t_k+1)) / (i w)."""
    segments = tuple(segments)
    period = period_of(segments)
    out = []
    for n in range(1, n_max + 1):
        w = 2.0 * math.pi * n / period
        re = im = 0.0
        t = 0.0
        for seg in segments:
            t2 = t + seg.seconds
            # integral of e^(-i w t) dt over [t, t2] = (sin(w t2) - sin(w t))/w
            #                                        + i (cos(w t2) - cos(w t))/w
            re += seg.watts * (math.sin(w * t2) - math.sin(w * t)) / w
            im += seg.watts * (math.cos(w * t2) - math.cos(w * t)) / w
            t = t2
        out.append((n / period, 2.0 * math.hypot(re, im) / period))
    return out


def full_swing_j(load: SquareLoad) -> float:
    """Storage energy swing if the grid supplies exactly the mean:
    dP * D * (1 - D) * T."""
    return load.delta_w * load.duty * (1.0 - load.duty) * load.period_s


def grid_pp_w(load: SquareLoad, tau_s: float) -> float:
    """Steady-state peak-to-peak of the filtered wave:
    dP * (1 - a)(1 - b) / (1 - a*b), a = exp(-D*T/tau), b = exp(-(1-D)*T/tau).
    Written with expm1 so a tau far longer than the period keeps its
    digits."""
    if tau_s <= 0.0:
        return load.delta_w
    x = load.duty * load.period_s / tau_s
    z = (1.0 - load.duty) * load.period_s / tau_s
    if x == 0.0 or z == 0.0:
        return 0.0
    return load.delta_w * math.expm1(-x) * math.expm1(-z) / -math.expm1(-(x + z))


def storage_swing_j(load: SquareLoad, tau_s: float) -> float:
    """One storage behind one filter: tau times the grid's peak-to-peak."""
    return tau_s * grid_pp_w(load, tau_s)


def tau_for_grid_pp(load: SquareLoad, target_pp_w: float) -> float:
    """The time constant that leaves the grid ``target_pp_w`` of ripple.
    The ripple falls monotonically with tau, so bisection (on log tau)
    finds it. Raises if the target is not below the load's own swing."""
    if not 0.0 < target_pp_w < load.delta_w:
        raise ValueError("the target ripple must lie between 0 and the load's swing")
    lo, hi = load.period_s * 1e-6, load.period_s * 1e6
    for _ in range(200):
        mid = math.sqrt(lo * hi)
        if grid_pp_w(load, mid) > target_pp_w:
            lo = mid
        else:
            hi = mid
    return math.sqrt(lo * hi)


# --- the exact periodic steady state, any piecewise-constant load -------------


def filter_start(segments, tau_s: float) -> float:
    """The filter's output at the start of the period, in periodic steady
    state. One period maps y to A*y + B; the steady state is B / (1 - A)."""
    a_total, b_total = 1.0, 0.0
    for seg in segments:
        e = math.exp(-seg.seconds / tau_s)
        # y_end = p + (y_start - p) * e
        a_total, b_total = a_total * e, b_total * e + seg.watts * -math.expm1(-seg.seconds / tau_s)
    return b_total / -math.expm1(-period_of(segments) / tau_s)


@dataclass(frozen=True)
class _Piece:
    """One segment of one filter: y(t) = p + c * exp(-t / tau), 0 <= t <= d."""

    p: float
    c: float
    tau: float
    d: float

    def at(self, t: float) -> float:
        return self.p + self.c * math.exp(-t / self.tau)


def _pieces(segments, tau_s: float) -> list[_Piece]:
    y = filter_start(segments, tau_s)
    out = []
    for seg in segments:
        piece = _Piece(seg.watts, y - seg.watts, tau_s, seg.seconds)
        out.append(piece)
        y = piece.at(seg.seconds)
    return out


def _crossing(ka: float, tau_a: float, kb: float, tau_b: float, d: float) -> float | None:
    """The t in (0, d) where ka*exp(-t/tau_a) == kb*exp(-t/tau_b), if any."""
    if tau_a == tau_b or ka == 0.0 or kb == 0.0 or (ka > 0) != (kb > 0):
        return None
    t = math.log(ka / kb) / (1.0 / tau_a - 1.0 / tau_b)
    return t if 0.0 < t < d else None


@dataclass(frozen=True)
class LayerResult:
    """One storage layer in periodic steady state."""

    kind: str
    tau_s: float
    # Largest minus smallest stored energy over a period, joules.
    swing_j: float
    # Largest magnitude of the layer's power, watts.
    peak_w: float
    # The layer's energy at each turning point of one period, in time
    # order, measured from its lowest point. Used for cycle counting.
    turning_j: tuple[float, ...]


@dataclass(frozen=True)
class SteadyState:
    period_s: float
    mean_w: float
    load_pp_w: float
    grid_pp_w: float
    grid_min_w: float
    grid_max_w: float
    layers: tuple[LayerResult, ...]
    # All the storage taken together: its swing is tau_g * grid_pp_w.
    total_swing_j: float


LAYER_KINDS = ("capacitor", "supercapacitor", "battery")


def _energy_extremes(inner: list[_Piece] | None, outer: list[_Piece]) -> list[tuple[float, float]]:
    """(time, g) at every candidate extreme of g = tau_o*y_o - tau_i*y_i over
    one period (g = tau_o*y_o for the first layer). The layer's energy is
    const - g. dg/dt = y_i - y_o, or p - y_o for the first layer, which
    never changes sign inside a segment."""
    points: list[tuple[float, float]] = []
    t0 = 0.0
    for k, o in enumerate(outer):
        i = inner[k] if inner is not None else None

        def g(t: float, o=o, i=i) -> float:
            return o.tau * o.at(t) - (i.tau * i.at(t) if i is not None else 0.0)

        points.append((t0, g(0.0)))
        if i is not None:
            t = _crossing(i.c, i.tau, o.c, o.tau, o.d)
            if t is not None:
                points.append((t0 + t, g(t)))
        points.append((t0 + o.d, g(o.d)))
        t0 += o.d
    return points


def _peak_power(inner: list[_Piece] | None, outer: list[_Piece]) -> float:
    """Largest |y_i - y_o| (or |p - y_o| for the first layer)."""
    peak = 0.0
    for k, o in enumerate(outer):
        if inner is None:
            # |p - y_o| = |c| * exp(-t/tau): largest at the segment's start.
            peak = max(peak, abs(o.c))
            continue
        i = inner[k]

        def diff(t: float, o=o, i=i) -> float:
            return i.at(t) - o.at(t)

        peak = max(peak, abs(diff(0.0)), abs(diff(o.d)))
        # d/dt (y_i - y_o) = 0 where c_i/tau_i * e^(-t/tau_i) == c_o/tau_o * e^(-t/tau_o)
        t = _crossing(i.c / i.tau, i.tau, o.c / o.tau, o.tau, o.d)
        if t is not None:
            peak = max(peak, abs(diff(t)))
    return peak


def _turning(values: list[float]) -> tuple[float, ...]:
    """Drop repeats and points that are not reversals; shift so the lowest
    is zero. The sequence is one period of a periodic signal."""
    seq: list[float] = []
    for v in values:
        if not seq or abs(v - seq[-1]) > 1e-9 * max(1.0, abs(v), abs(seq[-1])):
            seq.append(v)
    if len(seq) > 1 and abs(seq[0] - seq[-1]) <= 1e-9 * max(1.0, abs(seq[0])):
        seq.pop()
    if len(seq) < 2:
        return (0.0,)
    n = len(seq)
    keep = [
        seq[j] for j in range(n)
        if (seq[j] - seq[j - 1]) * (seq[(j + 1) % n] - seq[j]) < 0
    ]
    if not keep:
        return (0.0,)
    low = min(keep)
    return tuple(v - low for v in keep)


def steady_state(segments, taus: tuple[float, ...]) -> SteadyState:
    """The exact periodic steady state of the layer cascade.

    ``taus`` are the filters' time constants, strictly increasing; the last
    is the grid's. One tau is a single storage; three are capacitor,
    supercapacitor, battery."""
    segments = tuple(segments)
    if not segments or any(s.seconds <= 0 for s in segments):
        raise ValueError("every segment needs a positive duration")
    if not taus or any(t <= 0 for t in taus) or any(b <= a for a, b in zip(taus, taus[1:])):
        raise ValueError("time constants must be positive and strictly increasing")
    filters = [_pieces(segments, tau) for tau in taus]
    layers = []
    for n, outer in enumerate(filters):
        inner = filters[n - 1] if n else None
        pts = _energy_extremes(inner, outer)
        gs = [g for _, g in pts]
        layers.append(LayerResult(
            kind=LAYER_KINDS[n] if len(taus) == 3 else f"layer-{n + 1}",
            tau_s=taus[n],
            swing_j=max(gs) - min(gs),
            peak_w=_peak_power(inner, outer),
            # Energy is const - g, so reverse the sign before counting.
            turning_j=_turning([-g for g in gs]),
        ))
    grid = filters[-1]
    ends = [grid[0].at(0.0)] + [p.at(p.d) for p in grid]
    watts = [s.watts for s in segments]
    return SteadyState(
        period_s=period_of(segments),
        mean_w=mean_watts(segments),
        load_pp_w=max(watts) - min(watts),
        grid_pp_w=max(ends) - min(ends),
        grid_min_w=min(ends),
        grid_max_w=max(ends),
        layers=tuple(layers),
        total_swing_j=taus[-1] * (max(ends) - min(ends)),
    )


def layer_swings_j(load: SquareLoad, taus: tuple[float, ...]) -> list[float]:
    """Each layer's energy swing for a rectangular wave, exact."""
    return [layer.swing_j for layer in steady_state(load.segments(), taus).layers]


# --- samples for drawing -------------------------------------------------------


@dataclass(frozen=True)
class SwingSample:
    t: float
    load_w: float
    grid_w: float
    # Power each layer supplies (positive) or absorbs (negative), in the
    # order of the time constants.
    layer_w: tuple[float, ...]
    # Energy in each layer above its own lowest point of the period.
    layer_j: tuple[float, ...]


def sample(segments, taus: tuple[float, ...], times) -> list[SwingSample]:
    """The steady state evaluated exactly at the given times (seconds from
    the start of a period; any non-negative value, the wave repeats). A time
    exactly on an edge reads the segment that starts there."""
    segments = tuple(segments)
    ss = steady_state(segments, taus)
    filters = [_pieces(segments, tau) for tau in taus]
    # Each layer's largest g, so that energy above the minimum is g_max - g.
    g_max = []
    for n, outer in enumerate(filters):
        gs = [g for _, g in _energy_extremes(filters[n - 1] if n else None, outer)]
        g_max.append(max(gs))
    starts = [0.0]
    for seg in segments:
        starts.append(starts[-1] + seg.seconds)
    out = []
    for t in times:
        local = t % ss.period_s
        k = max(i for i in range(len(segments)) if starts[i] <= local)
        dt = local - starts[k]
        ys = [f[k].at(dt) for f in filters]
        p = segments[k].watts
        powers, energies = [], []
        for n, y in enumerate(ys):
            prev = ys[n - 1] if n else p
            prev_g = taus[n - 1] * ys[n - 1] if n else 0.0
            powers.append(prev - y)
            energies.append(max(0.0, g_max[n] - (taus[n] * y - prev_g)))
        out.append(SwingSample(t, p, ys[-1], tuple(powers), tuple(energies)))
    return out


def display_times(segments, taus: tuple[float, ...], periods: int = 1, grid: int = 200) -> list[float]:
    """Times worth drawing: an even grid, both sides of every edge, and a
    few points along the fastest layer's decay after each edge."""
    segments = tuple(segments)
    period = period_of(segments)
    eps = 1e-6  # one microsecond before each edge
    times = {round(period * periods * i / (grid * periods), 9) for i in range(grid * periods)}
    for n in range(periods):
        t0 = n * period
        for seg in segments:
            if t0 > 0:
                times.add(t0 - eps)
            times.add(t0)
            for m in (0.5, 1.0, 2.0, 4.0):
                if m * taus[0] < seg.seconds:
                    times.add(t0 + m * taus[0])
            t0 += seg.seconds
    times.add(period * periods - eps)
    return sorted(t for t in times if 0.0 <= t < period * periods)


# --- an independent check: forward Euler ---------------------------------------


@dataclass(frozen=True)
class EulerResult:
    grid_pp_w: float
    layer_swing_j: tuple[float, ...]
    layer_peak_w: tuple[float, ...]
    # Sum over the last period of (layer powers + grid - load) * dt: zero
    # if the layers and the grid account for the load at every step.
    residual_j: float
    # Net energy into each layer over the last period: zero in steady state.
    layer_net_j: tuple[float, ...]
    periods_run: int


def simulate(segments, taus: tuple[float, ...], dt_s: float, max_periods: int = 4000,
             tolerance: float = 1e-9) -> EulerResult:
    """Forward Euler from the mean, brought to its periodic steady state
    (two consecutive periods agree to ``tolerance``, relative, on every
    filter's end-of-period value), then one more period measured. Energies are integrated from the powers, not
    taken from the tau identity, so this checks the identity too."""
    segments = tuple(segments)
    period = period_of(segments)
    steps = []
    for seg in segments:
        n = max(1, round(seg.seconds / dt_s))
        steps.append((n, seg.seconds / n, seg.watts))
    ys = [mean_watts(segments)] * len(taus)
    scale = max(abs(s.watts) for s in segments) or 1.0

    def run_period(measure: bool):
        nonlocal ys
        energy = [0.0] * len(taus)
        e_min, e_max = [0.0] * len(taus), [0.0] * len(taus)
        peak = [0.0] * len(taus)
        g_min, g_max, residual = ys[-1], ys[-1], 0.0
        for n, h, p in steps:
            for _ in range(n):
                powers = [(ys[i - 1] if i else p) - ys[i] for i in range(len(taus))]
                if measure:
                    residual += (math.fsum(powers) + ys[-1] - p) * h
                    for i, w in enumerate(powers):
                        peak[i] = max(peak[i], abs(w))
                        energy[i] -= w * h
                        e_min[i] = min(e_min[i], energy[i])
                        e_max[i] = max(e_max[i], energy[i])
                ys = [y + h * (p - y) / tau for y, tau in zip(ys, taus)]
                g_min, g_max = min(g_min, ys[-1]), max(g_max, ys[-1])
        return g_max - g_min, [b - a for a, b in zip(e_min, e_max)], peak, residual, energy

    # One Euler period maps each filter's value affinely, y -> A*y + B, with
    # the same A wherever it starts. Two periods give A and B, and so the
    # recurrence's own fixed point, without waiting many time constants.
    # This uses only the simulation's numbers, none of the exact algebra.
    y0 = list(ys)
    run_period(False)
    y1 = list(ys)
    run_period(False)
    y2 = list(ys)
    ys = [
        b if a == b else a + (b - a) / (1.0 - (c - b) / (b - a))
        for a, b, c in zip(y0, y1, y2)
    ]
    ran = 2
    # Then confirm it is periodic, stepping on if it is not yet.
    for ran in range(3, max_periods + 1):
        before = list(ys)
        run_period(False)
        if all(abs(a - b) <= tolerance * scale for a, b in zip(before, ys)):
            break
    pp, swings, peaks, residual, net = run_period(True)
    assert period > 0
    return EulerResult(pp, tuple(swings), tuple(peaks), residual, tuple(net), ran)


# --- what each layer must be ----------------------------------------------------


def joules_per_farad(v_min: float, v_max: float) -> float:
    """Usable energy of one farad between two voltages: (Vmax^2 - Vmin^2)/2."""
    if not 0.0 <= v_min < v_max:
        raise ValueError("need 0 <= v_min < v_max")
    return 0.5 * (v_max * v_max - v_min * v_min)


def cap_farads(energy_j: float, v_min: float, v_max: float) -> float:
    """Capacitance whose energy between v_min and v_max is ``energy_j``."""
    return energy_j / joules_per_farad(v_min, v_max)


def cap_volts(energy_above_min_j: float, farads: float, v_min: float) -> float:
    """Voltage of a capacitor holding that much above its v_min energy:
    V = sqrt(Vmin^2 + 2E/C)."""
    return math.sqrt(v_min * v_min + 2.0 * energy_above_min_j / farads)


def usable_fraction(v_min: float, v_max: float) -> float:
    """Share of the energy stored at v_max that is usable down to v_min."""
    return 1.0 - (v_min / v_max) ** 2


def rainflow(turning: tuple[float, ...]) -> list[tuple[float, float]]:
    """Rainflow cycle count of one period of a periodic signal, given its
    turning points in time order: a list of (range, count). The sequence is
    rotated to start at its highest point, which closes every cycle, and
    counted with the three-point rule (ASTM E1049, 5.4.4)."""
    if len(turning) < 2:
        return []
    start = max(range(len(turning)), key=lambda j: turning[j])
    seq = list(turning[start:]) + list(turning[:start]) + [turning[start]]
    cycles: list[tuple[float, float]] = []
    stack: list[float] = []
    for point in seq:
        stack.append(point)
        while len(stack) >= 3:
            x = abs(stack[-1] - stack[-2])
            y = abs(stack[-2] - stack[-3])
            if x < y:
                break
            if len(stack) == 3:
                # The range that includes the starting point: half a cycle.
                cycles.append((y, 0.5))
                stack.pop(0)
            else:
                cycles.append((y, 1.0))
                last = stack.pop()
                stack.pop()
                stack.pop()
                stack.append(last)
    for a, b in zip(stack, stack[1:]):
        cycles.append((abs(b - a), 0.5))
    return [(r, n) for r, n in cycles if r > 0.0]


def cycles_per_year(period_s: float) -> float:
    return 365.0 * 86_400.0 / period_s


def required_depth(n_ref: float, k: float, period_s: float, years: float) -> float:
    """The depth of discharge at which one identical cycle per period lasts
    ``years``, under N(d) = n_ref * d^(-k): d = (n_ref / cycles)^(1/k).
    Capped at 1: a layer cannot be cycled deeper than fully."""
    cycles = cycles_per_year(period_s) * years
    return min(1.0, (n_ref / cycles) ** (1.0 / k))


def rated_for_life_j(cycles: list[tuple[float, float]], period_s: float, n_ref: float,
                     k: float, years: float) -> float:
    """Rated energy at which the counted cycles use up exactly one life in
    ``years`` (Miner's rule with N(d) = n_ref * d^(-k), d = range / rated):

        years * periods_per_year * sum(count * (range / E)^k) / n_ref = 1
        E = (years * periods_per_year * sum(count * range^k) / n_ref)^(1/k)

    Never less than the largest range (depth cannot exceed 1)."""
    if not cycles:
        return 0.0
    total = math.fsum(n * r**k for r, n in cycles)
    rated = (years * cycles_per_year(period_s) * total / n_ref) ** (1.0 / k)
    return max(rated, max(r for r, _ in cycles))
