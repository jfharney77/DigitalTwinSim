"""The narrated tour of the Dell PowerEdge R6615: pure data.

Seven beats over the block map, pinned to the default trace. The signature
beat, ``capacity-has-one-knob``, points at the ``twelve-largest`` step:
sixteen times the capacity at an unchanged ceiling. Every number is read from
the engine here. Pure (AST-checked).

Layers: 0 the power supplies and PCIe slots; 1 drives and fans; 2 the
processor and its memory.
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

from .engine import DIMMS, growth, simulate
from .leveling import L
from .models import ServerAnatomy

SIGNATURE_STEP_ID = "capacity-has-one-knob"
_LAYERS = {"power": 0, "riser": 0, "storage": 1, "cooling": 1, "cpu": 2, "dimm": 2}


def layer_map(anatomy: ServerAnatomy) -> dict[str, int]:
    return {r.id: _LAYERS[r.kind] for r in anatomy.regions}


def build_tour(anatomy: ServerAnatomy) -> Tour:
    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    one, half, small, _, _, largest, cores, _ = simulate()
    full = f"{largest.ceiling_gbs:g}"
    grow = growth(12, 64)
    few = small.ceiling_gbs / 16

    steps = [
        TourStep(
            id="one-slot-per-channel",
            title="Twelve channels, twelve slots",
            script=L(
                novice=(
                    "This is the Dell PowerEdge R6615, drawn from above with its front on the left. One AMD "
                    "processor sits in the middle. Around it are twelve memory slots. The processor has twelve "
                    "separate paths to memory, and each one leads to exactly one slot. Remember that count, "
                    "because everything else on this tour follows from it."
                ),
                standard=(
                    "The R6615 from above, front on the left: drive bays, four fans, one 4th-generation EPYC "
                    "with twelve DIMM slots, three PCIe slots and two power supplies. The processor has twelve "
                    "memory channels, so each slot has a channel to itself."
                ),
                expert="R6615 plan view: 1S EPYC 9004, 12 channels, 12 slots.",
            ),
            camera=whole_map(anatomy), region_ids=[], layer_reveal=0, trace_cursor=0, duration_ms=26_000,
        ),
        TourStep(
            id="one-module-one-channel",
            title="One module uses one channel",
            script=L(
                novice=(
                    f"Put in a single stick and one path carries data, at most {one.ceiling_gbs:g} gigabytes a "
                    f"second. The other eleven wait. A bigger stick would hold more, but it would still be on "
                    f"one path, and it would be read no faster."
                ),
                standard=(
                    f"A single module lights a single channel: {one.ceiling_gbs:g} GB/s. A larger module would "
                    f"add capacity there and no bandwidth at all."
                ),
                expert=f"1 module: 1 channel, {one.ceiling_gbs:g} GB/s.",
            ),
            camera=frame("cpu", *DIMMS[:6]), region_ids=["cpu", "dimm-1"], layer_reveal=2, trace_cursor=0,
            duration_ms=20_000,
        ),
        TourStep(
            id="half-the-channels-idle",
            title="384 GB on half the channels",
            script=L(
                novice=(
                    f"Six sticks of 64 gigabytes make {half.capacity_gb} gigabytes, which sounds generous. But "
                    f"six paths are still empty, so the limit is {half.ceiling_gbs:g} gigabytes a second. "
                    f"Twelve tiny sticks would hold half as much and be read twice as fast."
                ),
                standard=(
                    f"Six 64 GB modules hold {half.capacity_gb} GB and leave six channels idle: "
                    f"{half.ceiling_gbs:g} GB/s. Twelve 16 GB modules hold half of that at twice the ceiling."
                ),
                expert=f"6 x 64: {half.ceiling_gbs:g} GB/s, six channels idle.",
            ),
            camera=frame("cpu", *DIMMS), region_ids=["cpu", *DIMMS[:6]], layer_reveal=2, trace_cursor=1,
            duration_ms=22_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        f"Fill all twelve slots with small 16 gigabyte sticks and the limit is {full} gigabytes a "
                        f"second. Now change every stick for one sixteen times bigger. What happens to that limit?"
                    ),
                    standard=(
                        f"Twelve 16 GB modules reach {full} GB/s. Swap them for twelve 256 GB modules. What is "
                        f"the ceiling now?"
                    ),
                    expert="12 x 16 to 12 x 256: ceiling?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice="It goes up, because bigger sticks move more data.",
                        standard="Higher: larger modules move more data.", expert="Higher.",
                    )),
                    TourChoice(correct=True, text=L(
                        novice=f"It stays at {full} gigabytes a second, because the paths have not changed.",
                        standard=f"The same {full} GB/s.", expert=f"{full}.",
                    )),
                    TourChoice(text=L(
                        novice="It goes down, because big sticks slow the memory.",
                        standard="Lower: large modules slow the bus.", expert="Lower.",
                    )),
                ],
                explanation=L(
                    novice=(
                        "It stays the same. The limit is the number of paths times the speed of each, and neither "
                        "one depends on how much a stick holds."
                    ),
                    standard="The same. Channels times speed sets the ceiling, and module size is in neither.",
                    expert="Same: channels x MT/s x 8.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Capacity has one knob",
            script=L(
                novice=(
                    f"Here are twelve of the biggest sticks: {largest.capacity_gb:,} gigabytes, sixteen times "
                    f"the {small.capacity_gb} we would have with the smallest. The speed limit is still {full} "
                    f"gigabytes a second. The server holds more and reads no faster, so going through all of "
                    f"it once takes {largest.sweep_seconds:g} seconds instead of {small.sweep_seconds:g}. Once "
                    f"the slots are full, the size of the stick is the one thing left to turn."
                ),
                standard=(
                    f"Twelve 256 GB modules: {largest.capacity_gb:,} GB, sixteen times the {small.capacity_gb} GB "
                    f"of the smallest full board, at the same {full} GB/s. Reading it all once goes from "
                    f"{small.sweep_seconds:g} to {largest.sweep_seconds:g} seconds. Capacity has one knob, the "
                    f"module size, and bandwidth is not on it."
                ),
                expert=(
                    f"{small.capacity_gb} to {largest.capacity_gb:,} GB at {full} GB/s; sweep "
                    f"{small.sweep_seconds:g} to {largest.sweep_seconds:g} s."
                ),
            ),
            camera=frame("cpu", *DIMMS), region_ids=["cpu", *DIMMS], layer_reveal=2, trace_cursor=5,
            duration_ms=32_000,
        ),
        TourStep(
            id="no-slot-to-grow-into",
            title="A full board cannot be added to",
            script=L(
                novice=(
                    f"There is a price for this simplicity. Every slot is in use, so nothing can be added. To "
                    f"double a server with twelve 64 gigabyte sticks, you pull out all {grow.modules_removed} "
                    f"and buy {grow.modules_bought} bigger ones. Leaving slots empty avoids that, but each "
                    f"empty slot is an idle path."
                ),
                standard=(
                    f"The price is growth. Doubling twelve 64 GB modules takes all {grow.modules_removed} out "
                    f"and puts {grow.modules_bought} x {grow.dimm_gb} GB in. Holding slots back avoids the "
                    f"waste, and idles a channel for each one. The two growth stories on the first page play "
                    f"both choices."
                ),
                expert="Full board doubles by 12 out, 12 in; spare slots cost channels.",
            ),
            camera=frame(*DIMMS), region_ids=list(DIMMS), layer_reveal=2, trace_cursor=5, duration_ms=26_000,
        ),
        TourStep(
            id="cores-divide-it",
            title="The cores divide what is fixed",
            script=L(
                novice=(
                    f"The processor's cores share those {full} gigabytes a second. With 16 cores, each can have "
                    f"{few:.1f}. With 128 cores, each gets {cores.per_core_gbs:g}. If your program is hungry "
                    f"for memory speed, fewer cores may serve it better."
                ),
                standard=(
                    f"{full} GB/s is {few:.1f} GB/s a core on the 16-core EPYC 9174F and "
                    f"{cores.per_core_gbs:g} on the 128-core 9754. With the ceiling fixed, the core count sets "
                    f"each core's share."
                ),
                expert=f"{few:.1f} GB/s per core at 16C, {cores.per_core_gbs:g} at 128C.",
            ),
            camera=frame("cpu"), region_ids=["cpu"], layer_reveal=2, trace_cursor=6, duration_ms=20_000,
        ),
        TourStep(
            id="the-successor-has-two",
            title="The R6715 has a second way",
            script=L(
                novice=(
                    "The server that followed this one, the R6715, has two slots on every path. It can grow by "
                    "adding sticks, and it slows down when it does. The R6615 cannot do either. Try your own "
                    "board on the first page, and see what doubling it would take."
                ),
                standard=(
                    "The R6715 puts two slots on each channel: it can grow in place, and its bus slows when it "
                    "does. The R6615 does neither. Build a board on the first page to see its ceiling and what "
                    "doubling it would take."
                ),
                expert="R6715: 2 DPC, grows and slows. R6615: 1 DPC, neither.",
            ),
            camera=whole_map(anatomy), region_ids=[], layer_reveal=0, trace_cursor=7, duration_ms=22_000,
        ),
    ]
    return Tour(
        id="poweredge-r6615-tour",
        title="Inside an R6615: twelve slots and one decision",
        intro=L(
            novice=(
                "A guided walk around one slim server and its memory, narrated beat by beat. Watch it play, or "
                "pause and click anything to look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk around the R6615's memory. Watch it play, or pause and explore; Resume tour "
                "brings the camera back."
            ),
            expert="Narrated memory walk-through.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: ServerAnatomy) -> TourResponse:
    return TourResponse(
        tour=build_tour(anatomy), layers=layer_map(anatomy), map_width=anatomy.width, map_height=anatomy.height,
    )


from .anatomy import ANATOMY  # noqa: E402

TOUR_RESPONSE = build_response(ANATOMY)
