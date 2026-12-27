"""False alarms from a plain threshold over a fleet (TI-049). Pure and exact.

One stream is one metric on one system, sampled every five minutes. Healthy
samples are Gaussian with unit standard deviation, so every level here is in
standard deviations (sigma), and successive samples are AR(1) with
coefficient rho. The rule flags a sample when it and the ``persist - 1``
samples before it all lie outside the band ``mean +/- k sigma``. An alarm
opens on the first flagged sample of a run.

The flag rate is P(persist consecutive samples outside), and alarms open at
P(persist outside) - P(persist + 1 outside) per sample. Both are integrals of
the AR(1) Gaussian density over the outside region, computed with
Gauss-Legendre quadrature (the closed form at rho = 0). The delay to catch a
level change is the mean first time a Markov chain on (noise, run length)
reaches ``persist``. Nothing is sampled except the one drawn series, which
comes from a fixed seed. ``tools/cloudiq_alarm_check.py`` checks the numbers
by simulation and imports nothing from this app.

This is a textbook detector. Dell does not publish the one Dell AIOps runs.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from operator import mul

from .capacity import Gaussian

INTERVAL_SECONDS = 300
SAMPLES_PER_DAY = 86_400 // INTERVAL_SECONDS  # 288

# Defaults. Every one is an estimate the reader can change.
SYSTEMS = 500
METRICS = 10
SIGMA_K = 3.0
PERSIST = 3
RHO = 0.0
CYCLE = 0.0  # daily swing of the load, in noise sigmas; 0 = no cycle
SHIFT = 2.0
SPIKE = 5.0

PEAK_SLOT = 15 * 12  # the load peaks at 15:00
SPIKE_SLOT = 8 * 12  # the drawn one-sample spike, 08:00
SHIFT_SLOT = 18 * 12  # the drawn lasting shift, from 18:00
SEED = 49

_TAIL = 8.0  # how far past a boundary the density is integrated
_RANGE = 7.0  # the noise range of the delay chain


@lru_cache(maxsize=None)
def legendre_nodes(points: int) -> tuple[tuple[float, float], ...]:
    """(x, weight) pairs for an integral over [-1, 1] (Gauss-Legendre)."""
    out = []
    for i in range(points):
        x = math.cos(math.pi * (i + 0.75) / (points + 0.5))
        for _ in range(100):
            p0, p1 = 1.0, x
            for j in range(2, points + 1):
                p0, p1 = p1, ((2 * j - 1) * x * p1 - (j - 1) * p0) / j
            slope = points * (x * p1 - p0) / (x * x - 1.0)
            dx = p1 / slope
            x -= dx
            if abs(dx) < 1e-15:
                break
        out.append((x, 2.0 / ((1.0 - x * x) * slope * slope)))
    return tuple(out)


def _segment(a: float, b: float, points: int) -> tuple[list[float], list[float]]:
    half, mid = 0.5 * (b - a), 0.5 * (a + b)
    nodes = legendre_nodes(points)
    return [mid + half * x for x, _ in nodes], [half * w for _, w in nodes]


def density(x: float) -> float:
    return math.exp(-0.5 * x * x) / math.sqrt(2.0 * math.pi)


def outside_probability(k: float, mean: float = 0.0) -> float:
    """P(|mean + Z| > k)."""
    r2 = math.sqrt(2.0)
    return 0.5 * math.erfc((k - mean) / r2) + 0.5 * math.erfc((k + mean) / r2)


def _points(rho: float, width: float) -> int:
    """Enough nodes to resolve a transition kernel of width sqrt(1 - rho^2)."""
    return max(20, min(40, int(1.1 * width / math.sqrt(1.0 - rho * rho)) + 8))


def _outside_nodes(k: float, mean: float, rho: float) -> tuple[list[float], list[float]]:
    """Quadrature over the noise values e with |mean + e| > k."""
    n = _points(rho, _TAIL)
    xl, wl = _segment(-k - mean - _TAIL, -k - mean, n)
    xr, wr = _segment(k - mean, k - mean + _TAIL, n)
    return xl + xr, wl + wr


def _kernel(src: list[float], dst: list[float], weights: list[float], rho: float) -> list[tuple[float, ...]]:
    """columns[j][i]: weight of moving from src[i] to dst[j]."""
    s = math.sqrt(1.0 - rho * rho)
    return [
        tuple(density((y - rho * x) / s) / s * w for x in src)
        for y, w in zip(dst, weights)
    ]


@lru_cache(maxsize=1024)
def run_probabilities(k: float, rho: float, longest: int) -> tuple[float, ...]:
    """P(n consecutive healthy samples are all outside +/- k), n = 1..longest."""
    q = outside_probability(k)
    if rho == 0.0:
        return tuple(q**n for n in range(1, longest + 1))
    # By symmetry, fold onto y = |e| >= k.
    y, w = _segment(k, k + _TAIL, _points(rho, _TAIL) + 16)
    s = math.sqrt(1.0 - rho * rho)
    columns = [
        tuple((density((b - rho * a) / s) + density((-b - rho * a) / s)) / s * wb for a in y)
        for b, wb in zip(y, w)
    ]
    v = [2.0 * density(a) * wa for a, wa in zip(y, w)]
    out = [q]
    for _ in range(longest - 1):
        v = [sum(map(mul, v, column)) for column in columns]
        out.append(math.fsum(v))
    return tuple(out)


@dataclass(frozen=True)
class Rates:
    """Per sample, on one healthy stream."""

    flagged: float  # the sample ends a run of at least persist outside
    opened: float  # the sample is the first such in its run


def rates(k: float, persist: int, rho: float) -> Rates:
    p = run_probabilities(k, rho, persist + 1)
    return Rates(p[persist - 1], p[persist - 1] - p[persist])


def daily_load(slot: int, cycle: float) -> float:
    """The load's daily swing at a five-minute slot, in noise sigmas."""
    return cycle * math.cos(2.0 * math.pi * (slot - PEAK_SLOT) / SAMPLES_PER_DAY)


@lru_cache(maxsize=256)
def flat_baseline_flag_rate(k: float, persist: int, rho: float, cycle: float) -> float:
    """Flags per sample, averaged over a day, when the band is flat at the
    daily mean and the load swings by ``cycle`` sigmas. The rate repeats every
    half day (the noise is symmetric), so half a day is averaged, at every
    third slot: the function is smooth and periodic."""
    slots = range(0, SAMPLES_PER_DAY // 2, 3)
    total = []
    for end in slots:
        means = [daily_load(end - persist + 1 + i, cycle) for i in range(persist)]
        if rho == 0.0:
            total.append(math.prod(outside_probability(k, m) for m in means))
            continue
        x, w = _outside_nodes(k, means[0], rho)
        v = [density(a) * wa for a, wa in zip(x, w)]
        for mean in means[1:]:
            y, wy = _outside_nodes(k, mean, rho)
            v = [sum(map(mul, v, column)) for column in _kernel(x, y, wy, rho)]
            x = y
        total.append(math.fsum(v))
    return math.fsum(total) / len(total)


@lru_cache(maxsize=1024)
def samples_to_alarm(shift: float, k: float, persist: int, rho: float) -> float:
    """Mean number of samples, counting the first shifted one, until the rule
    fires after the level moves by ``shift`` sigmas and stays there. No run is
    assumed to be in progress when it moves."""
    r = outside_probability(k, shift)
    if rho == 0.0:
        if r >= 1.0:
            return float(persist)
        return (1.0 - r**persist) / ((1.0 - r) * r**persist)
    # The noise line, cut where x = shift + e crosses the band so that the
    # inside/outside test never falls within a quadrature interval.
    cuts = [-_RANGE]
    cuts += [min(_RANGE, max(-_RANGE, c)) for c in (-k - shift, k - shift)]
    cuts.append(_RANGE)
    s = math.sqrt(1.0 - rho * rho)
    nodes: list[float] = []
    weights: list[float] = []
    is_out: list[bool] = []
    for index, (a, b) in enumerate(zip(cuts, cuts[1:])):
        if b - a <= 0.0:
            continue
        x, w = _segment(a, b, max(8, min(40, int(1.1 * (b - a) / s) + 8)))
        nodes += x
        weights += w
        is_out += [index != 1] * len(x)
    out_i = [i for i, flag in enumerate(is_out) if flag]
    in_i = [i for i, flag in enumerate(is_out) if not flag]
    columns = _kernel(nodes, nodes, weights, rho)
    # Rows sum to one, so no mass leaks off the ends of the range.
    scale = [1.0 / math.fsum(column[i] for column in columns) for i in range(len(nodes))]
    columns = [tuple(map(mul, column, scale)) for column in columns]
    from_in = [tuple(column[i] for i in in_i) for column in columns]
    from_out = [tuple(column[i] for i in out_i) for column in columns]

    start = [density(x) * w for x, w in zip(nodes, weights)]
    norm = math.fsum(start)
    # quiet: mass by inside node with no run; run[n]: mass by outside node
    # with n + 1 samples outside so far.
    quiet = [start[i] / norm for i in in_i]
    run = [[start[i] / norm for i in out_i]]
    fired = 0.0
    if persist == 1:
        fired = math.fsum(run[0])
        run = []
    total = 1.0  # P(T > 0)
    survive = math.fsum(quiet) + math.fsum(math.fsum(v) for v in run)
    hazard = fired
    for step in range(1, 20_000):
        total += survive
        moved = [(from_in, quiet)] + [(from_out, v) for v in run]
        u = [[sum(map(mul, v, column)) for column in cols] for cols, v in moved]
        quiet = [math.fsum(row[i] for row in u) for i in in_i]
        run = [[row[i] for i in out_i] for row in u]
        fired = 0.0
        if len(run) == persist:
            fired = math.fsum(run.pop())
        # run[0] now comes from quiet, run[n] from the old run[n - 1].
        now = math.fsum(quiet) + math.fsum(math.fsum(v) for v in run)
        previous, hazard = hazard, fired / survive
        survive = now
        if step > persist + 4 and hazard > 0.0 and abs(hazard - previous) <= 1e-7 * hazard:
            break
    # A constant hazard from here on: the rest is a geometric tail.
    return total + survive / hazard if hazard > 0.0 else math.inf


def delay_minutes(shift: float, k: float, persist: int, rho: float) -> float:
    """From the first shifted sample to the alarm."""
    return (samples_to_alarm(shift, k, persist, rho) - 1.0) * INTERVAL_SECONDS / 60.0


def one_sample_catch(spike: float, k: float, persist: int) -> float:
    """Chance a spike lasting one sample raises a flag on it or around it, at
    rho = 0: the spiked sample outside, and persist - 1 neighbours on one side
    or the other outside by chance."""
    hit = outside_probability(k, spike)
    if persist == 1:
        return hit
    q = outside_probability(k)
    # Union over where the spike sits in the window; windows overlap, so
    # count runs: a on the left, b on the right, a + b >= persist - 1.
    need = persist - 1
    miss = 0.0  # P(a + b < need), a and b geometric
    for total in range(need):
        miss += (total + 1) * q**total * (1.0 - q) ** 2
    return hit * max(0.0, 1.0 - miss)


@dataclass(frozen=True)
class Sample:
    slot: int
    load: float  # the daily swing, sigmas
    value: float


def drawn_series(rho: float, cycle: float, shift: float, spike: float) -> tuple[Sample, ...]:
    """One day of one stream: seeded noise, the daily load, a one-sample spike
    at 08:00 and a lasting shift from 18:00."""
    rng = Gaussian(SEED)
    s = math.sqrt(1.0 - rho * rho)
    noise = rng.draw(0.0, 1.0)
    out = []
    for slot in range(SAMPLES_PER_DAY):
        if slot:
            noise = rho * noise + s * rng.draw(0.0, 1.0)
        load = daily_load(slot, cycle)
        value = load + noise
        if slot == SPIKE_SLOT:
            value += spike
        if slot >= SHIFT_SLOT:
            value += shift
        out.append(Sample(slot, load, value))
    return tuple(out)


def marks(values: list[float], k: float, persist: int) -> tuple[list[int], list[int]]:
    """(slots outside the band, slots the rule flags) for values measured from
    their baseline."""
    outside, flagged, run = [], [], 0
    for slot, value in enumerate(values):
        run = run + 1 if abs(value) > k else 0
        if run:
            outside.append(slot)
        if run >= persist:
            flagged.append(slot)
    return outside, flagged
