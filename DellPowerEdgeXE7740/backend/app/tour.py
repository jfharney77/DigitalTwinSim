"""The narrated tour of the PowerEdge XE7740, as pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: nine beats that
open the chassis from its outside to the GPU cage, pin the budget walk at the
moments that carry the story, and narrate each one. The frontend player owns
the clock; nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``same-box-a-quarter-of-the-watts``: eight double-wide
cards come out, sixteen single-wide cards go in, and the accelerator budget
falls from 4,800 W to 1,200 W in a chassis whose fans and supplies have not
changed. The beat before it asks the reader to predict that. Every number a
script speaks is read from the trace step the beat pins.

The tour is built on ``ANATOMY_FULL``, the sixteen-card map, because its
region ids are a superset of the eight-card map's: a beat that lights the
eight double-wide cards names the eight odd-numbered slots, which exist on
both. The frontend draws whichever cage the pinned trace step names.

Layers (region id -> layer) ride with the tour, not on the anatomy model:

    0  what you reach from outside: the drive bay and the front fans, the
       rear PCIe and OCP slots, the eight power supplies
    1  under the lid, the 1U CPU zone: processors, DIMMs, mid-tray fans,
       the DC-SCM board, and the BOSS-N1 module
    2  beneath that, the GPU cage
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

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "same-box-a-quarter-of-the-watts"

_OUTSIDE = 0
_CPU_ZONE = 1
_CAGE = 2

_UNDER_THE_LID = {"mid-fans", "boss-n1"}

_ALL_SLOTS = [f"slot-{n}" for n in range(21, 37)]
_DW_SLOTS = [f"slot-{n}" for n in range(21, 37, 2)]
_CPU_ZONE_PSUS = ["psu-1", "psu-2"]
_GPU_ZONE_PSUS = [f"psu-{n}" for n in range(3, 9)]
_PSUS = _CPU_ZONE_PSUS + _GPU_ZONE_PSUS

#: No photographs: none are licensed for this twin.
PHOTO_REGIONS: dict[str, tuple[str, ...]] = {}


def layer_map(anatomy: ServerAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind == "gpu":
            layers[region.id] = _CAGE
        elif region.kind in {"compute", "memory", "management"} or region.id in _UNDER_THE_LID:
            layers[region.id] = _CPU_ZONE
        else:
            layers[region.id] = _OUTSIDE
    return layers


def _w(watts: int) -> str:
    return f"{watts:,} W"


def build_tour(anatomy: ServerAnatomy) -> Tour:
    trace = simulate()
    by_phase = {s.phase: s for s in trace}
    empty, populate, poweron = by_phase["empty"], by_phase["populate"], by_phase["poweron"]
    load, derate, psufail = by_phase["load"], by_phase["derate"], by_phase["psufail"]
    swap, refail = by_phase["swap"], by_phase["refail"]
    overhead = empty.gpu_zone_load_watts

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="one-box-two-zones",
            title="One box, two zones",
            script=L(
                novice=(
                    "This is a Dell PowerEdge XE7740, a server for AI work, "
                    "four rack units tall and cooled only by fans. It is built "
                    "as two layers, and this map lays them side by side. On "
                    "the left is the thin top layer, seen from above. On the "
                    "right is the thick bottom layer, also from above. The "
                    "front of the server is at the top of both pictures. The "
                    "bottom layer has sixteen slots for accelerator cards, the "
                    "parts that do the AI arithmetic, and there are two quite "
                    "different ways to fill them."
                ),
                standard=(
                    "The PowerEdge XE7740 is an air-cooled 4U server for PCIe "
                    "accelerator cards. Its chassis is two zones stacked, and "
                    "the map draws them side by side: the 1U CPU zone on the "
                    "left, the 3U GPU zone on the right, each from above with "
                    "the front at the top. The GPU zone has sixteen slots, and "
                    "Dell sells two ways of filling them. This tour fills them "
                    "both ways and follows the power budget."
                ),
                expert=(
                    "XE7740: air-cooled 4U, 1U CPU zone over a 3U GPU zone, "
                    "drawn side by side. Sixteen GPU slots, two populations."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["e3s-bay", "gpu-fans"],
            layer_reveal=_OUTSIDE,
            trace_cursor=empty.step,
            duration_ms=22_000,
        ),
        TourStep(
            id="cpu-zone-on-top",
            title="The CPU zone on top",
            script=L(
                novice=(
                    "Lift the lid and the top layer is an ordinary server. "
                    "There are two Intel processors, each with sixteen memory "
                    "slots beside it, four pairs of fans to cool them, and a "
                    "small board that holds the management controller, a "
                    "little computer that watches over the big one. The "
                    "processors do not do the AI arithmetic. They run the "
                    "operating system and hand work down to the cards below. "
                    f"Dell lists the largest processor at {load.cpu_watts // 2} "
                    "watts, and that is the only power figure it publishes for "
                    "this layer, so it is the only one this twin counts here."
                ),
                standard=(
                    "Under the lid, the 1U CPU zone is a conventional "
                    "two-socket server: two Xeon 6 processors of up to 86 "
                    "cores, 32 DDR5 DIMM slots, four dual-fan modules in the "
                    "mid tray, and the DC-SCM board that carries iDRAC10. "
                    "Each processor serves eight of the sixteen GPU slots "
                    "below. Dell's thermal table gives the processors "
                    f"{load.cpu_watts // 2} W of thermal design power each. It "
                    "publishes nothing for the DIMMs, drives or these fans, so "
                    "the twin does not total this zone."
                ),
                expert=(
                    "1U CPU zone: 2 x Xeon 6, 32 DIMMs, 4 mid-tray dual-fan "
                    f"modules, DC-SCM with iDRAC10. {load.cpu_watts // 2} W TDP "
                    "per socket; the rest of the zone is unpublished."
                ),
            ),
            camera=frame("cpu-0", "cpu-1", "dimms-0", "dimms-1", "mid-fans", "dc-scm"),
            region_ids=["cpu-0", "cpu-1", "dimms-0", "dimms-1", "mid-fans", "dc-scm"],
            layer_reveal=_CPU_ZONE,
            trace_cursor=empty.step,
            duration_ms=24_000,
        ),
        TourStep(
            id="wide-cards-cover-two-slots",
            title="Eight wide cards cover sixteen slots",
            script=L(
                novice=(
                    "Beneath that layer is the cage, with sixteen slots "
                    "numbered 21 to 36. Here it is filled the first way, with "
                    "eight thick cards. Each card plugs into an odd-numbered "
                    "slot and covers the even-numbered slot beside it, so "
                    "eight cards use all sixteen positions. Dell allows each "
                    f"of these cards up to {populate.card_cap_watts} watts. "
                    f"Eight of them make {_w(populate.accel_watts)}. Dell's "
                    f"manual sets aside another {_w(overhead)} in this layer "
                    "for the fans, the board and eight network cards, so the "
                    f"layer's budget is {_w(populate.gpu_zone_load_watts)}. A "
                    "budget is power that must be available, not power in use."
                ),
                standard=(
                    "The GPU cage has sixteen PCIe Gen5 x16 slots, 21 to 36. "
                    "The odd-numbered ones take a double-wide card, which "
                    "covers its even-numbered neighbour. Eight double-wide "
                    f"cards at Dell's limit of {populate.card_cap_watts} W "
                    f"budget {_w(populate.accel_watts)}. Dell's manual lists "
                    f"{_w(overhead)} for the zone's other components: twelve "
                    "fans, the baseboard and eight network cards. The GPU "
                    f"zone's budget is {_w(populate.gpu_zone_load_watts)}."
                ),
                expert=(
                    f"8 x DW in the odd slots at {populate.card_cap_watts} W: "
                    f"{_w(populate.accel_watts)}. Plus {_w(overhead)} of fans, "
                    f"baseboard and NICs: {_w(populate.gpu_zone_load_watts)}."
                ),
            ),
            camera=frame(*_ALL_SLOTS),
            region_ids=_DW_SLOTS,
            layer_reveal=_CAGE,
            trace_cursor=populate.step,
            duration_ms=28_000,
        ),
        TourStep(
            id="two-zones-eight-supplies",
            title="Eight supplies, split two and six",
            script=L(
                novice=(
                    "Across the back are eight power supplies, but they are "
                    "not one pool. Two feed the top layer and six feed the "
                    "bottom layer, and the server will not start without at "
                    "least one working in each group. The six are meant to be "
                    "shared between two separate power feeds, three on each, "
                    "so that a whole feed can fail. That makes three supplies "
                    "the number to plan around. At "
                    f"{poweron.line_volts} volts each supply gives "
                    f"{_w(poweron.psu_watts)}, so three give "
                    f"{_w(poweron.gpu_zone_guaranteed_watts)}. The budget is "
                    f"{_w(poweron.gpu_zone_load_watts)}, which leaves "
                    f"{_w(poweron.gpu_zone_headroom_watts)} spare."
                ),
                standard=(
                    "Eight supplies, in two zones: PSU 1 and 2 feed the CPU "
                    "zone, PSU 3 to 8 feed the GPU zone, and Dell requires a "
                    "live supply in each for standby power. Full redundancy "
                    "is 1+1 and 3+3, each half on its own grid. At "
                    f"{poweron.line_volts} V a supply is rated "
                    f"{_w(poweron.psu_watts)}, so the GPU zone is guaranteed "
                    f"{_w(poweron.gpu_zone_guaranteed_watts)} with a grid "
                    f"lost. Against {_w(poweron.gpu_zone_load_watts)} that is "
                    f"{_w(poweron.gpu_zone_headroom_watts)} of headroom. The "
                    "sum is the twin's; Dell publishes a support matrix, not "
                    "a formula."
                ),
                expert=(
                    "PSU 1 and 2: CPU zone, 1+1. PSU 3 to 8: GPU zone, 3+3. "
                    f"{poweron.line_volts} V: guaranteed "
                    f"{_w(poweron.gpu_zone_guaranteed_watts)}, headroom "
                    f"{_w(poweron.gpu_zone_headroom_watts)}."
                ),
            ),
            camera=frame(*_PSUS),
            region_ids=_PSUS,
            layer_reveal=_CAGE,
            trace_cursor=poweron.step,
            duration_ms=28_000,
        ),
        TourStep(
            id="air-carries-every-watt",
            title="Air carries every watt out",
            script=L(
                novice=(
                    "Almost all the power a server takes in comes out as heat, "
                    "and this one has no water cooling. Twelve fans across the "
                    "front push room air through the cage of cards, and that "
                    "air is all the cooling the cards get. Dell sets aside "
                    f"{_w(load.gpu_fan_watts)} for those twelve fans alone. It "
                    "also limits how warm the air coming in may be. With "
                    "eight H200 NVL cards, the cards in this playback, the "
                    f"limit is {load.max_inlet_c} degrees Celsius. With the "
                    f"cage empty it was {empty.max_inlet_c}."
                ),
                standard=(
                    "At full load every budgeted watt leaves as heated air. "
                    "Twelve high-performance fans across the front are the "
                    "only cooling the cards have, and Dell budgets "
                    f"{_w(load.gpu_fan_watts)} for them. The thermal table "
                    f"caps the inlet at {load.max_inlet_c} C with eight H200 "
                    f"NVL cards, against {empty.max_inlet_c} C for the "
                    "processors and memory alone."
                ),
                expert=(
                    f"Air only: 12 front fans, {_w(load.gpu_fan_watts)} "
                    f"budgeted. Inlet limit {load.max_inlet_c} C with 8 x "
                    f"H200 NVL ({empty.max_inlet_c} C for CPUs and memory)."
                ),
            ),
            camera=frame("gpu-fans", *_ALL_SLOTS),
            region_ids=["gpu-fans", *_DW_SLOTS],
            layer_reveal=_CAGE,
            trace_cursor=load.step,
            duration_ms=24_000,
        ),
        TourStep(
            id="three-hundred-watts-each",
            title="208 V takes 300 W from every supply",
            script=L(
                novice=(
                    "Now the building delivers "
                    f"{derate.line_volts} volts where it delivered "
                    f"{load.line_volts}. Nothing is broken, but Dell rates the "
                    f"same supply at {_w(derate.psu_watts)} from 200 to 220 "
                    f"volts. That is {derate.derating_per_psu_watts} watts "
                    "less from every one of the eight, "
                    f"{_w(derate.capacity_lost_to_line_watts)} less in all, "
                    "with no part failed. Three supplies for the bottom layer "
                    f"now give {_w(derate.gpu_zone_guaranteed_watts)}, and the "
                    f"spare power shrinks to "
                    f"{_w(derate.gpu_zone_headroom_watts)}."
                ),
                standard=(
                    f"The line drops to {derate.line_volts} V. Dell rates the "
                    f"3200 W supply at {_w(derate.psu_watts)} on 200 to 220 V, "
                    f"so each live supply loses exactly "
                    f"{derate.derating_per_psu_watts} W: "
                    f"{_w(derate.capacity_lost_to_line_watts)} of installed "
                    "capacity gone without a failure. The GPU zone's "
                    f"guarantee is {_w(derate.gpu_zone_guaranteed_watts)} and "
                    f"its headroom {_w(derate.gpu_zone_headroom_watts)}."
                ),
                expert=(
                    f"{derate.line_volts} V: {_w(derate.psu_watts)} per "
                    f"supply, -{_w(derate.capacity_lost_to_line_watts)} "
                    f"installed, headroom {_w(derate.gpu_zone_headroom_watts)}."
                ),
            ),
            camera=frame(*_PSUS),
            region_ids=_PSUS,
            layer_reveal=_CAGE,
            trace_cursor=derate.step,
            duration_ms=26_000,
        ),
        TourStep(
            id="one-supply-fails",
            title="One supply fails",
            script=L(
                novice=(
                    "One of the six supplies for the bottom layer fails. The "
                    "cards keep running, because five supplies deliver far "
                    "more than the budget. What is gone is the safety margin. "
                    "One power feed now has only two working supplies behind "
                    "it, and two supplies give "
                    f"{_w(psufail.gpu_zone_guaranteed_watts)}. If the other "
                    "feed failed too, the layer would be "
                    f"{_w(-psufail.gpu_zone_headroom_watts)} short of its "
                    "budget. The two bars in the drawing show this: the bar "
                    "for losing grid B stops before the line that marks the "
                    "budget. Which supply sits on which feed is this twin's "
                    "illustration; Dell does not say."
                ),
                standard=(
                    "PSU 3 fails. Five GPU-zone supplies still carry the "
                    f"{_w(psufail.gpu_zone_load_watts)} budget, but one grid "
                    "is down to two of them: "
                    f"{_w(psufail.gpu_zone_guaranteed_watts)} if the other "
                    "grid drops, a headroom of "
                    f"{_w(psufail.gpu_zone_headroom_watts)}. Grid redundancy "
                    "is gone until the supply is replaced. In the grid-loss "
                    "bars, the one for losing grid B stops short of the load "
                    "line. The bay-to-grid "
                    "assignment is illustrative."
                ),
                expert=(
                    "PSU 3 down: load carried on five, smaller grid "
                    f"{_w(psufail.gpu_zone_guaranteed_watts)}, headroom "
                    f"{_w(psufail.gpu_zone_headroom_watts)}."
                ),
            ),
            camera=frame(*_GPU_ZONE_PSUS),
            region_ids=_GPU_ZONE_PSUS,
            layer_reveal=_CAGE,
            trace_cursor=psufail.step,
            duration_ms=26_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Next, the eight thick cards come out and sixteen thin "
                        "cards go in. That is twice as many cards, and each "
                        "thin card is allowed 75 watts where each thick one "
                        "was allowed 600. What happens to the total power set "
                        "aside for the cards?"
                    ),
                    standard=(
                        "Next, the eight 600 W cards come out and sixteen "
                        "75 W cards go in. What happens to the accelerator "
                        "budget?"
                    ),
                    expert="Swap 8 x 600 W for 16 x 75 W. The accelerator budget?",
                ),
                choices=[
                    TourChoice(
                        text=L(
                            novice=(
                                "It doubles, because there are twice as many "
                                "cards in the cage."
                            ),
                            standard="It doubles, with twice as many cards.",
                            expert="It doubles.",
                        ),
                    ),
                    TourChoice(
                        text=L(
                            novice=(
                                "It falls to one quarter of what it was, even "
                                "though there are twice as many cards."
                            ),
                            standard="It falls to one quarter.",
                            expert="One quarter.",
                        ),
                        correct=True,
                    ),
                    TourChoice(
                        text=L(
                            novice=(
                                "It stays the same, because the box and its "
                                "power supplies have not changed."
                            ),
                            standard="It stays the same: the chassis has not changed.",
                            expert="Unchanged.",
                        ),
                    ),
                ],
                explanation=L(
                    novice=(
                        f"Sixteen cards at {swap.card_cap_watts} watts each is "
                        f"{_w(swap.accel_watts)}. Eight cards at "
                        f"{populate.card_cap_watts} watts each was "
                        f"{_w(populate.accel_watts)}. So it is twice the "
                        "cards and one quarter of the watts."
                    ),
                    standard=(
                        f"16 x {swap.card_cap_watts} W is "
                        f"{_w(swap.accel_watts)}; 8 x "
                        f"{populate.card_cap_watts} W was "
                        f"{_w(populate.accel_watts)}. Twice the cards, one "
                        "quarter of the watts."
                    ),
                    expert=(
                        f"{_w(swap.accel_watts)} against "
                        f"{_w(populate.accel_watts)}: one quarter of the watts."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The same box, a quarter of the watts",
            script=L(
                novice=(
                    "The server is shut down, the failed supply is replaced, "
                    "and the cage is filled the second way: sixteen thin "
                    "cards, one in every slot. In the grid-loss bars the load "
                    "line moves left and both bars now pass it. The box, its "
                    "twelve fans and "
                    "its eight power supplies are the same ones. Each thin "
                    f"card is allowed {swap.card_cap_watts} watts, which is "
                    "exactly what a slot supplies by itself. Sixteen of them "
                    f"make {_w(swap.accel_watts)}, where the eight thick cards "
                    f"made {_w(populate.accel_watts)}. Twice the cards, one "
                    "quarter of the power. The layer's whole budget falls "
                    f"from {_w(populate.gpu_zone_load_watts)} to "
                    f"{_w(swap.gpu_zone_load_watts)}. This is the idea the "
                    "whole twin is built around: which cards go in the slots "
                    "decides the server's power story."
                ),
                standard=(
                    "Powered down, PSU 3 replaced, the cage refitted: sixteen "
                    "single-wide cards, one in every slot from 21 to 36. In "
                    "the grid-loss bars the load line moves left, well inside "
                    "both bars. "
                    f"Dell's limit is {swap.card_cap_watts} W per card, the "
                    "power a slot supplies by itself. The accelerator budget "
                    f"is {_w(swap.accel_watts)} where it was "
                    f"{_w(populate.accel_watts)}: twice the cards, one quarter "
                    "of the watts, in the same chassis with the same fans and "
                    "supplies. The GPU zone falls from "
                    f"{_w(populate.gpu_zone_load_watts)} to "
                    f"{_w(swap.gpu_zone_load_watts)}, and Dell's inlet limit "
                    f"rises from {populate.max_inlet_c} C to "
                    f"{swap.max_inlet_c} C."
                ),
                expert=(
                    f"16 x SW at {swap.card_cap_watts} W: "
                    f"{_w(swap.accel_watts)} against "
                    f"{_w(populate.accel_watts)}, one quarter of the watts. "
                    f"GPU zone {_w(swap.gpu_zone_load_watts)}; inlet limit "
                    f"{swap.max_inlet_c} C."
                ),
            ),
            camera=frame(*_ALL_SLOTS),
            region_ids=_ALL_SLOTS,
            layer_reveal=_CAGE,
            trace_cursor=swap.step,
            duration_ms=36_000,
        ),
        TourStep(
            id="same-failure-different-answer",
            title="The same failure, a different answer",
            script=L(
                novice=(
                    "Now the same things happen again. The voltage drops to "
                    f"{refail.line_volts} volts and the same supply fails. As "
                    "before, one power feed is left with two supplies for the "
                    f"bottom layer, giving {_w(refail.gpu_zone_guaranteed_watts)}. "
                    "This time the budget is only "
                    f"{_w(refail.gpu_zone_load_watts)}, so there is still "
                    f"{_w(refail.gpu_zone_headroom_watts)} to spare even if "
                    "the other feed fails. With the thick cards the server "
                    f"was {_w(-psufail.gpu_zone_headroom_watts)} short at this "
                    "point. Same box, same supplies, same failure. The cards "
                    "in the slots decided the answer."
                ),
                standard=(
                    f"Replay the walk: {refail.line_volts} V, then PSU 3 "
                    "fails. The smaller grid again offers "
                    f"{_w(refail.gpu_zone_guaranteed_watts)}, but the zone's "
                    f"budget is {_w(refail.gpu_zone_load_watts)}, so headroom "
                    f"is {_w(refail.gpu_zone_headroom_watts)} and the zone is "
                    "still grid redundant. The double-wide population stood "
                    f"at {_w(psufail.gpu_zone_headroom_watts)} here. Same "
                    "chassis, supplies, voltage and failure: the slot choice "
                    "set the outcome."
                ),
                expert=(
                    f"{refail.line_volts} V, PSU 3 down: headroom "
                    f"{_w(refail.gpu_zone_headroom_watts)}, still grid "
                    f"redundant. Double-wide: "
                    f"{_w(psufail.gpu_zone_headroom_watts)}."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[*_GPU_ZONE_PSUS, *_ALL_SLOTS],
            layer_reveal=_OUTSIDE,
            trace_cursor=refail.step,
            duration_ms=28_000,
        ),
    ]

    return Tour(
        id="xe7740-tour",
        title="Inside the PowerEdge XE7740",
        intro=L(
            novice=(
                "A walk through one server that can be filled with "
                "accelerator cards in two ways. The tour opens the box, fills "
                "it the first way, and follows its power budget through a "
                "drop in voltage and a failed power supply. Then it fills the "
                "box the second way and does the same again. It takes about "
                "four minutes. Every power figure is a budget from Dell's "
                "manual or a sum of its figures, not a measurement."
            ),
            standard=(
                "Nine beats through an air-cooled 4U accelerator server: two "
                "zones, sixteen slots, eight supplies, and the same power "
                "walk with eight 600 W cards and then with sixteen 75 W "
                "cards. Every watt is a nameplate budget from Dell's manual "
                "or arithmetic on it."
            ),
            expert=(
                "Nine beats: zones, cage, supplies, then the same budget "
                "walk for both populations. Nameplate budgets only."
            ),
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


from .anatomy import ANATOMY_FULL  # noqa: E402

TOUR_RESPONSE = build_response(ANATOMY_FULL)
