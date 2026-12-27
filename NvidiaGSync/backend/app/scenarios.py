"""Failure scenario: the frame rate is held under the panel's minimum.

A second pure trace over the same signal-chain map and the same arithmetic
as ``engine.simulate()``: ``engine.build_trace`` is run over a different
list of frames with this module's prose. Thirty frames slide from 90 frames
a second down through the panel's 48 Hz floor and stay under it, at 30 and
then 15 frames a second. The display cannot wait that long for a frame, so
it scans the previous one again (low framerate compensation).

What must still hold, and is counted, not declared: no frame is torn on the
variable-refresh path, every scan is either a new frame or a counted repeat
(``scans == frames + repeat_scans``), and no two scans are further apart
than the hold limit or closer than one scan time.

Same purity rule as the engine (AST-checked in ``tests/test_scenarios.py``):
no FastAPI, no IO, no timers, no randomness.

What is documented and what is not. That a display re-scans the previous
frame below its minimum refresh is documented behaviour: PC Perspective
measured the 2013-era G-SYNC module doing it in 2015. The 48 Hz floor, every
frame time, and the rule that places the repeats (the last interval divided
by the smallest whole number that fits) are this twin's own. They are not
what the January 2026 Pulsar monitors do: TFTCentral reports those offer the
driver 1 to 360 Hz since firmware 1.1.4 with low framerate compensation
"not used at any frame rate any more". And PC Perspective's module repeated
more often than this rule does.
"""

from __future__ import annotations

from .blur import blur_px
from .engine import CHAIN, build_trace, strobes
from .leveling import L
from .models import FramesState, ScenarioInfo, SourceLink

DEFAULT_ID = "frames"
SCENARIO_ID = "below-the-floor"

PHASE_ORDER = ["idle", "falling", "crossing", "held", "deep"]

#: Eight frames sliding from 90 to 50 frames a second: still inside the range.
FALLING = [800, 880, 960, 1040, 1150, 1260, 1350, 1440]
#: Four frames from 46 down to 34 frames a second: the first under the floor.
CROSSING = [1560, 1700, 1850, 2100]
#: Twelve frames at exactly 30 frames a second.
HELD = [2400] * 12
#: Six frames at exactly 15 frames a second.
DEEP = [4800] * 6

PHASE_FRAMES: list[tuple[str, list[int]]] = [
    ("idle", []),
    ("falling", FALLING),
    ("crossing", CROSSING),
    ("held", HELD),
    ("deep", DEEP),
]

ALL_FRAMES: list[int] = [d for _, frames in PHASE_FRAMES for d in frames]

_ACTIVE = {
    "idle": [],
    "falling": CHAIN,
    "crossing": CHAIN + ["policy"],
    "held": CHAIN + ["policy"],
    "deep": CHAIN + ["policy"],
}

_CYCLE_COST = {"idle": 1, "falling": 2, "crossing": 3, "held": 5, "deep": 4}

_TFT = SourceLink(
    label=(
        "TFTCentral — ASUS ROG Strix Pulsar XG27AQNGV review (13 March 2026: "
        "variable refresh range 1 to 360 Hz after firmware 1.1.4, 75 to 360 Hz "
        "with LFC below before it)"
    ),
    url="https://tftcentral.co.uk/reviews/asus-rog-strix-pulsar-xg27aqngv",
)
_PCPER = SourceLink(
    label=(
        "PC Perspective — Dissecting G-Sync and FreeSync (27 March 2015: the "
        "module re-scans the panel below its minimum; repeats centred between "
        "frames)"
    ),
    url="https://pcper.com/2015/03/dissecting-g-sync-and-freesync-how-the-technologies-differ/",
)

FRAMES = ScenarioInfo(
    id=DEFAULT_ID,
    name="A stretch of play",
    summary=(
        "68 uneven frames shown three ways, inside the panel's range and at "
        "both of its edges."
    ),
    hero_metric="torn frames, in range",
    basis=(
        "The 360 Hz ceiling and the Pulsar figures are NVIDIA's. The 48 Hz "
        "floor and every frame time are illustrative."
    ),
)

SCENARIO = ScenarioInfo(
    id=SCENARIO_ID,
    name="Held below the floor",
    summary=(
        "The frame rate slides under the panel's minimum and stays there. "
        "The display can no longer wait for the GPU, so it shows each frame "
        "more than once."
    ),
    hero_metric="repeat scans",
    basis=(
        "Documented: below its minimum refresh a variable-refresh display "
        "re-scans the previous frame, and PC Perspective measured a G-SYNC "
        "module doing so in 2015. A 48 Hz minimum is what NVIDIA's monitor "
        "list gives for 1,053 of 1,258 G-SYNC Compatible monitors. This "
        "twin's reading: pairing that floor with a 360 Hz Pulsar panel, the "
        "frame times, and the rule that places the repeats. The January 2026 "
        "Pulsar monitors report 1 to 360 Hz since firmware 1.1.4 and do not "
        "use low framerate compensation, per TFTCentral, and the 2015 module "
        "repeated more often than this rule does."
    ),
    sources=[_PCPER, _TFT],
)

SCENARIOS = [FRAMES, SCENARIO]


def _describe(phase: str, n: dict) -> tuple[str, str]:
    """Label and leveled description for a step, from its computed numbers."""
    if phase == "idle":
        return "The desktop, before the frame rate falls", L(
            novice=(
                "Nothing is being drawn yet. This story is about one limit "
                "of variable refresh. Normally the monitor waits for each "
                "new picture, called a frame, and draws it the moment it "
                "arrives. But a liquid-crystal screen cannot be left alone "
                "for long: it has to be redrawn every so often or the "
                "picture drifts. In this twin the limit is 48 redraws a "
                "second, about one every 21 thousandths of a second. That "
                "figure is the twin's own, chosen for the lesson. The next "
                "steps show 30 frames from a game that keeps getting "
                "slower, until the monitor cannot wait for it any more."
            ),
            standard=(
                "Nothing is being rendered. This trace is about the floor "
                "of the panel's range. A liquid-crystal panel has to be "
                "scanned again within a hold time, 1,500 ticks here (48 Hz, "
                "illustrative). The 30 frames that follow slide from 90 "
                "frames a second down through that floor and stay under "
                "it. Every counter is at zero."
            ),
            expert=(
                "Idle. 30 frames follow, 90 fps down to 15 fps. Hold "
                "limit 1,500 ticks (48 Hz, illustrative)."
            ),
        )
    if phase == "falling":
        return "Falling, still inside the range", L(
            novice=(
                f"The game slows down. These {n['frames']} frames arrive "
                f"at between {n['fast_fps']} and {n['slow_fps']} a second. "
                "That is slow, but each frame still arrives before the "
                "screen needs redrawing, so the monitor simply waits for "
                "it and draws it once. No frame is torn in two and none is "
                "kept waiting. On an ordinary monitor with a fixed beat, "
                f"the same frames would tear {n['tear_torn']} times, or "
                f"wait {n['vsync_wait']} thousandths of a second in total. "
                "Nothing has gone wrong yet."
            ),
            standard=(
                f"{n['frames']} frames between {n['fast_fps']} and "
                f"{n['slow_fps']} frames a second, each inside the panel's "
                "range. The display waits for each one and scans it the "
                "tick it arrives: 0 repeat scans, 0 torn, 0 ms waited. The "
                f"fixed-refresh display tears {n['tear_torn']} of them or "
                f"waits {n['vsync_wait']} ms. The longest interval here is "
                "1,440 ticks, 60 short of the hold limit."
            ),
            expert=(
                f"{n['frames']} frames, {n['fast_fps']} to {n['slow_fps']} "
                f"fps, in range. 0 repeats, 0 torn, 0 ms. Fixed: "
                f"{n['tear_torn']} torn or {n['vsync_wait']} ms."
            ),
        )
    if phase == "crossing":
        return "Crossing the floor: the first repeat scans", L(
            novice=(
                f"Now the frames are too slow. These {n['frames']} arrive "
                f"at between {n['fast_fps']} and {n['slow_fps']} a second, "
                "and the screen cannot be left that long. So the monitor "
                "stops waiting and redraws the frame it already has. That "
                f"happened {n['var_repeats']} times here. The trouble is "
                "timing. A redraw cannot be stopped half way, so if the "
                "new frame turns up while one is under way, it has to "
                f"wait. {n['collision_words']} Even so, no frame was torn "
                "in two. The 48-a-second limit and the way the redraws are "
                "placed are this twin's own model, not a published one."
            ),
            standard=(
                f"{n['frames']} frames between {n['fast_fps']} and "
                f"{n['slow_fps']} frames a second, the first slower than "
                "the hold limit. The display has no long interval to base "
                "a guess on yet, so its first repeat is forced at the hold "
                "limit, just before the frame arrives. It made "
                f"{n['var_repeats']} repeat scans. {n['collision_words']} "
                "That wait is counted outside the in-range counters, and "
                "nothing tore. The placement rule is this twin's reading; "
                "the 48 Hz floor is illustrative."
            ),
            expert=(
                f"{n['frames']} frames, {n['fast_fps']} to {n['slow_fps']} "
                f"fps, below hold. {n['var_repeats']} repeat scans, "
                f"{n['collisions_txt']}, {n['var_wait']} ms waited. 0 torn."
            ),
        )
    if phase == "held":
        return "Held at 30 frames a second: every frame shown twice", L(
            novice=(
                f"The game settles at a steady {n['slow_fps']} frames a "
                "second and stays there. This is the heart of the story. "
                "The monitor now knows what to expect, so it places one "
                "redraw exactly half way between frames, where it is out "
                f"of the way. Over these {n['frames']} frames it made "
                f"{n['var_repeats']} redraws, and every frame was on "
                "screen at least twice. "
                f"{n['collision_words']} Nothing was torn. What the player "
                "loses is smoothness: 30 pictures a second look like 30 "
                "pictures a second however many times each is drawn. "
                "Variable refresh cannot make a slow game fast. Real "
                "monitors differ here. The newest G-SYNC monitors are "
                "reported to accept frames as slow as one a second."
            ),
            standard=(
                f"{n['frames']} frames at a steady {n['slow_fps']} frames a "
                "second, 2,400 ticks apart. With the last interval as its "
                "guess, the display divides it by the smallest whole "
                "number that fits the range, two, and scans the previous "
                "frame again half way to the next one. It made "
                f"{n['var_repeats']} repeat scans for {n['frames']} frames: "
                "one each, and a second for the first frame, whose guess "
                "came from the shorter interval before it. "
                f"{n['collision_words']} "
                "No frame tore, and every scan is either a new frame or a "
                "counted repeat. The cost is not in these counters: the "
                "motion is 30 frames a second, shown at 60 scans a second. "
                "This step stays on screen longest. TFTCentral reports "
                "that the January 2026 Pulsar monitors do not do this at "
                "any frame rate since firmware 1.1.4."
            ),
            expert=(
                f"{n['frames']} frames at {n['slow_fps']} fps. Divisor 2, "
                f"spacing 1,200 ticks. {n['var_repeats']} repeat scans, "
                f"{n['collisions_txt']}, 0 torn. Max dwell."
            ),
        )
    return "Held at 15 frames a second: every frame shown four times", L(
        novice=(
            f"The game drops again, to {n['slow_fps']} frames a second. "
            "One redraw between frames is no longer enough, because the "
            "gap is now more than three times what the screen can stand. "
            "So the monitor fits three redraws into each gap, and every "
            f"frame is drawn four times. That is {n['var_repeats']} "
            f"redraws for {n['frames']} frames. {n['collision_words']} "
            "Still nothing is torn, and every redraw is counted. The "
            "screen stays healthy. The game still looks like a slide "
            "show, because that is what 15 frames a second is. When an "
            "early G-SYNC monitor was measured in 2015 it also drew a "
            "frame this slow four times."
        ),
        standard=(
            f"{n['frames']} frames at {n['slow_fps']} frames a second, "
            "4,800 ticks apart. The smallest whole number that brings "
            "that inside the range is four, so three repeat scans go "
            f"between each pair of frames: {n['var_repeats']} in this "
            f"step. {n['collision_words']} No frame tore. Scan intervals "
            "stay between 200 and 1,500 ticks over the whole trace. PC "
            "Perspective's 2015 measurement of a 30 to 144 Hz module "
            "monitor also drew a 14 frames-a-second frame four times, "
            "though three would have fitted its range."
        ),
        expert=(
            f"{n['frames']} frames at {n['slow_fps']} fps. Divisor 4, "
            f"{n['var_repeats']} repeat scans, {n['collisions_txt']}, "
            "0 torn. Scan gaps within 200 to 1,500 ticks."
        ),
    )


def simulate_below_the_floor() -> list[FramesState]:
    """Thirty frames sliding under the floor and held there, as pure data."""
    return build_trace(PHASE_FRAMES, _describe, _ACTIVE, _CYCLE_COST)


# --- the blur cliff (DCI-224) -------------------------------------------------

BLUR_CLIFF_ID = "blur-cliff"
BLUR_CLIFF_PHASES = ["idle", "sharp", "straddle", "smeared"]

#: A frame just above the Pulsar floor (92 fps) and one just under it (88
#: fps), in ticks, each a multiple of four so a quarter pulse is whole.
ABOVE = 780
UNDER = 820

BLUR_CLIFF_FRAMES: list[tuple[str, list[int]]] = [
    ("idle", []),
    ("sharp", [ABOVE] * 12),
    ("straddle", [ABOVE, UNDER] * 8),
    ("smeared", [UNDER] * 12),
]

BLUR_CLIFF_INFO = ScenarioInfo(
    id=BLUR_CLIFF_ID,
    name="The 90 fps blur cliff",
    summary=(
        "A game hovers around the 90 frames a second from which Pulsar "
        "strobes. Just above it a moving picture is sharp; just below it the "
        "backlight stays on and the smear is about four times as long."
    ),
    hero_metric="pixels of smear",
    basis=(
        "The 90 frames a second default and the 25% pulse are NVIDIA's. The "
        "frame times and the 960 pixels a second pan are illustrative, and "
        "the smear counts persistence only, not the panel's response time."
    ),
    sources=[_TFT],
)

SCENARIOS.append(BLUR_CLIFF_INFO)


def _describe_cliff(phase: str, n: dict) -> tuple[str, str]:
    """Label and leveled description; the blur figures are computed."""
    sharp = blur_px(ABOVE, strobes(ABOVE))
    smear = blur_px(UNDER, strobes(UNDER))
    if phase == "idle":
        return "The desktop, before the game hovers at 90", L(
            novice=(
                "Nothing is being drawn yet. This story is about one switch "
                "point. Pulsar flashes the screen's light briefly for each "
                "picture, which makes moving things look sharp, but only "
                "while the game draws at least 90 pictures a second. The "
                "next steps watch a game just above and just below that."
            ),
            standard=(
                "Nothing is being rendered. This trace is about one "
                "threshold: by default Pulsar strobes from 90 frames a "
                "second (NVIDIA). The frames that follow sit at 92 and 88."
            ),
            expert="Idle. Threshold: Pulsar from 90 fps (NVIDIA).",
        )
    if phase == "sharp":
        return "Just above the floor: 92 frames a second, strobed", L(
            novice=(
                f"The game draws {n['slow_fps']} pictures a second, a touch "
                "above the switch point, so Pulsar flashes the light for "
                "each one. An object crossing the screen at the lesson's "
                f"speed smears over about {sharp:.1f} dots."
            ),
            standard=(
                f"{n['frames']} frames at {n['slow_fps']} fps, all strobed. "
                "Each is lit for a quarter of its frame time, so the pan "
                f"smears {sharp:.1f} px (persistence only, illustrative "
                "speed)."
            ),
            expert=f"{n['slow_fps']} fps, {n['strobed']} strobed: {sharp:.2f} px.",
        )
    if phase == "straddle":
        return "Across the floor: the smear flips every frame", L(
            novice=(
                "Now the game wobbles: one picture at "
                f"{n['fast_fps']} a second, the next at {n['slow_fps']}. "
                "Every other picture is flashed and every other one is not. "
                f"The smear jumps between {sharp:.1f} and {smear:.1f} dots, "
                "although the speed of the game barely changed."
            ),
            standard=(
                f"Frames alternate between {n['fast_fps']} and "
                f"{n['slow_fps']} fps. {n['strobed']} of {n['frames']} are "
                f"strobed. The smear alternates {sharp:.1f} and {smear:.1f} "
                f"px, a factor of {smear / sharp:.1f}, for a frame rate that "
                "moved by about four frames a second."
            ),
            expert=(
                f"Alternating {n['fast_fps']}/{n['slow_fps']} fps: "
                f"{sharp:.2f}/{smear:.2f} px."
            ),
        )
    return "Just under the floor: 88 frames a second, held", L(
        novice=(
            f"The game settles at {n['slow_fps']} pictures a second, a touch "
            "under the switch point. The light stays on for the whole of "
            f"each picture, and the smear is about {smear:.1f} dots every "
            "time. Nothing tears and nothing waits; it is only less sharp."
        ),
        standard=(
            f"{n['frames']} frames at {n['slow_fps']} fps, none strobed. Each "
            f"is held for its whole interval: {smear:.1f} px. Variable "
            "refresh is unaffected; only the strobe stopped. A frame cap "
            "cannot help here: it can hold the rate down but not lift it "
            "above 90."
        ),
        expert=f"{n['slow_fps']} fps, held: {smear:.2f} px. 0 strobed.",
    )


def simulate_blur_cliff() -> list[FramesState]:
    """Frames on both sides of the Pulsar floor, as pure data."""
    return build_trace(
        BLUR_CLIFF_FRAMES,
        _describe_cliff,
        {
            "idle": [],
            "sharp": CHAIN + ["backlight"],
            "straddle": CHAIN + ["backlight"],
            "smeared": CHAIN,
        },
        {"idle": 1, "sharp": 2, "straddle": 4, "smeared": 3},
        ("sharp", "straddle", "smeared"),
    )
