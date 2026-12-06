"""A seeded discrete simulation of the Locality Preserved Cache (test-only).

The closed forms in ``app/index_model.py`` are checked against this, never the
other way round. It builds the log the Stream-Informed Segment Layout would
write, region by region, and replays the last day's duplicate stream through
an exact LRU cache of whole containers.

Randomness is allowed here because this is a test helper: the engine and the
model module import nothing from it.
"""

from __future__ import annotations

import random
from collections import OrderedDict


def simulate_miss_rates(
    c: float, n: int, K: int, s: int, caches: list[int | None],
    regions: int = 20000, seed: int = 7,
) -> dict[int | None, float]:
    """LPC misses per duplicate chunk on the ``n``-th incremental.

    ``regions`` regions of ``s`` chunks; a full on day 0 written in stream
    order; each later day every region is rewritten with probability ``c`` and
    the rewritten regions are appended to the log in stream order, each day
    starting a new container. ``caches`` lists LRU sizes in containers
    (``None`` for unbounded).
    """
    rng = random.Random(seed)
    loc = [i * s for i in range(regions)]
    head = regions * s
    for day in range(1, n + 1):
        head = -(-head // K) * K
        changed = [rng.random() < c for _ in range(regions)]
        if day == n:
            dups = [i for i in range(regions) if not changed[i]]
            out: dict[int | None, float] = {}
            for size in caches:
                cache: OrderedDict[int, bool] = OrderedDict()
                misses = 0
                for i in dups:
                    for cont in range(loc[i] // K, (loc[i] + s - 1) // K + 1):
                        if cont in cache:
                            cache.move_to_end(cont)
                        else:
                            misses += 1
                            cache[cont] = True
                            if size is not None and len(cache) > size:
                                cache.popitem(last=False)
                out[size] = misses / (len(dups) * s)
            return out
        for i in range(regions):
            if changed[i]:
                loc[i] = head
                head += s
    raise ValueError("n must be at least 1")
