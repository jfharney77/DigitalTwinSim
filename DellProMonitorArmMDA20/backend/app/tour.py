"""The narrated tour of the Dell Pro Dual Monitor Arm (MDA20): pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that follow one fitting across the side elevation, from the empty arm on its
clamp, through a monitor that floats up, to the tension setting that makes it
stay, out to the clamp's moment and up to the top of the weight range. The
frontend player owns the clock; nothing here knows about time, IO or the web
(AST-checked in ``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``the-spring-sets-the-range``: the tension is set to
the monitor's weight, it stays where it is left, and the span of that setting
is the arm's weight range. Every claim the scripts make is one the engine,
the anatomy or ``tests/test_engine.py`` already makes; each beat's
``trace_cursor`` is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model. The peel goes from the outside in:

    0  what you see from across the room: desk, clamp, post, monitor
    1  the arm itself: lower arm, upper arm, head, plate
    2  inside the arm: the tension adjustment and the spring
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourPhoto,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from . import arm
from .leveling import L
from .models import ArmAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "the-spring-sets-the-range"

_OUTSIDE = 0
_ARM = 1
_INSIDE = 2


def layer_map(anatomy: ArmAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"tension", "spring"}:
            layers[region.id] = _INSIDE
        elif region.kind in {"arm", "head", "plate"}:
            layers[region.id] = _ARM
        else:
            layers[region.id] = _OUTSIDE
    return layers


#: No photographs: none of the product is licensed for this repo.
PHOTO_REGIONS: dict[str, tuple[str, ...]] = {}


def _photos() -> list[TourPhoto]:
    return []


def build_tour(anatomy: ArmAnatomy) -> Tour:
    """The arm's tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    lo, hi = arm.LOAD_MIN_KG, arm.LOAD_MAX_KG
    ratio = arm.range_ratio()
    band = arm.hold_band_kg(0)
    top = arm.swing_deg()
    reach = arm.SPEC.reach_m.value
    pair = arm.pole_moment(4.49, 4.49, reach, reach)
    worst = arm.pole_moment(hi, hi, reach, reach)
    worst_kn = arm.clamp_force(worst) / 1000

    steps = [
        TourStep(
            id="two-arms-one-clamp",
            title="Two arms, one clamp",
            script=L(
                novice=(
                    "This is a monitor arm, drawn from the side. On the left "
                    "is the edge of a desk. A clamp grips that edge, a short "
                    "post stands on the clamp, and an arm reaches up and to "
                    "the right, to where a screen will hang. The real "
                    "product has two of these arms on the one post, for two "
                    "screens. The drawing shows one at a time. Nothing is "
                    "mounted yet. Dell says each arm holds a screen "
                    "weighing between 2.2 and 10 kilograms, and the rest of "
                    "this tour is about why that range has a bottom as well "
                    "as a top. The lengths in the drawing are this twin's "
                    "estimates, not Dell's."
                ),
                standard=(
                    "The Dell Pro Dual Monitor Arm, in side elevation: the "
                    "desk edge on the left, the clamp, the post, and one of "
                    "its two arms reaching up to where a monitor will hang. "
                    "Nothing is mounted. Dell rates each arm for 2.2 to "
                    "10 kg, and the tour is about why that rating has a "
                    "floor. The drawing's proportions are the twin's "
                    "estimates."
                ),
                expert=(
                    "MDA20, side elevation. Arms empty. Dell: 2.2 to 10 kg "
                    "per arm. Geometry estimated."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["desk", "clamp", "post"],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="the-monitor-floats-up",
            title="The monitor floats up",
            script=L(
                novice=(
                    "A 27-inch Dell screen, the U2724D, is fixed to the "
                    "plate at the end of the arm. Without its stand it "
                    "weighs 4.49 kilograms, by Dell's page. Now watch what "
                    "happens when it is let go: it drifts upward. The arm "
                    "is not faulty. It was simply not set for this screen. "
                    "In this example it arrived set for a 7 kilogram "
                    "screen, which is this twin's invention, since Dell "
                    "does not say how the arm ships. Something inside the "
                    "arm is pushing up harder than this lighter screen "
                    "pulls down."
                ),
                standard=(
                    "A U2724D goes on the plate: 4.49 kg without its stand, "
                    "from Dell's page. Released, it rises. The arm is set "
                    "to cancel 7 kg, an arriving setting invented for the "
                    "example, so with the arm level the upward torque beats "
                    "the weight by about 6 N·m against roughly 1 N·m of "
                    "friction. One monitor mounted, one drifting."
                ),
                expert=(
                    "U2724D, 4.49 kg, on a 7 kg setting (example): net "
                    "+6.2 N·m, rises. Drifting 1."
                ),
            ),
            camera=frame("upper-arm", "tilt-head", "qr-plate", "monitor"),
            region_ids=["upper-arm", "tilt-head", "qr-plate", "monitor"],
            layer_reveal=_ARM,
            trace_cursor=1,
            duration_ms=26_000,
            # Spec 29: asked after this beat is narrated; the signature beat
            # that follows is the answer.
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The screen floats up because the arm is set for a "
                        "heavier one. Next, the tension screw is turned "
                        "until it matches this screen's weight. What do you "
                        "expect the screen to do then?"
                    ),
                    standard=(
                        "The tension is about to be set to the monitor's "
                        "4.49 kg. What does the monitor do afterwards?"
                    ),
                    expert="Tension set to 4.49 kg. Then?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "It stays put only at the one height where the "
                            "screw was set, and drifts if moved higher or "
                            "lower"
                        ),
                        standard="It holds at the height where it was set, and drifts elsewhere",
                        expert="Holds at one height only",
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "It stays put at every height, from the top of "
                            "the arm's travel to the bottom, on that one "
                            "setting"
                        ),
                        standard="It stays put at every height on that one setting",
                        expert="Stays put at every height",
                    )),
                    TourChoice(text=L(
                        novice=(
                            "It stops rising but now slowly sinks, because "
                            "a looser screw cannot hold it up"
                        ),
                        standard="It sinks, because the spring is now weaker",
                        expert="Sinks",
                    )),
                ],
                explanation=L(
                    novice=(
                        "It stays put at every height. The spring's upward "
                        "turning force and the screen's downward one both "
                        "shrink by the same proportion as the arm tilts "
                        "away from level, so once they match at one height "
                        "they match at all of them. This is how the usual "
                        "spring design for such arms behaves. It is the "
                        "twin's model of the arm, not Dell's description "
                        "of it."
                    ),
                    standard=(
                        "It stays put at every height. In an ideal "
                        "counterbalance the spring torque and the weight "
                        "torque follow the same cosine of the arm's angle, "
                        "so one setting balances across the whole swing. "
                        "This is the standard mechanism and the twin's "
                        "model, not Dell's stated design."
                    ),
                    expert=(
                        "Stays put at every height: both torques scale "
                        "with cos(theta). The twin's model, not Dell's."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The spring sets the range",
            script=L(
                novice=(
                    "Here is what was pushing. Inside the upper arm there is "
                    "a spring, and at the shoulder there is a screw that "
                    "sets how hard the spring pushes. The screw has now "
                    "been turned until the spring's push equals the pull of "
                    "a 4.49 kilogram screen, and the screen stays wherever "
                    "it is left. Nothing is drifting. This is the idea of "
                    f"the whole product. The screw can match any weight "
                    f"from {lo:g} to {hi:g} kilograms and no further, and "
                    f"that is exactly the weight range Dell prints. A "
                    f"screen under {lo:g} kilograms would float up even at "
                    f"the weakest setting. One over {hi:g} would sink even "
                    f"at the strongest. The spring is the usual design for "
                    f"an arm like this. Dell's pages do not describe the "
                    f"inside of this arm, so the spring is this twin's "
                    f"model."
                ),
                standard=(
                    "The tension is set to cancel 4.49 kg, and the monitor "
                    "stays where it is left: monitors drifting, zero. An "
                    "arm of this kind is a counterbalance. A spring's "
                    "torque cancels the monitor's weight torque, and the "
                    "tension screw moves the spring's anchor to choose "
                    f"which weight is cancelled. So Dell's {lo:g} to "
                    f"{hi:g} kg is the span of that setting, a "
                    f"{ratio:.2f} to 1 travel of the anchor in the twin's "
                    f"model. Below {lo:g} kg the weakest setting still "
                    f"lifts the monitor; above {hi:g} kg the strongest "
                    f"lets it sink. The range is Dell's figure. The "
                    f"counterbalance is the standard mechanism and the "
                    f"twin's model, not Dell's stated design."
                ),
                expert=(
                    f"Setting 4.49 kg: net zero, drifting 0. {lo:g} to "
                    f"{hi:g} kg (Dell) = {ratio:.2f} : 1 anchor travel "
                    f"(twin's counterbalance model)."
                ),
            ),
            camera=frame("tension", "spring", "upper-arm", "monitor"),
            region_ids=["tension", "spring", "upper-arm", "monitor"],
            layer_reveal=_INSIDE,
            trace_cursor=2,
            duration_ms=40_000,
        ),
        TourStep(
            id="the-same-at-every-height",
            title="The same at every height",
            script=L(
                novice=(
                    "The screen has been lifted to the top of the arm's "
                    "travel and then pulled down to the bottom, and it "
                    "stayed put at both. The screw was not touched. As the "
                    "arm tilts away from level, the screen's weight has "
                    "less leverage, and the spring's push falls off in "
                    "exactly the same proportion, so the match holds all "
                    "the way. Level is where the weight has the most "
                    "leverage. That is why an arm that "
                    f"is a little off, by more than about {band:.1f} "
                    f"kilograms in this model, creeps in the middle and "
                    f"can still stay put near the top and bottom. The "
                    f"{band:.1f} comes from the twin's estimates of the "
                    f"arm's length and friction."
                ),
                standard=(
                    f"Top of travel, then bottom, about {top:.0f} degrees "
                    f"either side of level: the monitor holds at both on "
                    f"the one setting, because weight and spring torque "
                    f"scale together with the arm's angle. Friction covers "
                    f"a mismatch of about ±{band:.2f} kg with the arm "
                    f"level, where it is tightest, and more toward the "
                    f"ends. A monitor further off than that creeps at "
                    f"mid-height first. The band rests on the twin's "
                    f"estimates of arm length and friction."
                ),
                expert=(
                    f"±{top:.0f}°: holds. Hold band ±{band:.2f} kg at "
                    f"level, wider at the ends (estimates)."
                ),
            ),
            camera=frame("upper-arm", "spring", "tilt-head", "qr-plate", "monitor"),
            region_ids=["upper-arm", "spring", "tilt-head", "qr-plate", "monitor"],
            layer_reveal=_INSIDE,
            trace_cursor=4,
            duration_ms=28_000,
        ),
        TourStep(
            id="forward-loads-the-clamp",
            title="Pulled forward, the clamp carries more",
            script=L(
                novice=(
                    "A second screen is now on the other arm, and both have "
                    "been pulled forward as far as the arms reach. Balance "
                    "is not the issue here: both still stay where they are "
                    "left. What has changed is the load on the desk. A "
                    "weight held far out twists its support harder than the "
                    "same weight held close, and every bit of that twist "
                    "ends up at the clamp on the desk edge. With two 4.49 "
                    f"kilogram screens out at about {reach:g} metres, the "
                    f"twist is about {pair:.0f} newton-metres. The reach "
                    f"and the arms' own weight are the twin's estimates. "
                    f"The twin does not say whether a desk can take it."
                ),
                standard=(
                    "Two U2724D monitors, both arms fully forward at an "
                    f"estimated {reach:g} m. Both hold. The moment on the "
                    f"clamp is {pair:.1f} N·m: the monitors' weight times "
                    f"their reach, plus the arms' own estimated mass at "
                    f"half reach. It scales with reach, so the same "
                    f"monitors pushed back load the clamp less. The twin "
                    f"reports the moment and makes no claim about the desk."
                ),
                expert=(
                    f"2 x 4.49 kg at {reach:g} m (estimate): {pair:.1f} "
                    f"N·m on the clamp. Drifting 0."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["monitor", "upper-arm", "lower-arm", "post", "clamp", "desk"],
            layer_reveal=_INSIDE,
            trace_cursor=6,
            duration_ms=28_000,
        ),
        TourStep(
            id="too-heavy-for-the-setting",
            title="A heavier monitor on the old setting",
            script=L(
                novice=(
                    f"One screen is swapped for the heaviest Dell allows, "
                    f"{hi:g} kilograms. No product is named; it stands for "
                    f"any screen at the limit. The screw is left where it "
                    f"was, set for 4.49 kilograms. Let go, and this screen "
                    f"sinks. It is the first screen's problem turned "
                    f"around: then the spring was too strong, now it is "
                    f"too weak. The arm is not overloaded, because "
                    f"{hi:g} kilograms is inside Dell's range. It is set "
                    f"for a different screen."
                ),
                standard=(
                    f"A monitor at Dell's {hi:g} kg limit, no product "
                    f"named, replaces one U2724D with the tension still at "
                    f"4.49 kg. The weight beats the spring by about 13.5 "
                    f"N·m at level and the monitor sinks. Monitors "
                    f"drifting: one. The load is inside Dell's range; the "
                    f"setting is wrong for it."
                ),
                expert=(
                    f"{hi:g} kg on a 4.49 kg setting: net -13.5 N·m, "
                    f"sinks. In range, wrong setting."
                ),
            ),
            camera=frame("spring", "upper-arm", "monitor"),
            region_ids=["spring", "upper-arm", "monitor"],
            layer_reveal=_INSIDE,
            trace_cursor=7,
            duration_ms=24_000,
        ),
        TourStep(
            id="the-top-of-the-range",
            title="The top of the range",
            script=L(
                novice=(
                    f"Both arms now carry a {hi:g} kilogram screen and both "
                    f"screws are turned to their strongest setting. Both "
                    f"screens stay put, and there is nothing left to turn. "
                    f"This is the top of Dell's weight range, seen from "
                    f"the inside: the spring's anchor is at the end of its "
                    f"travel. With both screens pulled fully forward the "
                    f"twist on the clamp is about {worst:.0f} "
                    f"newton-metres, the most this model gives inside "
                    f"Dell's limits. Over a clamp plate the twin estimates "
                    f"at 10 centimetres, that is a squeeze of about "
                    f"{worst_kn:.1f} kilonewtons on the desk edge. Whether "
                    f"a desk takes that depends on the desk, and the twin "
                    f"does not say."
                ),
                standard=(
                    f"Both arms at Dell's {hi:g} kg limit, each tension at "
                    f"the top of its range, both holding with no reserve "
                    f"beyond friction. Fully forward, the clamp moment is "
                    f"{worst:.1f} N·m, the largest this model produces "
                    f"inside Dell's range, and over an estimated 0.10 m "
                    f"plate a couple of about {worst_kn:.2f} kN on the "
                    f"desk's edge. Reach, arm mass and plate are "
                    f"estimates, and the twin does not claim a desk will "
                    f"or will not carry it."
                ),
                expert=(
                    f"2 x {hi:g} kg, settings at max, full reach: "
                    f"{worst:.1f} N·m, {worst_kn:.2f} kN (estimates)."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["tension", "spring", "clamp", "monitor"],
            layer_reveal=_INSIDE,
            trace_cursor=9,
            duration_ms=28_000,
        ),
        TourStep(
            id="refused-on-size",
            title="Refused on size, with weight to spare",
            script=L(
                novice=(
                    "Last, a much wider screen is offered: the 39-inch "
                    "Alienware. It weighs 7.76 kilograms without its "
                    "stand, well inside what the spring can balance, and "
                    "its mounting holes match. The answer is still no. "
                    "Dell's page gives the largest screen for this arm "
                    "twice, as 27 inches in a table and as 34 inches in "
                    "the text, and this screen is bigger than both. The "
                    "twin shows both of Dell's numbers and does not pick "
                    "one. So the weight range is the spring's range, and "
                    "it is one limit among three: weight, size and "
                    "mounting holes."
                ),
                standard=(
                    "An Alienware AW3926QW is offered. Weight passes, "
                    "7.76 kg panel only, and so does VESA at 100 x 100 mm. "
                    "Size fails: 38.9 inches is outside both limits Dell's "
                    "page gives, 27 inches in its table and 34 inches in "
                    "its text, and the twin shows both. Nothing is "
                    "mounted. The weight range is the spring's range, and "
                    "it is one of three limits."
                ),
                expert=(
                    "AW3926QW: 7.76 kg and VESA pass, 38.9 in. fails both "
                    "of Dell's size limits. Refused."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["monitor", "qr-plate"],
            layer_reveal=_OUTSIDE,
            trace_cursor=10,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="mda20-tour",
        title="A balance on the edge of a desk",
        intro=L(
            novice=(
                "A guided walk through fitting two screens to a monitor "
                "arm, narrated beat by beat. Sit back and watch, or pause "
                "and click any part to look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through one fitting of the arm. Watch it "
                "play, or pause and explore; Resume tour brings the camera "
                "back."
            ),
            expert="Narrated fitting trace. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=_photos(),
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: ArmAnatomy) -> TourResponse:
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
