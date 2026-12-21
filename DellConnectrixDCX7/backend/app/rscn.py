"""What a zoning style costs the director's control plane (DCI-324). Pure.

The zoning planner (``zoning.py``) counts whom one flap notifies on a small
fabric where every host is zoned to every array port. This module asks the
question at the chassis's size: a full 384-port ED-DCX7, 320 hosts and 64
array ports, each host zoned to two array ports, all logging in one after
another (a boot storm). It counts three things per style:

* registered state change notifications (RSCNs) sent,
* name-server directory entries returned to the ports that then ask, and
* RSCNs sent when one link bounces (a logout and a login).

**The model.** Array ports log in first, then hosts, one at a time. The zone
set is already active. A login by port ``x`` sends one RSCN to every
logged-in port that may talk to ``x``. Each notified port queries the name
server and is returned every logged-in port it may talk to. The port that
just logged in queries once as well. "May talk to" is the planner's rule: a
plain zone permits every pair of its members, a peer zone permits the
principal with each member and nothing else.

**What is not modelled.** The counts are before any coalescing or
suppression. A real fabric batches notifications, can suppress them per port,
and hosts log in partly in parallel. Entries are counted, not bytes. The
query rate used for the drain time is this twin's estimate: no Fabric OS
figure for name-server queries per second was found.

Two computations of the same storm live here on purpose. ``brute_force``
replays the logins one by one. ``closed_form`` never replays anything: it
counts from the shape of the zone set. The tests require them to agree on
every small fabric and on the full chassis.
"""

from __future__ import annotations

from typing import NamedTuple

from .leveling import L
from .models import RscnLoad, RscnModel

#: The chassis: Dell lists 384 64G ports with 48-port blades (README).
CHASSIS_PORTS = 384
DEFAULT_HOSTS = 320
ARRAY_PORTS = 64
TARGETS_PER_HOST = 2
#: Estimate. Name-server queries the active control processor answers a
#: second. No Broadcom or Dell figure was found; the drain time scales with it.
NS_QUERIES_PER_SEC = 1000.0

STYLES = ["one-zone", "single-initiator", "single-initiator-single-target", "peer"]

STYLE_NAMES = {
    "one-zone": "One zone, every port",
    "single-initiator": "One zone per host, with its array ports",
    "single-initiator-single-target": "One zone per host and array port",
    "peer": "One peer zone per array port",
}


class StormZone(NamedTuple):
    members: tuple[str, ...]
    #: Set for a peer zone only.
    principal: str | None = None


def hosts_of(n: int) -> list[str]:
    return [f"h{i}" for i in range(1, n + 1)]


def arrays_of(m: int) -> list[str]:
    return [f"a{j}" for j in range(1, m + 1)]


def assignment(n: int, m: int, t: int) -> list[list[int]]:
    """Host ``k``'s array ports (0-based), spread round-robin: host ``k`` takes
    ports ``k*t .. k*t + t - 1`` modulo ``m``."""
    if not 1 <= t <= m:
        raise ValueError("targets per host must be between 1 and the array port count")
    return [[(k * t + i) % m for i in range(t)] for k in range(n)]


def build_zones(style: str, n: int, m: int, t: int) -> list[StormZone]:
    hosts, arrays, own = hosts_of(n), arrays_of(m), assignment(n, m, t)
    if style == "one-zone":
        return [StormZone((*arrays, *hosts))]
    if style == "single-initiator":
        return [StormZone((hosts[k], *(arrays[j] for j in own[k]))) for k in range(n)]
    if style == "single-initiator-single-target":
        return [StormZone((hosts[k], arrays[j])) for k in range(n) for j in own[k]]
    if style == "peer":
        served: dict[int, list[str]] = {}
        for k in range(n):
            for j in own[k]:
                served.setdefault(j, []).append(hosts[k])
        return [StormZone((arrays[j], *served[j]), principal=arrays[j]) for j in sorted(served)]
    raise ValueError(f"unknown zoning style {style!r}")


def notified(x: str, y: str, zones: list[StormZone]) -> bool:
    """True when a state change on ``x`` is sent to ``y``: some zone lets the
    two talk. In a peer zone that means one of them is the principal."""
    if x == y:
        return False
    for z in zones:
        if x in z.members and y in z.members:
            if z.principal is None or z.principal in (x, y):
                return True
    return False


def _neighbours(ports: list[str], zones: list[StormZone]) -> dict[str, set[str]]:
    """``notified`` for every pair, built zone by zone so the full chassis is
    cheap to replay. ``test_rscn`` checks it against ``notified``."""
    out: dict[str, set[str]] = {p: set() for p in ports}
    for z in zones:
        if z.principal is None:
            for a in z.members:
                out[a].update(b for b in z.members if b != a)
        else:
            for b in z.members:
                if b != z.principal:
                    out[z.principal].add(b)
                    out[b].add(z.principal)
    return out


class Storm(NamedTuple):
    rscn: int
    entries: int
    queries: int


def brute_force(zones: list[StormZone], order: list[str]) -> Storm:
    """Replay the logins in ``order`` and count."""
    near = _neighbours(order, zones)
    logged_in: set[str] = set()
    rscn = entries = queries = 0
    for x in order:
        told = [y for y in logged_in if y in near[x]]
        logged_in.add(x)
        rscn += len(told)
        for y in (*told, x):  # each notified port asks, and so does the joiner
            queries += 1
            entries += len(near[y] & logged_in)
    return Storm(rscn, entries, queries)


def brute_force_bounce(zones: list[StormZone], ports: list[str], port: str) -> int:
    """RSCNs for one link bounce with everything else logged in: the logout
    and the login each go to the same ports."""
    return 2 * sum(1 for y in ports if notified(port, y, zones))


def _served(n: int, m: int, t: int) -> list[int]:
    """Hosts zoned to each array port."""
    counts = [0] * m
    for own in assignment(n, m, t):
        for j in own:
            counts[j] += 1
    return counts


def _array_partners(n: int, m: int, t: int) -> list[set[int]]:
    """Array ports that share some host with each array port. In a
    single-initiator zone those ports sit in one plain zone together."""
    partners: list[set[int]] = [set() for _ in range(m)]
    for own in assignment(n, m, t):
        for a in own:
            partners[a].update(b for b in own if b != a)
    return partners


def closed_form(style: str, n: int, m: int, t: int) -> Storm:
    """The same storm from the zone set's shape, with no replay.

    With ``P = n + m`` ports and ``h_j`` hosts on array port ``j``:

    * one zone: the ``k``-th login notifies ``k - 1`` ports and each of them,
      and the joiner, is returned ``k - 1`` entries, so
      ``RSCN = P(P-1)/2`` and ``entries = (P-1)P(P+1)/3``.
    * peer, and one zone per host and array port: a host's login notifies its
      ``t`` array ports. Array port ``j`` is returned 1, 2, ... ``h_j`` entries
      as its hosts arrive, and each host is returned ``t``:
      ``RSCN = n t`` and ``entries = sum h_j(h_j+1)/2 + n t``.
    * one zone per host with its array ports: as above, plus the array ports
      of one host share a plain zone, so they hear and see each other.
    """
    p = n + m
    if style == "one-zone":
        return Storm(p * (p - 1) // 2, (p - 1) * p * (p + 1) // 3, p * (p - 1) // 2 + p)
    served = _served(n, m, t)
    rscn = n * t
    entries = sum(h * (h + 1) // 2 for h in served) + n * t
    if style == "single-initiator":
        partners = _array_partners(n, m, t)
        for j in range(m):
            earlier = [y for y in partners[j] if y < j]
            rscn += len(earlier)
            # The joiner sees its earlier partners; each of them sees its own
            # partners that are logged in (index <= j).
            entries += len(earlier)
            entries += sum(sum(1 for z in partners[y] if z <= j) for y in earlier)
        # Later, each host login makes its array ports ask again, and each is
        # returned its partners too.
        entries += sum(served[j] * len(partners[j]) for j in range(m))
    elif style not in ("single-initiator-single-target", "peer"):
        raise ValueError(f"unknown zoning style {style!r}")
    return Storm(rscn, entries, rscn + p)


def zone_count(style: str, n: int, m: int, t: int) -> int:
    if style == "one-zone":
        return 1
    if style == "single-initiator":
        return n
    if style == "single-initiator-single-target":
        return n * t
    return sum(1 for h in _served(n, m, t) if h)


def host_bounce(style: str, n: int, m: int, t: int) -> int:
    """RSCNs when one host's link bounces."""
    return 2 * (n + m - 1) if style == "one-zone" else 2 * t


def array_bounce(style: str, n: int, m: int, t: int) -> int:
    """RSCNs when the busiest array port's link bounces."""
    if style == "one-zone":
        return 2 * (n + m - 1)
    served = _served(n, m, t)
    j = max(range(m), key=lambda i: served[i])
    extra = len(_array_partners(n, m, t)[j]) if style == "single-initiator" else 0
    return 2 * (served[j] + extra)


def load(style: str, n: int, m: int, t: int, rate: float = NS_QUERIES_PER_SEC) -> RscnLoad:
    storm = closed_form(style, n, m, t)
    return RscnLoad(
        style=style,
        name=STYLE_NAMES[style],
        zones=zone_count(style, n, m, t),
        rscn_boot=storm.rscn,
        entries_boot=storm.entries,
        queries_boot=storm.queries,
        rscn_per_bounce=host_bounce(style, n, m, t),
        rscn_per_array_bounce=array_bounce(style, n, m, t),
        drain_seconds=round(storm.queries / rate, 1),
    )


def _lead(n: int, m: int, flat: RscnLoad, peer: RscnLoad) -> str:
    ports = n + m - 1
    ratio = round(flat.rscn_boot / peer.rscn_boot)
    return L(
        standard=(
            f"One zone: every host link bounce sends {flat.rscn_per_bounce:,} notices, "
            f"so {ports:,} ports rescan on the way down and again on the way up. With a "
            f"peer zone per array port it sends {peer.rscn_per_bounce}. When all {n + m:,} ports "
            f"log in, one zone sends {flat.rscn_boot:,} notices against "
            f"{peer.rscn_boot:,}, about {ratio:,} times as many."
        ),
        novice=(
            f"Put every device on one list and the network has to tell everybody "
            f"about everybody. When one server's cable drops and comes back, "
            f"{flat.rscn_per_bounce:,} notices go out ({ports:,} when it leaves and "
            f"{ports:,} when it returns), and each device that gets one stops to ask "
            f"the directory what changed. Give each storage port a list of its own "
            f"servers instead and the same cable sends {peer.rscn_per_bounce} notices. "
            f"When all {n + m:,} devices start up together, the single list sends "
            f"{flat.rscn_boot:,} notices where the separate lists send "
            f"{peer.rscn_boot:,}, about {ratio:,} times as many."
        ),
        plain=(
            f"With every port in one zone, a single host link dropping and returning "
            f"sends {flat.rscn_per_bounce:,} state change notices ({ports:,} each way), "
            f"and every port that gets one asks the name server again. With a peer zone "
            f"per array port the same bounce sends {peer.rscn_per_bounce}. When all "
            f"{n + m:,} ports log in, one zone sends {flat.rscn_boot:,} notices against "
            f"{peer.rscn_boot:,}, about {ratio:,} times as many."
        ),
        technical=(
            f"Flat zone: {flat.rscn_per_bounce:,} RSCNs per host link bounce "
            f"(2 x {ports:,}) against {peer.rscn_per_bounce} with target-principal peer "
            f"zones. Boot storm of {n + m:,} ports: {flat.rscn_boot:,} RSCNs against "
            f"{peer.rscn_boot:,}, about {ratio:,} to 1."
        ),
        expert=(
            f"Flat: {flat.rscn_per_bounce:,} RSCNs per host bounce, {flat.rscn_boot:,} "
            f"at boot. Peer: {peer.rscn_per_bounce} and {peer.rscn_boot:,} "
            f"({ratio:,}:1)."
        ),
    )


def _notes(rate: float) -> list[str]:
    return [
        L(
            standard=(
                "Counted before any coalescing or suppression. A real fabric batches "
                "notifications, can suppress them per port, and lets hosts log in "
                "partly in parallel, so these are upper counts for this login order."
            ),
            novice=(
                "These are the most notices this start-up order could send. A real "
                "storage network groups notices together, can be told not to send "
                "them to a given device, and lets several devices start at once, so "
                "it sends fewer."
            ),
            plain=(
                "These counts are taken before the fabric combines or suppresses any "
                "notices. A real fabric batches them, can turn them off per port, and "
                "has hosts logging in partly at the same time, so it sends fewer."
            ),
            technical=(
                "Pre-coalescing, pre-suppression counts for a serial login order; "
                "real fabrics batch RSCNs, allow per-port suppression and see "
                "parallel logins."
            ),
            expert="Upper counts: serial logins, no RSCN coalescing or suppression.",
        ),
        L(
            standard=(
                f"The drain time assumes the active control processor answers "
                f"{rate:,.0f} name-server queries a second. That rate is this twin's "
                f"estimate; no Fabric OS figure was found. Entries are counted, not "
                f"bytes."
            ),
            novice=(
                f"The time shown assumes the director can answer {rate:,.0f} directory "
                f"questions each second. That number is a guess made for this page, "
                f"not one Dell or Broadcom publishes, and the time changes in step "
                f"with it. The entry count is how many names are sent back, not how "
                f"much data that is."
            ),
            plain=(
                f"The drain time assumes the director answers {rate:,.0f} name-server "
                f"queries a second. That rate is an estimate made for this twin, not a "
                f"published figure. Entries are a count of names returned, not bytes."
            ),
            technical=(
                f"Drain time = queries / {rate:,.0f} per second on the active CP; the "
                f"rate is an estimate, not a Fabric OS figure. Entries, not bytes."
            ),
            expert=f"Drain at an assumed {rate:,.0f} NS queries/s (estimate). Entries, not bytes.",
        ),
        L(
            standard=(
                "A zone per host that holds two array ports puts those two ports in "
                "one plain zone, so they hear each other. That is why its row is a "
                "little above the peer row. Broadcom's guide says peer zoning "
                "generates the same RSCN traffic as single-initiator zoning; on "
                "this model the two match exactly only when each zone holds one "
                "host and one array port."
            ),
            novice=(
                "When a server's list names two storage ports, those two ports are "
                "on a list together and so get told about each other. That adds a "
                "few notices, which is why that row is slightly higher than the row "
                "where each storage port leads its own list. Broadcom's guide calls "
                "the two the same; here they are exactly equal only when a list has "
                "one server and one storage port on it."
            ),
            plain=(
                "A single-initiator zone with two array ports in it lets those two "
                "ports see and hear each other, which adds a few notices over peer "
                "zoning. Broadcom's guide describes the two as generating the same "
                "RSCN traffic; in this model they are exactly equal only with one "
                "host and one array port per zone."
            ),
            technical=(
                "SIZ with t = 2 leaves the two targets mutually zoned, hence the "
                "small excess over peer. Broadcom states peer RSCN traffic equals "
                "single-initiator; exact equality here needs 1:1 zones."
            ),
            expert=(
                "SIZ 1:2 keeps target-target visibility, so it sits just above "
                "peer; Broadcom's \"same as single-initiator\" holds exactly for 1:1."
            ),
        ),
    ]


def rscn_model(
    hosts: int = DEFAULT_HOSTS,
    array_ports: int = ARRAY_PORTS,
    targets_per_host: int = TARGETS_PER_HOST,
    rate: float = NS_QUERIES_PER_SEC,
) -> RscnModel:
    """Every style's load at one fabric size."""
    rows = [load(s, hosts, array_ports, targets_per_host, rate) for s in STYLES]
    by = {r.style: r for r in rows}
    return RscnModel(
        hosts=hosts,
        array_ports=array_ports,
        targets_per_host=targets_per_host,
        ports=hosts + array_ports,
        chassis_ports=CHASSIS_PORTS,
        ns_queries_per_sec=rate,
        ns_queries_per_sec_is_estimate=True,
        rows=rows,
        lead=_lead(hosts, array_ports, by["one-zone"], by["peer"]),
        notes=_notes(rate),
    )
