"""The narrated tour of the Dell PowerEdge XR5610: pure data.

Seven beats over the block map, pinned to the order trace. The signature
beat is ``faces-one-way-for-good``: the chassis is chosen, and with it the
build's line, 50 °C front accessed against 40 °C rear accessed. The beat
before it asks the reader to predict the rear figure. Each beat's
``trace_cursor`` is the step whose description makes the same claim. Pure
(AST-checked).

Layers: 0 the chassis (supplies, fans, bezel, drives, boot, network,
iDRAC); 1 the processor, memory and the two accelerator slots.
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
from .models import ServerAnatomy
from .rules import BUILDS, DEFAULT_BUILD, ceiling, orientation_cost

SIGNATURE_STEP_ID = "faces-one-way-for-good"

_CHASSIS = 0
_COMPUTE = 1

CURSOR_BUILD = 0
CURSOR_ORDER = 1
CURSOR_POWER = 3
CURSOR_LINE = 7
CURSOR_FILTER = 8

_INF = BUILDS[DEFAULT_BUILD].parts
_F = ceiling(_INF, "front").limit_c
_R = ceiling(_INF, "rear").limit_c
_COST = orientation_cost(_INF)


def layer_map(anatomy: ServerAnatomy) -> dict[str, int]:
    return {
        r.id: _COMPUTE if r.kind in {"cpu", "dimm", "gpu"} else _CHASSIS
        for r in anatomy.regions
    }


def build_tour(anatomy: ServerAnatomy) -> Tour:
    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    gpus = ["gpu-1", "gpu-2"]
    steps = [
        TourStep(
            id="an-edge-server",
            title="A server for places that are not data centres",
            script=L(
                novice=(
                    "This is the Dell PowerEdge XR5610: one rack unit tall and "
                    "short enough for a shallow street or factory cabinet. We "
                    "are looking down on a map of its parts, not a photograph. "
                    "It is about to be ordered, and the order form asks a "
                    "question most servers never do: which side should the "
                    "cables be on?"
                ),
                standard=(
                    "The XR5610 as a block map: a 1U short-depth single-socket "
                    "edge server. The order form asks which side carries the "
                    "cables, supplies and service access, front or rear."
                ),
                expert="XR5610 block map: 1U short-depth 1S edge; front or rear accessed.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_CHASSIS,
            trace_cursor=CURSOR_BUILD,
            duration_ms=22_000,
        ),
        TourStep(
            id="built-for-a-cabinet",
            title="Built for a cabinet",
            script=L(
                novice=(
                    "First the tough outer parts. Two power supplies that can "
                    "run on the -48 volt DC power telephone sites use. Six fans. "
                    "Up to four drives. And across the front, a cover with a "
                    "dust filter for dirty places."
                ),
                standard=(
                    "Supplies for AC, 240 V DC or -48 V DC; six cold-swap fans; "
                    "four 2.5-inch bays; a bezel with a dust filter. Dell rates "
                    "it from -5 to 55 °C."
                ),
                expert="AC/240 VDC/-48 VDC PSUs, 6 cold-swap fans, 4 bays, filtered bezel; -5 to 55 °C.",
            ),
            camera=whole_map(anatomy),
            region_ids=["psu-1", "psu-2", "fans", "drive-bays", "bezel-filter"],
            layer_reveal=_CHASSIS,
            trace_cursor=CURSOR_BUILD,
            duration_ms=22_000,
        ),
        TourStep(
            id="two-boxes-same-parts",
            title="Two boxes, the same parts",
            script=L(
                novice=(
                    "The build being ordered carries two NVIDIA L4 graphics "
                    "cards for AI work. Dell sells the server in two boxes: "
                    "cables at the front, or cables at the back. The parts "
                    "inside are the same. Dell's tables say how hot a room "
                    "each part may run in, box by box."
                ),
                standard=(
                    "The inference build: Gold 6421N, 4 x 64 GB, a -48 V DC "
                    "pair and two NVIDIA L4s. The parts are identical in both "
                    "chassis; Dell's matrix has a table for each."
                ),
                expert="Inference build; identical parts; one matrix per chassis.",
            ),
            camera=frame("cpu", *gpus, "dimms-1", "dimms-2"),
            region_ids=["cpu", *gpus],
            layer_reveal=_COMPUTE,
            trace_cursor=CURSOR_BUILD,
            duration_ms=24_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        f"In the front-access box Dell supports the L4 up to "
                        f"{_F:g} °C. Same card, same server, but cabled from the "
                        f"back. How hot a room does Dell allow it there?"
                    ),
                    standard=f"Front accessed, the L4 is supported to {_F:g} °C. Rear accessed?",
                    expert=f"L4 front {_F:g} °C. Rear?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice=f"The same {_F:g} °C, because the card and the server are the same",
                        standard=f"The same, {_F:g} °C",
                        expert=f"{_F:g} °C",
                    )),
                    TourChoice(correct=True, text=L(
                        novice=f"Lower, {_R:g} °C: the box it is in changes its limit",
                        standard=f"{_R:g} °C",
                        expert=f"{_R:g} °C rear",
                    )),
                    TourChoice(text=L(
                        novice="Higher, 55 °C, the server's top rating",
                        standard="55 °C, the Edge2 rating",
                        expert="55 °C",
                    )),
                ],
                explanation=L(
                    novice=(
                        f"Dell's tables give the L4 {_R:g} °C in the rear-access "
                        f"box, {_COST:g} degrees less than in the front-access "
                        f"box. The server's 55 °C rating belongs to a build and "
                        f"a box, not to the server alone."
                    ),
                    standard=(
                        f"{_R:g} °C rear accessed (Table 6) against {_F:g} °C "
                        f"front accessed (Table 3): a {_COST:g} °C orientation "
                        f"cost. Neither chassis supports the L4 at 55 °C."
                    ),
                    expert=f"Table 6: {_R:g}; Table 3: {_F:g}; cost {_COST:g} °C.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Which way it faces is decided on the order form",
            script=L(
                novice=(
                    f"The order says front-accessed. That choice is for good: "
                    f"Dell says the two boxes cannot be converted, and even the "
                    f"power supplies are keyed to their box. In this box the "
                    f"build may run in a room up to {_F:g} °C, held there by "
                    f"the L4. Cabled from the back it would have been "
                    f"{_R:g} °C. A decision about cables turned out to be a "
                    f"decision about heat."
                ),
                standard=(
                    f"Ordered front accessed: Dell's matrix gives the build "
                    f"{_F:g} °C, set by the NVIDIA L4; rear accessed would give "
                    f"{_R:g} °C, set by the same card. The chassis cannot be "
                    f"converted, so the {_COST:g} °C is fixed at order time."
                ),
                expert=f"Front: {_F:g} °C (L4); rear {_R:g} °C (L4). Not convertible: {_COST:g} °C fixed at order.",
            ),
            camera=frame(*gpus, pad=4.0),
            region_ids=gpus,
            layer_reveal=_COMPUTE,
            trace_cursor=CURSOR_ORDER,
            duration_ms=32_000,
        ),
        TourStep(
            id="fed-from-the-dc-plant",
            title="Fed from the -48 V DC plant",
            script=L(
                novice=(
                    "Racked and switched on from the site's -48 volt DC "
                    "supply. Both power supplies run. Above 50 °C Dell "
                    "requires both."
                ),
                standard=(
                    "Two 1,100 W -48 V DC supplies, redundant. Dell's matrix "
                    "requires a redundant pair above 50 °C."
                ),
                expert="2 x 1,100 W -48 VDC; pair required above 50 °C.",
            ),
            camera=frame("psu-1", "psu-2", pad=4.0),
            region_ids=["psu-1", "psu-2"],
            layer_reveal=_COMPUTE,
            trace_cursor=CURSOR_POWER,
            duration_ms=20_000,
        ),
        TourStep(
            id="warm-to-the-line",
            title="Warm to the line, and nothing over it",
            script=L(
                novice=(
                    f"The cabinet warms, step by step, to {_F:g} °C. The L4 "
                    f"is now at the limit Dell sets for it in this "
                    f"box, and no part is over its limit. In the back-access "
                    f"box, the same card would have been over its limit since "
                    f"45 °C."
                ),
                standard=(
                    f"Inlet {_F:g} °C: the L4 at its line, parts above their "
                    f"line 0. The same build rear accessed has had 1 part over "
                    f"its line since 45 °C."
                ),
                expert=f"{_F:g} °C: 0 over front; rear 1 over since 45 °C.",
            ),
            camera=frame(*gpus, "cpu", pad=3.0),
            region_ids=gpus,
            layer_reveal=_COMPUTE,
            trace_cursor=CURSOR_LINE,
            duration_ms=26_000,
        ),
        TourStep(
            id="the-filter",
            title="The bezel filter",
            script=L(
                novice=(
                    "Last, dust. The front cover's filter has to be changed. "
                    "On the front-access box a pressure sensor in the cover "
                    "says when."
                ),
                standard=(
                    "Dell asks for the bezel filter to be checked and changed "
                    "every three months; the front-accessed bezel's pressure "
                    "sensor reports when it needs replacing."
                ),
                expert="Filter: 3-month interval; front bezel pressure sensor.",
            ),
            camera=whole_map(anatomy),
            region_ids=["bezel-filter"],
            layer_reveal=_CHASSIS,
            trace_cursor=CURSOR_FILTER,
            duration_ms=20_000,
        ),
    ]

    return Tour(
        id="poweredge-xr5610-tour",
        title="Ordering an XR5610: which way it faces",
        intro=L(
            novice=(
                "A guided walk through one order for this edge server, from "
                "the parts to the cabinet at its limit, narrated beat by "
                "beat. Watch, or pause and click anything."
            ),
            standard=(
                "A narrated walk through one XR5610 order, front accessed, "
                "warmed to its line. Pause to explore; Resume tour brings the "
                "camera back."
            ),
            expert="Narrated order walk-through. Pause to explore.",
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
