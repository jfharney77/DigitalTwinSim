"""Write-burst lab: the NVRAM write cache as a level between two rates.

The power-on trace says a host write is acknowledged from the mirrored NVRAM
drives and destaged to the capacity drives "later, off the latency path".
That is true only while destage keeps up. This module is a one-dimensional
fluid model of the cache that shows where it stops being true (DCI-135).

    x(t)   cache level, GB                    0 <= x <= C
    C      usable cache, GB;  H = 0.75 C      the high-water mark
    lam    offered host write rate, logical GB/s, for ``length`` seconds
    mu     destage rate, logical GB/s
           = min(capacity-tier physical write rate x data reduction ratio,
                 reduction throughput per node x nodes serving)

    dx/dt = a(x) - mu          a(x) = lam                        x <= H
                               a(x) = mu + (lam - mu)(C - x)/(C - H)   x > H

Closed forms, for lam > mu and x(0) = 0:

    fill      x = (lam - mu) t                      until t_H = H / (lam - mu)
    throttle  x = C - (C - H) exp(-(t - t_H)/tau)   tau = (C - H) / (lam - mu)
              a = mu + (lam - mu) exp(-(t - t_H)/tau)
    drain     x falls at mu after the burst ends;   t_drain = x_end / mu

The host is acknowledged at the admitted rate ``a``, so the data acknowledged
during a burst is mu T + x(T). The cache gives the host C GB more than destage
could have taken, which is C / (lam - mu) seconds of the burst at full rate:
the "free burst". When lam <= mu the cache never rises and the burst is free
for as long as it lasts.

Same purity rule as the engine (AST-checked in ``tests/test_writeburst.py``):
no FastAPI, no IO, no timers, no randomness. ``integrate`` is a fixed-step
check on the closed forms and is used only by the tests.

What is sourced and what is not. Dell's PowerStore Hardware Information Guide
(opened 2026-12-10, Rev. A13) says the NVMe NVRAM drives "are used for system
caching", sit in slots 21 through 24, come two or four to a model, and are
battery backed. It gives no capacity and no rate. The platform and
high-availability white papers (H18149, H18157) and the Gen 2 spec sheet could
not be opened on that date (HTTP 403), so nothing here is read from them. Every
constant below is therefore an estimate, and the high-water throttle is this
twin's illustration: PowerStoreOS flow control is not public. A node loss
changes ``mu`` only (half the reduction throughput); it does not change where
a write is acknowledged, which is what ``failover.py`` shows from the same
white papers.
"""

from __future__ import annotations

import math

from .leveling import L
from .models import (
    BurstCase,
    BurstConstant,
    BurstDataType,
    BurstSeries,
    SourceLink,
    WriteBurstResponse,
)

# --- constants: every one an estimate, with its unit and its reasoning --------

#: Usable NVRAM write cache, GB. Estimate.
CACHE_GB = 16.0
#: High-water mark as a fraction of the cache. Illustrative.
HIGH_WATER_FRACTION = 0.75
#: Capacity tier's sustained physical write rate, GB/s. Estimate.
TIER_WRITE_GB_S = 3.0
#: Inline data reduction throughput of one node, logical GB/s. Estimate.
REDUCTION_GB_S_PER_NODE = 4.0
NODES = 2

DEFAULT_RATE_GB_S = 6
DEFAULT_LENGTH_S = 60
#: The dials. ``frontend/static.json`` lists the same values so the hosted
#: site has every answer; ``tests/test_writeburst.py`` keeps the two equal.
RATES_GB_S = [2, 4, 6, 8, 10]
LENGTHS_S = [10, 30, 60, 120]

_HWG = SourceLink(
    label=(
        "Dell PowerStore Hardware Information Guide (NVRAM drives: slots, "
        "count and purpose; no capacity or rate is given)"
    ),
    url="https://dl.dell.com/topicspdf/pwrstr-hwg_en-us.pdf",
)

CONSTANTS = [
    BurstConstant(
        id="cache",
        label="Usable NVRAM write cache",
        value=CACHE_GB,
        unit="GB",
        basis="estimate",
        reasoning=(
            "Dell's hardware guide says the NVRAM drives are used for caching "
            "and gives no capacity. 16 GB is a round figure for a four-drive "
            "model, two mirrored pairs."
        ),
    ),
    BurstConstant(
        id="high-water",
        label="High-water mark",
        value=CACHE_GB * HIGH_WATER_FRACTION,
        unit="GB",
        basis="estimate",
        reasoning=(
            "Three quarters of the cache. PowerStoreOS flow control is not "
            "public; a throttle that starts at a watermark is this twin's "
            "illustration."
        ),
    ),
    BurstConstant(
        id="tier-write",
        label="Capacity drives' write rate",
        value=TIER_WRITE_GB_S,
        unit="GB/s physical",
        basis="estimate",
        reasoning=(
            "What the capacity SSDs take as sustained writes while they also "
            "serve reads, parity and garbage collection. Dell publishes no "
            "destage rate."
        ),
    ),
    BurstConstant(
        id="reduction",
        label="Data reduction throughput",
        value=REDUCTION_GB_S_PER_NODE,
        unit="GB/s logical per node",
        basis="estimate",
        reasoning=(
            "Inline deduplication and compression are bounded by the nodes' "
            "processors. One figure for every model is a simplification; "
            "Dell publishes none per model."
        ),
    ),
]

DATA_TYPES = [
    BurstDataType(
        id="precompressed",
        name="Encrypted or pre-compressed",
        drr=1.0,
        note="Backup images, video, encrypted files: nothing left to remove.",
    ),
    BurstDataType(
        id="mixed",
        name="Mixed files",
        drr=2.0,
        note="A general file share.",
    ),
    BurstDataType(
        id="database",
        name="Database at the guarantee",
        drr=5.0,
        note="Dell's guaranteed 5:1 for reducible data.",
    ),
]

TITLE = "Write burst against the destage"

EXPLAIN = [
    L(
        standard=(
            "The power-on trace says a write is acknowledged from the mirrored "
            "NVRAM drives and destaged to the capacity drives later, off the "
            "latency path. That holds while destage keeps up. Destage has a "
            "rate: what the capacity drives accept, multiplied by how far the "
            "data reduces, and never more than the nodes can reduce each "
            "second. A burst faster than that fills the cache, and from then "
            "on the host is acknowledged at the destage rate."
        ),
        novice=(
            "When a server sends data to the array, the array first puts it "
            "on a small, very fast pair of drives called the NVRAM write "
            "cache and tells the server \"saved\" right away. Moving the data "
            "to the large drives happens afterwards, which the power-on page "
            "calls destaging \"off the latency path\": the server is not kept "
            "waiting for it. Think of the cache as a sink and destaging as "
            "its drain. The drain has a speed. It is how fast the large "
            "drives can write, multiplied by how much the array can shrink "
            "the data first, and it can never be more than the array's "
            "processors can shrink each second. If data pours in faster than "
            "the drain empties, the sink fills. Once it is full the array can "
            "only say \"saved\" as fast as the drain runs, and the server "
            "slows down."
        ),
        expert=(
            "Fluid model of the cache: dx/dt = a(x) - mu, with mu = "
            "min(tier write rate x DRR, reduction throughput x nodes). "
            "Below the high-water mark a = lambda; above it a falls linearly "
            "to mu at C. For lambda > mu the cache absorbs C GB of excess, "
            "C / (lambda - mu) seconds at full rate; for lambda <= mu it "
            "never rises."
        ),
    ),
    L(
        standard=(
            "So reduction decides speed as well as capacity. Data that is "
            "already compressed or encrypted reaches the drives at full size, "
            "and the burst a database never notices fills the cache in "
            "seconds. Losing a node does not change where a write is "
            "acknowledged. It halves the reduction throughput, and that can "
            "turn a free burst into a throttled one."
        ),
        novice=(
            "This is why shrinking data matters for speed and not only for "
            "space. Shrinking means removing repeated blocks (deduplication) "
            "and squeezing what is left (compression). A database shrinks "
            "well, so each second of writing to the large drives clears "
            "several seconds' worth of what the server sent. A backup image "
            "or an encrypted file does not shrink at all, so it reaches the "
            "large drives at full size and the sink fills in a few seconds. "
            "The second dial to try is the lost node. An array with one of "
            "its two nodes down still says \"saved\" from the same NVRAM "
            "drives, so no write is at risk. It has half the processors left "
            "to shrink data, which makes the drain slower."
        ),
        expert=(
            "mu scales with DRR until the reduction cap binds, so 1:1 data "
            "throttles where 5:1 does not. One node out halves the cap and "
            "leaves the acknowledgement path alone."
        ),
    ),
]

CAVEAT = (
    "Every size and rate here is an estimate chosen for the lesson. Dell "
    "publishes no NVRAM cache size, destage rate or flow-control design for "
    "PowerStore, and the high-water throttle is this twin's illustration. "
    "A result such as \"never fills at 5:1\" holds for these rates only and "
    "is not a statement about a real array."
)


# --- the model ---------------------------------------------------------------


def destage_rate(drr: float, nodes: int = NODES) -> float:
    """mu, logical GB/s: the drives' rate times the reduction ratio, capped by
    what the serving nodes can reduce."""
    return min(TIER_WRITE_GB_S * drr, REDUCTION_GB_S_PER_NODE * nodes)


def limited_by(drr: float, nodes: int = NODES) -> str:
    return (
        "drives"
        if TIER_WRITE_GB_S * drr <= REDUCTION_GB_S_PER_NODE * nodes
        else "reduction"
    )


def high_water(cache: float = CACHE_GB) -> float:
    return cache * HIGH_WATER_FRACTION


def admitted_rate(x: float, lam: float, mu: float, cache: float = CACHE_GB) -> float:
    """a(x): the rate the host is acknowledged at with the cache at ``x``."""
    h = high_water(cache)
    if lam <= mu or x <= h:
        return lam
    return mu + (lam - mu) * max(cache - x, 0.0) / (cache - h)


def time_to_high_water(lam: float, mu: float, cache: float = CACHE_GB) -> float | None:
    """Seconds of burst before the throttle starts; None when it never does."""
    return None if lam <= mu else high_water(cache) / (lam - mu)


def time_constant(lam: float, mu: float, cache: float = CACHE_GB) -> float | None:
    """tau of the approach to full, seconds; None when the cache never rises."""
    return None if lam <= mu else (cache - high_water(cache)) / (lam - mu)


def free_burst(lam: float, mu: float, cache: float = CACHE_GB) -> float | None:
    """C / (lam - mu): seconds of full-rate burst the cache pays for. None
    stands for "unlimited"."""
    return None if lam <= mu else cache / (lam - mu)


def level_during_burst(t: float, lam: float, mu: float, cache: float = CACHE_GB) -> float:
    """x(t) while the burst is on, from an empty cache."""
    if lam <= mu:
        return 0.0
    t_h = high_water(cache) / (lam - mu)
    if t <= t_h:
        return (lam - mu) * t
    tau = (cache - high_water(cache)) / (lam - mu)
    return cache - (cache - high_water(cache)) * math.exp(-(t - t_h) / tau)


def level(t: float, lam: float, mu: float, length: float, cache: float = CACHE_GB) -> float:
    """x(t) for a burst of ``length`` seconds followed by silence."""
    if t <= length:
        return level_during_burst(t, lam, mu, cache)
    return max(0.0, level_during_burst(length, lam, mu, cache) - mu * (t - length))


def host_rate(t: float, lam: float, mu: float, length: float, cache: float = CACHE_GB) -> float:
    """a(t): what the host is acknowledged at. Zero once the burst is over."""
    if t > length:
        return 0.0
    return admitted_rate(level_during_burst(t, lam, mu, cache), lam, mu, cache)


def acknowledged(lam: float, mu: float, length: float, cache: float = CACHE_GB) -> float:
    """GB acknowledged over the burst: what destage took plus what the cache
    still holds."""
    if lam <= mu:
        return lam * length
    return mu * length + level_during_burst(length, lam, mu, cache)


def acknowledged_hard_wall(lam: float, mu: float, length: float, cache: float = CACHE_GB) -> float:
    """The same burst with no throttle: full rate until the cache is full,
    then the destage rate."""
    if lam <= mu:
        return lam * length
    return min(lam * length, mu * length + cache)


def excess_after_high_water(lam: float, mu: float, length: float, cache: float = CACHE_GB) -> float:
    """GB admitted above mu after t_H. Tends to exactly C - H."""
    t_h = time_to_high_water(lam, mu, cache)
    if t_h is None or length <= t_h:
        return 0.0
    return level_during_burst(length, lam, mu, cache) - high_water(cache)


def integrate(
    lam: float, mu: float, length: float, t_end: float,
    dt: float = 1e-3, cache: float = CACHE_GB,
) -> tuple[float, float]:
    """Fixed-step RK4 on dx/dt = a(x) - mu. Returns (x(t_end), GB acknowledged).

    The check on the closed forms. The burst's end falls on a step boundary
    (``length`` is rounded to a whole number of steps), and the level is held
    at zero: an empty cache destages only what arrives.
    """

    def rate(x: float, burst: bool) -> float:
        return admitted_rate(x, lam, mu, cache) if burst else 0.0

    x = 0.0
    acked = 0.0
    burst_steps = round(length / dt)
    total_steps = max(burst_steps, round(t_end / dt))
    for i in range(total_steps):
        burst = i < burst_steps
        a1 = rate(x, burst)
        if x <= 0.0 and a1 <= mu:
            # Empty and not filling: everything that arrives leaves at once.
            acked += dt * a1
            continue
        a2 = rate(x + 0.5 * dt * (a1 - mu), burst)
        a3 = rate(x + 0.5 * dt * (a2 - mu), burst)
        a4 = rate(x + dt * (a3 - mu), burst)
        mean = (a1 + 2 * a2 + 2 * a3 + a4) / 6
        x = max(0.0, x + dt * (mean - mu))
        acked += dt * mean
    return x, acked


# --- the answer the page draws -----------------------------------------------

_THROTTLE_SAMPLES = 16
_THROTTLE_SPAN_TAU = 6.0


def _num(v: float) -> float:
    return round(v, 4)


def _opt(v: float | None) -> float | None:
    return None if v is None else _num(v)


def _g(v: float) -> str:
    """A number as the prose says it: 6, 5.3, 196."""
    r = round(v, 1)
    return str(int(r)) if r == int(r) else f"{r:.1f}"


def _series(lam: float, mu: float, length: float, horizon: float) -> BurstSeries:
    """The curve's corner points. Fill and drain are straight lines, so only
    the throttle's exponential is sampled between its ends."""
    times = [0.0]
    t_h = time_to_high_water(lam, mu)
    if t_h is not None and t_h < length:
        tau = time_constant(lam, mu) or 0.0
        stop = min(length, t_h + _THROTTLE_SPAN_TAU * tau)
        times += [
            t_h + (stop - t_h) * i / _THROTTLE_SAMPLES
            for i in range(_THROTTLE_SAMPLES + 1)
        ]
    times.append(length)
    x_end = level_during_burst(length, lam, mu)
    drain = x_end / mu
    times = sorted(set(times))
    ts = list(times)
    xs = [level(t, lam, mu, length) for t in times]
    rs = [host_rate(t, lam, mu, length) for t in times]
    # The burst ends: the host's rate steps to zero at the same instant.
    ts.append(length)
    xs.append(x_end)
    rs.append(0.0)
    if drain > 0:
        ts.append(length + drain)
        xs.append(0.0)
        rs.append(0.0)
    if horizon > ts[-1]:
        ts.append(horizon)
        xs.append(0.0)
        rs.append(0.0)
    return BurstSeries(
        times_s=[_num(t) for t in ts],
        cache_gb=[_num(x) for x in xs],
        host_rate=[_num(r) for r in rs],
    )


def _verdict(lam: float, mu: float, length: float, nodes: int) -> str:
    offered = lam * length
    if lam <= mu:
        text = (
            f"Destage keeps up: {_g(mu)} GB/s can leave against {_g(lam)} GB/s "
            f"arriving. The cache stays empty and the host is acknowledged at "
            f"the full {_g(lam)} GB/s for all {_g(length)} s."
        )
        if lam == mu:
            text += " The two rates are equal, so there is nothing to spare."
    else:
        t_h = high_water(CACHE_GB) / (lam - mu)
        x_end = level_during_burst(length, lam, mu)
        if length <= t_h:
            text = (
                f"The burst outruns destage by {_g(lam - mu)} GB/s, and it "
                f"ends with {_g(x_end)} GB in the cache, below the high-water "
                f"mark. The host never slows. The cache drains in "
                f"{_g(x_end / mu)} s."
            )
        else:
            acked = acknowledged(lam, mu, length)
            text = (
                f"The burst outruns destage by {_g(lam - mu)} GB/s. The cache "
                f"passes its high-water mark at {_g(t_h)} s and the host is "
                f"slowed toward {_g(mu)} GB/s. {_g(acked)} GB of the "
                f"{_g(offered)} GB offered are acknowledged in {_g(length)} s."
            )
    if nodes == 1:
        text += (
            " One node is out: writes are acknowledged from the same NVRAM "
            "drives, and reduction throughput is halved."
        )
    return text


def _case(data: BurstDataType, nodes: int, lam: float, length: float, horizon: float) -> BurstCase:
    mu = destage_rate(data.drr, nodes)
    fills = lam > mu
    x_end = level_during_burst(length, lam, mu)
    offered = lam * length
    acked = acknowledged(lam, mu, length)
    return BurstCase(
        data_id=data.id,
        nodes=nodes,
        drr=data.drr,
        destage_rate=_num(mu),
        limited_by=limited_by(data.drr, nodes),
        fills=fills,
        time_to_high_water_s=_opt(time_to_high_water(lam, mu)),
        tau_s=_opt(time_constant(lam, mu)),
        free_burst_s=_opt(free_burst(lam, mu)),
        host_rate_after=_num(mu if fills else lam),
        drain_from_full_s=_num(CACHE_GB / mu) if fills else None,
        peak_cache_gb=_num(x_end),
        drain_s=_num(x_end / mu),
        offered_gb=_num(offered),
        acknowledged_gb=_num(acked),
        acknowledged_hard_wall_gb=_num(acknowledged_hard_wall(lam, mu, length)),
        average_rate=_num(acked / length),
        shortfall_percent=_num(100.0 * (1.0 - acked / offered)),
        verdict=_verdict(lam, mu, length, nodes),
        series=_series(lam, mu, length, horizon),
    )


def simulate_burst(
    rate: float = DEFAULT_RATE_GB_S, length: float = DEFAULT_LENGTH_S
) -> WriteBurstResponse:
    """One burst against every data type, with both nodes and with one."""
    lam = float(rate)
    length = float(length)
    pairs = [(d, n) for n in (NODES, 1) for d in DATA_TYPES]
    drains = [
        level_during_burst(length, lam, destage_rate(d.drr, n)) / destage_rate(d.drr, n)
        for d, n in pairs
    ]
    horizon = length + max(max(drains), 0.1 * length)
    return WriteBurstResponse(
        title=TITLE,
        explain=list(EXPLAIN),
        caveat=CAVEAT,
        constants=CONSTANTS,
        data_types=DATA_TYPES,
        rates=RATES_GB_S,
        lengths=LENGTHS_S,
        rate=_num(lam),
        length_s=_num(length),
        cache_gb=CACHE_GB,
        high_water_gb=high_water(),
        horizon_s=_num(horizon),
        cases=[_case(d, n, lam, length, horizon) for d, n in pairs],
        sources=[_HWG],
    )
