"""Traffic patterns on the eight-GPU full mesh: which of the 28 links each one
uses, and in which direction. Pure and deterministic, like the engine.

A GPU pair has one link, so a pattern's rate is how many of a GPU's seven
links it sends on. These are what the wiring allows. A real collective
library picks its own ring sets and need not reach them.

* ``pair``: GPU 1 and GPU 2 talking alone, both directions on their link.
* ``ring``: the usual ring all-reduce, one directed cycle round the eight.
* ``three-rings``: Walecki's split of K8 into three Hamiltonian cycles and a
  perfect matching; the three rings run both ways and the matching idles.
* ``seven-rings``: the 56 directed arcs split into seven directed Hamiltonian
  cycles (Tillson 1980: possible for every node count except 4 and 6), found
  by a search that tries arcs in a fixed order, so it always finds the same
  seven.

GPU numbers below are 0 to 7; region and link ids are 1 to 8.
"""

from __future__ import annotations

from .engine import GPU_FABRIC_GBPS, GPUS, LINKS_PER_GPU
from .models import LinkUse, TrafficPattern

N = len(GPUS)  # 8

Arc = tuple[int, int]


def cycle_arcs(order: tuple[int, ...]) -> list[Arc]:
    """The arcs of the cycle that visits ``order`` and returns to its start."""
    return [(a, order[(i + 1) % len(order)]) for i, a in enumerate(order)]


def walecki_cycles() -> list[tuple[int, ...]]:
    """Three edge-disjoint Hamiltonian cycles of K8: hold node 7 fixed and
    rotate a zig-zag path on the other seven three times."""
    zigzag = (0, 1, 6, 2, 5, 3, 4)
    return [(N - 1, *((v + turn) % (N - 1) for v in zigzag)) for turn in range(3)]


def directed_cycles() -> list[tuple[int, ...]]:
    """Seven directed Hamiltonian cycles that use each of the 56 arcs once.

    Depth-first with arcs tried in ascending order. Each cycle starts at node
    0, and cycle i leaves it for node i+1, which orders the seven and keeps
    the search from revisiting the same set in another order."""
    used: set[Arc] = set()
    cycles: list[list[int]] = []

    def extend(path: list[int]) -> bool:
        if len(path) == N:
            back = (path[-1], 0)
            if back in used:
                return False
            used.add(back)
            cycles.append(list(path))
            if len(cycles) == N - 1 or start_cycle():
                return True
            cycles.pop()
            used.discard(back)
            return False
        for node in range(1, N):
            arc = (path[-1], node)
            if node in path or arc in used:
                continue
            used.add(arc)
            if extend([*path, node]):
                return True
            used.discard(arc)
        return False

    def start_cycle() -> bool:
        first = (0, len(cycles) + 1)
        if first in used:
            return False
        used.add(first)
        if extend([0, first[1]]):
            return True
        used.discard(first)
        return False

    if not start_cycle():  # pragma: no cover - Tillson says it exists
        raise RuntimeError("no directed Hamiltonian decomposition found")
    return [tuple(c) for c in cycles]


def _pattern(pid: str, label: str, arcs: list[Arc]) -> TrafficPattern:
    taken = set(arcs)
    uses = [
        LinkUse(
            link_id=f"if-g{a + 1}-g{b + 1}",
            forward=(a, b) in taken,
            backward=(b, a) in taken,
        )
        for a in range(N)
        for b in range(a + 1, N)
        if (a, b) in taken or (b, a) in taken
    ]
    out_degree = max(sum(1 for a, _ in taken if a == node) for node in range(N))
    share = out_degree / LINKS_PER_GPU
    return TrafficPattern(
        id=pid,
        label=label,
        links_used=len(uses),
        arcs_used=len(taken),
        gpu_egress_share=share,
        # AMD's per-GPU figure counts both directions; half of it is one way.
        gpu_egress_gbps=round(share * GPU_FABRIC_GBPS / 2, 1),
        uses=uses,
    )


def _both_ways(arcs: list[Arc]) -> list[Arc]:
    return arcs + [(b, a) for a, b in arcs]


PATTERNS: list[TrafficPattern] = [
    _pattern("pair", "One pair", _both_ways([(0, 1)])),
    _pattern("ring", "One ring", cycle_arcs(tuple(range(N)))),
    _pattern(
        "three-rings",
        "Three rings",
        _both_ways([arc for c in walecki_cycles() for arc in cycle_arcs(c)]),
    ),
    _pattern(
        "seven-rings",
        "Seven directed rings",
        [arc for c in directed_cycles() for arc in cycle_arcs(c)],
    ),
]
