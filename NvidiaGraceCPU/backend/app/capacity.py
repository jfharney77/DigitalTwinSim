"""Usable cores against memory per core (TI-126, ``GET /api/capacity``).

The rack result (33 Grace nodes against 27) assumes every core can be given
work. A job that needs ``g`` GB for each core can use only
``min(144, floor(node GB / g))`` of a node's cores. A Grace node's GB is fixed
when the module is ordered; the slotted comparison node can be ordered with
more, at a cost in watts that lowers its node count.

Pure: node counts come from the engine's ``nodes_within_budget``, and the trace
is not touched. Sourced (NVIDIA): 144 cores, the 240 / 480 / 960 GB options and
their bandwidth. Estimates: a Grace node draws the same watts at all three
sizes, and the watts per added DIMM GB. The DIMM node is the twin's yardstick,
not a product, and its rack rests on NVIDIA's one-fifth memory power claim.

Cores per node are whole: the division is floored, and it is done in exact
fractions so that a hand check matches.
"""

from __future__ import annotations

from fractions import Fraction

from twinkit.models import CamelModel

from .engine import (
    BUDGET_WATTS,
    CF_DIMM_GB,
    CF_DIMM_SLOTS,
    CF_NODE_WATTS,
    CORES,
    MEMORY_GB,
    NODE_WATTS,
    nodes_within_budget,
)
from .leveling import L

#: NVIDIA's product page: GB on the Superchip -> listed bandwidth, up to, GB/s.
GRACE_BANDWIDTH_GBPS = {240: 1024, 480: 1024, 960: 768}
GRACE_OPTIONS_GB = tuple(GRACE_BANDWIDTH_GBPS)
#: GB fitted in the trace's comparison node (twenty 24 GB modules). Its memory
#: watts are already in the ledger, so only GB above this are charged.
DIMM_BASE_GB = CF_DIMM_SLOTS * CF_DIMM_GB
#: Default for the comparison node: the same twenty slots with 48 GB modules.
DIMM_FITTED_GB = 2 * DIMM_BASE_GB
WATTS_PER_ADDED_GB = 0.0
#: The job sizes drawn, in tenths of a GB per core.
G_TENTHS = range(5, 121)


class CapacityOption(CamelModel):
    """One Grace memory size, filled into the budget."""

    gb: int
    bandwidth_gbps: int
    nodes: int
    cores_at_most: int
    #: Every core is usable up to this many GB a core (node GB / 144).
    full_up_to: float
    #: The rack first has fewer usable cores than the DIMM rack above this many
    #: GB a core. None when it never does.
    crossover_gb_per_core: float | None


class DimmRack(CamelModel):
    gb: int
    watts_per_added_gb: float
    node_watts: float
    nodes: int
    cores_at_most: int
    full_up_to: float


class CapacityRow(CamelModel):
    gb_per_core: float
    #: Usable rack cores, one for each entry of ``options`` in order.
    grace: list[int]
    dimm: int


class CapacityResponse(CamelModel):
    budget_watts: int
    cores_per_node: int
    default_gb: int
    grace_node_watts: int
    title: str
    intro: str
    verdict: str
    rounding_note: str
    bandwidth_note: str
    options: list[CapacityOption]
    dimm: DimmRack
    rows: list[CapacityRow]
    estimates: list[str]


def usable_cores(node_gb: int, gb_per_core: float | Fraction) -> int:
    """Cores of one node that can each be given ``gb_per_core`` GB."""
    g = gb_per_core if isinstance(gb_per_core, Fraction) else Fraction(str(gb_per_core))
    if g <= 0:
        raise ValueError("gb_per_core must be positive")
    return min(CORES, int(Fraction(node_gb) / g))


def rack_cores(gb_per_core: float | Fraction, node_gb: int, nodes: int) -> int:
    """Usable cores of a rack of ``nodes`` identical nodes."""
    return nodes * usable_cores(node_gb, gb_per_core)


def dimm_node_milliwatts(fitted_gb: int, watts_per_added_gb: float) -> int:
    """The comparison node at full load with ``fitted_gb`` in its slots."""
    added = max(fitted_gb - DIMM_BASE_GB, 0)
    return CF_NODE_WATTS * 1000 + round(watts_per_added_gb * 1000) * added


def dimm_nodes(fitted_gb: int, watts_per_added_gb: float) -> int:
    return nodes_within_budget(
        BUDGET_WATTS * 1000, dimm_node_milliwatts(fitted_gb, watts_per_added_gb)
    )


GRACE_NODES = nodes_within_budget(BUDGET_WATTS, NODE_WATTS)


def crossover(grace_gb: int, grace_nodes: int, dimm_gb: int, cf_nodes: int) -> Fraction | None:
    """The job size, in GB a core, above which the Grace rack first has fewer
    usable cores than the DIMM rack. None if it never does.

    Both curves are steps that change only at ``node GB / k`` for a whole
    number of cores ``k``, and hold their value up to and including the next
    such point, so testing each of those points is exact."""
    points = sorted(
        {Fraction(gb, k) for gb in (grace_gb, dimm_gb) for k in range(1, CORES + 1)}
    )
    below = Fraction(0)
    for point in points:
        if rack_cores(point, grace_gb, grace_nodes) < rack_cores(point, dimm_gb, cf_nodes):
            return below
        below = point
    return None


def _intro() -> str:
    return L(
        standard="The rack's 33 nodes against 27 count cores, and a core is only "
        "usable if the job can be given its memory. A Grace node's memory is "
        "fixed when the module is ordered. The slotted node can be ordered with "
        "more. Set how much memory each core of your job needs.",
        novice=(
            "A core is one of the workers inside a processor. Each one needs "
            "somewhere to keep the data it is working on, which is its share "
            "of the server's memory. If a program needs a lot of memory for "
            "each worker, the memory runs out while some workers still have "
            "nothing to do. A Grace server's memory is chosen when it is "
            "bought and can never be added to. The comparison server, with "
            "memory on plug-in sticks, can be given more. Choose how many "
            "gigabytes each worker of your program needs and see how many "
            "workers each rack can keep busy."
        ),
        expert=(
            "Usable cores per node = min(144, floor(GB / g)). Grace GB fixed at "
            "order; DIMM GB chosen. Set g."
        ),
    )


def _verdict(cf_gb: int, cf_nodes: int, watts_per_gb: float, cross: Fraction | None) -> str:
    full = f"{MEMORY_GB / CORES:.2f}"
    dimm = f"a DIMM rack of {cf_nodes} nodes with {cf_gb:,} GB each"
    if cross is None:
        return L(
            standard=f"In this model the {MEMORY_GB} GB Grace rack never has fewer "
            f"usable cores than {dimm}. Its own nodes can use every core up to "
            f"{full} GB a core.",
            novice=(
                f"In this simulation the Grace rack with {MEMORY_GB} GB in each "
                f"server never keeps fewer workers busy than {dimm}, however "
                "much memory each worker needs. A Grace server keeps all of "
                f"its workers busy as long as each needs no more than {full} GB."
            ),
            expert=f"{MEMORY_GB} GB Grace never behind {cf_nodes} x {cf_gb:,} GB DIMM; full to {full} GB/core.",
        )
    at = f"{float(cross):.2f}"
    return L(
        standard=f"In this model the {MEMORY_GB} GB Grace rack keeps at least as many "
        f"usable cores as {dimm} up to {at} GB a core. Above that it first falls "
        f"behind: the {GRACE_NODES - cf_nodes} extra nodes stop making up for the "
        "memory each node cannot be given.",
        novice=(
            f"In this simulation the Grace rack with {MEMORY_GB} GB in each "
            f"server keeps at least as many workers busy as {dimm}, as long as "
            f"each worker needs no more than {at} GB of memory. Above that it "
            "first falls behind. It has more servers, but their memory cannot "
            "be added to, so more and more of their workers sit idle."
        ),
        expert=(
            f"{MEMORY_GB} GB Grace >= {cf_nodes} x {cf_gb:,} GB DIMM to {at} GB/core; "
            "behind above it (in this model)."
        ),
    )


def capacity(
    dimm_gb: int = DIMM_FITTED_GB, watts_per_added_gb: float = WATTS_PER_ADDED_GB
) -> CapacityResponse:
    cf_nodes = dimm_nodes(dimm_gb, watts_per_added_gb)
    options = []
    for gb in GRACE_OPTIONS_GB:
        cross = crossover(gb, GRACE_NODES, dimm_gb, cf_nodes)
        options.append(
            CapacityOption(
                gb=gb,
                bandwidth_gbps=GRACE_BANDWIDTH_GBPS[gb],
                nodes=GRACE_NODES,
                cores_at_most=GRACE_NODES * CORES,
                full_up_to=round(gb / CORES, 3),
                crossover_gb_per_core=None if cross is None else round(float(cross), 3),
            )
        )
    rows = [
        CapacityRow(
            gb_per_core=t / 10,
            grace=[rack_cores(Fraction(t, 10), gb, GRACE_NODES) for gb in GRACE_OPTIONS_GB],
            dimm=rack_cores(Fraction(t, 10), dimm_gb, cf_nodes),
        )
        for t in G_TENTHS
    ]
    return CapacityResponse(
        budget_watts=BUDGET_WATTS,
        cores_per_node=CORES,
        default_gb=MEMORY_GB,
        grace_node_watts=NODE_WATTS,
        title=L(
            standard="Memory per core: when the extra nodes stop helping",
            novice="How much memory each worker needs, and which rack keeps more busy",
            expert="Usable cores vs GB/core",
        ),
        intro=_intro(),
        verdict=_verdict(
            dimm_gb, cf_nodes, watts_per_added_gb,
            crossover(MEMORY_GB, GRACE_NODES, dimm_gb, cf_nodes),
        ),
        rounding_note=L(
            standard="Cores per node are whole: node GB divided by GB per core, "
            "rounded down, and never more than 144.",
            novice=(
                "A worker either gets all the memory it needs or it does not "
                "run. So the number of busy workers in a server is its memory "
                "divided by what each needs, rounded down, and it can never be "
                "more than the 144 the server has."
            ),
            expert="floor(GB / g), capped at 144.",
        ),
        bandwidth_note=L(
            standard="This counts cores only. NVIDIA lists the 960 GB module at up "
            "to 768 GB/s against 1,024 for the smaller sizes, so its extra "
            "capacity costs memory speed that the chart does not show.",
            novice=(
                "The chart only counts workers that have enough memory. It does "
                "not show how fast the memory is. NVIDIA lists the 960 GB "
                "Grace module as moving at most 768 gigabytes a second, and the "
                "smaller ones 1,024, so the biggest one holds more but is slower."
            ),
            expert="Cores only; 960 GB: up to 768 GB/s vs 1,024 (NVIDIA).",
        ),
        options=options,
        dimm=DimmRack(
            gb=dimm_gb,
            watts_per_added_gb=watts_per_added_gb,
            node_watts=dimm_node_milliwatts(dimm_gb, watts_per_added_gb) / 1000,
            nodes=cf_nodes,
            cores_at_most=cf_nodes * CORES,
            full_up_to=round(dimm_gb / CORES, 3),
        ),
        rows=rows,
        estimates=[
            f"A Grace node draws {NODE_WATTS} W with 240, 480 or 960 GB (estimate; "
            "NVIDIA publishes one figure for the module).",
            f"Watts per DIMM GB added above {DIMM_BASE_GB} GB: your setting "
            "(estimate; no figure read).",
            f"{BUDGET_WATTS:,} W rack budget and the DIMM module sizes (illustrative).",
            "The DIMM node is this twin's yardstick, not a product. Its rack rests "
            "on NVIDIA's one-fifth memory power claim, and so does the crossover.",
        ],
    )


# Build the panel's cases at import, so their prose is registered for the
# reading level before the first request and the leveling tests can see it.
for _gb in (DIMM_BASE_GB, DIMM_FITTED_GB, 2 * DIMM_FITTED_GB):
    for _w in (0.0, 0.1, 0.2, 0.3):
        capacity(_gb, _w)
