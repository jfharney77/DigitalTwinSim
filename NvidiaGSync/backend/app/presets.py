"""The equations the graded labs test, and the default scenario.

Pure data, like the engine: no FastAPI, no IO. The rules are the engine's
own (``present_variable``); the hold limit, the frame times and the rule
that places repeat scans are illustrative, as they are everywhere in this
twin.
"""

from __future__ import annotations

from .leveling import L
from .models import Explain, Scenario

#: The trace's own panel and its own frame list.
DEFAULT_SCENARIO = Scenario()

EXPLAINS: list[Explain] = [
    Explain(
        id="work-rate",
        title="Delivered work",
        equation="frames shown per second = frames shown ÷ elapsed time",
        explanation=L(
            standard=(
                "The work a display chain delivers is frames reaching the "
                "screen. This twin divides the frames shown on the "
                "variable-refresh path by the time the run took, waits "
                "included. A run with no frames delivers nothing, and a "
                "cap set far below what the GPU can do delivers less. It "
                "is an illustrative measure, not a benchmark."
            ),
            novice=(
                "The point of all this hardware is to put new pictures on "
                "the screen. So the work done is the number of frames "
                "shown, divided by how long the run took, including any "
                "time frames spent waiting. If the game draws nothing, the "
                "figure is zero. If you slow the game down a lot, the "
                "figure drops. It is a simple yardstick for this model, "
                "not a measurement of a real monitor."
            ),
            expert="frames ÷ elapsed on the VRR path, waits included. Idle is 0. Illustrative.",
        ),
    ),
    Explain(
        id="range",
        title="The panel's range",
        equation="in range: 1 ÷ maximum Hz ≤ frame time ≤ 1 ÷ minimum Hz",
        explanation=L(
            standard=(
                "A scan takes one period at the panel's maximum rate, and "
                "the panel may not be left longer than one period at its "
                "minimum rate. A frame whose time falls between the two "
                "is in range: the display starts its scan when the frame "
                "arrives, so it neither waits nor tears. The hold limit "
                "used here is illustrative."
            ),
            novice=(
                "A monitor needs a certain time to draw one picture from "
                "top to bottom, and that sets the fastest it can go. It "
                "also cannot leave a picture on screen for too long "
                "without drawing again, and that sets the slowest. A "
                "frame that takes a time between those two limits is in "
                "range. The monitor just waits for it and draws it when "
                "it arrives. The slow limit in this model is a made-up "
                "example."
            ),
            expert="scan period ≤ t ≤ hold limit: scan starts on arrival. Hold limit illustrative.",
        ),
    ),
    Explain(
        id="ceiling",
        title="Above the ceiling",
        equation="wait above the ceiling = time left in the scan under way",
        explanation=L(
            standard=(
                "A frame that finishes sooner than one scan takes arrives "
                "while the previous scan is still under way. With V-SYNC "
                "on it waits for that scan to finish; with V-SYNC off it "
                "is switched in mid-scan and tears. Variable refresh "
                "cannot help, because the display has no earlier moment "
                "to start."
            ),
            novice=(
                "If the game finishes a frame before the monitor has "
                "finished drawing the last one, the monitor is busy. The "
                "new frame either waits until the drawing is done, or it "
                "is swapped in halfway down the screen, which shows as a "
                "tear. A monitor that waits for the game cannot fix this, "
                "because the problem is the monitor not being ready."
            ),
            expert="t < scan period: the frame lands mid-scan. Wait the remainder or tear.",
        ),
    ),
    Explain(
        id="frame-cap",
        title="A frame-rate cap",
        equation="capped frame time = the larger of render time and 1 ÷ cap",
        explanation=L(
            standard=(
                "A cap stops the GPU starting the next frame until one "
                "cap period has passed, so no frame is delivered faster "
                "than the cap. Set at or under the panel's maximum, it "
                "keeps every fast frame inside the range. Set lower than "
                "it needs to be, it holds back frames the display could "
                "have shown."
            ),
            novice=(
                "A frame-rate cap is a speed limit for the game. It makes "
                "any frame that would be ready too soon take at least a "
                "set time. If the limit is no higher than the fastest the "
                "monitor can draw, no frame arrives while the monitor is "
                "still busy. If the limit is lower than it has to be, the "
                "game is slowed for nothing."
            ),
            expert="t' = max(t, 1 ÷ cap). Cap ≤ max Hz removes above-range frames; lower costs frames.",
        ),
    ),
    Explain(
        id="floor",
        title="Below the floor",
        equation="repeat spacing = last frame interval ÷ n, with n the smallest whole number that fits the hold limit",
        explanation=L(
            standard=(
                "When a frame takes longer than the hold limit, the "
                "display scans the previous frame again. This twin spaces "
                "the repeats by dividing the last frame interval by the "
                "smallest whole number that brings it inside the range. "
                "The interval is a guess about the next frame, so a frame "
                "can arrive during a repeat and wait for it: a collision. "
                "The placement rule is this twin's reading, not a "
                "published algorithm."
            ),
            novice=(
                "If the game is too slow, the monitor cannot wait any "
                "longer and draws the previous picture again. It has to "
                "guess when to do that, and this model guesses from how "
                "long the last frame took. Guesses can be wrong. When the "
                "new frame arrives in the middle of a repeat, it has to "
                "wait, and the model calls that a collision. The exact "
                "rule used here is this model's own and is not taken from "
                "any maker's documents."
            ),
            expert="t > hold: re-scan at interval ÷ n. A frame landing mid-repeat waits. Twin's own rule.",
        ),
    ),
    Explain(
        id="ledger",
        title="The time ledger closes",
        equation="elapsed = render time + time waited for the display",
        explanation=L(
            standard=(
                "On each of the three paths, every tick of the run was "
                "spent either rendering a frame or holding a finished "
                "frame back for the display. The engine keeps time in "
                "whole ticks, so the two sides agree exactly on every "
                "step."
            ),
            novice=(
                "All the time in a run goes to one of two things: the "
                "game drawing a frame, or a finished frame waiting for "
                "the monitor. Add those two and you get the length of the "
                "run exactly. The model counts time in whole steps so "
                "that the sum never comes out slightly off."
            ),
            expert="elapsed = render + wait per path, in integer ticks, every step.",
        ),
    ),
]

EXPLAINS_BY_ID = {e.id: e for e in EXPLAINS}
