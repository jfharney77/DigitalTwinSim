"""The narrated tour of the Alienware Area-51 desktop — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that move a camera over the case's airflow map, peel it from what you can
see from outside (the filters and the rear vents) through the fans to the
parts that make the heat, pin the trace at the moments that carry the story,
and narrate each one. The frontend player owns the clock; nothing here knows
about time, IO or the web (AST-checked in ``tests/test_tour.py``, the same
rule as ``engine.py``).

The signature beat is ``every-fan-blows-in``: the graphics card is at its
limit, seven fans are pushing air in, none is pulling it out, and intake
equals exhaust. Every claim the scripts make is one the engine, the anatomy
or the tests already make; each beat's ``trace_cursor`` is the step whose
description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy:

    0  what you see from outside: the filters and the rear vents
    1  what moves the air: the fan banks and the radiator
    2  what makes the heat: processor, memory, board, card, supply
"""

from __future__ import annotations

from twinkit.tour import (
    TourChoice,
    TourQuestion,
    CameraTarget,
    Tour,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import TowerAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "every-fan-blows-in"

_OUTSIDE = 0
_MOVERS = 1
_HEAT = 2


def layer_map(anatomy: TowerAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"filter", "vent"}:
            layers[region.id] = _OUTSIDE
        elif region.kind in {"fan", "radiator"}:
            layers[region.id] = _MOVERS
        else:
            layers[region.id] = _HEAT
    return layers


def build_tour(anatomy: TowerAnatomy) -> Tour:
    """The Area-51 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    fans = [r.id for r in anatomy.regions if r.kind == "fan"]
    filters = [r.id for r in anatomy.regions if r.kind == "filter"]
    vents = [r.id for r in anatomy.regions if r.kind == "vent"]

    steps = [
        TourStep(
            id="a-case-seen-from-the-side",
            title="A case, drawn by where its air goes",
            script=L(
                novice=(
                    "This is the Alienware Area-51, a very large gaming "
                    "computer, seen from the side with its front on the "
                    "left. It is a map, not a photograph, and it is drawn "
                    "by where the air goes. A machine like this turns "
                    "hundreds of watts of electricity into heat, and air "
                    "is what carries the heat away. So the question for "
                    "this tour is simple. Where does the air come in, and "
                    "where does it go out? The machine is off, and nothing "
                    "is moving."
                ),
                standard=(
                    "The Alienware Area-51 desktop in side elevation, "
                    "front at the left, drawn as an airflow map. Three "
                    "faces carry filters and fans: front, top and bottom. "
                    "The fourth, the rear, carries two vents. In between "
                    "are the heat sources: a Ryzen 7 9850X3D under a "
                    "liquid cooler and a GeForce RTX 5090. The question "
                    "is where the air enters and where it leaves. It is "
                    "off, and every flow is zero."
                ),
                expert=(
                    "Area-51 airflow map, side elevation, front left. "
                    "Three intake faces, one passive rear face. Off."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="three-ways-in",
            title="Three ways in, each through a filter",
            script=L(
                novice=(
                    "The power button. Seven fans begin to turn: two big "
                    "ones at the front, two in the floor, and three under "
                    "the lid. Every one of them pulls air from the room "
                    "and pushes it into the case, and every one sits "
                    "behind a dust filter that slides out for cleaning. "
                    "The case is built to be nearly airtight, so the air "
                    "being pushed in raises the pressure inside by a tiny "
                    "amount. That small push is about to do a fan's job."
                ),
                standard=(
                    "Power on. Three banks start: two 180 mm fans at the "
                    "front, two 140 mm in the floor, three 120 mm in the "
                    "roof. All seven are intakes, each bank behind a "
                    "removable filter. At about 30% they bring in 66 + 42 "
                    "+ 36 = 144 cubic feet per minute, an illustrative "
                    "figure, since Dell publishes none. Dell seals the "
                    "chassis against leakage, so that intake raises the "
                    "inside about 1.4 pascals above the room."
                ),
                expert=(
                    "Spin-up: 2x180 front, 2x140 bottom, 3x120 top, all "
                    "in, all filtered. 144 CFM, ~1.4 Pa (illustrative)."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=filters + fans,
            layer_reveal=_MOVERS,
            trace_cursor=1,
            duration_ms=30_000,
        ),
        TourStep(
            id="no-fan-at-the-back",
            title="No fan at the back",
            script=L(
                novice=(
                    "Here is the back of the case. Nearly every other "
                    "tower computer has a fan here blowing warm air out. "
                    "This one has open grilles and nothing behind them. "
                    "The air leaves anyway, because the inside is at a "
                    "higher pressure than the room and air always moves "
                    "from higher pressure to lower. The same push works on "
                    "every small gap in the case, so those gaps leak "
                    "outward too. No dusty air can creep in through them. "
                    "The only way in is through a filter."
                ),
                standard=(
                    "The rear face: a main vent and the vented slot "
                    "covers, and no fan. The machine is idling at its "
                    "lowest airflow, 120 CFM, and the pressure inside is "
                    "about 1 Pa above the room. That is small and it is "
                    "positive, and the sign depends only on which way the "
                    "fans face. Positive pressure pushes the 120 CFM out "
                    "here, and it makes every unsealed gap leak outward, "
                    "so unfiltered intake is zero. A reviewer who fitted "
                    "a fan in this vent measured no major difference."
                ),
                expert=(
                    "Rear: passive vents only. Idle 120 CFM, ~1 Pa, sign "
                    "set by fan directions. Leaks outward; unfiltered in "
                    "= 0."
                ),
            ),
            camera=frame(*vents, "cpu", pad=3.0),
            region_ids=vents,
            layer_reveal=_MOVERS,
            trace_cursor=3,
            duration_ms=32_000,
        ),
        TourStep(
            id="the-radiator-breathes-in",
            title="The radiator breathes in",
            script=L(
                novice=(
                    "A game starts loading, and the processor works hard "
                    "first. Its heat goes into a liquid, and a pump "
                    "carries the liquid up to this radiator under the "
                    "lid. In most computers the fans on a radiator like "
                    "this blow the heat straight out of the top. These "
                    "blow inward. Fresh room air comes down through the "
                    "radiator, picks up the processor's heat, and joins "
                    "the rest of the air inside. The radiator always gets "
                    "the coolest air there is. The heat then has to leave "
                    "by the back, like everything else."
                ),
                standard=(
                    "A game loads and the processor draws up to 162 W, "
                    "AMD's socket limit for a 120 W part. The liquid "
                    "cooler moves that heat to the 360 mm radiator in the "
                    "roof. A roof radiator is normally an exhaust. This "
                    "one is an intake: its three fans push room air down "
                    "through the fins and into the case. The fins see "
                    "room-temperature air, and the processor's heat is "
                    "released inside, to be carried out of the rear with "
                    "the rest. Fans are at 40%: 192 CFM."
                ),
                expert=(
                    "Load: CPU 162 W PPT to an intake roof radiator. "
                    "Coolest air to the fins; heat dumped in-case. 192 "
                    "CFM."
                ),
            ),
            camera=frame("filter-top", "fans-top", "radiator", "cpu"),
            region_ids=["filter-top", "fans-top", "radiator", "cpu"],
            layer_reveal=_HEAT,
            trace_cursor=4,
            duration_ms=32_000,
        ),
        TourStep(
            id="the-card-gets-first-air",
            title="The card gets first air",
            script=L(
                novice=(
                    "Now the game is running and the graphics card is the "
                    "hardest-working part, climbing towards its limit. It "
                    "makes more heat than everything else in the case put "
                    "together. So it gets its own supply of air. Two fans "
                    "in the floor sit right under it and blow room air "
                    "straight up at it, air that has not passed any other "
                    "warm part first. The warmed air then drifts to the "
                    "back and out through the grilles beside the card."
                ),
                standard=(
                    "The card ramps to about 400 W on its way to 575. It "
                    "is the largest heat source by a wide margin, and the "
                    "floor fans are placed for it: two 140 mm intakes "
                    "sending filtered room air up to the card before that "
                    "air has met anything else. The fans reach 50%, 240 "
                    "CFM, and the pressure rises to 4 Pa, because flow "
                    "through a fixed opening goes with the square root of "
                    "the pressure across it."
                ),
                expert=(
                    "GPU ramp ~400 W. Bottom 2x140 feed the card "
                    "directly. 240 CFM, 4 Pa (dP ~ Q squared)."
                ),
            ),
            camera=frame("filter-bottom", "fans-bottom", "gpu", "slot-vent"),
            region_ids=["filter-bottom", "fans-bottom", "gpu", "slot-vent"],
            layer_reveal=_HEAT,
            trace_cursor=5,
            duration_ms=30_000,
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer (spec 29).
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "In a moment the graphics card reaches its full "
                        "power and the fans speed up again. Seven fans "
                        "will be blowing air into the case and not one "
                        "fan will be pulling air out. What do you think "
                        "happens to the air that has to leave?"
                    ),
                    standard=(
                        "The card is about to reach its peak with seven "
                        "fans blowing in and none pulling out. What does "
                        "the exhaust do at the peak?"
                    ),
                    expert=(
                        "Peak load, seven intakes, zero exhaust fans. "
                        "Exhaust flow?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "Less air gets out than comes in, so hot air "
                            "builds up inside the case, and that is the "
                            "moment a fan at the back would be needed"
                        ),
                        standard=(
                            "It falls behind the intake, and hot air "
                            "builds up in the case until an exhaust fan "
                            "is added"
                        ),
                        expert=(
                            "Exhaust lags intake; heat accumulates"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "Exactly as much air leaves as comes in, 288 "
                            "CFM each way, and it leaves through the two "
                            "openings at the back that have no fan"
                        ),
                        standard=(
                            "It equals the intake: 288 CFM in and 288 CFM "
                            "out through the two fanless rear vents"
                        ),
                        expert=(
                            "Equal to intake: 288 CFM via the fanless "
                            "vents"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "It keeps up only because the hard-working "
                            "graphics card sucks extra air in through "
                            "gaps in the case, air that has not been "
                            "through a filter"
                        ),
                        standard=(
                            "It keeps up only because the card's own fans "
                            "pull extra, unfiltered air in through the "
                            "gaps"
                        ),
                        expert=(
                            "Balanced by unfiltered inflow at the gaps"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "Air cannot pile up in a box, so what goes in "
                        "must come out. At the peak the three groups of "
                        "fans bring in 132 + 84 + 72 = 288 CFM, all of it "
                        "through filters. 230 CFM leaves through the rear "
                        "vent and 58 through the slot vents, which is 288 "
                        "CFM again, and neither opening has a fan behind "
                        "it. The count of fans blowing out is 0. No air "
                        "sneaks in unfiltered either, because the inside "
                        "is 5.8 Pa above the room, and that pushes air "
                        "outward through every gap."
                    ),
                    standard=(
                        "The ledger reads as it did at idle. Intake is "
                        "132 + 84 + 72 = 288 CFM through three filters, "
                        "and exhaust is 230 CFM through the rear vent and "
                        "58 through the slot vents, 288 CFM, with no fan "
                        "behind either. Exhaust fans: 0. Unfiltered "
                        "intake: 0, because 5.8 Pa of positive pressure "
                        "makes every leak an outward one."
                    ),
                    expert=(
                        "288 CFM in (132 + 84 + 72), 288 out (230 rear, "
                        "58 slot), exhaust fans 0, unfiltered 0 at 5.8 Pa "
                        "positive."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Every fan blows in",
            script=L(
                novice=(
                    "This is the moment the whole design is built for. "
                    "The graphics card is at its limit, and the machine "
                    "is making 770 watts of heat, like a small electric "
                    "heater in a box. Seven fans are pushing 288 cubic "
                    "feet of air into the case every minute, all of it "
                    "through filters. Exactly 288 cubic feet a minute "
                    "leave through the back, pushed by nothing but the "
                    "slightly higher pressure inside. The number of fans "
                    "blowing out is 0. The amount of air getting in "
                    "without being filtered is 0. Dell says this layout "
                    "moves more air more quietly than its earlier "
                    "desktops; that is Dell's claim, and the counting "
                    "here is ours."
                ),
                standard=(
                    "Peak: 575 W from the card, 770 W in all. The ledger "
                    "reads as it did at idle. Intake is 132 + 84 + 72 = "
                    "288 CFM through three filters. Exhaust is 230 CFM "
                    "through the rear vent and 58 through the slot vents, "
                    "288 CFM, with no fan behind either. Exhaust fans: 0, "
                    "counted from the fan table. Unfiltered intake: 0, "
                    "because 5.8 Pa of positive pressure makes every leak "
                    "an outward one. Dell claims 25% more airflow, up to "
                    "13% cooler and 45% quieter than its previous Aurora "
                    "desktops. Those are Dell's figures; the flows here "
                    "are illustrative, and the balance is what the twin "
                    "asserts."
                ),
                expert=(
                    "Peak 770 W: 288 CFM in = 288 out (230 + 58), 0 "
                    "exhaust fans, 0 unfiltered, 5.8 Pa. Dell's 25/13/45% "
                    "are vendor claims."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=filters + fans + vents + ["gpu", "cpu", "radiator"],
            layer_reveal=_HEAT,
            trace_cursor=6,
            duration_ms=40_000,
        ),
        TourStep(
            id="minutes-not-seconds",
            title="The session is the test",
            script=L(
                novice=(
                    "The game goes on for hours. The heat stays the same, "
                    "but the liquid, the metal and the case itself take "
                    "many minutes to warm right through, and as they warm "
                    "the fans are told to speed up. They settle at about "
                    "four fifths of full speed, moving 384 cubic feet of "
                    "air a minute in and the same amount out. More air "
                    "carrying the same heat means the air leaving the "
                    "back is a little cooler than before. This long, "
                    "steady stretch is the real test of a cooling design, "
                    "and it is the longest stage in the story."
                ),
                standard=(
                    "Heat soak. The load holds at 770 W while the "
                    "coolant, the fins and the chassis take tens of "
                    "minutes to reach steady temperatures. Fan curves "
                    "follow temperature, so speed keeps rising after the "
                    "heat has levelled and settles near 80%: 384 CFM in "
                    "and out at 10.2 Pa, the highest pressure of the "
                    "trace. The exhaust rise falls to 3.5 K. With no fan "
                    "pulling at the rear, those ten pascals are all that "
                    "drives the air past the card, which is why the "
                    "chassis has to be sealed."
                ),
                expert=(
                    "Soak: 770 W steady, fans ~80%, 384 CFM, 10.2 Pa, dT "
                    "3.5 K. Longest stage. Seal is load-bearing."
                ),
            ),
            camera=frame("radiator", "cpu", "gpu", "rear-vent", "slot-vent"),
            region_ids=["radiator", "cpu", "gpu", "rear-vent", "slot-vent"],
            layer_reveal=_HEAT,
            trace_cursor=7,
            duration_ms=32_000,
        ),
        TourStep(
            id="what-the-filters-pay",
            title="What it costs: three filters to clean",
            script=L(
                novice=(
                    "The game ends and the fans run on for a while to "
                    "clear the stored heat. Look back over the whole "
                    "story. The fans sped up and slowed down, and the "
                    "heat rose and fell, but the air always came in on "
                    "three sides through filters and always left at the "
                    "back, and no fan ever blew out. There is a price. "
                    "All the dust the room has to offer now lands on "
                    "three filters, and somebody has to pull them out "
                    "and wash them. That is the bargain this case makes."
                ),
                standard=(
                    "Run-on at 40%, 192 CFM. Across the trace the fans "
                    "ranged from 25% to 80% and the heat from 40 W to "
                    "770 W; intake equalled exhaust on every step, the "
                    "pressure never changed sign, and exhaust fans and "
                    "unfiltered intake stayed at zero. The cost is "
                    "maintenance: the three filters collect everything "
                    "and need cleaning. For the opposite extreme see the "
                    "PowerEdge XR9700 twin, which admits no outside air "
                    "at all."
                ),
                expert=(
                    "Run-on. In = out throughout, dP > 0, 0 exhaust "
                    "fans, 0 unfiltered. Cost: filter maintenance."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=8,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="alienware-area-51-tour",
        title="Inside an Area-51, following the air",
        intro=L(
            novice=(
                "A guided walk through the case as it starts up and runs a "
                "long game, following the air at every step. Sit back and "
                "watch, or pause and click anything to look closer; the "
                "tour waits for you."
            ),
            standard=(
                "A narrated walk through the Area-51's airflow, from the "
                "power button to a heat-soaked session. Watch it play, or "
                "pause and explore; Resume tour brings the camera back."
            ),
            expert="Narrated airflow walk-through. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: TowerAnatomy) -> TourResponse:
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
