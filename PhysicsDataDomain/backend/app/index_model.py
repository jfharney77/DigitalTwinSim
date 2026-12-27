"""The fingerprint index from first principles (DCI-053).

Pure functions for the three things that decide how many disk reads one
incoming chunk costs a Data Domain, as published by Zhu, Li and Patterson
(USENIX FAST 2008): the Summary Vector (a Bloom filter in RAM), Locality
Preserved Caching (container metadata fetched a container at a time) and the
Stream-Informed Segment Layout (new segments written in stream order). The
derivation, its checks and its limits are in ``PhysicsDataDomain/MODEL.md``;
``tests/test_index_model.py`` holds the checks against a seeded simulation.

Nothing here knows about appliances, scenarios or days. No I/O, no clock, no
randomness: ``math`` is the only import.

Symbols, as in MODEL.md:

* ``S`` chunk (segment) size in bytes; ``K`` chunks per container; ``s``
  chunks per change region; ``r = K / s`` regions per container.
* ``c`` the fraction of regions rewritten per day; ``n`` the number of
  incremental backups since the full the image descends from.
* ``m`` LPC misses per duplicate chunk; ``f`` the Summary Vector's
  false-positive rate; ``L`` random disk reads per incoming chunk.
"""

from __future__ import annotations

import math
from typing import Iterable, Sequence

#: Disk reads when a duplicate chunk misses the cache: one for the on-disk
#: index (to find its container) and one for that container's metadata
#: section (FAST 2008, Table 4 caption and section 4.4).
READS_PER_MISS = 2.0


# --- The Summary Vector ------------------------------------------------------

def bloom_fpr(bits_per_item: float, hashes: float | None = None) -> float:
    """False-positive rate of a Bloom filter holding ``n`` items in ``m`` bits.

    ``bits_per_item`` is ``m / n``. With ``hashes`` given, this is the
    standard estimate ``(1 − e^(−k·n/m))^k`` (FAST 2008 section 4.1, after
    Fan et al. 1998). With ``hashes`` omitted the filter is taken to use the
    best real-valued ``k = (m/n)·ln 2``, which gives ``(1/2)^k`` =
    ``0.6185^(m/n)``, the lowest rate any ``k`` can reach at that size.
    """
    if bits_per_item <= 0:
        return 1.0
    if hashes is None:
        return math.exp(-bits_per_item * math.log(2.0) ** 2)
    if hashes <= 0:
        return 1.0
    return (1.0 - math.exp(-hashes / bits_per_item)) ** hashes


# --- The cache miss rate from the age of the data -----------------------------

def _touched(live: float, regions_per_container: float) -> float:
    """Probability a container holds at least one live region, when each of
    its ``r`` regions is live independently with probability ``live``."""
    live = min(1.0, max(0.0, live))
    return 1.0 - (1.0 - live) ** regions_per_container


def miss_rate_inf(c: float, n: int, K: float, s: float) -> float:
    """LPC misses per duplicate chunk with a cache large enough that every
    container is loaded at most once per backup.

    The image is a full followed by ``n`` incrementals (today's is the
    ``n``-th), each rewriting a fraction ``c`` of the regions. A segment
    written ``k`` days ago holds ``c·N`` chunks of which ``(1 − c)^k`` are
    still what today's stream contains; the full holds ``N`` of which
    ``(1 − c)^n`` survive. Containers touched, over duplicate chunks.
    """
    if n < 1 or c >= 1.0:
        return 0.0
    r = K / s
    touched = _touched((1.0 - c) ** n, r) / K
    for k in range(1, n):
        touched += (c / K) * _touched((1.0 - c) ** k, r)
    return touched / (1.0 - c)


def miss_rate_single(c: float, n: int, K: float, s: float) -> float:
    """The same quantity with a cache of one container: an upper
    approximation, about 10% above the simulation (MODEL.md section 4).

    A miss happens at every break in stored adjacency. Two stream-adjacent
    duplicate regions are stored next to each other only if they were last
    written on the same day, which has probability ``pi``; the mean stored
    extent is then ``E`` chunks, and a miss also happens at each container
    boundary inside an extent.
    """
    if n < 1 or c >= 1.0:
        return 0.0
    base = (1.0 - c) ** (2 * (n - 1))
    pi = c * (1.0 - base) / (2.0 - c) + base
    breaks = 1.0 - (1.0 - c) * pi
    if breaks <= 0.0:
        return 1.0 / K  # nothing ever changed: one unbroken extent
    extent = s / breaks
    return 1.0 / extent + (1.0 - 1.0 / extent) / K


def _classes(c: float, n: int) -> list[tuple[float, float]]:
    """(share of today's duplicate regions, live fraction of the segment)
    for the full and each earlier incremental."""
    out = [((1.0 - c) ** (n - 1), (1.0 - c) ** n)]
    for k in range(1, n):
        out.append((c * (1.0 - c) ** (k - 1), (1.0 - c) ** k))
    return out


def miss_rate_finite(c: float, n: int, K: float, s: float, containers: float) -> float:
    """LPC misses per duplicate chunk with an LRU cache of ``containers``.

    The characteristic-time (Che) approximation for LRU: a container stays
    cached for ``T`` stream regions, where ``T`` is the span in which the
    stream touches ``containers`` distinct containers. Within an age class
    with stream share ``q``, the next live region is in a new container with
    probability ``u`` (a certain miss); otherwise it is the same container,
    which has been evicted if the gap exceeded ``T``, probability
    ``(1 − q)^T``. Tends to :func:`miss_rate_inf` as the cache grows. Within
    10% of the seeded simulation for caches of 8 containers and more
    (``tests/test_index_model.py``).
    """
    if n < 1 or c >= 1.0:
        return 0.0
    if containers <= 0:
        return 1.0 / s
    r = K / s
    classes = []
    for q, live in _classes(c, n):
        u = min(1.0, _touched(live, r) / (r * live)) if live > 0 else 1.0
        classes.append((q, u))

    def distinct(span: float) -> float:
        total = 0.0
        for q, u in classes:
            seen = 1.0 - (1.0 - q) ** span
            total += seen * (1.0 - u) + q * span * u
        return total

    lo, hi = 0.0, 1e12
    if distinct(hi) <= containers:
        span = hi
    else:
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            if distinct(mid) > containers:
                hi = mid
            else:
                lo = mid
        span = lo
    per_region = sum(q * (u + (1.0 - u) * (1.0 - q) ** span) for q, u in classes)
    return per_region / s


def segment_miss_rate(
    segments: Iterable[Sequence[float]], s: float,
) -> tuple[float, float]:
    """The large-cache miss rate for any history, not only a constant ``c``.

    ``segments`` is one ``(size, live, K)`` per log segment: its size and the
    part of it today's stream still contains, both as fractions of the image,
    and the chunks per container it was packed at. Returns ``(m, duplicate
    share of today's stream)``. With a constant change rate this is
    :func:`miss_rate_inf` exactly (asserted in the tests).
    """
    containers = 0.0
    duplicates = 0.0
    for size, live, K in segments:
        if size <= 0.0 or live <= 0.0 or K <= 0.0:
            continue
        containers += (size / K) * _touched(live / size, K / s)
        duplicates += live
    if duplicates <= 0.0:
        return 0.0, 0.0
    return containers / duplicates, duplicates


# --- Disk reads per chunk, and the three ceilings ------------------------------

def io_per_chunk(novel_fraction: float, fpr: float, miss_rate: float) -> float:
    """Expected random disk reads per incoming chunk.

    The order of checks is FAST 2008 section 4.4: segment cache, then Summary
    Vector, then the on-disk index. A novel chunk misses the cache and costs
    one wasted index read only when the vector falsely says "maybe". A
    duplicate that misses the cache costs the index read plus the container
    metadata read that refills the cache.
    """
    nu = min(1.0, max(0.0, novel_fraction))
    return nu * fpr + (1.0 - nu) * READS_PER_MISS * miss_rate


def ingest_ceilings(
    *,
    reads_per_chunk: float,
    chunk_bytes: float,
    random_iops: float,
    seq_write_bytes_per_s: float,
    novel_physical_per_logical: float,
    cpu_bytes_per_s: float,
) -> tuple[float | None, float | None, float, str, float]:
    """Logical ingest in bytes per second, and which of three ceilings set it.

    * disk: ``Q · S / L``, the random-read budget spent on lookups.
    * write: sequential write rate over the physical bytes each logical
      byte adds.
    * cpu: the appliance's own ceiling on logical throughput.

    Returns ``(disk, write, cpu, limit, rate)``; a ceiling that does not
    exist today (no lookups reach disk, nothing novel to write) is ``None``.
    Ties go to the earlier name in ``disk, write, cpu``.
    """
    disk = (
        random_iops * chunk_bytes / reads_per_chunk if reads_per_chunk > 0 else None
    )
    write = (
        seq_write_bytes_per_s / novel_physical_per_logical
        if novel_physical_per_logical > 0 else None
    )
    # A vanishing denominator is a ceiling that does not exist, not infinity.
    if disk is not None and not math.isfinite(disk):
        disk = None
    if write is not None and not math.isfinite(write):
        write = None
    limit, rate = "cpu", cpu_bytes_per_s
    for name, ceiling in (("write", write), ("disk", disk)):
        if ceiling is not None and ceiling <= rate:
            limit, rate = name, ceiling
    return disk, write, cpu_bytes_per_s, limit, rate


# --- Restore (TI-091) ----------------------------------------------------------

def restore_ceiling(
    containers_per_chunk: float,
    *,
    chunk_bytes: float,
    container_bytes: float,
    data_drives: int,
    random_iops: float,
    seq_read_bytes_per_s: float,
    cpu_bytes_per_s: float,
) -> tuple[float, float, float | None, float]:
    """Logical restore speed for a backup spread over its containers.

    A restore reads every chunk of the chosen backup, so
    ``containers_per_chunk`` is taken over all live image chunks, not only
    over today's duplicates. Each container is loaded once: one seek
    (``1 / random_iops``) plus its transfer. Every data drive is assumed to
    be loading containers all the time, and nothing is read ahead, kept in a
    cache or copied forward by cleaning. ``cpu_bytes_per_s`` caps the result.

    Returns ``(loads per second, logical bytes per load, disk ceiling,
    rate)``; the disk ceiling is ``None`` when nothing is stored to read.
    """
    if containers_per_chunk <= 0 or random_iops <= 0 or data_drives <= 0:
        return 0.0, 0.0, None, cpu_bytes_per_s
    seconds_per_load = 1.0 / random_iops + container_bytes / seq_read_bytes_per_s
    loads_per_s = data_drives / seconds_per_load
    bytes_per_load = chunk_bytes / containers_per_chunk
    disk = loads_per_s * bytes_per_load
    return loads_per_s, bytes_per_load, disk, min(disk, cpu_bytes_per_s)
