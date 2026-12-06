"""Use-case sheets for the NVIDIA Reflex twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). Milliseconds in the outcomes are the twin's
illustrative model unless they are labelled as NVIDIA's figure. The three
situations are representative, not reported deployments."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="gpu-bound-shooter",
        title="A GPU-bound shooter at high settings (representative)",
        summary=(
            "A competitive shooter at high resolution on a mid-range card: "
            "the GPU is the slower side, so the render queue is where the "
            "click's time goes. The trace this twin plays."
        ),
        narrative=[
            L(
                standard=(
                    "At high resolution with heavy settings the GPU needs longer "
                    "per frame than the CPU. Left alone, the CPU runs ahead: it "
                    "samples the mouse, finishes its work, and then waits "
                    "behind a full render queue. In the twin's model that is "
                    "16 ms of a 40 ms click-to-photon chain in which nothing is "
                    "computed. Turning Reflex on moves the CPU's 6 ms of spare "
                    "time in front of the input sample and leaves the queue "
                    "empty, for 23.5 ms. A gaming PC such as the one in the "
                    "DellAlienwareArea51 twin, or a laptop like the "
                    "DellAlienware twin's, is in this state whenever its "
                    "settings ask more of the GPU than of the CPU."
                ),
                novice=(
                    "At a high screen resolution with heavy picture settings, the "
                    "graphics processor (GPU) needs longer for each frame than the "
                    "main processor (CPU) does. Left alone, the CPU gets ahead. It "
                    "reads the mouse, finishes its work, and then waits behind a full "
                    "line of frames, the render queue. In the twin's model that "
                    "waiting is 16 milliseconds out of the 40 between click and "
                    "light, and nothing is being worked out during it. Turning Reflex "
                    "on moves the CPU's 6 spare milliseconds to before it reads the "
                    "mouse and leaves the line empty, for 23.5 milliseconds in all. A "
                    "gaming PC like the one in the DellAlienwareArea51 twin, or a "
                    "laptop like the DellAlienware twin's, is in this state whenever "
                    "its settings ask more of the GPU than of the CPU."
                ),
                expert=(
                    "GPU slower than CPU: unpaced, the CPU samples, finishes and "
                    "waits behind a full render queue, 16 ms of a 40 ms chain with "
                    "nothing computed. Reflex moves the CPU's 6 ms of slack ahead of "
                    "the input sample and empties the queue: 23.5 ms. Any gaming PC "
                    "whose settings load the GPU more than the CPU is in this state."
                ),
            ),
            L(
                standard=(
                    "The frame rate does not change: 100 per second before and "
                    "after. For a vendor's measurement of the same mechanism, "
                    "NVIDIA reports THE FINALS at 4K and maximum settings on a "
                    "GeForce RTX 5070 at 56 ms of PC latency without Reflex and "
                    "27 ms with Reflex Low Latency. Those are NVIDIA's figures "
                    "for its own test; the twin's numbers are illustrative and "
                    "were not fitted to them."
                ),
                novice=(
                    "The frame rate does not change. It is 100 frames a second before "
                    "and after. For a real measurement of the same effect, there is "
                    "NVIDIA's own test of the game THE FINALS at 4K resolution and "
                    "maximum settings on a GeForce RTX 5070. NVIDIA reports 56 "
                    "milliseconds of delay inside the PC without Reflex and 27 "
                    "milliseconds with Reflex Low Latency. Those are NVIDIA's figures "
                    "for its own test. The twin's numbers are illustrative and were "
                    "not adjusted to match them."
                ),
                expert=(
                    "Frame rate unchanged at 100 fps. NVIDIA's measurement of the "
                    "mechanism: THE FINALS, 4K maximum settings, RTX 5070, 56 ms PC "
                    "latency without Reflex and 27 ms with. The twin's numbers are "
                    "illustrative and unfitted."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="bottleneck", option_id="gpu-bound", qty=1,
                        rationale="A CPU side that spans 4 ms against 10 ms of GPU work: the condition under which a queue forms."),
            UseCaseItem(category_id="reflex-mode", option_id="reflex-on", qty=1,
                        rationale="Moves the CPU's wait ahead of the input sample; the wait at the hand-off goes from 16 ms to 0."),
            UseCaseItem(category_id="frame-rate-cap", option_id="uncapped", qty=1,
                        rationale="No cap is needed to keep the queue empty, so the GPU's full frame rate is kept."),
            UseCaseItem(category_id="peripheral", option_id="mouse-1000hz", qty=1,
                        rationale="1.5 ms of the click's timeline, unchanged by Reflex."),
            UseCaseItem(category_id="display", option_id="vrr-240", qty=1,
                        rationale="Scanout starts when the frame is ready; 3.5 ms for scanout and panel together."),
            UseCaseItem(category_id="gpu-support", option_id="gtx-900-up", qty=1,
                        rationale="NVIDIA states support back to the GeForce GTX 900 Series."),
        ],
        outcomes=[
            Stat(label="Click to photons, Reflex on (illustrative)", value="23.5 ms"),
            Stat(label="Click to photons, Reflex off (illustrative)", value="40 ms"),
            Stat(label="Sum of the stage times, Reflex on", value="25 ms: not the latency, because stages overlap"),
            Stat(label="Time in the render queue", value="0 ms, against 10 ms queued and 6 ms blocked"),
            Stat(label="Frame rate", value="100 per second in both"),
            Stat(label="NVIDIA's own example (THE FINALS, 4K, RTX 5070)", value="56 ms without Reflex, 27 ms with"),
        ],
    ),
    UseCase(
        id="cpu-bound-esports",
        title="A CPU-bound esports title at low settings (representative)",
        summary=(
            "A light game at low settings on a fast card: the CPU is the "
            "slower side, no queue forms, and Reflex Low Latency has "
            "nothing to remove."
        ),
        narrative=[
            L(
                standard=(
                    "Competitive players often lower the settings until the GPU "
                    "has time to spare. The game is then CPU-bound: every frame "
                    "is taken by the GPU the moment it is ready. The twin's "
                    "contrast rows model this with a CPU side that spans 7 ms "
                    "and 4 ms of GPU work. The render queue wait is 0 ms with "
                    "Reflex off, and turning Reflex on gives the same "
                    "timeline, to the half-millisecond. NVIDIA says as much: Low Latency mode is "
                    "most effective when a PC is GPU bottlenecked."
                ),
                novice=(
                    "Competitive players often turn the picture settings down until "
                    "the graphics processor (GPU) has time to spare. The game is then "
                    "limited by the main processor (CPU), and the GPU takes every "
                    "frame the moment it is ready. The twin's comparison rows model "
                    "this with 7 milliseconds of CPU work and 4 of GPU work. The line "
                    "of waiting frames is 0 milliseconds long with Reflex off, and "
                    "turning Reflex on gives the same result, to within half a "
                    "millisecond. NVIDIA says as much: its Low Latency mode is most "
                    "effective when the GPU is what holds the PC back."
                ),
                expert=(
                    "Settings lowered until the GPU has slack: CPU-bound, every frame "
                    "taken at once. Contrast rows: 7 ms CPU span, 4 ms GPU, render queue 0 "
                    "ms with Reflex off, identical timeline with it on. NVIDIA: most "
                    "effective when GPU bottlenecked."
                ),
            ),
            L(
                standard=(
                    "Two things are aimed at this case. Low Latency Boost keeps "
                    "the GPU's clocks high when the game is CPU-bound, which "
                    "NVIDIA says can slightly reduce latency at a significant "
                    "cost in power. And NVIDIA claims Reflex 2's Frame Warp "
                    "helps in CPU-bottlenecked scenarios too, quoting under "
                    "3 ms in VALORANT on a GeForce RTX 5090; Frame Warp had not "
                    "been released when NVIDIA's pages were last read "
                    "(November 27, 2026: still coming soon), so that figure "
                    "has not been open to public test."
                ),
                novice=(
                    "Two things are aimed at this case. The first is Low Latency "
                    "Boost. It keeps the graphics processor's internal clocks running "
                    "fast when the main processor is the limit. NVIDIA says this can "
                    "slightly reduce the delay and costs significantly more power. "
                    "The second is Frame Warp, part of Reflex 2. NVIDIA claims it "
                    "helps when the main processor is the limit too, and quotes under "
                    "3 milliseconds in VALORANT on a GeForce RTX 5090. But Frame Warp "
                    "had not been released when NVIDIA's pages were last read, on "
                    "November 27, 2026; they still said coming soon. So nobody "
                    "outside NVIDIA has been able to test that figure."
                ),
                expert=(
                    "Aimed at this case: Low Latency Boost (clocks held high when "
                    "CPU-bound; slight gain, significant power per NVIDIA) and Reflex "
                    "2's Frame Warp, claimed to help CPU-bottlenecked play at under 3 "
                    "ms in VALORANT on an RTX 5090. Unreleased as of November 27, "
                    "2026, so untested publicly."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="bottleneck", option_id="cpu-bound", qty=1,
                        rationale="8 ms of CPU work against 4 ms of GPU work: the GPU waits, so nothing queues."),
            UseCaseItem(category_id="reflex-mode", option_id="reflex-boost", qty=1,
                        rationale="Plain Reflex saves 0 ms here in the model; Boost is NVIDIA's setting for the CPU-bound case."),
            UseCaseItem(category_id="frame-warp", option_id="frame-warp-announced", qty=1,
                        rationale="NVIDIA's claimed answer for CPU-bound play; announced, not released."),
            UseCaseItem(category_id="peripheral", option_id="mouse-8000hz", qty=1,
                        rationale="With the queue already empty, the remaining lines are small ones like this."),
            UseCaseItem(category_id="display", option_id="vrr-240", qty=1,
                        rationale="The same display lines as the GPU-bound case."),
        ],
        outcomes=[
            Stat(label="Saved by Reflex Low Latency (model)", value="0 ms"),
            Stat(label="Time in the render queue, Reflex off", value="0 ms: the GPU is waiting"),
            Stat(label="Frame rate", value="About 143 per second in both (illustrative)"),
            Stat(label="NVIDIA's Frame Warp claim (VALORANT, RTX 5090)", value="Under 3 ms; not released"),
        ],
    ),
    UseCase(
        id="measure-then-tune",
        title="Measuring a setup before changing it (representative)",
        summary=(
            "Someone who wants a lower latency and does not know which stage "
            "holds the time. The tools come first."
        ),
        narrative=[
            L(
                standard=(
                    "The stage table in this twin is the point of the exercise: "
                    "latency is one interval made of stages, and only the "
                    "longest stages are worth attacking. The stage times are "
                    "not to be added: NVIDIA says they overlap, and in the "
                    "trace they add to 25 ms for a click that takes 23.5. A "
                    "game with the Reflex SDK can report its PC "
                    "stages from latency markers, which shows at once whether "
                    "the render queue stage is large (GPU-bound, turn Reflex on) "
                    "or already zero (CPU-bound, look elsewhere). NVIDIA's "
                    "Reflex Analyzer, in compatible monitors with a compatible "
                    "mouse, measures the whole chain from click to pixels."
                ),
                novice=(
                    "The stage table in this twin, its list of when each step "
                    "starts and ends, is the point of the exercise. The delay is one "
                    "stretch of time made of steps, and only the longest steps are "
                    "worth attacking. Do not add the step times together: NVIDIA says "
                    "the steps overlap, and in the trace they add to 25 milliseconds "
                    "for a click that takes 23.5. A game that includes "
                    "NVIDIA's Reflex software kit can report how long each step "
                    "inside the PC takes. That shows at once whether the line for "
                    "waiting frames is large or already zero. If it is large, the "
                    "graphics processor is the limit, and Reflex should be turned on. "
                    "If it is zero, the main processor is the limit, and the answer "
                    "lies elsewhere. NVIDIA's Reflex Analyzer, found in compatible "
                    "monitors and used with a compatible mouse, measures the whole "
                    "journey from click to pixels."
                ),
                expert=(
                    "Latency is an interval, not a stage sum (stages overlap); attack "
                    "the longest stages. SDK latency markers "
                    "show whether the render queue stage is large (GPU-bound: enable "
                    "Reflex) or zero (CPU-bound: look elsewhere). Reflex Analyzer "
                    "measures click to pixels end to end."
                ),
            ),
            L(
                standard=(
                    "For a game without Reflex, the driver's Ultra Low Latency "
                    "setting is the fallback. In the twin's model it removes "
                    "the 10 ms queue wait and leaves the 6 ms of back pressure, "
                    "30 ms end to end, which is NVIDIA's own account of it: the "
                    "driver can reduce the queue but cannot remove the back "
                    "pressure, because it cannot tell the game when to sample "
                    "its input."
                ),
                novice=(
                    "For a game without Reflex, the fallback is the Ultra Low Latency "
                    "setting in NVIDIA's driver, the software that runs the graphics "
                    "card. In the twin's model it removes the 10-millisecond wait in "
                    "the line of frames but leaves 6 milliseconds in which the game "
                    "is held up, for 30 milliseconds from click to light. That "
                    "matches NVIDIA's own account. The driver can shorten the line, "
                    "but it cannot remove the hold-up, because it has no way to tell "
                    "the game when to read the mouse."
                ),
                expert=(
                    "Without Reflex, fall back to the driver's Ultra Low Latency: in "
                    "the model the 10 ms queue wait goes, 6 ms of back pressure "
                    "stays, 30 ms end to end. As NVIDIA says, the driver cannot tell "
                    "the game when to sample input."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="measurement", option_id="latency-markers", qty=1,
                        rationale="Shows which PC stage holds the time, including the render queue line."),
            UseCaseItem(category_id="measurement", option_id="reflex-analyzer", qty=1,
                        rationale="The end-to-end number, including the mouse and the display that software cannot see."),
            UseCaseItem(category_id="driver-mode", option_id="driver-llm-ultra", qty=1,
                        rationale="The fallback where a game has no Reflex support: 30 ms in the model, between 40 and 23.5."),
            UseCaseItem(category_id="companions", option_id="with-upscaling", qty=1,
                        rationale="If the GPU line is the large one, rendering fewer pixels shortens it; Reflex cannot."),
        ],
        outcomes=[
            Stat(label="Driver Ultra only (model)", value="30 ms: queue 0, back pressure 6 ms"),
            Stat(label="Reflex on (model)", value="23.5 ms: queue 0, back pressure 0"),
            Stat(label="What markers cannot see", value="The mouse and the display"),
        ],
    ),
]
