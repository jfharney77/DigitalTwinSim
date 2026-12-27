"""The narrated tour of a PowerStore Elite cluster join — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats that
move a camera across the two stacked appliances, peel them from the
serviceable outside to the cluster network between the generations, pin the join
trace at the moments that carry the story, and narrate each one. The frontend
player owns the clock; nothing here knows about time, IO or the web
(AST-checked in ``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``zero-downtime-join``: a second hardware generation
becomes a member of the cluster while the first keeps serving, and the
downtime counter does not move. Every claim the scripts make is one the
engine and the anatomy already make — the trace index each beat pins is the
step whose description says the same thing, and ``tests/test_tour.py``
checks the pairing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``ChassisAnatomy`` is unchanged:

    0  what you can see and touch: drive bays, write cache, ports, PSUs, mgmt
    1  inside each node canister: fans, batteries, CPUs, DDR5, node boards
    2  the cluster network between the generations (Ethernet; not the
       Elite's in-chassis 200 Gb RDMA node link)
"""

from __future__ import annotations

from twinkit.tour import (
    TourChoice,
    TourQuestion,
    CameraTarget,
    Tour,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import ChassisAnatomy

#: The step the tests pin: the twin's one idea lives here.
SIGNATURE_STEP_ID = "zero-downtime-join"

_OUTSIDE = 0
_CANISTER = 1
_MESH = 2

# The prior array's serving set, lit on every beat where it is still the
# thing hosts talk to.
_PRIOR_SERVING = [
    "prior-bay",
    "prior-cpu-a", "prior-cpu-b",
    "prior-io-a", "prior-io-b",
]


def layer_map(anatomy: ChassisAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    inside = {"cooling", "battery", "cpu", "memory", "board"}
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.id == "cluster-mesh":
            layers[region.id] = _MESH
        elif region.kind in inside:
            layers[region.id] = _CANISTER
        else:
            layers[region.id] = _OUTSIDE
    return layers


def build_tour(anatomy: ChassisAnatomy) -> Tour:
    """The PowerStore Elite tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 3.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="two-generations",
            title="Two appliances, one rack",
            script=L(
                novice=(
                    "These are two Dell PowerStore storage arrays, boxes whose "
                    "whole job is to hold data for other computers, drawn from "
                    "above. The top band is the array this company already owns, "
                    "an older generation with 25 flash drives, and it is busy "
                    "serving every application in the building, about a quarter "
                    "of a million reads and writes a second in this illustrative "
                    "run. The bottom band is the new one, PowerStore Elite, "
                    "already bolted into the rack beneath it but not yet plugged "
                    "in, so it is dark. The thin strip between them is the "
                    "cluster network, the link that will join them. Watch the downtime counter: "
                    "the usual way to replace an array is to stop everything and "
                    "move the data, and this tour is about not doing that."
                ),
                standard=(
                    "Two appliances, seen from above. The top band is the "
                    "prior-generation PowerStore a company already owns: 25 NVMe "
                    "slots, serving the whole estate at a steady 250K IOPS "
                    "(input/output operations per second; illustrative). The bottom "
                    "band is the new PowerStore Elite, a 3U appliance racked beneath "
                    "it and not yet powered, still dark. The strip between them is the "
                    "cluster network, the Ethernet path that joins appliances in one "
                    "cluster. The traditional refresh is a forklift: buy, migrate, cut "
                    "over, decommission. The downtime counter keeps score against that."
                ),
                expert=(
                    "Prior-gen PowerStore (25 NVMe) on top serving ~250K IOPS "
                    "(illustrative); Elite 3U below, racked, not yet powered; cluster network between. "
                    "Baseline for a no-forklift refresh."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=list(_PRIOR_SERVING),
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="elite-wakes",
            title="The Elite wakes beside a working array",
            script=L(
                novice=(
                    "We have lifted the lid on the new box. It has no power "
                    "button: plugging it in is how it starts, and its two halves, "
                    "called nodes, each a complete computer, wake up at the same "
                    "time and in the same way, like mirror images. Each loads the "
                    "array's operating system, PowerStoreOS, on newer parts: "
                    "Intel Xeon processors with up to half again as many cores "
                    "as the older models, by Dell's count, and faster DDR5 memory. "
                    "This is the slowest thing the new box does by itself. Just "
                    "above the picture, the old array has not noticed anything "
                    "and keeps serving. The PowerStore twin walks "
                    "this start-up in detail; read it first if you have not."
                ),
                standard=(
                    "Lid off the Elite. There is no power button: AC is the "
                    "power-on, and nodes A and B wake in lockstep, whatever lights "
                    "on one lighting on the other. Both boot PowerStoreOS, the same "
                    "OS lineage as the prior array (the compatibility that makes "
                    "mixed-generation clustering possible), on Xeon Scalable with "
                    "up to 50% more cores (Dell's figure, the new 5500 against "
                    "the 3200T), DDR5 and PCIe Gen 5. It is the slowest "
                    "thing the new box does on its own. The bring-up is the one "
                    "the PowerStore twin walks step by step; here the top band, "
                    "just out of frame, keeps serving throughout."
                ),
                expert=(
                    "AC-on, no button. Elite nodes A/B boot PowerStoreOS in "
                    "lockstep: Xeon (+50% cores, Dell figure), DDR5, Gen 5. Same OS lineage as "
                    "prior gen. Prior array serving, unaffected."
                ),
            ),
            # Close on the Elite's two canisters. The prior band sits just
            # above the frame (the narration says so), still serving.
            camera=CameraTarget(x=12, y=20, w=72, h=50),
            region_ids=[
                "elite-cpu-a", "elite-cpu-b",
                "elite-dimm-a", "elite-dimm-b",
                "elite-board-a", "elite-board-b",
                "elite-fans-a", "elite-fans-b",
            ],
            layer_reveal=_CANISTER,
            trace_cursor=2,
            duration_ms=28_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The new system is about to join the cluster that the older "
                        "system belongs to. The older system is busy serving other "
                        "computers. What do you think happens to that service while "
                        "the new one joins?"
                    ),
                    standard=(
                        "The Elite is about to join the cluster the "
                        "prior-generation array is serving hosts from. What happens "
                        "to that service during the join?"
                    ),
                    expert=(
                        "Elite joins a serving cluster. Host I/O during the join?"
                    ),
                ),
                choices=[
                    TourChoice(correct=True, text=L(
                        novice=(
                            "Nothing stops. Joining is a membership operation, a "
                            "change to who is in the group, and no data has to move "
                            "for it"
                        ),
                        standard=(
                            "Nothing pauses: a join is a membership operation, not "
                            "a data operation"
                        ),
                        expert=(
                            "No pause; join is a membership operation"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "It stops for a short while, as the computers work out "
                            "their routes to the storage again"
                        ),
                        standard=(
                            "A brief pause while host paths are renegotiated"
                        ),
                        expert=(
                            "Brief pause for path renegotiation"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "It stops until all the data has been copied over to "
                            "the new system, which has to happen first"
                        ),
                        standard=(
                            "It waits until the volumes have been copied to the "
                            "Elite first"
                        ),
                        expert=(
                            "Blocked until volumes are copied"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The new system joins the running cluster once, and nothing "
                        "pauses. Joining is a membership operation: it changes "
                        "which systems belong to the cluster, and it moves no data. "
                        "The older system keeps serving the same computers over the "
                        "same routes, so the downtime count stays at zero. What "
                        "does change is the total space available, because the new "
                        "system's drives arrive with it."
                    ),
                    standard=(
                        "The Elite joins the existing cluster live. Nothing pauses, "
                        "because a join is a membership operation, not a data "
                        "operation: the prior array keeps serving hosts through the "
                        "same paths and downtime stays at zero. Effective capacity "
                        "jumps as the Elite's E3 pool arrives."
                    ),
                    expert=(
                        "Live join. A membership operation, not a data operation: "
                        "same host paths, zero downtime; capacity jumps."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Joining without stopping",
            script=L(
                novice=(
                    "This is the most important moment in the tour. The new Elite "
                    "joins the old array's cluster, the group of arrays that are "
                    "managed and used as one. From now on there is one cluster "
                    "with two generations of hardware in it and one place to "
                    "manage them. Nothing stops for this, and it happens once. "
                    "Joining only changes the list of members; it does not move "
                    "any data, so the old array keeps serving every application "
                    "exactly as before. The downtime counter still reads zero. "
                    "The usable space jumps from about 1.2 to about 7 petabytes "
                    "in this illustrative run, because the new box's 40 drive slots "
                    "arrive behind Dell's promise that data will shrink six to one."
                ),
                standard=(
                    "The idea the whole twin is built around: the Elite joins the "
                    "existing cluster live, exactly once. One cluster, two "
                    "hardware generations, one management plane. Nothing pauses, "
                    "because a join is a membership operation, not a data "
                    "operation: the prior array keeps serving hosts through the "
                    "same paths, and downtime stays at zero. Effective capacity "
                    "jumps from about 1.2 PB to about 7 PB (illustrative) as the "
                    "Elite's pool of 40 E3 drive slots (E3.S, the EDSFF form "
                    "factor that succeeds the 2.5-inch drive) arrives behind "
                    "Dell's 6:1 data reduction guarantee. It is the only "
                    "capacity jump in the trace."
                ),
                expert=(
                    "Live mixed-generation join, once. Membership, not "
                    "data movement; prior gen keeps serving; downtime 0. Effective "
                    "~1.2 to ~7 PB (illustrative): 40 E3.S (EDSFF) slots, "
                    "6:1 guarantee."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[
                *_PRIOR_SERVING,
                "elite-bay",
                "elite-cpu-a", "elite-cpu-b",
                "elite-mgmt-a", "elite-mgmt-b",
            ],
            layer_reveal=_CANISTER,
            trace_cursor=4,
            duration_ms=40_000,
        ),
        TourStep(
            id="rdma-mesh",
            title="The wire between the generations",
            script=L(
                novice=(
                    "Now the strip between the two boxes comes alive. It is the "
                    "cluster's own network: ordinary fast Ethernet that runs through "
                    "the switches at the top of the rack and lets the boxes in one "
                    "cluster talk to each other. Every copy in the next step travels "
                    "over it, and nothing uses it before this moment; the "
                    "applications' own reads and writes never do. So each "
                    "application's computer is now given a route to the new box as "
                    "well as the old one. You may have read that the Elite has a 200 "
                    "gigabit link using RDMA, short for Remote Direct Memory Access. "
                    "It does, but that link sits inside the new box, between its two "
                    "halves, and never leaves the case."
                ),
                standard=(
                    "The cluster network comes up between the generations: an internal "
                    "Ethernet network through the top-of-rack switches, which the "
                    "coming volume copies will use; host reads and writes will not. "
                    "Hosts are mapped to both appliances now, before the first move. "
                    "It never lights before this step. Keep it apart from the Elite's "
                    "headline 200 Gb RDMA (Remote Direct Memory Access) node "
                    "interconnect, which joins the two controller nodes inside the "
                    "Elite chassis and carries mirrored writes, not migrations. The "
                    "link speed between the appliances here is illustrative."
                ),
                expert=(
                    "Intra-cluster Ethernet up between generations; first lit here. "
                    "Hosts mapped to both appliances before the first move. The 200 Gb "
                    "RDMA node link is in-chassis only."
                ),
            ),
            # Close on the strip, with the node boards it joins on either
            # side; only the mesh is lit, because the beat is about it alone
            # (the engine also lights all four boards at this step).
            camera=frame("cluster-mesh", "prior-board-b", "elite-board-a", pad=2.0),
            region_ids=["cluster-mesh"],
            layer_reveal=_MESH,
            trace_cursor=5,
            duration_ms=26_000,
        ),
        TourStep(
            id="live-rebalance",
            title="Moving everything while serving everything",
            script=L(
                novice=(
                    "Here is the slow part, and the timeline lingers on it on purpose. "
                    "The cluster takes the stored volumes one at a time (a volume is "
                    "the chunk of storage one application sees as its disk). Each is "
                    "copied from the old box to the new box across that network, and "
                    "then the computer using it switches its route to the new box. So "
                    "both boxes are answering applications at once, each for the "
                    "volumes it holds. Two thirds have moved here. Because every "
                    "computer was given a route to both boxes before the first move, "
                    "no one has to stop. The work rate has crept up to about 283K "
                    "operations a second in this illustrative run, held to a limit "
                    "until the move is over, and the downtime counter stays at zero. "
                    "Moving a lot of data still takes hours. What changed is that "
                    "those hours no longer need an outage to spend."
                ),
                standard=(
                    "The live rebalance, and the longest stage in the trace. The "
                    "cluster moves one volume or volume group at a time: copy to the "
                    "Elite's E3 pool over the cluster network, final sync, host path "
                    "switch, next. Both front ends are serving, each for the volumes "
                    "its appliance holds; two thirds are on the Elite here. The "
                    "network between the appliances carries the copies, not host reads "
                    "and writes. The prerequisite for the zero is that hosts were "
                    "mapped to both appliances before the first volume moved. IOPS "
                    "rises with the share moved, to about 283K (illustrative), under a "
                    "limit of 1.2x baseline that this trace holds during the move, and "
                    "downtime stays at zero. The hours a migration takes did not "
                    "disappear; they stopped requiring an outage or a host-side "
                    "migration project."
                ),
                expert=(
                    "Live per-volume migration, longest stage: copy over the cluster "
                    "net, final sync, path switch, next. Both front ends serving; "
                    "hosts pre-mapped to both appliances. 66% on and served by the "
                    "Elite. IOPS ~283K (illustrative) under the trace's 1.2x limit, "
                    "downtime 0. Cost is duration, not availability."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[
                "cluster-mesh",
                *_PRIOR_SERVING,
                "elite-bay",
                "elite-cpu-a", "elite-cpu-b",
                "elite-io-a", "elite-io-b",
                "elite-board-a", "elite-board-b",
            ],
            layer_reveal=_MESH,
            trace_cursor=6,
            duration_ms=38_000,
        ),
        TourStep(
            id="cutover",
            title="Three times, and only now",
            script=L(
                novice=(
                    "The data has all moved, and every application is already using "
                    "the new box: each switched over when its own volume arrived, "
                    "without noticing. What happens now is that the limit on the "
                    "amount of work is lifted. Only now does the speed jump: about "
                    "three times the old rate, around 760K operations a second in this "
                    "illustrative run. The threefold figure is Dell's own claim for "
                    "the new platform, and this story deliberately holds it back until "
                    "this step, because it belongs to the finished upgrade, not to the "
                    "box still in its crate."
                ),
                standard=(
                    "Performance released. No path changes here: each volume's hosts "
                    "switched to the Elite when that volume moved, using the second "
                    "path they were given before the first move. With everything on "
                    "the Elite the trace lifts its workload limit, and only now does "
                    "the headline engage: up to 3x IOPS versus the prior generation, "
                    "Dell's preliminary figure for a 1500 against a 1200T on a 70/30 "
                    "read/write, 8K basis, about 760K here (illustrative). Before this "
                    "step the cluster never served above 1.2x its baseline. The "
                    "tripling is a property of the modernized estate, not of the box "
                    "in the crate."
                ),
                expert=(
                    "Workload limit lifted; no path change (those were per volume). 3x "
                    "IOPS engages only here (Dell claim, 70/30 8K; ~760K "
                    "illustrative). Before: never above 1.2x baseline."
                ),
            ),
            # The Elite band and the mesh above it; hosts now land here.
            camera=frame(
                "cluster-mesh", "elite-bay", "elite-nvram", "elite-io-a", "elite-io-b",
                pad=2.0,
            ),
            region_ids=[
                "cluster-mesh",
                "elite-bay", "elite-nvram",
                "elite-cpu-a", "elite-cpu-b",
                "elite-io-a", "elite-io-b",
            ],
            layer_reveal=_MESH,
            trace_cursor=8,
            duration_ms=28_000,
        ),
        TourStep(
            id="second-job",
            title="A second job, not a skip",
            script=L(
                novice=(
                    "In the old way, the old array would now be unplugged and "
                    "thrown out. Here it stays. It never left the cluster, so "
                    "giving it a new, lighter job, such as keeping snapshots "
                    "(saved earlier versions of the data) or hosting a test setup, "
                    "is just a change of settings, not another move. One job it "
                    "cannot do from here is hold the disaster copy: that copy "
                    "belongs in a separate cluster, ideally in another building, "
                    "so the box would have to be taken out and set up there. "
                    "Upgrades stop producing scrap and start producing second roles."
                ),
                standard=(
                    "The prior generation is repurposed in place: snapshot "
                    "retention, test and development estate, lighter roles its "
                    "hardware still serves well. Because it never left the "
                    "cluster, the reassignment is policy, not a project. A "
                    "replication target is the exception: PowerStore replicates "
                    "between clusters, and a copy inside this one would share its "
                    "failure domain, so that role means removing the appliance "
                    "and redeploying it as a remote system. The refresh cycle "
                    "stops producing decommissioned arrays and starts producing "
                    "second roles."
                ),
                expert=(
                    "Prior gen repurposed in place (snapshot retention, "
                    "test/dev). Never left the cluster: policy change, no "
                    "project. Replication target means a separate cluster: "
                    "remove and redeploy remote."
                ),
            ),
            camera=frame(
                "prior-bay", "prior-board-a", "prior-board-b", "cluster-mesh",
                pad=2.0,
            ),
            region_ids=[
                "cluster-mesh",
                *_PRIOR_SERVING,
                "prior-board-a", "prior-board-b",
            ],
            layer_reveal=_MESH,
            trace_cursor=9,
            duration_ms=32_000,
        ),
        TourStep(
            id="mixed-generation-end",
            title="Mixed generations is the end state",
            script=L(
                novice=(
                    "The lids go back on. The new box does most of the work at "
                    "about three times the old speed, the old box has its second "
                    "job, and both are still members of one cluster. That mix is "
                    "where the story ends, not a halfway point: when the next "
                    "generation ships, it will join this cluster the same way, "
                    "and the Elite will be the one that takes the second job. "
                    "The downtime counter ends where it began, at zero. The "
                    "PowerScale and PowerFlex twins make the same argument, "
                    "growing without an outage, in their own ways."
                ),
                standard=(
                    "Reassembled. The Elite serves at about 3x baseline, 7 PB "
                    "effective behind the 6:1 guarantee (illustrative), and the "
                    "prior array is still a member. The mixed-generation cluster "
                    "is the end state, not a transition: the next generation "
                    "will join the same way, and the Elite will inherit the "
                    "second job. Downtime ends where it began, at zero. The "
                    "PowerScale and PowerFlex twins make the sibling argument for "
                    "growth without a migration project."
                ),
                expert=(
                    "End state: two generations, one cluster; Elite ~3x, 7 PB "
                    "effective (illustrative). Next gen joins the same way. "
                    "Downtime 0 throughout."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[
                "cluster-mesh",
                "prior-bay",
                "elite-bay", "elite-nvram",
                "elite-cpu-a", "elite-cpu-b",
                "elite-io-a", "elite-io-b",
            ],
            layer_reveal=_OUTSIDE,
            trace_cursor=10,
            duration_ms=28_000,
        ),
    ]

    return Tour(
        id="powerstore-elite-tour",
        title="A PowerStore Elite joins a working cluster",
        intro=L(
            novice=(
                "A guided walk through a storage upgrade that never stops the "
                "applications, narrated beat by beat. Watch it play, or pause "
                "and click anything to look closer; the tour waits for you. It "
                "stands on its own; the PowerStore twin's tour covers how one "
                "of these boxes starts up, if you want that first."
            ),
            standard=(
                "A narrated walk through a live mixed-generation cluster join. "
                "Watch it play, or pause and explore; Resume tour brings the "
                "camera back. Best read after the PowerStore twin."
            ),
            expert="Narrated cluster-join walk-through. Pause to explore; read after PowerStore.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: ChassisAnatomy) -> TourResponse:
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
