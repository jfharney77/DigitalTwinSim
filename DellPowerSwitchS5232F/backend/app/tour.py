"""The narrated tour of a row built on PowerSwitch S5232F-ON spines — pure
data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: seven beats
from two dark spines, through the sixteen leaves that fill their ports (the
signature beat), the 3:1 a leaf runs at, a reload that halves every leaf's
uplink, two more spines and sixteen more leaves, a failure that costs a
quarter, and the three packet rates Dell prints. The frontend player owns
the clock; nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``).

Every claim the scripts make is one the engine or the anatomy already makes;
the trace index named in each beat is the step whose description says the
same thing. The numbers are read from ``app.fabric``.

Layers (region id -> layer):

    0  what the spines join: leaf pairs and server ports
    1  the spines
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .fabric import (
    CAPACITY_GBPS,
    LEAF_UPLINKS,
    SPINE_PORTS,
    design,
    frame_bytes_at,
    leaf_down_gbps,
    line_rate_bpps,
)
from .leveling import L
from .models import RowAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "the-ports-size-the-fabric"

_BELOW = 0
_SPINES = 1

_TWO, _FOUR = design(2), design(4)
_FIRST = [f"pair-{i:02d}" for i in range(1, 9)]
_SECOND = [f"pair-{i:02d}" for i in range(9, 17)]
_DOWN = leaf_down_gbps()
_UP = LEAF_UPLINKS * 100
_RATE = f"{line_rate_bpps():.2f}"


def layer_map(anatomy: RowAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind."""
    return {r.id: (_SPINES if r.kind == "spine" else _BELOW) for r in anatomy.regions}


def build_tour(anatomy: RowAnatomy) -> Tour:
    """The S5232F-ON tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="a-row-as-a-network",
            title="A row of racks, seen as a network",
            script=L(
                novice=(
                    "This picture is a row of server racks, drawn as the "
                    "network that joins them. Each small box in the middle "
                    "is one rack's pair of switches, called leaves. The "
                    "servers plug into those. The wide boxes along the top "
                    "are spines: Dell PowerSwitch S5232F-ON switches. A "
                    "spine has no servers on it. Its only job is to join "
                    "the leaves to each other, so that a server in one "
                    "rack can talk to a server in any other. Two spines "
                    "are installed and two places are empty. Nothing is "
                    "cabled yet."
                ),
                standard=(
                    "A leaf-spine row, top to bottom: four spine "
                    "positions, two of them holding a PowerSwitch "
                    "S5232F-ON; sixteen positions for VLT leaf pairs; the "
                    "25 GbE server ports. Every leaf connects to every "
                    "spine and to nothing else upward. Dark and uncabled. "
                    "The tour fills the spines' ports, then takes spines "
                    "away."
                ),
                expert="Leaf-spine row on S5232F-ON spines, two of four fitted, uncabled.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_BELOW,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="thirty-two-ports",
            title="Thirty-two ports, all alike",
            script=L(
                novice=(
                    "Look at one spine. It is a flat box, one rack slot "
                    f"high, with {SPINE_PORTS} ports along its face, drawn "
                    "here as small squares. Each port carries 100 gigabits "
                    "per second. There are two slower ports as well, which "
                    "this picture leaves out. Every leaf in the row has "
                    "four cables going up, and with two spines it sends "
                    "two of them to each. So each leaf takes two squares "
                    "on each spine. That is all the information you need "
                    "to work out how many leaves this row can have."
                ),
                standard=(
                    f"One S5232F-ON: 1RU, {SPINE_PORTS} x 100 GbE QSFP28 "
                    "and 2 x 10 GbE SFP+ (Dell). In this twin a leaf has "
                    "four 100 GbE uplinks and spreads them evenly: two per "
                    "spine with two spines, one per spine with four. A "
                    "spine has no other ports to give, so its port count "
                    "over the links per leaf is the leaf count."
                ),
                expert=f"S5232F-ON: {SPINE_PORTS} x 100G. Leaves = {SPINE_PORTS} / links per leaf per spine.",
            ),
            camera=frame("spine-a", "spine-b", "pair-01", "pair-04"),
            region_ids=[],
            layer_reveal=_SPINES,
            trace_cursor=0,
            duration_ms=26_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        f"Each spine has {SPINE_PORTS} ports. Each leaf "
                        "uses two ports on each of the two spines. How "
                        "many leaves can this row have before the spines "
                        "are full?"
                    ),
                    standard=(
                        f"Two spines of {SPINE_PORTS} ports; each leaf "
                        "lands two links on each. How many leaves fit?"
                    ),
                    expert=f"2 spines x {SPINE_PORTS} ports, 2 links per leaf per spine: leaves?",
                ),
                choices=[
                    TourChoice(correct=True, text=L(
                        novice=f"{_TWO.leaves}. Thirty-two ports, two for each leaf",
                        standard=f"{_TWO.leaves}: 32 ports / 2 links per leaf",
                        expert=f"{_TWO.leaves}",
                    )),
                    TourChoice(text=L(
                        novice="32. One leaf for every port",
                        standard="32: one leaf per spine port",
                        expert="32",
                    )),
                    TourChoice(text=L(
                        novice="64. Two spines with 32 ports each",
                        standard="64: the two spines' ports added together",
                        expert="64",
                    )),
                ],
                explanation=L(
                    novice=(
                        f"{_TWO.leaves}. Every leaf has to reach every "
                        "spine, so adding a spine does not add room by "
                        "itself; each spine sees all the leaves. One "
                        "spine has 32 ports and each leaf takes two of "
                        f"them, which leaves room for {_TWO.leaves}. The "
                        "answer 32 is right only when a leaf uses one "
                        "port per spine, and that takes four spines."
                    ),
                    standard=(
                        f"{_TWO.leaves}. Every leaf lands on every spine, "
                        "so the ports of one spine bound the leaf count: "
                        f"32 / 2 = {_TWO.leaves}. 32 leaves needs one link "
                        "per leaf per spine, which with four uplinks "
                        "means four spines."
                    ),
                    expert=f"{_TWO.leaves} = 32 / 2. 32 needs 1 link per spine, so 4 spines.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The ports are the size of the fabric",
            script=L(
                novice=(
                    f"The cables are in, and the count is {_TWO.leaves} "
                    "leaves: eight racks with two leaves each. Every "
                    "square on both spines is now filled, all 32 ports "
                    "on each. A seventeenth leaf has nowhere to plug in. "
                    "So the size of this network was decided by the "
                    "number of ports on the front of the spine, before "
                    "anyone chose a server. Those "
                    f"{_TWO.leaves} leaves have {_TWO.server_ports} ports "
                    "for servers between them. To grow past that, the "
                    "row needs more spines, and you will see that happen."
                ),
                standard=(
                    f"{_TWO.leaves} leaves cabled, two links to each "
                    "spine: all 32 ports on each spine are used. "
                    f"32 / 2 = {_TWO.leaves} leaves, {_TWO.pairs} VLT "
                    f"pairs, {_TWO.server_ports} server ports at 25 GbE. "
                    "The spine's port count is the fabric's size; a "
                    "seventeenth leaf needs a third tier or fewer links "
                    "per spine."
                ),
                expert=f"{_TWO.leaves} leaves x 2 links = 32/32 ports per spine; {_TWO.server_ports} host ports.",
            ),
            camera=frame("spine-a", "spine-b", "pair-01", "pair-08", "pair-16"),
            region_ids=["spine-a", "spine-b", *_FIRST],
            layer_reveal=_SPINES,
            trace_cursor=1,
            duration_ms=28_000,
        ),
        TourStep(
            id="three-to-one",
            title="What one leaf can send upward",
            script=L(
                novice=(
                    "The row is in service. Now look at one leaf's sum. "
                    "It has 48 ports for servers at 25 gigabits each, "
                    f"which is {_DOWN:,} if they all send at once. Its "
                    f"four cables upward carry {_UP}. That is three "
                    "times more coming in than can leave the rack, and "
                    "engineers write it as 3 to 1. It works because "
                    "servers almost never all send at full speed "
                    "together. The leaf used here, and so this 3 to 1, "
                    "is this twin's example. The 32 ports on the spine "
                    "are Dell's."
                ),
                standard=(
                    f"In service. One leaf: 48 x 25 = {_DOWN:,} Gb/s "
                    f"server-facing over 4 x 100 = {_UP} Gb/s of uplink, "
                    "3:1. A dual-homed server has eight uplinks to leave "
                    "on across its pair. The leaf (an S5248F-ON with all "
                    "four QSFP28 ports up) is illustrative; the ratio "
                    "follows from it."
                ),
                expert=f"Leaf {_DOWN:,}/{_UP} Gb/s, 3:1 (illustrative leaf).",
            ),
            camera=frame("spine-a", "spine-b", "pair-01", "pair-08", "servers"),
            region_ids=["pair-01", "servers"],
            layer_reveal=_SPINES,
            trace_cursor=3,
            duration_ms=26_000,
        ),
        TourStep(
            id="half-goes-with-one-spine",
            title="One of two spines restarts",
            script=L(
                novice=(
                    "Spine B is restarted to load new software. Nothing "
                    "is cut off: every leaf still has its two cables to "
                    "spine A. But those two cables are half of what it "
                    f"had. Each leaf now has {_TWO.up_gbps_one_down} "
                    "gigabits upward where it had "
                    f"{_UP}, so the sum is 6 to 1 until spine B is back. "
                    "With only two spines, any work on one of them takes "
                    f"{_TWO.share_lost_pct:.0f}% of every rack's way out. "
                    "The counter of cut-off server ports stays at zero. "
                    "A row with a single spine would have lost all "
                    f"{_TWO.server_ports}."
                ),
                standard=(
                    "Spine B reloads. Each leaf keeps two links to spine "
                    f"A: {_TWO.up_gbps_one_down} Gb/s up, 6:1, "
                    f"{_TWO.share_lost_pct:.0f}% of its uplink gone for "
                    "the length of the reload. Server ports cut off: 0. "
                    f"Under a single spine: {_TWO.server_ports}."
                ),
                expert=f"N-1 of 2: {_TWO.up_gbps_one_down} Gb/s up, 6:1, 0 isolated.",
            ),
            camera=frame("spine-a", "spine-b", "pair-01", "pair-08", "servers"),
            region_ids=["spine-a", *_FIRST],
            layer_reveal=_SPINES,
            trace_cursor=4,
            duration_ms=28_000,
        ),
        TourStep(
            id="a-quarter-not-a-half",
            title="Four spines: twice the racks, and a smaller loss",
            script=L(
                novice=(
                    "Two more spines went in, and every leaf was "
                    "re-cabled to send one cable to each of the four. A "
                    "leaf now takes one square on a spine, not two, so "
                    f"each spine holds {_FOUR.leaves} leaves and the row "
                    f"grew to sixteen racks and {_FOUR.server_ports:,} "
                    "server ports. Each leaf's sum is still 3 to 1. Now "
                    "spine C has failed. Every leaf lost one cable of "
                    f"four: {_FOUR.up_gbps_one_down} gigabits left, 4 to "
                    f"1. That is {_FOUR.share_lost_pct:.0f}% gone where "
                    "two spines lost half. More spines bought a bigger "
                    "row and a gentler failure at once."
                ),
                standard=(
                    "Four spines, one link per leaf per spine: 32 / 1 = "
                    f"{_FOUR.leaves} leaves, {_FOUR.server_ports:,} "
                    "server ports, still 3:1. Spine C fails: each leaf "
                    f"has {_FOUR.up_gbps_one_down} Gb/s up, 4:1, "
                    f"{_FOUR.share_lost_pct:.0f}% lost against "
                    f"{_TWO.share_lost_pct:.0f}% on two spines. Server "
                    "ports cut off: 0. The re-cabling of the first "
                    "sixteen leaves is the cost, and it is not free."
                ),
                expert=f"4 spines: {_FOUR.leaves} leaves, 3:1; N-1 {_FOUR.up_gbps_one_down} Gb/s, 4:1.",
            ),
            camera=whole_map(anatomy),
            region_ids=["spine-a", "spine-b", "spine-d", *_FIRST, *_SECOND],
            layer_reveal=_SPINES,
            trace_cursor=8,
            duration_ms=30_000,
        ),
        TourStep(
            id="three-packet-rates",
            title="What Dell prints, and what this twin made up",
            script=L(
                novice=(
                    "Spine C is replaced and the row is whole. Before "
                    "you go, one thing about the numbers. The port "
                    "counts in this tour are from Dell's pages. The "
                    "leaves, the events and the times are this twin's "
                    "example. And one Dell figure does not agree with "
                    "itself: how many packets a second the switch can "
                    "pass. Dell's pages give 4.8 billion, 2.4 billion "
                    "and 1.5 billion in three places. The twin's own "
                    f"sum, for the smallest packets, gives {_RATE} "
                    "billion, which matches the first. The twin shows "
                    "all three and does not choose."
                ),
                standard=(
                    f"Steady on four spines: {_FOUR.leaves} leaves at "
                    "3:1. Sourcing: port counts, capacity, buffer and "
                    "latency are Dell's; the leaf design, events and "
                    "timings are illustrative; power is quoted, not "
                    "re-read. Dell prints three packet rates for this "
                    "switch, 4.8, 2.4 and 1.5 Bpps. "
                    f"{CAPACITY_GBPS / 1000:g} Tb/s of 64-byte frames is "
                    f"{_RATE} Bpps; 2.4 Bpps is line rate only from "
                    f"about {frame_bytes_at(2.4):.0f}-byte frames. The "
                    "twin carries all three unresolved."
                ),
                expert=f"Steady. Dell: 4.8 / 2.4 / 1.5 Bpps; 64-byte line rate {_RATE} Bpps. Unresolved.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_BELOW,
            trace_cursor=9,
            duration_ms=28_000,
        ),
    ]

    return Tour(
        id="s5232f-tour",
        title="The spine whose ports are the size of the row",
        intro=L(
            novice=(
                "A guided walk through a row of racks joined by Dell "
                "S5232F-ON spine switches: why the ports on a spine "
                "decide how many racks there can be, and why four spines "
                "fail more gently than two. Watch, or pause and click "
                "anything; the tour waits for you."
            ),
            standard=(
                "A narrated walk from two dark S5232F-ON spines to a "
                "sixteen-leaf row, a reload, then four spines, "
                "thirty-two leaves and a spine failure. Watch it play, "
                "or pause and explore; Resume tour brings the camera "
                "back."
            ),
            expert="Narrated S5232F-ON spine-layer walk-through. Pause to explore.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: RowAnatomy) -> TourResponse:
    """The ``GET /api/tour`` payload: the tour plus the layer map and bounds."""
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
