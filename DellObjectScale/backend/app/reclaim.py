"""What deleting objects gives back (TI-130).

Objects share sealed chunks. A delete takes the object's entry out of the
index at once, but the bytes stay until their chunk is reclaimed. This module
is the arithmetic of that, on the engine's own bucket: 3,750,000 chunks of 32
objects, 640 TB raw.

A chunk is reclaimed in one of two ways (Dell's ObjectScale Technical FAQ):

* every object in it is dead, and its space is taken back; or
* the dead share reaches the merge threshold, and the live objects are copied
  into a new chunk so the old one can be taken back.

The threshold. Dell's ObjectScale Release Contents says 4.0 reduced the
default partial garbage collection threshold from 66.6 % of the chunk to
50 %, with a dynamic mechanism. 50 % is the default here; two thirds is kept
as the earlier figure. The Overview and Architecture paper gives the same
50 % rule for objects of 100 KB and more, and a stricter one for smaller
objects, which a 4 MB frame is not.

Two deletion patterns, the ends of a range:

``random``
    each object dies independently with probability ``p``, so the number dead
    in a chunk is Binomial(32, p). Expected values.
``oldest-first``
    the oldest share ``p`` of the objects dies, and objects written together
    share chunks, so whole chunks die; at most one chunk is part dead.

Not claimed: that a chunk holds exactly 32 whole 4 MB objects (the twin's
reading), that survivors are packed into full new chunks, the rate they are
copied at (illustrative), or anything about versioning and Object Lock, which
keep deleted objects alive and are assumed absent. The dynamic threshold and
the delay before collection starts are not modelled.

Pure: arithmetic only, no IO, no clock, no random numbers. The seeded
simulation that checks the closed forms lives in ``tests/test_reclaim.py``.
"""

from __future__ import annotations

from math import ceil, comb

from .anatomy import NODE_COUNT
from .engine import (
    CHUNK_MB,
    CODING_FRAGMENTS,
    DATA_FRAGMENTS,
    GROWN_OBJECTS,
    OBJECT_MB,
    sealed_chunks,
)
from .models import ReclaimResponse, ReclaimRow, ReclaimThreshold

OBJECTS_PER_CHUNK = CHUNK_MB // OBJECT_MB
MB_PER_TB = 1_000_000
SECONDS_PER_HOUR = 3_600

PATTERNS: tuple[str, ...] = ("random", "oldest-first")
FRACTIONS: tuple[float, ...] = (0.0, 0.25, 0.5, 0.75, 1.0)
DEFAULT_THRESHOLD = 0.5
FORMER_THRESHOLD = 2 / 3
THRESHOLDS: tuple[tuple[float, str], ...] = (
    (DEFAULT_THRESHOLD, "50 % dead: ObjectScale 4.0 and later"),
    (FORMER_THRESHOLD, "two thirds dead: before 4.0"),
)

#: MB/s of surviving objects each node copies for reclamation. Illustrative.
RECLAIM_MB_S_PER_NODE = 100
RECLAIM_RATE_NOTE = "illustrative; Dell publishes no reclamation copy rate"

NOTE = (
    "Dell documents the two ways a chunk is reclaimed and the 50 % default "
    "threshold from ObjectScale 4.0 (two thirds before). The figures are this "
    "twin's arithmetic: 32 whole 4 MB objects to a chunk, survivors packed "
    "into full new chunks, no versioning and no Object Lock, and a copy rate "
    "that is illustrative. ObjectScale also adjusts the threshold as it runs, "
    "and collection does not start the moment an object is deleted; neither "
    "is modelled. Real deletions fall between these two patterns."
)


def raw_tb_of_logical_mb(mb: float) -> float:
    """Raw terabytes that ``mb`` of logical data takes under 12+4."""
    return mb * (DATA_FRAGMENTS + CODING_FRAGMENTS) / DATA_FRAGMENTS / MB_PER_TB


def merge_at_dead(threshold: float, per_chunk: int = OBJECTS_PER_CHUNK) -> int:
    """The fewest dead objects at which a chunk is merged."""
    if not 0 < threshold <= 1:
        raise ValueError(f"reclaim threshold must be in (0, 1], not {threshold}")
    return ceil(per_chunk * threshold - 1e-9)


def dead_pmf(p: float, per_chunk: int = OBJECTS_PER_CHUNK) -> list[float]:
    """Share of chunks with 0, 1, ... ``per_chunk`` dead objects when each
    object dies independently with probability ``p``."""
    return [comb(per_chunk, k) * p**k * (1 - p) ** (per_chunk - k)
            for k in range(per_chunk + 1)]


def chunk_counts(p: float, pattern: str, objects: int = GROWN_OBJECTS) -> dict[int, float]:
    """Chunks by the number of dead objects in them."""
    if not 0 <= p <= 1:
        raise ValueError(f"fraction deleted must be in [0, 1], not {p}")
    chunks = sealed_chunks(objects)
    if pattern == "random":
        return {k: chunks * share for k, share in enumerate(dead_pmf(p))}
    if pattern == "oldest-first":
        full, rest = divmod(round(p * objects), OBJECTS_PER_CHUNK)
        counts = {OBJECTS_PER_CHUNK: float(full)}
        if rest:
            counts[rest] = 1.0
        counts[0] = float(chunks - full - (1 if rest else 0))
        return counts
    raise ValueError(f"unknown deletion pattern {pattern!r}; one of {PATTERNS}")


def reclaim(p: float, pattern: str, threshold: float = DEFAULT_THRESHOLD,
            objects: int = GROWN_OBJECTS,
            mb_s_per_node: float = RECLAIM_MB_S_PER_NODE) -> ReclaimRow:
    """One deletion, and what comes back from it."""
    need = merge_at_dead(threshold)
    counts = chunk_counts(p, pattern, objects)
    chunks = sealed_chunks(objects)
    n = OBJECTS_PER_CHUNK
    empty = counts.get(n, 0.0)
    merged = {k: c for k, c in counts.items() if need <= k < n}

    dead_freed = empty * n + sum(k * c for k, c in merged.items())
    copied_mb = sum((n - k) * c for k, c in merged.items()) * OBJECT_MB
    raw_tb = raw_tb_of_logical_mb(chunks * CHUNK_MB)
    freed = round(raw_tb_of_logical_mb(dead_freed * OBJECT_MB), 2)
    deleted = round(raw_tb_of_logical_mb(round(p * objects) * OBJECT_MB), 2)
    hours = copied_mb / (mb_s_per_node * NODE_COUNT) / SECONDS_PER_HOUR
    return ReclaimRow(
        fraction=p,
        pattern=pattern,
        threshold=round(threshold, 4),
        merge_at_dead=need,
        empty_share=empty / chunks,
        eligible_share=(empty + sum(merged.values())) / chunks,
        empty_chunks=round(empty),
        merged_chunks=round(sum(merged.values())),
        deleted_raw_tb=deleted,
        raw_freed_tb=freed,
        stuck_raw_tb=round(deleted - freed, 2),
        raw_held_tb=round(raw_tb - freed, 2),
        copied_tb=round(copied_mb / MB_PER_TB, 2),
        copy_hours=round(hours, 1),
        typical_dead=round(p * n),
    )


def reclaim_table() -> ReclaimResponse:
    """Every fraction, pattern and threshold the card offers."""
    chunks = sealed_chunks(GROWN_OBJECTS)
    return ReclaimResponse(
        objects_per_chunk=OBJECTS_PER_CHUNK,
        chunks=chunks,
        raw_tb=round(raw_tb_of_logical_mb(chunks * CHUNK_MB), 2),
        nodes=NODE_COUNT,
        mb_s_per_node=RECLAIM_MB_S_PER_NODE,
        rate_note=RECLAIM_RATE_NOTE,
        default_threshold=DEFAULT_THRESHOLD,
        thresholds=[
            ReclaimThreshold(value=round(t, 4), label=label,
                             merge_at_dead=merge_at_dead(t))
            for t, label in THRESHOLDS
        ],
        rows=[
            reclaim(p, pattern, t)
            for t, _label in THRESHOLDS
            for p in FRACTIONS
            for pattern in PATTERNS
        ],
        note=NOTE,
    )
