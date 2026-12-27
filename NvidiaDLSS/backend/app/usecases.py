"""Use-case setting sheets for the NVIDIA DLSS twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). Pixel counts and shares are the twin's exact
arithmetic; frame rates and milliseconds are illustrative unless labelled as
NVIDIA's. All three are representative, not reported deployments: they are
the three situations NVIDIA's own guidance distinguishes (a path-traced game
on a high-refresh panel, a game where latency matters most, and an older
card)."""

from __future__ import annotations

from .leveling import L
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
            L(
                standard=(
                    "Path tracing simulates light by following rays through the "
                    "scene, and at 4K no current card does it at anything near "
                    "240 frames a second. In the twin's illustrative scene the "
                    "renderer reaches 20. The panel has 240 slots a second, so "
                    "220 of them would repeat a frame already shown."
                ),
                novice=(
                    "Path tracing works out the lighting in a scene by following "
                    "rays of light around it. It is very demanding. On a 4K screen "
                    "no current graphics card can do it anywhere near 240 times a "
                    "second. In the twin's illustrative scene the card manages 20 "
                    "frames a second. The screen refreshes 240 times a second, so "
                    "in 220 of those refreshes it would have nothing new to show "
                    "and would repeat a frame it had already shown."
                ),
                expert=(
                    "Path tracing at 4K is nowhere near 240 fps on any current "
                    "card; the twin's illustrative scene renders at 20. Of the "
                    "panel's 240 slots a second, 220 would repeat a frame."
                ),
            ),
            L(
                standard=(
                    "With Performance upscaling the game renders 1920 x 1080; "
                    "Ray Reconstruction denoises and reconstructs each frame "
                    "at 4K; Multi Frame Generation at 4X adds three frames "
                    "for each. At NVIDIA's published model costs for a "
                    "GeForce RTX 5090 the trace's second holds 59 rendered "
                    "frames and 177 generated ones, 236 of the 240 slots. "
                    "One displayed pixel in 16 is rendered. Where the scene gets heavier, Dynamic Multi "
                    "Frame Generation shifts to 6X and the share falls to 1 "
                    "in 24."
                ),
                novice=(
                    "Three parts of DLSS work together to fill the gap. With "
                    "Performance upscaling the game draws a smaller picture, 1920 "
                    "x 1080, which is much quicker to draw. Ray "
                    "Reconstruction cleans up the grainy lighting and enlarges "
                    "each frame to 4K. Multi Frame Generation at 4X creates three "
                    "frames after each drawn one. The networks take time too, the "
                    "time NVIDIA publishes for its fastest card, so in the twin's "
                    "second the game draws 59 frames and 177 are created: 236 of "
                    "the 240 refreshes get a new frame. In the end one pixel in 16 on the screen was drawn "
                    "by the game. Where the scene becomes more demanding, Dynamic "
                    "Multi Frame Generation shifts up to 6X, and the drawn share "
                    "falls to 1 pixel in 24."
                ),
                expert=(
                    "Performance upscaling renders 1920 x 1080 at 59 fps; Ray "
                    "Reconstruction denoises and reconstructs to 4K; 4X Multi "
                    "Frame Generation adds 177 frames (236 of 240 slots). 1 in 16 displayed "
                    "pixels is rendered, falling to 1 in 24 when Dynamic MFG "
                    "shifts to 6X in heavier scenes."
                ),
            ),
            L(
                standard=(
                    "What to check before trusting the number on the frame "
                    "counter: the rendered rate. Motion is shown at 236 a "
                    "second, but the game reads input at 59, or at 38 after "
                    "the shift, and the newest rendered frame waits behind the "
                    "generated ones. For a slow-paced single-player game that "
                    "is usually a good trade. NVIDIA's claims here are 240+ "
                    "FPS path-traced gaming on RTX 50 Series cards and up to "
                    "35% more 4K frame rate from 6X than from 4X."
                ),
                novice=(
                    "Before trusting the number on the frame counter, check how "
                    "many frames the game itself is drawing. The screen shows "
                    "movement at 236 frames a second. The game reads the mouse and "
                    "keyboard only 59 times a second, or 38 after the shift to 6X, "
                    "and each newly drawn frame waits its turn behind the created "
                    "ones. For a slow-paced game played alone that is usually a "
                    "good trade. NVIDIA's claims for this case are path-traced "
                    "gaming at 240 or more frames a second on RTX 50 Series cards, "
                    "and up to 35% more frame rate at 4K from 6X than from 4X."
                ),
                expert=(
                    "Check the rendered rate, not the frame counter: motion at 236 "
                    "fps, input at 59 (38 after the shift), with the newest "
                    "rendered frame held behind the generated ones. Usually a good "
                    "trade for slow single-player games. NVIDIA claims 240+ FPS "
                    "path-traced gaming on RTX 50 Series and up to 35% more 4K "
                    "frame rate from 6X than 4X."
                ),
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
                        rationale="Raises the multiplier towards 240 Hz as the scene's cost changes, to 6X here."),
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
            Stat(label="Displayed", value="236 frames a second at 4X, 1,957,478,400 pixels; the panel has room for 240"),
            Stat(label="Rendered share at 4X", value="1 pixel in 16 (exact)"),
            Stat(label="Rendered share at 6X", value="1 pixel in 24 (exact)"),
            Stat(label="Input read", value="59 times a second at 4X, 38 at 6X (illustrative scene, NVIDIA's model costs)"),
            Stat(label="Against native rendering", value="11.8 times the frame rate from 16 times the pixels (illustrative scene)"),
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
            L(
                standard=(
                    "In a game decided by who reacts first, the number that "
                    "matters is how often the game reads the mouse and how "
                    "soon the result is on screen. Both follow the rendered "
                    "frame rate. A generated frame improves neither, and "
                    "interpolation holds the newest rendered frame back."
                ),
                novice=(
                    "In a game won by whoever reacts first, two things matter: how "
                    "often the game reads the mouse, and how soon the result shows "
                    "on the screen. Both depend on how many frames the game itself "
                    "draws each second. A created frame helps with neither, "
                    "because the game did not run to make it. And to fit created "
                    "frames in between drawn ones (interpolation), the newest "
                    "drawn frame has to be held back."
                ),
                expert=(
                    "Reaction-time games live on input rate and time to screen, "
                    "both set by the rendered frame rate. Generated frames improve "
                    "neither, and interpolation holds back the newest rendered "
                    "frame."
                ),
            ),
            L(
                standard=(
                    "Super Resolution is a different matter. It lowers the "
                    "cost of each rendered frame, so the rendered rate goes "
                    "up, and the input rate with it. With Performance "
                    "upscaling alone, one displayed pixel in four is rendered "
                    "and every displayed frame carries a fresh input sample."
                ),
                novice=(
                    "Super Resolution is different. It makes each frame cheaper "
                    "for the game to draw, so the game draws more frames each "
                    "second and reads the mouse more often too. With Performance "
                    "upscaling on its own, one pixel in four on the screen is "
                    "drawn by the game, and every frame shown reflects a fresh "
                    "reading of the player's input."
                ),
                expert=(
                    "Super Resolution cuts the cost per rendered frame, raising "
                    "the rendered rate and the input rate with it. Performance "
                    "alone: 1 in 4 pixels rendered, a fresh input sample in every "
                    "displayed frame."
                ),
            ),
            L(
                standard=(
                    "The twin's ledger shows the difference in one row each. "
                    "Performance with generation off: share 1/4, input at the "
                    "displayed rate, hold-back zero. Performance with 4X: "
                    "share 1/16, input at a quarter of the displayed rate, "
                    "hold-back three display intervals."
                ),
                novice=(
                    "The twin's ledger sets the two choices side by side, one row "
                    "each. Performance upscaling with frame generation off: the "
                    "game draws a quarter of the pixels, reads input as often as "
                    "frames are shown, and holds nothing back. Performance "
                    "upscaling with 4X: the game draws a sixteenth of the pixels, "
                    "reads input a quarter as often as frames are shown, and holds "
                    "each drawn frame back for three refreshes of the screen."
                ),
                expert=(
                    "Ledger rows: Performance, generation off: share 1/4, input at "
                    "displayed rate, zero hold-back. Performance with 4X: share "
                    "1/16, input at a quarter of displayed rate, hold-back of "
                    "three display intervals."
                ),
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
            L(
                standard=(
                    "Not every part of DLSS reaches every card. A GeForce RTX "
                    "30 Series card runs the transformer Super Resolution and "
                    "Ray Reconstruction models, and has no DLSS frame "
                    "generation at any multiplier. The generated column of "
                    "its ledger is always zero."
                ),
                novice=(
                    "Not every part of DLSS works on every graphics card. A "
                    "GeForce RTX 30 Series card can run the transformer networks "
                    "for Super Resolution and Ray Reconstruction. It cannot create "
                    "frames with DLSS at any multiplier. In the twin's ledger, its "
                    "column of generated pixels is always zero."
                ),
                expert=(
                    "RTX 30 Series runs transformer Super Resolution and Ray "
                    "Reconstruction and no DLSS frame generation at any "
                    "multiplier: its generated column is always zero."
                ),
            ),
            L(
                standard=(
                    "It also pays more for the DLSS 4.5 models. NVIDIA says "
                    "the second-generation transformer uses five times the "
                    "compute of the first, that RTX 40 and 50 Series cards "
                    "absorb much of that by running it in FP8, and that RTX "
                    "20 and 30 Series cards, lacking FP8, take a heavier "
                    "performance impact. NVIDIA's suggestion for them is the "
                    "first-generation Model K."
                ),
                novice=(
                    "The card also pays a higher price for the DLSS 4.5 networks. "
                    "NVIDIA says the second-generation transformer does five times "
                    "the computing of the first. RTX 40 and 50 Series cards take "
                    "up much of that extra work by running the network in FP8, a "
                    "compact number format. RTX 20 and 30 Series cards do not have "
                    "FP8, so the new networks slow them down more. For those cards "
                    "NVIDIA suggests the first-generation network, Model K."
                ),
                expert=(
                    "The DLSS 4.5 models also cost it more: 5x the compute of the "
                    "first transformer, largely absorbed by FP8 on RTX 40 and 50 "
                    "Series, not on RTX 20 and 30 Series. NVIDIA suggests Model K "
                    "for them."
                ),
            ),
            L(
                standard=(
                    "This is the cost step of the trace seen from the other "
                    "side. The model's time comes out of the same frame the "
                    "renderer works in, so a model that is too heavy for the "
                    "card can cost more frames than the lower render "
                    "resolution saves."
                ),
                novice=(
                    "This is the cost step of the trace, seen from the other side. "
                    "The network does its work in the same slice of time in which "
                    "the card draws the frame. If the network is too heavy for the "
                    "card, running it can cost more frames than drawing the "
                    "smaller picture saves."
                ),
                expert=(
                    "The trace's cost step from the other side: model time comes "
                    "out of the renderer's frame, so a model too heavy for the "
                    "card can cost more frames than the lower render resolution "
                    "saves."
                ),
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
