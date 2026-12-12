"""The narrated tour of the Dell PowerEdge R7625: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour` of eight beats
over Dell's starting build (one EPYC 9124, 12 x 3.5-inch, Riser Config 9).
The camera moves from the box to the parts each socket owns, pins the trace
at the moments that carry the story, and narrates them. The signature beat is
``the-socket-owns-the-slots``: the second processor goes in, and the DIMM
sockets, riser slots and fifteen riser configurations wired to it come with
it. Every number the scripts quote is read from ``simulate()``.

Layers ride with the tour rather than on the anatomy:

    0  the box: drives, fans, supplies, network, management, rear module
    1  what a socket owns: the processors, their DIMMs, the risers
"""

from __future__ import annotations

from twinkit.tour import CameraTarget, Tour, TourResponse, TourSource, TourStep, camera_around, whole_map

from .engine import simulate
from .leveling import L
from .models import ServerAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "the-socket-owns-the-slots"

_BOX = 0
_OWNED = 1


def layer_map(anatomy: ServerAnatomy) -> dict[str, int]:
    return {r.id: _OWNED if r.kind in {"cpu", "dimm", "riser"} else _BOX for r in anatomy.regions}


def _index(trace, phase: str) -> int:
    return next(i for i, s in enumerate(trace) if s.phase == phase)


def build_tour(anatomy: ServerAnatomy) -> Tour:
    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    trace = simulate()
    start, add, two, chassis, riser, gpus, room, up = (
        _index(trace, p) for p in ("start", "add-gpu", "second-socket", "chassis", "riser", "gpus", "room", "cpu-up"))
    s0, s2, s6 = trace[start], trace[two], trace[room]

    steps = [
        TourStep(
            id="two-sockets-one-filled",
            title="Two sockets, one processor",
            script=L(
                novice=(
                    "This is the Dell PowerEdge R7625 seen from above, with the front at the bottom "
                    "and the back at the top. It has two sockets for AMD processors. Dell's shop "
                    "starts the order with only one of them filled. This tour asks what the empty "
                    "one costs, and the answer is more than half the cores."
                ),
                standard=(
                    "The R7625, a 2U two-socket EPYC 9004 server, as a block map: front at the "
                    "bottom, rear at the top. Dell's US page starts it with one EPYC 9124. This tour "
                    "follows that order through eight changes and asks what the empty socket costs."
                ),
                expert="R7625 block map. Store default 1P 9124; eight changes to the order.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_BOX,
            trace_cursor=start,
            duration_ms=22_000,
        ),
        TourStep(
            id="what-one-socket-wires",
            title="What one processor wires",
            script=L(
                novice=(
                    f"With one processor, only the parts wired to it work. That is {s0.slots_cpu1} card "
                    f"slots on risers 1 and 2, and {s0.dimm_slots_usable} of the 24 memory slots. Dell's "
                    f"manual lists sixteen ways to fit the risers, and only one of them, configuration 9, "
                    f"works with one processor."
                ),
                standard=(
                    f"Manual Table 1 wires risers 1 and 2's slot 3 to processor 1. Config 9 is Table 2's "
                    f"only one-processor row: {s0.slots_cpu1} slots, {s0.lanes_cpu1} lanes. "
                    f"{s0.dimm_slots_usable} of 24 DIMM sockets, {s0.memory_bandwidth_gbps:.1f} GB/s."
                ),
                expert=f"Cfg 9: {s0.slots_cpu1} slots / {s0.lanes_cpu1} lanes, {s0.dimm_slots_usable} DIMMs.",
            ),
            camera=frame("riser1", "riser2", "cpu1", "dimms-cpu1"),
            region_ids=["riser1", "riser2", "cpu1", "dimms-cpu1"],
            layer_reveal=_OWNED,
            trace_cursor=start,
            duration_ms=26_000,
        ),
        TourStep(
            id="the-gpus-are-refused",
            title="Two GPUs, refused twice",
            script=L(
                novice=(
                    "The buyer adds two large graphics cards. Dell's own table for configuration 9 has "
                    "no row for them, and Dell's guide adds that the 12 big drives at the front leave no "
                    "room for any graphics card. Two separate rows say no."
                ),
                standard=(
                    f"Two double-wide GPUs on the default: {trace[add].blocking_rules} rows block them. "
                    "Table 14 lists no double-wide card for Config 9, and the technical guide (as quoted, "
                    "not re-read) allows no GPU on 12 x 3.5-inch."
                ),
                expert=f"+2 DW on Cfg 9 / 12x3.5: {trace[add].blocking_rules} blocking rows.",
            ),
            camera=frame("riser1", "riser2", "drives"),
            region_ids=["riser1", "riser2", "drives"],
            layer_reveal=_OWNED,
            trace_cursor=add,
            duration_ms=24_000,
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The socket owns the slots",
            script=L(
                novice=(
                    f"Now a second processor goes in, and the parts wired to it wake up. The usable "
                    f"memory slots go from {s0.dimm_slots_usable} to {s2.dimm_slots_usable}. Risers 3 and 4 "
                    f"start working, and instead of one riser configuration there are "
                    f"{s2.configs_selectable}. None of this was missing from the box. It was all there, "
                    f"waiting for a processor to be wired to."
                ),
                standard=(
                    f"The second EPYC brings its twelve channels ({s0.dimm_slots_usable} → "
                    f"{s2.dimm_slots_usable} DIMM sockets, {s2.memory_bandwidth_gbps:.1f} GB/s), its risers "
                    f"({s2.slots_cpu2} slots, {s2.lanes_cpu2} lanes on processor 2) and Table 2's "
                    f"{s2.configs_selectable} two-processor configurations. The slots belonged to the socket."
                ),
                expert=(
                    f"2P: {s2.dimm_slots_usable} DIMMs, {s2.memory_bandwidth_gbps:.1f} GB/s, CPU 2 slots "
                    f"{s2.slots_cpu2}, {s2.configs_selectable} configs."
                ),
            ),
            camera=frame("cpu2", "dimms-cpu2", "riser3", "riser4"),
            region_ids=["cpu2", "dimms-cpu2", "riser3", "riser4"],
            layer_reveal=_OWNED,
            trace_cursor=two,
            duration_ms=30_000,
        ),
        TourStep(
            id="front-and-risers",
            title="A new front, new risers",
            script=L(
                novice=(
                    "Two more changes before the cards fit. The front changes to 24 small drives, and "
                    "the risers change to configuration 4, whose long slots Dell lists for two "
                    "double-wide cards."
                ),
                standard=(
                    f"The 24 x 2.5-inch chassis releases the guide's 12 x 3.5-inch line; Riser Config 4 "
                    f"(Table 8) allows {trace[riser].dw_gpus_allowed} double-wide GPUs."
                ),
                expert=f"24x2.5 + Cfg 4: DW max {trace[riser].dw_gpus_allowed}.",
            ),
            camera=frame("drives", "riser1", "riser4"),
            region_ids=["drives", "riser1", "riser4"],
            layer_reveal=_OWNED,
            trace_cursor=riser,
            duration_ms=22_000,
        ),
        TourStep(
            id="the-gpus-go-in",
            title="The GPUs go in",
            script=L(
                novice=(
                    "The two graphics cards go in again, and this time every row allows them. It took a "
                    "processor, a front and a set of risers, and none of those is a graphics card."
                ),
                standard=(
                    f"The same two GPUs: {trace[gpus].blocking_rules} blocking rows. The socket, the "
                    "chassis and the risers had to change first."
                ),
                expert=f"2 DW GPU on 2P/24x2.5/Cfg 4: {trace[gpus].blocking_rules} blocks.",
            ),
            camera=frame("riser1", "riser4", "cpu1", "cpu2"),
            region_ids=["riser1", "riser4"],
            layer_reveal=_OWNED,
            trace_cursor=gpus,
            duration_ms=20_000,
        ),
        TourStep(
            id="the-room-takes-them-back",
            title="A warm room takes them back",
            script=L(
                novice=(
                    f"Then the server moves to a warmer room, one rated for air up to 40 °C. Dell's list "
                    f"for that room allows no graphics card at all, no memory module over 32 GB, and one "
                    f"power supply is not enough. {s6.blocking_rules} rows now block the build, and only "
                    f"{s6.processors_allowed_in_room} of the 18 processors are allowed in that room."
                ),
                standard=(
                    f"ASHRAE A3: {s6.blocking_rules} rows block the build (the GPUs, the 64 GB DIMMs, the "
                    f"single supply); {s6.processors_allowed_in_room} of 18 store processors are 200 W or less."
                ),
                expert=f"A3: {s6.blocking_rules} blocks; {s6.processors_allowed_in_room}/18 CPUs.",
            ),
            camera=frame("fans", "dimms-cpu1", "dimms-cpu2", "riser4"),
            region_ids=["fans", "dimms-cpu1", "dimms-cpu2", "riser4", "psus"],
            layer_reveal=_OWNED,
            trace_cursor=room,
            duration_ms=26_000,
        ),
        TourStep(
            id="more-cores-in-the-warm-room",
            title="More cores, in the warm room",
            script=L(
                novice=(
                    "Last, the buyer asks for the 96-core processor. It uses 360 watts, so the warm "
                    "room refuses it too. In an ordinary room it would be allowed. What a server may "
                    "hold depends on the sockets it has filled and on the room it lives in."
                ),
                standard=(
                    f"A 360 W EPYC 9654 in A3 adds one more blocking row ({trace[up].blocking_rules} in "
                    "all). The order's verdicts came from two places: the sockets and the room."
                ),
                expert=f"9654 @A3: {trace[up].blocking_rules} blocks.",
            ),
            camera=whole_map(anatomy),
            region_ids=["cpu1", "cpu2"],
            layer_reveal=_BOX,
            trace_cursor=up,
            duration_ms=22_000,
        ),
    ]

    return Tour(
        id="poweredge-r7625-tour",
        title="An R7625 with one socket filled: the socket owns the slots",
        intro=L(
            novice=(
                "A guided walk through one order for a two-socket server sold with one processor, and "
                "what the empty socket is holding. Watch, or pause and click anything to look closer."
            ),
            standard=(
                "A narrated walk through eight changes to one R7625 order. Watch it play, or pause and explore."
            ),
            expert="Narrated eight-change walk-through. Pause to explore.",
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
