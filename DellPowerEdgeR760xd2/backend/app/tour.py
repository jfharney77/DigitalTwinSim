"""The narrated tour of the Dell PowerEdge R760xd2: pure data.

Eight beats over the block map, following the default build (two 125 W
processors, configuration 1 with four rear 3.5-inch disks, a 35 °C room)
the way the air goes: Dell's tables, the front row, the middle row, the
processors, the rear disks, the fans settling, and the exhaust. The
signature beat is ``a-disk-sets-the-fans``: its ``trace_cursor`` is the
``fans-settle`` step, whose label makes the same claim. Every number is read
from ``simulate()`` here, so the narration cannot drift from the trace.
Pure (AST-checked like the engine).

Layers ride with the tour:

    0  the chassis: fans, riser, boot module, power supplies
    1  the parts with a limit the fans protect: the drives and the processors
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

from .engine import CPU_TARGET_C, DEFAULT, HDD_LIMIT_C, judge, simulate
from .leveling import L
from .models import ServerAnatomy
from .rules import MAX_TDP_W

SIGNATURE_STEP_ID = "a-disk-sets-the-fans"

_CHASSIS = 0
_LIMITED = 1


def layer_map(anatomy: ServerAnatomy) -> dict[str, int]:
    return {r.id: (_LIMITED if r.kind in {"storage", "cpu", "dimm"} else _CHASSIS)
            for r in anatomy.regions}


def build_tour(anatomy: ServerAnatomy) -> Tour:
    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    s = judge(DEFAULT)
    trace = simulate()
    front, mid, cpu, rear, settle, out = (trace[i] for i in range(2, 8))
    tdp = s.tdp_watts
    duty = f"{settle.fan_duty_pct:.0f} %"

    steps = [
        TourStep(
            id="a-box-of-disks",
            title="A box built around its disks",
            script=L(
                novice=(
                    "This is the Dell PowerEdge R760xd2, seen from above as a map of its "
                    "parts. The front is on the left and the back is on the right, so air "
                    "moves left to right. Most of the box is hard disks: a row of twelve at "
                    "the front, another twelve right behind them, and four more at the back. "
                    "The two processors sit in between. The question is what that does to "
                    "the cooling."
                ),
                standard=(
                    "The R760xd2 as a plan view, front on the left. Twelve 3.5-inch disks at "
                    "the front, twelve in the middle row, the fan assembly, two Xeon "
                    "processors, and a rear module of four more disks: 28 disks around two "
                    f"{tdp} W processors. The air meets them in that order."
                ),
                expert=f"R760xd2 plan view, front left: 12 + 12 HDD, fans, 2 x {tdp} W, 4 rear HDD.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_CHASSIS,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="dells-tables-first",
            title="Dell's tables answer first",
            script=L(
                novice=(
                    f"Before anything runs, Dell's manual is checked. In this server Dell "
                    f"never allows processors above {MAX_TDP_W} watts, allows only 150 watts "
                    f"in this layout, bars {MAX_TDP_W} watts in a 45 °C room, and bars the "
                    f"drives at the back in any room above 35 °C. This build is allowed at "
                    f"{s.room_c} °C."
                ),
                standard=(
                    f"Table 3 caps processors at {MAX_TDP_W} W and configuration 1 at 150 W; "
                    f"the A4 list bars {MAX_TDP_W} W; the rear module is barred in A3 and A4. "
                    f"{s.reason}"
                ),
                expert=f"Rules: {MAX_TDP_W} W cap, cfg 1 at 150 W, A4 bars 185 W, rear barred A3/A4. {s.reason}",
            ),
            camera=frame("cpu1", "cpu2", "drives-rear", "boss"),
            region_ids=["cpu1", "cpu2", "drives-rear"],
            layer_reveal=_LIMITED,
            trace_cursor=1,
            duration_ms=26_000,
        ),
        TourStep(
            id="the-front-row",
            title="The front row gets the room's air",
            script=L(
                novice=(
                    f"Room air at {s.room_c} °C comes in through the front row of twelve "
                    f"disks. Each busy disk uses about 10 watts, and the air leaves the row "
                    f"at {front.front_air_c} °C. These disks get the coolest air in the box."
                ),
                standard=(
                    f"At the settled {duty} duty the front row lifts the air to "
                    f"{front.front_air_c} °C; a front disk sits at {front.front_disk_c} °C "
                    f"against the drive maker's {HDD_LIMIT_C:g} °C."
                ),
                expert=f"Front row: air {front.front_air_c} °C, disk {front.front_disk_c} °C.",
            ),
            camera=frame("drives-front"),
            region_ids=["drives-front"],
            layer_reveal=_LIMITED,
            trace_cursor=2,
            duration_ms=22_000,
        ),
        TourStep(
            id="the-middle-row",
            title="The middle row breathes it second",
            script=L(
                novice=(
                    f"The middle row never sees room air. It breathes what the front row "
                    f"warmed, and warms it again, to {mid.middle_air_c} °C. The same disk "
                    f"runs hotter here: about {mid.middle_disk_c} °C."
                ),
                standard=(
                    f"The middle row's inlet is the front row's outlet: air to "
                    f"{mid.middle_air_c} °C, middle disks up to {mid.middle_disk_c} °C. The "
                    f"two rows are also a wall the fans must pull through."
                ),
                expert=f"Middle row: air {mid.middle_air_c} °C, disk {mid.middle_disk_c} °C.",
            ),
            camera=frame("drives-front", "drives-mid"),
            region_ids=["drives-mid"],
            layer_reveal=_LIMITED,
            trace_cursor=3,
            duration_ms=22_000,
        ),
        TourStep(
            id="processors-in-the-wake",
            title="The processors sit in the disks' wake",
            script=L(
                novice=(
                    f"Behind the fans are the two processors. The air that reaches them "
                    f"has crossed all 24 disks, and they sit in its warm wake at about "
                    f"{cpu.cpu_inlet_c} °C. Each one's heat sink runs at {cpu.cpu_case_c} °C, "
                    f"under the twin's {CPU_TARGET_C:g} °C limit for it."
                ),
                standard=(
                    f"The processors meet the drive rows' wake, {cpu.cpu_inlet_c} °C, not "
                    f"mixed air; their case is {cpu.cpu_case_c} °C against the twin's "
                    f"calibrated {CPU_TARGET_C:g} °C, {cpu.cpu_margin_k} K in hand."
                ),
                expert=f"CPU inlet {cpu.cpu_inlet_c} °C, case {cpu.cpu_case_c} °C, margin {cpu.cpu_margin_k} K.",
            ),
            camera=frame("fans", "cpu1", "cpu2", "dimms1", "dimms2"),
            region_ids=["cpu1", "cpu2"],
            layer_reveal=_LIMITED,
            trace_cursor=4,
            duration_ms=24_000,
        ),
        TourStep(
            id="rear-disks-in-the-exhaust",
            title="The rear disks breathe the exhaust",
            script=L(
                novice=(
                    f"Last, the four disks at the back. By now the air has carried the heat "
                    f"of 24 disks and two processors and is {rear.rear_air_c} °C. The rear "
                    f"disks sit in it, at about {rear.rear_disk_c} °C."
                ),
                standard=(
                    f"The rear module sits in the processors' exhaust, {rear.rear_air_c} °C; "
                    f"its disks reach {rear.rear_disk_c} °C against {HDD_LIMIT_C:g} °C."
                ),
                expert=f"Rear air {rear.rear_air_c} °C, rear disk {rear.rear_disk_c} °C.",
            ),
            camera=frame("cpu1", "drives-rear", "riser"),
            region_ids=["drives-rear"],
            layer_reveal=_LIMITED,
            trace_cursor=5,
            duration_ms=22_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The fans will now speed up until every part is cool enough, and no "
                        "faster. Which part do you think they end up working for?"
                    ),
                    standard="The controller runs the fans only as fast as the neediest part requires. Which part is it here?",
                    expert="Which part sets the fan duty?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice="A processor: it makes the most heat in the box.",
                        standard="A processor, the biggest single heat source.",
                        expert="CPU.",
                    )),
                    TourChoice(text=L(
                        novice="A disk in the middle row, which breathes the front row's air.",
                        standard="A middle-row disk.",
                        expert="Middle-row HDD.",
                    )),
                    TourChoice(correct=True, text=L(
                        novice="A disk at the back, sitting in the processors' warm exhaust.",
                        standard="A rear disk, in the processors' exhaust.",
                        expert="Rear HDD.",
                    )),
                ],
                explanation=L(
                    novice=(
                        f"A rear disk. The processors still have {settle.cpu_margin_k} degrees "
                        f"to spare when the rear disk reaches its limit, so it is the disk "
                        f"that decides the fan speed."
                    ),
                    standard=(
                        f"A rear disk: it reaches {HDD_LIMIT_C:g} °C while the processors "
                        f"still have {settle.cpu_margin_k} K in hand."
                    ),
                    expert=f"Rear HDD binds; CPU margin {settle.cpu_margin_k} K.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="A disk sets the fans",
            script=L(
                novice=(
                    f"The fans settle at {duty}. The part that needs that speed is not a "
                    f"processor. It is a disk at the back. In most servers the chips decide "
                    f"how hard the fans work. In this one, built around its disks, a disk "
                    f"does."
                ),
                standard=(
                    f"The controller settles at {duty}, and the part that sets it is a rear "
                    f"disk, not a processor ({settle.cpu_margin_k} K in hand). In a box "
                    f"built around its drives, a disk is what the fans work for."
                ),
                expert=f"Fans {duty}, set by a rear HDD; CPU margin {settle.cpu_margin_k} K.",
            ),
            camera=frame("fans", "cpu1", "cpu2", "drives-rear"),
            region_ids=["drives-rear", "fans"],
            layer_reveal=_LIMITED,
            trace_cursor=6,
            duration_ms=28_000,
        ),
        TourStep(
            id="heat-in-heat-out",
            title="Heat in, heat out",
            script=L(
                novice=(
                    f"Every watt the server uses, {out.system_watts:g} in all, leaves in the "
                    f"air out of the back at {out.exhaust_c} °C. Try a hotter room or bigger "
                    f"processors on the first page and watch Dell's tables, or a different "
                    f"part, take over."
                ),
                standard=(
                    f"Exhaust {out.exhaust_c} °C: the room plus {out.system_watts:g} W over "
                    f"{out.m_cp_w_per_k} W/K. Change the build or the room on the trace page "
                    f"and see whether Dell's tables or a different part takes over."
                ),
                expert=f"Exhaust {out.exhaust_c} °C = inlet + {out.system_watts:g} W / {out.m_cp_w_per_k} W/K.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_CHASSIS,
            trace_cursor=7,
            duration_ms=22_000,
        ),
    ]

    return Tour(
        id="poweredge-r760xd2-tour",
        title="Inside an R760xd2, following the air past 28 disks",
        intro=L(
            novice=(
                "A guided walk through one storage server, following the air from the "
                "front to the back, narrated beat by beat. Watch it play, or pause and "
                "click anything to look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk along the R760xd2's air path, from Dell's tables to the "
                "exhaust. Watch it play, or pause and explore; Resume tour brings the camera back."
            ),
            expert="Narrated air-path walk-through. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=src.label, url=src.url) for src in anatomy.sources],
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
