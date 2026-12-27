"""The narrated tour of the Dell PowerEdge XE8545: pure data.

Eight beats over the side-view map, pinned to the warming-hall trace. The
signature beat, ``twice-the-memory-less-room``, points at the
``two-ceilings`` step: the 80 GB A100 doubles the GPU memory and Dell's
Table 33 supports it only to 28 °C, against ASHRAE A2's 35 °C for the 40 GB
module. Every number is read from ``simulate()`` here. Pure (AST-checked).

Layers: 0 the power supplies; 1 everything else.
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

from .engine import simulate
from .leveling import L
from .models import ServerAnatomy

SIGNATURE_STEP_ID = "twice-the-memory-less-room"
GPUS = ("gpu1", "gpu2", "gpu3", "gpu4")


def layer_map(anatomy: ServerAnatomy) -> dict[str, int]:
    return {r.id: (0 if r.kind == "power" else 1) for r in anatomy.regions}


def build_tour(anatomy: ServerAnatomy) -> Tour:
    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    t = simulate()
    orders, ceilings, cool, at28, past28, edge, high = t
    m40, m80 = orders.forty.gpu_memory_gb, orders.eighty.gpu_memory_gb
    w40, w80 = orders.forty.gpu_watts, orders.eighty.gpu_watts
    c40, c80 = f"{ceilings.forty.ceiling_c:g}", f"{ceilings.eighty.ceiling_c:g}"
    gap = f"{ceilings.forty.ceiling_c - ceilings.eighty.ceiling_c:g}"
    h40, h80 = f"{high.forty.ceiling_c:g}", f"{high.eighty.ceiling_c:g}"

    steps = [
        TourStep(
            id="four-gpus-one-board",
            title="Four GPUs, one board, no switch",
            script=L(
                novice=(
                    "This is the Dell PowerEdge XE8545, seen from the side, front on the left. "
                    "The top half holds the drives and the two processors; the bottom half "
                    "holds four NVIDIA A100 GPUs, each wired straight to the other three with "
                    "no switch chip between them. Everything is cooled by the room's air."
                ),
                standard=(
                    "The XE8545 in side view, front on the left: drives, fans, two EPYC 7003 "
                    "sockets above; twelve GPU fans, four A100 SXM4 modules on switchless NVLink "
                    "and four 2,400 W supplies below. Air-cooled throughout."
                ),
                expert="XE8545 side view: 2S EPYC above; 4x A100 SXM4, NVLink no switch, below; air.",
            ),
            camera=whole_map(anatomy), region_ids=[], layer_reveal=0, trace_cursor=0, duration_ms=22_000,
        ),
        TourStep(
            id="two-sizes-of-gpu",
            title="Two sizes of GPU",
            script=L(
                novice=(
                    f"Dell sold this server with two versions of the A100. The 40 GB version "
                    f"gives the server {m40} GB of GPU memory; the 80 GB version gives {m80} GB, "
                    f"enough for models twice the size. The 80 GB version is also rated 100 W "
                    f"hotter, so the four GPUs make {w80:,} W of heat instead of {w40:,}."
                ),
                standard=(
                    f"Table 1: 40 GB at 400 W or 80 GB at 500 W. Four modules make {m40} or "
                    f"{m80} GB of GPU memory and {w40:,} or {w80:,} W of GPU heat, all of it "
                    f"carried out by the room's air."
                ),
                expert=f"{m40} vs {m80} GB; {w40} vs {w80} W GPU heat.",
            ),
            camera=frame(*GPUS), region_ids=list(GPUS), layer_reveal=1, trace_cursor=0, duration_ms=24_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Dell supports the 40 GB version in rooms up to 35 °C. What is the "
                        "warmest room Dell supports the 80 GB version in?"
                    ),
                    standard="The 40 GB build is supported to 35 °C. The 80 GB build's ceiling?",
                    expert="80 GB build's ceiling?",
                ),
                choices=[
                    TourChoice(text=L(novice="35 °C, the same: it is the same server.", standard="35 °C.", expert="35.")),
                    TourChoice(correct=True, text=L(novice="28 °C, seven degrees cooler.", standard="28 °C.", expert="28.")),
                    TourChoice(text=L(novice="20 °C, a very cold room.", standard="20 °C.", expert="20.")),
                ],
                explanation=L(
                    novice=f"{c80} °C. Dell's table gives the 80 GB GPU its own, lower limit.",
                    standard=f"{c80} °C: \"Max ambient support limit = {c80} °C\" in Table 33.",
                    expert=f"{c80} °C.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Twice the memory, less room",
            script=L(
                novice=(
                    f"Dell's table supports the 40 GB GPU anywhere in the normal data-center "
                    f"range, up to {c40} °C. The 80 GB GPU it supports only up to {c80} °C. "
                    f"Twice the memory costs {gap} degrees of room, because the extra heat has "
                    f"to leave in the same air."
                ),
                standard=(
                    f"Table 33: the 40 GB module is Supported at ASHRAE A2, so the room may "
                    f"reach {c40} °C. The 80 GB module is Not supported at A2 and limited to "
                    f"{c80} °C. Twice the GPU memory, {gap} °C less room."
                ),
                expert=f"T33: 40 GB -> A2 {c40} °C; 80 GB -> {c80} °C. 2x memory, -{gap} K.",
            ),
            camera=frame(*GPUS, "gpu-fans"), region_ids=list(GPUS),
            layer_reveal=1, trace_cursor=1, duration_ms=28_000,
        ),
        TourStep(
            id="the-room-is-the-coolant",
            title="The room is the coolant",
            script=L(
                novice=(
                    f"Twelve fans pull the room's air straight across the GPUs. There is no "
                    f"liquid, so the room's temperature is what the GPUs are cooled with. At "
                    f"{cool.inlet_c:g} °C both servers are fine."
                ),
                standard=(
                    f"Twelve GPU fans, air only: the inlet is the coolant. At {cool.inlet_c:g} °C "
                    f"both builds are in support, with {cool.forty.margin_c:g} and "
                    f"{cool.eighty.margin_c:g} °C of margin."
                ),
                expert=f"{cool.inlet_c:g} °C: margins {cool.forty.margin_c:g} / {cool.eighty.margin_c:g} °C.",
            ),
            camera=frame("gpu-fans", "gpu1", "gpu3"), region_ids=["gpu-fans"],
            layer_reveal=1, trace_cursor=2, duration_ms=22_000,
        ),
        TourStep(
            id="idrac-moves-the-warning",
            title="iDRAC moves its warning",
            script=L(
                novice=(
                    f"At {at28.inlet_c:g} °C the 80 GB server reaches its limit. Its "
                    f"management chip, iDRAC, logs a warning, because with these GPUs Dell has "
                    f"it warn from {at28.eighty.warning_c} °C instead of {at28.forty.warning_c}. "
                    f"Dell also says the GPUs may cut their power to protect themselves, and "
                    f"run slower."
                ),
                standard=(
                    f"{at28.inlet_c:g} °C: the 80 GB build is at its ceiling; iDRAC's threshold is "
                    f"{at28.eighty.warning_c} °C with the 80 GB GPUs (normally "
                    f"{at28.forty.warning_c}), so it logs a warning, and \"the GPUs may lower power "
                    f"consumption\". The 40 GB build logs nothing."
                ),
                expert=f"{at28.inlet_c:g} °C: 80 GB at ceiling, iDRAC warn {at28.eighty.warning_c}; GPUs may lower power.",
            ),
            camera=frame(*GPUS), region_ids=list(GPUS), layer_reveal=1, trace_cursor=3, duration_ms=26_000,
        ),
        TourStep(
            id="out-of-support",
            title="Out of support",
            script=L(
                novice=(
                    f"At {past28.inlet_c:g} °C the 80 GB server is outside what Dell supports. "
                    f"The 40 GB server in the same room still has {past28.forty.margin_c:g} "
                    f"degrees to spare."
                ),
                standard=(
                    f"{past28.inlet_c:g} °C: the 80 GB build is {-past28.eighty.margin_c:g} °C past "
                    f"its ceiling; the 40 GB build has {past28.forty.margin_c:g} °C left."
                ),
                expert=f"{past28.inlet_c:g} °C: 80 GB out; 40 GB +{past28.forty.margin_c:g}.",
            ),
            camera=frame(*GPUS), region_ids=list(GPUS), layer_reveal=1, trace_cursor=4, duration_ms=20_000,
        ),
        TourStep(
            id="the-forty-reaches-a2",
            title="The 40 GB build reaches A2",
            script=L(
                novice=(
                    f"At {edge.inlet_c:g} °C even the 40 GB server is at the top of the normal "
                    f"range. Its iDRAC still does not warn until {edge.forty.warning_c} °C."
                ),
                standard=(
                    f"{edge.inlet_c:g} °C is ASHRAE A2's maximum: the 40 GB build is at its "
                    f"ceiling, with iDRAC silent until {edge.forty.warning_c} °C."
                ),
                expert=f"{edge.inlet_c:g} °C: 40 GB at A2 max; warn at {edge.forty.warning_c}.",
            ),
            camera=frame(*GPUS, "gpu-fans"), region_ids=list(GPUS), layer_reveal=1, trace_cursor=5, duration_ms=18_000,
        ),
        TourStep(
            id="thin-air",
            title="Thin air takes more",
            script=L(
                novice=(
                    f"Move the same hall {high.altitude_m:,} m up. Thin air carries less heat, "
                    f"and Dell takes a degree off for every 300 m above 900 m: the 40 GB limit "
                    f"falls to {h40} °C. Dell prints that only for the normal range; the twin "
                    f"applies it to the 80 GB limit too, which falls to {h80} °C. Try your own "
                    f"room on the first page."
                ),
                standard=(
                    f"At {high.altitude_m:,} m: A2 falls to {h40} °C (Table 28). The same slope on "
                    f"the 80 GB cell, the twin's assumption, gives {h80} °C. Try your own room on "
                    f"the first page."
                ),
                expert=f"{high.altitude_m} m: {h40} / {h80} °C (80 GB slope assumed).",
            ),
            camera=whole_map(anatomy), region_ids=[], layer_reveal=0, trace_cursor=6, duration_ms=24_000,
        ),
    ]
    return Tour(
        id="poweredge-xe8545-tour",
        title="Inside an XE8545: the GPU sets the room",
        intro=L(
            novice=(
                "A guided walk through one GPU server sold two ways, and the room each one is "
                "allowed to live in, narrated beat by beat. Watch it play, or pause and click "
                "anything to look closer; the tour waits for you."
            ),
            standard="A narrated walk through the XE8545's two GPU modules and the room each allows.",
            expert="Narrated walk: 40 vs 80 GB A100 and the room.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: ServerAnatomy) -> TourResponse:
    return TourResponse(tour=build_tour(anatomy), layers=layer_map(anatomy),
                        map_width=anatomy.width, map_height=anatomy.height)


from .anatomy import ANATOMY  # noqa: E402

TOUR_RESPONSE = build_response(ANATOMY)
