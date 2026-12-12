"""Failure scenario: the game gets heavier and the input starves.

A second pure trace over the same pipeline map as ``engine.simulate()``. It
does not rebuild the pipeline. The happy path ends its build at a fixed 4X:
59 rendered frames and 236 on a 240 Hz panel, because at NVIDIA's published
model costs a 60th frame does not fit. Step 0 here is the same scene with
Dynamic Multi Frame Generation on: 5X needs only 48 rendered frames to fill
the panel, so the picture gains four frames and the game reads the player's
hands 48 times a second where it read them 59. Then the scene gets heavier
three times. At 40 rendered frames 6X still fills the panel. At 38, 6X is
the highest multiplier there is and the panel gets 228 frames for 240 slots;
at 29 it gets 174.

Every number is computed by the same ledgers as the happy path
(``engine.run_steps``); this module authors only which scene, frame rate
and multiplier each step has, and the prose. ``tests/test_scenarios.py``
holds each step's frame rate to the rule below, so none is tuned.

The rule, which is this twin's reading of Dynamic mode: pick the smallest
multiplier whose rendered frames fit in the GPU's second and fill the
panel, and render only the frames that multiplier needs (240 / multiplier).
If no multiplier fills the panel, take the highest and render every frame
that fits.

What is sourced and what is not:

* 5X and 6X exist and are RTX 50 Series only; Dynamic Multi Frame Generation
  changes the multiplier while the game runs (NVIDIA, DLSS 4.5 pages and the
  RTX UI guidelines, which list "Dynamic, 3x - 6x");
* frame generation is interpolation and holds the newest rendered frame back
  (NVIDIA, DLSS Frame Generation programming guide);
* the model run times: Super Resolution 1.05 ms and frame generation 1.72 ms
  (2X) and 3.32 ms (4X) are NVIDIA's GeForce RTX 5090 figures at 4K. NVIDIA
  publishes no 5X or 6X time; the 4.12 ms and 4.92 ms used here are the
  straight line through NVIDIA's two figures, and are the twin's;
* the game reads input once per rendered frame. That is how a game loop
  works, and it is the happy path's own claim;
* NVIDIA does not publish Dynamic mode's switching rule. The rule above is
  this twin's reading;
* what the panel does with 228 or 174 frames in 240 slots is this twin's
  arithmetic. NVIDIA publishes no behaviour for it, and a variable-refresh
  display would follow the frames down instead of repeating them;
* scene render times are illustrative.

Same purity rule as the engine: no FastAPI, no IO, no timers, no randomness.
"""

from __future__ import annotations

from .anatomy import ANATOMY
from .engine import (
    FIXED_SHARE_STEPS,
    max_rendered_fps,
    native_fps,
    run_steps,
    speedup_vs_native,
)
from .leveling import L
from .models import PixelState, ScenarioInfo, SourceLink

DEFAULT_SCENARIO_ID = "one-second"
SCENARIO_ID = "input-starved"

PHASE_ORDER = ["steady", "heavier", "ceiling", "starved"]


def _source(fragment: str) -> SourceLink:
    """One of the map's own sources, by a piece of its URL, so the scenario
    cites nothing the twin has not already read."""
    return next(s for s in ANATOMY.sources if fragment in s.url)


_SOURCES = [
    _source("dlss-4-5-dynamic-multi-frame-generation-6x-mode-released"),
    _source("DLSS-FG%20Programming%20Guide"),
    _source("RTX%20UI%20Developer%20Guidelines"),
]

HAPPY = ScenarioInfo(
    id=DEFAULT_SCENARIO_ID,
    name="One second of pixels",
    summary=(
        "One second on a 4K, 240 Hz display, built up a stage at a time "
        "until 1 pixel in 16 is rendered, at NVIDIA's published model costs."
    ),
    hero_metric="rendered share of displayed pixels",
    holds="Every displayed pixel is rendered, upscaled or generated.",
    basis=(
        "The 15 of 16 and 23 of 24 figures are NVIDIA's, and so are the two "
        "model run times (GeForce RTX 5090, 4K: 1.05 ms Super Resolution, "
        "3.32 ms 4X frame generation). The scene's render time is "
        "illustrative, and the 6X generation time is the twin's extension "
        "of NVIDIA's 2X and 4X figures."
    ),
    sources=[_source("dlss4-multi-frame-generation-ai-innovations")],
)

SCENARIO = ScenarioInfo(
    id=SCENARIO_ID,
    name="The input starves",
    summary=(
        "Dynamic mode fills the panel with 5X and then 6X while the game "
        "reads input 48, then 40 times a second. The scene keeps getting "
        "heavier, no multiplier is left, and the panel goes short: 228 "
        "frames, then 174."
    ),
    hero_metric="input reads a second",
    holds=(
        "Input is read once per rendered frame on every step, and rendered "
        "plus upscaled plus generated pixels equal the displayed pixels "
        "exactly. The frames the panel does not get are counted as a row."
    ),
    basis=(
        "Documented by NVIDIA: the 5X and 6X modes, that Dynamic Multi "
        "Frame Generation changes the multiplier as the game runs, that "
        "the newest rendered frame is held back, and the model run times "
        "for Super Resolution and for 2X and 4X frame generation on a "
        "GeForce RTX 5090 at 4K. This twin's reading: which multiplier "
        "Dynamic mode picks, the 5X and 6X run times (a straight line "
        "through NVIDIA's two figures), and what the panel does with 228 "
        "or 174 frames. Scene render times are illustrative."
    ),
    sources=_SOURCES,
)

FIXED_SHARE_ID = "fixed-share"

FIXED_SHARE_PHASES = ["share-0", "share-20", "share-40", "share-60"]

#: The sentence the what-if is about, said once.
FIXED_SHARE_SENTENCE = (
    "Part of every frame does not depend on how many pixels you render; the "
    "larger that part, the less a lower render scale buys."
)

FIXED_SHARE_INFO = ScenarioInfo(
    id=FIXED_SHARE_ID,
    name="Part of the frame does not shrink",
    summary=FIXED_SHARE_SENTENCE,
    hero_metric="frame rate with every output pixel rendered",
    holds=(
        "The 1080p frame costs the same on every step, so the frames "
        "Performance mode delivers do not change. Only the native 4K "
        "comparison moves."
    ),
    basis=(
        "The fixed share is illustrative: a dial, not a measured value, and "
        "it differs by game and by graphics card. The 1.05 ms Super "
        "Resolution time is NVIDIA's RTX 5090 figure at 4K, and the scene's "
        "12.5 ms at 1080p is the twin's illustrative figure."
    ),
    sources=[_source("DLSS_Programming_Guide")],
)

SCENARIOS = [HAPPY, SCENARIO, FIXED_SHARE_INFO]


def _share_step(phase: str, f: float) -> dict:
    """One step of the what-if. Every number in the prose is computed."""
    fps = max_rendered_fps("standard", "performance", 1, True, False, f)
    native = native_fps("standard", f)
    frame_ms = 1000 / native
    times = speedup_vs_native("standard", "performance", f)
    ultra = speedup_vs_native("standard", "ultra-performance", f)
    part = round(f * 100)
    label = (
        f"{part}% of the 1080p frame fixed (illustrative): native 4K "
        f"{frame_ms:g} ms, Performance {times:.2f}x faster"
    )
    return dict(
        phase=phase,
        label=label,
        description=L(
            novice=(
                f"Suppose {part} of every 100 parts of the work on a small "
                "picture would be there however big the picture was: moving "
                "the characters, casting shadows, running the game's rules. "
                "That share is made up, to show what it does. Then a "
                f"full-size picture takes {frame_ms:g} thousandths of a "
                f"second, about {native:.0f} pictures a second. With DLSS "
                "Performance the card draws small pictures and enlarges "
                f"them, {fps} a second on every step of this story. So "
                f"DLSS makes each picture {times:.2f} times faster here. "
                + FIXED_SHARE_SENTENCE
            ),
            standard=(
                f"A fixed share of {part}% (illustrative): that part of the "
                "12.5 ms the scene costs at 1080p does not scale with "
                "pixels, and the rest does. Native 4K is then "
                f"{frame_ms:g} ms a frame, {native:.1f} frames a second. "
                "Performance mode renders 1080p, where the cost is 12.5 ms "
                "whatever the share, plus 1.05 ms of Super Resolution "
                f"(NVIDIA, RTX 5090): {fps} whole frames fit in the second. "
                f"The speedup over native is {times:.2f}x for Performance "
                f"and {ultra:.2f}x for Ultra Performance. "
                + FIXED_SHARE_SENTENCE
            ),
            expert=(
                f"f = {f:g} (illustrative): native {frame_ms:g} ms, "
                f"Performance {times:.2f}x, Ultra Performance {ultra:.2f}x, "
                f"{fps} rendered fps."
            ),
        ),
        scene="standard", mode="performance", fps=fps, mult=1,
        upscaling=True, generating=False, paced=False, on_panel=True,
        duration=1000, cost=1, fixed_share=f,
    )


def simulate_fixed_share() -> list[PixelState]:
    """Performance mode, Super Resolution only, at each fixed share."""
    return run_steps(
        [_share_step(p, f) for p, f in zip(FIXED_SHARE_PHASES, FIXED_SHARE_STEPS)]
    )


def _steps() -> list[dict]:
    """The failure as a list of stages, before the ledgers are run."""
    return [
        dict(
            phase="steady",
            label="Dynamic mode picks 5X: 48 rendered, 240 on the panel",
            description=L(
                novice=(
                    "The main story ends with the game drawing 59 small "
                    "pictures a second and DLSS making three more for "
                    "each, 236 in all, four short of what the screen can "
                    "show. This story turns one more feature on, Dynamic "
                    "Multi Frame Generation, which picks the number of "
                    "made pictures by itself. It makes four for each "
                    "drawn one. Now the game only has to draw 48 "
                    "pictures a second: 48 drawn plus 192 made is 240, "
                    "one for every time the screen can refresh. The "
                    "picture is smoother than before. But the game looks "
                    "at your mouse and keyboard once for each picture it "
                    "draws itself, so 48 times a second where it was 59. "
                    "Keep an eye on that 48 and on the 240. In the next "
                    "step one of them moves and the other does not."
                ),
                standard=(
                    "The main trace's scene with Dynamic Multi Frame "
                    "Generation on. At a fixed 4X the second holds 59 "
                    "rendered frames and 236 on the panel, because a "
                    "frame costs 16.87 ms at NVIDIA's published model "
                    "times. 5X needs only 48 rendered frames to fill "
                    "240 slots, and 48 fit easily (a frame costs 12.5 + "
                    "1.05 + 4.12 = 17.67 ms, so 56 would). So Dynamic "
                    "mode, as this twin reads it, takes 5X: 48 + 192 = "
                    "240, one frame per refresh slot. The ledger closes "
                    "on the panel: 99,532,800 rendered + 298,598,400 "
                    "upscaled + 1,592,524,800 generated = 1,990,656,000, "
                    "a rendered share of 1 in 20. Input is read once per "
                    "rendered frame, 48 times a second, every 20.833 ms, "
                    "where the fixed 4X read it 59 times; the hold-back "
                    "is four display intervals, 16.667 ms. The four "
                    "extra frames on the panel were bought with 11 input "
                    "reads a second. The 4.12 ms for 5X is the twin's "
                    "straight line through NVIDIA's 2X and 4X figures, "
                    "and the choice of 5X is the twin's reading; NVIDIA "
                    "publishes neither."
                ),
                expert="Dynamic: 48 x 5X = 240 Hz shown. Input 48 Hz (59 at fixed 4X). Share 1/20.",
            ),
            scene="standard", mode="performance", fps=48, mult=5,
            upscaling=True, generating=True, paced=True, on_panel=True,
            duration=1000, cost=1,
        ),
        dict(
            phase="heavier",
            label="A heavier scene: 40 rendered, 6X, still 240 on the panel",
            description=L(
                novice=(
                    "The game moves somewhere harder to draw. Each small "
                    "picture takes longer. Making four pictures for each "
                    "drawn one would now leave the screen a few short, "
                    "so the feature moves to its highest setting, six "
                    "times: five made pictures for each drawn one. The "
                    "game draws 40. 40 drawn plus 200 made is 240, so "
                    "the screen is exactly as smooth as before and "
                    "nothing on it looks wrong. A frame-rate counter "
                    "would read 240, the same as a moment ago. But the "
                    "game still looks at your hands once per picture it "
                    "draws, and that is now 40 times a second. The "
                    "picture did not change. How often the game listens "
                    "to you did. There is also no higher setting than "
                    "six. The next drop has nothing left to hide behind."
                ),
                standard=(
                    "The scene costs 16 ms per rendered frame "
                    "(illustrative). At 5X a frame would take 16 + 1.05 "
                    "+ 4.12 = 21.17 ms, 47 would fit, and 47 x 5 = 235 "
                    "does not fill the panel. At 6X a frame takes 21.97 "
                    "ms, 45 would fit, and the panel needs 40. So "
                    "Dynamic mode goes to 6X, the highest multiplier "
                    "DLSS 4.5 has: 40 + 200 = 240. The pixel ledger "
                    "closes on the same total with different terms: "
                    "82,944,000 rendered + 248,832,000 upscaled + "
                    "1,658,880,000 generated = 1,990,656,000, a rendered "
                    "share of 1 in 24. The displayed rate has not moved. "
                    "Input is read 40 times a second, every 25 ms, and "
                    "the newest rendered frame is held back five display "
                    "intervals, 20.833 ms. This is the failure: the "
                    "number a frame-rate counter shows stayed at 240 "
                    "while the number the player's hands feel fell from "
                    "48 to 40, and from 59 before Dynamic mode was on. "
                    "Input was never generated, on any step. NVIDIA "
                    "documents that Dynamic mode changes the multiplier "
                    "as the game runs. That it picks 6X here, and the "
                    "5X and 6X run times, are this twin's reading; "
                    "NVIDIA publishes neither."
                ),
                expert="40 x 6X = 240 Hz shown. Input 40 Hz. Share 1/24. Hold-back 20.8 ms. No multiplier above 6X.",
            ),
            scene="heavier", mode="performance", fps=40, mult=6,
            upscaling=True, generating=True, paced=True, on_panel=True,
            duration=1000, cost=2,
        ),
        dict(
            phase="ceiling",
            label="Heavier again: 38 rendered at 6X, 228 frames for 240 slots",
            description=L(
                novice=(
                    "Harder still. The card can draw 38 pictures a "
                    "second, and the feature is already at six times, "
                    "its highest setting. 38 drawn plus 190 made is 228, "
                    "and the screen has 240 turns to fill. Twelve of "
                    "them get no new picture. It is a small gap, and "
                    "you might not see it. The game now looks at your "
                    "hands 38 times a second. That number has been "
                    "falling all along, from 59 to 48 to 40 to 38, and "
                    "this is the first step on which the picture "
                    "admits anything changed. The sums still work: "
                    "every pixel shown was drawn, filled in or made, "
                    "and the twelve missing pictures are counted, not "
                    "hidden."
                ),
                standard=(
                    "20 ms per rendered frame (illustrative). With the "
                    "multiplier already at 6X a frame costs 20 + 1.05 + "
                    "4.92 = 25.97 ms, and 38 fit in the second: 38 + "
                    "190 = 228 frames for 240 refresh slots. This is "
                    "the same step the main trace ends on. The ledger "
                    "closes on what was displayed, 78,796,800 rendered "
                    "+ 236,390,400 upscaled + 1,575,936,000 generated = "
                    "1,891,123,200, with 1 pixel in 24 rendered, and "
                    "the shortfall is its own row: 99,532,800 pixels, "
                    "exactly 12 frames. Input is read 38 times a "
                    "second, every 26.316 ms, and the hold-back is five "
                    "intervals of the slightly slower output, 21.93 ms. "
                    "The displayed rate has lost 12 frames in 240. The "
                    "input rate has lost 21 reads in 59 since the fixed "
                    "4X of the main trace. There is no multiplier above "
                    "6X, so from here every rendered frame lost costs "
                    "the panel six."
                ),
                expert="38 x 6X = 228 of 240 slots. 12 frames short, counted. Input 38 Hz.",
            ),
            scene="heavy", mode="performance", fps=38, mult=6,
            upscaling=True, generating=True, paced=True, on_panel=True,
            duration=1000, cost=3,
        ),
        dict(
            phase="starved",
            label="29 rendered at 6X: 174 frames for 240 slots",
            description=L(
                novice=(
                    "One more step down. The card draws 29 pictures a "
                    "second, and the feature is still at six times. "
                    "29 drawn plus 145 made is 174, and the screen has "
                    "240 turns to fill. Sixty-six of them get no new "
                    "picture. On an ordinary screen the last picture is "
                    "shown again in those turns, which looks uneven. A "
                    "screen that can change its own pace would slow to "
                    "174 instead. Either way the counter has plainly "
                    "dropped, and the picture now admits what your "
                    "hands already knew. The game looks at them 29 "
                    "times a second, half as often as it did before "
                    "any of this began. The sums still work: every "
                    "pixel shown was drawn, filled in or made, and the "
                    "missing sixty-six pictures are counted, not "
                    "hidden. What the screen does with the empty turns "
                    "is this page's own working. NVIDIA does not "
                    "describe it."
                ),
                standard=(
                    "28 ms per rendered frame (illustrative), 33.97 ms "
                    "with the models, and 29 frames a second, with the "
                    "multiplier at its 6X ceiling: 29 + 145 = 174 "
                    "frames for 240 refresh slots. The ledger still "
                    "closes on what was displayed, 60,134,400 rendered "
                    "+ 180,403,200 upscaled + 1,202,688,000 generated = "
                    "1,443,225,600, and the shortfall is its own row: "
                    "547,430,400 pixels, exactly 66 frames, short of "
                    "the panel's 1,990,656,000. Input is read 29 times "
                    "a second, every 34.483 ms, under half the 59 of "
                    "the main trace, and the hold-back is five "
                    "intervals of the slower output, 28.736 ms. Two "
                    "steps hid the falling render rate behind a "
                    "constant 240 and a third let only 12 frames show. "
                    "This one cannot. What a panel does with 174 "
                    "frames in 240 slots is this twin's arithmetic: a "
                    "fixed-refresh panel repeats frames unevenly and a "
                    "variable-refresh one follows the frames down. "
                    "NVIDIA publishes neither for this case."
                ),
                expert="29 x 6X = 174 of 240 slots. 66 frames short, counted. Input 29 Hz.",
            ),
            scene="heaviest", mode="performance", fps=29, mult=6,
            upscaling=True, generating=True, paced=True, on_panel=True,
            duration=1000, cost=3,
        ),
    ]


def simulate_input_starved() -> list[PixelState]:
    """The input-starved scenario as pure data."""
    return run_steps(_steps())
