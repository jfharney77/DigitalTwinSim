"""Use-case setting sheets for the NVIDIA DLSS twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). Pixel counts and shares are the twin's exact
arithmetic; frame rates and milliseconds are illustrative unless labelled as
NVIDIA's. All three are representative, not reported deployments: they are
the three situations NVIDIA's own guidance distinguishes (a path-traced game
on a high-refresh panel, a game where latency matters most, and an older
card)."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="path-traced-4k-240",
        title="A path-traced game on a 4K 240 Hz monitor (representative)",
        summary=(
            "A single-player game with full path tracing, on a GeForce RTX "
            "50 Series card and a 240 Hz panel. The case the trace plays, "
            "and the one NVIDIA aims Multi Frame Generation at."
        ),
        narrative=[
            (
                "Path tracing simulates light by following rays through the "
                "scene, and at 4K no current card does it at anything near "
                "240 frames a second. In the twin's illustrative scene the "
                "renderer reaches 20. The panel has 240 slots a second, so "
                "220 of them would repeat a frame already shown."
            ),
            (
                "With Performance upscaling the game renders 1920 x 1080 "
                "at 60 frames a second; Ray Reconstruction denoises and "
                "reconstructs each frame at 4K; Multi Frame Generation at "
                "4X fills the other 180 slots. One displayed pixel in 16 "
                "is rendered. Where the scene gets heavier, Dynamic Multi "
                "Frame Generation shifts to 6X and the share falls to 1 "
                "in 24."
            ),
            (
                "What to check before trusting the number on the frame "
                "counter: the rendered rate. Motion is shown at 240 a "
                "second, but the game reads input at 60, or at 40 after "
                "the shift, and the newest rendered frame waits behind the "
                "generated ones. For a slow-paced single-player game that "
                "is usually a good trade. NVIDIA's claims here are 240+ "
                "FPS path-traced gaming on RTX 50 Series cards and up to "
                "35% more 4K frame rate from 6X than from 4X."
            ),
        ],
        config=[
            UseCaseItem(category_id="version", option_id="dlss-4-5", qty=1,
                        rationale="Needed for 6X and Dynamic Multi Frame Generation."),
            UseCaseItem(category_id="sr-mode", option_id="performance", qty=1,
                        rationale="A quarter of the pixels rendered; the mode Model M is tuned for."),
            UseCaseItem(category_id="sr-model", option_id="model-m", qty=1,
                        rationale="NVIDIA's recommended model for Performance mode."),
            UseCaseItem(category_id="ray-reconstruction", option_id="rr-on", qty=1,
                        rationale="Path tracing at a few rays per pixel needs denoising."),
            UseCaseItem(category_id="frame-generation", option_id="mfg-dynamic", qty=1,
                        rationale="Holds 240 Hz as the scene's cost changes, between 4X and 6X here."),
            UseCaseItem(category_id="pacing", option_id="flip-metering", qty=1,
                        rationale="Spaces the generated frames into the panel's slots."),
            UseCaseItem(category_id="latency", option_id="reflex", qty=1,
                        rationale="NVIDIA pairs frame generation with it."),
            UseCaseItem(category_id="gpu", option_id="rtx-50", qty=1,
                        rationale="The only cards with Multi Frame Generation."),
            UseCaseItem(category_id="display", option_id="4k-240", qty=1,
                        rationale="1,990,656,000 pixels a second to fill."),
        ],
        outcomes=[
            Stat(label="Displayed", value="240 frames a second, 1,990,656,000 pixels"),
            Stat(label="Rendered share at 4X", value="1 pixel in 16 (exact)"),
            Stat(label="Rendered share at 6X", value="1 pixel in 24 (exact)"),
            Stat(label="Input read", value="60 times a second at 4X, 40 at 6X (illustrative scene)"),
            Stat(label="Against native rendering", value="12 times the frame rate from 16 times the pixels (illustrative)"),
        ],
    ),
    UseCase(
        id="competitive-shooter",
        title="A competitive shooter (representative)",
        summary=(
            "A fast multiplayer game where the player cares about reaction "
            "time more than about picture. Super Resolution on, frame "
            "generation off."
        ),
        narrative=[
            (
                "In a game decided by who reacts first, the number that "
                "matters is how often the game reads the mouse and how "
                "soon the result is on screen. Both follow the rendered "
                "frame rate. A generated frame improves neither, and "
                "interpolation holds the newest rendered frame back."
            ),
            (
                "Super Resolution is a different matter. It lowers the "
                "cost of each rendered frame, so the rendered rate goes "
                "up, and the input rate with it. With Performance "
                "upscaling alone, one displayed pixel in four is rendered "
                "and every displayed frame carries a fresh input sample."
            ),
            (
                "The twin's ledger shows the difference in one row each. "
                "Performance with generation off: share 1/4, input at the "
                "displayed rate, hold-back zero. Performance with 4X: "
                "share 1/16, input at a quarter of the displayed rate, "
                "hold-back three display intervals."
            ),
        ],
        config=[
            UseCaseItem(category_id="version", option_id="dlss-4-5", qty=1,
                        rationale="For the second-generation Super Resolution model."),
            UseCaseItem(category_id="sr-mode", option_id="performance", qty=1,
                        rationale="Raises the rendered rate, which is the rate input follows."),
            UseCaseItem(category_id="sr-model", option_id="model-m", qty=1,
                        rationale="Tuned for Performance mode."),
            UseCaseItem(category_id="frame-generation", option_id="fg-off", qty=1,
                        rationale="Every displayed frame is rendered and carries input."),
            UseCaseItem(category_id="latency", option_id="no-frame-generation", qty=1,
                        rationale="Nothing held back."),
            UseCaseItem(category_id="latency", option_id="reflex", qty=1,
                        rationale="Shortens the wait for each rendered frame."),
            UseCaseItem(category_id="display", option_id="4k-240", qty=1,
                        rationale="Slots the renderer tries to fill itself."),
        ],
        outcomes=[
            Stat(label="Rendered share", value="1 pixel in 4 (exact)"),
            Stat(label="Generated frames", value="0"),
            Stat(label="Input read", value="Once for every displayed frame"),
            Stat(label="Hold-back", value="0 ms"),
        ],
    ),
    UseCase(
        id="older-card",
        title="A GeForce RTX 30 Series card (representative)",
        summary=(
            "An older card that has Super Resolution and Ray Reconstruction "
            "but no frame generation, and pays more for the newest model."
        ),
        narrative=[
            (
                "Not every part of DLSS reaches every card. A GeForce RTX "
                "30 Series card runs the transformer Super Resolution and "
                "Ray Reconstruction models, and has no DLSS frame "
                "generation at any multiplier. The generated column of "
                "its ledger is always zero."
            ),
            (
                "It also pays more for the DLSS 4.5 models. NVIDIA says "
                "the second-generation transformer uses five times the "
                "compute of the first, that RTX 40 and 50 Series cards "
                "absorb much of that by running it in FP8, and that RTX "
                "20 and 30 Series cards, lacking FP8, take a heavier "
                "performance impact. NVIDIA's suggestion for them is the "
                "first-generation Model K."
            ),
            (
                "This is the cost step of the trace seen from the other "
                "side. The model's time comes out of the same frame the "
                "renderer works in, so a model that is too heavy for the "
                "card can cost more frames than the lower render "
                "resolution saves."
            ),
        ],
        config=[
            UseCaseItem(category_id="version", option_id="dlss-4", qty=1,
                        rationale="The first-generation transformer models."),
            UseCaseItem(category_id="sr-mode", option_id="quality", qty=1,
                        rationale="Four ninths of the pixels rendered at a 1440p render resolution."),
            UseCaseItem(category_id="sr-model", option_id="model-k", qty=1,
                        rationale="NVIDIA's suggestion for cards without FP8."),
            UseCaseItem(category_id="ray-reconstruction", option_id="rr-on", qty=1,
                        rationale="Available on all RTX cards."),
            UseCaseItem(category_id="frame-generation", option_id="fg-off", qty=1,
                        rationale="No frame generation on this card."),
            UseCaseItem(category_id="gpu", option_id="rtx-20-30", qty=1,
                        rationale="Super Resolution and Ray Reconstruction only."),
        ],
        outcomes=[
            Stat(label="Rendered share", value="4 pixels in 9 at Quality (exact)"),
            Stat(label="Generated frames", value="0"),
            Stat(label="Model cost", value="Heavier than on newer cards (NVIDIA). Its programming guide lists, per 4K frame in a Performance-mode test on an RTX 3060, 5.05 ms for Model K and 11.10 ms for Model M"),
        ],
    ),
]
