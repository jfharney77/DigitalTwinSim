"""The narrated tour of the Dell Pro Rugged 12 Tablet — pure data.

``build_tour(anatomy)`` returns six beats that move a camera across the heat
map, peel it from the outside (sun, shell, air) to the parts inside that
make heat, pin the shift trace at the stretches that carry the story, and
narrate each. Nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``).

The signature beat is ``the-sun-takes-a-share``: in direct sun the skin
limit binds, and the processor gets what the sun and the screen leave. Its
``trace_cursor`` is the ``sun`` stretch, the trace step making that claim.

Layers (region id -> layer):

    0  outside and the shell: sun, air, face, back, sealed edges
    1  the heat sources that only draw: panel, platform, batteries
    2  the processor and the blower that carries its heat to the shell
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
from .models import TabletAnatomy

SIGNATURE_STEP_ID = "the-sun-takes-a-share"

_OUTSIDE = 0
_SOURCES = 1
_CORE = 2

#: What each tour photo shows; the twin ships no photographs.
PHOTO_REGIONS: dict[str, tuple[str, ...]] = {}


def layer_map(anatomy: TabletAnatomy) -> dict[str, int]:
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"cpu", "fan"}:
            layers[region.id] = _CORE
        elif region.kind in {"display", "platform", "battery"}:
            layers[region.id] = _SOURCES
        else:
            layers[region.id] = _OUTSIDE
    return layers


def _photos() -> list[TourPhoto]:
    return []


def build_tour(anatomy: TabletAnatomy) -> Tour:
    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="sealed-from-above",
            title="A tablet with no way in for air",
            script=L(
                novice=(
                    "This is the Dell Pro Rugged 12 Tablet, built for people who work "
                    "outside: it is sealed against dust and against powerful jets of "
                    "water. We are looking at a simple map of its heat. The sun is "
                    "at the top, the air at the bottom, and between them a closed box: "
                    "the tablet's skin. Everything that makes heat sits inside that "
                    "box, and none of it touches the outside air."
                ),
                standard=(
                    "The Dell Pro Rugged 12 Tablet, IP66: dust-tight and protected "
                    "against powerful water jets. This map is about heat. The sun is "
                    "above, the air below, and the shell closes a box around every "
                    "part that makes heat. No outside air reaches the electronics, so "
                    "every watt must cross the shell to leave."
                ),
                expert="RA02260, IP66. Sun above, air below, sealed shell between.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="the-shell-is-the-heatsink",
            title="The shell is the heatsink",
            script=L(
                novice=(
                    "Look at the edges of the box. Every port sits behind a sealed "
                    "cover, so there is no vent. A reviewer found a small fan inside, "
                    "but it is sealed off too: it only moves heat to the skin faster. "
                    "So the skin itself is the radiator. Its 0.155 square metres, the "
                    "air temperature and how hot a hand can stand decide how many "
                    "watts the tablet can use."
                ),
                standard=(
                    "The edges are sealed and the ports sit behind covers. "
                    "ServeTheHome reports a blower sealed off from the rest of the "
                    "system; the twin folds it into an effective convection "
                    "coefficient. The shell is the heatsink: about 0.155 m² that "
                    "sheds heat by convection and radiation, against a skin limit "
                    "the twin estimates at 48 °C."
                ),
                expert="Shell = heatsink: 0.155 m², h·A·ΔT + εσA·ΔT⁴, 48 °C skin cap (est.).",
            ),
            camera=frame("face", "back", "edge-left", "edge-right"),
            region_ids=["face", "back", "edge-left", "edge-right", "blower"],
            layer_reveal=_SOURCES,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="shade-binds-nothing",
            title="In the shade, nothing binds",
            script=L(
                novice=(
                    "Out in the shade on a warm day. The screen needs only its "
                    "normal brightness to be read, because the shade's light "
                    "bouncing off the glass is still dim next to the picture. The "
                    "processor gets all twelve watts it asks for, and the skin sits "
                    "near thirty degrees. Nothing has to give."
                ),
                standard=(
                    "Shade at 25 °C. Readability takes less than the 200-nit comfort "
                    "floor, the processor holds the 12 W it asks for, and the shell "
                    "settles near 30 °C. Without the sun, the default workload binds "
                    "nothing."
                ),
                expert="Shade: 200 nits, 12 W, T_s ≈ 30 °C. Unbound.",
            ),
            camera=frame("panel", "soc", "blower", "platform"),
            region_ids=["panel", "soc", "platform"],
            layer_reveal=_SOURCES,
            trace_cursor=1,
            duration_ms=24_000,
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The sun takes a share",
            script=L(
                novice=(
                    "Now into direct sun on a hot afternoon. The sun puts about "
                    "twenty-five watts into the tablet's face, twice what the "
                    "processor uses. To be read in the glare the screen must run "
                    "near its full 1,200 nits, and its light becomes heat inside the "
                    "box too. The skin reaches its limit. Here the screen is kept "
                    "bright, so the processor is cut from twelve watts to about "
                    "eight: that is what the sun and the screen leave it."
                ),
                standard=(
                    "Direct sun at 35 °C. The face absorbs about 25 W, readability "
                    "needs 1,149 nits and the backlight turns about 6.9 W into heat, "
                    "and the shell reaches the 48 °C skin limit. Under screen-first "
                    "the processor gets what is left: about 8.2 W of the 12 W it "
                    "asks for. Switch to clock-first and the screen gives instead, "
                    "falling to about 520 nits and an unreadable contrast ratio."
                ),
                expert=(
                    "Sun: 25 W solar + 6.9 W backlight + 3 W platform; skin binds; "
                    "screen-first leaves 8.2 W CPU. Clock-first: 520 nits, ACR 1.9."
                ),
            ),
            camera=frame("sun", "face", "panel", "soc"),
            region_ids=["sun", "face", "panel", "soc"],
            layer_reveal=_CORE,
            trace_cursor=2,
            duration_ms=32_000,
        ),
        TourStep(
            id="rain-gives-it-back",
            title="Rain gives it back",
            script=L(
                novice=(
                    "A rain shower. The air cools, the clouds block most of the sun, "
                    "and wind and water carry heat off the skin far faster. The "
                    "sealing means the rain is no threat. The screen and the "
                    "processor both get everything back."
                ),
                standard=(
                    "A shower at 22 °C: little sun, and a wetted shell in wind that "
                    "the twin models with a convection coefficient of 30 W/m²K (an "
                    "estimate). IP66 covers the water. Brightness and processor "
                    "watts both return, and the shell cools to about 25 °C."
                ),
                expert="Rain: h = 30, 2.5 W solar; all restored, T_s ≈ 25 °C.",
            ),
            camera=frame("face", "soc", "back", "air"),
            region_ids=["face", "back", "air", "soc"],
            layer_reveal=_CORE,
            trace_cursor=3,
            duration_ms=24_000,
        ),
        TourStep(
            id="one-surface-three-claims",
            title="One surface, three claims on it",
            script=L(
                novice=(
                    "Back in the truck. Over the whole afternoon the only time "
                    "anything had to give was in direct sun, and the reason was the "
                    "skin: one surface carrying the sun, the screen and the "
                    "processor at once. The battery and the chip were never the "
                    "limit. The watts here are estimates; the lesson is the trade."
                ),
                standard=(
                    "Back in the cab, nothing binds. All afternoon the only binding "
                    "limit was the skin, and only in the sun, where the sun, the "
                    "screen and the processor drew on one surface. The coefficients "
                    "are estimates; which side Dell's firmware favours is not "
                    "published."
                ),
                expert="Only binding limit: skin, in sun. Policy unpublished.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=4,
            duration_ms=24_000,
        ),
    ]

    return Tour(
        id="pro-rugged-12-tablet-tour",
        title="A sealed tablet in the sun",
        intro=L(
            novice=(
                "A guided walk through one afternoon of a sealed rugged tablet, "
                "narrated beat by beat. Watch, or pause and click anything to look "
                "closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through a field afternoon on a sealed tablet. "
                "Pause to explore; Resume tour brings the camera back."
            ),
            expert="Narrated sealed-shell shift. Pause to explore.",
        ),
        steps=steps,
        photos=_photos(),
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: TabletAnatomy) -> TourResponse:
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


from .anatomy import ANATOMY  # noqa: E402

TOUR_RESPONSE = build_response(ANATOMY)
