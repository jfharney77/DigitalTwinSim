"""Pure day-2 engine: a two-node site loses the witness link and a node (TI-072).

Two VxRail nodes and a witness at another site. Every object has a data copy
on node A, a data copy on node B and a witness component: three votes. The
object is available while more than half of the votes can be reached and at
least one full data copy is among them. ``available`` below is that rule, and
every step of both traces is computed with it.

The two traces are the same two faults in the two orders:

* ``two-node``: the witness link first, then node A. Node B holds a complete
  copy and one vote of three, so every VM stops until the link comes back.
* ``two-node-node-first``: node A first, then the link. vSAN recounts the
  votes after the first failure (Adaptive Quorum Control), so node B holds a
  majority on its own and the VMs keep running. The simple three-vote count
  would say otherwise, and it is wrong for this order.

Same purity rule as ``engine.py``: no FastAPI, no IO, no timers, no
randomness.

Read for this module (URLs in ``SOURCES``): the vote rule and both orders
(Yellow Bricks, 2025; a vSAN 8 lab test, vxworld, 2025); Adaptive Quorum
Control, its delay of seconds to minutes, that it does not cover a
simultaneous double failure, and that HA cannot restart VMs until quorum is
back (VMware's 2-Node and Stretched Cluster guides); that the VD-4000 chassis
takes one optional witness sled (Dell's VD-4000z manual).

Stand-ins and assumptions: the recounted weights (3 for the surviving copy,
1 for the witness, 1 for the failed node) are chosen only to give the
survivor a majority; real vSAN assigns its own numbers. That the VMs come back
when the link returns with node A still down is the vote rule applied, not a
sequence any of those pages walks through. VM count, watts and timings are
illustrative. Only whole-node and witness faults are modelled: what
protection inside a node (secondary failures to tolerate) does for disk
faults is left out.
"""

from __future__ import annotations

from typing import NamedTuple

from .leveling import L
from .models import FirstRunState, Scenario, SourceLink

TWO_NODE_ID = "two-node"
NODE_FIRST_ID = "two-node-node-first"

PHASE_ORDER = [
    "healthy", "witness-lost", "node-lost", "witness-back", "restart",
    "node-back", "restored",
]
NODE_FIRST_PHASES = [
    "healthy", "node-lost", "recount", "witness-lost", "witness-back",
    "node-back", "restored",
]

# Illustrative: 24 virtual machines, 12 running on each node.
VMS = 24
VMS_PER_NODE = 12


class Votes(NamedTuple):
    node_a: int
    node_b: int
    witness: int


#: One object as vSAN first places it: one vote each. (Real vSAN hands out
#: more than one vote per component; the ratio is what this models.)
EQUAL_VOTES = Votes(1, 1, 1)

#: After node A has failed and the votes have been recounted. A stand-in: the
#: only property used is that node B's 3 is a majority of 5 by itself.
RECOUNTED_VOTES = Votes(node_a=1, node_b=3, witness=1)


def votes_reachable(node_a: bool, node_b: bool, witness: bool, votes: Votes = EQUAL_VOTES) -> int:
    return sum(v for up, v in zip((node_a, node_b, witness), votes) if up)


def votes_needed(votes: Votes = EQUAL_VOTES) -> int:
    """More than half of all the votes."""
    return sum(votes) // 2 + 1


def data_copies(node_a: bool, node_b: bool) -> int:
    return int(node_a) + int(node_b)


def available(node_a: bool, node_b: bool, witness: bool, votes: Votes = EQUAL_VOTES) -> bool:
    """May the object be read and written? A majority of votes, and at least
    one full data copy among what can be reached."""
    return (
        votes_reachable(node_a, node_b, witness, votes) >= votes_needed(votes)
        and data_copies(node_a, node_b) >= 1
    )


def truth_table() -> list[dict]:
    """All eight up/down combinations, before any vote recount."""
    return [
        {
            "nodeA": a,
            "nodeB": b,
            "witness": w,
            "votesReachable": votes_reachable(a, b, w),
            "votesNeeded": votes_needed(),
            "dataCopies": data_copies(a, b),
            "available": available(a, b, w),
        }
        for a in (True, False)
        for b in (True, False)
        for w in (True, False)
    ]


SOURCES = [
    SourceLink(
        label="VMware: vSAN 2-Node Cluster Guide (Adaptive Quorum Control)",
        url="https://www.vmware.com/docs/vmw-vsan-2-node-cluster-guide",
    ),
    SourceLink(
        label="VMware: vSAN Stretched Cluster Guide (recount, HA restart needs quorum)",
        url="https://www.vmware.com/docs/vsan-stretched-cluster-guide",
    ),
    SourceLink(
        label="Duncan Epping, Yellow Bricks: vSAN component vote recalculation with Witness Resilience, the follow up (21 Mar 2025)",
        url="https://www.yellow-bricks.com/2025/03/21/vsan-component-vote-recalculation-with-witness-resilience-the-follow-up/",
    ),
    SourceLink(
        label="vxworld: 2-Node vSAN HA testing, failure scenarios explained (28 Mar 2025, one lab's test)",
        url="https://vxworld.co.uk/2025/03/28/2-node-vsan-ha-testing-failure-scenarios-explained/",
    ),
    SourceLink(
        label="Dell VxRail VD-4000z manual: configurations and features (the witness sled)",
        url="https://www.dell.com/support/manuals/en-us/vxrail-appliance-series/vxr_p_vd-4000z/configurations-and-features?guid=guid-46bf6d18-8d23-4248-86ae-49e6438ca417&lang=en-us",
    ),
]


TWO_NODE = Scenario(
    id=TWO_NODE_ID,
    title="Two nodes: witness link lost, then a node",
    kind="failure",
    summary=L(
        novice=(
            "A small site has two servers and a third voter, called the "
            "witness, far away. First the line to the witness fails and "
            "nothing seems to change. Then one server fails. The other server "
            "has a complete copy of the data, and its virtual machines stop "
            "anyway, because it can no longer get a majority of the votes. "
            "They start again when the line is repaired."
        ),
        standard=(
            "A two-node site with a remote witness. The witness link fails and "
            "nothing changes; then node A fails and every VM stops, although "
            "node B holds a complete copy: one vote of three. Restoring the "
            "link brings the VMs back on node B, with node A still down. No "
            "data is lost at any point."
        ),
        expert=(
            "Two-node, witness-first double fault. No recount on witness loss, "
            "so node A's failure leaves 1 of 3 votes: objects inaccessible "
            "with an intact replica. Witness link restore regains quorum and "
            "HA restarts on B."
        ),
    ),
    hero="Votes reachable out of votes needed, against complete copies of the data.",
    phases=PHASE_ORDER,
    sources=SOURCES,
)

NODE_FIRST = Scenario(
    id=NODE_FIRST_ID,
    title="Two nodes: a node lost, then the witness link (control)",
    kind="failure",
    summary=L(
        novice=(
            "The same two failures in the other order. One server fails first. "
            "The storage software then counts the votes again and gives the "
            "working server enough to decide alone. When the line to the "
            "witness fails afterwards, the virtual machines keep running."
        ),
        standard=(
            "The control for the order: node A fails first, then the witness "
            "link. vSAN recounts the votes after the first failure, so node B "
            "holds a majority by itself and the VMs stay up through the "
            "second. The same two faults that stop the site in the other "
            "order."
        ),
        expert=(
            "Node-first order: Adaptive Quorum Control moves the majority to "
            "the surviving replica, and the later witness loss is survived. "
            "Not true of a simultaneous failure, or one inside the recount."
        ),
    ),
    hero="The same two faults, and the VMs keep running.",
    phases=NODE_FIRST_PHASES,
    sources=SOURCES,
)

SCENARIOS = [TWO_NODE, NODE_FIRST]


# --- region sets (ids from TWO_NODE_ANATOMY) --------------------------------

_KINDS = ["storage", "boot", "mgmt", "memory", "compute", "network", "power"]
NODE_A = [f"{k}-n1" for k in _KINDS]
NODE_B = [f"{k}-n2" for k in _KINDS]
FABRIC = ["tor-a", "tor-b"]
WITNESS = ["wan-link", "witness"]


def _node(s: str, *kinds: str) -> list[str]:
    return [f"{k}-{s}" for k in kinds]


# A node running VMs, and a node that is up with nothing it can run.
_RUNNING = ("compute", "memory", "storage", "network", "power")
_IDLE = ("storage", "network", "power", "mgmt")


def _state(
    step: int,
    phase: str,
    label: str,
    description: str,
    *,
    up: tuple[bool, bool, bool],
    elapsed: int,
    vms: int,
    active: list[str],
    votes: Votes = EQUAL_VOTES,
    copies: int | None = None,
    watts: int = 900,
    cycle_cost: int = 1,
) -> FirstRunState:
    """One step. ``up`` is (node A, node B, witness reachable). ``copies``
    overrides the healthy-copy count while a returned node is still stale."""
    a, b, w = up
    failed = ([] if a else NODE_A) + ([] if b else NODE_B) + ([] if w else ["wan-link"])
    assert vms == 0 or available(a, b, w, votes), label
    return FirstRunState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=active,
        failed_regions=failed,
        power_watts=watts,
        # The cluster was built long ago; nothing here draws this field.
        progress_percent=100,
        elapsed_seconds=elapsed,
        cycle_cost=cycle_cost,
        vms_running=vms,
        votes_reachable=votes_reachable(a, b, w, votes),
        votes_needed=votes_needed(votes),
        votes_total=sum(votes),
        data_copies_healthy=data_copies(a, b) if copies is None else copies,
    )


def _healthy(step: int) -> FirstRunState:
    return _state(
        step,
        "healthy",
        "Two nodes and a witness, all reachable",
        L(
            novice=(
                "A small site runs 24 virtual machines on two servers, node A "
                "and node B, 12 on each. Every piece of data is written to "
                "both, so each server holds a complete copy. A third party, "
                "the witness, runs at head office. It holds no copy of the "
                "data, only a vote. Each piece of data has three votes: node "
                "A, node B and the witness. It may be used while at least two "
                "of the three can be reached and at least one complete copy "
                "is among them. The VM count, watts and timings are "
                "illustrative."
            ),
            standard=(
                "A two-node VxRail site: 24 VMs, 12 a node. Each object has a "
                "data copy on node A, a copy on node B and a witness "
                "component on a witness host at another site: three votes. "
                "The object is available while two can be reached and at "
                "least one full copy is among them. Only whole-node and "
                "witness faults are followed here; disk faults inside a node "
                "are a separate protection setting. VM count, watts and "
                "timings are illustrative."
            ),
            expert=(
                "Two-node, FTT=1 mirror plus witness component, 1-1-1 votes. "
                "Node and witness faults only. Figures illustrative."
            ),
        ),
        up=(True, True, True),
        elapsed=0,
        vms=VMS,
        active=[*_node("n1", *_RUNNING), *_node("n2", *_RUNNING), *FABRIC, *WITNESS],
    )


def _restored(step: int, elapsed: int) -> FirstRunState:
    return _state(
        step,
        "restored",
        "Healthy again: two copies, one vote each",
        L(
            novice=(
                "Node A has caught up. Both servers hold a current copy, the "
                "witness can be reached, and the site can once more lose any "
                "one of the three. A witness built into the chassis (the "
                "VD-4000 model offers one) would have removed the long line "
                "from the story. It would also sit in the same box as the "
                "servers, so one fault that takes the box takes the witness "
                "with it."
            ),
            standard=(
                "Node A has resynchronized and the site is back to one "
                "tolerated failure. The VD-4000 chassis can carry its own "
                "witness sled. That takes the WAN link out of the sum, and "
                "puts the witness in the same chassis as the nodes it judges, "
                "so a chassis fault takes both."
            ),
            expert=(
                "Resync complete, FTT=1 restored. An embedded witness sled "
                "(VD-4000) removes the WAN term and shares chassis fate."
            ),
        ),
        up=(True, True, True),
        elapsed=elapsed,
        vms=VMS,
        active=[*_node("n1", *_RUNNING), *_node("n2", *_RUNNING), *FABRIC, *WITNESS],
    )


def simulate_two_node() -> list[FirstRunState]:
    """The witness link first, then node A."""
    return [
        _healthy(0),
        _state(
            1,
            "witness-lost",
            "The link to the witness fails: nothing changes",
            L(
                novice=(
                    "The line to head office fails. Both servers can still "
                    "reach each other, so two of the three votes are present "
                    "and all 24 virtual machines keep running. Nobody at the "
                    "site would notice. But there is nothing to spare now: "
                    "the storage software does not count the votes again when "
                    "only the witness is lost."
                ),
                standard=(
                    "The WAN link to the witness drops. Nodes A and B hold two "
                    "of three votes and both copies, so all 24 VMs run on. "
                    "There is no margin left: losing the witness alone does "
                    "not trigger a vote recount, so each data copy still "
                    "carries one vote."
                ),
                expert=(
                    "Witness partitioned: 2 of 3, no recount on witness loss. "
                    "VMs unaffected, zero margin."
                ),
            ),
            up=(True, True, False),
            elapsed=600,
            vms=VMS,
            active=[*_node("n1", *_RUNNING), *_node("n2", *_RUNNING), *FABRIC],
            cycle_cost=2,
        ),
        _state(
            2,
            "node-lost",
            "Node A fails: every VM stops",
            L(
                novice=(
                    "Node A fails while the line is still down. Node B is "
                    "healthy and holds a complete copy of every piece of "
                    "data. It has one vote of three, which is not a majority, "
                    "so it may not use that copy: it cannot tell whether node "
                    "A is dead or merely out of touch and still writing. All "
                    "24 virtual machines stop, including the 12 that were "
                    "running on node B. Nothing is lost. The data is there "
                    "and cannot be used."
                ),
                standard=(
                    "With the witness still unreachable, node A fails. Node B "
                    "holds a complete, current copy and one vote of three. "
                    "Quorum is gone, so its objects are inaccessible: node A's "
                    "12 VMs cannot restart, and node B's own 12 lose their "
                    "disks. The rule exists so that two halves of a split "
                    "cluster can never both write. No data is lost."
                ),
                expert=(
                    "Second fault: 1 of 3. Objects inaccessible with one "
                    "intact replica; all 24 VMs down, no data loss. HA cannot "
                    "restart anything without quorum."
                ),
            ),
            up=(False, True, False),
            elapsed=1800,
            vms=0,
            active=[*_node("n2", *_IDLE), *FABRIC],
            watts=480,
            cycle_cost=4,
        ),
        _state(
            3,
            "witness-back",
            "Link repaired: node B and the witness make two votes",
            L(
                novice=(
                    "The line to head office is repaired. Node A is still "
                    "broken. Node B and the witness together hold two of the "
                    "three votes, and node B has a complete copy, so the data "
                    "may be used again. No new hardware was needed at the "
                    "site: what was missing was a vote."
                ),
                standard=(
                    "The WAN link returns with node A still down. Node B and "
                    "the witness make two of three, with one full copy, and "
                    "the objects become accessible again. The fix for a site "
                    "outage was a network repair somewhere else. (This step "
                    "is the vote rule applied; the sources do not walk "
                    "through it.)"
                ),
                expert=(
                    "Witness reachable: 2 of 3 with node B's replica, objects "
                    "accessible. Inferred from the vote rule."
                ),
            ),
            up=(False, True, True),
            elapsed=5400,
            vms=0,
            active=[*_node("n2", *_IDLE), *FABRIC, *WITNESS],
            watts=480,
        ),
        _state(
            4,
            "restart",
            "vSphere HA restarts the VMs on node B",
            L(
                novice=(
                    "The software that restarts virtual machines after a "
                    "failure, called vSphere HA, could do nothing until the "
                    "votes came back. Now it starts all 24 on node B. One "
                    "server can carry them only because half of each server "
                    "was kept free for this, which is what VMware recommends "
                    "for a two-server site."
                ),
                standard=(
                    "HA cannot restart VMs until quorum is re-established; "
                    "now it restarts all 24 on node B. That they fit is a "
                    "design choice made earlier: VMware's two-node guide "
                    "recommends admission control at 50% of CPU and memory, "
                    "and this trace assumes it."
                ),
                expert=(
                    "Quorum back, HA restarts 24 VMs on B, assuming 50% "
                    "admission control."
                ),
            ),
            up=(False, True, True),
            elapsed=5700,
            vms=VMS,
            active=[*_node("n2", *_RUNNING, "mgmt"), *FABRIC, *WITNESS],
            watts=600,
            cycle_cost=2,
        ),
        _state(
            5,
            "node-back",
            "Node A returns and resynchronizes",
            L(
                novice=(
                    "Node A is repaired and switched on. Its copy is out of "
                    "date: it missed everything written since the virtual "
                    "machines started again. The storage software copies "
                    "those changes across from node B. Until it has finished "
                    "there is still only one current copy."
                ),
                standard=(
                    "Node A rejoins and its vote is back, but its copy is "
                    "stale. vSAN resynchronizes the writes made while it was "
                    "away; until that finishes there is one healthy copy, "
                    "and losing node B now would stop the site."
                ),
                expert=(
                    "Node A back, three votes reachable, one current replica "
                    "until resync completes."
                ),
            ),
            up=(True, True, True),
            copies=1,
            elapsed=9000,
            vms=VMS,
            active=[*_node("n1", "storage", "network", "power", "mgmt"),
                    *_node("n2", *_RUNNING), *FABRIC, *WITNESS],
            watts=880,
            cycle_cost=3,
        ),
        _restored(6, 10800),
    ]


def simulate_node_first() -> list[FirstRunState]:
    """The control: node A first, then the witness link."""
    return [
        _healthy(0),
        _state(
            1,
            "node-lost",
            "Node A fails: node B and the witness still agree",
            L(
                novice=(
                    "This time a server fails first, while the line to head "
                    "office works. Node B and the witness are two of the "
                    "three votes, so node B may carry on. Its 12 virtual "
                    "machines never stop. The 12 that were on node A have "
                    "stopped with it and are about to be started again."
                ),
                standard=(
                    "Node A fails with the witness reachable. Node B and the "
                    "witness hold two of three votes, so node B's 12 VMs run "
                    "on and node A's 12 go down with their host, for HA to "
                    "restart."
                ),
                expert="First fault, node A: 2 of 3, B's VMs unaffected.",
            ),
            up=(False, True, True),
            elapsed=600,
            vms=VMS_PER_NODE,
            active=[*_node("n2", *_RUNNING), *FABRIC, *WITNESS],
            watts=520,
        ),
        _state(
            2,
            "recount",
            "vSAN recounts the votes; HA restarts node A's VMs",
            L(
                novice=(
                    "While node A is down, the storage software counts the "
                    "votes again and gives node B's copy more weight, enough "
                    "to be a majority by itself. This takes from a few "
                    "seconds to a few minutes. The other 12 virtual machines "
                    "are started on node B, so all 24 are running. The exact "
                    "vote numbers shown are stand-ins."
                ),
                standard=(
                    "Adaptive Quorum Control (vSAN 7.0 U3 and later) adjusts "
                    "the votes of each object toward the side that still has "
                    "quorum, which takes from seconds to minutes. Node B's "
                    "copy now holds a majority by itself (shown as 3 of 5; "
                    "real vote numbers differ). HA restarts node A's 12 VMs "
                    "on node B."
                ),
                expert=(
                    "Adaptive Quorum Control shifts the majority to B's "
                    "replica (weights here are stand-ins). HA restart "
                    "complete, 24 VMs on B."
                ),
            ),
            up=(False, True, True),
            votes=RECOUNTED_VOTES,
            elapsed=900,
            vms=VMS,
            active=[*_node("n2", *_RUNNING, "mgmt"), *FABRIC, *WITNESS],
            watts=600,
            cycle_cost=2,
        ),
        _state(
            3,
            "witness-lost",
            "The witness link fails too: the VMs keep running",
            L(
                novice=(
                    "Now the line to head office fails as well. These are the "
                    "same two failures as in the other order, and there the "
                    "site stopped. Here node B already holds a majority, so "
                    "all 24 virtual machines keep running. It matters that "
                    "the second failure came after the recount: two failures "
                    "at the same moment would still stop the site."
                ),
                standard=(
                    "The witness link drops after the recount. Node B holds a "
                    "majority alone, and all 24 VMs run on: the same two "
                    "faults that stop the site in the other order. It does "
                    "not cover a simultaneous double failure, or a second one "
                    "that arrives before the recount finishes."
                ),
                expert=(
                    "Witness lost post-recount: still quorate, 24 VMs up. No "
                    "cover for simultaneous or in-recount double faults."
                ),
            ),
            up=(False, True, False),
            votes=RECOUNTED_VOTES,
            elapsed=1800,
            vms=VMS,
            active=[*_node("n2", *_RUNNING), *FABRIC],
            watts=600,
            cycle_cost=4,
        ),
        _state(
            4,
            "witness-back",
            "Link repaired: nothing to restart",
            L(
                novice=(
                    "The line is repaired. Nothing has to start again, "
                    "because nothing stopped."
                ),
                standard=(
                    "The WAN link returns. No VM has to restart; the witness "
                    "is simply reachable again."
                ),
                expert="Witness reachable; no VM impact.",
            ),
            up=(False, True, True),
            votes=RECOUNTED_VOTES,
            elapsed=5400,
            vms=VMS,
            active=[*_node("n2", *_RUNNING), *FABRIC, *WITNESS],
            watts=600,
        ),
        _state(
            5,
            "node-back",
            "Node A returns and resynchronizes",
            L(
                novice=(
                    "Node A is repaired and switched on. The storage software "
                    "copies across everything it missed, and until then there "
                    "is one current copy."
                ),
                standard=(
                    "Node A rejoins with a stale copy, and vSAN "
                    "resynchronizes it from node B. One healthy copy until "
                    "that finishes."
                ),
                expert="Node A back; one current replica until resync completes.",
            ),
            up=(True, True, True),
            votes=RECOUNTED_VOTES,
            copies=1,
            elapsed=9000,
            vms=VMS,
            active=[*_node("n1", "storage", "network", "power", "mgmt"),
                    *_node("n2", *_RUNNING), *FABRIC, *WITNESS],
            watts=880,
            cycle_cost=3,
        ),
        _restored(6, 10800),
    ]


TRACES = {
    TWO_NODE_ID: simulate_two_node,
    NODE_FIRST_ID: simulate_node_first,
}
