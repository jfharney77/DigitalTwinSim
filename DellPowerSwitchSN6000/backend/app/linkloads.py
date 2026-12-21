"""Load on every drawn uplink of the healthy trace (DCI-291). Pure.

The trace says how busy the busiest link is; the map has eight leaf-spine
lines. This module gives each of them a load on the four traffic steps, so
the renderer can draw the pile-up on spine 1 and the spread across both
spines. The numbers are chosen, like the trace's own, and four rules keep
them honest against it (``tests/test_linkloads.py``):

1. the largest load on a step is the trace's ``peak_link_percent``, and on
   the congestion step the hot link carries it;
2. closure: each drawn line is a bundle of eight 800 Gb/s ports (6.4 Tb/s, an
   estimate: Dell states the port speed, not how many a leaf bonds to a
   spine), and the loads times the bundle sum to ``fabric_tbps`` within 0.5;
3. the demand into leaf 2 is conserved across the reroute: its two lines sum
   to 142 % of a link on the congestion step and on the reroute step;
4. PFC pauses land upstream: on the congestion step the paused lines are the
   three other leaves' uplinks into spine 1, never the hot link itself, and
   no line is paused on any other step.

It is served on its own route and is not a field of ``FabricState``: the
healthy trace stays byte-identical, and ``FabricState.paused_links`` already
carries the pause storm's ordered list.
"""

from __future__ import annotations

from .engine import HOT_LINK, simulate
from .leveling import L
from .models import DemandPart, DemandSplit, LinkLoadStep, LinkLoadsResponse

# One drawn leaf-spine line at 100 %: eight 800 Gb/s ports. An estimate; the
# pause-storm scenario uses the same figure (scenarios.UPLINK_TBPS).
BUNDLE_TBPS = 6.4

DEMAND_LEAF = "leaf-l2"

# Percent of a bundle, by phase, in the order l1..l4 x (s1, s2).
_LOADS: dict[str, tuple[int, ...]] = {
    "collective": (31, 30, 62, 34, 31, 30, 32, 31),
    "congestion": (40, 38, 98, 44, 39, 38, 40, 38),
    "reroute": (57, 57, 71, 71, 57, 57, 57, 57),
    "steady": (54, 53, 68, 64, 54, 53, 54, 53),
}

_LINKS = tuple(
    f"leaf-{leaf}:spine-{spine}"
    for leaf in ("l1", "l2", "l3", "l4")
    for spine in ("s1", "s2")
)

_NOTES = {
    "collective": L(
        novice=(
            "Each line between the two tiers of switches is drawn as thick as "
            "it is busy. All eight are about a third full, except the line "
            "from upper switch 1 down to rack 2's switch, which is already at "
            "62 %. These shares are chosen to illustrate, not measured."
        ),
        plain=(
            "Each leaf-to-spine line is as thick as its load. Seven sit near "
            "a third; spine 1's line to leaf 2 is at 62 %. The split is "
            "illustrative, chosen to add up to the trace's 18 Tb/s."
        ),
        standard=(
            "Every uplink is drawn as thick as its load. Seven are near 30 %; "
            "spine 1's link to leaf 2 is at 62 %. The per-link split is "
            "illustrative and sums to the trace's 18 Tb/s."
        ),
        technical=(
            "Per-uplink load: seven near 30 %, l2:s1 at 62 %. Illustrative "
            "split; closes on 18 Tb/s at 6.4 Tb/s a bundle."
        ),
        expert="Seven uplinks near 30 %, l2:s1 at 62 %; closes on 18 Tb/s.",
    ),
    "congestion": L(
        novice=(
            "Watch the bar beside rack 2. It is as long as the traffic that "
            "wants to reach rack 2: 142 % of one line. Almost all of it, "
            "98 %, has piled onto the line from upper switch 1, and only "
            "44 % uses the line from upper switch 2. The short double bars "
            "mark three other lines into upper switch 1: their senders are "
            "being told to stop and wait, although none of their traffic is "
            "going to rack 2."
        ),
        plain=(
            "Watch the bar beside rack 2: it is the demand into leaf 2, 142 % "
            "of a link, split 98 on spine 1 and 44 on spine 2. The double "
            "bars sit on the other leaves' uplinks into spine 1, where the "
            "pauses land: those senders are held although their traffic is "
            "not bound for rack 2."
        ),
        standard=(
            "Watch the bar beside rack 2: one demand of 142 % of a link, "
            "split 98 / 44 between spine 1 and spine 2. The pause marks sit "
            "on the uplinks from leaves 1, 3 and 4 into spine 1, not on the "
            "hot link: PFC stops the senders one hop behind the congestion, "
            "which is the cost to flows that were never part of it."
        ),
        technical=(
            "Demand into leaf 2 is 142 % of a link, split 98 / 44. PFC pause "
            "marks on l1, l3 and l4's uplinks into spine 1: the pause lands "
            "one hop upstream of the congested egress, on innocent flows."
        ),
        expert=(
            "Leaf-2 demand 142 %, split 98 / 44; pauses on the l1, l3, l4 "
            "uplinks into s1 (head-of-line blocking upstream)."
        ),
    ),
    "reroute": L(
        novice=(
            "Watch the bar beside rack 2 again. It is exactly as long as "
            "before, because the same amount of traffic still wants to reach "
            "rack 2. Only the split has changed: 71 % on each line. The work "
            "did not shrink. It spread. The pause marks are gone and every "
            "other line carries more than it did."
        ),
        plain=(
            "The bar beside rack 2 is the same length as on the last step, "
            "142 % of a link, now split 71 / 71. The work did not shrink, it "
            "spread. No sender is paused, and the other six uplinks rise "
            "from about 39 % to 57 %."
        ),
        standard=(
            "Watch the bar beside rack 2: same length, different split. The "
            "demand into leaf 2 is still 142 % of a link, now 71 / 71. The "
            "pause marks are gone and the other six uplinks rise to 57 %, "
            "which is where the fabric's 24 to 31 Tb/s comes from."
        ),
        technical=(
            "Leaf-2 demand unchanged at 142 %, split 71 / 71. No pauses; the "
            "six other uplinks rise from about 39 % to 57 %, the 24 to 31 "
            "Tb/s gain."
        ),
        expert="Leaf-2 demand 142 % conserved, split 71 / 71; pauses clear.",
    ),
    "steady": L(
        novice=(
            "The training job's usual traffic. All eight lines are between "
            "about half and two thirds full, and rack 2's two lines carry "
            "68 % and 64 %."
        ),
        plain=(
            "Steady traffic: every uplink between 53 % and 68 %, with leaf "
            "2's pair at 68 and 64."
        ),
        standard=(
            "Sustained traffic: every uplink between 53 % and 68 %, leaf 2's "
            "pair at 68 / 64, and nothing paused."
        ),
        technical="Steady: uplinks 53 to 68 %, leaf 2 at 68 / 64, no pauses.",
        expert="Uplinks 53 to 68 %; leaf 2 at 68 / 64.",
    ),
}


def loads_for(phase: str) -> dict[str, int]:
    """Per-link load for one phase of the healthy trace; empty before traffic."""
    return dict(zip(_LINKS, _LOADS.get(phase, ())))


def paused_for(phase: str) -> list[str]:
    """The uplinks PFC pauses: into the hot link's spine, from the other leaves."""
    if phase != "congestion":
        return []
    hot_leaf, hot_spine = HOT_LINK.split(":")
    return [
        link for link in _LINKS
        if link.endswith(f":{hot_spine}") and not link.startswith(f"{hot_leaf}:")
    ]


def demand_split(loads: dict[str, int], leaf: str = DEMAND_LEAF) -> DemandSplit | None:
    parts = [
        DemandPart(spine=link.split(":")[1], percent=pct)
        for link, pct in loads.items()
        if link.startswith(f"{leaf}:")
    ]
    if not parts:
        return None
    return DemandSplit(leaf=leaf, parts=parts, total_percent=sum(p.percent for p in parts))


def link_loads() -> LinkLoadsResponse:
    """One entry per step of the healthy trace."""
    steps = []
    for state in simulate():
        loads = loads_for(state.phase)
        steps.append(
            LinkLoadStep(
                step=state.step,
                phase=state.phase,
                link_load_percent=loads,
                pfc_paused_links=paused_for(state.phase) if state.pfc_pauses_per_sec else [],
                demand=demand_split(loads),
                total_tbps=round(sum(loads.values()) * BUNDLE_TBPS / 100, 2),
                note=_NOTES.get(state.phase, ""),
            )
        )
    return LinkLoadsResponse(
        bundle_tbps=BUNDLE_TBPS,
        bundle_note=(
            "One drawn line stands for eight 800 Gb/s ports, 6.4 Tb/s. The "
            "bundle size and every per-link share are the twin's estimates."
        ),
        demand_leaf=DEMAND_LEAF,
        steps=steps,
    )
