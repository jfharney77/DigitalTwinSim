"""The narrated tour of the Dell PowerEdge R760xs: pure data.

Seven beats over the block map, pinned to the six-build trace. The
signature beat, ``the-cage-sets-the-room``, points at the ``cage-swapped``
verdict: the same 250 W processor allows 35 °C behind small drives and 30
behind twelve large disks. Every number is read from ``simulate()`` here.
Pure (AST-checked).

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

from .engine import simulate
from .leveling import L
from .models import ServerAnatomy

SIGNATURE_STEP_ID = "the-cage-sets-the-room"


def layer_map(anatomy: ServerAnatomy) -> dict[str, int]:
    return {r.id: (0 if r.kind == "power" else 1) for r in anatomy.regions}


def build_tour(anatomy: ServerAnatomy) -> Tour:
    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    t = simulate()
    big, swapped, gpu, nothing, boss, refused = t[0], t[2], t[4], t[6], t[8], t[10]
    b1 = big.verdict.limit_c
    b2 = swapped.verdict.limit_c

    steps = [
        TourStep(
            id="one-table-many-numbers",
            title="One table, many numbers",
            script=L(
                novice=(
                    "This is the Dell PowerEdge R760xs, seen from above, front on the left. "
                    "Dell publishes a table that gives every part, in every drive layout, the "
                    "highest room temperature it can work in. A build may only go in a room as warm as its "
                    "weakest part allows. Let us find the weakest part of six builds."
                ),
                standard=(
                    "The R760xs as a plan view, front on the left. Its manual's Table 3 gives "
                    "each component's ambient limit per drive configuration; the most limiting "
                    "component sets the build's. Six builds follow."
                ),
                expert="R760xs plan view; Table 3 minimum per build, six builds.",
            ),
            camera=whole_map(anatomy), region_ids=[], layer_reveal=0, trace_cursor=0, duration_ms=22_000,
        ),
        TourStep(
            id="two-parts-tie",
            title="Two parts tie at the bottom",
            script=L(
                novice=(
                    f"A build for lots of storage: twelve big disks, rear drives, a boot card, "
                    f"250 W processors and 96 GB memory. The processors and the memory both "
                    f"stop at {b1} °C, so the room must stay at {b1}. Because two parts tie, "
                    f"changing just one of them gains nothing. A different drive cage moves "
                    f"both numbers at once, and changes which drives the server can hold."
                ),
                standard=(
                    f"12 x 3.5-inch + rear, 250 W, 96 GB, BOSS: the processor and the 96 GB "
                    f"DIMM both allow {b1} °C. A tie, so dropping the BOSS or the DIMM size "
                    f"alone leaves {b1}. The cage moves both cells, so the twin's best "
                    f"single change is a cage swap, and it costs the 3.5-inch drives."
                ),
                expert=f"12x35r: CPU {b1}, 96 GB {b1}, BOSS 35 -> {b1} °C; tie.",
            ),
            camera=frame("drives", "cpu1", "cpu2", "dimms1", "dimms2", "rear-drives"),
            region_ids=["cpu1", "cpu2", "dimms1", "dimms2"],
            layer_reveal=1, trace_cursor=0, duration_ms=28_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Keep the same 250 W processors, but switch to the cage for sixteen "
                        "small drives, with 64 GB memory and no boot card. What room "
                        "temperature does it allow now?"
                    ),
                    standard="Same 250 W processor, 16 x 2.5-inch cage, 64 GB, no BOSS. Room limit?",
                    expert="6548Y+ in 16x25, 64 GB, no BOSS: limit?",
                ),
                choices=[
                    TourChoice(text=L(novice="Still 30 °C: it is the same processor.", standard="30 °C, the processor's.", expert="30.")),
                    TourChoice(correct=True, text=L(novice="35 °C: the small-drive cage lets more air through.", standard="35 °C.", expert="35.")),
                    TourChoice(text=L(novice="40 °C, like the memory.", standard="40 °C.", expert="40.")),
                ],
                explanation=L(
                    novice=f"{b2} °C. The same processor gets its own higher number in that cage.",
                    standard=f"{b2} °C: the processor's cell in the 16 x 2.5-inch column.",
                    expert=f"{b2} °C.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The cage sets the room",
            script=L(
                novice=(
                    f"Same processor, new cage: the limit rises from {b1} to {b2} °C. Twelve "
                    f"big disks at the front block the air the processors breathe, and Dell's "
                    f"table charges the processors for it. The drive cage, not the processor, "
                    f"moved the number."
                ),
                standard=(
                    f"In the 16 x 2.5-inch column the 250 W processor allows {b2} °C, against "
                    f"{b1} behind 12 x 3.5-inch drives. Same part, different cage: the cage "
                    f"moved the room limit by {b2 - b1} °C."
                ),
                expert=f"6548Y+: {b1} (12x35) vs {b2} (16x25) °C; cage = {b2 - b1} K.",
            ),
            camera=frame("drives", "cpu1", "cpu2"),
            region_ids=["cpu1", "cpu2"],
            layer_reveal=1, trace_cursor=2, duration_ms=28_000,
        ),
        TourStep(
            id="a-small-card",
            title="A small card sets it",
            script=L(
                novice=(
                    f"Now one small NVIDIA A2 graphics card in a build whose processors would "
                    f"allow 40 °C. The card is only allowed up to {gpu.verdict.limit_c} °C here, "
                    f"so it sets the room."
                ),
                standard=(
                    f"185 W in 8 x 3.5-inch allows 40 °C; the A2 GPU allows "
                    f"{gpu.verdict.limit_c}. The 75 W card takes 10 °C off the build."
                ),
                expert=f"8x35 + A2: {gpu.verdict.limit_c} °C (GPU).",
            ),
            camera=frame("gpu-slots", "cpu1", "cpu2"),
            region_ids=["gpu-slots"],
            layer_reveal=1, trace_cursor=4, duration_ms=24_000,
        ),
        TourStep(
            id="the-boot-card",
            title="Nothing, then the boot card",
            script=L(
                novice=(
                    f"A simple build with no drive cage reaches {nothing.verdict.limit_c} °C: "
                    f"every part ties, nothing in particular limits it. Add the small boot card "
                    f"and it falls to {boss.verdict.limit_c} °C."
                ),
                standard=(
                    f"No backplane, 150 W, 32 GB: {nothing.verdict.limit_c} °C, class "
                    f"{nothing.verdict.ashrae_class}. With BOSS: {boss.verdict.limit_c} °C."
                ),
                expert=f"nobp {nothing.verdict.limit_c} -> {boss.verdict.limit_c} °C with BOSS.",
            ),
            camera=frame("boss", "cpu1", "dimms1"),
            region_ids=["boss"],
            layer_reveal=1, trace_cursor=8, duration_ms=24_000,
        ),
        TourStep(
            id="no-room-cool-enough",
            title="No room is cool enough",
            script=L(
                novice=(
                    "Put the A2 card into the twelve-disk chassis and Dell's table gives no "
                    "temperature at all. It says Not supported, whatever the room."
                ),
                standard=f"An A2 in 12 x 3.5-inch: \"Not supported\" ({refused.verdict.refused_by}). Refused at any room.",
                expert="A2 @ 12x35: NS.",
            ),
            camera=frame("drives", "gpu-slots"),
            region_ids=["gpu-slots"],
            layer_reveal=1, trace_cursor=10, duration_ms=20_000,
        ),
        TourStep(
            id="the-lowest-number",
            title="The lowest number wins",
            script=L(
                novice=(
                    "Every build gets the lowest number among its parts, and the lowest is "
                    "often not the processor's. Try your own build on the first page."
                ),
                standard="The lowest cell wins, and it is often not the processor's. Build your own on the first page.",
                expert="Min over cells. Try a build.",
            ),
            camera=whole_map(anatomy), region_ids=[], layer_reveal=0, trace_cursor=11, duration_ms=18_000,
        ),
    ]
    return Tour(
        id="poweredge-r760xs-tour",
        title="Inside an R760xs: what sets the room",
        intro=L(
            novice=(
                "A guided walk through six builds of one server and the part that limits "
                "each, narrated beat by beat. Watch it play, or pause and click anything to "
                "look closer; the tour waits for you."
            ),
            standard="A narrated walk through six builds and the part that sets each one's room limit.",
            expert="Narrated six-build walk-through.",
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
