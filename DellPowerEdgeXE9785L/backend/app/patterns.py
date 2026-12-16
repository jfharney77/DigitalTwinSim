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

``tenant_split`` hands the node out as several jobs instead. A job of k GPUs
is counted as owning only the links among its members, k - 1 per GPU. That
assumes nothing relays a job's traffic through a GPU outside it (ROCm and
scheduler behaviour here was not read), and that no other lane allocation is
set for partitions (not read either). Its rates add both directions, like
``GPU_FABRIC_GBPS``; the patterns above count one way. It is bandwidth on
offer, not job speed.

GPU numbers below are 0 to 7; region and link ids are 1 to 8.
"""

from __future__ import annotations

from .engine import GPU_FABRIC_GBPS, GPUS, LINK_GBPS, LINKS_PER_GPU
from .leveling import L
from .models import LinkUse, TenantJob, TenantSplit, TrafficPattern

N = len(GPUS)  # 8

Arc = tuple[int, int]

#: The XE9680 twin's NVLink figure per GPU on its H100/H200 board, GB/s, both
#: directions (copied, not imported; a test keeps the two equal). NVIDIA's
#: Fabric Manager guide lists the default shared-NVSwitch partitions of an
#: H100/H200 board with all 18 NVLinks per GPU at 8, 4 and 2 GPUs, and none
#: for a GPU on its own.
SWITCHED_GBPS = 900.0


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


def _job(members: list[int]) -> TenantJob:
    size = len(members)
    return TenantJob(
        gpus=[f"gpu-g{g + 1}" for g in members],
        size=size,
        links_per_gpu=size - 1,
        gpu_gbps=round((size - 1) * LINK_GBPS, 1),
        share=(size - 1) / LINKS_PER_GPU,
        switched_share=1.0 if size > 1 else 0.0,
    )


def _assumption() -> str:
    return L(
        novice=(
            "This picture assumes a job's data never takes a detour through a "
            "chip that belongs to someone else. We did not check whether AMD's "
            "software can do that, or whether the cables can be shared out "
            "another way."
        ),
        plain=(
            "Assumed here: a job's traffic never passes through a GPU outside "
            "the job. Whether AMD's software or a job scheduler can relay it "
            "that way, or whether AMD can allot the lanes differently for a "
            "split node, was not checked."
        ),
        standard=(
            "Assumption: no traffic is relayed through a GPU outside the job. "
            "Whether ROCm libraries or a scheduler do that, and whether AMD "
            "offers another lane allocation for partitions, was not read."
        ),
        technical=(
            "Assumes direct xGMI only, no relay through non-member GPUs. ROCm "
            "and scheduler behaviour, and alternative partition lane maps, "
            "not read."
        ),
        expert="Assumes no relay via non-member GPUs; relay and lane maps not read.",
    )


def _caption(sizes: list[int], jobs: list[TenantJob], owned: int) -> str:
    total = len(GPUS) * LINKS_PER_GPU // 2
    idle = total - owned
    split = "+".join(str(s) for s in sizes)
    rates = " and ".join(
        dict.fromkeys(f"{j.gpu_gbps:,.1f} GB/s in a job of {j.size}" for j in jobs)
    )
    shares = " and ".join(
        dict.fromkeys(f"{j.links_per_gpu} of {LINKS_PER_GPU}" for j in jobs)
    )
    if idle == 0:
        return L(
            novice=(
                f"One job has all eight chips. All {total} cables are in use, "
                f"and each chip can move {rates}, counting both directions."
            ),
            plain=(
                f"One job on all eight GPUs owns all {total} links. Each GPU "
                f"gets {rates}, both directions added."
            ),
            standard=(
                f"Split {split}: the job owns all {total} links, so each GPU "
                f"has {shares} of its own links, {rates} (both directions "
                "added), the same total the seven directed rings reach."
            ),
            technical=(
                f"{split}: {total}/{total} links, {shares} per GPU, {rates} "
                "bidirectional."
            ),
            expert=f"{split}: full mesh, {rates} bidir.",
        )
    return L(
        novice=(
            f"The eight chips are shared out as {split}. A chip can only use "
            "the cables that run to other chips in its own job. So "
            f"{idle} of the {total} cables sit unused, and each chip can move "
            f"{rates}, counting both directions. With a switch in the middle, "
            "as in the XE9680, each chip would still have its whole connection."
        ),
        plain=(
            f"Shared out as {split}, a GPU can only use its links to GPUs in "
            f"the same job. {idle} of {total} links sit idle. Each GPU gets "
            f"{rates}, both directions added. On a switched board a job of two "
            "or more keeps each GPU's full connection."
        ),
        standard=(
            f"Split {split}: a job owns only the links among its members, so "
            f"{owned} of {total} carry a job and {idle} are idle. Each GPU "
            f"uses {shares} of its links, {rates} (both directions added). On "
            "the XE9680's switched board each GPU keeps 100% of its own port."
        ),
        technical=(
            f"{split}: {owned}/{total} links owned, {idle} idle; k-1 per GPU "
            f"({shares}), {rates} bidirectional. NVSwitch partitions keep the "
            "full port."
        ),
        expert=f"{split}: {owned}/{total} links, {rates} bidir; switched keeps 100%.",
    )


def tenant_split(sizes: list[int]) -> TenantSplit:
    """Hand GPUs out in order to jobs of ``sizes``: 1 and 2, then the next.
    On a full mesh which GPUs a job gets makes no difference to the counts."""
    if not sizes or min(sizes) < 1 or sum(sizes) > N:
        raise ValueError(f"job sizes must be positive and total at most {N}: {sizes}")
    jobs, first = [], 0
    for size in sizes:
        jobs.append(_job(list(range(first, first + size))))
        first += size
    owned = sum(j.size * j.links_per_gpu // 2 for j in jobs)
    return TenantSplit(
        id="split-" + "-".join(str(s) for s in sizes),
        label="+".join(str(s) for s in sizes),
        jobs=jobs,
        links_owned=owned,
        links_idle=N * LINKS_PER_GPU // 2 - owned,
        caption=_caption(sizes, jobs, owned),
    )


TENANT_SPLITS: list[TenantSplit] = [
    tenant_split(sizes) for sizes in ([8], [4, 4], [4, 2, 2], [2, 2, 2, 2])
]

TENANT_ASSUMPTION = _assumption()
