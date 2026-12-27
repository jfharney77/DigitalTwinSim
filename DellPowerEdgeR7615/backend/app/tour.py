"""The narrated tour of the Dell PowerEdge R7615: pure data.

Seven beats over the block map, pinned to the story trace: one socket and
its twelve channels, the default DIMMs training at 4800, the 6400 MT/s
upgrade that changes nothing (the signature beat,
``the-label-is-not-the-speed``, whose ``trace_cursor`` is the
``upgrade-6400`` step), the cores sharing the bandwidth, and the GPU kit's
rules. Every number is read from ``simulate()`` here. Pure (AST-checked).

Layers: 0 the power supplies; 1 everything a build changes.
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

from .engine import DIMMS, simulate
from .leveling import L
from .models import ServerAnatomy

SIGNATURE_STEP_ID = "the-label-is-not-the-speed"


def layer_map(anatomy: ServerAnatomy) -> dict[str, int]:
    return {r.id: (0 if r.kind == "power" else 1) for r in anatomy.regions}


def build_tour(anatomy: ServerAnatomy) -> Tour:
    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    t = simulate()
    trains, upgrade, cores, chassis, third = t[1], t[2], t[3], t[4], t[7]
    peak = f"{trains.peak_bandwidth_gbs:g}"

    steps = [
        TourStep(
            id="one-socket-twelve-channels",
            title="One socket, twelve channels",
            script=L(
                novice=(
                    "This is the Dell PowerEdge R7615, seen from above as a map of its parts, "
                    "front on the left. It has a single AMD EPYC processor in the middle. "
                    "Above and below it are twelve memory slots, one for each of the "
                    "processor's twelve memory channels. At the back are four risers for "
                    "expansion cards, including graphics cards."
                ),
                standard=(
                    "The R7615 as a plan view, front on the left: one 4th-generation EPYC, "
                    "twelve DDR5 slots at one DIMM per channel, four PCIe risers, and the "
                    "drive bays and fans in front."
                ),
                expert="R7615 plan view: 1S EPYC 9004-class, 12 ch x 1 DPC, risers R1-R4.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=0,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="the-default-memory-trains",
            title="The default memory trains at 4800",
            script=L(
                novice=(
                    f"Dell's page fills the slots with sticks labelled 5600 MT/s. When the "
                    f"server starts, the processor sets them to {trains.dimm_run_mts}, the "
                    f"fastest it can drive them. Twelve channels at that speed can move "
                    f"{peak} gigabytes a second at the very most."
                ),
                standard=(
                    f"The default 5600 MT/s DIMMs train at {trains.dimm_run_mts} MT/s, the "
                    f"processor's ceiling at one DIMM per channel: {peak} GB/s peak."
                ),
                expert=f"5600 -> {trains.dimm_run_mts} MT/s; {peak} GB/s peak.",
            ),
            camera=frame("cpu", *DIMMS),
            region_ids=list(DIMMS),
            layer_reveal=1,
            trace_cursor=1,
            duration_ms=26_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The page also offers sticks labelled 6400 MT/s, a third faster than "
                        "4800. Put them in this server. How fast do you think they run?"
                    ),
                    standard="Swap in the 6400 MT/s DIMMs the page offers. What speed do they run at here?",
                    expert="6400 MT/s DIMMs: run speed?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice="At 6400, the speed printed on the label.",
                        standard="6400 MT/s, the label.",
                        expert="6400.",
                    )),
                    TourChoice(text=L(
                        novice="At 5600, one step slower than the label.",
                        standard="5600 MT/s.",
                        expert="5600.",
                    )),
                    TourChoice(correct=True, text=L(
                        novice="At 4800, the same as before: the processor decides the speed.",
                        standard="4800 MT/s, the processor's ceiling.",
                        expert="4800.",
                    )),
                ],
                explanation=L(
                    novice=(
                        f"4800. Dell's manual says 6400 MT/s memory is slowed to the processor's "
                        f"own limit, 4800, so the bandwidth stays at {peak} GB/s."
                    ),
                    standard=f"4800: the manual clocks 6400 down to the CPU's 1 DPC maximum. Still {peak} GB/s.",
                    expert=f"4800; {peak} GB/s.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The label is not the speed",
            script=L(
                novice=(
                    f"The 6400 sticks run at {upgrade.dimm_run_mts}, exactly like the 5600 "
                    f"ones. The memory still moves {upgrade.peak_bandwidth_gbs:g} GB/s at "
                    f"most. At their label they would move {upgrade.label_bandwidth_gbs:g}; "
                    f"the other {upgrade.bandwidth_lost_to_label_gbs:g} is on the label and "
                    f"nowhere else. In this server the processor, not the memory, decides the speed."
                ),
                standard=(
                    f"6400 MT/s DIMMs run at {upgrade.dimm_run_mts}: "
                    f"{upgrade.peak_bandwidth_gbs:g} GB/s peak, against "
                    f"{upgrade.label_bandwidth_gbs:g} at the label. "
                    f"{upgrade.bandwidth_lost_to_label_gbs:g} GB/s is never used. The label is "
                    f"not the speed; the processor is."
                ),
                expert=(
                    f"6400 label, {upgrade.dimm_run_mts} run; {upgrade.peak_bandwidth_gbs:g} vs "
                    f"{upgrade.label_bandwidth_gbs:g} GB/s."
                ),
            ),
            camera=frame("cpu", *DIMMS),
            region_ids=["cpu", *DIMMS],
            layer_reveal=1,
            trace_cursor=2,
            duration_ms=28_000,
        ),
        TourStep(
            id="cores-share-it",
            title="The cores share it",
            script=L(
                novice=(
                    f"All the cores share that memory. The default 16-core chip gives each "
                    f"core about {t[1].per_core_gbs:g} GB/s at most; the 128-core chip gives "
                    f"each only {cores.per_core_gbs:g}."
                ),
                standard=(
                    f"Per core: {t[1].per_core_gbs:g} GB/s on 16 cores, "
                    f"{cores.per_core_gbs:g} GB/s on 128. Peak figures."
                ),
                expert=f"{t[1].per_core_gbs:g} vs {cores.per_core_gbs:g} GB/s per core.",
            ),
            camera=frame("cpu"),
            region_ids=["cpu"],
            layer_reveal=1,
            trace_cursor=3,
            duration_ms=20_000,
        ),
        TourStep(
            id="gpus-not-with-big-disks",
            title="GPUs are not for the big-disk chassis",
            script=L(
                novice=(
                    "Now two large NVIDIA H100 graphics cards, in the chassis with twelve "
                    "big 3.5-inch disks. Dell's GPU instructions refuse it outright: that "
                    "chassis, and any build with drives at the back, takes no GPU card."
                ),
                standard=f"Two H100s in the 12 x 3.5-inch chassis: refused. {chassis.rule_text}",
                expert="2 x H100 + 12 x 3.5-inch: refused.",
            ),
            camera=frame("drives", "riser1", "riser4"),
            region_ids=["drives", "riser1", "riser4"],
            layer_reveal=1,
            trace_cursor=4,
            duration_ms=24_000,
        ),
        TourStep(
            id="fans-and-heat-sink",
            title="Gold fans and an L-shaped heat sink",
            script=L(
                novice=(
                    "In the chassis for small drives the cards may go in risers 1 and 4. "
                    "Then the default fans are refused, and the standard heat sink too. With "
                    "six HPR Gold fans and the L-shaped heat sink with its air guide, every "
                    "rule is met, and each card gets its own power cable."
                ),
                standard=(
                    "In 16 x 2.5-inch with riser RC 3-2 (R1P and R4P) the fans fail the kit "
                    "until six HPR Gold fans go in, and the heat sink until it is the L-type "
                    "with the shroud. Then the build is legal."
                ),
                expert="16 x 2.5, RC3-2, HPR Gold, L-type: legal.",
            ),
            camera=frame("fans", "cpu", "riser1", "riser4"),
            region_ids=["fans", "cpu", "riser1", "riser4"],
            layer_reveal=1,
            trace_cursor=6,
            duration_ms=26_000,
        ),
        TourStep(
            id="two-at-most",
            title="Two at most",
            script=L(
                novice=(
                    "A third big card is refused: this server takes two double-width GPUs "
                    "at most, or eight thin ones. Try your own build below the story and "
                    "see which rule it meets first."
                ),
                standard=f"A third H100 is refused ({third.rule}). Build your own on the first page.",
                expert="3 x DW refused.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=0,
            trace_cursor=7,
            duration_ms=20_000,
        ),
    ]
    return Tour(
        id="poweredge-r7615-tour",
        title="Inside an R7615: the memory's real speed and the GPU kit's rules",
        intro=L(
            novice=(
                "A guided walk through one server, from its memory to its graphics cards, "
                "narrated beat by beat. Watch it play, or pause and click anything to look "
                "closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through the R7615's memory speed and GPU rules. Watch it "
                "play, or pause and explore; Resume tour brings the camera back."
            ),
            expert="Narrated memory and GPU-rules walk-through.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: ServerAnatomy) -> TourResponse:
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


from .anatomy import ANATOMY  # noqa: E402

TOUR_RESPONSE = build_response(ANATOMY)
