"""The narrated tour of the Dell Pro Max Micro — pure data.

Six beats over the side elevation: the box and its brick, the shared air,
the burst where both chips ask at once (the signature beat), the sustained
render, and the total. Nothing here knows about time, IO or the web
(AST-checked in ``tests/test_tour.py``).

The signature beat is ``two-chips-one-brick``. Its ``trace_cursor`` is the
default trace's ``burst`` step: both chips at full demand, the 280 W ledger
under its rating, and the processor capped by the shared air. The script
also quotes the 180 W what-if, which ``tests/test_tour.py`` recomputes.

Layers:

    0  outside and the chassis edge: wall, adapter, devices, ports, intake, exhaust, DC in
    1  memory, storage and the board
    2  the two chips
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourPhoto,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import DeskAnatomy

SIGNATURE_STEP_ID = "two-chips-one-brick"

_EDGE, _BOARD, _CHIPS = 0, 1, 2

PHOTO_REGIONS: dict[str, tuple[str, ...]] = {}


def layer_map(anatomy: DeskAnatomy) -> dict[str, int]:
    layers: dict[str, int] = {}
    for r in anatomy.regions:
        if r.kind in {"cpu", "gpu"}:
            layers[r.id] = _CHIPS
        elif r.kind in {"memory", "storage", "regulator"}:
            layers[r.id] = _BOARD
        else:
            layers[r.id] = _EDGE
    return layers


def _photos() -> list[TourPhoto]:
    return []


def build_tour(anatomy: DeskAnatomy) -> Tour:
    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="micro-from-the-side",
            title="A workstation in under three litres",
            script=L(
                novice=(
                    "This is the Dell Pro Max Micro, seen from the side. On the right is the box "
                    "itself, small enough to hide behind a monitor, holding a desktop processor "
                    "and a workstation graphics card. On the left is everything outside it: the "
                    "wall, the power brick, and any devices charging from its ports."
                ),
                standard=(
                    "The Dell Pro Max Micro (FCM2250), side elevation: 206 x 79.3 x 178 mm, "
                    "2.91 litres, with a desktop Core Ultra 200S and up to a 70 W RTX PRO card "
                    "inside. Outside the chassis: the wall, the adapter, and what the ports feed."
                ),
                expert="FCM2250, 2.91 L: CPU + 70 W GPU inside, adapter outside.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_EDGE,
            trace_cursor=0,
            duration_ms=22_000,
        ),
        TourStep(
            id="the-brick-is-outside",
            title="The brick is outside the box",
            script=L(
                novice=(
                    "There is no power supply inside the case. All the electricity comes from "
                    "this brick on the desk: 280 watts as standard, or a 180-watt option. "
                    "Whatever the processor, the card, the memory, the drives, the board and "
                    "the ports draw, it all has to fit inside that one number."
                ),
                standard=(
                    "No AC-to-DC supply sits in the chassis; the counter for internal supplies "
                    "is counted from the drawing and reads 0. The adapter, 280 W by default or "
                    "180 W as an option, is the budget for six loads: processor, card, memory, "
                    "storage, platform and ports."
                ),
                expert="No internal PSU (counted). Adapter 280/180 W bounds six loads.",
            ),
            camera=frame("mains", "adapter", "devices", "dc-in"),
            region_ids=["mains", "adapter", "dc-in"],
            layer_reveal=_EDGE,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="one-breath-of-air",
            title="One breath of air for both chips",
            script=L(
                novice=(
                    "The designer starts spinning a 3D model. Both chips wake up, and both blow "
                    "their heat into the same small box: one way in at the front, one way out at "
                    "the back. Some of the card's warm air reaches the processor's cooler before "
                    "it leaves. Dell does not describe the cooling; this drawing is the twin's."
                ),
                standard=(
                    "Viewport work wakes both chips: card 45 W, processor 25 W. They share one "
                    "intake and one exhaust, and the twin lets an estimated 20% of the card's "
                    "exhaust rise reach the processor cooler's inlet. The cooling layout is the "
                    "twin's model; Dell's page does not describe it."
                ),
                expert="Viewport: shared intake/exhaust, k_mix 0.2 (est.).",
            ),
            camera=frame("intake", "cpu", "gpu", "exhaust"),
            region_ids=["intake", "cpu", "gpu", "exhaust"],
            layer_reveal=_CHIPS,
            trace_cursor=1,
            duration_ms=24_000,
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Two chips, one brick",
            script=L(
                novice=(
                    "The render starts. The processor sprints and the card runs at its full 70 "
                    "watts, both at once. On the standard brick there is still room: the "
                    "machine asks 215.5 watts of 280. What stops the processor's sprint is "
                    "heat, not power, because the card's warm air reaches its cooler. On the "
                    "small 180-watt brick it is different. The same moment asks 35.5 watts "
                    "too many, and a rule has to choose: under processor-first the processor "
                    "gives back 35.5 watts, because a 70-watt card has no sprint to give. In time "
                    "that is small: an estimated 4 to 15 extra seconds in ten minutes for a job "
                    "waiting on the processor."
                ),
                standard=(
                    "The render starts: processor at its PL2 window, card at 70 W. On 280 W the "
                    "ledger reads 215.5 W, over budget 0, and the binding limit is the shared "
                    "air: the processor holds 111.5 W of its 121 W. On the 180 W what-if the "
                    "same moment asks 35.5 W beyond the rating. Under cpu-first the processor "
                    "gives back 35.5 W; under gpu-first the card does. The sharing rule is the "
                    "twin's assumption, not Dell's published behaviour. In render time the cpu-first "
                    "cut is an estimated 4 to 15 s of processor work in 600 s."
                ),
                expert=(
                    "Burst: 280 W ledger 215.5 W, CPU heat-capped 111.5 W. 180 W: over 35.5 W; "
                    "cpu-first CPU gives 35.5 W, gpu-first the card. Cost est. 4–15 s in 600."
                ),
            ),
            camera=frame("adapter", "cpu", "gpu", "dc-in"),
            region_ids=["adapter", "cpu", "gpu", "dc-in"],
            layer_reveal=_CHIPS,
            trace_cursor=2,
            duration_ms=34_000,
        ),
        TourStep(
            id="sustained-render",
            title="The rest of the render",
            script=L(
                novice=(
                    "After the sprint the processor settles to its steady 65 watts and the card "
                    "keeps its 70. The machine draws 169 watts, inside either brick, so for the "
                    "rest of the render nothing gives, unless the ports are also charging "
                    "devices. Then the small brick runs short again, and the card gives back."
                ),
                standard=(
                    "For the remaining 572 s the processor sits at PL1 (65 W) and the card at "
                    "70 W: 169 W, inside either adapter. Load the front ports with 27 W of "
                    "charging on 180 W and the ledger is 11 W over even here; with the "
                    "processor already at PL1, cpu-first takes it from the card."
                ),
                expert="Sustained 169 W. Ports-loaded on 180 W: GPU gives 11 W.",
            ),
            camera=frame("cpu", "gpu", "usb-front", "regulator"),
            region_ids=["cpu", "gpu", "memory", "storage-a", "storage-b"],
            layer_reveal=_CHIPS,
            trace_cursor=3,
            duration_ms=26_000,
        ),
        TourStep(
            id="the-ledger-closed",
            title="The ledger closed on every step",
            script=L(
                novice=(
                    "The render is done. On every step, what each chip got plus what heat took "
                    "plus what the rule took back adds up to what it asked for, and the brick "
                    "never delivered more than its rating. Which chip gives way is a choice "
                    "Dell has not published; the twin shows each one."
                ),
                standard=(
                    "Done. On every step and in every scenario, delivered plus cut by heat plus "
                    "given back equals demand for each chip, and the six delivered loads never "
                    "pass the adapter's rating. How Dell's firmware shares power here is not "
                    "published; the twin shows three rules."
                ),
                expert="Ledger closes per load per step; sharing rule unpublished.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_EDGE,
            trace_cursor=4,
            duration_ms=22_000,
        ),
    ]

    return Tour(
        id="pro-max-micro-tour",
        title="Two chips, one brick, one breath of air",
        intro=L(
            novice=(
                "A guided walk through one render on a tiny workstation, narrated beat by beat. "
                "Watch, or pause and click anything to look closer; the tour waits for you."
            ),
            standard="A narrated walk through one render. Pause to explore; Resume tour brings the camera back.",
            expert="Narrated render. Pause to explore.",
        ),
        steps=steps,
        photos=_photos(),
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: DeskAnatomy) -> TourResponse:
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


from .anatomy import ANATOMY  # noqa: E402

TOUR_RESPONSE = build_response(ANATOMY)
