"""``scenario=second-node``: a second node dies a week after the first.

Steps 0 to 7 are the default trace's (the same pool, the same first loss),
with the fill level carried on each and two of them reworded. Steps 8 to 10
are the second failure, arriving after the first rebuild has finished, so no
data is lost at either fill. Whether protection returns to 100 % is decided by
``capacity``: at 70 % of usable it does, at 90 % it stops at 78 %.

Pure, like the engine. Client I/O is the engine's 300 thousand per node,
illustrative.
"""

from __future__ import annotations

from . import capacity
from .engine import ALL_NODES, simulate
from .leveling import L
from .models import (
    Capacity,
    CapacityStep,
    ClusterState,
    Scenario,
    SecondLossThreshold,
    SourceLink,
)

SECOND_FAILED_NODE = "node-5"
SECOND_SURVIVORS = ALL_NODES[:4]

PER_NODE_KIOPS = 300  # the engine's 1,800k over six nodes
#: The engine's first rebuild runs at 1,380k of 1,500k; the second is scaled.
REBUILD_IOPS = PER_NODE_KIOPS * 4 * 1380 // 1500
WEEK_S = 7 * 24 * 3600


def _io_text(fill: int) -> str:
    data = f"{float(capacity.data_stored(fill)):g}"
    raw = f"{float(2 * capacity.data_stored(fill)):g}"
    return L(
        novice=(
            f"Months of use have filled the pool to {fill} percent of what it "
            f"can hold (the trace's clock skips them). Count in machines' worth "
            f"of disk space: six machines, one kept empty as a spare, and two "
            f"copies of everything in the other five leaves room for 2.5 of "
            f"data. There is {data} of data in it now, taking {raw} with its "
            f"copies. Speed is the usual 1,800 thousand requests a second. "
            f"Nothing looks different at either fill level yet."
        ),
        plain=(
            f"Months of use have filled the pool to {fill}% of its usable space "
            f"(the trace's clock skips them). In nodes' worth of disk: six "
            f"nodes, one held as spare, two copies in the other five, so room "
            f"for 2.5 of data. It holds {data}, which takes {raw} with the "
            f"second copies. Client I/O is the usual 1,800k, and nothing yet "
            f"tells the two fill levels apart."
        ),
        standard=(
            f"Months of use have filled the pool to {fill}% of its usable "
            f"capacity (the trace's clock skips them). Count in nodes' worth of "
            f"raw disk: six nodes, one reserved as spare and two copies in the "
            f"other five gives 2.5 units of usable data. The pool holds {data}, "
            f"which occupies {raw} with its second copies. Client I/O is the "
            f"usual 1,800k and nothing on a performance chart separates this "
            f"fill level from any other."
        ),
        technical=(
            f"Pool at {fill}% of usable (months elapsed, off the trace clock): "
            f"{data} node-units of data, {raw} raw with mirrors, one unit of "
            f"spare, 2.5 usable. Steady 1,800k; fill is invisible to I/O."
        ),
        expert=(
            f"{fill}% of usable: {data} data, {raw} raw of 6, 1 spare. "
            f"1,800k; fill invisible to I/O."
        ),
    )


def _rebalanced_text(fill: int) -> str:
    threshold = round(100 * capacity.second_loss_threshold(capacity.POOL_NODES))
    raw = f"{float(2 * capacity.data_stored(fill)):g}"
    return L(
        novice=(
            f"Every piece of data has two copies again, on five machines. The "
            f"repair used up the spare: the empty space held back for a failure "
            f"is now full of rebuilt copies. The two copies need {raw} machines' "
            f"worth of room and five are left. Until the dead machine is "
            f"replaced, the pool has nothing set aside for a next one. With the "
            f"pool {fill} percent full, what happens next depends on one number: "
            f"six machines can lose a second one and repair it completely only "
            f"if they were no more than {threshold} percent full."
        ),
        plain=(
            f"Full protection is back on five nodes, and the spare is spent: "
            f"the reserve now holds rebuilt copies. They need {raw} nodes' worth "
            f"of the five left. Until node 6 is replaced nothing is set aside "
            f"for another loss. This pool is {fill}% full, and a second loss can "
            f"be repaired in full only at {threshold}% or less."
        ),
        standard=(
            f"Full protection is restored on five nodes, and the spare is now "
            f"spent: the reserve is where the rebuilt copies went. The two "
            f"copies occupy {raw} of the five nodes' worth left. Until node 6 "
            f"is replaced, or a new spare percentage is made good with more "
            f"capacity, nothing is set aside for the next failure. This pool is "
            f"{fill}% full; on six nodes a second loss can be repaired in full "
            f"only at {threshold}% or less, a line drawn when the pool was "
            f"filled and not when the node died."
        ),
        technical=(
            f"Redundancy restored on n-1; spare consumed. Mirrors occupy {raw} "
            f"of 5 units, no reserve until node replacement. Fill {fill}%; "
            f"second sequential loss is fully repairable only at "
            f"<= (n-2)/(n-1) = {threshold}%."
        ),
        expert=(
            f"Restored on n-1, spare gone; {raw}/5 raw. Fill {fill}% against a "
            f"(n-2)/(n-1) = {threshold}% line."
        ),
    )


def _second_failure_text(fill: int) -> str:
    return L(
        novice=(
            f"A week later, before anyone has replaced node 6, node 5 stops "
            f"too. Because the first repair had finished, every piece node 5 "
            f"held has its other copy on one of the four that remain, so nothing "
            f"is lost. But two in every five pieces are now down to one copy, "
            f"and there is no spare left. The pool is {fill} percent full, and "
            f"four machines' worth of disk is all there is to repair into. "
            f"Speed falls to 1,200 thousand requests a second."
        ),
        plain=(
            f"A week later, with node 6 still not replaced, node 5 dies. The "
            f"first rebuild had finished, so every chunk on node 5 has its other "
            f"copy on one of the four survivors and no data is lost. Two chunks "
            f"in five are down to one copy, there is no spare, and four nodes' "
            f"worth of raw is all the {fill}%-full pool has to repair into. "
            f"Client I/O falls to 1,200k."
        ),
        standard=(
            f"A week later, with node 6 still not replaced, node 5 stops "
            f"answering. The first rebuild had finished, so every chunk on node "
            f"5 has its other copy on one of the four survivors: no data is "
            f"lost. Two chunks in five are single-copy, there is no spare to "
            f"land in, and four nodes' worth of raw capacity is all a pool "
            f"{fill}% full has to repair into. Client I/O falls to 1,200k, four "
            f"nodes' worth."
        ),
        technical=(
            f"Second sequential node loss, a week on, node 6 unreplaced. Prior "
            f"rebuild complete, so no data loss; 2/5 of chunks single-copy, "
            f"spare zero, 4 raw units at {fill}% fill. 1,200k."
        ),
        expert=(
            f"Second sequential loss: no data loss, 40% single-copy, no spare, "
            f"4 raw at {fill}%. 1,200k."
        ),
    )


def _second_rebuild_text(fill: int) -> str:
    raw = f"{float(2 * capacity.data_stored(fill)):g}"
    return L(
        novice=(
            f"The four survivors repair together, as the five did before. Two "
            f"copies of this pool's data need {raw} machines' worth of room and "
            f"there are four. Speed is about 1,104 thousand requests a second "
            f"while the repair runs, a made-up figure scaled from the first one."
        ),
        plain=(
            f"All four survivors rebuild at once. Both copies of this pool's "
            f"data need {raw} nodes' worth of raw, and four exist. Client I/O is "
            f"about 1,104k during the repair, an illustrative figure scaled from "
            f"the first rebuild."
        ),
        standard=(
            f"All four survivors rebuild at once, exactly as five did the first "
            f"time. The mechanism is unchanged; only the arithmetic is tighter. "
            f"Two copies of this pool's data need {raw} nodes' worth of raw "
            f"capacity and four exist. Client I/O is about 1,104k while the "
            f"repair runs, scaled from the first rebuild and illustrative."
        ),
        technical=(
            f"Many-to-many rebuild over 4; mirrors need {raw} of 4 raw units. "
            f"~1,104k under rebuild load (scaled, illustrative)."
        ),
        expert=f"4-way rebuild; need {raw}, have 4. ~1,104k (scaled).",
    )


def _repaired_text(fill: int) -> str:
    raw = f"{float(2 * capacity.data_stored(fill)):g}"
    return L(
        novice=(
            f"Everything has two copies again. It fitted because the pool was "
            f"only {fill} percent full: {raw} machines' worth of copies in four "
            f"machines. The pool is now nearly full and has no spare, so it "
            f"wants replacement machines, but no data was ever down to one copy "
            f"for longer than a repair."
        ),
        plain=(
            f"Protection is back to 100%. It fitted because the pool was "
            f"{fill}% full: {raw} nodes' worth of copies into four. There is "
            f"little room and no spare left, so replacements are due."
        ),
        standard=(
            f"Protection is back to 100% on four nodes. It fitted because of a "
            f"fill level chosen long before either failure: at {fill}% the two "
            f"copies need {raw} of the four nodes' worth that remain. The pool "
            f"has no spare and little free space, so replacing the dead nodes "
            f"is now the urgent job."
        ),
        technical=(
            f"100% on n-2: {raw} of 4 raw units at {fill}% fill. No spare, "
            f"thin headroom; replace nodes."
        ),
        expert=f"Restored on n-2 ({raw}/4). No spare; add nodes.",
    )


def _degraded_text(fill: int, percent: int) -> str:
    raw = f"{float(2 * capacity.data_stored(fill)):g}"
    short = f"{float(capacity.shortfall(4, fill)):g}"
    single = 100 - percent
    return L(
        novice=(
            f"The repair stops short. Two copies would need {raw} machines' "
            f"worth of room and there are four, so {short} of a machine's worth "
            f"of copies has nowhere to go. About {single} percent of the data "
            f"is left with a single copy and stays that way until machines are "
            f"added: losing a third one now would lose data. Clients are still "
            f"being served. The pool got this full because new space kept being "
            f"used past the warning level, {fill} percent, or the warnings were "
            f"ignored."
        ),
        plain=(
            f"The rebuild runs out of room. Both copies need {raw} nodes' worth "
            f"and four exist, {short} short, so about {single}% of chunks stay "
            f"single-copy until capacity is added; a third loss would now lose "
            f"data. I/O continues. A {fill}%-full pool means thin volumes grew "
            f"into it or alerts were ignored."
        ),
        standard=(
            f"The rebuild runs out of room and protection settles at {percent}%. "
            f"Two copies need {raw} nodes' worth and four exist: {short} short, "
            f"which leaves {single}% of chunks single-copy until capacity is "
            f"added. A third loss now would lose data. Clients are still "
            f"served. A {fill}% fill is Dell's default critical capacity alert "
            f"level, so a real pool gets here when thin volumes grow into it or "
            f"the alerts are ignored."
        ),
        technical=(
            f"Rebuild capacity-bound: need {raw}, have 4, {short} short; "
            f"{single}% of chunks single-copy until capacity is added. A further "
            f"loss is data loss. {fill}% is the default critical alert "
            f"threshold (thin growth or ignored alerts)."
        ),
        expert=(
            f"Capacity-bound at {percent}% ({short} units short); next loss "
            f"loses data. {fill}% = default critical threshold."
        ),
    )


def simulate_second_node(fill: int = 90) -> list[ClusterState]:
    """The default trace to its rebalanced step, then a second loss."""
    if fill not in capacity.FILLS:
        raise ValueError(f"fill must be one of {capacity.FILLS}, got {fill}")
    reworded = {
        "io": {"label": f"Months later: the pool is {fill}% full",
               "description": _io_text(fill)},
        "rebalanced": {"label": "Full protection restored, spare spent",
                       "description": _rebalanced_text(fill)},
    }
    trace = []
    for s in simulate()[:8]:
        written = s.phase not in ("off", "cluster", "pool", "volumes")
        spare = 0 if s.phase in ("off", "cluster", "rebuild", "rebalanced") else 1
        trace.append(s.model_copy(update={
            **reworded.get(s.phase, {}),
            "fill_pct": fill if written else 0,
            "spare_nodes_free": spare,
        }))

    at_loss = round(100 * capacity.protected_at_loss(5))
    final = round(100 * capacity.protected_after_rebuild(4, fill))
    start = trace[-1].elapsed_seconds + WEEK_S
    lit = [*SECOND_SURVIVORS, "clients", "fabric", "mdm", "protection"]
    common = {"nodes_online": 4, "fill_pct": fill, "spare_nodes_free": 0}
    repaired = final == 100
    trace += [
        ClusterState(
            step=8, phase="failure",
            label="A week later, a second node dies",
            description=_second_failure_text(fill),
            active_regions=lit, rebuild_participants=0,
            iops_thousands=PER_NODE_KIOPS * 4, protected_percent=at_loss,
            elapsed_seconds=start, **common,
        ),
        ClusterState(
            step=9, phase="rebuild",
            label="Four survivors rebuild into what room is left",
            description=_second_rebuild_text(fill),
            active_regions=lit, rebuild_participants=4,
            iops_thousands=REBUILD_IOPS,
            protected_percent=(at_loss + final) // 2,
            elapsed_seconds=start + 60, cycle_cost=3, **common,
        ),
        ClusterState(
            step=10, phase="steady",
            label=("Full protection on four nodes" if repaired
                   else f"No room left: protection stays at {final}%"),
            description=(_repaired_text(fill) if repaired
                         else _degraded_text(fill, final)),
            active_regions=[*SECOND_SURVIVORS, "clients", "fabric",
                            *([] if repaired else ["protection"])],
            rebuild_participants=0, iops_thousands=PER_NODE_KIOPS * 4,
            protected_percent=final, elapsed_seconds=start + 200, **common,
        ),
    ]
    return trace


def capacity_for(fill: int) -> Capacity:
    """The capacity bar's rows for the scenario trace, and the threshold card."""
    trace = simulate_second_node(fill)
    rows = []
    for s in trace:
        if s.phase in ("off", "cluster"):
            continue
        # The end state is exact; the steps on the way use the trace's percent.
        protected = (capacity.protected_after_rebuild(s.nodes_online, fill)
                     if s.step == trace[-1].step
                     else capacity.Fraction(s.protected_percent, 100))
        rows.append(CapacityStep(step=s.step, **capacity.split(
            s.nodes_online, s.fill_pct, protected, s.spare_nodes_free)))
    return Capacity(
        fill_pct=fill,
        pool_nodes=capacity.POOL_NODES,
        usable=float(capacity.usable_data()),
        steps=rows,
        thresholds=[
            SecondLossThreshold(
                nodes=n, percent=round(100 * capacity.second_loss_threshold(n)))
            for n in capacity.CARD_NODES
        ],
        note=L(
            novice=(
                "Sizes are counted in one machine's worth of disk, with all "
                "machines the same size. The model assumes any empty space can "
                "take a rebuilt copy, even on a machine that is nearly full. "
                "The fill levels are examples."
            ),
            standard=(
                "Units are one node's raw capacity; nodes are assumed equal. The "
                "model assumes every free raw unit can take a rebuilt copy, "
                "beyond the spare and up to full nodes: Dell Community replies "
                "say a rebuild borrows unallocated space, but no Dell document "
                "read here says so. The fill levels are illustrative."
            ),
            expert=(
                "Node-units, equal nodes. Assumes all free raw is rebuild target "
                "(community-reported, not documented). Fills illustrative."
            ),
        ),
    )


DEFAULT_PHASES = ["off", "cluster", "pool", "volumes", "io",
                  "failure", "rebuild", "rebalanced", "steady"]

SOURCES = [
    SourceLink(
        label="Dell KB 000219120: PowerFlex, how to calculate spare capacity",
        url="https://www.dell.com/support/kbdoc/en-us/000219120/powerflex-how-to-calculate-spare-capacity",
    ),
    SourceLink(
        label="Dell KB 000025301: exceeding the critical capacity threshold",
        url="https://www.dell.com/support/kbdoc/en-us/000025301/exceeded-critical-capacity-threshold-impact",
    ),
    SourceLink(
        label="dell/ansible-powerflex: storage pool module (alert thresholds exclude spare)",
        url="https://github.com/dell/ansible-powerflex/blob/main/docs/modules/storagepool.rst",
    ),
    SourceLink(
        label="Dell Community: PowerFlex spare and RAID1 (community replies, not documentation)",
        url="https://www.dell.com/community/VxFlex-OS-ScaleIO/Question-on-PowerFlex-Spare-and-Raid1/td-p/7814475",
    ),
]

SCENARIOS = [
    Scenario(
        id="node-loss",
        title="One node lost",
        kind="happy",
        summary=L(
            novice=(
                "Six servers form a pool, one dies, and the other five make new "
                "copies of everything it held."
            ),
            standard=(
                "A pool is built, loses one node and rebuilds to full protection "
                "on the other five."
            ),
            expert="One node loss; full many-to-many rebuild on n-1.",
        ),
        hero="protected",
        phases=DEFAULT_PHASES,
    ),
    Scenario(
        id="second-node",
        title="A second node, a week later",
        kind="failure",
        summary=L(
            novice=(
                "The first repair uses up the spare space. When a second server "
                "dies a week later, whether everything gets two copies again "
                "depends on how full the pool was. Compare 70 and 90 percent."
            ),
            standard=(
                "The first node loss spends the spare. Whether a second one, a "
                "week later, is repaired in full depends on a fill level chosen "
                "months earlier: compare 70% and 90%."
            ),
            expert=(
                "Sequential second loss with the spare consumed; mirrored pool, "
                "70% against 90% fill, line at (n-2)/(n-1)."
            ),
        ),
        hero="protected",
        phases=DEFAULT_PHASES[:8] + ["failure", "rebuild", "steady"],
        sources=SOURCES,
    ),
]
