"""The narrated tour of the Dell PowerEdge R6725: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats that
move a camera over the server's block map, peel it from the parts every
server has (supplies, cards, drives, fans) to the parts that make the heat
(processors, memory) and, last, the parts that take it away (the cooler on
each processor and the coolant tubes), pin the default trace at the moments
that carry the story, and narrate each one. The frontend player owns the
clock; nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``, the same rule as ``engine.py``).

The tour follows the default order: two EPYC 9755 in the 10 x 2.5-inch
chassis at ASHRAE A2. The signature beat is ``cpu-picks-the-coolant``:
Dell's matrix reads Require DLC for that processor in that chassis, and two
DLC modules replace the heat sinks. Every number the scripts quote is read
from ``simulate()`` here, so the narration cannot drift from the trace; each
beat's ``trace_cursor`` is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy:

    0  what every server has: supplies, risers, boot, network, iDRAC,
       drive bays, the fan wall
    1  what makes the heat: the processors and their memory
    2  what takes the processors' heat away: the coolers and the coolant tubes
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

from .engine import AIR_RISE_K, build_order, simulate
from .leveling import L
from .matrix import CHASSIS_IDS, cell
from .models import ServerAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "cpu-picks-the-coolant"

_CHASSIS = 0
_HEAT = 1
_COOLING = 2


def layer_map(anatomy: ServerAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"coldplate", "coolant"}:
            layers[region.id] = _COOLING
        elif region.kind in {"cpu", "dimm"}:
            layers[region.id] = _HEAT
        else:
            layers[region.id] = _CHASSIS
    return layers


def build_tour(anatomy: ServerAnatomy) -> Tour:
    """The PowerEdge R6725 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    order = build_order()
    trace = simulate()
    idle, full = trace[4], trace[6]
    m, tdp = order.cpu_model, order.cpu_tdp_watts
    both = f"{2 * tdp:,}"
    air_columns = sum(1 for c in CHASSIS_IDS if cell(m, c) != "D")
    share = round(100 * full.heat_to_liquid_watts / full.system_watts)
    rise = f"{AIR_RISE_K:.0f}"

    steps = [
        TourStep(
            id="a-thin-box",
            title="A thin box with two hot processors",
            script=L(
                novice=(
                    "This is the Dell PowerEdge R6725, a server about 43 "
                    "millimetres tall that lives in a data center rack. We are "
                    "looking down on it from above, as a map of its parts and "
                    "not a photograph. The front of the server is at the "
                    "bottom of the picture and the back is at the top. In the "
                    "middle are two large processors, each with its memory "
                    "beside it. The question this server asks is simple. Every "
                    "watt a processor uses comes out as heat, and a box this "
                    "thin has little room for air. So how hot a processor can "
                    "you put in it before air is no longer enough?"
                ),
                standard=(
                    "The PowerEdge R6725, drawn as a block map seen from above, "
                    "front at the bottom. Two AMD EPYC 9005 processors, each "
                    "with twelve DDR5 DIMM slots beside it, in a chassis one "
                    "rack unit tall. Dell sells it with processors from 125 W "
                    "to 500 W. The question: how much processor can a 1U box "
                    "cool with air, and what happens past that point?"
                ),
                expert="R6725 block map, top view, front at the bottom: 2x EPYC 9005 in 1U, 125 to 500 W parts.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_CHASSIS,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="the-way-the-air-goes",
            title="The way the air goes",
            script=L(
                novice=(
                    "Start at the front. Room air comes in past the drives. "
                    "Right behind them is a wall of fans that crosses the "
                    "whole width of the server, so every bit of air has to "
                    "pass through it. There are four fan modules with two "
                    "fans in each. Because the box is so thin the fans are "
                    "small, and small fans have to spin very fast to move "
                    "much air. Dell makes them in three strengths, and its "
                    "manual says which strength each processor needs."
                ),
                standard=(
                    "Air enters at the front, past the drive bays, and meets "
                    "the fan wall: up to four dual-fan modules across the full "
                    "width. Dell offers three fan types, Standard, HPR Silver "
                    "and HPR Platinum, and the thermal restriction matrix "
                    "names the one each processor needs in each chassis."
                ),
                expert="Inlet at the drive bays, then 4 dual-fan modules: STD, HPR Silver or HPR Platinum per the matrix.",
            ),
            camera=frame("drives", "fans"),
            region_ids=["drives", "fans"],
            layer_reveal=_CHASSIS,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="two-processors-picked",
            title="Two 500 W processors are picked",
            script=L(
                novice=(
                    f"Now the order. Someone picks two EPYC {m} processors, "
                    f"each with {order.cpu_cores} cores and rated at {tdp} "
                    f"watts. Together that is {both} watts of heat at full "
                    f"power, about what a small electric heater gives off, "
                    f"inside a box 43 millimetres tall. The server has ten "
                    f"small drives at the front. Nothing is built yet."
                ),
                standard=(
                    f"The order: two EPYC {m}, {order.cpu_cores} cores and "
                    f"{tdp} W TDP each, in the {order.chassis_label} chassis. "
                    f"That is {both} W of processor heat at full load in a "
                    f"42.8 mm chassis. Nothing is built and the counters read "
                    f"zero."
                ),
                expert=f"Pick: 2x EPYC {m} ({tdp} W), {order.chassis_label} chassis. {both} W of package heat.",
            ),
            camera=frame("cpu1", "cpu2", "dimms-cpu1", "dimms-cpu2"),
            region_ids=["cpu1", "cpu2"],
            layer_reveal=_HEAT,
            trace_cursor=0,
            duration_ms=30_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        f"Two {tdp} watt processors have been picked for this thin "
                        f"server, in the version with ten small drives. Dell's "
                        f"manual has a table that says how each processor must be "
                        f"cooled. What do you think it says for this one?"
                    ),
                    standard=(
                        f"Two {tdp} W EPYC {m} in the {order.chassis_label} chassis. "
                        f"What does Dell's thermal restriction matrix say?"
                    ),
                    expert=f"EPYC {m} x {order.chassis_label}: the matrix cell?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "The ordinary fans are enough, and the air going in can "
                            "be as warm as 35 °C, as for any other processor."
                        ),
                        standard="Standard fan, inlet up to 35 °C.",
                        expert="STD fan, 35 °C.",
                    )),
                    TourChoice(text=L(
                        novice=(
                            "Air still works, but only with the strongest fans and "
                            "with the room kept cooler, at 30 °C or below."
                        ),
                        standard="HPR Platinum fan, with the inlet held to 30 °C.",
                        expert="HPR Platinum, 30 °C.",
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "Air is not allowed for the processors. The table says "
                            "Require DLC: they must be cooled by liquid, and the "
                            "fans stay for everything else."
                        ),
                        standard="Require DLC: liquid on the processors, fans for the rest.",
                        expert="Require DLC.",
                    )),
                ],
                explanation=L(
                    novice=(
                        f"The table says Require DLC, which means direct liquid "
                        f"cooling. The second answer is not a silly guess: it is "
                        f"exactly what the same table says for this processor in "
                        f"{air_columns} of the eight versions of this server. The "
                        f"answer depends on the processor and the drive layout "
                        f"together. The next step shows what changes on the order."
                    ),
                    standard=(
                        f"The cell reads Require DLC. The second choice is what the "
                        f"same matrix says for this processor in {air_columns} of "
                        f"its eight chassis columns, so the verdict belongs to the "
                        f"processor and the chassis together."
                    ),
                    expert=f"Require DLC here; HPR Platinum at 30 °C in {air_columns} of 8 columns.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The processor picks the coolant",
            script=L(
                novice=(
                    f"Here is the moment the twin is about. Dell's table has a "
                    f"line for the EPYC {m} and a column for this drive "
                    f"layout, and where they meet it says Require DLC. So the "
                    f"order changes by itself. The two metal heat sinks that "
                    f"would have sat on the processors are gone. In their "
                    f"place are two DLC modules: plates with liquid running "
                    f"through them. Tubes run from the plates to the back of "
                    f"the server, and a sensor watches for leaks. The fans "
                    f"are still there, because the memory and the drives are "
                    f"cooled by air whatever happens. Nobody ticked a box "
                    f"marked liquid. Picking a {tdp} watt processor did it."
                ),
                standard=(
                    f"The signature step. The matrix cell for the EPYC {m} in "
                    f"the {order.chassis_label} chassis reads Require DLC, so "
                    f"two DLC modules replace the heat sinks: a cold plate on "
                    f"each processor, tubes to the rear, a leak sensor cabled "
                    f"to the board. The fans stay for the memory, drives and "
                    f"cards. The {tdp} W processor picked the coolant, and "
                    f"with it a requirement on the rack. The same matrix "
                    f"allows this processor on air in {air_columns} of its "
                    f"eight chassis columns, at 30 °C with the HPR Platinum "
                    f"fan."
                ),
                expert=(
                    f"Table 37: EPYC {m} x {order.chassis_label} = Require DLC. "
                    f"2 DLC modules, tubes to the rear, fans stay. Air in "
                    f"{air_columns} of 8 columns at 30 °C."
                ),
            ),
            camera=frame("cooler-cpu1", "cooler-cpu2", "cpu1", "cpu2", "coolant-tubes"),
            region_ids=["cooler-cpu1", "cooler-cpu2", "cpu1", "cpu2", "coolant-tubes"],
            layer_reveal=_COOLING,
            trace_cursor=1,
            duration_ms=36_000,
        ),
        TourStep(
            id="the-room-still-matters",
            title="The room still matters",
            script=L(
                novice=(
                    f"The order also says what kind of room the server will "
                    f"live in. This one is the ordinary kind, called ASHRAE "
                    f"class A2, where the air going into the server may be up "
                    f"to {order.class_max_inlet_c} °C. The liquid looks after "
                    f"the processors, but the {order.dimm_slots} memory "
                    f"modules, the drives and the cards still depend on that "
                    f"air. Hotter classes of room exist, and Dell's tables "
                    f"take parts away from the server as the room gets "
                    f"warmer: smaller processors, smaller memory modules, no "
                    f"graphics cards."
                ),
                standard=(
                    f"The class is ASHRAE A2, inlet up to "
                    f"{order.class_max_inlet_c} °C. Liquid handles the "
                    f"processors; {order.dimm_slots} DIMMs of {order.dimm_gb} GB "
                    f"({order.memory_gb:,} GB), the drives and the cards are "
                    f"still on air. For the hotter classes Dell's air tables "
                    f"cut the processor wattage, the DIMM size and the cards. "
                    f"What was read gives no inlet or coolant range for the "
                    f"DLC build itself."
                ),
                expert=(
                    f"Class A2, {order.class_max_inlet_c} °C. "
                    f"{order.dimm_slots} x {order.dimm_gb} GB on air. No DLC "
                    f"inlet or coolant range published in what was read."
                ),
            ),
            camera=frame("fans", "drives", "dimms-cpu1", "dimms-cpu2"),
            region_ids=["fans", "drives", "dimms-cpu1", "dimms-cpu2"],
            layer_reveal=_COOLING,
            trace_cursor=2,
            duration_ms=30_000,
        ),
        TourStep(
            id="the-split-appears",
            title="Power on, and the heat goes two ways",
            script=L(
                novice=(
                    f"The server is built, racked and switched on. It is idle, "
                    f"doing no work yet, and draws about "
                    f"{idle.system_watts:,} watts. All of that becomes heat. "
                    f"For the first time the heat leaves by two routes. The "
                    f"{idle.heat_to_liquid_watts:,} watts from the processors "
                    f"go into the liquid and out through the tubes at the "
                    f"back. The other {idle.heat_to_air_watts:,} watts leave "
                    f"in the air the fans push through. Add the two and you "
                    f"get the total, here and on every step."
                ),
                standard=(
                    f"Host on, idle: about {idle.system_watts:,} W "
                    f"(illustrative). The split appears: "
                    f"{idle.heat_to_liquid_watts:,} W from the processors into "
                    f"the cold plates, {idle.heat_to_air_watts:,} W into the "
                    f"air. Liquid plus air equals the draw on every step of "
                    f"the trace."
                ),
                expert=(
                    f"Idle: {idle.system_watts:,} W = {idle.heat_to_liquid_watts:,} W "
                    f"liquid + {idle.heat_to_air_watts:,} W air."
                ),
            ),
            camera=frame("psus", "idrac", "coolant-tubes", "cooler-cpu1", "cooler-cpu2", "cpu1", "cpu2"),
            region_ids=["psus", "idrac", "coolant-tubes", "cooler-cpu1", "cooler-cpu2", "cpu1", "cpu2"],
            layer_reveal=_COOLING,
            trace_cursor=4,
            duration_ms=28_000,
        ),
        TourStep(
            id="full-load-two-ways-out",
            title="Full load: what the fans were spared",
            script=L(
                novice=(
                    f"Now both processors are working flat out, {tdp} watts "
                    f"each, and the whole server draws "
                    f"{full.system_watts:,} watts. The liquid carries away the "
                    f"processors' {full.heat_to_liquid_watts:,} watts, about "
                    f"{share} percent of the total. The fans are left with "
                    f"{full.heat_to_air_watts:,} watts, and to carry that they "
                    f"need to push air through the front of the server at "
                    f"about {full.face_velocity_ms} metres a second. If the "
                    f"liquid were not there and every watt had to leave in "
                    f"air, that would be {full.all_air_velocity_ms} metres a "
                    f"second through the same thin opening. In a server twice "
                    f"as tall the same air would move at half the speed. That "
                    f"is what height buys, and what this thin box does not "
                    f"have. The watts for everything except the processors "
                    f"are illustrative."
                ),
                standard=(
                    f"Full load: {both} W in the processors, "
                    f"{full.system_watts:,} W in the box. Liquid carries "
                    f"{full.heat_to_liquid_watts:,} W ({share}%) and the fans "
                    f"{full.heat_to_air_watts:,} W, which at an illustrative "
                    f"{rise} K rise is {full.airflow_m3h} m³/h, "
                    f"{full.face_velocity_ms} m/s through the whole 1U face. "
                    f"On air alone the same box would need "
                    f"{full.all_air_velocity_ms} m/s, and a face twice as "
                    f"tall would halve any of these. Non-processor watts are "
                    f"illustrative, and the plates are taken to carry all of "
                    f"the processors' heat."
                ),
                expert=(
                    f"TDP: {full.system_watts:,} W = {full.heat_to_liquid_watts:,} W "
                    f"liquid + {full.heat_to_air_watts:,} W air; "
                    f"{full.face_velocity_ms} m/s at the 1U face vs "
                    f"{full.all_air_velocity_ms} m/s all-air (model)."
                ),
            ),
            camera=frame("coolant-tubes", "cooler-cpu1", "cooler-cpu2", "cpu1", "cpu2", "fans"),
            region_ids=["coolant-tubes", "cooler-cpu1", "cooler-cpu2", "cpu1", "cpu2", "fans"],
            layer_reveal=_COOLING,
            trace_cursor=6,
            duration_ms=34_000,
        ),
        TourStep(
            id="settled",
            title="Settled: the pick decided it",
            script=L(
                novice=(
                    f"Some minutes later the temperatures have stopped "
                    f"changing. The server runs with {full.system_watts:,} "
                    f"watts going in and the same amount of heat coming out, "
                    f"most of it in liquid. Look back at how it got here. The "
                    f"liquid was never chosen as an extra. It came with the "
                    f"processor. Pick a cooler processor for this same server "
                    f"and Dell's table names a fan instead, and the tubes "
                    f"disappear. You can try that on the first page."
                ),
                standard=(
                    f"Steady state: {full.system_watts:,} W in, "
                    f"{full.heat_to_liquid_watts:,} W out in liquid and "
                    f"{full.heat_to_air_watts:,} W in air. The cooling was "
                    f"decided at the processor pick, by Dell's matrix. Pick a "
                    f"lower bin on the trace page and the same chassis "
                    f"answers with a fan type and an inlet limit instead."
                ),
                expert=(
                    f"Steady: {full.heat_to_liquid_watts:,} W liquid, "
                    f"{full.heat_to_air_watts:,} W air. Verdict set at the pick."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_CHASSIS,
            trace_cursor=7,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="poweredge-r6725-tour",
        title="Inside an R6725, as the processor picks its cooling",
        intro=L(
            novice=(
                "A guided walk through one order for a very thin server, from "
                "choosing the processors to a running machine, narrated beat by "
                "beat. Sit back and watch, or pause and click anything to look "
                "closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through one R6725 order, from the processor "
                "pick to steady state. Watch it play, or pause and explore; "
                "Resume tour brings the camera back."
            ),
            expert="Narrated pick-to-steady walk-through. Pause to explore; resume restores framing.",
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
