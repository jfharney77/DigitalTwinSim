"""The narrated tour of the Dell PowerEdge R360: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour` of eight beats
over the default build (a 95 W Xeon 6377P with a BOSS-N1, two 600 W supplies,
a 120 V outlet, sea level). The camera moves from the box to the parts the
room judges, pins the trace at the moments that carry the story, and narrates
them. The signature beat is ``the-room-takes-the-parts``: Dell's A3/A4 list
names the processor and the boot module, and the build keeps A2 only. Every
number the scripts quote is read from ``simulate()``.

Layers ride with the tour rather than on the anatomy:

    0  the box: drives, fans, supplies, network, management, PERC
    1  the parts the room judges: processor, heat sink, BOSS-N1, riser, GPU, memory
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .engine import build_model, simulate
from .leveling import L
from .models import ServerAnatomy
from .room import ROOM

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "the-room-takes-the-parts"

_BOX = 0
_JUDGED = 1


def layer_map(anatomy: ServerAnatomy) -> dict[str, int]:
    return {
        r.id: _JUDGED if r.kind in {"cpu", "heatsink", "boot", "riser", "gpu", "dimm"} else _BOX
        for r in anatomy.regions
    }


def _index(trace, phase: str, contains: str = "") -> int:
    return next(i for i, s in enumerate(trace) if s.phase == phase and contains in s.label)


def build_tour(anatomy: ServerAnatomy) -> Tour:
    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    b = build_model()
    trace = simulate()
    rows = {r.id: r for r in b.classes}
    rules_i = _index(trace, "rules")
    outlet_i = _index(trace, "outlet")
    noon_i = _index(trace, "cooling-stops")
    a2_i = _index(trace, "heating", "A2 ceiling")
    a3_i = _index(trace, "heating", "A3 ceiling")
    a2h, a3h, a4h = rows["A2"].crossing_hours, rows["A3"].crossing_hours, rows["A4"].crossing_hours

    steps = [
        TourStep(
            id="a-box-for-a-closet",
            title="A server for a room that is not a data hall",
            script=L(
                novice=(
                    "This is the Dell PowerEdge R360, seen from above as a map of its parts. The "
                    "front is at the bottom, the back at the top. It is a thin box with one "
                    "processor, and most of them do not live in a data center. They live in the "
                    "cupboard of a branch office, beside the internet router, cooled by a wall air "
                    "conditioner and plugged into an ordinary socket. The question this tour asks "
                    "is: what does that room allow you to put in the box?"
                ),
                standard=(
                    "The PowerEdge R360, a one-socket 1U server, as a block map: front at the "
                    "bottom, rear at the top. Its usual home is a comms closet with a wall air "
                    "conditioner and a wall outlet. Dell's manual turns that room into rules about "
                    "the parts. This tour follows one build through them, and then through an "
                    "afternoon when the closet's cooling stops."
                ),
                expert="R360 block map, front at the bottom. One build through Dell's room rules, then a cooling failure.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_BOX,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="the-air-comes-in",
            title="The closet's air comes in at the front",
            script=L(
                novice=(
                    "Room air comes in at the front, past the drives, and the row of fans behind "
                    "them pulls it through the whole box. Whatever temperature the closet is, this "
                    "is where the server feels it first. Dell's rules about rooms are rules about "
                    "the air arriving here: up to 35 °C for class A2, 40 °C for A3, 45 °C for A4."
                ),
                standard=(
                    "Air enters through the drive cage and the fan positions behind it pull it "
                    "across the board. The ASHRAE class is a limit on this inlet air: A2 35 °C, A3 "
                    "40 °C, A4 45 °C at or below 900 m (manual Tables 1 to 3)."
                ),
                expert="Inlet at the drive cage; class limits A2/A3/A4 = 35/40/45 °C at ≤ 900 m.",
            ),
            camera=frame("drives", "fans"),
            region_ids=["drives", "fans"],
            layer_reveal=_BOX,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="the-parts-on-the-order",
            title="The parts on the order",
            script=L(
                novice=(
                    f"Now the parts that were picked. The processor is the Xeon {b.cpu}, "
                    f"{b.cpu_tdp_watts} watts, the fastest kind on the list, chosen for headroom. "
                    f"Under it sits the bigger Performance heat sink. Beside it is the BOSS-N1, a "
                    f"small card with two mirrored boot drives, so the server still starts if one "
                    f"fails. Both are sensible choices for a server that has to last."
                ),
                standard=(
                    f"The build: a {b.cpu_tdp_watts} W Xeon {b.cpu} under the 1U Performance heat "
                    f"sink (Table 3), and a BOSS-N1 for mirrored boot, which Table 3 pairs with one "
                    f"Silver and three STD fans. Each is rated to 35 °C."
                ),
                expert=f"{b.cpu} ({b.cpu_tdp_watts} W, Performance HSK) + BOSS-N1 (1 Silver + 3 STD fans). Table 3: 35 °C.",
            ),
            camera=frame("cpu", "heatsink", "boss"),
            region_ids=["cpu", "heatsink", "boss"],
            layer_reveal=_JUDGED,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The room takes the parts",
            script=L(
                novice=(
                    f"Here is the rule that matters. For the warm room classes, A3 and A4, Dell's "
                    f"manual lists what the server may not contain: a processor over 80 watts, the "
                    f"BOSS-N1 boot card, the A2 graphics card, a card over 25 watts, or a single "
                    f"power supply. This build has two of them: {b.blocking[0]} and "
                    f"{b.blocking[1]}. So it may only live in an A2 room, up to 35 °C. The parts "
                    f"are not faulty. Picking them was a promise about the closet."
                ),
                standard=(
                    f"Dell's A3/A4 list: \"CPU TDP greater than 80 W is not supported\" and "
                    f"\"BOSS-N1 (M.2) module is not supported\", among five. This build has "
                    f"{b.blocking[0]} and {b.blocking[1]}, so it keeps A2 only: 35 °C, not 40 or 45. "
                    f"The configurator names both. Each part was legal at 35 °C; what it cost was "
                    f"the room."
                ),
                expert=f"A3/A4 list refuses {b.blocking[0]} and {b.blocking[1]}. Highest class {b.highest_class}.",
            ),
            camera=frame("cpu", "heatsink", "boss"),
            region_ids=["cpu", "heatsink", "boss"],
            layer_reveal=_JUDGED,
            trace_cursor=rules_i,
            duration_ms=32_000,
        ),
        TourStep(
            id="the-outlet-picks-the-supply",
            title="The outlet picks the supply",
            script=L(
                novice=(
                    "Then the power. The closet has an ordinary 120 volt socket. Dell sells two "
                    "kinds of supply for this server. The 700 watt Titanium is the more efficient, "
                    "and Dell's own shop says it is for 200 to 240 volts only, not for a 120 volt "
                    "outlet. This build has the 600 watt Platinum, which takes anything from 100 to "
                    "240 volts. It has two of them, which the warm rooms would also ask for."
                ),
                standard=(
                    "The outlet is 120 V. The 700 W Titanium is \"200-240V ONLY, not for 100-120V "
                    "outlet\" on Dell's product page, so this closet takes the 600 W Platinum "
                    "(100-240 Vac). Two are fitted, which also satisfies the A3/A4 list's \"Two PSUs "
                    "are required in redundant mode\"."
                ),
                expert="120 V outlet: 600 W MM accepted; 700 W HLAC would be refused. 2 PSUs.",
            ),
            camera=frame("psus", "idrac", "lom"),
            region_ids=["psus"],
            layer_reveal=_JUDGED,
            trace_cursor=outlet_i,
            duration_ms=26_000,
        ),
        TourStep(
            id="noon",
            title="Noon: the air conditioner trips",
            script=L(
                novice=(
                    f"Months later, at noon on a hot day, the closet's air conditioner trips. The "
                    f"room starts at {ROOM.start_c:.0f} °C and warms by about "
                    f"{ROOM.initial_gradient_c_per_h:.1f} °C an hour at first, heading for "
                    f"{ROOM.settles_c:.0f} °C. These closet numbers are made up for the lesson, and "
                    f"the page says so; Dell publishes no power figure for this server."
                ),
                standard=(
                    f"Noon: cooling stops. The illustrative closet ({ROOM.c_j_per_k / 1000:.0f} kJ/K, "
                    f"{ROOM.ua_w_per_k:g} W/K, {ROOM.it_watts:.0f} W of IT) starts at "
                    f"{ROOM.start_c:.0f} °C, rises {ROOM.initial_gradient_c_per_h:.1f} °C in the first "
                    f"hour's rate and heads for {ROOM.settles_c:.1f} °C. The constants are "
                    f"illustrative; the order of the crossings is not."
                ),
                expert=f"t=0, T0 {ROOM.start_c:.0f} °C, tau {ROOM.tau_s / 3600:.2f} h, T_inf {ROOM.settles_c:.1f} °C. Illustrative.",
            ),
            camera=frame("fans", "drives", "psus"),
            region_ids=["fans", "drives"],
            layer_reveal=_JUDGED,
            trace_cursor=noon_i,
            duration_ms=26_000,
        ),
        TourStep(
            id="out-of-its-rating",
            title="Out of its rating",
            script=L(
                novice=(
                    f"After {trace[a2_i].hours_since_cooling_stopped:.2f} hours the closet passes "
                    f"35 °C. This build was only allowed up to 35 °C, so from here on it is running "
                    f"outside its rating. That is all the time it gave whoever has to come and fix "
                    f"the air conditioner."
                ),
                standard=(
                    f"At {trace[a2_i].hours_since_cooling_stopped:.2f} h the closet passes 35 °C, the "
                    f"build's own A2 ceiling (closed form {a2h:.2f} h). The server is now outside its "
                    f"rating: that was its ride-through."
                ),
                expert=f"A2 crossed at {trace[a2_i].hours_since_cooling_stopped:.2f} h (closed form {a2h:.2f} h).",
            ),
            camera=frame("cpu", "heatsink", "boss", "fans"),
            region_ids=["cpu", "heatsink", "boss"],
            layer_reveal=_JUDGED,
            trace_cursor=a2_i,
            duration_ms=24_000,
        ),
        TourStep(
            id="what-the-warm-room-would-have-bought",
            title="What the warm room would have bought",
            script=L(
                novice=(
                    f"The closet passes 40 °C after {trace[a3_i].hours_since_cooling_stopped:.2f} "
                    f"hours. A build with an 80 watt processor and no boot card would have been "
                    f"allowed up to 40 or even 45 °C, and stayed inside its rating until about "
                    f"{a3h:.1f} or {a4h:.1f} hours. That extra time was decided on the order form. "
                    f"Try it on the first page: change the processor and the boot card, and watch "
                    f"the class come back."
                ),
                standard=(
                    f"The A3 ceiling falls at {trace[a3_i].hours_since_cooling_stopped:.2f} h and A4's "
                    f"at about {a4h:.1f} h. An 80 W processor with the riser instead of the BOSS-N1 "
                    f"would have kept A4: {a4h - a2h:.1f} h more inside its rating in this closet. "
                    f"The ride-through was bought on the configurator."
                ),
                expert=f"A3 {a3h:.2f} h, A4 {a4h:.2f} h vs A2 {a2h:.2f} h. 80 W + riser keeps A4.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_BOX,
            trace_cursor=a3_i,
            duration_ms=30_000,
        ),
    ]

    return Tour(
        id="poweredge-r360-tour",
        title="An R360 in a closet: the room decides what goes in the box",
        intro=L(
            novice=(
                "A guided walk through one order for a small server that lives in an office "
                "cupboard, and through the afternoon the cupboard's air conditioner fails. Watch, "
                "or pause and click anything to look closer."
            ),
            standard=(
                "A narrated walk through one R360 build, from Dell's room rules to an afternoon "
                "without cooling. Watch it play, or pause and explore."
            ),
            expert="Narrated build-to-afternoon walk-through. Pause to explore.",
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
