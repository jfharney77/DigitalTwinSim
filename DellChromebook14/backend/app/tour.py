"""The narrated tour of the Dell Chromebook 14 and its cart: pure data.

It plays the default scenario (a new pack, an ordinary school day,
ExpressCharge on all 30). The signature beat is
``one-circuit-thirty-chargers``, on the first step in the cart, where 30
chargers meet one circuit. Layers: 0 the room and the parts you could point
at, 1 the parts inside the laptop.
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget, Tour, TourChoice, TourQuestion, TourResponse, TourSource,
    TourStep, camera_around, whole_map,
)

from .leveling import L
from .models import LaptopAnatomy

#: The step the tests pin.
SIGNATURE_STEP_ID = "one-circuit-thirty-chargers"

#: Trace steps of the default scenario the tour stands on.
_FIRST_LESSON = 0
_CALL = 8
_END_OF_DAY = 31
_FIRST_CHARGE = 32
_ALL_FULL = 38

_OUTER = 0
_BOARD = 1


def layer_map(anatomy: LaptopAnatomy) -> dict[str, int]:
    inner = {"soc", "memory", "storage", "wireless", "io"}
    return {
        r.id: _BOARD if r.kind in inner or r.id == "charger" else _OUTER
        for r in anatomy.regions
    }


def build_tour(anatomy: LaptopAnatomy) -> Tour:
    def frame(*ids: str, pad: float = 3.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="a-class-set",
            title="A laptop bought thirty at a time",
            script=L(
                novice=(
                    "This is a laptop Dell makes for schools, the Dell "
                    "Chromebook 14. A school buys a class set of thirty and "
                    "keeps them in a cart that charges them. So the drawing "
                    "has two parts. On the left are the wall socket and the "
                    "cart. On the right is one laptop, opened up. The big "
                    "block at the bottom is its battery, which holds 45 "
                    "watt-hours."
                ),
                standard=(
                    "The Dell Chromebook 14, model CC14260, drawn with the "
                    "room it lives in: one wall circuit, a 30-slot cart, and "
                    "one laptop opened up. Dell's page gives a 45 Wh pack, a "
                    "65 W USB-C adapter and a 6 W processor."
                ),
                expert="CC14260 with its cart and circuit. 45 Wh, 65 W, 6 W (Dell).",
            ),
            camera=whole_map(anatomy), region_ids=["battery"], layer_reveal=_OUTER,
            trace_cursor=_FIRST_LESSON, duration_ms=24_000,
        ),
        TourStep(
            id="six-watts-and-a-panel",
            title="A six-watt processor and a screen",
            script=L(
                novice=(
                    "Inside, the processor is a small one that uses about 6 "
                    "watts when it is busy. The screen's backlight is the "
                    "other big user of power. Dell does not say how long "
                    "the battery lasts, so this twin has to guess what a "
                    "lesson costs. Here the class is on a video call, the "
                    "hungriest part of the day, guessed at 8 watts."
                ),
                standard=(
                    "The Intel N150 is a 6 W part, and the 14-inch panel is "
                    "the other large load. Dell publishes no battery life "
                    "for this model, so every watt of the day is the twin's "
                    "estimate: 5.5 W browsing, 8 W on a call, 4 W reading, "
                    "0.3 W asleep."
                ),
                expert="N150 6 W. Loads estimated: 5.5, 8, 4 and 0.3 W.",
            ),
            camera=frame("soc", "memory", "wifi", "panel"),
            region_ids=["soc", "wifi", "panel"], layer_reveal=_BOARD,
            trace_cursor=_CALL, duration_ms=26_000,
        ),
        TourStep(
            id="the-day-in-watt-hours",
            title="The day in watt-hours",
            script=L(
                novice=(
                    "The school day is over. Two hours of browsing, an hour "
                    "on a call, two hours of reading and three hours with "
                    "the lid shut used 27.9 watt-hours. The battery started "
                    "with 45, so 17.1 are left, which is 38 percent. A "
                    "battery worn to four fifths of its size would have "
                    "22.5 percent left after the same day."
                ),
                standard=(
                    "End of the day. Eight hours, five of them with the "
                    "screen on, drew 27.9 Wh and left 17.1 Wh, 38 percent. "
                    "At 80 percent health the same day leaves 8.1 Wh, 22.5 "
                    "percent. Drawn plus left is the full pack on every "
                    "step."
                ),
                expert="27.9 Wh drawn, 17.1 Wh (38%) left; 22.5% at SOH 80.",
            ),
            camera=frame("battery", "charger"), region_ids=["battery"],
            layer_reveal=_BOARD, trace_cursor=_END_OF_DAY, duration_ms=26_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "All thirty laptops now go into the cart and fast "
                        "charge together from one ordinary wall socket. "
                        "What happens?"
                    ),
                    standard="Thirty laptops on ExpressCharge at once, one 120 V, 15 A circuit. Does it carry them?",
                    expert="30 x ExpressCharge on 120 V, 15 A at 80%?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice="The socket cannot cope and the power goes off",
                        standard="No: the breaker opens",
                        expert="Trips",
                    ), correct=False),
                    TourChoice(text=L(
                        novice="The socket carries all thirty, with a little room",
                        standard="Yes, with about 180 W to spare",
                        expert="Fits, 177 W spare",
                    ), correct=True),
                    TourChoice(text=L(
                        novice="Only if the cart charges half of them at a time",
                        standard="Only in two banks of 15",
                        expert="Only as 2 x 15",
                    ), correct=False),
                ],
                explanation=L(
                    novice=(
                        "It carries them. Thirty laptops take 1,263 watts "
                        "and the socket can supply 1,440 steadily."
                    ),
                    standard="1,263 W of 1,440 W: it fits, and up to 34 laptops would.",
                    expert="1,263 W < 1,440 W; 34 max.",
                ),
            ),
        ),
        TourStep(
            id="one-circuit-thirty-chargers",
            title="One circuit, thirty chargers",
            script=L(
                novice=(
                    "All thirty laptops are in the cart and charging at "
                    "once. Dell's fast charging puts 36 watts into each "
                    "battery. Some is lost as warmth, so each laptop takes "
                    "about 42 watts from the wall, and thirty take 1,263 W. "
                    "An ordinary American wall circuit should carry no "
                    "more than 1,440 W for long. So one socket charges the "
                    "class. No single laptop decides this. The shared "
                    "circuit does."
                ),
                standard=(
                    "The cart charges all 30 on ExpressCharge. Dell's 80 "
                    "percent in about an hour is 36 W into each 45 Wh pack; "
                    "at an estimated 95 and 90 percent efficiency that is "
                    "42.1 W at the wall, and 30 of them draw 1,263 W. The "
                    "circuit's 80 percent figure is 1,440 W, so the whole "
                    "class charges at once. The limit belongs to the room, "
                    "not to any laptop."
                ),
                expert="Express: 36 W/pack, 42.1 W wall, x30 = 1,263 W < 1,440 W.",
            ),
            camera=frame("outlet", "cart-strip", "bank-a", "bank-b", "adapter", "usbc", "charger"),
            region_ids=["outlet", "cart-strip", "bank-a", "bank-b", "adapter"],
            layer_reveal=_BOARD, trace_cursor=_FIRST_CHARGE, duration_ms=30_000,
        ),
        TourStep(
            id="boost-is-a-twenty-minute-problem",
            title="Boost is a twenty-minute problem",
            script=L(
                novice=(
                    "Dell also has a faster mode called Boost. Thirty "
                    "laptops on Boost would take 1,658 watts, more than the "
                    "1,440 the circuit should carry steadily. But Boost "
                    "only works on a battery under about a third full, so "
                    "it lasts twenty minutes at most, and after this day "
                    "the batteries are too full for it to run at all. It "
                    "saves about six minutes. The other scenarios on the "
                    "main page show it."
                ),
                standard=(
                    "On Boost each laptop would take 55.3 W and the cart "
                    "1,658 W, 13.8 A: over the 80 percent figure, under the "
                    "breaker's 15 A. Boost covers only the first 35 "
                    "percent, so that lasts 20 minutes at most, and today's "
                    "packs came back at 38 percent. It saves about six "
                    "minutes a pack. Two banks of 15 stay under the limit "
                    "and take twice as long."
                ),
                expert="Boost x30 = 1,658 W (13.8 A), <= 20 min, below 35% only; saves <= 6.25 min.",
            ),
            camera=frame("outlet", "cart-strip", "bank-a", "bank-b"),
            region_ids=["outlet", "cart-strip"], layer_reveal=_BOARD,
            trace_cursor=_FIRST_CHARGE, duration_ms=30_000,
        ),
        TourStep(
            id="full-again",
            title="Full again, and what it took",
            script=L(
                novice=(
                    "An hour and a half after plugging in, every battery is "
                    "full. The cart took about one kilowatt-hour from the "
                    "wall. About one "
                    "part in seven of that became warmth and never reached "
                    "a battery. To plan a classroom, count the watt-hours "
                    "for the day and the watts for the socket."
                ),
                standard=(
                    "Ninety minutes after plugging in, all 30 packs are "
                    "full. The wall supplied 979 Wh and the packs took in "
                    "837 Wh, which is 30 times the 27.9 Wh the day used. "
                    "Size the day in watt-hours and the cart in watts."
                ),
                expert="All full at 90 min; 979 Wh wall, 837 Wh stored.",
            ),
            camera=whole_map(anatomy), region_ids=["battery", "outlet"],
            layer_reveal=_OUTER, trace_cursor=_ALL_FULL, duration_ms=24_000,
        ),
    ]

    return Tour(
        id="dell-chromebook14-tour",
        title="A class set on one socket",
        intro=L(
            novice=(
                "A short guided look at a school laptop: whether its "
                "battery lasts the day, and whether one wall socket can "
                "charge a class of thirty. Pause any time and click a part."
            ),
            standard="A narrated school day on one 45 Wh pack, then 30 of them in a cart. Pause to explore; Resume brings the camera back.",
            expert="Narrated day and cart; pause to explore.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: LaptopAnatomy) -> TourResponse:
    return TourResponse(
        tour=build_tour(anatomy), layers=layer_map(anatomy),
        map_width=anatomy.width, map_height=anatomy.height,
    )


from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
