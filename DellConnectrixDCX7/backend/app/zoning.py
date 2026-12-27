"""The zoning planner (TI-056): what a zoning style permits, and whom it
disturbs when a port flaps. Pure, like ``engine.py``.

A zone is also a notification list. When a port goes down or comes back, the
fabric sends a registered state change notification (RSCN) to the ports zoned
with it. The planner counts two things per style: the unordered port pairs
that may talk, and the ports notified by one port's state change. The counts
cover port state changes within zones only, assume every port registered for
notifications, and say nothing about how long a recipient pauses.

A peer zone is not a plain zone: its members talk to the principal and not to
each other, so :class:`PlannedZone` carries the principal as a field. The
engine's ``zoned()`` knows only plain zones; :func:`pair_zones` hands it the
permitted pairs as two-member zones when a test wants the engine's own rule.
"""

from __future__ import annotations

from itertools import combinations
from typing import NamedTuple

from .engine import HOSTS, PROBE, TARGETS, ZONES
from .leveling import L
from .models import ZoningPairs, ZoningPlanResponse, ZoningRow, ZoningZone

STYLES = ["today", "one-zone", "single-initiator", "single-initiator-single-target", "peer"]

STYLE_NAMES = {
    "today": "This trace's three zones",
    "one-zone": "One zone for everything",
    "single-initiator": "One host per zone, with every array port",
    "single-initiator-single-target": "One host and one array port per zone",
    "peer": "One peer zone per array port",
}


class PlannedZone(NamedTuple):
    name: str
    members: tuple[str, ...]
    #: Set for a peer zone only: the one member the others may talk to.
    principal: str | None = None


def host_ids(n: int) -> list[str]:
    return [f"host-h{i}" for i in range(1, n + 1)]


def target_ids(n: int) -> list[str]:
    return [f"stor-s{i}" for i in range(1, n + 1)]


def zones_for(style: str, hosts: list[str], targets: list[str]) -> list[PlannedZone]:
    """The zone set ``style`` builds for these ports. ``today`` is the trace's
    own zone set whatever is passed in."""
    if style == "today":
        return [PlannedZone(n, tuple(m)) for n, m in ZONES.items()]
    if style == "one-zone":
        return [PlannedZone("everything", (*hosts, *targets))]
    if style == "single-initiator":
        return [PlannedZone(f"z_{h}", (h, *targets)) for h in hosts]
    if style == "single-initiator-single-target":
        return [PlannedZone(f"z_{h}_{t}", (h, t)) for h in hosts for t in targets]
    if style == "peer":
        return [PlannedZone(f"peer_{t}", (t, *hosts), principal=t) for t in targets]
    raise ValueError(f"unknown zoning style {style!r}")


def zone_pairs(zone: PlannedZone) -> list[tuple[str, str]]:
    """The pairs one zone permits."""
    if zone.principal is None:
        return list(combinations(zone.members, 2))
    return [(zone.principal, m) for m in zone.members if m != zone.principal]


def permitted_pairs(zones: list[PlannedZone]) -> list[tuple[str, str]]:
    """Every unordered pair some zone permits, once, in a stable order."""
    seen: dict[tuple[str, str], None] = {}
    for z in zones:
        for a, b in zone_pairs(z):
            seen[(a, b) if a < b else (b, a)] = None
    return list(seen)


def pair_zones(zones: list[PlannedZone]) -> dict[str, tuple[str, ...]]:
    """The permitted pairs as plain two-member zones, the shape ``engine.zoned``
    and ``engine.deliver`` take."""
    return {f"{a}+{b}": (a, b) for a, b in permitted_pairs(zones)}


def addressable_pairs(zones: list[PlannedZone]) -> ZoningPairs:
    """Unordered port pairs that may talk, split by what the two ends are."""
    split = [0, 0, 0]  # host-target, host-host, target-target
    for a, b in permitted_pairs(zones):
        ends = a.startswith("stor-") + b.startswith("stor-")
        split[{1: 0, 0: 1, 2: 2}[ends]] += 1
    return ZoningPairs(
        total=sum(split), host_target=split[0], host_host=split[1], target_target=split[2]
    )


def rscn_map(zones: list[PlannedZone], ports: list[str]) -> dict[str, list[str]]:
    """For each port, the other ports notified when it changes state: those a
    zone lets it talk to."""
    found: dict[str, set[str]] = {p: set() for p in ports}
    for a, b in permitted_pairs(zones):
        found.setdefault(a, set()).add(b)
        found.setdefault(b, set()).add(a)
    order = {p: i for i, p in enumerate(ports)}
    return {p: sorted(found[p], key=order.__getitem__) for p in ports}


def rscn_recipients(port: str, zones: list[PlannedZone]) -> list[str]:
    """Every other port that shares a zone with ``port`` (for a peer zone, the
    principal hears a member and the members hear the principal)."""
    return sorted(
        {b if a == port else a for a, b in permitted_pairs(zones) if port in (a, b)}
    )


def _explanation(style: str) -> str:
    if style == "today":
        return L(
            standard=(
                "The trace's own zones: each host with the one array port it "
                "uses. A port's state change is announced only along those "
                "three pairs, and the frame h3 aims at s1 is refused."
            ),
            novice=(
                "These are the zones the story on this page uses. Each server "
                "is listed with the one storage port it needs and nothing "
                "else. When a device goes away or comes back, the network "
                "sends a short notice, and only the devices listed with it "
                "get one."
            ),
            expert=(
                "Trace zone set: three initiator-target pairs. RSCNs follow "
                "them; h3 to s1 is refused."
            ),
        )
    if style == "one-zone":
        return L(
            standard=(
                "Every port is in one zone, so every port may address every "
                "other, hosts included, and every flap is announced to all of "
                "them. Each recipient asks the name server again."
            ),
            novice=(
                "Every server and storage port is on the same list. Any server "
                "can now reach any other server, which it has no reason to do. "
                "And when a single cable comes loose, every other device gets "
                "a notice and stops to ask the network's directory what "
                "changed."
            ),
            expert=(
                "Flat zone: n(n-1)/2 pairs, n-1 RSCN recipients per port "
                "event, host-to-host visibility."
            ),
        )
    if style == "single-initiator":
        return L(
            standard=(
                "One zone per host, holding every array port. No two hosts "
                "share a zone, so no host hears another. The array ports do "
                "share every zone, so they can address each other and hear "
                "each other's state changes."
            ),
            novice=(
                "Each server gets a list of its own, naming that server and "
                "all the storage ports. Two servers are never on one list, so "
                "they cannot reach each other or be bothered by each other. "
                "The storage ports appear on every list, so they can still see "
                "one another."
            ),
            expert=(
                "SIZ, 1:N. No host-host pairs or cross-host RSCNs; targets "
                "remain mutually zoned."
            ),
        )
    if style == "single-initiator-single-target":
        return L(
            standard=(
                "One zone for every host and array port that must talk. Only "
                "those two hear each other. The cost is the number of zones, "
                "which is hosts times array ports."
            ),
            novice=(
                "Every list has two names on it: one server and one storage "
                "port. This keeps notices to the smallest possible group, but "
                "somebody has to keep a long pile of lists, one for each "
                "server and storage port that work together."
            ),
            expert="SIST: tightest RSCN scope, zone count = initiators x targets.",
        )
    return L(
        standard=(
            "One zone per array port, with that port as principal: hosts talk "
            "to it and not to each other. It permits the same pairs as one "
            "zone per host and array port, from far fewer zones."
        ),
        novice=(
            "Each storage port gets one list and is marked as the leader of "
            "it. Every server on the list may talk to the leader, and servers "
            "on the list may not talk to one another. The result is the same "
            "as writing a two-name list for every pair, with far fewer lists "
            "to look after."
        ),
        expert=(
            "Peer zoning, target principal: SIST pair set and RSCN scope, one "
            "zone per target."
        ),
    )


def _notes() -> list[str]:
    return [
        L(
            standard=(
                "The counts cover port state changes within zones and assume "
                "every port registered for notifications. A real fabric also "
                "sends some notices fabric-wide."
            ),
            novice=(
                "These numbers count only the notices about one device going "
                "away or coming back, sent to the devices listed with it. They "
                "assume each device asked to be told. A real storage network "
                "also has a few events that it announces to everybody."
            ),
            expert="Zone-scoped port events, all ports SCR-registered; fabric-wide RSCNs excluded.",
        ),
        L(
            standard=(
                "A recipient is not an outage. It asks the name server again "
                "and may pause I/O briefly; this planner puts no time on that."
            ),
            novice=(
                "Getting a notice does not mean a device has failed. It has to "
                "stop, ask the directory what changed, and may hold its work "
                "for a moment. How long that takes is not stated here."
            ),
            expert="RSCN means a name-server re-query, maybe a brief I/O pause. No duration modelled.",
        ),
    ]


def plan(style: str, hosts: int = len(HOSTS), targets: int = len(TARGETS)) -> ZoningPlanResponse:
    """One style at one size, plus every style's row at that size."""
    if style == "today":  # the trace's zone set exists at the trace's size only
        hosts, targets = len(HOSTS), len(TARGETS)
    h, t = host_ids(hosts), target_ids(targets)
    ports = [*h, *t]
    rows: list[ZoningRow] = []
    built: dict[str, tuple[list[PlannedZone], ZoningPairs, dict[str, list[str]]]] = {}
    for s in STYLES:
        if s == "today" and (hosts, targets) != (len(HOSTS), len(TARGETS)):
            continue
        zones = zones_for(s, h, t)
        pairs, heard = addressable_pairs(zones), rscn_map(zones, ports)
        built[s] = (zones, pairs, heard)
        rows.append(
            ZoningRow(
                style=s,
                name=STYLE_NAMES[s],
                zone_count=len(zones),
                allowed_pairs=pairs.total,
                host_host_pairs=pairs.host_host,
                host_port=h[-1],
                host_flap_recipients=len(heard[h[-1]]),
                target_port=t[-1],
                target_flap_recipients=len(heard[t[-1]]),
            )
        )
    zones, pairs, heard = built[style]
    first = zones[0]
    probe = tuple(sorted(PROBE[:2]))
    return ZoningPlanResponse(
        style=style,
        name=STYLE_NAMES[style],
        hosts=hosts,
        targets=targets,
        zone_count=len(zones),
        first_zone=ZoningZone(name=first.name, members=list(first.members), principal=first.principal),
        pairs=pairs,
        recipients=heard,
        probe_allowed=probe in permitted_pairs(zones),
        explanation=_explanation(style),
        notes=_notes(),
        comparison=rows,
    )
