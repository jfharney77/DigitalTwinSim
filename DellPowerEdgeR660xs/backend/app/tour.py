"""The narrated tour of the Dell PowerEdge R660xs: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour` of seven beats
over the default build (8 x 2.5-inch SAS3 at 150 W, rated to A3). The camera
moves from the inlet to the processors the tables rate, and the trace cursor
climbs with it. The signature beat is ``altitude-erases-the-class``: at
3,000 m the A2 and A3 lines meet, and the A3 rating buys nothing. Every
number the scripts quote is read from ``simulate()``.

Layers ride with the tour rather than on the anatomy:

    0  the box: drives, fans, risers, supplies, network, management
    1  what the tables rate: the processors and their memory
"""

from __future__ import annotations

from twinkit.tour import CameraTarget, Tour, TourResponse, TourSource, TourStep, camera_around, whole_map

from .engine import simulate
from .leveling import L
from .models import ServerAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "altitude-erases-the-class"

_BOX = 0
_RATED = 1


def layer_map(anatomy: ServerAnatomy) -> dict[str, int]:
    return {r.id: _RATED if r.kind in {"cpu", "dimm"} else _BOX for r in anatomy.regions}


def build_tour(anatomy: ServerAnatomy) -> Tour:
    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    trace = simulate()
    sea = next(i for i, s in enumerate(trace) if s.phase == "sea-level")
    mid = next(i for i, s in enumerate(trace) if s.altitude_m == 1600)
    meet = next(i for i, s in enumerate(trace) if s.phase == "crossing" and s.label.startswith("A2 meets A3"))
    top = len(trace) - 1
    s_sea, s_mid, s_meet, s_top = trace[sea], trace[mid], trace[meet], trace[top]

    steps = [
        TourStep(
            id="a-thin-server",
            title="A 1U server with a warm-room rating",
            script=L(
                novice=(
                    "This is the Dell PowerEdge R660xs seen from above, front at the bottom and back at "
                    "the top. It is a thin two-processor server sold on price. Some of its builds carry a "
                    "warm-room rating, and this tour asks what that rating is worth, depending on how high "
                    "above the sea the server lives."
                ),
                standard=(
                    "The R660xs, a 1U two-socket Xeon server, as a block map. Dell rates some builds for "
                    "ASHRAE A3 or A4. This tour carries one A3 build from sea level to 3,048 m and asks what "
                    "the rating is worth on the way."
                ),
                expert="R660xs block map; one A3 build, 0 → 3,048 m.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_BOX,
            trace_cursor=0,
            duration_ms=22_000,
        ),
        TourStep(
            id="the-air-at-the-front",
            title="The class is the air at the front",
            script=L(
                novice=(
                    "Room air comes in at the front, past the drives, and the fan wall pulls it through. "
                    "Dell's classes are limits on that air: up to 35 °C for A2, 40 °C for A3 and 45 °C for "
                    "A4, as long as the room is no more than 900 metres above sea level."
                ),
                standard=(
                    "Air enters at the drive cage. The class limits apply to it: A2 35 °C, A3 40 °C, A4 "
                    "45 °C at or below 900 m (manual Tables 1 to 3)."
                ),
                expert="Inlet limits 35/40/45 °C at ≤ 900 m.",
            ),
            camera=frame("drives", "fans"),
            region_ids=["drives", "fans"],
            layer_reveal=_BOX,
            trace_cursor=0,
            duration_ms=22_000,
        ),
        TourStep(
            id="what-buys-the-class",
            title="What buys the class",
            script=L(
                novice=(
                    "Which class a build may claim depends on what is at the front and how hot the "
                    "processors run. With eight 2.5-inch drives, processors of 150 watts or less keep "
                    "class A3. One step up, at 165 watts, the build is held to A2."
                ),
                standard=(
                    "With a backplane, the A3 list allows processors up to 150 W; at 165 W the 8 x 2.5-inch "
                    "SAS3 build is A2 only (Table 1: 40 °C to 35 °C). This build is 150 W: rated to A3."
                ),
                expert="8x2.5 SAS3: ≤ 150 W → A3; 165 W → A2.",
            ),
            camera=frame("cpu1", "cpu2", "drives"),
            region_ids=["cpu1", "cpu2", "drives"],
            layer_reveal=_RATED,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="five-degrees-at-sea-level",
            title="Five degrees at sea level",
            script=L(
                novice=(
                    f"At sea level the A3 rating means this server may run in a room "
                    f"{s_sea.extended_rating_worth_c:.0f} degrees warmer than the 165 watt build. That is "
                    f"what the cooler processors bought."
                ),
                standard=(
                    f"At sea level the build's ceiling is {s_sea.build_ceiling_c:.1f} °C, the 165 W build's "
                    f"{s_sea.next_tdp_ceiling_c:.1f} °C: A3 is worth {s_sea.extended_rating_worth_c:.1f} °C."
                ),
                expert=f"0 m: {s_sea.build_ceiling_c:.1f} vs {s_sea.next_tdp_ceiling_c:.1f} °C.",
            ),
            camera=frame("cpu1", "cpu2"),
            region_ids=["cpu1", "cpu2"],
            layer_reveal=_RATED,
            trace_cursor=sea,
            duration_ms=20_000,
        ),
        TourStep(
            id="denver",
            title="At 1,600 m",
            script=L(
                novice=(
                    f"Now the server is 1,600 metres up, about the height of Denver. The air is thinner and "
                    f"cools less, so Dell lowers every limit, and the warm classes faster. The A3 rating "
                    f"is now worth {s_mid.extended_rating_worth_c:.2f} degrees."
                ),
                standard=(
                    f"At 1,600 m A2 is {s_mid.ceiling_a2_c:.2f} °C and A3 {s_mid.ceiling_a3_c:.2f} °C: the A3 "
                    f"rating is worth {s_mid.extended_rating_worth_c:.2f} °C."
                ),
                expert=f"1,600 m: {s_mid.ceiling_a2_c:.2f}/{s_mid.ceiling_a3_c:.2f}; worth {s_mid.extended_rating_worth_c:.2f}.",
            ),
            camera=frame("cpu1", "cpu2", "fans"),
            region_ids=["cpu1", "cpu2", "fans"],
            layer_reveal=_RATED,
            trace_cursor=mid,
            duration_ms=22_000,
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Altitude erases the class",
            script=L(
                novice=(
                    f"At {s_meet.altitude_m:,.0f} metres the A2 and A3 limits are the same number, "
                    f"{s_meet.ceiling_a2_c:.2f} °C. Dell took one degree off A3 for every 175 metres and off "
                    f"A2 for every 300, and the five degrees between them are used up. The A3 rating this "
                    f"build paid for, with its smaller processors, is worth nothing here."
                ),
                standard=(
                    f"At {s_meet.altitude_m:,.0f} m the A2 and A3 lines meet at {s_meet.ceiling_a2_c:.2f} °C: "
                    f"5 °C closed at 1/175 − 1/300 °C per metre over 2,100 m. The A3 rating is worth "
                    f"{s_meet.extended_rating_worth_c:.2f} °C."
                ),
                expert=f"A2 = A3 at {s_meet.altitude_m:,.0f} m ({s_meet.ceiling_a2_c:.2f} °C); worth {s_meet.extended_rating_worth_c:.2f}.",
            ),
            camera=frame("cpu1", "cpu2", "fans"),
            region_ids=["cpu1", "cpu2", "fans"],
            layer_reveal=_RATED,
            trace_cursor=meet,
            duration_ms=28_000,
        ),
        TourStep(
            id="the-top-of-the-range",
            title="The top of the range",
            script=L(
                novice=(
                    f"At 3,048 metres, the highest Dell supports, the three limits are "
                    f"{s_top.ceiling_a2_c:.2f}, {s_top.ceiling_a3_c:.2f} and {s_top.ceiling_a4_c:.2f} °C. "
                    f"A3 has even dropped below A2. Up here every build of this server lives under the "
                    f"same limit, whatever class it was sold with."
                ),
                standard=(
                    f"At 3,048 m: A2 {s_top.ceiling_a2_c:.2f}, A3 {s_top.ceiling_a3_c:.2f}, A4 "
                    f"{s_top.ceiling_a4_c:.2f} °C, {s_top.class_spread_c:.2f} °C apart. The build keeps A2's "
                    f"line, {s_top.build_ceiling_c:.2f} °C."
                ),
                expert=f"3,048 m: spread {s_top.class_spread_c:.2f} °C; build {s_top.build_ceiling_c:.2f}.",
            ),
            camera=whole_map(anatomy),
            region_ids=["cpu1", "cpu2", "fans", "drives"],
            layer_reveal=_BOX,
            trace_cursor=top,
            duration_ms=22_000,
        ),
    ]

    return Tour(
        id="poweredge-r660xs-tour",
        title="An R660xs up a mountain: altitude erases the class",
        intro=L(
            novice=(
                "A guided walk that carries one server from the coast to 3,048 metres and watches its "
                "warm-room rating lose its value. Watch, or pause and click anything to look closer."
            ),
            standard="A narrated climb of one A3 build from 0 to 3,048 m. Watch it play, or pause and explore.",
            expert="Narrated climb. Pause to explore.",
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
