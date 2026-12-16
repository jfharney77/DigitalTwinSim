"""Failure scenario: the same click in a CPU-bound game.

A second pure trace over the same map as ``engine.simulate()``. Nothing
breaks in it. What fails is the precondition: Reflex removes the wait
between a fast CPU and a slow GPU, and here the CPU is the slow side, so
there is no wait to remove. The trace is the engine's own frame-loop model
(``engine.ledger``) run on the engine's own CPU-bound machine
(``engine.CPU_BOUND``), with Reflex on and off. No number is authored here.

Same purity rule as the engine (AST-checked in ``tests/test_scenarios.py``):
no FastAPI, no IO, no timers, no randomness.

What is sourced and what is not. NVIDIA's Streamline Reflex programming
guide lists, in its supported-configurations table, a latency reduction
when the application is GPU bound and none when it is CPU bound, and
NVIDIA's Reflex 2 announcement says Reflex Low Latency is most effective
when a PC is GPU bottlenecked. Both are already cited by this twin. That
the saving is exactly zero, that the sleep is exactly zero and that the two
timelines agree to the half millisecond are properties of this twin's model.
As in the engine, the click's latency is an interval on one clock, not a sum
of stage times: the CPU's stages overlap (NVIDIA's statement; the amounts are
the twin's), so 8 ms of stage time spans 7 ms and the frame period is 7 ms.
The 2020 launch post also describes a Low Latency Boost setting that keeps
GPU clocks up when CPU-bound for a slight gain; the model has no clock
speeds and does not show it. Every millisecond is illustrative.
"""

from __future__ import annotations

from .ceiling import CEILING_INFO
from .engine import CPU_BOUND, STAGES, build_states, end_to_end, ledger
from .leveling import L
from .models import ClickState, ScenarioInfo, SourceLink

SCENARIO_ID = "cpu-bound"
DEFAULT_ID = "gpu-bound"

#: The scenario's phases: the click's nine ledger stages after the idle step.
#: The Frame Warp epilogue is not replayed.
PHASE_ORDER = ["idle", *STAGES]

_STREAMLINE = SourceLink(
    label=(
        "NVIDIA — Streamline Reflex programming guide, version 2.14.16 "
        "(supported-configurations table: CPU bound, no latency reduction)"
    ),
    url="https://github.com/NVIDIA-RTX/Streamline/blob/main/docs/ProgrammingGuideReflex.md",
)
_REFLEX2 = SourceLink(
    label=(
        "NVIDIA — Reflex 2 with Frame Warp (January 2025: most effective "
        "when a PC is GPU bottlenecked)"
    ),
    url="https://www.nvidia.com/en-us/geforce/news/reflex-2-even-lower-latency-gameplay-with-frame-warp",
)
_LAUNCH = SourceLink(
    label="NVIDIA — Introducing NVIDIA Reflex (September 2020: Low Latency Boost)",
    url="https://www.nvidia.com/en-us/geforce/news/reflex-low-latency-platform/",
)

GPU_BOUND_INFO = ScenarioInfo(
    id=DEFAULT_ID,
    name="GPU-bound game",
    summary=(
        "The GPU is the slower side. Reflex holds the CPU back before the "
        "input sample and the click's frame never waits in the render queue."
    ),
    hero_metric="waiting in render queue",
    basis=(
        "The mechanism follows NVIDIA's Reflex posts and SDK guide. Every "
        "millisecond is illustrative. Latency is read off one clock, not "
        "added up: NVIDIA says the stages overlap; by how much is the twin's."
    ),
    sources=[_REFLEX2],
)

SCENARIO = ScenarioInfo(
    id=SCENARIO_ID,
    name="CPU-bound game",
    summary=(
        "The CPU is the slower side. No frame ever queues, so Reflex has "
        "nothing to remove: the click takes the same time with it on or off."
    ),
    hero_metric="milliseconds Reflex saves",
    basis=(
        "Documented: NVIDIA's Streamline guide lists no latency reduction "
        "when CPU bound, and NVIDIA says Reflex is most effective when the "
        "PC is GPU bottlenecked. This twin's reading: the saving is exactly "
        "zero and the two timelines are identical, which is what its "
        "frame-loop model gives. NVIDIA's Low Latency Boost setting, which "
        "it says gives a slight gain when CPU-bound, is not modelled. "
        "Timings are illustrative."
    ),
    sources=[_STREAMLINE, _REFLEX2, _LAUNCH],
)

JITTER_ID = "jitter"

#: Not a failure: the exact-times click with a second study beside it
#: (``jitter_study.py``, DCI-180). No NVIDIA source describes a margin, so it
#: cites none.
JITTER_INFO = ScenarioInfo(
    id=JITTER_ID,
    name="Frame times that wobble",
    summary=(
        "Real frames do not all take the same time, so the sleep before the "
        "input sample needs a safety margin. The panel under the map shows "
        "what each margin costs in latency and in idle GPU."
    ),
    hero_metric="GPU time lost",
    basis=(
        "Not documented by NVIDIA: the jitter sizes, the latency weight and "
        "the margin rule are this twin's estimates and model. The trace "
        "itself is the GPU-bound click with exact frame times."
    ),
)

SCENARIOS = [GPU_BOUND_INFO, SCENARIO, JITTER_INFO, CEILING_INFO]


def _steps() -> list[dict]:
    return [
        dict(
            phase="idle",
            stage=None,
            label="A CPU-bound game, before the click",
            description=L(
                novice=(
                    "This is the same game on lighter settings, in a busy "
                    "scene. Two parts still take turns to make each picture: "
                    "the processor (the CPU) works out what happened, and "
                    "the graphics chip (the GPU) draws it. This time the "
                    "CPU is the slow one. Its three jobs take 4, 3 and 1 "
                    "thousandths of a second (milliseconds), and because "
                    "each starts half a millisecond before the last has "
                    "finished, they fill 7 milliseconds of clock time. The "
                    "GPU needs only 4. A game like that is called "
                    "CPU-bound, and it shows about 143 pictures every "
                    "second. NVIDIA Reflex is switched on, "
                    "exactly as before. Its job is to stop the CPU getting "
                    "ahead of the GPU. Here the CPU never gets ahead, so "
                    "Reflex makes it rest for 0 milliseconds. Nobody has "
                    "clicked yet. The numbers are made up to be plausible."
                ),
                standard=(
                    "The same shooter with the CPU as the bottleneck: "
                    "simulation, render submission and driver take 4, 3 and "
                    "1 ms, overlap by half a millisecond each and so span "
                    "7 ms, and the GPU takes 4 ms, so frames leave every "
                    "7 ms, about 143 per second. "
                    "Reflex Low Latency is on. The SDK's sleep is sized to "
                    "make the CPU's work land as the GPU comes free, and "
                    "here the GPU is already free 3 ms before the CPU's "
                    "first packets arrive, so the sleep is 0 ms. No click "
                    "yet: both clocks read zero. This is the engine's frame-loop "
                    "model run on its CPU-bound machine; every figure is "
                    "illustrative."
                ),
                expert=(
                    "CPU-bound: CPU span 7 ms (stages sum 8), GPU 4 ms, "
                    "~143 fps. Reflex on, sleep 0 ms. Clocks 0."
                ),
            ),
            active_regions=["sim", "submit", "driver", "gpu", "scanout", "panel"],
        ),
        dict(
            phase="peripheral",
            stage="peripheral",
            label="The switch closes, as before",
            description=L(
                novice=(
                    "The player presses the mouse button. The mouse takes "
                    "about 1 millisecond to be sure it was a real press, "
                    "and then waits about half a millisecond for its next "
                    "turn to talk to the PC. The click is 1.5 milliseconds "
                    "old when the computer hears of it. Nothing about the "
                    "game or about Reflex can change this part, so it is "
                    "the same number as in the other story."
                ),
                standard=(
                    "The button is pressed. The mouse's switch and "
                    "microcontroller take 1 ms and the report waits on "
                    "average 0.5 ms for the next USB poll at 1,000 Hz. The "
                    "click reaches the PC 1.5 ms old, the same as in the "
                    "GPU-bound trace, and the same with Reflex off."
                ),
                expert="Peripheral 1.5 ms. Same in both runs.",
            ),
            active_regions=["mouse"],
        ),
        dict(
            phase="sample",
            stage="sample",
            label="The click waits to be sampled, and nobody is resting",
            description=L(
                novice=(
                    "The game looks at the mouse once at the start of each "
                    "frame, and here a frame starts every 7 milliseconds. A "
                    "click lands at some moment between two looks, so on "
                    "average it waits half of that, 3.5 milliseconds. In the "
                    "other story Reflex had the CPU rest during this wait. "
                    "Here the CPU has no spare time to rest with. It is "
                    "busy with the frame before, and it looks at the mouse "
                    "the moment it is free. The click is 5 milliseconds "
                    "old, with Reflex on or off."
                ),
                standard=(
                    "The game samples input once per frame and a frame "
                    "starts every 7 ms, so an average click waits 3.5 ms in "
                    "the input buffer. In the GPU-bound trace this is where "
                    "the Reflex sleep sat. Here the sleep is 0 ms: the CPU "
                    "starts each frame the instant it finishes the last "
                    "one, because the GPU will be idle before it is done "
                    "either way. The pacer is not lit. Click age: 5 ms in "
                    "both runs."
                ),
                expert="Mean sample wait = 7/2 = 3.5 ms. Sleep 0. 5.0 ms both.",
            ),
            active_regions=["input-buffer"],
        ),
        dict(
            phase="simulate",
            stage="simulate",
            label="Simulation, the heavy part of this scene",
            description=L(
                novice=(
                    "The game reads the mouse and finds the click. Its "
                    "logic runs: the shot is fired and the world moves "
                    "forward one step. This scene has a lot going on, so "
                    "the logic takes 4 milliseconds, twice as long as in "
                    "the other story. The click is 9 milliseconds old. "
                    "Reflex does not make this work quicker."
                ),
                standard=(
                    "The game samples the click and runs the frame's "
                    "simulation: 4 ms here, where the GPU-bound scene "
                    "needed 2. This is work, and Reflex removes waiting, "
                    "not work. Click age: 9 ms in both runs."
                ),
                expert="Simulation 4 ms. 9.0 ms both.",
            ),
            active_regions=["sim", "latency-markers"],
        ),
        dict(
            phase="submit",
            stage="submit",
            label="Render submission",
            description=L(
                novice=(
                    "The game writes the list of drawing instructions for "
                    "the graphics chip. With so much on screen the list is "
                    "long, and writing it takes 3 milliseconds. It starts "
                    "half a millisecond before the game logic is finished, "
                    "so the click is 11.5 milliseconds old, not 12, with "
                    "Reflex on or off."
                ),
                standard=(
                    "The render thread issues the frame's draw calls: 3 ms "
                    "of render submission, starting 0.5 ms before "
                    "simulation ends. Still CPU work, the same in both "
                    "runs. Click age: 11.5 ms; the stage times so far add "
                    "to 12."
                ),
                expert="Render submission 3 ms, 0.5 ms overlap. 11.5 ms.",
            ),
            active_regions=["submit", "latency-markers"],
        ),
        dict(
            phase="driver",
            stage="driver",
            label="Driver, and the GPU is already waiting",
            description=L(
                novice=(
                    "The graphics driver translates the list into the "
                    "chip's own language, which takes 1 millisecond and "
                    "also starts half a millisecond early. That ends the "
                    "CPU's share: 7 milliseconds on the clock. The click "
                    "is 12 milliseconds old. Meanwhile the graphics chip "
                    "finished the last picture and sat for 3 milliseconds "
                    "with nothing to do, until the first part of this "
                    "frame reached it."
                ),
                standard=(
                    "The driver builds the GPU's command buffers: 1 ms, "
                    "overlapping submission by 0.5 ms, which completes the "
                    "CPU's 7 ms span. The click is 12 ms old in both runs. "
                    "The GPU finished the previous frame and stood idle "
                    "for 3 ms before this frame's first packets reached "
                    "it; it is the GPU that waits in this machine, not the "
                    "frame."
                ),
                expert="Driver 1 ms; CPU span 7 ms. GPU idle 3 ms. 12.0 ms.",
            ),
            active_regions=["driver", "latency-markers"],
        ),
        dict(
            phase="queue",
            stage="queue",
            label="The hand-off, and there was never a queue",
            description=L(
                novice=(
                    "The frame is ready and the graphics chip is free, so "
                    "the frame goes straight in. Time spent waiting: zero. "
                    "That is what Reflex promises. But look at the same "
                    "click with Reflex off: it also waits zero. A waiting "
                    "line only forms when the CPU makes frames faster than "
                    "the chip can draw them, and here it makes them slower. "
                    "Reflex has nothing to take away. Both clocks read 12 "
                    "milliseconds. This is the honest limit of the idea, "
                    "and NVIDIA says so too: its guide lists no gain when a "
                    "game is CPU-bound."
                ),
                standard=(
                    "The GPU was free when the frame's first packets "
                    "arrived, half a millisecond before the driver "
                    "finished, so rendering has already begun: 0 ms in the render "
                    "queue and 0 ms of back pressure. The counterfactual "
                    "with Reflex off reads the same 0 and 0, because a "
                    "queue forms only when the CPU outruns the GPU. Reflex "
                    "removes nothing here; there was no queue to remove. "
                    "NVIDIA's Streamline guide lists no latency reduction "
                    "when CPU bound. That the two runs agree exactly is "
                    "this twin's model; NVIDIA's Low Latency Boost, a "
                    "slight gain from holding GPU clocks up, is not "
                    "modelled. Click age: 12 ms in both."
                ),
                expert="Queue 0, back pressure 0, in both runs. 12.0 ms both.",
            ),
            active_regions=["driver", "gpu"],
        ),
        dict(
            phase="render",
            stage="render",
            label="GPU render, four milliseconds",
            description=L(
                novice=(
                    "The graphics chip draws the picture in 4 milliseconds. "
                    "It could draw more pictures than this each second, but "
                    "it only gets a new one from the CPU every 7 "
                    "milliseconds, so the game stays at about 143 frames a "
                    "second with Reflex on or off. The click is 15.5 "
                    "milliseconds old."
                ),
                standard=(
                    "The GPU executes the frame: 4 ms. It is not the "
                    "bottleneck, so the frame rate is set by the CPU's 7 ms "
                    "and is about 143 per second in both runs. Click age: "
                    "15.5 ms in both runs."
                ),
                expert="GPU 4 ms; ~143 fps both. 15.5 ms.",
            ),
            active_regions=["gpu", "latency-markers"],
        ),
        dict(
            phase="scanout",
            stage="scanout",
            label="Scanout",
            description=L(
                novice=(
                    "The finished picture is sent down the cable to the "
                    "monitor, line by line from the top. Reaching the "
                    "middle of the screen, where the player is aiming, "
                    "takes about 2 milliseconds. The click is 17.5 "
                    "milliseconds old."
                ),
                standard=(
                    "The frame is scanned out to the 240 Hz "
                    "variable-refresh monitor; mid-screen is about 2 ms "
                    "away. Reflex does not act here. Click age: 17.5 ms in "
                    "both runs."
                ),
                expert="Scanout 2 ms. 17.5 ms.",
            ),
            active_regions=["scanout", "panel"],
        ),
        dict(
            phase="photons",
            stage="photons",
            label="Photons: 19 ms with Reflex, 19 ms without",
            description=L(
                novice=(
                    "The monitor changes its pixels, which takes 1.5 "
                    "milliseconds, and the muzzle flash is on the screen, "
                    "19 milliseconds after the press. Adding the stage "
                    "times would give more: 1.5 for the mouse, 3.5 waiting "
                    "to be noticed, 4 for the game logic, 3 to list the "
                    "drawing, 1 for the driver, 0 in the waiting line, 4 "
                    "for the graphics chip, 2 down the cable and 1.5 in "
                    "the monitor come to 20.5, because three stages each "
                    "started half a millisecond early. The clock says 19. "
                    "With Reflex off the clock says the same 19, stage for "
                    "stage. Reflex saved 0 "
                    "milliseconds, because the thing it removes was never "
                    "there. To make this click faster you would need a "
                    "faster processor or a lighter scene."
                ),
                standard=(
                    "The display takes 1.5 ms and light leaves the panel "
                    "19 ms after the click, read off the clock. The stage "
                    "times add to 1.5 + 3.5 + 4 + 3 + 1 + 0 + 4 + 2 + 1.5 = "
                    "20.5 ms, which overshoots by the 1.5 ms of overlap. "
                    "The run with Reflex off has the same nine stages at "
                    "the same times and the same 19 ms; the saving is 0 ms "
                    "and the frame rate is about 143 per second in both. "
                    "Documented: NVIDIA lists no "
                    "latency reduction when CPU bound and calls Reflex most "
                    "effective when GPU bottlenecked. The twin's reading: "
                    "the saving is exactly zero, which is what its model "
                    "gives, and the overlap amounts, which NVIDIA does not "
                    "publish. Figures are illustrative."
                ),
                expert="19.0 ms end to end (stage sum 20.5); cf 19.0 ms; saved 0; ~143 fps both.",
            ),
            active_regions=[
                "mouse", "input-buffer", "sim", "submit", "driver", "gpu",
                "scanout", "panel",
            ],
        ),
    ]


def simulate_cpu_bound() -> list[ClickState]:
    """The click's journey on the CPU-bound machine, both timelines run."""
    return build_states(
        _steps(), ledger("reflex", **CPU_BOUND), ledger("off", **CPU_BOUND)
    )


def saved_ms() -> float:
    """What Reflex saves on this machine: the two timelines' difference."""
    return end_to_end(ledger("off", **CPU_BOUND)) - end_to_end(ledger("reflex", **CPU_BOUND))
