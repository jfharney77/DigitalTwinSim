"""An exact answer to "how few servers can hold this fleet?", for tests.

Not app code and not imported by it. It shares nothing with the engine: it is
handed plain tuples (what one empty server offers, and each workload type's
demand and count) and returns the true minimum number of servers.

Method. A *pattern* is a way to fill one server: how many workloads of each
type it holds, within every limit. Every feasible pattern is listed. Then a
memoised search finds the fewest patterns that together hold the whole fleet:
some server must hold a workload of the first type still waiting, so only the
patterns containing one are tried, and only those to which nothing still
waiting could be added (a fuller server never needs more servers afterwards).

The fleets this twin ships have two workload types and at most 32 workloads,
so the search is instant. A fleet with many types makes the pattern list grow
quickly; past ``MAX_PATTERNS`` or ``MAX_STATES`` the search raises ``TooLarge``
and the caller skips with a message rather than slowing the suite down.
"""

from __future__ import annotations

from functools import lru_cache

MAX_PATTERNS = 20_000
MAX_STATES = 200_000


class TooLarge(Exception):
    """The fleet has too many workload types for the pattern search."""


def patterns(capacity: tuple[int, ...], demands: list[tuple[int, ...]],
             counts: list[int]) -> list[tuple[int, ...]]:
    """Every non-empty way to fill one server, as a count per type."""
    found: list[tuple[int, ...]] = []

    def grow(i: int, held: list[int], free: tuple[int, ...]) -> None:
        if i == len(demands):
            if any(held):
                found.append(tuple(held))
                if len(found) > MAX_PATTERNS:
                    raise TooLarge(f"more than {MAX_PATTERNS} patterns")
            return
        k = 0
        room = free
        while True:
            grow(i + 1, held + [k], room)
            k += 1
            if k > counts[i]:
                return
            room = tuple(f - d for f, d in zip(room, demands[i]))
            if min(room) < 0:
                return

    grow(0, [], capacity)
    return found


def fewest_servers(capacity: tuple[int, ...],
                   types: list[tuple[tuple[int, ...], int]]) -> int:
    """The minimum number of servers of ``capacity`` that hold every workload.

    ``types`` is a list of (demand, count); a demand has one number per
    resource, in the same order as ``capacity``. Workloads that fit no empty
    server are the caller's to leave out."""
    merged: dict[tuple[int, ...], int] = {}
    for demand, count in types:
        if count:
            merged[tuple(demand)] = merged.get(tuple(demand), 0) + count
    demands = sorted(merged, reverse=True)
    counts = [merged[d] for d in demands]
    for d in demands:
        if any(x > c for x, c in zip(d, capacity)):
            raise ValueError(f"a workload asking {d} fits no server offering {capacity}")
    if not demands:
        return 0
    every = patterns(tuple(capacity), demands, counts)
    seen = 0

    def maximal(p: tuple[int, ...], left: tuple[int, ...]) -> bool:
        free = [c - sum(p[i] * demands[i][r] for i in range(len(p)))
                for r, c in enumerate(capacity)]
        return not any(
            left[i] > p[i] and all(demands[i][r] <= free[r] for r in range(len(free)))
            for i in range(len(p))
        )

    @lru_cache(maxsize=None)
    def best(left: tuple[int, ...]) -> int:
        nonlocal seen
        seen += 1
        if seen > MAX_STATES:
            raise TooLarge(f"more than {MAX_STATES} search states")
        if not any(left):
            return 0
        first = next(i for i, n in enumerate(left) if n)
        fewest = sum(left)  # one workload per server always works
        for p in every:
            if p[first] == 0 or any(a > b for a, b in zip(p, left)):
                continue
            if not maximal(p, left):
                continue
            fewest = min(fewest, 1 + best(tuple(b - a for a, b in zip(p, left))))
        return fewest

    return best(tuple(counts))


def brute_force(capacity: tuple[int, ...], items: list[tuple[int, ...]]) -> int:
    """The same minimum by trying every assignment of items to servers. Only
    for a handful of items: it is what checks ``fewest_servers`` itself."""
    best = len(items)
    loads: list[list[int]] = []

    def place(i: int) -> None:
        nonlocal best
        if len(loads) >= best:
            return
        if i == len(items):
            best = len(loads)
            return
        for load in loads:
            if all(l + d <= c for l, d, c in zip(load, items[i], capacity)):
                for r, d in enumerate(items[i]):
                    load[r] += d
                place(i + 1)
                for r, d in enumerate(items[i]):
                    load[r] -= d
        loads.append(list(items[i]))
        place(i + 1)
        loads.pop()

    place(0)
    return best if items else 0
