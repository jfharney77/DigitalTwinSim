"""The narrated tour of the PowerEdge R9810: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: seven beats
that move a camera across the 2U server, peel it from the parts reachable
from outside down to the one processor and its memory, pin the trace at the
moments that carry the story, and narrate each one. The frontend player owns
the clock; nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``nothing-to-cross``: the workload runs and the count
of memory accesses that cross a socket boundary is zero, beside a two-socket
counterfactual where it is not. Every claim the scripts make is one the
engine, the anatomy or ``tests/test_engine.py`` already makes; the trace
index named in each beat is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model:

    0  what you reach without opening the lid: drives, power supplies and
       the cards at the rear
    1  under the lid: the fans
    2  the processor and its memory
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

from .leveling import L
from .models import NodeAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "nothing-to-cross"

_OUTSIDE = 0
_LID_OFF = 1
_ON_THE_BOARD = 2

_PSUS = ["psu-1", "psu-2"]
_DIMMS = ["dimm-a", "dimm-b", "dimm-c", "dimm-d"]
_FANS = [f"fan-{i}" for i in range(1, 7)]
_BOARD = ["cpu", *_DIMMS]
_DEVICES = ["riser-1", "riser-2", "ocp-nic", "boss", "drive-bay"]


def layer_map(anatomy: NodeAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"cpu", "memory"}:
            layers[region.id] = _ON_THE_BOARD
        elif region.kind == "cooling":
            layers[region.id] = _LID_OFF
        else:
            layers[region.id] = _OUTSIDE
    return layers


def build_tour(anatomy: NodeAnatomy) -> Tour:
    """The R9810 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="one-socket-from-above",
            title="A 2U server with one processor",
            script=L(
                novice=(
                    "This is a Dell PowerEdge R9810, seen from above with "
                    "the front on the left. Most servers this size hold "
                    "two processors. This one holds one, in the middle of "
                    "the board, with memory on both sides of it. Dell "
                    "announced the server in May 2026 and says it will go "
                    "on sale in 2027, so this drawing is ours and not "
                    "Dell's, and many details are not public yet. The "
                    "power cords are out and nothing is running."
                ),
                standard=(
                    "This is the Dell PowerEdge R9810 from above, front "
                    "on the left: a 2U server that Dell describes as "
                    "high-end and single-socket, built for Intel's "
                    "Diamond Rapids processor. It was announced in May "
                    "2026 and Dell says it will be available in 2027; no "
                    "spec sheet exists, so the layout is this project's "
                    "stand-in. One socket sits on the centre line with "
                    "memory either side. AC is absent and every counter "
                    "reads zero."
                ),
                expert=(
                    "R9810, 2U 1S Diamond Rapids, top-down, front left. "
                    "Announced; 2027 per Dell. Layout illustrative. No AC."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="one-processor-leaves-reset",
            title="Power on, and nobody to negotiate with",
            script=L(
                novice=(
                    "The lid is off and the power is on. The fans spin "
                    "and the processor starts. In a server with two "
                    "processors, this is when the two bring up the link "
                    "between them and settle which one goes first. Here "
                    "there is one processor, so there is no link and "
                    "nothing to settle. The counter for links between "
                    "processors reads zero. It is worked out from the "
                    "number of processors, not typed in. The wattage "
                    "shown is illustrative."
                ),
                standard=(
                    "With the lid off, the main rails come up, the fans "
                    "start and the processor leaves reset. A two-socket "
                    "server would now train its inter-socket links and "
                    "choose a boot processor. Neither step exists here. "
                    "Sockets online goes to 1 and stays there, and the "
                    "inter-socket link count, computed as links per pair "
                    "times pairs of sockets, is 0. Draw is about 220 W "
                    "(illustrative)."
                ),
                expert=(
                    "Main rails, one package out of reset. No inter-socket "
                    "link to train: computed 0. ~220 W (illustrative)."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[*_PSUS, "idrac", "cpu", *_FANS],
            layer_reveal=_LID_OFF,
            trace_cursor=2,
            duration_ms=28_000,
        ),
        TourStep(
            id="sixteen-channels-one-socket",
            title="Sixteen memory channels, all on one socket",
            script=L(
                novice=(
                    "Now the processor tunes its memory, which is the "
                    "longest wait in the start-up: about three minutes "
                    "here, an illustrative figure. The processor reaches "
                    "its memory over sixteen separate paths called "
                    "channels. An older two-processor server also has "
                    "sixteen, eight for each processor. Here all sixteen "
                    "go to the one processor, and Dell says they run "
                    "twice as fast as before. Having one processor does "
                    "not make this wait shorter. The same memory has to "
                    "be tuned either way."
                ),
                standard=(
                    "Memory training is the longest stage, about three "
                    "minutes in this illustrative timeline. All sixteen "
                    "channels, the count Intel has described for Diamond "
                    "Rapids, terminate on the one socket; the R770 has "
                    "sixteen too, split eight and eight. Dell states "
                    "memory at up to 12,800 megatransfers per second, "
                    "double its previous generation. One socket does not "
                    "shorten training, which follows the amount and "
                    "speed of the memory."
                ),
                expert=(
                    "Training: 16 channels on one package, up to 12,800 "
                    "MT/s (Dell). ~180 s (illustrative), the longest stage."
                ),
            ),
            camera=frame(*_BOARD),
            region_ids=_BOARD,
            layer_reveal=_ON_THE_BOARD,
            trace_cursor=3,
            duration_ms=34_000,
        ),
        TourStep(
            id="every-card-is-local",
            title="Every card belongs to the same processor",
            script=L(
                novice=(
                    "The processor now finds everything plugged into it: "
                    "the network card, the boot drives, the slots at the "
                    "back and the drives at the front. In a "
                    "two-processor server each of these is wired to one "
                    "processor or the other, and a program on the wrong "
                    "one reaches its device the long way round. Here "
                    "every device is wired to the same processor, "
                    "because it is the only one. Which devices this "
                    "server will offer is not public yet; these are a "
                    "typical set."
                ),
                standard=(
                    "The firmware enumerates PCIe. On two sockets each "
                    "slot has a home socket, and administrators pin a "
                    "network card's threads to it so packets do not "
                    "cross the link. Here every lane roots at one "
                    "package, so every device is local to every core. "
                    "Dell says only that the server comes with PCIe "
                    "expansion; the devices lit are a typical set, not "
                    "a published configuration."
                ),
                expert=(
                    "PCIe enumeration: all root ports on one package, no "
                    "per-socket affinity. Device set is a stand-in."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["cpu", *_DEVICES],
            layer_reveal=_ON_THE_BOARD,
            trace_cursor=4,
            duration_ms=28_000,
        ),
        TourStep(
            id="one-node",
            title="The machine describes itself: one node",
            script=L(
                novice=(
                    "Before the operating system starts, the server "
                    "writes down what shape it is. A two-processor "
                    "server says: two halves, each with its own cores "
                    "and memory, and it costs extra to go between them. "
                    "Each half is called a node, and the operating "
                    "system works to keep every program on the node "
                    "that holds its data. This server says: one node, "
                    "with every core and all the memory. One footnote. "
                    "A very large processor can be set to present itself "
                    "as several nodes. That option is off here, and "
                    "Dell has not said whether this server has it."
                ),
                standard=(
                    "The firmware publishes the topology tables. A "
                    "two-socket server reports two NUMA nodes and the "
                    "distance between them, and schedulers, allocators "
                    "and databases place work accordingly. This one "
                    "reports one node holding 192 cores, Dell's stated "
                    "maximum, and all the memory. The caveat is "
                    "sub-NUMA clustering, a firmware option that splits "
                    "a large processor into several nodes inside one "
                    "package. The twin leaves it off; whether the R9810 "
                    "offers it is unpublished."
                ),
                expert=(
                    "SRAT and SLIT: one node, 192 cores. SNC modelled "
                    "off; R9810 support unpublished."
                ),
            ),
            camera=frame(*_BOARD, pad=3.0),
            region_ids=_BOARD,
            layer_reveal=_ON_THE_BOARD,
            trace_cursor=5,
            duration_ms=32_000,
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer (spec 29).
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "A program with 160 threads is about to run, and most of the time "
                        "its threads read and write one large shared area of memory. In a "
                        "server with two processors, some of those reads would have to "
                        "cross from one processor to the other. How many do you think "
                        "cross in this server?"
                    ),
                    standard=(
                        "A workload of 160 threads is about to run, most of its accesses "
                        "going to one shared pool. How many of its memory accesses will "
                        "cross a socket boundary in this server?"
                    ),
                    expert=(
                        "160 threads on a shared pool: cross-socket accesses here?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "A few. They still cross, but one very fast processor makes the "
                            "crossing quick"
                        ),
                        standard=(
                            "A small share: they still cross, but a fast single package makes "
                            "the crossing cheap"
                        ),
                        expert=(
                            "Small share, crossed cheaply"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "About as many as with two processors, because the memory is "
                            "still in four separate groups"
                        ),
                        standard=(
                            "About the same as on two sockets, because the memory is still "
                            "split into four banks"
                        ),
                        expert=(
                            "Same as 2S; banks still split"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "None at all, because there is no second processor for anything "
                            "to cross to"
                        ),
                        standard=(
                            "None at all: there is no second socket for an access to cross to"
                        ),
                        expert=(
                            "Zero by construction; no second socket"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The count is zero. The same program on a server with two "
                        "processors gives 35 percent, because every thread finds half of "
                        "the shared memory beside the other processor. Here the count is "
                        "worked out, not assumed, and it is zero because there is only "
                        "one processor to put anything beside. Nothing is being crossed "
                        "quickly. There is nothing to cross."
                    ),
                    standard=(
                        "Cross-socket accesses are zero. The same workload through the "
                        "same placement function on two sockets gives 35 percent, because "
                        "every thread finds half the pool on the other socket. The zero "
                        "is computed, and it is zero because the model has one socket to "
                        "place anything on. Nothing is being crossed quickly; there is "
                        "nothing to cross."
                    ),
                    expert=(
                        "Zero, computed: one socket to place on. Same workload on 2S: 35 "
                        "percent. Not a fast crossing; no crossing."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Nothing to cross",
            script=L(
                novice=(
                    "A program is running: 160 workers sharing a large "
                    "pool of data, a made-up but ordinary load. Two "
                    "counters matter. The first counts memory requests "
                    "that had to travel from one processor to memory "
                    "owned by another. On this server it reads zero. "
                    "The second does the same sum for the same program "
                    "on a two-processor machine of the same size, and "
                    "reads 35 in every 100, because each worker finds "
                    "half the shared data on the far side. The zero is "
                    "not typed in. It comes out of the same sum, given "
                    "one processor. The server is not faster at "
                    "crossing. It has nothing to cross."
                ),
                standard=(
                    "The workload runs: 160 threads, most of whose "
                    "accesses go to a shared pool (an illustrative "
                    "mix). Cross-socket accesses, those whose thread "
                    "and page sit on different sockets, are zero. "
                    "Beside that is the same workload through the same "
                    "placement function on two sockets: 35 percent, "
                    "because every thread finds half the pool on the "
                    "other socket. The zero is computed, and it is zero "
                    "because the model has one socket to place "
                    "anything on. Nothing is being crossed quickly. "
                    "There is nothing to cross."
                ),
                expert=(
                    "Run: cross-socket accesses computed 0. Same model, "
                    "two sockets: 35% (illustrative mix). Nothing to cross."
                ),
            ),
            camera=frame(*_BOARD, pad=4.0),
            region_ids=_BOARD,
            layer_reveal=_ON_THE_BOARD,
            trace_cursor=8,
            duration_ms=42_000,
            # Asked before the sub-NUMA beat, which answers it (DCI-219).
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "A firmware setting can split this one processor into four "
                        "neighbourhoods of memory. Some of the program's reads would "
                        "then cross from one neighbourhood to another. What do you "
                        "think happens to the average wait for a read?"
                    ),
                    standard=(
                        "Sub-NUMA clustering splits the socket into four memory "
                        "domains, and about half of the accesses would then cross one. "
                        "What happens to the mean access latency of this workload, "
                        "compared with the setting off?"
                    ),
                    expert="SNC4 on, same workload: mean latency against SNC off?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice="It gets longer, because now many reads have to cross",
                        standard="It rises: crossings appear, and each one costs time",
                        expert="Rises with the crossings",
                    )),
                    TourChoice(text=L(
                        novice="It stays exactly the same, because it is one chip either way",
                        standard="No change: it is the same die and the same channels",
                        expert="Unchanged",
                    )),
                    TourChoice(correct=True, text=L(
                        novice="It gets a little shorter, even though more reads cross",
                        standard="It falls a little, although crossings appear",
                        expert="Falls slightly despite crossings",
                    )),
                ],
                explanation=L(
                    novice=(
                        "The wait gets a little shorter. With the setting off, the "
                        "program's data is scattered evenly over the whole chip, so "
                        "most reads were already going to a far part of it. With the "
                        "setting on, each worker's own data stays close. Only the "
                        "shared data is far, as much as before. The delay figures "
                        "behind this are guesses; which way it goes does not depend "
                        "on them."
                    ),
                    standard=(
                        "It falls, by about 3 percent at the illustrative ratio. SNC "
                        "off interleaves every address over all sixteen channels, so "
                        "the average access already paid three quarters of the far "
                        "penalty. SNC on keeps each thread's private pages near, and "
                        "the shared pool averages what it did before."
                    ),
                    expert=(
                        "Falls about 3% (r_d 1.15, illustrative): off pays 3/4 of the "
                        "far penalty, SNC4 pays it on 52.5%."
                    ),
                ),
            ),
        ),
        TourStep(
            id="more-crossings-less-waiting",
            title="More crossings, less waiting",
            script=L(
                novice=(
                    "Now suppose the setting that splits the processor into four "
                    "neighbourhoods were switched on. Intel and Dell have not said "
                    "that this processor offers it, so treat it as a what-if. The "
                    "same program now crosses between neighbourhoods on more than "
                    "half of its reads. The count of crossings between processors "
                    "is still zero. And the average wait is about 3 in 100 shorter "
                    "than with the setting off, because each worker's own data is "
                    "now close by. This stops being true only if the operating "
                    "system moves three workers in every four away from their data. "
                    "The delay figures are illustrative."
                ),
                standard=(
                    "A what-if, with the SNC modes to confirm. Split the socket "
                    "into four domains and 52.5 percent of accesses cross one, yet "
                    "mean latency is 1.079 times a near access against 1.113 with "
                    "SNC off, about 3 percent lower. Off already spreads every "
                    "address over all channels. SNC stops winning only when three "
                    "quarters of the threads have migrated away from their memory; "
                    "with two domains, half. Peak bandwidth is the same either way, "
                    "and cross-socket accesses stay zero. The far-domain ratio of "
                    "1.15 is illustrative."
                ),
                expert=(
                    "SNC4 (to confirm): 52.5% cross-domain, mean 1.079 vs 1.113 off "
                    "(r_d 1.15, illustrative). Break-even migration 75%, SNC2 50%. "
                    "Bandwidth flat; cross-socket 0."
                ),
            ),
            camera=frame(*_BOARD, pad=4.0),
            region_ids=_BOARD,
            layer_reveal=_ON_THE_BOARD,
            trace_cursor=8,
            duration_ms=36_000,
        ),
        TourStep(
            id="what-one-socket-costs",
            title="What one socket gives up",
            script=L(
                novice=(
                    "The lid goes back on. Over time the operating "
                    "system moves workers between cores. On the "
                    "two-processor machine that strands some of them "
                    "away from their data, and its count rises to 41 in "
                    "100. Here it stays at zero. That is the case for "
                    "one processor, and here is what it costs. The "
                    "server can never take a second processor, so its "
                    "ceiling is lower. Software priced by the core "
                    "costs the same. And nobody can measure any of this "
                    "yet, because Dell says the server arrives in 2027. "
                    "The loads and timings you have seen are "
                    "illustrative."
                ),
                standard=(
                    "With threads migrating, the two-socket "
                    "counterfactual rises from 35 to 41 percent while "
                    "this machine stays at zero. The limits belong "
                    "beside that. One package is the ceiling for cores "
                    "and memory, and a two-socket server of the same "
                    "generation holds twice as much. Per-core licences "
                    "do not shrink. Sub-NUMA clustering would bring "
                    "nodes back. And the R9810 is announced for 2027, "
                    "so the workload, watts and timings here are "
                    "illustrative and none of it has been measured."
                ),
                expert=(
                    "Migration: 2S 35 to 41%, R9810 0. One package is "
                    "the ceiling; per-core licences unchanged. Announced "
                    "for 2027; figures illustrative."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=9,
            duration_ms=34_000,
        ),
    ]

    return Tour(
        id="r9810-tour",
        title="Inside an R9810, with one socket",
        intro=L(
            novice=(
                "A guided walk through the server as it starts up and runs "
                "a program, narrated beat by beat. Sit back and watch, or "
                "pause and click anything to look closer; the tour waits "
                "for you."
            ),
            standard=(
                "A narrated walk through the one-socket server from power-on "
                "to a running workload. Watch it play, or pause and explore; "
                "Resume tour brings the camera back."
            ),
            expert="Narrated R9810 placement trace. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: NodeAnatomy) -> TourResponse:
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
