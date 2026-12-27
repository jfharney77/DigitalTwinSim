"""A hard drive's positioning time, and chunk reads across a RAID 6 set (DCI-278).

Two models in one pure module (no I/O, no clock, no ``random``: the generator
below is SplitMix64, so every result is a function of its arguments).

**One drive.** A seek over a stroke fraction ``d`` costs
``t_min + (t_full - t_min) * sqrt(d)`` (a constant-acceleration arm). Bytes are
laid out by area, so logical position ``f`` (0 at the outer edge) sits at
radius ``sqrt(1 - f (1 - rho^2))`` and transfers at ``r_out * radius``. The
platter's angle is a function of the clock alone, so it keeps turning while a
drive is idle. With several requests outstanding the drive serves the one it
can reach soonest (seek, then wait for the sector): shortest positioning time
first.

**A stripe set.** Strips of ``strip_bytes`` are laid left-symmetric across
``drives`` drives with P and Q rotating one drive a row. A chunk forks into one
part per drive it touches; each part is one positioning and one contiguous
read from the first byte that drive owes to the last; the chunk is done when
its slowest part is. ``readers`` chunks are kept outstanding.

Everything here except the spindle speed and the outer transfer rate is an
estimate; ``DriveSpec.source`` and ``DriveSpec.estimates`` say which. The
derivations, the datasheet comparison and the deviations from the catalog
spec are in ``PhysicsME5/spec_hdd_positioning.md``; an independent second
implementation is ``tools/hdd_stripe_tables.py``.
"""

from __future__ import annotations

import heapq
import math
from dataclasses import dataclass
from functools import lru_cache

__all__ = [
    "KIB", "MIB", "MB", "DriveSpec", "StripeSet", "Part", "Rng",
    "EXOS_X20_CLASS", "SPEC_SCRATCH",
    "revolution_ms", "radius", "stroke", "rate_mbs", "seek_ms",
    "mean_seek_uniform_stroke_ms", "mean_seek_ms", "streaming_mbs",
    "service_ms_qd1", "iops_qd1", "random_iops", "fit_power_law",
    "stripe_streaming_mbs", "chunk_parts", "chunk_shape",
    "chunk_read_mbs", "chunk_read_stats", "max_positioning_ms",
    "chunk_read_estimate",
]

KIB = 1024
MIB = 1024 * 1024
MB = 1_000_000          # datasheets rate drives in decimal megabytes a second


@dataclass(frozen=True)
class DriveSpec:
    rpm: int                # spindle speed
    t_min_ms: float         # track-to-track seek
    t_full_ms: float        # full-stroke seek
    rho: float              # inner / outer data radius
    r_out_mbs: float        # outer-zone sustained rate, MB/s
    capacity_bytes: int
    source: str             # where the sourced fields were read
    estimates: tuple[str, ...]   # the fields no datasheet settled


# Seagate's Exos X20 datasheet gives the speed and the outer rate. It prints
# no seek time and no inner rate, so those three stay estimates.
EXOS_X20_CLASS = DriveSpec(
    rpm=7200, t_min_ms=0.5, t_full_ms=16.0, rho=0.45, r_out_mbs=285.0,
    capacity_bytes=20 * 10**12,
    source="Seagate Exos X20 datasheet DS2080-2111US: 7200RPM, Max. "
           "Sustained Transfer Rate OD 285 MB/s",
    estimates=("t_min_ms", "t_full_ms", "rho"),
)

# The catalog spec's scratch drive: the same estimates with a 270 MB/s outer
# rate. Kept so the spec's table can be compared like for like.
SPEC_SCRATCH = DriveSpec(
    rpm=7200, t_min_ms=0.5, t_full_ms=16.0, rho=0.45, r_out_mbs=270.0,
    capacity_bytes=20 * 10**12,
    source="DCI-278's scratch constants (an estimate throughout but the rpm)",
    estimates=("t_min_ms", "t_full_ms", "rho", "r_out_mbs"),
)


@dataclass(frozen=True)
class StripeSet:
    drive: DriveSpec
    drives: int
    parity: int             # 2: RAID 6 is the only layout modelled
    strip_bytes: int
    failed_drives: int = 0  # 0, 1 or 2; the failed drives are 0 and 1


@dataclass(frozen=True)
class Part:
    """What one drive reads for one chunk: a start and a contiguous span."""
    drive: int
    offset: int             # byte offset on the drive
    span: int               # bytes from the first owed byte to the last


class Rng:
    """SplitMix64. Deterministic, seedable, and not Python's ``random``."""

    __slots__ = ("state",)
    _MASK = (1 << 64) - 1

    def __init__(self, seed: int) -> None:
        self.state = (seed * 0x9E3779B97F4A7C15 + 0x1234567) & self._MASK

    def next(self) -> float:
        """Uniform in [0, 1)."""
        self.state = (self.state + 0x9E3779B97F4A7C15) & self._MASK
        z = self.state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & self._MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & self._MASK
        z ^= z >> 31
        return (z >> 11) / 9007199254740992.0


# --- One drive: geometry and closed forms -----------------------------------

def revolution_ms(d: DriveSpec) -> float:
    return 60000.0 / d.rpm


def radius(d: DriveSpec, f: float) -> float:
    """Radius (outer = 1) of logical position ``f``: area grows with bytes."""
    return math.sqrt(1.0 - f * (1.0 - d.rho * d.rho))


def stroke(d: DriveSpec, f: float) -> float:
    """Arm position in [0, 1] (0 at the outer edge) of logical position ``f``."""
    return (1.0 - radius(d, f)) / (1.0 - d.rho)


def rate_mbs(d: DriveSpec, f: float) -> float:
    return d.r_out_mbs * radius(d, f)


def seek_ms(d: DriveSpec, dist: float) -> float:
    if dist <= 0.0:
        return 0.0
    return d.t_min_ms + (d.t_full_ms - d.t_min_ms) * math.sqrt(dist)


def mean_seek_uniform_stroke_ms(d: DriveSpec) -> float:
    """Mean seek between two arm positions uniform over the stroke.

    ``|U1 - U2|`` has density ``2 (1 - x)``, so ``E[sqrt] = 8/15``. This is
    the catalog spec's figure; it is not what random *data* sees, because
    more bytes sit on the outer tracks (``mean_seek_ms``).
    """
    return d.t_min_ms + (d.t_full_ms - d.t_min_ms) * 8.0 / 15.0


def _mean_sqrt_distance(d: DriveSpec) -> float:
    """``E[sqrt|x1 - x2|]`` for two positions uniform over the *bytes*.

    The arm position of a uniform byte has density ``g(x) = a - b x`` with
    ``a = 2 / (1 + rho)`` and ``b = 2 (1 - rho) / (1 + rho)``. Then
    ``E = 2 int_0^1 g(y) int_0^y g(x) sqrt(y - x) dx dy``; the inner integral
    is ``(a - b y)(2/3) y^(3/2) + (2 b / 5) y^(5/2)``, and the outer one is a
    sum of half-integer powers.
    """
    a = 2.0 / (1.0 + d.rho)
    b = 2.0 * (1.0 - d.rho) / (1.0 + d.rho)
    first = (2.0 / 3.0) * (a * a * 2.0 / 5.0 - 2.0 * a * b * 2.0 / 7.0
                           + b * b * 2.0 / 9.0)
    second = (2.0 * b / 5.0) * (a * 2.0 / 7.0 - b * 2.0 / 9.0)
    return 2.0 * (first + second)


def mean_seek_ms(d: DriveSpec) -> float:
    """Mean seek between two uniformly random bytes (closed form)."""
    return d.t_min_ms + (d.t_full_ms - d.t_min_ms) * _mean_sqrt_distance(d)


def streaming_mbs(d: DriveSpec, f: float | None = None) -> float:
    """Sequential rate at ``f``, or with ``None`` the whole-drive mean.

    Reading every byte takes ``int_0^1 df / R(f)``, which is
    ``2 / (r_out (1 + rho))``: the mean is ``r_out (1 + rho) / 2``.
    """
    if f is None:
        return d.r_out_mbs * (1.0 + d.rho) / 2.0
    return rate_mbs(d, f)


def service_ms_qd1(d: DriveSpec, size_bytes: int) -> float:
    """One random read with nothing queued: seek, half a turn, transfer."""
    return (mean_seek_ms(d) + revolution_ms(d) / 2.0
            + size_bytes / MB / streaming_mbs(d) * 1000.0)


def iops_qd1(d: DriveSpec, size_bytes: int) -> float:
    return 1000.0 / service_ms_qd1(d, size_bytes)


# --- One drive: the queue ----------------------------------------------------

def _pick(d_tmin: float, d_span: float, rev: float, phase: float,
          now: float, arm: float, queue: list) -> tuple[int, float]:
    """Index and positioning time of the request reached soonest.

    A request is ``(x, angle, transfer_ms, tag)``. After a seek of ``s`` the
    platter stands at ``phase + (now + s) / rev`` turns, and the wait is the
    fraction of a turn left to the request's angle.
    """
    best = -1
    best_p = 1e300
    for i, req in enumerate(queue):
        dist = req[0] - arm
        if dist < 0.0:
            dist = -dist
        s = d_tmin + d_span * math.sqrt(dist) if dist > 0.0 else 0.0
        if s >= best_p:
            continue
        w = (req[1] - phase - (now + s) / rev) % 1.0 * rev
        p = s + w
        if p < best_p:
            best_p = p
            best = i
    return best, best_p


def random_iops(d: DriveSpec, size_bytes: int, queue: int, seed: int = 0,
                requests: int = 20000, warmup: int = 2000) -> float:
    """Random reads a second with ``queue`` requests always outstanding."""
    if queue < 1:
        raise ValueError("queue depth is at least 1")
    rng = Rng(seed)
    rev = revolution_ms(d)
    span = d.t_full_ms - d.t_min_ms

    def fresh() -> tuple[float, float, float, int]:
        f = rng.next()
        return (stroke(d, f), rng.next(), size_bytes / MB / rate_mbs(d, f) * 1000.0, 0)

    phase = rng.next()
    arm = stroke(d, rng.next())
    waiting = [fresh() for _ in range(queue)]
    now = 0.0
    start = 0.0
    for served in range(warmup + requests):
        if served == warmup:
            start = now
        i, p = _pick(d.t_min_ms, span, rev, phase, now, arm, waiting)
        req = waiting[i]
        now += p + req[2]
        arm = req[0]
        waiting[i] = fresh()
    return requests / (now - start) * 1000.0


def fit_power_law(points: list[tuple[float, float]]) -> tuple[float, float, float]:
    """Fit ``y = y1 * q^a`` through the first point; return ``(y1, a, worst)``.

    ``points`` are ``(q, y)`` with the first at ``q = 1``. ``a`` is the
    least-squares slope of ``log(y / y1)`` on ``log q`` through the origin,
    and ``worst`` the largest relative error of the fit at any point.
    """
    q1, y1 = points[0]
    if q1 != 1:
        raise ValueError("the first point must be at q = 1")
    num = sum(math.log(q) * math.log(y / y1) for q, y in points[1:])
    den = sum(math.log(q) ** 2 for q, _ in points[1:])
    a = num / den if den else 0.0
    worst = max(abs(y1 * q ** a - y) / y for q, y in points)
    return y1, a, worst


# --- A stripe set -------------------------------------------------------------

def stripe_streaming_mbs(s: StripeSet) -> float:
    """Whole-set sequential read: every data drive at its whole-drive mean."""
    return (s.drives - s.parity) * streaming_mbs(s.drive)


def _row_layout(n: int, row: int) -> tuple[int, int]:
    """Drives holding P and Q in ``row`` (left-symmetric: P steps back one
    drive a row, Q follows it, data follows Q)."""
    p = (n - 1 - row % n) % n
    return p, (p + 1) % n


def chunk_parts(s: StripeSet, start: int, chunk_bytes: int) -> list[Part]:
    """The parts one chunk forks into, by drive.

    ``start`` is a byte offset in the set's data space. On a healthy set only
    data is read. With failed drives, a row whose wanted strip sat on a failed
    drive is rebuilt from whole strips of the survivors: all of them when two
    drives are out, all but Q's when one is.
    """
    if s.parity != 2:
        raise ValueError("only RAID 6 (two parity strips a row) is modelled")
    if not 0 <= s.failed_drives <= 2:
        raise ValueError("RAID 6 reads with at most two drives failed")
    n = s.drives
    data = n - 2
    strip = s.strip_bytes
    failed = range(s.failed_drives)
    first = start // strip
    last = (start + chunk_bytes - 1) // strip
    lo: dict[int, int] = {}
    hi: dict[int, int] = {}

    def owe(drive: int, begin: int, end: int) -> None:
        if drive not in lo or begin < lo[drive]:
            lo[drive] = begin
        if drive not in hi or end > hi[drive]:
            hi[drive] = end

    rebuild_rows: set[int] = set()
    for g in range(first, last + 1):
        row, i = divmod(g, data)
        _, q = _row_layout(n, row)
        drive = (q + 1 + i) % n
        begin = row * strip + (start - g * strip if g == first else 0)
        end = row * strip + (start + chunk_bytes - g * strip if g == last else strip)
        if drive in failed:
            rebuild_rows.add(row)
        else:
            owe(drive, begin, end)
    for row in sorted(rebuild_rows):
        _, q = _row_layout(n, row)
        for drive in range(n):
            if drive in failed:
                continue
            if s.failed_drives == 1 and drive == q:
                continue
            owe(drive, row * strip, (row + 1) * strip)
    return [Part(drive, lo[drive], hi[drive] - lo[drive]) for drive in sorted(lo)]


@lru_cache(maxsize=256)
def chunk_shape(s: StripeSet, chunk_bytes: int, samples: int = 4096) -> tuple[float, float]:
    """Mean drives touched and mean span per part, over evenly spaced starts
    across one full parity rotation."""
    period = s.drives * (s.drives - 2) * s.strip_bytes
    touched = 0
    span = 0
    for j in range(samples):
        parts = chunk_parts(s, j * period // samples, chunk_bytes)
        touched += len(parts)
        span += sum(p.span for p in parts)
    return touched / samples, span / touched


def chunk_read_mbs(s: StripeSet, chunk_bytes: int, readers: int, seed: int = 0,
                   chunks: int = 5000, warmup: int = 500) -> float:
    """MB/s of chunk reads with ``readers`` chunks kept outstanding.

    Event-driven: each drive has an arm position and a queue, the platters
    turn with the clock, a free drive takes the part it reaches soonest, and
    a chunk completes with its last part. Starts are uniform over the set
    (the pessimistic case: a real store may place a backup's chunks closer).
    """
    if readers < 1:
        raise ValueError("at least one reader")
    d = s.drive
    n = s.drives
    rng = Rng(seed)
    rev = revolution_ms(d)
    tmin = d.t_min_ms
    span = d.t_full_ms - d.t_min_ms
    space = (n - 2) * (d.capacity_bytes // s.strip_bytes) * s.strip_bytes - chunk_bytes
    phase = [rng.next() for _ in range(n)]
    arm = [stroke(d, rng.next()) for _ in range(n)]
    queues: list[list] = [[] for _ in range(n)]
    busy = [False] * n
    left: dict[int, int] = {}
    events: list[tuple[float, int, int]] = []
    issued = 0

    def issue() -> list[int]:
        nonlocal issued
        cid = issued
        issued += 1
        parts = chunk_parts(s, int(rng.next() * space), chunk_bytes)
        left[cid] = len(parts)
        for p in parts:
            f = p.offset / d.capacity_bytes
            queues[p.drive].append(
                (stroke(d, f), rng.next(), p.span / MB / rate_mbs(d, f) * 1000.0, cid))
        return [p.drive for p in parts]

    def dispatch(drive: int, now: float) -> None:
        q = queues[drive]
        if busy[drive] or not q:
            return
        i, p = _pick(tmin, span, rev, phase[drive], now, arm[drive], q)
        req = q.pop(i)
        arm[drive] = req[0]
        busy[drive] = True
        heapq.heappush(events, (now + p + req[2], drive, req[3]))

    touched: set[int] = set()
    for _ in range(readers):
        touched.update(issue())
    for drive in sorted(touched):
        dispatch(drive, 0.0)
    done = 0
    start = 0.0
    now = 0.0
    while done < warmup + chunks:
        now, drive, cid = heapq.heappop(events)
        busy[drive] = False
        left[cid] -= 1
        if left[cid] == 0:
            del left[cid]
            done += 1
            if done == warmup:
                start = now
            if done == warmup + chunks:
                break
            for other in issue():
                if other != drive:
                    dispatch(other, now)
        dispatch(drive, now)
    return chunks * chunk_bytes / MB / (now - start) * 1000.0


def chunk_read_stats(s: StripeSet, chunk_bytes: int, readers: int, seeds: int = 10,
                     chunks: int = 5000, warmup: int = 500) -> tuple[float, float]:
    """Mean MB/s over ``seeds`` runs and the half-width of its 95% interval
    (Student's t on the seed means)."""
    runs = [chunk_read_mbs(s, chunk_bytes, readers, seed, chunks, warmup)
            for seed in range(seeds)]
    mean = sum(runs) / seeds
    if seeds < 2:
        return mean, 0.0
    var = sum((r - mean) ** 2 for r in runs) / (seeds - 1)
    t95 = {2: 12.706, 3: 4.303, 4: 3.182, 5: 2.776, 6: 2.571, 7: 2.447,
           8: 2.365, 9: 2.306, 10: 2.262}.get(seeds, 1.96)
    return mean, t95 * math.sqrt(var / seeds)


# --- A closed form fast enough for a page -------------------------------------

@lru_cache(maxsize=256)
def max_positioning_ms(d: DriveSpec, parts: float, grid: int = 48) -> float:
    """``E[max]`` of ``parts`` independent unqueued positioning times.

    Positioning is seek plus a uniform wait of up to one turn, so
    ``Pr(P <= t) = E_S[clamp((t - S) / T, 0, 1)]`` over the seek distribution
    of two uniformly random bytes, and ``E[max] = int (1 - F^m) dt``.
    ``parts`` may be fractional (a mean count).
    """
    rev = revolution_ms(d)
    seeks = []
    for i in range(grid):
        xi = stroke(d, (i + 0.5) / grid)
        for j in range(grid):
            seeks.append(seek_ms(d, abs(xi - stroke(d, (j + 0.5) / grid))))
    steps = 240
    top = d.t_full_ms + rev
    dt = top / steps
    total = 0.0
    for k in range(steps):
        t = (k + 0.5) * dt
        cdf = 0.0
        for sk in seeks:
            u = (t - sk) / rev
            if u > 0.0:
                cdf += u if u < 1.0 else 1.0
        total += (1.0 - (cdf / len(seeks)) ** parts) * dt
    return total


def chunk_read_estimate(s: StripeSet, chunk_bytes: int, readers: int,
                        exponent: float) -> dict[str, float]:
    """Two limits and their minimum, with no simulation.

    *Reader limit*: each reader waits for the slowest of its chunk's parts,
    taken unqueued: ``readers * chunk / (slowest positioning + transfer)``.
    A chunk's parts sit in the same rows, so they are at the same arm
    position on every drive. A drive the previous chunk also used therefore
    makes the same seek as its neighbours and only the rotational waits
    differ: the slowest of ``m`` is ``E[seek] + T m / (m + 1)``. A drive the
    previous chunk skipped seeks from somewhere else, and the slowest of
    ``m`` independent positionings is ``max_positioning_ms``. The two are
    mixed by the share of drives a chunk touches.
    *Drive limit*: every live drive busy, each part costing a positioning
    time shortened by the queue as ``q^-exponent`` plus its transfer, with
    ``q = readers * touched / drives`` parts waiting per drive.
    ``exponent`` is the fitted queue exponent of positioning time. This is an
    approximation; callers report its error against ``chunk_read_stats``.
    """
    d = s.drive
    touched, span = chunk_shape(s, chunk_bytes, samples=512)
    alive = s.drives - s.failed_drives
    rev = revolution_ms(d)
    transfer = span / MB / streaming_mbs(d) * 1000.0
    chunk_mb = chunk_bytes / MB
    share = min(1.0, touched / alive)
    together = mean_seek_ms(d) + rev * touched / (touched + 1.0)
    slowest = share * together + (1.0 - share) * max_positioning_ms(d, touched)
    reader = readers * chunk_mb / (slowest + transfer) * 1000.0
    depth = max(1.0, readers * touched / alive)
    pos = (mean_seek_ms(d) + rev / 2.0) * depth ** (-exponent)
    drive = alive / touched * chunk_mb / (pos + transfer) * 1000.0
    return {"touched": touched, "span_bytes": span, "queue_depth": depth,
            "reader_limit_mbs": reader, "drive_limit_mbs": drive,
            "estimate_mbs": min(reader, drive)}
