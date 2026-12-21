"""Is the server count the fewest possible? A lower bound that says so (DCI-274).

First-fit decreasing is a heuristic. This module puts a floor under it: a
number of servers no packing by any method can go below. When the engine's
count equals the floor, the count is proved the fewest. Pure: no IO, no
clock, no randomness; it reads a ``Scenario`` and returns plain data.

Two bounds, and the larger of them is the floor.

* **Volume.** For each resource, the fleet's total over what one empty
  server offers, rounded up (``engine.volume_bound``; for watts one supply's
  rating less the empty server's draw). The largest of the four.
* **Big item.** A workload that asks for more than half of what one server
  offers in some resource cannot share a server with another such workload:
  two of them would ask for more than the whole. So for each resource the
  number of such workloads is a lower bound, and the largest over the four
  resources is taken.

The volume bound is blind to indivisibility and the big-item bound is blind
to totals; neither is the true minimum in general (the true minimum is the
exact search in ``tests/exact_packing.py``). ``servers_above_bound`` is the
engine's packed count minus the floor: zero proves the count, a positive
number proves nothing either way and the page says so.

The bound concerns the packed servers only. A spare kept by ``spare_policy``
is a server the buyer chose to add, not one the packing needed, and is
reported beside the count, never inside it.
"""

from __future__ import annotations

from typing import NamedTuple

from .engine import RESOURCES, _empty_free, _needs, expand, fits, packed_placement, volume_bound
from .leveling import L
from .models import BoundRow, OpenedBy, Scenario
from .presets import SCENARIOS

#: How each resource is named in a sentence, and its unit.
_NOUN: dict[str, str] = {
    "cores": "cores",
    "memory": "memory",
    "accelerators": "accelerator positions",
    "power": "watts",
}
_UNIT: dict[str, str] = {
    "cores": "vCPUs",
    "memory": "GB",
    "accelerators": "accelerator positions",
    "power": "W",
}


D_BOUND_NOTE = L(
    novice=(
        "How do we know the number of servers could not be smaller? Two simple "
        "checks give a floor. The first adds up everything the workloads ask for "
        "and divides by what one server offers. The second counts the workloads "
        "that are each bigger than half a server: two of those can never sit "
        "together, so each needs a server of its own. If the count equals the "
        "larger of the two checks, no arrangement can do better. The workloads "
        "are made up for this page, so this is not advice from Dell on what to buy."
    ),
    plain=(
        "Two lower bounds are worked out for every scenario. The volume bound is "
        "the fleet's total in each resource over what one server offers, rounded "
        "up. The big-item bound counts the workloads that each need more than "
        "half a server in one resource, since no two of them fit together. When "
        "the server count equals the larger bound, it is the fewest possible. "
        "The workloads are illustrative, so none of this is Dell sizing guidance."
    ),
    standard=(
        "The floor is the larger of two bounds: totals over one server's limits, "
        "and the number of workloads over half a server in one resource. A count "
        "equal to the floor is proved the fewest; a count above it is not proved "
        "either way. Illustrative workloads, not Dell sizing guidance."
    ),
    technical=(
        "Lower bound = max(L1, L2): L1 the per-resource volume bound, L2 the "
        "count of items above half capacity in one resource. Gap 0 proves "
        "optimality; a positive gap is inconclusive. Illustrative fleets."
    ),
    expert="max(L1 volume, L2 big-item). Gap 0 = optimal; gap > 0 inconclusive. Illustrative.",
)


class Bound(NamedTuple):
    """The floor under a scenario's server count, and where it came from."""

    servers: int
    kind: str  # "volume" | "big-item" | "none"
    resource: OpenedBy | None
    volume_servers: int
    volume_resource: OpenedBy | None
    big_item_servers: int
    big_item_resource: OpenedBy | None


def _placeable(scenario: Scenario):
    offered = _empty_free(scenario)
    return offered, [w for w in expand(scenario) if fits(w, offered)]


def big_item_bound(scenario: Scenario) -> tuple[int, OpenedBy | None]:
    """The most workloads, over the four resources, that each ask for more
    than half of what one empty server offers in that resource.

    No two of them fit on one server, so that many servers are needed. Twice
    the demand is compared with the limit in whole numbers, so exactly half
    does not count: two workloads at exactly half share a server. Ties name
    the first resource in the engine's ``RESOURCES`` order; a fleet with no
    such workload returns ``(0, None)``."""
    offered, placeable = _placeable(scenario)
    best, by = 0, None
    for r in RESOURCES:
        if offered[r] <= 0:
            continue
        big = sum(1 for w in placeable if 2 * _needs(w)[r] > offered[r])
        if big > best:
            best, by = big, r
    return best, by


def lower_bound(scenario: Scenario) -> Bound:
    """The larger of the volume bound and the big-item bound. On a tie the
    volume bound is named: it is the one a reader can check by adding up."""
    volume, volume_by = volume_bound(scenario)
    big, big_by = big_item_bound(scenario)
    if big > volume:
        servers, kind, resource = big, "big-item", big_by
    elif volume > 0:
        servers, kind, resource = volume, "volume", volume_by
    else:
        servers, kind, resource = 0, "none", None
    return Bound(servers, kind, resource, volume, volume_by, big, big_by)


def _n(value: int) -> str:
    return f"{value:,}"


def _servers(count: int) -> str:
    return f"{count} server" + ("" if count == 1 else "s")


def _sentence(scenario: Scenario, bound: Bound, packed: int) -> str:
    """One sentence saying whether the count is proved, with the numbers the
    proof rests on. Built per scenario, so every variant interpolates the same
    figures the row carries."""
    offered, placeable = _placeable(scenario)
    gap = packed - bound.servers
    if bound.kind == "none":
        return "Nothing to place, so there is nothing to bound."
    r = bound.resource
    noun, unit, cap = _NOUN[r], _UNIT[r], offered[r]
    total = sum(_needs(w)[r] for w in placeable)

    if gap > 0:
        return L(
            novice=(
                f"The method used {_servers(packed)}. The simple checks here can only "
                f"show that at least {bound.servers} are needed. So {packed} might be "
                "the fewest, or a cleverer arrangement might save one. This page does "
                "not know which."
            ),
            plain=(
                f"First fit used {_servers(packed)}, and the two bounds prove only "
                f"that {bound.servers} are needed. The count is not proved the "
                "fewest; another arrangement may use fewer."
            ),
            standard=(
                f"First fit used {_servers(packed)}; the bounds prove only "
                f"{bound.servers} (totals {bound.volume_servers}, big items "
                f"{bound.big_item_servers}). Not proved the fewest: {gap} above the bound."
            ),
            technical=(
                f"FFD {packed}, max(L1 {bound.volume_servers}, L2 "
                f"{bound.big_item_servers}) = {bound.servers}; gap {gap}, "
                "optimality not shown by these bounds."
            ),
            expert=f"FFD {packed} > bound {bound.servers}; gap {gap}, unproved.",
        )

    if bound.kind == "big-item":
        big = bound.big_item_servers
        least = min(_needs(w)[r] for w in placeable if 2 * _needs(w)[r] > cap)
        return L(
            novice=(
                f"{_servers(packed).capitalize()} is the fewest that can work, and here "
                f"is why. Each server has {_n(cap)} {unit} to give to workloads. "
                f"{big} of the workloads each ask for {_n(least)} {unit} or more, "
                f"which is over half. Two of those would need more than one server "
                f"has, so each of the {big} must have a server to itself. Adding up "
                f"the {noun} would suggest {bound.volume_servers}, but adding up "
                "ignores that a workload cannot be cut in two."
            ),
            plain=(
                f"{_servers(packed).capitalize()} is the fewest possible. {big} "
                f"workloads each ask for at least {_n(least)} {unit}, more than half "
                f"of the {_n(cap)} {unit} one server offers, so no two of them can "
                f"share a server. The totals alone would say {bound.volume_servers}, "
                "because totals ignore that a workload cannot be split."
            ),
            standard=(
                f"{_servers(packed).capitalize()} is the fewest: {big} workloads each "
                f"ask for {_n(least)} {unit} or more of one server's {_n(cap)} {unit}, "
                f"so no two fit together. The totals alone say {bound.volume_servers}."
            ),
            technical=(
                f"Optimal at {packed}: big-item bound on {noun}, {big} items above "
                f"{_n(cap)}/2 {unit} (smallest {_n(least)}). Volume bound "
                f"{bound.volume_servers} is not tight."
            ),
            expert=(
                f"FFD {packed} = L2 ({noun}: {big} items > {_n(cap)}/2 {unit}); "
                f"L1 {bound.volume_servers}."
            ),
        )

    below = bound.servers - 1
    return L(
        novice=(
            f"{_servers(packed).capitalize()} is the fewest that can work, and here is "
            f"why. Added together, the workloads ask for {_n(total)} {unit}. One "
            f"server offers {_n(cap)} {unit}, so {_servers(below)} would offer "
            f"{_n(below * cap)} {unit}, which is not enough. No way of arranging the "
            "workloads can get round that."
        ),
        plain=(
            f"{_servers(packed).capitalize()} is the fewest possible. The fleet asks "
            f"for {_n(total)} {unit} in all and one server offers {_n(cap)} {unit}, "
            f"so {_servers(below)} could hold only {_n(below * cap)} {unit}. Any "
            f"packing needs at least {bound.servers}."
        ),
        standard=(
            f"{_servers(packed).capitalize()} is the fewest: the fleet needs "
            f"{_n(total)} {unit}, and {_servers(below)} at {_n(cap)} {unit} "
            f"each hold {_n(below * cap)}."
        ),
        technical=(
            f"Optimal at {packed}: volume bound on {noun}, "
            f"ceil({_n(total)} / {_n(cap)} {unit}) = {bound.servers}."
        ),
        expert=f"FFD {packed} = L1 ({noun}: ceil({_n(total)}/{_n(cap)})).",
    )


def bound_row(scenario: Scenario) -> BoundRow:
    """The floor, the engine's packed count and the difference, for one
    scenario. The difference is computed, never typed, and is asserted not to
    be negative: a count under a lower bound would mean one of them is wrong."""
    bound = lower_bound(scenario)
    packed = len(packed_placement(scenario))
    gap = packed - bound.servers
    assert gap >= 0, f"{scenario.id}: {packed} servers is under the lower bound {bound.servers}"
    return BoundRow(
        scenario_id=scenario.id,
        packed_servers=packed,
        bound_servers=bound.servers,
        bound_kind=bound.kind,
        bound_resource=bound.resource,
        volume_servers=bound.volume_servers,
        volume_resource=bound.volume_resource,
        big_item_servers=bound.big_item_servers,
        big_item_resource=bound.big_item_resource,
        servers_above_bound=gap,
        proved_fewest=gap == 0 and packed > 0,
        sentence=_sentence(scenario, bound, packed),
    )


#: One row per scenario the twin ships, in ``SCENARIOS`` order. The "--spare"
#: ids pack identically, so their rows repeat the packing's figures.
BOUND_ROWS: list[BoundRow] = [bound_row(s) for s in SCENARIOS.values()]
