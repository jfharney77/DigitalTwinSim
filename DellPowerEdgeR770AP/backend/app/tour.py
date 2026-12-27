"""The narrated tour of the Dell PowerEdge R770AP: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that move a camera over the block map, peel it from the parts every server
has to the two sockets and their 24 one-slot channels, pin the trace at the
steps that carry the story, and narrate each one. The frontend player owns
the clock; nothing here knows about time, I/O or the web (AST-checked).

The signature beat is ``per-socket-not-per-core``: trained at 6,400 MT/s,
the ceiling a socket is 1.5 times the R770's and the ceiling a core is the
same. The beat before it asks the reader to predict the per-core figure.
Each beat's ``trace_cursor`` is the step whose description says the same.

Layers (region id -> layer):

    0  what every server has: supplies, fans, drives, boot, network, iDRAC,
       PCIe slots
    1  the two processors and the 24 DIMM slots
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

from .engine import CORE_STEPS, FILL_STEPS, R770_GBPS_PER_CORE, slots_for
from .leveling import L
from .memory import (
    CHANNELS_PER_SOCKET,
    CORES_PER_SOCKET,
    MRDIMM_MTS,
    R770_CHANNELS_PER_SOCKET,
    R770_MTS,
    RDIMM_MTS,
    knee_cores,
    peak_gbps,
    per_core,
    delivered_gbps,
)
from .models import ServerAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "per-socket-not-per-core"

_CHASSIS = 0
_MEMORY = 1

#: Trace indices, derived from the engine's step lists.
CURSOR_HALF = 1 + FILL_STEPS.index(R770_CHANNELS_PER_SOCKET)
CURSOR_FULL = 1 + FILL_STEPS.index(CHANNELS_PER_SOCKET)
CURSOR_TRAIN = CURSOR_FULL + 1
CURSOR_STREAM = CURSOR_TRAIN + 1
CURSOR_ALL_CORES = CURSOR_STREAM + len(CORE_STEPS)
CURSOR_GHOST = CURSOR_ALL_CORES + 1

_PEAK = peak_gbps(CHANNELS_PER_SOCKET, RDIMM_MTS)
_R770 = peak_gbps(R770_CHANNELS_PER_SOCKET, R770_MTS)
_PC = per_core(CHANNELS_PER_SOCKET, RDIMM_MTS, CORES_PER_SOCKET)
_KNEE = knee_cores(CHANNELS_PER_SOCKET, RDIMM_MTS)
_FLAT = delivered_gbps(CORES_PER_SOCKET, CHANNELS_PER_SOCKET, RDIMM_MTS)
_MR = peak_gbps(CHANNELS_PER_SOCKET, MRDIMM_MTS)
_MR_PC = per_core(CHANNELS_PER_SOCKET, MRDIMM_MTS, CORES_PER_SOCKET)
_NAIVE = round(R770_GBPS_PER_CORE * 1.5, 2)


def layer_map(anatomy: ServerAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind."""
    return {
        region.id: _MEMORY if region.kind in {"cpu", "dimm"} else _CHASSIS
        for region in anatomy.regions
    }


def build_tour(anatomy: ServerAnatomy) -> Tour:
    """The PowerEdge R770AP tour, framed against ``anatomy``."""

    slots = [r.id for r in anatomy.regions if r.kind == "dimm"]
    socket1 = [s for s in slots if s.startswith("slot-a")]

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    memory_field = frame("cpu-1", "cpu-2", *slots)
    socket_field = frame("cpu-1", *socket1)

    steps = [
        TourStep(
            id="two-sockets-two-units",
            title="Two processors in two rack units",
            script=L(
                novice=(
                    "This is the Dell PowerEdge R770AP, a server two rack "
                    "units tall. We are looking down on a map of its parts, "
                    "not a photograph, with the back of the server at the "
                    "top. In the middle are its two processors, each with "
                    "twelve memory slots beside it. The question this "
                    "server answers is what the AP, Advanced Performance, "
                    "actually buys you over the ordinary R770. No memory "
                    "is installed yet."
                ),
                standard=(
                    "The PowerEdge R770AP as a block map, rear at the top. "
                    "Two Xeon 6 6900-series sockets, twelve DDR5 slots "
                    "each. The question: what does the AP buy over the "
                    "R770? Nothing is installed yet."
                ),
                expert="R770AP block map: 2S Xeon 6 6900P, 24 slots, empty.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_CHASSIS,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="what-every-server-has",
            title="The parts every server has",
            script=L(
                novice=(
                    "First, the ordinary parts. Two power supplies at the "
                    "ends of the back, either able to run the server alone. "
                    "Between them, five slots for plug-in cards, two network "
                    "cards, a small boot device and a management computer "
                    "called iDRAC. A row of up to six fans, and drive bays "
                    "at the front. Dell lists air cooling only, and no "
                    "graphics cards."
                ),
                standard=(
                    "Rear: two Titanium supplies, five PCIe Gen5 x16 slots, "
                    "two OCP 3.0 positions, BOSS-N1 and iDRAC10. Six "
                    "hot-swap fans, air only; Gen5 NVMe bays at the front. "
                    "Dell lists GPU as N/A."
                ),
                expert="2 PSUs, 5x Gen5 x16, 2x OCP, BOSS-N1, iDRAC10; 6 fans, air; NVMe front.",
            ),
            camera=whole_map(anatomy),
            region_ids=["psu-1", "psu-2", "pcie-slots", "ocp", "boss", "idrac", "fans", "drive-bays"],
            layer_reveal=_CHASSIS,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="the-r770s-channel-count",
            title="Eight channels a socket: the R770's count",
            script=L(
                novice=(
                    "Halfway: eight slots per processor are filled. "
                    "Eight paths per processor is what the "
                    "ordinary R770 has. Its processors have up to 86 cores; "
                    "these have up to 128. So the AP needs its extra four "
                    "paths just to keep each core as well fed as the R770's."
                ),
                standard=(
                    "At sixteen DIMMs each socket has the R770 twin's eight "
                    f"channels, {_R770} GB/s, behind up to 128 cores instead "
                    "of 86. Filling the other four channels raises the "
                    f"ceiling a socket to {_PEAK} GB/s."
                ),
                expert=f"8ch/socket = R770's {_R770} GB/s, but 128C vs 86C.",
            ),
            camera=memory_field,
            region_ids=["cpu-1", "cpu-2", *slots_for(R770_CHANNELS_PER_SOCKET)],
            layer_reveal=_MEMORY,
            trace_cursor=CURSOR_HALF,
            duration_ms=26_000,
        ),
        TourStep(
            id="every-slot-is-a-channel",
            title="Every slot is a channel",
            script=L(
                novice=(
                    "Now the memory. Each processor reaches memory along "
                    "twelve paths called channels, and this board gives "
                    "every path exactly one slot. So the 24 slots are 24 "
                    "paths, and no two sticks ever share one. That has a "
                    "cost: there is no second slot to fill for more memory. "
                    "With 128 GB sticks in all 24, the server holds 3 TB, "
                    "Dell's limit."
                ),
                standard=(
                    "Twelve channels a socket, one slot on each: every slot "
                    "is a channel, and a full board is one DIMM per channel "
                    "everywhere. There is no two-DIMMs-per-channel build to "
                    "buy capacity with, so 24 x 128 GB is the 3 TB ceiling. "
                    "The AP buys channels, not capacity."
                ),
                expert="12ch x 1 slot a socket; 24 x 128 GB = 3 TB cap. No 2DPC.",
            ),
            camera=memory_field,
            region_ids=["cpu-1", "cpu-2", *slots],
            layer_reveal=_MEMORY,
            trace_cursor=CURSOR_FULL,
            duration_ms=28_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        f"Next, all twelve paths per processor run at full "
                        f"speed: {_PEAK} gigabytes a second per processor "
                        f"against the R770's {_R770}, one and a half times "
                        f"as much. The R770 gives each of its 86 cores at "
                        f"most {R770_GBPS_PER_CORE:.2f} gigabytes a second. What "
                        f"does each of the AP's 128 cores get?"
                    ),
                    standard=(
                        f"Next: twelve channels at 6,400 MT/s, {_PEAK} GB/s a "
                        f"socket against the R770's {_R770}. The R770's "
                        f"ceiling a core is {R770_GBPS_PER_CORE:.2f} GB/s at 86 "
                        f"cores. What is the AP's at 128 cores?"
                    ),
                    expert=f"{_PEAK} vs {_R770} GB/s/socket; R770 {R770_GBPS_PER_CORE:.2f}/core at 86C. AP at 128C?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice=f"One and a half times as much too, about {_NAIVE} gigabytes a second",
                        standard=f"1.5 times too: about {_NAIVE} GB/s",
                        expert=f"~{_NAIVE} (1.5x)",
                    )),
                    TourChoice(correct=True, text=L(
                        novice=f"Almost exactly the same, {_PC:.2f} gigabytes a second, because the cores grew as much as the paths",
                        standard=f"About the same: {_PC:.2f} GB/s",
                        expert=f"{_PC:.2f} (1.008x)",
                    )),
                    TourChoice(text=L(
                        novice="Less than the R770, because more cores have to share",
                        standard="Less than the R770's",
                        expert="Below 4.76",
                    )),
                ],
                explanation=L(
                    novice=(
                        f"The paths grew from eight to twelve, one and a "
                        f"half times. The cores grew from 86 to 128, almost "
                        f"exactly one and a half times too. Divide one by "
                        f"the other and each core gets {_PC:.2f} gigabytes a "
                        f"second here and {R770_GBPS_PER_CORE:.2f} on the R770. "
                        f"A whole processor does more; one core does not."
                    ),
                    standard=(
                        f"Channels rose 1.5 times and cores 1.49 times, so "
                        f"{_PEAK} / 128 = {_PC:.2f} GB/s a core against "
                        f"{_R770} / 86 = {R770_GBPS_PER_CORE:.2f}. The gain is "
                        f"per socket, not per core."
                    ),
                    expert=f"{_PEAK}/128 = {_PC:.2f} vs {_R770}/86 = {R770_GBPS_PER_CORE:.2f}.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The AP's bandwidth is per socket, not per core",
            script=L(
                novice=(
                    f"Training is done and all 24 paths run at 6,400 MT/s. "
                    f"Each processor can now move at most {_PEAK} gigabytes "
                    f"a second, one and a half times the R770's {_R770}. "
                    f"Each core's share is at most {_PC:.2f} gigabytes a "
                    f"second, against the R770's {R770_GBPS_PER_CORE:.2f}: "
                    f"almost the same. So the AP makes a whole processor "
                    f"faster at memory-hungry work, and leaves each core "
                    f"where it was. These are ceilings worked out from the "
                    f"specifications, not measurements."
                ),
                standard=(
                    f"Trained at 6,400 MT/s on all 24 channels: the ceiling "
                    f"is {_PEAK} GB/s a socket, 1.5 times the R770's "
                    f"{_R770}, and {_PC:.2f} GB/s a core against the R770's "
                    f"{R770_GBPS_PER_CORE:.2f}. A memory-bound job gets 1.5 "
                    f"times a socket and about the same a core. Arithmetic "
                    f"ceilings, not measurements."
                ),
                expert=f"Ceiling {_PEAK} vs {_R770} GB/s/socket; {_PC:.2f} vs {R770_GBPS_PER_CORE:.2f} GB/s/core.",
            ),
            camera=memory_field,
            region_ids=["cpu-1", "cpu-2", *slots],
            layer_reveal=_MEMORY,
            trace_cursor=CURSOR_TRAIN,
            duration_ms=34_000,
        ),
        TourStep(
            id="where-cores-stop-helping",
            title="Where cores stop helping",
            script=L(
                novice=(
                    f"Now a memory-hungry test runs on the first processor, "
                    f"with more cores each step. At first every core adds "
                    f"its share. Past about {_KNEE:g} cores the paths are "
                    f"full, and all 128 cores together get {_FLAT} "
                    f"gigabytes a second, no more than 48 did. Where "
                    f"exactly that point falls depends on two numbers we "
                    f"estimated; that it exists does not."
                ),
                standard=(
                    f"The triad-like kernel on socket 1, 8 to 128 cores: "
                    f"delivered bandwidth rises with cores, then flattens "
                    f"at an estimated {_FLAT} GB/s past about {_KNEE:g} "
                    f"cores. 128 cores get what 48 got. The knee's position "
                    f"rests on two labelled estimates; the knee does not."
                ),
                expert=f"Triad: linear to ~{_KNEE:g} cores, flat at {_FLAT} GB/s (est.) to 128.",
            ),
            camera=socket_field,
            region_ids=["cpu-1", *socket1],
            layer_reveal=_MEMORY,
            trace_cursor=CURSOR_ALL_CORES,
            duration_ms=28_000,
        ),
        TourStep(
            id="not-on-the-spec-sheet",
            title="Not on Dell's spec sheet: MRDIMM",
            script=L(
                novice=(
                    f"One what-if, drawn dashed. Intel says this processor "
                    f"also takes a faster kind of memory stick, MRDIMM, at "
                    f"8,800 MT/s. That would give each processor at most "
                    f"{_MR} gigabytes a second and each core {_MR_PC:.2f}, the "
                    f"only way here to feed each core more. Dell's R770AP "
                    f"page lists ordinary RDIMMs only, so you cannot order "
                    f"it this way."
                ),
                standard=(
                    f"Counterfactual: Intel lists MRDIMM 8,800 for the "
                    f"6980P, which would give {_MR} GB/s a socket and "
                    f"{_MR_PC:.2f} a core. Dell's R770AP page lists RDIMM only, "
                    f"so this ceiling is drawn dashed and is never an option."
                ),
                expert=f"MRDIMM 8800 (Intel, not Dell): {_MR} GB/s/socket, {_MR_PC:.2f}/core.",
            ),
            camera=whole_map(anatomy),
            region_ids=["cpu-1", *socket1],
            layer_reveal=_CHASSIS,
            trace_cursor=CURSOR_GHOST,
            duration_ms=24_000,
        ),
    ]

    return Tour(
        id="poweredge-r770ap-tour",
        title="Inside an R770AP: channels, not capacity",
        intro=L(
            novice=(
                "A guided walk through the server as its memory fills and a "
                "test program runs on more and more cores, narrated beat by "
                "beat. Watch, or pause and click anything to look closer."
            ),
            standard=(
                "A narrated walk through the R770AP from an empty board to "
                "128 cores on a saturated socket. Watch it play, or pause "
                "and explore; Resume tour brings the camera back."
            ),
            expert="Narrated fill, train, triad scaling, MRDIMM ghost. Pause to explore.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: ServerAnatomy) -> TourResponse:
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
