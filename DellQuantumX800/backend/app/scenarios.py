"""The subnet manager dies (TI-064). Pure, like ``engine.py``.

Two traces, the same failures, one difference: whether a standby subnet
manager is installed. Both start on the healthy trace's last step.

The order of events is what the sources support, not the obvious one. A
standby declares the master dead after a short run of unanswered polls
(UFM's OpenSM defaults: one poll every 10 s, 4 failures), so with a standby
the fabric is unmanaged for under a minute and a failure has to land inside
that gap to be seen. Without one, the gap lasts until a person notices.

One dead link does not strand traffic for long on this fabric: NVIDIA's
switches can steer around it themselves (fast link fault recovery), without
the manager. What local repair cannot do is activate a port that has come
back, or rewrite the tables. Those are what the standby is for.

**Illustrative**: every rate, time and flow count here, the twelve
rack-to-rack flows that stand for the job's traffic, and that local repair is
enabled on this fabric. The twin shows the fabric, not the collective library:
a real job would likely time out and abort where this one waits.
"""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

from .anatomy import ANATOMY
from .engine import _credit_fill, simulate
from .leveling import L
from .models import LinkState, Route, ScenarioInfo, ScenarioState
from .viz import CHARTS

SCENARIOS = {"manager-lost": True, "manager-lost-no-standby": False}

SPINE_1, SPINE_2 = "spine-s1", "spine-s2"
DEAD_LINK = (SPINE_1, "leaf-l2")
RESET_LEAF, RESET_RACK = "leaf-l3", "endpoint-e3"

# The spine each rack-to-rack flow (source rack, destination rack) is
# programmed over. Balanced: every leaf has three flows on each spine.
_TABLE: dict[tuple[int, int], int] = {
    (1, 2): 1, (2, 1): 1, (3, 4): 1, (4, 3): 1, (1, 3): 1, (4, 2): 1,
    (1, 4): 2, (4, 1): 2, (2, 3): 2, (3, 2): 2, (3, 1): 2, (2, 4): 2,
}
FLOWS = len(_TABLE)
# Elapsed seconds at which the manager dies, and UFM's default polling.
DIED_AT = 400
POLL_SECONDS, POLL_FAILURES = 10, 4

SCENARIO_VIZ = Viz(
    charts=[
        ChartSpec(fields=["flowsStranded"], unit="flows", labels=["flows stranded"]),
        *CHARTS,
    ],
    timeline=TimelineSpec(),
)


def _routes(avoid_dead: bool) -> list[Route]:
    """The twelve flows' spines; with ``avoid_dead`` nothing uses the dead link."""
    routes = []
    for (i, j), s in _TABLE.items():
        src, dst, via = f"leaf-l{i}", f"leaf-l{j}", f"spine-s{s}"
        if avoid_dead and via == DEAD_LINK[0] and DEAD_LINK[1] in (src, dst):
            via = SPINE_2
        routes.append(Route(src=src, dst=dst, via=via))
    return routes


def _over_dead_link(route: Route) -> bool:
    return route.via == DEAD_LINK[0] and DEAD_LINK[1] in (route.src, route.dst)


def _fabric(
    base: ScenarioState, *, dead: bool, detour: bool, reset: bool
) -> dict:
    """The traffic numbers and the credit ledger for one state of the fabric.

    ``dead``: the spine link is down. ``detour``: traffic has moved off it.
    ``reset``: the rack-3 port is up and not activated. Loads scale with the
    number of flows a drawn link carries; ``base`` is the healthy step, so a
    fabric with nothing wrong reproduces it exactly.
    """
    healthy = {(l.a, l.b): l.load_percent for l in base.link_states}
    live: list[Route] = []
    stranded = 0
    for route in _routes(avoid_dead=detour):
        held = dead and not detour and _over_dead_link(route)
        unreachable = reset and RESET_LEAF in (route.src, route.dst)
        if held or unreachable:
            stranded += 1
        else:
            live.append(route)

    leaf_of = {l.b: l.a for l in base.link_states if l.a.startswith("leaf-")}
    links: list[LinkState] = []
    over = 0  # percent of demand beyond 100 on the worst link
    slowed = 0
    for link in base.link_states:
        key = (link.a, link.b)
        if link.a.startswith("spine-"):
            n = sum(1 for r in live if r.via == link.a and link.b in (r.src, r.dst))
            full = sum(
                1 for r in _routes(False)
                if r.via == link.a and link.b in (r.src, r.dst)
            )
        else:
            leaf = leaf_of[link.b]
            n = sum(1 for r in live if leaf in (r.src, r.dst))
            full = FLOWS // 2
        demand = (healthy[key] * n + full // 2) // full
        load = min(100, demand)
        if demand > 100:
            over, slowed = demand, n
        if dead and key == DEAD_LINK:
            # No credit ever comes back over a dead link.
            links.append(LinkState(
                a=link.a, b=link.b, load_percent=0, credit_fill=0.0,
                waiting=not detour,
            ))
            continue
        links.append(LinkState(
            a=link.a, b=link.b, load_percent=load,
            credit_fill=0.0 if demand > 100 else _credit_fill(
                load, "endpoint" if link.b in leaf_of else "leaf"
            ),
            waiting=demand > 100,
        ))

    fabric = base.fabric_tbps * len(live) // FLOWS
    allreduce = base.allreduce_gbps
    stall = 0
    if stranded:
        # A collective finishes when its last member does.
        allreduce = 0
        if not reset:
            stall = 1_000_000 * stranded // FLOWS
    elif over:
        lost = base.fabric_tbps * slowed * (over - 100) / (FLOWS * over)
        fabric = round(base.fabric_tbps - lost)
        allreduce = base.allreduce_gbps * 100 // over
        stall = 1_000_000 * slowed * (over - 100) // (FLOWS * over)
    return dict(
        fabric_tbps=fabric,
        peak_link_percent=max(l.load_percent for l in links),
        allreduce_gbps=allreduce,
        stall_micros_per_sec=stall,
        link_states=links,
        flows_stranded=stranded,
    )


def _labels() -> dict[str, str]:
    return {
        "steady": "The training loop, with a manager watching",
        "sm-lost": "The subnet manager dies — and nothing changes",
        "link-down": "A spine link fails — flows programmed over it wait",
        "local-repair": "The switches steer around the dead link by themselves",
        "port-waiting": "A server adapter resets — and nobody can readmit it",
        "takeover": "The standby declares the master dead and takes over",
        "sweep": "The new master sweeps, computes and installs routes",
        "repaired": "Routes repaired — the job runs on one spine into rack 2",
        "stalled": "No standby — the job stays hung",
    }


def _prose(phase: str, has_standby: bool) -> str:
    if phase == "steady":
        if has_standby:
            return L(
                novice="The network is doing its normal work, as at the end of the healthy story. One change you can see on the map: there is a spare manager, the block marked Backup, keeping an eye on the first one.",
                plain="The healthy training loop, exactly as the first trace ends it, with a standby subnet manager beside the master. Twelve rack-to-rack flows stand for the job's traffic.",
                standard="The healthy training loop, number for number where the first trace ends. A second subnet manager stands by and polls the master. The job's traffic is drawn as twelve rack-to-rack flows, three of each rack's on either spine.",
                technical="Healthy steady state; standby SM polling the master. 12 directed rack flows, spine-balanced (illustrative).",
                expert="Steady; standby polling. 12 flows, balanced.",
            )
        return L(
            novice="The network is doing its normal work, as at the end of the healthy story. There is only one manager. Nobody has installed a spare.",
            plain="The healthy training loop, with one subnet manager and no standby. Twelve rack-to-rack flows stand for the job's traffic.",
            standard="The healthy training loop with a single subnet manager and no standby. The job's traffic is drawn as twelve rack-to-rack flows, three of each rack's on either spine. Nothing on the counters says a spare is missing.",
            technical="Healthy steady state, single SM, no standby. 12 directed rack flows, spine-balanced (illustrative).",
            expert="Steady; single SM. 12 flows, balanced.",
        )
    if phase == "sm-lost":
        return L(
            novice="The manager has stopped. Now compare the numbers with the step before: every one of them is the same. The routes it wrote are still inside the switches, and the data keeps following them. This is why a missing manager can go unnoticed for a long time.",
            plain="The subnet manager is gone, and every traffic number is exactly what it was a step ago. The forwarding tables live in the switches, not in the manager. That equality is the first result, and the reason the loss is easy to miss.",
            standard="The subnet manager's host dies. Compare every counter with the step before: traffic, all-reduce, busiest link, stalls, credits — all identical. The forwarding tables it wrote are in the switches and no packet ever went through the manager. Nothing is broken yet, which is exactly why nothing on this screen asks anyone to act.",
            technical="SM down. All traffic counters and the ledger equal the previous step: LFTs persist in the switches and the SM is off the data path.",
            expert="SM down; counters identical. LFTs persist.",
        )
    if phase == "link-down":
        return L(
            novice="A few seconds later the cables between the rack 2 switch and the first core switch fail. The routes in the switches still point at them. Three of the twelve flows have nowhere to go, so they wait, and the whole job waits with them. The network still never sends anything without permission.",
            plain="Seconds later the link between leaf 2 and spine 1 fails. The tables still name it, and the three flows programmed over it wait. No credit comes back over a dead link, so nothing is sent without one. The all-reduce cannot finish while any member waits. Data that was on the wire when it died is lost, and the adapters send it again.",
            standard="Ten seconds later the leaf 2 to spine 1 link fails. The forwarding tables still name it: three of the twelve flows are programmed over it and they wait, with no credit for that link ever coming back. The count of packets sent without a credit stays at zero. The collective stops, because it finishes only when its last member does. Packets already on the dead wire are gone and the adapters retransmit them: credits prevent loss from congestion, not from a broken cable.",
            technical="leaf-l2:spine-s1 down. LFT entries still name it; 3/12 flows held, link credits 0, uncredited tx 0, all-reduce 0. In-flight packets lost to the physical fault, recovered by transport retransmission.",
            expert="l2:s1 down, tables stale. 3/12 held; all-reduce 0.",
        )
    if phase == "local-repair":
        return L(
            novice="The switches fix most of this without any manager. A switch that finds its cable dead uses another one, and tells its neighbours to do the same. All twelve flows move again. But rack 2 now has one path where it had two, that path is full, and the job runs a little slower.",
            plain="The switches recover on their own: leaf 2 sends over spine 2, and spine 1 warns the other leaves to do the same for rack 2. No manager is needed. The price is capacity: one link into rack 2 now carries both shares, fills to 100%, and the all-reduce drops from 2,900 to 2,735 Gb/s.",
            standard="Local repair, with no manager at all. NVIDIA's fast link fault recovery lets leaf 2 pick the other spine when the table's port is down, and a fault notification tells the other leaves to stop sending rack 2's traffic to spine 1. Nothing is stranded. What it cannot restore is the missing capacity: the surviving link into rack 2 is asked for more than it holds, senders wait on it, and the all-reduce falls from 2,900 to 2,735 Gb/s. The tables themselves are unchanged and still name the dead link.",
            technical="Switch-local fast link fault recovery plus fault notification (fat tree), no SM involvement: 0 stranded, 3 flows detoured. spine-s2:leaf-l2 saturates; all-reduce 2,735 Gb/s. LFTs still stale. Assumes the feature is enabled.",
            expert="FLFR + FLFN, no SM: 0 stranded; s2:l2 at 100%. Tables stale.",
        )
    if phase == "port-waiting":
        return L(
            novice="Now something the switches cannot fix. A network card in one rack 3 server restarts. The cable comes back, but a newly connected port is not allowed to carry data until a manager switches it on. There is no manager, so six flows cannot finish and the job stops.",
            plain="A server adapter in rack 3 resets. Its link trains again, but an InfiniBand port that has just come up passes only management packets until the subnet manager activates it. No switch can do that. The six flows to and from that rack cannot complete.",
            standard="An adapter on one rack 3 server resets. The link trains and lights up again, and that is as far as it gets: a port that has just come up passes only subnet-management packets until a subnet manager configures and activates it. No amount of rerouting helps, because there is no path to a port that has not been admitted. All six flows to and from that rack are unfinished, so the collective stops.",
            technical="HCA port in rack 3 returns in Initialize: SMPs only until an SM arms and activates it. Not repairable switch-locally. 6/12 flows stranded; all-reduce 0.",
            expert="Port stuck in Initialize. 6/12 stranded.",
        )
    if phase == "takeover":
        return L(
            novice="The spare has been asking the first manager whether it is there, and has had no answer four times in a row. It now takes over. That took about 40 seconds from the failure. It has not fixed anything yet.",
            plain="The standby has had four polls in a row go unanswered, ten seconds apart, so it declares the master dead and takes its place, about 40 seconds after the failure. The traffic numbers have not moved yet: it first has to look.",
            standard="The standby's polls have gone unanswered: with UFM's default settings, one poll every 10 seconds and 4 failures, it declares the master dead about 40 seconds after it stopped, and takes over. Everything above happened inside that gap. (A UFM high-availability pair fails over through its own cluster software, whose timing was not read; the figure here is the subnet manager's polling default.)",
            technical="Standby promotes after sminfo_polling_timeout 10 s x polling_retry_number 4, about 40 s. Traffic state unchanged until it sweeps.",
            expert="Takeover at about 40 s. No change yet.",
        )
    if phase == "sweep":
        return L(
            novice="The new manager walks the whole network again, finds the dead cables and the waiting port, and works out new routes. As at the very start, this is the slow part, so the page stays here longer.",
            plain="The new master sweeps the fabric as the first one did at start-up: it finds the dead link and the unactivated port, computes routes and installs them. The page dwells here, as it does on route computation during bring-up.",
            standard="The new master does what the first one did at bring-up: sweeps the fabric hop by hop, finds one link missing and one port waiting, computes forwarding tables for the topology that is actually there and installs them. The traffic does not move until the tables and the port activation land. The time shown for the sweep is illustrative.",
            technical="Heavy sweep by the new master: inventory, compute LFTs without leaf-l2:spine-s1, install, activate the rack 3 port. Duration illustrative.",
            expert="Sweep, reroute, activate. Max dwell.",
        )
    if phase == "repaired":
        return L(
            novice="The routes no longer use the dead cables, the waiting port is switched on, and all twelve flows run again. The job is still a little slower than before: a manager can change routes, but it cannot replace a broken cable.",
            plain="No route names the dead link now, the rack 3 port is active and nothing is stranded. The all-reduce is at 2,735 Gb/s, not 2,900, until somebody replaces the cable: the manager repairs routes, not hardware.",
            standard="No installed route uses the dead link, the rack 3 port is active and no flow is stranded. The numbers are those of the switches' own repair, not the healthy ones: rack 2 has one spine until somebody replaces the cable, so the all-reduce stays at 2,735 Gb/s. The manager repairs the tables. It cannot repair a cable. And it is now the only manager, so the dead host wants replacing too.",
            technical="Tables installed without the dead link; port active; 0 stranded. Capacity still degraded: 2,735 Gb/s. No standby remains until the failed host is replaced.",
            expert="Rerouted, 0 stranded, 2,735 Gb/s. Redundancy gone.",
        )
    return L(
        novice="An hour later nothing has changed. The switches repaired what they could. The waiting port is still waiting, because there is nobody to switch it on, and the job is still stopped. In real life the job would probably give up with an error, and only then would someone look for the manager.",
        plain="An hour later the picture is the same: six flows stranded, the all-reduce at zero, the tables still naming a dead link. Nothing in the fabric will change this until someone restarts a subnet manager. A real job would likely time out and abort first.",
        standard="An hour later, nothing has moved. The switches' local repair handled the link; the returned port is still waiting for a subnet manager, the six flows are still stranded, the tables still name a dead link and the job is hung. This twin shows the fabric, not the collective library: a real job would likely time out and abort, and the abort is often the first sign anyone gets that the manager has been gone all along. The fix is a standby installed beforehand.",
        technical="Terminal: 6/12 stranded, all-reduce 0, stale LFTs, no SM. In practice the collective times out and aborts. Remedy: a standby SM, installed beforehand.",
        expert="Hung. No SM, no recovery.",
    )


def simulate_scenario(scenario_id: str) -> list[ScenarioState]:
    has_standby = SCENARIOS[scenario_id]
    healthy = simulate()[-1]
    base = ScenarioState(**healthy.model_dump(), standby_up=has_standby)
    every = [r.id for r in ANATOMY.regions if r.kind in ("spine", "leaf", "endpoint")]
    masters = ["manager-standby"] + every
    took_over_at = DIED_AT + POLL_SECONDS * POLL_FAILURES
    # phase, elapsed, dead, detour, reset, repaired tables, lit regions, dwell
    plan = [
        ("steady", base.elapsed_seconds, False, False, False, False, base.active_regions, 1),
        ("sm-lost", DIED_AT, False, False, False, False, base.active_regions, 3),
        ("link-down", DIED_AT + 10, True, False, False, False, ["spine-s1", "leaf-l2", "endpoint-e2"], 3),
        ("local-repair", DIED_AT + 11, True, True, False, False, ["spine-s2", "leaf-l2"] + ["leaf-l1", "leaf-l4"], 3),
        ("port-waiting", DIED_AT + 25, True, True, True, False, [RESET_LEAF, RESET_RACK], 3),
    ]
    if has_standby:
        plan += [
            ("takeover", took_over_at, True, True, True, False, ["manager-standby"], 2),
            ("sweep", took_over_at + 40, True, True, True, False, masters + ["optics"], 5),
            ("repaired", took_over_at + 130, True, True, False, True, every, 2),
        ]
    else:
        plan.append(("stalled", DIED_AT + 3600, True, True, True, False, [RESET_RACK], 1))

    labels = _labels()
    trace = []
    for step, (phase, elapsed, dead, detour, reset, repaired, lit, cost) in enumerate(plan):
        update = dict(
            step=step,
            phase=phase,
            label=labels[phase],
            description=_prose(phase, has_standby),
            active_regions=list(lit),
            elapsed_seconds=elapsed,
            cycle_cost=cost,
            manager_up=phase == "steady",
            dead_links=[">".join(DEAD_LINK)] if dead else [],
            inactive_ports=[RESET_RACK] if reset else [],
            routes=_routes(avoid_dead=repaired),
            flows_detoured=(
                sum(1 for r in _routes(False) if _over_dead_link(r))
                if detour and not repaired else 0
            ),
        )
        update.update(_fabric(base, dead=dead, detour=detour, reset=reset))
        trace.append(base.model_copy(update=update))
    return trace


def scenario_infos() -> list[ScenarioInfo]:
    return [
        ScenarioInfo(
            id="manager-lost",
            title="The manager dies, with a standby",
            summary=L(
                novice="The network's brain stops and nothing seems to happen. Then a cable fails and a network card restarts, before the spare brain has noticed. Watch what the switches can fix alone and what needs the spare.",
                standard="The subnet manager dies and no counter moves. Before the standby has noticed, a spine link fails and a server port resets. The switches steer around the link by themselves; the port waits for a manager.",
                expert="SM loss, then link and port faults inside the takeover window.",
            ),
            has_standby=True,
        ),
        ScenarioInfo(
            id="manager-lost-no-standby",
            title="The manager dies, no standby",
            summary=L(
                novice="The same failures, but nobody installed a spare brain. The switches still steer around the dead cable. The restarted network card is never switched on again, and the job stays stopped.",
                standard="The same failures with no second manager. Local repair still handles the link, but the returned port is never activated and the job stays hung.",
                expert="Same faults, no standby: terminal hang.",
            ),
            has_standby=False,
        ),
    ]
