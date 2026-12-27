"""Queue depth on a 7.2k drive: the engine's drive constants derived from the
drive model (DCI-278). Pure.

``app/hddmodel.py`` simulates one Exos X20-class drive serving 4 KiB random
reads with a fixed number of commands outstanding and the drive picking the
one it can reach first. Its 4 KiB series, pinned below, is the drive's
service rate with ``n`` commands waiting::

    mu(n) = IOPS(n) for n <= q,   mu(n) = IOPS(q) for n > q

``q`` is the queue depth the controller lets each drive hold; anything past
it waits in the controller, first come first served. Arrivals at ``lambda``
a second make a birth-death chain with ``p(n) = p(0) prod_k lambda / mu(k)``,
geometric past ``q``. Little's law turns its mean population into the mean
time an I/O spends at the drive, ``W = N / lambda``. At ``q = 1`` this is
``1 / (mu(1) - lambda)``, which is the engine's own knee,
``base / (1 - u)``, with ``base = 1 / mu(1)``: the chain generalises the
formula the engine already uses.

What the engine reads from here, only when ``ArrayConfig.queue_depth`` is
set on a 7.2k array: the per-drive ceiling ``IOPS(q)`` and ``W`` in place of
``base / (1 - u)``. With ``queue_depth`` unset (the default) the engine reads
``hdd_72k_iops`` = 80 and ``hdd_72k_latency_ms`` = 10 exactly as before, so
every trace, lab and golden is byte-identical. Those two constants are
pinned, not derived: the model gives 78.1 IOPS and 12.80 ms at queue depth
1 (``tests/test_queue_depth.py`` states both differences).

Between the simulated depths (1, 2, 4, 8, 16, 32) the rate is interpolated
linearly in log(n) and log(IOPS). The 10k drive and SSDs have no model, so a
queue depth on them is ignored and validation says so. Estimates
throughout: the drive model's seek curve, radii and placement are the
twin's, and only the rpm and outer-track rate are Seagate's.
"""

from __future__ import annotations

import math

#: The simulated depths and ``hddmodel.PINNED_IOPS[4096]`` at them (mean of
#: three seeds). ``tests/test_queue_depth.py`` asserts the copy is exact, so
#: the engine does not import the simulator to read six numbers.
QUEUES: tuple[int, ...] = (1, 2, 4, 8, 16, 32)
IOPS_4K: tuple[float, ...] = (78.1, 94.0, 112.0, 134.6, 162.7, 198.5)
QUEUE_DEPTHS = QUEUES
MAX_QUEUE_DEPTH = QUEUES[-1]


def iops(n: int) -> float:
    """4 KiB random-read IOPS with ``n`` commands at the drive (n >= 1),
    log-log interpolated between the simulated depths, flat past 32."""
    if n <= QUEUES[0]:
        return IOPS_4K[0]
    if n >= QUEUES[-1]:
        return IOPS_4K[-1]
    for i in range(1, len(QUEUES)):
        if n <= QUEUES[i]:
            x0, x1 = math.log(QUEUES[i - 1]), math.log(QUEUES[i])
            y0, y1 = math.log(IOPS_4K[i - 1]), math.log(IOPS_4K[i])
            return math.exp(y0 + (y1 - y0) * (math.log(n) - x0) / (x1 - x0))
    raise AssertionError("unreachable")


def ceiling_iops(q: int) -> float:
    """The most a drive serves when the controller lets it hold ``q``."""
    return iops(q)


def unloaded_ms(q: int) -> float:
    """One I/O with nothing else queued: the depth does not matter."""
    return 1000.0 / iops(1)


def time_at_drive_ms(rate: float, q: int) -> float:
    """Mean time an I/O spends at the drive (queued in the controller or at
    the drive, then served) at ``rate`` I/Os a second, by the birth-death
    chain and Little's law. ``rate`` must be below ``ceiling_iops(q)``."""
    top = iops(q)
    if rate <= 0.0:
        return unloaded_ms(q)
    if rate >= top:
        return math.inf
    # Unnormalised p(n) for n = 0..q, then the geometric tail past q.
    weights = [1.0]
    for k in range(1, q + 1):
        weights.append(weights[-1] * rate / iops(k))
    r = rate / top
    head_mass = sum(weights[:q])
    head_mean = sum(n * w for n, w in enumerate(weights[:q]))
    pq = weights[q]
    tail_mass = pq / (1.0 - r)
    tail_mean = pq * (q / (1.0 - r) + r / (1.0 - r) ** 2)
    mean_n = (head_mean + tail_mean) / (head_mass + tail_mass)
    return 1000.0 * mean_n / rate


# --- what GET /api/queue-depth serves ----------------------------------------
# Imported below the arithmetic so the engine's import of this module stays
# free of pydantic models it does not use.
from twinkit.models import CamelModel  # noqa: E402

from .constants import value as C  # noqa: E402
from .leveling import L  # noqa: E402

#: I/O rates a drive is asked for, a second, that the table is read at: the
#: same rate in a column on every row, so a row past its ceiling reads None.
LOADS = (40.0, 70.0, 90.0, 120.0, 150.0, 190.0)


class QueueDepthRow(CamelModel):
    queue_depth: int
    ceiling_iops: float
    unloaded_ms: float
    # Mean time at the drive at each of LOADS; None where that rate is at or
    # past this depth's ceiling.
    time_at_drive_ms: list[float | None]


class QueueDepthTable(CamelModel):
    note: str
    pinned_iops: float
    pinned_latency_ms: float
    load_iops: list[float]
    rows: list[QueueDepthRow]
    basis: str


NOTE = L(
    novice=(
        "A spinning disk spends most of each request moving its arm and "
        "waiting for the platter to turn. If the controller gives a drive "
        "several requests at once, the drive can pick the one nearest its "
        "arm and finish more of them each second. How many it may hold is "
        "the queue depth. With one at a time, the twin's drive model does "
        "about 78 small reads a second and one read takes about 12.8 "
        "thousandths of a second. With 32 it does about 199. The engine "
        "normally uses its older round figures, 80 a second and 10 "
        "thousandths; set a queue depth on a 7.2k array and it uses the "
        "model instead. Every figure here is an estimate."
    ),
    plain=(
        "A 7.2k disk's time goes on seeking and on waiting for the platter. "
        "Given several commands at once it serves the nearest first, so "
        "more commands waiting means shorter moves and more I/Os a second. "
        "The drive model gives 78.1 small random reads a second at queue "
        "depth 1 and 198.5 at 32. The engine's default 80 IOPS and 10 ms "
        "are kept for every existing run; set a depth on a 7.2k array and "
        "the drive model replaces them. Estimates throughout."
    ),
    standard=(
        "The engine's 7.2k drive has been 80 IOPS and 10 ms, typed in. "
        "The drive model derives both: 78.1 IOPS and 12.80 ms with one "
        "command at the drive, rising to 198.5 IOPS with 32, because the "
        "drive serves whichever queued command it can reach first. Set a "
        "queue depth on a 7.2k array and the engine reads the model's "
        "ceiling and its time at the drive; leave it unset and every run "
        "reads the pinned constants exactly as before. Below, the same "
        "I/O rate costs less time at a deeper queue, and only the deepest "
        "queues reach the higher rates at all. Estimates: the seek curve, "
        "radii and placement are the twin's."
    ),
    technical=(
        "Load-dependent server: mu(n) = IOPS_sim(min(n, q)), 4 KiB SPTF, "
        "log-log interpolated between simulated depths. Birth-death "
        "chain, geometric past q; W = N / lambda. q = 1 reduces to the "
        "engine's knee base / (1 - u) with base = 1 / mu(1) = 12.80 ms. "
        "Ceilings 78.1 to 198.5 IOPS. Unset, the engine keeps the pinned "
        "80 IOPS and 10 ms (2.4% and 22% off the model). Estimates."
    ),
    expert=(
        "mu(n) = IOPS(min(n, q)); W = N / lambda from the birth-death "
        "chain. q = 1 is base / (1 - u). Pinned 80 / 10 ms vs derived "
        "78.1 / 12.80 ms. Estimates."
    ),
)


def table() -> QueueDepthTable:
    rates = list(LOADS)
    rows = []
    for q in QUEUES:
        top = ceiling_iops(q)
        rows.append(QueueDepthRow(
            queue_depth=q,
            ceiling_iops=round(top, 1),
            unloaded_ms=round(unloaded_ms(q), 2),
            time_at_drive_ms=[
                round(time_at_drive_ms(r, q), 2) if r < top else None for r in rates
            ],
        ))
    return QueueDepthTable(
        note=NOTE,
        pinned_iops=C("hdd_72k_iops"),
        pinned_latency_ms=C("hdd_72k_latency_ms"),
        load_iops=rates,
        rows=rows,
        basis=(
            "Estimate: the twin's 7.2k drive model (Seagate Exos X20 rpm and "
            "outer rate; seek curve, radii and placement estimated), 4 KiB "
            "random reads, mean of three seeds"
        ),
    )
