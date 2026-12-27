"""The ME5's SSD read cache as arithmetic (DCI-094).

Pure module, same rule as ``engine.py``: no IO, no clock, no randomness.

The hot volume is ``N`` pages, and page ``i`` (by popularity rank) is read
with probability ``p_i`` proportional to ``i^(-alpha)``: a Zipf law, with
``alpha`` the skew. An LRU cache of ``C`` pages then hits with Che's
approximation (Che, Tung and Wang 2002): find the characteristic time ``T``
that solves

    sum_i (1 - exp(-p_i T)) = C

and the hit ratio is

    h = sum_i p_i (1 - exp(-p_i T)).

The sums run over rank buckets: the first ``EXACT_RANKS`` ranks one by one,
then log-spaced buckets whose ranks share one probability (the bucket's mean,
from the midpoint integral of ``x^(-alpha)``). With a bucket ratio of 1.02
the bucketing moves a hit ratio by about 2e-6 against the rank-by-rank sum
(checked at 4.77 million pages), far less than the approximation's own
error, and a hot volume of millions of pages costs a few hundred terms.

Two things here are this model's choices, not Dell's: that the cache keeps
whole virtual pages (Dell states the 4 MiB page; its read-cache pages say only
that "hot" pages are cached) and that it behaves like LRU. Dell publishes no
promotion rule, so the warm-up after a flush is a best case: the hottest pages
arrive first, at the promotion budget.
"""

from __future__ import annotations

import math

# A bucket: (number of ranks in it, probability of each of them).
Bucket = tuple[float, float]

EXACT_RANKS = 100
BUCKET_RATIO = 1.02

TB = 1e12
MIB = 1024.0 * 1024.0


def pages_in(tb: float, page_mib: float) -> int:
    """Whole pages of ``page_mib`` MiB in ``tb`` decimal terabytes."""
    return int(tb * TB / (page_mib * MIB))


def _power_sum(a: int, b: int, alpha: float) -> float:
    """sum of i^(-alpha) for i in [a, b], by the midpoint integral.

    Exact enough for a >= EXACT_RANKS (relative error of order
    alpha·(alpha+1)/(24 a²) per term)."""
    lo, hi = a - 0.5, b + 0.5
    if abs(alpha - 1.0) < 1e-12:
        return math.log(hi / lo)
    e = 1.0 - alpha
    return (hi ** e - lo ** e) / e


def zipf_buckets(n: int, alpha: float) -> list[Bucket]:
    """The popularity of ``n`` pages under Zipf(alpha), as rank buckets.

    The probabilities, each weighted by its bucket's count, sum to 1."""
    if n < 1:
        raise ValueError(f"need at least one page, got {n}")
    raw: list[tuple[float, float]] = []
    head = min(n, EXACT_RANKS)
    for i in range(1, head + 1):
        raw.append((1.0, float(i) ** (-alpha)))
    a = head + 1
    while a <= n:
        b = min(n, max(a, int(a * BUCKET_RATIO)))
        m = b - a + 1
        raw.append((float(m), _power_sum(a, b, alpha) / m))
        a = b + 1
    total = sum(m * w for m, w in raw)
    return [(m, w / total) for m, w in raw]


def occupancy(buckets: list[Bucket], t: float) -> float:
    """Expected pages in the cache at characteristic time ``t``."""
    return sum(m * -math.expm1(-p * t) for m, p in buckets)


def hit_ratio_at(buckets: list[Bucket], t: float) -> float:
    return sum(m * p * -math.expm1(-p * t) for m, p in buckets)


def characteristic_time(buckets: list[Bucket], cache_pages: float) -> float:
    """Che's T for a cache of ``cache_pages``: occupancy(T) = cache_pages.

    Occupancy rises monotonically from 0 to N, so the root is unique. A
    bracket is grown on a log scale, then Newton's method on log T runs
    inside it (a step that leaves the bracket bisects instead) until the
    occupancy matches to 1e-12 relative."""
    n = sum(m for m, _ in buckets)
    if not 0 < cache_pages < n:
        raise ValueError(f"cache of {cache_pages} pages in a volume of {n}")
    lo, hi = 1.0, 1.0
    while occupancy(buckets, lo) > cache_pages:
        lo /= 4.0
    while occupancy(buckets, hi) < cache_pages:
        hi *= 4.0
    llo, lhi = math.log(lo), math.log(hi)
    u = 0.5 * (llo + lhi)
    for _ in range(200):
        t = math.exp(u)
        f = 0.0
        df = 0.0
        for m, p in buckets:
            e = math.exp(-p * t)
            f += m * (1.0 - e)
            df += m * p * t * e
        f -= cache_pages
        if abs(f) <= 1e-12 * cache_pages:
            return t
        if f < 0:
            llo = u
        else:
            lhi = u
        step = u - f / df if df > 0 else 0.5 * (llo + lhi)
        u = step if llo < step < lhi else 0.5 * (llo + lhi)
        if lhi - llo < 1e-15:
            break
    return math.exp(u)


def che_hit_ratio(buckets: list[Bucket], cache_pages: float) -> tuple[float, float]:
    """(hit ratio, characteristic time) of an LRU cache of ``cache_pages``.

    An empty cache hits nothing; a cache as big as the volume hits all."""
    n = sum(m for m, _ in buckets)
    if cache_pages <= 0:
        return 0.0, 0.0
    if cache_pages >= n:
        return 1.0, math.inf
    t = characteristic_time(buckets, cache_pages)
    return hit_ratio_at(buckets, t), t


def warm_cache_pages(
    t_since_flush_s: float, budget_bps: float, page_bytes: float, cap_pages: float,
) -> float:
    """Pages back in the cache ``t`` seconds after it was emptied, best case.

    The cache refills only by promotion, at most ``budget / page`` pages a
    second; the bound takes every one of them to be the next hottest page."""
    if t_since_flush_s <= 0:
        return 0.0
    return min(cap_pages, budget_bps * t_since_flush_s / page_bytes)


def fill_seconds(cap_pages: float, budget_bps: float, page_bytes: float) -> float:
    """The shortest time to fill an empty cache at the promotion budget."""
    return cap_pages * page_bytes / budget_bps
