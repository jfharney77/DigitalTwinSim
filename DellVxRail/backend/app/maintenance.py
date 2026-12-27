"""Pure day-2 engine: the drain line, and one host leaving the datastore.

The first-run trace ends with four hosts and one vSAN datastore. After that
day, a host sometimes has to leave with its data: it is being replaced, or it
will be out longer than the admin wants to run with reduced protection.
Whether the cluster can absorb that depends on one number, how full the
datastore is. This module computes the ceiling (the *drain line*) and plays
three traces against it.

The arithmetic. Evacuating one of N hosts must fit the data on N - 1 hosts,
with the RAID layout those N - 1 hosts imply. With fill f (raw used over raw
total, every host in) and layout overheads o_before and o_after::

    f * (o_after / o_before) <= (N - 1) / N
    f_line = ((N - 1) / N) * (o_before / o_after)

What is sourced, and how it was read (2026-12-10; ``SOURCES`` below):

* vSAN's Express Storage Architecture (ESA) picks the RAID-5 layout from the
  host count: 2+1 on 3 to 5 hosts, 4+1 on 6 or more (Duncan Epping, Yellow
  Bricks, 15 November 2022 and 23 January 2024, both opened). 4+1 costs 1.25
  times the data in raw capacity and 2+1 costs 1.5 times (Pete Koehler,
  VMware, 8 September 2022, opened).
* When a six-host cluster drops to five, objects keep 4+1 "for 24 hours";
  "after this period" vSAN re-lays them as 2+1 (Koehler, same post), and the
  change reverses when the host returns (Epping, 2022). That is
  ``ADAPTIVE_RELAYOUT_H``. Broadcom KB 463825 covers the same transition; its
  page did not render for an automated fetch, so it is listed as not opened
  and nothing here rests on it alone.
* Full data migration moves every component off the host, and a three-host
  cluster cannot use it (Broadcom TechDocs, vSAN 8.0 administration,
  "Working with Members of the vSAN Cluster in Maintenance Mode", opened).
  The helper reproduces that: 2+1 and RAID-1 both need three hosts, so three
  hosts have no drain line.
* Dell's KB 000204535 (opened) says the recommendation "for LCM and in
  general" is the factory default, Ensure Accessibility. So a rolling VxRail
  upgrade does **not** drain a host, and these traces are not an upgrade: the
  host leaves for a hardware service, and the admin picks Full data migration
  on purpose. The spec for this item called the middle step ``upgrade``; it is
  ``service`` here because of that KB.
* vSAN's own reserves (Broadcom TechDocs, "About Reserved Capacity in vSAN
  Cluster", opened): the host rebuild reserve is the capacity of the largest
  host, which on four equal hosts is 25%, the same boundary as the 75% line
  (Koehler, 18 February 2022, opened, gives the 25% for four nodes). The
  operations reserve comes on top and has no single published percentage, and
  both are off by default. ``slack`` therefore stays 0: the line is a ceiling
  for *fitting*, and a real cluster's working limit is lower.

What is not sourced and is said so on the page: the fills (60% and 80%), the
terabytes, VM counts, watts and every timing are illustrative. What vSAN
prints when the data does not fit, and what it does when a 2+1 re-layout
would not fit, are not in the pages read; the ``too-full`` trace stops at the
pre-check and the six-host trace runs at a fill where the re-layout fits by
arithmetic.

Same purity rule as ``engine.py``: no FastAPI, no IO, no timers, no
randomness. The frontend owns the clock.
"""

from __future__ import annotations

from typing import NamedTuple

from .engine import FABRIC, NODES
from .leveling import L
from .models import FirstRunState, Scenario, SourceLink
from .nodeadd import TB_PER_NODE, VMS

# --- the helper ------------------------------------------------------------

#: Hours a six-host cluster keeps 4+1 after dropping to five hosts, before
#: vSAN re-lays RAID-5 objects as 2+1. Source: Pete Koehler, VMware, "Adaptive
#: RAID-5 Erasure Coding with the Express Storage Architecture in vSAN 8",
#: 8 September 2022 ("for 24 hours ... After this period"); Duncan Epping,
#: Yellow Bricks, 15 November 2022 ("after a time period of 24 hours").
ADAPTIVE_RELAYOUT_H = 24

#: Smallest and largest host counts for ESA RAID-5 2+1, and the first count
#: that gets 4+1 (Epping 2022: "RAID-5, 2+1, 3-5 hosts", "RAID-5, 4+1, 6
#: hosts or more").
RAID5_MIN_HOSTS = 3
RAID5_WIDE_FROM_HOSTS = 6

Layout = tuple[int, int]  # (data, parity) fragments; RAID-1 is (1, 1)

#: Hosts a layout needs to exist at all. 4+1 is only *chosen* at six hosts,
#: but it sits "fully resilient ... across 5 hosts" for the 24 hours (Koehler
#: 2022). RAID-1 needs three: two copies and a witness (Epping 2024).
_HOSTS_NEEDED: dict[Layout, int] = {(1, 1): 3, (2, 1): 3, (4, 1): 5, (4, 2): 6}

POLICIES = ("raid5", "raid1", "raid6")


def esa_raid5_layout(hosts: int) -> Layout | None:
    """The RAID-5 layout ESA gives a cluster of ``hosts``: 2+1 on 3 to 5,
    4+1 on 6 or more, none below 3."""
    if hosts < RAID5_MIN_HOSTS:
        return None
    return (4, 1) if hosts >= RAID5_WIDE_FROM_HOSTS else (2, 1)


def layout_for(policy: str, hosts: int) -> Layout | None:
    """The layout a storage policy gets on ``hosts`` hosts, or None when the
    cluster is too small for it. Only RAID-5 adapts to the host count."""
    if policy == "raid5":
        return esa_raid5_layout(hosts)
    if policy == "raid1":
        return (1, 1) if hosts >= _HOSTS_NEEDED[(1, 1)] else None
    if policy == "raid6":
        return (4, 2) if hosts >= _HOSTS_NEEDED[(4, 2)] else None
    raise ValueError(f"unknown policy {policy!r}; one of {POLICIES}")


def overhead(layout: Layout) -> float:
    """Raw capacity per unit of data: (k + p) / k. 1.5 for 2+1, 1.25 for 4+1,
    2.0 for a RAID-1 mirror."""
    k, p = layout
    return (k + p) / k


def layout_after(policy: str, hosts: int, away_h: float) -> Layout | None:
    """The layout the data has once one of ``hosts`` hosts has been away for
    ``away_h`` hours, or None when the remaining hosts cannot carry one."""
    before = layout_for(policy, hosts)
    if before is None:
        return None
    remaining = hosts - 1
    if away_h < ADAPTIVE_RELAYOUT_H:
        # Inside the window nothing is re-laid: the same layout has to fit.
        return before if remaining >= _HOSTS_NEEDED[before] else None
    return layout_for(policy, remaining)


def drain_line(hosts: int, away_h: float, policy: str = "raid5") -> float | None:
    """How full the datastore may be (raw used over raw total, as a fraction)
    for one host to leave with its data and stay away ``away_h`` hours.

    None when no layout survives the departure: three hosts on RAID-5 or
    RAID-1, six on RAID-6. A ceiling before vSAN's own reserves.
    """
    before = layout_for(policy, hosts)
    after = layout_after(policy, hosts, away_h)
    if before is None or after is None:
        return None
    return ((hosts - 1) / hosts) * (overhead(before) / overhead(after))


class Verdict(NamedTuple):
    ok: bool
    #: None when the host can leave; otherwise what binds: ``no-layout`` (the
    #: remaining hosts cannot carry the policy), ``capacity`` (the data does
    #: not fit on them as it is laid out), ``re-layout`` (it fits until the
    #: 24-hour re-layout, and not after).
    reason: str | None
    #: The line that was applied, as a fraction, slack already taken off.
    line: float | None


def can_leave(
    hosts: int,
    fill: float,
    away_h: float,
    slack: float = 0.0,
    policy: str = "raid5",
) -> Verdict:
    """May one of ``hosts`` hosts leave with its data at ``fill`` and stay
    away ``away_h`` hours?

    ``slack`` is a fraction of raw capacity held back on top (vSAN's
    operations reserve, for one). It defaults to 0 because Broadcom publishes
    no single percentage for it; see the module docstring.
    """
    short = drain_line(hosts, 0, policy)
    line = drain_line(hosts, away_h, policy)
    if short is None or line is None:
        return Verdict(False, "no-layout", None)
    if fill > short - slack:
        return Verdict(False, "capacity", short - slack)
    if fill > line - slack:
        return Verdict(False, "re-layout", line - slack)
    return Verdict(True, None, line - slack)


def _pct(fraction: float) -> float:
    return round(fraction * 100, 1)


def _name(layout: Layout) -> str:
    return f"{layout[0]}+{layout[1]}"


def drain_table(policy: str = "raid5", lo: int = 3, hi: int = 8) -> list[dict]:
    """The spec's table as data: one row per host count, lines in percent."""
    rows = []
    for hosts in range(lo, hi + 1):
        before = layout_for(policy, hosts)
        short = drain_line(hosts, 0, policy)
        long = drain_line(hosts, ADAPTIVE_RELAYOUT_H, policy)
        rows.append(
            {
                "hosts": hosts,
                "layout": _name(before) if before else None,
                "shortPct": _pct(short) if short is not None else None,
                "longPct": _pct(long) if long is not None else None,
            }
        )
    return rows


# --- the traces ------------------------------------------------------------

MAINTENANCE_ID = "maintenance"
TOO_FULL_ID = "too-full"
SIX_HOSTS_ID = "maintenance-six-hosts"

#: Illustrative fills. 60% is "the twin's fill" for the two traces that
#: succeed; 80% is over the four-host line.
FILL = 0.60
TOO_FULL_FILL = 0.80

#: The policy the traces use. The first-run trace says writes are protected
#: so "a whole node can fail without data loss": one failure to tolerate. On
#: four hosts that is RAID-5 2+1 or a RAID-1 mirror, and both give 75%
#: (``tests/test_maintenance.py`` pins it). RAID-5 is the one whose layout
#: changes with the host count, so it is the one the six-host trace needs.
POLICY = "raid5"

SIX_NODES = [*NODES, "n5", "n6"]

PHASE_ORDER = ["request", "check", "evacuate", "service", "return", "rebalance", "restored"]
TOO_FULL_PHASES = ["request", "check", "refuse"]
SIX_HOST_PHASES = [
    "request", "check", "evacuate", "service", "relayout", "return", "rebalance", "restored",
]

SOURCES = [
    SourceLink(
        label="Pete Koehler, VMware: Adaptive RAID-5 erasure coding with the Express Storage Architecture in vSAN 8 (8 Sep 2022)",
        url="https://blogs.vmware.com/cloud-foundation/2022/09/08/adaptive-raid-5-erasure-coding-with-the-express-storage-architecture-in-vsan-8/",
    ),
    SourceLink(
        label="Duncan Epping, Yellow Bricks: vSAN 8.0 ESA, introducing adaptive RAID-5 (15 Nov 2022)",
        url="https://www.yellow-bricks.com/2022/11/15/vsan-8-0-esa-introducing-adaptive-raid-5/",
    ),
    SourceLink(
        label="Duncan Epping, Yellow Bricks: vSAN ESA and the minimum number of hosts with RAID-1/5/6 (23 Jan 2024)",
        url="https://www.yellow-bricks.com/2024/01/23/vsan-esa-and-the-minimum-number-of-hosts-with-raid-1-5-6",
    ),
    SourceLink(
        label="Broadcom TechDocs, vSAN 8.0: Working with members of the vSAN cluster in maintenance mode",
        url="https://techdocs.broadcom.com/us/en/vmware-cis/vsan/vsan/8-0/vsan-administration/expanding-and-managing-a-vsan-cluster/working-with-members-of-vsan-cluster-in-maintenance-mode.html",
    ),
    SourceLink(
        label="Broadcom TechDocs, vSAN 8.0: About reserved capacity in a vSAN cluster",
        url="https://techdocs.broadcom.com/us/en/vmware-cis/vsan/vsan/8-0/vsan-monitoring/monitor-the-vsan-cluster/about-reserved-capacity-in-vsan-cluster.html",
    ),
    SourceLink(
        label="Pete Koehler, VMware: Understanding reserved capacity concepts in vSAN (18 Feb 2022)",
        url="https://blogs.vmware.com/cloud-foundation/2022/02/18/understanding-reserved-capacity-concepts-in-vsan/",
    ),
    SourceLink(
        label="Dell KB 000204535: VxRail, how to override the default vSAN maintenance mode",
        url="https://www.dell.com/support/kbdoc/en-gb/000204535/dell-vxrail-how-to-override-the-default-vsan-maintenance-mode?lang=en",
    ),
    SourceLink(
        label="Broadcom KB 463825: Understanding vSAN ESA adaptive RAID-5 layout transitions (not opened: the page did not render)",
        url="https://knowledge.broadcom.com/external/article/463825/understanding-vsan-esa-adaptive-raid5-la.html",
    ),
]


def _on(node: str, *kinds: str) -> list[str]:
    return [f"{k}-{node}" for k in kinds]


def _serving(nodes: list[str]) -> list[str]:
    """What a host that is carrying workloads keeps lit."""
    return [
        rid
        for n in nodes
        for rid in _on(n, "compute", "memory", "storage", "network", "power")
    ]


def _words(n: int) -> str:
    return {3: "three", 4: "four", 5: "five", 6: "six"}[n]


def _num(x: float) -> str:
    """72.0 -> '72', 129.6 -> '129.6', 83.3 -> '83.3'."""
    return f"{x:.1f}".rstrip("0").rstrip(".")


def _simulate(nodes: list[str], fill: float, service_h: float) -> list[FirstRunState]:
    """One host asks to leave with its data. Everything below is computed
    from the host count, the fill and how long the service takes."""
    hosts = len(nodes)
    leaver = nodes[-1]
    stay = nodes[:-1]
    idx = hosts  # the leaving host's number, as the map labels it
    raw_tb = hosts * TB_PER_NODE
    used_tb = round(raw_tb * fill, 1)
    before = layout_for(POLICY, hosts)
    after_long = layout_after(POLICY, hosts, ADAPTIVE_RELAYOUT_H)
    assert before is not None and after_long is not None
    short_line = drain_line(hosts, 0, POLICY)
    long_line = drain_line(hosts, ADAPTIVE_RELAYOUT_H, POLICY)
    assert short_line is not None and long_line is not None
    verdict = can_leave(hosts, fill, service_h, policy=POLICY)
    relays = service_h >= ADAPTIVE_RELAYOUT_H and after_long != before

    fill_pct = _pct(fill)
    short_pct = _pct(short_line)
    long_pct = _pct(long_line)
    stay_tb = (hosts - 1) * TB_PER_NODE
    # Each host carries an equal share, so the leaving host holds used / N.
    leaver_tb = round(used_tb / hosts, 1)
    packed_pct = _pct(used_tb / stay_tb)
    relaid_tb = round(used_tb * overhead(after_long) / overhead(before), 1)
    relaid_pct = _pct(relaid_tb / stay_tb)
    lay, lay_long = _name(before), _name(after_long)
    n_w, s_w = _words(hosts), _words(hosts - 1)
    f, sl, ll = _num(fill_pct), _num(short_pct), _num(long_pct)
    u, lt, st, rt = _num(used_tb), _num(leaver_tb), _num(stay_tb), _num(raw_tb)
    pk = _num(packed_pct)
    watts = 475 * hosts  # the node-add trace's 1,900 W for four, per host

    def state(
        step: int,
        phase: str,
        label: str,
        description: str,
        *,
        lit: list[str],
        elapsed: int,
        progress: int,
        power: int,
        away_h: float = 0.0,
        in_vsan: int = hosts,
        node_fill: list[float] | None = None,
        used: float = used_tb,
        moved: float = 0.0,
        layout: Layout = before,
        cycle_cost: int = 1,
    ) -> FirstRunState:
        applied = long_pct if away_h >= ADAPTIVE_RELAYOUT_H else short_pct
        return FirstRunState(
            step=step,
            phase=phase,
            label=label,
            description=description,
            active_regions=lit + FABRIC,
            failed_regions=[],
            power_watts=power,
            progress_percent=progress,
            elapsed_seconds=elapsed,
            cycle_cost=cycle_cost,
            vsan_nodes=in_vsan,
            datastore_tb=in_vsan * TB_PER_NODE,
            vms_running=VMS,
            raid_layout=_name(layout),
            fill_pct=fill_pct,
            drain_line_pct=short_pct,
            applied_line_pct=applied,
            # Derived, not typed in. Exists to be zero on a trace that runs.
            fill_above_drain_line_pct=round(max(0.0, fill_pct - applied), 1),
            node_fill_pct=node_fill if node_fill is not None else [fill_pct] * hosts,
            used_tb=used,
            evacuated_tb=moved,
            away_hours=away_h,
        )

    everyone = _serving(nodes)
    manager = ["mgmt-n1"]

    trace = [
        state(
            0,
            "request",
            f"Host {idx} asks to leave with its data",
            L(
                novice=(
                    f"The cluster has {n_w} servers sharing one pool of "
                    f"storage, and the pool is {f}% full: {u} of {rt} TB. "
                    f"Server {idx} needs a hardware repair. The admin could "
                    f"take it out the quick way, leaving its share of the "
                    f"data where it is and running with less protection "
                    f"until it comes back. That is what a routine VxRail "
                    f"software upgrade does. This time the admin asks for "
                    f"the careful way instead, called full data migration: "
                    f"move everything off server {idx} first, so the data is "
                    f"fully protected the whole time it is away. That only "
                    f"works if the other {s_w} servers have room for it. "
                    f"The fill, the terabytes and the timings on this page "
                    f"are illustrative."
                ),
                standard=(
                    f"Day 2 on the {n_w}-host cluster: {VMS} virtual machines "
                    f"on one {rt} TB vSAN datastore that is {f}% full "
                    f"({u} TB of raw capacity used). Host {idx} needs a "
                    f"hardware service. A rolling VxRail upgrade would put "
                    f"it in maintenance mode with Ensure Accessibility, the "
                    f"default Dell's KB 000204535 recommends, which moves "
                    f"little data and leaves objects with reduced redundancy "
                    f"until the host is back. This admin chooses Full data "
                    f"migration instead: every component leaves host {idx} "
                    f"and is re-protected on the other {s_w}, so the service "
                    f"can take as long as it takes. That choice is the one "
                    f"that depends on fill. The fill, terabytes and timings "
                    f"are illustrative."
                ),
                expert=(
                    f"{hosts} hosts, {rt} TB raw, {f}% used, RAID-5 {lay}. "
                    f"Host {idx} to maintenance mode with Full data "
                    f"migration, not the Ensure Accessibility default LCM "
                    f"uses. Figures illustrative."
                ),
            ),
            lit=everyone + manager,
            elapsed=0,
            progress=0,
            power=watts,
        ),
        state(
            1,
            "check",
            f"Pre-check: {f}% full, drain line {sl}%",
            L(
                novice=(
                    f"Before anything moves, the storage software works out "
                    f"whether the move can finish. With one of {n_w} servers "
                    f"gone, the remaining {s_w} hold {st} TB between them, "
                    f"which is {sl}% of the pool. So the pool may be at most "
                    f"{sl}% full for a server to leave with its data. That "
                    f"ceiling is the drain line. The pool is {f}% full"
                    + (
                        f", which is under the line, so the answer is yes."
                        if verdict.ok
                        else f", which is over the line by "
                        f"{_num(round(fill_pct - short_pct, 1))} points. "
                        f"The answer is no."
                    )
                    + " Nothing has changed on the cluster yet."
                ),
                standard=(
                    f"vSAN's data migration pre-check asks whether the data "
                    f"fits on the hosts that stay. Evacuating one of {hosts} "
                    f"hosts leaves {hosts - 1}/{hosts} of the raw capacity, "
                    f"{st} of {rt} TB. The data keeps its RAID-5 {lay} "
                    f"layout on {s_w} hosts, so nothing grows in the move "
                    f"and the drain line is {hosts - 1}/{hosts}, or {sl}%. "
                    f"At {f}% the datastore is "
                    + (
                        f"under it: {u} TB will fit in {st} TB."
                        if verdict.ok
                        else f"over it: {u} TB does not fit in {st} TB."
                    )
                    + f" The line is a ceiling for fitting, before vSAN's "
                    f"own reserves; a real cluster's working limit is lower. "
                    f"The check is read-only."
                ),
                expert=(
                    f"Pre-check: f_line = (N-1)/N x o_before/o_after = "
                    f"{hosts - 1}/{hosts} x 1 = {sl}% for {lay} on "
                    f"{hosts - 1} hosts. Fill {f}%: "
                    + ("passes." if verdict.ok else "fails on capacity.")
                    + " Ceiling before reserves. Read-only."
                ),
            ),
            lit=everyone + manager,
            elapsed=60,
            progress=10,
            power=watts,
        ),
    ]

    if not verdict.ok and verdict.reason == "capacity":
        short_tb = _num(round(used_tb - stay_tb, 1))
        trace.append(
            state(
                2,
                "refuse",
                f"Refused: {u} TB will not fit on {s_w} hosts",
                L(
                    novice=(
                        f"The answer is no, and the admin does not go ahead. "
                        f"The other {s_w} servers would need to hold {u} TB "
                        f"and have room for {st} TB, so {short_tb} TB would "
                        f"have nowhere to go. No data has moved and server "
                        f"{idx} is still doing its normal work. There are "
                        f"three ways forward. Free up space until the pool "
                        f"is under {sl}% full. Add another server, which "
                        f"raises the ceiling. Or take server {idx} out the "
                        f"quick way and accept less protection until it is "
                        f"back. Being too full does not break anything "
                        f"today. It takes away the careful option on the "
                        f"day a server has to come out."
                    ),
                    standard=(
                        f"The pre-check reports that the remaining hosts do "
                        f"not have the capacity: {u} TB against {st} TB, "
                        f"{short_tb} TB short. The twin stops here, because "
                        f"the admin does. No component has moved, host {idx} "
                        f"is still a full member of vSAN, and the {VMS} VMs "
                        f"are unaffected. The ways out are to free capacity "
                        f"until the datastore is under {sl}%, to add a host "
                        f"(a fifth raises the line to 80%), or to fall back "
                        f"to Ensure Accessibility and run with reduced "
                        f"redundancy while the host is out. The same "
                        f"arithmetic applies if a host fails: the rebuild "
                        f"needs the room the evacuation needed."
                    ),
                    expert=(
                        f"Pre-check fails on capacity: {u} TB into {st} TB, "
                        f"{short_tb} TB short. Zero components moved; "
                        f"membership {hosts}. Options: free space below "
                        f"{sl}%, add a host (80% at five), or Ensure "
                        f"Accessibility at reduced redundancy. A host "
                        f"failure has the same bound."
                    ),
                ),
                lit=everyone + manager,
                elapsed=120,
                progress=0,
                power=watts,
            )
        )
        return trace

    assert verdict.ok, "a trace that runs must be under its line"
    evac_s = 4 * 3600
    t_service = 180 + evac_s
    after_fill = [packed_pct] * (hosts - 1) + [0.0]
    staying = _serving(stay)

    trace += [
        state(
            2,
            "evacuate",
            f"vSAN moves {lt} TB off host {idx}",
            L(
                novice=(
                    f"The move starts. Running virtual machines are shifted "
                    f"to the other servers without being stopped, and the "
                    f"storage software copies server {idx}'s share of the "
                    f"data, {lt} TB, across the network to the other "
                    f"{s_w}. This takes hours and runs in the background. "
                    f"When it finishes, server {idx} holds nothing and the "
                    f"other {s_w} are each {pk}% full instead of {f}%."
                ),
                standard=(
                    f"vMotion moves the running VMs off host {idx}, and "
                    f"vSAN rebuilds every component that lived there on the "
                    f"other {s_w} hosts: {lt} TB, one host's equal share of "
                    f"{u} TB. The copy crosses the top-of-rack fabric as "
                    f"background traffic and takes hours. When it completes "
                    f"host {idx} is empty and the remaining hosts are each "
                    f"{pk}% full. Every object still has its full RAID-5 "
                    f"{lay} protection, which is what the admin asked for."
                ),
                expert=(
                    f"vMotion off, then full evacuation: {lt} TB rebuilt "
                    f"across {hosts - 1} hosts over the ToR fabric. "
                    f"Remaining hosts at {pk}%. All objects compliant at "
                    f"{lay}."
                ),
            ),
            lit=everyone,
            elapsed=180,
            progress=40,
            power=watts + 40 * hosts,
            node_fill=after_fill,
            moved=leaver_tb,
            cycle_cost=4,
        ),
        state(
            3,
            "service",
            f"Host {idx} is out for service",
            L(
                novice=(
                    f"Server {idx} is now in maintenance mode and the "
                    f"technician can work on it. The storage pool is "
                    f"{s_w} servers and {st} TB, {pk}% full, and every "
                    f"virtual machine is still running with full "
                    f"protection. "
                    + (
                        f"The part is on order, so this is going to take "
                        f"more than a day."
                        if relays
                        else f"The repair takes a couple of hours."
                    )
                ),
                standard=(
                    f"Host {idx} enters maintenance mode holding no vSAN "
                    f"data. The datastore is {s_w} hosts and {st} TB, "
                    f"{pk}% full, with {VMS} VMs running and every object "
                    f"compliant with its policy. "
                    + (
                        f"The replacement part is on order, so the host "
                        f"will be away more than {ADAPTIVE_RELAYOUT_H} "
                        f"hours. For the first {ADAPTIVE_RELAYOUT_H}, vSAN "
                        f"keeps the {lay} layout on five hosts."
                        if relays
                        else f"The service takes about two hours. On "
                        f"{s_w} hosts the layout is still {lay}, so "
                        f"nothing more changes while the host is away."
                    )
                ),
                expert=(
                    f"Host {idx} in maintenance mode, empty. Datastore "
                    f"{hosts - 1} hosts, {st} TB, {pk}%. "
                    + (
                        f"{lay} held on five hosts inside the "
                        f"{ADAPTIVE_RELAYOUT_H} h window."
                        if relays
                        else f"Layout {lay} unchanged."
                    )
                ),
            ),
            lit=staying + _on(leaver, "power", "mgmt", "boot"),
            elapsed=t_service,
            progress=60,
            power=watts - 300,
            in_vsan=hosts - 1,
            node_fill=after_fill,
            moved=leaver_tb,
            cycle_cost=3,
        ),
    ]

    step = 4
    t_return = t_service + int(service_h * 3600)
    if relays:
        relaid_fill = [relaid_pct] * (hosts - 1) + [0.0]
        trace.append(
            state(
                step,
                "relayout",
                f"Past {ADAPTIVE_RELAYOUT_H} hours: re-laid as {lay_long}, and the line drops to {ll}%",
                L(
                    novice=(
                        f"A full day has passed and server {idx} is still "
                        f"out. With six servers the storage software used "
                        f"a space-saving way of protecting data that "
                        f"spreads each piece over five servers. Five is "
                        f"all that is left, which leaves no spare if "
                        f"another one fails. So after "
                        f"{ADAPTIVE_RELAYOUT_H} hours it rewrites the data "
                        f"the way a smaller cluster does, over three "
                        f"servers per piece. That is safer and takes more "
                        f"room: the same data now fills {_num(relaid_tb)} "
                        f"TB instead of {u} TB, and the five servers are "
                        f"{_num(relaid_pct)}% full. Counted from the "
                        f"start, the ceiling for a long absence was never "
                        f"{sl}%. It was {ll}%. This pool started at "
                        f"{f}%, so it fits."
                    ),
                    standard=(
                        f"The host has been away {ADAPTIVE_RELAYOUT_H} "
                        f"hours. Five hosts are in the 2+1 band, so vSAN "
                        f"re-lays every RAID-5 object from {lay} to "
                        f"{lay_long}, which keeps a spare host for the "
                        f"next failure. The price is capacity: {lay_long} "
                        f"costs 1.5 times the data where {lay} cost 1.25, "
                        f"so raw use grows from {u} to {_num(relaid_tb)} "
                        f"TB and the five hosts go from {pk}% to "
                        f"{_num(relaid_pct)}% full. Measured against the "
                        f"fill at the request, the drain line for a long "
                        f"absence is 5/6 x 1.25/1.5, or {ll}%, not {sl}%. "
                        f"A six-host cluster between {ll}% and {sl}% "
                        f"passes the pre-check and then has no room for "
                        f"this step; what vSAN does then is not in the "
                        f"sources read, so the twin does not draw it. "
                        f"This cluster asked at {f}% and fits."
                    ),
                    expert=(
                        f"T+{ADAPTIVE_RELAYOUT_H} h: adaptive RAID-5 "
                        f"re-lays {lay} to {lay_long} on five hosts. Raw "
                        f"{u} to {_num(relaid_tb)} TB; hosts "
                        f"{_num(relaid_pct)}%. Long-absence line "
                        f"5/6 x 1.25/1.5 = {ll}%, against {sl}% inside "
                        f"the window. Fill at request {f}%: fits."
                    ),
                ),
                lit=staying + _on(leaver, "power", "mgmt"),
                elapsed=t_service + ADAPTIVE_RELAYOUT_H * 3600,
                progress=70,
                power=watts - 300 + 40 * (hosts - 1),
                away_h=float(ADAPTIVE_RELAYOUT_H),
                in_vsan=hosts - 1,
                node_fill=relaid_fill,
                used=relaid_tb,
                moved=leaver_tb,
                layout=after_long,
                cycle_cost=3,
            )
        )
        step += 1
    held_layout = after_long if relays else before
    held_used = relaid_tb if relays else used_tb
    held_fill = [(relaid_pct if relays else packed_pct)] * (hosts - 1) + [0.0]
    away = _num(service_h)

    trace += [
        state(
            step,
            "return",
            f"Host {idx} returns, empty",
            L(
                novice=(
                    f"The repair is done after {away} hours and server "
                    f"{idx} leaves maintenance mode. It rejoins the "
                    f"storage pool with empty drives, so the pool is back "
                    f"to {n_w} servers and {rt} TB. Because everything "
                    f"was moved off before it left, nothing on it is out "
                    f"of date and nothing has to be caught up."
                ),
                standard=(
                    f"After {away} hours the service is finished and host "
                    f"{idx} exits maintenance mode. It rejoins vSAN with "
                    f"empty drives and the datastore is {hosts} hosts and "
                    f"{rt} TB again. A host that left under Ensure "
                    f"Accessibility would now resync the writes it "
                    f"missed. This one left under Full data migration, so "
                    f"it holds nothing stale and there is nothing to "
                    f"resync."
                ),
                expert=(
                    f"T+{away} h away: host {idx} exits maintenance mode, "
                    f"rejoins empty. {hosts} hosts, {rt} TB. No stale "
                    f"components, so no resync."
                ),
            ),
            lit=staying + _on(leaver, "compute", "memory", "network", "power", "boot", "mgmt") + manager,
            elapsed=t_return,
            progress=80,
            power=watts - 60,
            away_h=service_h,
            node_fill=held_fill,
            used=held_used,
            moved=leaver_tb,
            layout=held_layout,
        ),
        state(
            step + 1,
            "rebalance",
            (
                f"Back to {lay}, and the data spreads over {n_w} hosts"
                if relays
                else f"The data spreads back over {n_w} hosts"
            ),
            L(
                novice=(
                    (
                        f"With six servers again, the storage software "
                        f"goes back to the space-saving layout, and the "
                        f"data shrinks from {_num(relaid_tb)} TB back to "
                        f"{u} TB. "
                        if relays
                        else ""
                    )
                    + f"Server {idx} is empty and the others are fuller "
                    f"than they were. This cluster has automatic "
                    f"rebalancing switched on, so some data moves back "
                    f"onto server {idx} in the background until all "
                    f"{n_w} carry a similar share. With that setting "
                    f"off, the data would stay where it is until a drive "
                    f"filled up."
                ),
                standard=(
                    (
                        f"Six hosts are back in the 4+1 band, so vSAN "
                        f"re-lays the RAID-5 objects from {lay_long} to "
                        f"{lay} and raw use falls from {_num(relaid_tb)} "
                        f"to {u} TB. "
                        if relays
                        else ""
                    )
                    + f"Host {idx} is empty and the other {s_w} are not. "
                    f"As in the node-add trace, this cluster has vSAN's "
                    f"automatic rebalance enabled (it is off unless "
                    f"someone turns it on), so components move onto host "
                    f"{idx} as throttled background traffic until the "
                    f"{n_w} hosts carry a similar share."
                ),
                expert=(
                    (f"{lay_long} back to {lay}; raw {_num(relaid_tb)} to {u} TB. " if relays else "")
                    + f"Automatic rebalance (enabled here; off by "
                    f"default) refills host {idx}, throttled, background."
                ),
            ),
            lit=everyone,
            elapsed=t_return + 600,
            progress=90,
            power=watts + 40 * hosts,
            # The host is back and the layout with it: the away clock is over.
            node_fill=after_fill,
            moved=leaver_tb,
            cycle_cost=3,
        ),
        state(
            step + 2,
            "restored",
            f"{n_w.capitalize()} hosts, {f}% full, as before",
            L(
                novice=(
                    f"The cluster is back where it started: {n_w} "
                    f"servers, {u} of {rt} TB used, {f}% full, the same "
                    f"{VMS} virtual machines, which never stopped. The "
                    f"data was fully protected the whole time. That was "
                    f"only possible because the pool was under the drain "
                    f"line when the admin asked. "
                    + (
                        f"For six servers the line is {sl}% for a short "
                        f"absence and {ll}% for one longer than a day. "
                        f"Adding the sixth server lowered the long-absence "
                        f"ceiling from the 80% a five-server cluster has. "
                        f"A seventh raises it to 85.7%."
                        if relays
                        else f"For {n_w} servers that line is {sl}%."
                    )
                ),
                standard=(
                    f"{n_w.capitalize()} hosts, {rt} TB, {u} TB used, "
                    f"{f}% full, RAID-5 {lay}, {VMS} VMs that ran "
                    f"throughout with full redundancy. The counter that "
                    f"matters stayed at zero: fill above the drain line. "
                    + (
                        f"The six-host lesson is that the line has two "
                        f"values. For an absence under "
                        f"{ADAPTIVE_RELAYOUT_H} hours it is {sl}%, higher "
                        f"than a five-host cluster's 80%. Past "
                        f"{ADAPTIVE_RELAYOUT_H} hours it is {ll}%, lower "
                        f"than five hosts' 80%, because the cluster falls "
                        f"back into the 2+1 band. The seventh host is the "
                        f"one that buys headroom for a long outage: six "
                        f"hosts keep 4+1, and the line is 85.7% either "
                        f"way."
                        if relays
                        else f"On {n_w} hosts the line is {sl}% however "
                        f"long the host is away, because {s_w} hosts keep "
                        f"the same {lay} layout. A RAID-1 mirror gives "
                        f"the same {sl}% on four hosts. The six-host "
                        f"scenario shows where the line stops being one "
                        f"number."
                    )
                ),
                expert=(
                    f"{hosts} hosts, {rt} TB, {f}%, {lay}, {VMS} VMs "
                    f"uninterrupted, fully compliant throughout. "
                    + (
                        f"Six hosts: {sl}% under {ADAPTIVE_RELAYOUT_H} h, "
                        f"{ll}% past it; five hosts 80%, seven 85.7% "
                        f"either way."
                        if relays
                        else f"Line {sl}% at any absence; RAID-1 the same."
                    )
                ),
            ),
            lit=everyone + manager + [rid for n in nodes for rid in _on(n, "boot", "mgmt") if rid != "mgmt-n1"],
            elapsed=t_return + 600 + 4 * 3600,
            progress=100,
            power=watts,
            moved=leaver_tb,
        ),
    ]
    return trace


def simulate_maintenance() -> list[FirstRunState]:
    """Four hosts at 60%: host 4 leaves with its data and comes back."""
    return _simulate(list(NODES), FILL, service_h=2)


def simulate_too_full() -> list[FirstRunState]:
    """Four hosts at 80%: refused at the pre-check, and no data moves."""
    return _simulate(list(NODES), TOO_FULL_FILL, service_h=2)


def simulate_six_hosts() -> list[FirstRunState]:
    """Six hosts at 60%: host 6 is away 30 hours, past the re-layout."""
    return _simulate(SIX_NODES, FILL, service_h=30)


_HERO = (
    "Fill above the drain line, in percentage points. It exists to be 0 on a "
    "trace that runs."
)

MAINTENANCE = Scenario(
    id=MAINTENANCE_ID,
    title="A host leaves with its data",
    kind="happy",
    summary=L(
        novice=(
            "Months after the first run, one of the four servers needs a "
            "repair. The admin asks for all of its data to be moved to the "
            "other three first, so nothing is less protected while it is "
            "away. That only works if the shared storage is not too full. "
            "The ceiling is called the drain line, and for four servers it "
            "is 75%. This cluster is 60% full, so the server leaves, is "
            "repaired, and comes back."
        ),
        standard=(
            "Day 2. Host 4 enters maintenance mode with Full data "
            "migration, which needs its data to fit on the other three. "
            "The ceiling is the drain line: 75% full for four hosts. At 60% "
            "the pre-check passes, vSAN evacuates the host, the service "
            "happens, and the data spreads back. A routine VxRail upgrade "
            "does not do this; it uses Ensure Accessibility."
        ),
        expert=(
            "Day-2 full data migration on four hosts at 60%, under the 75% "
            "drain line: evacuate, service, return, rebalance. Not the "
            "Ensure Accessibility path LCM takes."
        ),
    ),
    hero=_HERO,
    phases=PHASE_ORDER,
    sources=SOURCES,
)

TOO_FULL = Scenario(
    id=TOO_FULL_ID,
    title="Too full for a host to leave",
    kind="failure",
    summary=L(
        novice=(
            "The same four servers, but the shared storage is 80% full. The "
            "admin asks for one server's data to be moved off before a "
            "repair. Three servers can hold at most 75% of what four can, "
            "so the answer is no, and it comes before any data moves."
        ),
        standard=(
            "The same request on a datastore that is 80% full. Three hosts "
            "hold 75% of four hosts' capacity, so the data does not fit: "
            "the pre-check fails and no component moves. The ways out are "
            "less data, another host, or reduced redundancy."
        ),
        expert=(
            "Full data migration at 80% on four hosts: 5 points over the "
            "75% line, refused at the pre-check, zero components moved."
        ),
    ),
    hero=(
        "Fill above the drain line: 5 percentage points, where a trace that "
        "runs holds 0."
    ),
    phases=TOO_FULL_PHASES,
    sources=SOURCES,
)

SIX_HOSTS = Scenario(
    id=SIX_HOSTS_ID,
    title="Six hosts, and a host away past 24 hours",
    kind="happy",
    summary=L(
        novice=(
            "A larger cluster of six servers, 60% full. One server leaves "
            "with its data for a repair that takes more than a day. For the "
            "first 24 hours the ceiling is 83.3%. After that the storage "
            "software rewrites the data in a safer layout that takes more "
            "room, and the ceiling drops to 69.4%. Watch the second line "
            "appear on the datastore bar."
        ),
        standard=(
            "Six hosts use RAID-5 4+1. One leaves with Full data migration "
            "for 30 hours. Inside 24 hours the drain line is 83.3%. Past "
            "24 hours vSAN re-lays the data as 2+1 on the five hosts that "
            "remain, which costs more capacity, and the line is 69.4%: "
            "lower than a five-host cluster's 80%. At 60% both lines hold."
        ),
        expert=(
            "Six hosts, 4+1, full data migration, 30 h away. Line 83.3% "
            "inside the 24 h window; 69.4% after the adaptive re-layout to "
            "2+1. Fill 60% clears both."
        ),
    ),
    hero=_HERO,
    phases=SIX_HOST_PHASES,
    sources=SOURCES,
)

SCENARIOS = [MAINTENANCE, TOO_FULL, SIX_HOSTS]

TRACES = {
    MAINTENANCE_ID: simulate_maintenance,
    TOO_FULL_ID: simulate_too_full,
    SIX_HOSTS_ID: simulate_six_hosts,
}
