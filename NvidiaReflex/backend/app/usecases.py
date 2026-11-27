"""Use-case sheets for the NVIDIA Reflex twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). Milliseconds in the outcomes are the twin's
illustrative model unless they are labelled as NVIDIA's figure. The three
situations are representative, not reported deployments."""

from __future__ import annotations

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
            (
                "At high resolution with heavy settings the GPU needs longer "
                "per frame than the CPU. Left alone, the CPU runs ahead: it "
                "samples the mouse, finishes its work, and then waits "
                "behind a full render queue. In the twin's model that is "
                "15 ms of a 40 ms click-to-photon chain in which nothing is "
                "computed. Turning Reflex on moves the CPU's 5 ms of spare "
                "time in front of the input sample and leaves the queue "
                "empty, for 25 ms. A gaming PC such as the one in the "
                "DellAlienwareArea51 twin, or a laptop like the "
                "DellAlienware twin's, is in this state whenever its "
                "settings ask more of the GPU than of the CPU."
            ),
            (
                "The frame rate does not change: 100 per second before and "
                "after. For a vendor's measurement of the same mechanism, "
                "NVIDIA reports THE FINALS at 4K and maximum settings on a "
                "GeForce RTX 5070 at 56 ms of PC latency without Reflex and "
                "27 ms with Reflex Low Latency. Those are NVIDIA's figures "
                "for its own test; the twin's numbers are illustrative and "
                "were not fitted to them."
            ),
        ],
        config=[
            UseCaseItem(category_id="bottleneck", option_id="gpu-bound", qty=1,
                        rationale="5 ms of CPU work against 10 ms of GPU work: the condition under which a queue forms."),
            UseCaseItem(category_id="reflex-mode", option_id="reflex-on", qty=1,
                        rationale="Moves the CPU's wait ahead of the input sample; the queue line goes from 15 ms to 0."),
            UseCaseItem(category_id="frame-rate-cap", option_id="uncapped", qty=1,
                        rationale="No cap is needed to keep the queue empty, so the GPU's full frame rate is kept."),
            UseCaseItem(category_id="peripheral", option_id="mouse-1000hz", qty=1,
                        rationale="1.5 ms of the ledger, unchanged by Reflex."),
            UseCaseItem(category_id="display", option_id="vrr-240", qty=1,
                        rationale="Scanout starts when the frame is ready; 3.5 ms for scanout and panel together."),
            UseCaseItem(category_id="gpu-support", option_id="gtx-900-up", qty=1,
                        rationale="NVIDIA states support back to the GeForce GTX 900 Series."),
        ],
        outcomes=[
            Stat(label="Click to photons, Reflex on (illustrative)", value="25 ms"),
            Stat(label="Click to photons, Reflex off (illustrative)", value="40 ms"),
            Stat(label="Time in the render queue", value="0 ms, against 10 ms queued and 5 ms blocked"),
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
            (
                "Competitive players often lower the settings until the GPU "
                "has time to spare. The game is then CPU-bound: every frame "
                "is taken by the GPU the moment it is ready. The twin's "
                "contrast rows model this with 8 ms of CPU work and 4 ms of "
                "GPU work. The render queue line is 0 ms with Reflex off, "
                "and turning Reflex on gives the same ledger, to the "
                "half-millisecond. NVIDIA says as much: Low Latency mode is "
                "most effective when a PC is GPU bottlenecked."
            ),
            (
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
            Stat(label="Frame rate", value="125 per second in both (illustrative)"),
            Stat(label="NVIDIA's Frame Warp claim (VALORANT, RTX 5090)", value="Under 3 ms; not released"),
        ],
    ),
    UseCase(
        id="measure-then-tune",
        title="Measuring a setup before changing it (representative)",
        summary=(
            "Someone who wants a lower latency and does not know which line "
            "of the ledger is the large one. The tools come first."
        ),
        narrative=[
            (
                "The ledger in this twin is the point of the exercise: "
                "latency is a sum, and only its largest lines are worth "
                "attacking. A game with the Reflex SDK can report its PC "
                "stages from latency markers, which shows at once whether "
                "the render queue line is large (GPU-bound, turn Reflex on) "
                "or already zero (CPU-bound, look elsewhere). NVIDIA's "
                "Reflex Analyzer, in compatible monitors with a compatible "
                "mouse, measures the whole chain from click to pixels."
            ),
            (
                "For a game without Reflex, the driver's Ultra Low Latency "
                "setting is the fallback. In the twin's model it removes "
                "the 10 ms queue wait and leaves the 5 ms of back pressure, "
                "30 ms end to end, which is NVIDIA's own account of it: the "
                "driver can reduce the queue but cannot remove the back "
                "pressure, because it cannot tell the game when to sample "
                "its input."
            ),
        ],
        config=[
            UseCaseItem(category_id="measurement", option_id="latency-markers", qty=1,
                        rationale="Shows which PC stage holds the time, including the render queue line."),
            UseCaseItem(category_id="measurement", option_id="reflex-analyzer", qty=1,
                        rationale="The end-to-end number, including the mouse and the display that software cannot see."),
            UseCaseItem(category_id="driver-mode", option_id="driver-llm-ultra", qty=1,
                        rationale="The fallback where a game has no Reflex support: 30 ms in the model, between 40 and 25."),
            UseCaseItem(category_id="companions", option_id="with-upscaling", qty=1,
                        rationale="If the GPU line is the large one, rendering fewer pixels shortens it; Reflex cannot."),
        ],
        outcomes=[
            Stat(label="Driver Ultra only (model)", value="30 ms: queue 0, back pressure 5 ms"),
            Stat(label="Reflex on (model)", value="25 ms: queue 0, back pressure 0"),
            Stat(label="What markers cannot see", value="The mouse and the display"),
        ],
    ),
]
