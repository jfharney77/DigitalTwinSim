"""The narrated tour of the Dell 14S and 16S: pure data.

It plays the default configuration's day (14S, Core Ultra 7 355, LCD, 150
nits). The signature beat is ``one-pack-six-wattages``, on the streaming step,
where the two machines' claims cross. Layers: 0 the parts you could point at,
1 the parts on the board.
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget, Tour, TourChoice, TourQuestion, TourResponse, TourSource,
    TourStep, camera_around, whole_map,
)

from .leveling import L
from .models import LaptopAnatomy

#: The step the tests pin.
SIGNATURE_STEP_ID = "one-pack-six-wattages"

_OUTER = 0
_BOARD = 1


def layer_map(anatomy: LaptopAnatomy) -> dict[str, int]:
    inner = {"soc", "memory", "storage", "wireless", "power"}
    return {r.id: _BOARD if r.kind in inner else _OUTER for r in anatomy.regions}


def build_tour(anatomy: LaptopAnatomy) -> Tour:
    def frame(*ids: str, pad: float = 3.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="two-sizes-one-pack",
            title="Two sizes, one battery",
            script=L(
                novice=(
                    "Here are two new Dell laptops, drawn as one simple map: "
                    "the 14-inch Dell 14S and the 16-inch Dell 16S. The big "
                    "block at the bottom is the battery, and it is the same "
                    "size in both. It holds 70 watt-hours, which means it can "
                    "supply one watt for seventy hours. The day begins with "
                    "the charger pulled out."
                ),
                standard=(
                    "The Dell 14S and 16S, launched on 14 May 2026, drawn as "
                    "one schematic. Both carry the same 3-cell 70 Wh pack. "
                    "The charger comes out and the day starts."
                ),
                expert="DS14260/DS16260 schematic. 70 Wh both. Unplug.",
            ),
            camera=whole_map(anatomy), region_ids=["battery"], layer_reveal=_OUTER,
            trace_cursor=0, duration_ms=22_000,
        ),
        TourStep(
            id="the-screen-you-choose",
            title="The screen is the part you choose",
            script=L(
                novice=(
                    "At the top is the screen. It is one of the biggest users "
                    "of power. An LCD screen has a lamp behind it and costs "
                    "about the same whatever it shows. An OLED screen makes "
                    "light in each dot, so a white page costs more than a "
                    "dark film. How many watts each takes is this twin's "
                    "guess, because Dell does not say."
                ),
                standard=(
                    "The panel. A backlit LCD draws by area and brightness; "
                    "an OLED also by how light the picture is. Dell publishes "
                    "no panel power, so the twin's figures are estimates, and "
                    "no battery footnote says which kind of panel was tested."
                ),
                expert="Panel term estimated; footnotes omit LCD vs OLED.",
            ),
            camera=frame("panel"), region_ids=["panel"], layer_reveal=_OUTER,
            trace_cursor=1, duration_ms=24_000,
        ),
        TourStep(
            id="a-claim-is-a-wattage",
            title="A claim is a wattage",
            script=L(
                novice=(
                    "Dell says the small laptop lasts 24 hours of office "
                    "work. Share 70 watt-hours over 24 hours and you get 2.92 "
                    "watts. That is all a battery time is: an average power. "
                    "Dell tested that one with a bigger processor than the "
                    "one this day runs on, so the step says it is borrowed."
                ),
                standard=(
                    "Dell's productivity claim for the 14S is 24 hours, which "
                    "on 70 Wh is 2.92 W. It was measured on a Core Ultra 9 "
                    "386H; this day runs a Core Ultra 7 355, so the step "
                    "borrows the figure and says so."
                ),
                expert="24 h = 2.92 W (386H), borrowed for the 355 day.",
            ),
            camera=frame("soc", "memory", "ssd", "wifi"),
            region_ids=["soc", "memory", "ssd", "wifi"], layer_reveal=_BOARD,
            trace_cursor=1, duration_ms=24_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Next is streaming a film, with the same processor in "
                        "both laptops. Which lasts longer, going by Dell?"
                    ),
                    standard="Same processor, same brightness, streaming. Which does Dell say lasts longer?",
                    expert="355 streaming, 150 nits: longer claim?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice="The small one, because its screen is smaller",
                        standard="The 14S, its screen being smaller",
                        expert="14S",
                    ), correct=False),
                    TourChoice(text=L(
                        novice="The big one, even with its bigger screen",
                        standard="The 16S, despite the larger screen",
                        expert="16S",
                    ), correct=True),
                    TourChoice(text=L(
                        novice="Both the same, as the battery is the same",
                        standard="Neither: same pack, same hours",
                        expert="Equal",
                    ), correct=False),
                ],
                explanation=L(
                    novice=(
                        "The big one: 26 hours against 18. Nothing Dell "
                        "writes down explains why."
                    ),
                    standard="26 hours against 18, and no named difference explains it.",
                    expert="26 vs 18 h; unexplained.",
                ),
            ),
        ),
        TourStep(
            id="one-pack-six-wattages",
            title="One pack, six wattages",
            script=L(
                novice=(
                    "Streaming. Dell says 18 hours for the small laptop and 26 "
                    "for the big one, with the same processor. In watts that "
                    "is 3.89 against 2.69: the bigger screen uses less. Dell "
                    "gives six battery times for these two laptops, and each "
                    "is really a power figure, from 1.79 watts to 5. Some of "
                    "the differences between them have no published reason."
                ),
                standard=(
                    "Streaming: 18 hours on the 14S is 3.89 W, 26 on the 16S "
                    "is 2.69 W, same processor, resolution and brightness. "
                    "Six claims on one pack are six average draws from 1.79 "
                    "to 5.00 W. This pair crosses the wrong way, and the "
                    "twin says it cannot explain it."
                ),
                expert="3.89 vs 2.69 W streaming; six claims 1.79 to 5.00 W.",
            ),
            camera=frame("soc", "wifi", "battery", "panel"),
            region_ids=["soc", "wifi", "panel", "battery"], layer_reveal=_BOARD,
            trace_cursor=3, duration_ms=30_000,
        ),
        TourStep(
            id="the-number-on-the-box",
            title="The number on the box",
            script=L(
                novice=(
                    "Playing a film saved on the laptop uses least of all. "
                    "This is where the 39 hours comes from, and 29 for the "
                    "big laptop: 1.79 and 2.41 watts. A bigger screen could "
                    "be part of that difference, but not all of it."
                ),
                standard=(
                    "Local video, the all-day test: 39 hours (1.79 W) and 29 "
                    "hours (2.41 W). Screen area can be part of that 0.62 W "
                    "and not all of it: alone it would need the 14S's panel "
                    "to draw more than the whole 14S."
                ),
                expert="39/29 h = 1.79/2.41 W; area-only fit infeasible.",
            ),
            camera=frame("ssd", "panel", "speaker-left", "speaker-right"),
            region_ids=["ssd", "panel", "speaker-left", "speaker-right"],
            layer_reveal=_BOARD, trace_cursor=4, duration_ms=24_000,
        ),
        TourStep(
            id="seventy-in-seventy-out",
            title="The ledger closes",
            script=L(
                novice=(
                    "The lid shuts for the night. Add up everything the day "
                    "used, then add what is still in the battery, and you get "
                    "70 watt-hours. To compare two laptops, turn their hours "
                    "into watts, then ask how each was tested."
                ),
                standard=(
                    "Lid shut. Drawn plus remaining is 70 Wh, as on every "
                    "step. To compare claims, turn hours into watts and then "
                    "read the footnote for the configuration."
                ),
                expert="Ledger closes. Compare watts, then footnotes.",
            ),
            camera=whole_map(anatomy), region_ids=["battery"], layer_reveal=_OUTER,
            trace_cursor=5, duration_ms=22_000,
        ),
    ]

    return Tour(
        id="dell14s-tour",
        title="One battery, six claims",
        intro=L(
            novice=(
                "A short guided look at why one maker can quote such "
                "different battery times for two laptops with the same "
                "battery. Pause any time and click a part."
            ),
            standard="A narrated day on one 70 Wh pack. Pause to explore; Resume brings the camera back.",
            expert="Narrated day; pause to explore.",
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
