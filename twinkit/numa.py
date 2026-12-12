"""One memory-placement model for the server twins (DCI-220).

An access lands on a **tier** (near memory, another socket, another domain of
the same socket, CXL) with some share of the traffic. Everything a placement
twin reports follows from that:

* the mean cost of an access is the share-weighted sum of the tiers' costs;
* the bandwidth one socket can sustain is the least of its own channels and of
  each path's capacity divided by the share of traffic that uses it.

The differences between the twins that use this are **arguments**, not
separate formulas:

* ``DellPowerEdgeR960`` counts every shared access of a NUMA-aware run as
  remote (``shared_rule="all-remote"``, the worst case for the policy);
* ``DellPowerEdgeR9810`` spreads the shared pool evenly over the nodes, so a
  thread finds ``(nodes - 1) / nodes`` of it elsewhere (``"spread"``); its
  sub-NUMA clustering is the same rule with domains for nodes;
* ``DellPowerEdgeR7725`` has two tiers, DIMM and CXL, and treats every DIMM
  access as near. It is a two-socket server, so that is a choice: see the
  strict xfail in its ``tests/test_numa_question.py``.

Arithmetic is exact where the caller is exact: give ``int`` or ``Fraction``
shares and costs and the answer is a ``Fraction``, which the caller truncates
the way it always has; give a ``float`` share and the answer is a ``float``.
Pure: no IO, no clock, no randomness.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Mapping

__all__ = [
    "NEAR", "FAR", "ALL_REMOTE", "SPREAD", "Tier", "mean_cost",
    "interleaved_shares", "first_touch_shares", "link_ceiling", "bandwidth",
    "flip_remote_share", "path_utilisation",
]

NEAR = "near"
FAR = "far"

#: Every shared access is remote (the R960's worst case).
ALL_REMOTE = "all-remote"
#: The shared pool is spread evenly over the nodes (the R9810's rule).
SPREAD = "spread"


@dataclass(frozen=True)
class Tier:
    """One place an access can land."""

    name: str
    #: Latency, as a multiple of a near access or in ns: the caller's unit.
    cost: int | float | Fraction
    #: The capacity of the path to it, in the caller's bandwidth unit;
    #: ``None`` where the twin does not model one.
    capacity_gbs: int | float | Fraction | None = None


def mean_cost(shares: Mapping[str, int | float | Fraction], tiers: Mapping[str, Tier]):
    """Share-weighted mean cost of an access, ``sum(share * cost)``.

    ``shares`` are fractions of one, keyed as ``tiers`` is. Terms are added in
    the order of ``shares``, plainly, so a float caller gets the same bits as
    writing the sum out."""
    whole = 0
    total = 0
    for name, share in shares.items():
        if share < 0:
            raise ValueError(f"negative share for {name!r}")
        whole += share
        total += share * tiers[name].cost
    if abs(whole - 1) > 1e-9:
        raise ValueError(f"shares sum to {whole}, not 1")
    return total


def interleaved_shares(nodes: int) -> dict[str, Fraction]:
    """Pages striped evenly over every node: ``1/n`` near (R960)."""
    if nodes < 1:
        raise ValueError("at least one node")
    return {NEAR: Fraction(1, nodes), FAR: Fraction(nodes - 1, nodes)}


def first_touch_shares(
    nodes: int,
    shared: int | float | Fraction,
    migrated: int | float | Fraction = 0,
    shared_rule: str = SPREAD,
) -> dict[str, int | float | Fraction]:
    """Each thread's private memory on the node where it first ran.

    ``shared`` is the fraction of accesses that go to data shared by all
    threads; ``migrated`` the fraction of private accesses whose thread has
    since moved to another node (0 or 1 for a single thread). With one node
    everything is near."""
    if nodes < 1:
        raise ValueError("at least one node")
    if shared_rule == ALL_REMOTE:
        shared_far = shared
    elif shared_rule == SPREAD:
        shared_far = shared * Fraction(nodes - 1, nodes)
    else:
        raise ValueError(f"unknown shared rule {shared_rule!r}")
    far = 0 if nodes == 1 else shared_far + migrated * (1 - shared)
    return {NEAR: 1 - far, FAR: far}


def link_ceiling(path_capacity_gbs, paths: int, remote_share):
    """The most memory traffic one socket's threads can sustain before a path
    fills: ``C * paths / remote``. ``None`` if nothing crosses a path."""
    if paths < 1 or remote_share == 0:
        return None
    if isinstance(remote_share, float):
        return path_capacity_gbs * paths / remote_share
    return Fraction(path_capacity_gbs) * paths / Fraction(remote_share)


def bandwidth(near_peak_gbs, path_capacity_gbs, paths: int, remote_share):
    """``(traffic, limiter)``: ``min(B, C * paths / (1 - p))`` for a channel
    bus rate ``B`` and a path capacity ``C`` (R960). The limiter is
    ``"interconnect"`` only where the links are strictly the lower bound."""
    ceiling = link_ceiling(path_capacity_gbs, paths, remote_share)
    if ceiling is not None and ceiling < near_peak_gbs:
        return ceiling, "interconnect"
    return near_peak_gbs, "channels"


def flip_remote_share(near_peak_gbs, path_capacity_gbs, paths: int):
    """The remote share at which the two bounds meet: ``C * paths / B``.
    Above it the links bind."""
    if isinstance(near_peak_gbs, float) or isinstance(path_capacity_gbs, float):
        return path_capacity_gbs * paths / near_peak_gbs
    return Fraction(path_capacity_gbs) * paths / Fraction(near_peak_gbs)


def path_utilisation(traffic_gbs, remote_share, paths: int, path_capacity_gbs):
    """How full each path is when remote traffic is split evenly over
    ``paths`` of them: ``X * (1 - p) / (paths * C)``."""
    if paths < 1:
        return 0
    return Fraction(traffic_gbs) * Fraction(remote_share) / (paths * Fraction(path_capacity_gbs))
