"""The narrated tour of the PowerEdge R570: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: seven beats
that move a camera across the 2U server, peel it down to the one processor
and its sixteen memory slots, pin the default packing trace at the moments
that carry the story, and narrate each one. The frontend player owns the
clock; nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``memory-runs-out-first``: on the E-core processor the
fifth database opens a second server because the first one's memory is full,
while most of its cores are idle. Every number the scripts quote is read from
the engine's own trace when this module is imported, so the narration cannot
drift from the trace it is pinned to.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model:

    0  the parts the packing does not count: drives, fans, the rear of the
       board, the interposer, the network, boot and management cards
    1  the two limits chosen at purchase besides the processor: the power
       supply bays and the three accelerator positions
    2  the processor and the memory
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

from .bounds import BOUND_ROWS, bound_row, lower_bound
from .engine import _empty_free, _needs, comparison, expand, simulate
from .leveling import L
from .models import NodeAnatomy
from .presets import DEFAULT_SCENARIO, PROCESSORS

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "memory-runs-out-first"

_CHASSIS = 0
_PURCHASE = 1
_PROCESSOR = 2

_PSUS = ["psu-1", "psu-2"]
_ACCELS = ["accel-1", "accel-2", "accel-3"]
_DIMMS = ["dimm-a", "dimm-b"]

# --- Numbers, read from the engine ------------------------------------------

_TRACE = simulate(DEFAULT_SCENARIO)
#: The first step on which a server is opened by a resource, not by being first.
SIGNATURE_CURSOR = next(i for i, s in enumerate(_TRACE) if s.opened_by not in (None, "first"))
FULL_CURSOR = SIGNATURE_CURSOR - 1
PACKED_CURSOR = next(i for i, s in enumerate(_TRACE) if s.phase == "packed")
OUTCOME_CURSOR = len(_TRACE) - 1

_FULL = _TRACE[FULL_CURSOR].servers[0]
_SIG = _TRACE[SIGNATURE_CURSOR]
_PACKED = _TRACE[PACKED_CURSOR]
_OUT = _TRACE[OUTCOME_CURSOR]
_E = PROCESSORS["e-core-144"]
_P = PROCESSORS["p-core-86"]
_BY_PROC = {o.processor_id: o for o in comparison(DEFAULT_SCENARIO)}
_P_OUT = _BY_PROC["p-core-86"]

_CORES_FREE = _FULL.core_limit - _FULL.used_cores
_E_TB = _E.memory_ceiling_gb // 1024
_P_TB = _P.memory_ceiling_gb // 1024
_SUPPLY_W = DEFAULT_SCENARIO.power.rated_watts
_NEXT = _SIG.workload

# The floor under the default packing (DCI-274), read from bounds.py.
_BOUND = lower_bound(DEFAULT_SCENARIO)
_BOUND_ROW = bound_row(DEFAULT_SCENARIO)
_MEM_CAP = _empty_free(DEFAULT_SCENARIO)["memory"]
_MEM_TOTAL = sum(_needs(w)["memory"] for w in expand(DEFAULT_SCENARIO))
_BELOW = _BOUND.servers - 1
_ROWS_PROVED = sum(r.proved_fewest for r in BOUND_ROWS)
_BIG = [r for r in BOUND_ROWS if r.bound_kind == "big-item"]
_BIG_SERVERS = _BIG[0].bound_servers
_BIG_VOLUME = _BIG[0].volume_servers


def layer_map(anatomy: NodeAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"cpu", "memory"}:
            layers[region.id] = _PROCESSOR
        elif region.kind in {"power", "accelerator"}:
            layers[region.id] = _PURCHASE
        else:
            layers[region.id] = _CHASSIS
    return layers


def build_tour(anatomy: NodeAnatomy) -> Tour:
    """The R570 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="one-socket-from-above",
            title="A 2U server with one processor",
            script=L(
                novice=(
                    "This is a Dell PowerEdge R570, seen from above with the "
                    "front on the left. It is two rack units tall, the usual "
                    "size for a general-purpose server, but it has room for "
                    "one processor where most servers this size have two. "
                    "Drives are at the front, then a wall of fans, then the "
                    "processor with memory on both sides, then the cards and "
                    "the power supplies at the back. This tour is not about "
                    "switching it on. It is about deciding how many of them "
                    "to buy."
                ),
                standard=(
                    "This is the Dell PowerEdge R570, seen from above with "
                    "the front on the left: a 2U server with one Intel Xeon 6 "
                    "socket and 16 memory slots. It is built from the same "
                    "modules as the two-socket R770, whose twin covers "
                    "power-on. This one is a sizing twin. A fleet of "
                    "workloads is about to be packed onto R570s, and no "
                    "server has been opened yet."
                ),
                expert="R570, 2U 1S Xeon 6, top-down, front left. Sizing trace; no servers open.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_CHASSIS,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="three-positions-one-supply",
            title="Two limits chosen at purchase",
            script=L(
                novice=(
                    "A server can only offer so much of four things. Two of "
                    "them are at the back. There are three positions for "
                    "large accelerator cards, and no fourth. And there are "
                    "two bays for power supplies. Dell's US store fits one "
                    f"supply by default, rated at {_SUPPLY_W} watts, and "
                    "puts a blank plate in the other bay. Everything the "
                    "server draws has to fit inside what one supply can "
                    "deliver. Three of the 350 watt cards Dell lists would "
                    f"need 1,050 watts between them, more than {_SUPPLY_W}."
                ),
                standard=(
                    "Two of the server's four limits are at the rear. Dell's "
                    "manual allows up to three double-wide accelerators, at "
                    "350 W or 400 W each. And the power budget is the rating "
                    "of one supply: the US store's default build has a "
                    f"single {_SUPPLY_W} W unit, the 1+0 arrangement, with a "
                    "blank in the second bay. Three 350 W cards are 1,050 W "
                    "before the processor draws anything, so the default "
                    "supply cannot feed the positions the chassis has."
                ),
                expert=(
                    f"Rear limits: 3 DW positions (350 or 400 W each) and one "
                    f"PSU rating, {_SUPPLY_W} W in the default 1+0 build. "
                    "3 x 350 W exceeds it."
                ),
            ),
            camera=frame(*_PSUS, *_ACCELS),
            region_ids=[*_ACCELS, "psu-1"],
            layer_reveal=_PURCHASE,
            trace_cursor=0,
            duration_ms=30_000,
        ),
        TourStep(
            id="sixteen-slots-two-ceilings",
            title="One socket, sixteen slots, two ceilings",
            script=L(
                novice=(
                    "The other two limits are in the middle: the processor "
                    "and its memory. The processor comes in two kinds. One "
                    f"has up to {_E.cores} small cores. The other has up to "
                    f"{_P.cores} stronger ones. There are sixteen memory "
                    "slots either way, eight on each side. Dell's manual "
                    "lists memory modules of up to 64 gigabytes for the "
                    f"first kind, which fills the slots at {_E_TB} terabyte. "
                    "For the second kind it lists modules of up to 256 "
                    f"gigabytes, which makes {_P_TB} terabytes. More cores "
                    "come with less memory, in the same box."
                ),
                standard=(
                    "The other two limits are the processor's cores and the "
                    "memory ceiling, and one choice sets both. An E-core "
                    f"processor gives up to {_E.cores} cores; a P-core "
                    f"processor up to {_P.cores}. Dell's manual lists 64 GB "
                    "as the largest module for E-cores and 256 GB for "
                    f"P-cores, so the same sixteen slots stop at {_E_TB} TB "
                    f"or {_P_TB} TB. The manual does not say why. This trace "
                    f"uses the {_E.cores}-core part."
                ),
                expert=(
                    f"Core type sets both: E-core {_E.cores}C with {_E_TB} TB "
                    f"(16 x 64 GB), P-core {_P.cores}C with {_P_TB} TB "
                    f"(16 x 256 GB). Trace uses {_E.cores}C."
                ),
            ),
            camera=frame("cpu", *_DIMMS, pad=3.0),
            region_ids=["cpu", *_DIMMS],
            layer_reveal=_PROCESSOR,
            trace_cursor=0,
            duration_ms=32_000,
        ),
        TourStep(
            id="first-server-fills",
            title="The first server takes four databases",
            script=L(
                novice=(
                    "Now the jobs arrive, biggest first. Each of the first "
                    "few is a database that wants 16 cores and 256 gigabytes "
                    f"of memory. Four of them have gone onto server 1. "
                    f"Together they use {_FULL.used_cores} of its "
                    f"{_FULL.core_limit} cores, less than half. They also "
                    f"use {_FULL.used_memory_gb:,} gigabytes of memory, "
                    "which is all of it. The sizes of these jobs are made up "
                    "for illustration. The server's limits are Dell's."
                ),
                standard=(
                    "The fleet is placed largest first. Four in-memory "
                    "databases of 16 vCPUs and 256 GB are on server 1. They "
                    f"use {_FULL.used_cores} of {_FULL.core_limit} cores and "
                    f"{_FULL.used_memory_gb:,} of {_FULL.memory_limit_gb:,} GB: "
                    f"the memory is full with {_CORES_FREE} cores free. The "
                    "workload sizes are illustrative."
                ),
                expert=(
                    f"Server 1: 4 DBs, {_FULL.used_cores}/{_FULL.core_limit} "
                    f"cores, {_FULL.used_memory_gb}/{_FULL.memory_limit_gb} GB. "
                    "Workloads illustrative."
                ),
            ),
            camera=frame("cpu", *_DIMMS, pad=3.0),
            region_ids=["cpu", *_DIMMS],
            layer_reveal=_PROCESSOR,
            trace_cursor=FULL_CURSOR,
            duration_ms=28_000,
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer (spec 29).
            question=TourQuestion(
                prompt=L(
                    novice=(
                        f"The next database also wants {_NEXT.vcpus} cores "
                        f"and {_NEXT.memory_gb} gigabytes of memory. Server 1 "
                        f"still has {_CORES_FREE} cores doing nothing. Where "
                        "do you think the database goes?"
                    ),
                    standard=(
                        f"The fifth database needs {_NEXT.vcpus} vCPUs and "
                        f"{_NEXT.memory_gb} GB. Server 1 has {_CORES_FREE} "
                        "cores free. Where is it placed?"
                    ),
                    expert=(
                        f"Next: {_NEXT.vcpus} vCPU, {_NEXT.memory_gb} GB. "
                        f"Server 1 has {_CORES_FREE} cores free. Placement?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "On server 1. It has plenty of cores left, and "
                            "cores are what a server is bought for"
                        ),
                        standard="On server 1, which has more than enough cores free",
                        expert="Server 1: cores are free",
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "On a new server. Server 1 has cores left but no "
                            "memory left, and the database needs both"
                        ),
                        standard=(
                            "On a second server: server 1 has no memory "
                            "left, whatever its cores"
                        ),
                        expert="Server 2: memory is full on server 1",
                    )),
                    TourChoice(text=L(
                        novice=(
                            "On server 1, after more memory modules are "
                            "added to its empty slots"
                        ),
                        standard="On server 1, once more memory is fitted to it",
                        expert="Server 1, after a memory upgrade",
                    )),
                ],
                explanation=L(
                    novice=(
                        "A job needs every one of its resources on the same "
                        "server. Server 1's memory is full, so the database "
                        "cannot go there, however many cores are free. More "
                        "memory cannot be added either: all sixteen slots "
                        "already hold the largest module Dell lists for "
                        "this kind of processor. So a second server opens."
                    ),
                    standard=(
                        "A workload must fit in all four resources on one "
                        "server. Server 1 is at the E-core memory ceiling, "
                        "sixteen 64 GB modules, so there is no slot to add "
                        "to. A second server opens, opened by memory."
                    ),
                    expert=(
                        "Fit is conjunctive. Server 1 is at the E-core "
                        "ceiling (16 x 64 GB). Server 2 opens, by memory."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Memory runs out first",
            script=L(
                novice=(
                    "The fifth database opens a second server. The reason is "
                    "memory. Look at what was left behind on server 1: "
                    f"{_SIG.stranded_cores} cores that are paid for, powered "
                    "and idle, because every job still waiting needs memory "
                    "that server does not have. The memory banks are lit "
                    "here because they are what ran out. On this kind of "
                    "processor, with this kind of job, the server is full "
                    "long before its processor is busy."
                ),
                standard=(
                    "The fifth database opens server 2, and the trace "
                    "records why: memory ran out first. Server 1 is left "
                    f"with {_SIG.stranded_cores} cores stranded, bought and "
                    "idle, since nothing still waiting can use them without "
                    "memory. That is the binding constraint for this fleet "
                    f"on the {_E.cores}-core E-core part: the "
                    f"{_E_TB} TB ceiling, not the core count."
                ),
                expert=(
                    f"DB 5 opens server 2, opened by memory. "
                    f"{_SIG.stranded_cores} cores stranded on server 1. "
                    f"Binding: the {_E_TB} TB E-core ceiling."
                ),
            ),
            camera=frame("cpu", *_DIMMS, pad=3.0),
            region_ids=_DIMMS,
            layer_reveal=_PROCESSOR,
            trace_cursor=SIGNATURE_CURSOR,
            duration_ms=30_000,
        ),
        TourStep(
            id="same-fleet-other-processor",
            title="The same fleet on the other processor",
            script=L(
                novice=(
                    f"All the jobs are placed. It took {_PACKED.server_count} "
                    "servers, and memory was the reason for every one after "
                    f"the first. {_PACKED.stranded_cores} of the "
                    f"{_PACKED.bought_cores} cores that were bought are "
                    "doing nothing. Now suppose the same jobs went onto the "
                    f"other kind of processor, the one with {_P.cores} "
                    f"cores and room for {_P_TB} terabytes of memory. They "
                    f"fit on {_P_OUT.server_count} servers, and this time "
                    "the reason for each new server is cores. Fewer cores, "
                    "fewer servers, because cores were never the problem."
                ),
                standard=(
                    f"Packed: {_PACKED.server_count} servers, each after the "
                    f"first opened by memory, with {_PACKED.stranded_cores} "
                    f"of {_PACKED.bought_cores} cores stranded. The engine "
                    f"runs the same fleet on the {_P.cores}-core P-core part "
                    f"for comparison: {_P_OUT.server_count} servers, opened "
                    "by cores, with most of the memory ceiling unused. The "
                    "binding constraint moved from memory to cores, and the "
                    "processor with fewer cores needs one server fewer."
                ),
                expert=(
                    f"E-core {_E.cores}C: {_PACKED.server_count} servers by "
                    f"memory, {_PACKED.stranded_cores}/{_PACKED.bought_cores} "
                    f"cores stranded. P-core {_P.cores}C: "
                    f"{_P_OUT.server_count} servers by cores."
                ),
            ),
            camera=frame("cpu", *_DIMMS, pad=3.0),
            region_ids=["cpu"],
            layer_reveal=_PROCESSOR,
            trace_cursor=PACKED_CURSOR,
            duration_ms=34_000,
        ),
        TourStep(
            id="four-is-the-fewest",
            title="Four is the fewest",
            script=L(
                novice=(
                    f"Could a smarter way of placing the jobs have used fewer "
                    f"than {_BOUND_ROW.packed_servers} servers? Here it cannot, "
                    "and a sum shows why. Added together, the jobs ask for "
                    f"{_MEM_TOTAL:,} GB of memory. One server holds "
                    f"{_MEM_CAP:,} GB, so {_BELOW} servers hold "
                    f"{_BELOW * _MEM_CAP:,} GB, which is not enough. No "
                    f"arrangement gets round that, so {_BOUND.servers} is the "
                    "fewest. The same check, or a second one that counts jobs "
                    "too big to share a server, proves the count on every one "
                    f"of the twin's {len(BOUND_ROWS)} scenarios. On the "
                    "inference fleet with the 800 W supply, adding up says "
                    f"{_BIG_VOLUME}, but {_BIG_SERVERS} services each need more than half "
                    f"a server's watts, so {_BIG_SERVERS} is the fewest there. "
                    "The jobs are made up; this is not Dell sizing advice."
                ),
                standard=(
                    f"Is {_BOUND_ROW.packed_servers} the fewest? First fit is a "
                    "heuristic, so the twin puts a floor under it. The fleet "
                    f"needs {_MEM_TOTAL:,} GB and {_BELOW} servers at "
                    f"{_MEM_CAP:,} GB each hold {_BELOW * _MEM_CAP:,}, so no "
                    f"packing can use fewer than {_BOUND.servers}: the volume "
                    "bound on memory, and the count equals it. The larger of "
                    "that and a big-item bound (workloads over half a server "
                    "cannot share one) equals the count on all "
                    f"{_ROWS_PROVED} of {len(BOUND_ROWS)} scenario rows. On "
                    f"inference with 800 W supplies the totals say "
                    f"{_BIG_VOLUME} and the big-item bound on watts says "
                    f"{_BIG_SERVERS}, which first fit meets. Illustrative "
                    "workloads, not Dell sizing guidance."
                ),
                expert=(
                    f"FFD {_BOUND_ROW.packed_servers} = L1 on memory, "
                    f"ceil({_MEM_TOTAL:,}/{_MEM_CAP:,}). max(L1, L2) tight on "
                    f"{_ROWS_PROVED}/{len(BOUND_ROWS)}; inference on 800 W: "
                    f"L1 {_BIG_VOLUME}, L2 {_BIG_SERVERS} by watts."
                ),
            ),
            camera=frame("cpu", *_DIMMS, pad=3.0),
            region_ids=_DIMMS,
            layer_reveal=_PROCESSOR,
            trace_cursor=PACKED_CURSOR,
            duration_ms=30_000,
        ),
        TourStep(
            id="one-feed-lost",
            title="One power feed is lost",
            script=L(
                novice=(
                    "One last thing, about the power supply. The building "
                    "has two power feeds, and the one these servers are "
                    "plugged into fails. Each server has a single supply and "
                    f"a blank plate where a second could be. All "
                    f"{_OUT.servers_dark} servers go dark at once and all "
                    f"{_OUT.workloads_offline} jobs stop. Bought with two "
                    "supplies, one on each feed, the same servers would "
                    "have kept running. That choice is made on the order "
                    "form, and the default is one."
                ),
                standard=(
                    "The trace ends by losing power feed A, and PSU 1 with "
                    "it. This is the default 1+0 build, so nothing takes "
                    f"over: {_OUT.servers_dark} servers are dark and "
                    f"{_OUT.workloads_offline} workloads are offline. The "
                    "1+1 build of the same rating packs identically, "
                    "because the budget is one supply either way, and loses "
                    "nothing here."
                ),
                expert=(
                    f"Feed A lost. 1+0: {_OUT.servers_dark} servers dark, "
                    f"{_OUT.workloads_offline} workloads offline. 1+1 packs "
                    "the same and holds."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=_PSUS,
            layer_reveal=_CHASSIS,
            trace_cursor=OUTCOME_CURSOR,
            duration_ms=28_000,
        ),
    ]

    return Tour(
        id="r570-tour",
        title="Sizing with an R570",
        intro=L(
            novice=(
                "A guided walk through the server and through the question "
                "of how many to buy, narrated beat by beat. Sit back and "
                "watch, or pause and click anything to look closer; the tour "
                "waits for you."
            ),
            standard=(
                "A narrated walk through the one-socket server and the "
                "packing trace. Watch it play, or pause and explore; Resume "
                "tour brings the camera back."
            ),
            expert="Narrated R570 sizing trace. Pause to explore; resume restores framing.",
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
