"""Failure scenario: the game gets heavier and the input starves.

A second pure trace over the same pipeline map as ``engine.simulate()``. It
does not rebuild the pipeline: step 0 is the finished one, 60 rendered
frames a second multiplied by four onto a 240 Hz panel. Then the scene gets
heavier three times. Dynamic Multi Frame Generation raises the multiplier
to 5X and then to 6X, so the panel keeps its 240 frames while the game
reads the player's hands 60, then 48, then 40 times a second. On the last
step the renderer falls to 30 frames a second, 6X is the highest multiplier
there is, and the panel gets 180 frames for 240 slots.

Every number is computed by the same ledgers as the happy path
(``engine.run_steps``); this module authors only which scene, frame rate
and multiplier each step has, and the prose.

What is sourced and what is not:

* 5X and 6X exist and are RTX 50 Series only; Dynamic Multi Frame Generation
  changes the multiplier while the game runs (NVIDIA, DLSS 4.5 pages and the
  RTX UI guidelines, which list "Dynamic, 3x - 6x");
* frame generation is interpolation and holds the newest rendered frame back
  (NVIDIA, DLSS Frame Generation programming guide);
* the game reads input once per rendered frame. That is how a game loop
  works, and it is the happy path's own claim;
* NVIDIA does not publish Dynamic mode's switching rule. That it would pick
  5X at 48 frames a second and 6X at 40 is this twin's reading;
* what the panel does with 180 frames in 240 slots is this twin's
  arithmetic. NVIDIA publishes no behaviour for it, and a variable-refresh
  display would follow the frames down instead of repeating them;
* scene costs, frame rates and every microsecond are illustrative.

Same purity rule as the engine: no FastAPI, no IO, no timers, no randomness.
"""

from __future__ import annotations

from .anatomy import ANATOMY
from .engine import run_steps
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
        "until 1 pixel in 16 is rendered."
    ),
    hero_metric="rendered share of displayed pixels",
    holds="Every displayed pixel is rendered, upscaled or generated.",
    basis=(
        "The 15 of 16 and 23 of 24 figures are NVIDIA's. Scene costs, frame "
        "rates and microseconds are illustrative."
    ),
    sources=[_source("dlss4-multi-frame-generation-ai-innovations")],
)

SCENARIO = ScenarioInfo(
    id=SCENARIO_ID,
    name="The input starves",
    summary=(
        "The scene gets heavier three times. The multiplier rises to keep "
        "240 frames on the panel while the game reads input 60, 48, then 40 "
        "times a second. At 30 rendered frames no multiplier is left and "
        "the panel goes short."
    ),
    hero_metric="input reads a second",
    holds=(
        "Input is read once per rendered frame on every step, and rendered "
        "plus upscaled plus generated pixels equal the displayed pixels "
        "exactly. The frames the panel does not get are counted as a row."
    ),
    basis=(
        "Documented by NVIDIA: the 5X and 6X modes, that Dynamic Multi "
        "Frame Generation changes the multiplier as the game runs, and "
        "that the newest rendered frame is held back. This twin's reading: "
        "which multiplier Dynamic mode picks at each frame rate, and what "
        "the panel does with 180 frames. Scene costs and frame rates are "
        "illustrative."
    ),
    sources=_SOURCES,
)

SCENARIOS = [HAPPY, SCENARIO]


def _steps() -> list[dict]:
    """The failure as a list of stages, before the ledgers are run."""
    return [
        dict(
            phase="steady",
            label="60 rendered frames, four shown for each: 240 on the panel",
            description=L(
                novice=(
                    "This story starts where the main one finishes its "
                    "build. The game draws 60 small pictures a second. "
                    "DLSS fills each one out to the full screen and then "
                    "makes three more pictures for each, so the screen "
                    "gets 240 pictures a second, one for every time it "
                    "can refresh. The game looks at your mouse and "
                    "keyboard once for each picture it draws itself, so "
                    "60 times a second. Keep an eye on that 60 and on the "
                    "240. In the next steps one of them moves and the "
                    "other does not."
                ),
                standard=(
                    "The finished pipeline, as the main trace leaves it "
                    "on the panel. The renderer makes 60 frames a second "
                    "at 1920 x 1080, Super Resolution fills each to 4K, "
                    "and Multi Frame Generation at 4X adds three frames "
                    "per rendered one: 60 + 180 = 240, one frame per "
                    "refresh slot. The ledger closes at 124,416,000 "
                    "rendered + 373,248,000 upscaled + 1,492,992,000 "
                    "generated = 1,990,656,000. Input is read once per "
                    "rendered frame, 60 times a second, every 16.667 ms. "
                    "Those two rates, 240 shown and 60 read, are what "
                    "this scenario pulls apart."
                ),
                expert="60 x 4X = 240 Hz shown. Input 60 Hz. Ledger closes on the panel total.",
            ),
            scene="standard", mode="performance", fps=60, mult=4,
            upscaling=True, generating=True, paced=True, on_panel=True,
            duration=1000, cost=1,
        ),
        dict(
            phase="heavier",
            label="A heavier scene: 48 rendered, 5X, still 240 on the panel",
            description=L(
                novice=(
                    "The game moves somewhere harder to draw. Each small "
                    "picture takes longer, and the card now manages 48 a "
                    "second where it managed 60. Dynamic Multi Frame "
                    "Generation notices the gap and makes four pictures "
                    "for each drawn one instead of three. 48 drawn plus "
                    "192 made is 240, so the screen is exactly as smooth "
                    "as before and nothing on it looks wrong. But the "
                    "game still looks at your hands once per picture it "
                    "draws, and that is now 48 times a second. The "
                    "picture did not change. How often the game listens "
                    "to you did."
                ),
                standard=(
                    "The scene costs 16 ms per rendered frame "
                    "(illustrative), so the renderer reaches 48 frames a "
                    "second. Dynamic Multi Frame Generation raises the "
                    "multiplier to 5X: 48 + 192 = 240, and the panel "
                    "still gets one frame per slot. The pixel ledger "
                    "closes on the same total with different terms: "
                    "99,532,800 rendered + 298,598,400 upscaled + "
                    "1,592,524,800 generated = 1,990,656,000, a rendered "
                    "share of 1 in 20. Input is still read once per "
                    "rendered frame, so 48 times a second, every "
                    "20.833 ms, and the newest rendered frame is held "
                    "back four display intervals, 16.667 ms. NVIDIA "
                    "documents that Dynamic mode changes the multiplier "
                    "as the game runs. That it picks 5X here is this "
                    "twin's reading; NVIDIA does not publish the rule."
                ),
                expert="48 x 5X = 240 Hz shown. Input 48 Hz. Share 1/20. Hold-back 16.7 ms.",
            ),
            scene="heavier", mode="performance", fps=48, mult=5,
            upscaling=True, generating=True, paced=True, on_panel=True,
            duration=1000, cost=2,
        ),
        dict(
            phase="ceiling",
            label="Heavier again: 40 rendered, 6X, the last multiplier",
            description=L(
                novice=(
                    "Harder still. The card draws 40 pictures a second. "
                    "The feature moves to its highest setting, six "
                    "times: five made pictures for each drawn one. 40 "
                    "plus 200 is 240, so the screen still shows a new "
                    "picture every time it refreshes. A frame-rate "
                    "counter would read 240, the same as two steps ago. "
                    "The game now looks at your hands 40 times a second, "
                    "a third less often than at the start, and each "
                    "thing you do waits longer before it reaches the "
                    "screen. Nothing you can see says so. There is also "
                    "no higher setting than six. The next drop has "
                    "nothing left to hide behind."
                ),
                standard=(
                    "20 ms per rendered frame (illustrative) and 40 "
                    "frames a second. Dynamic mode goes to 6X, the "
                    "highest multiplier DLSS 4.5 has: 40 + 200 = 240. "
                    "The ledger closes again, 82,944,000 + 248,832,000 + "
                    "1,658,880,000 = 1,990,656,000, with 1 pixel in 24 "
                    "rendered. The displayed rate has not moved in three "
                    "steps. The input rate has fallen from 60 to 48 to "
                    "40 reads a second, a third of them gone, and the "
                    "hold-back has grown from 12.5 ms to 20.833 ms. This "
                    "is the failure: the number a frame-rate counter "
                    "shows stayed at 240 while the number the player's "
                    "hands feel fell by a third. Input was never "
                    "generated, on any step. It is read once per "
                    "rendered frame, and there are fewer of those."
                ),
                expert="40 x 6X = 240 Hz shown. Input 40 Hz, down a third. No multiplier above 6X.",
            ),
            scene="heavy", mode="performance", fps=40, mult=6,
            upscaling=True, generating=True, paced=True, on_panel=True,
            duration=1000, cost=3,
        ),
        dict(
            phase="starved",
            label="30 rendered at 6X: 180 frames for 240 slots",
            description=L(
                novice=(
                    "One more step down. The card draws 30 pictures a "
                    "second, and the feature is already at six times. "
                    "30 drawn plus 150 made is 180, and the screen has "
                    "240 turns to fill. Sixty of them get no new "
                    "picture. On an ordinary screen the last picture is "
                    "shown again in those turns, which looks uneven. A "
                    "screen that can change its own pace would slow to "
                    "180 instead. Either way the counter finally drops, "
                    "and it is the first time the picture admits what "
                    "your hands already knew. The game looks at them 30 "
                    "times a second now, half as often as at the start. "
                    "The sums still work: every pixel shown was drawn, "
                    "filled in or made, and the missing sixty pictures "
                    "are counted, not hidden. What the screen does with "
                    "the empty turns is this page's own working. NVIDIA "
                    "does not describe it."
                ),
                standard=(
                    "28 ms per rendered frame (illustrative) and 30 "
                    "frames a second, with the multiplier already at "
                    "its 6X ceiling: 30 + 150 = 180 frames for 240 "
                    "refresh slots. The ledger still closes on what was "
                    "displayed, 62,208,000 rendered + 186,624,000 "
                    "upscaled + 1,244,160,000 generated = "
                    "1,492,992,000, and the shortfall is its own row: "
                    "497,664,000 pixels, exactly 60 frames, short of "
                    "the panel's 1,990,656,000. Input is read 30 times "
                    "a second, every 33.333 ms, half the rate at the "
                    "start, and the hold-back is five intervals of the "
                    "slower output, 27.778 ms. Three steps hid the "
                    "falling render rate behind a constant 240. This "
                    "one cannot. What a panel does with 180 frames in "
                    "240 slots is this twin's arithmetic: a "
                    "fixed-refresh panel repeats frames unevenly and a "
                    "variable-refresh one follows the frames down. "
                    "NVIDIA publishes neither for this case."
                ),
                expert="30 x 6X = 180 of 240 slots. 60 frames short, counted. Input 30 Hz.",
            ),
            scene="heaviest", mode="performance", fps=30, mult=6,
            upscaling=True, generating=True, paced=True, on_panel=True,
            duration=1000, cost=3,
        ),
    ]


def simulate_input_starved() -> list[PixelState]:
    """The input-starved scenario as pure data."""
    return run_steps(_steps())
