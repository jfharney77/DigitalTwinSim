"""Settings catalog for the NVIDIA DLSS twin — backend data, not frontend
code. Categories map onto the pipeline map via ``region_ids`` so the UI can
light up where an option acts. DLSS is software, so the "options" are not
parts: they are the settings a player or a game chooses, and the hardware each
one needs. Copy is written for a technically skilled reader new to the
product; vocabulary (upscaling, transformer, motion vectors, frame
generation, flip metering, FP8) is spelled out on first use. Figures are
NVIDIA's where labelled; everything else is arithmetic or illustrative."""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_STRIP = [
    "px-rendered", "px-upscaled-1", "px-upscaled-2", "px-upscaled-3",
    "frame-gen-1", "frame-gen-2", "frame-gen-3",
]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="version",
        name="DLSS version",
        blurb=L(
            standard=(
                "DLSS is a family of neural networks that has been replaced "
                "piece by piece. The version number names the set."
            ),
            novice=(
                "DLSS is not one program. It is a family of neural networks, "
                "software trained on examples to produce images, and NVIDIA "
                "has replaced its members one at a time over the years. The "
                "version number tells you which set of networks you have."
            ),
            expert=(
                "A family of networks replaced piecemeal; the version names "
                "the set."
            ),
        ),
        limits="A game ships with one version; the NVIDIA app can override the models in many titles",
        region_ids=["sr-model", "fg-model"],
        options=[
            CatalogOption(
                id="dlss-4-5",
                name="DLSS 4.5 (2026)",
                summary="The current version of Super Resolution, Ray Reconstruction and frame generation: second-generation transformers and up to 6X.",
                details=L(
                    standard=(
                        "Announced at CES on 6 January 2026 and released in "
                        "stages. The second-generation transformer Super "
                        "Resolution model was available at announcement for "
                        "all GeForce RTX cards. Dynamic Multi Frame Generation "
                        "and the 6X mode were released on 31 March 2026 for "
                        "GeForce RTX 50 Series cards, with GeForce driver "
                        "595.97 or newer. A second-generation Ray "
                        "Reconstruction model followed on 25 August 2026, at "
                        "first as an early-access update in the NVIDIA app. "
                        "DLSS 5 (September 2026, RTX 50 Series) is a newer "
                        "release but a different thing: 3D-Guided Neural "
                        "Rendering changes lighting and materials and no "
                        "pixel count, NVIDIA calls it optional and "
                        "independent of these features, and the twin does "
                        "not model it. NVIDIA's DLSS 5 pages describe DLSS "
                        "4.5 as drawing 23 out of every 24 pixels with AI."
                    ),
                    novice=(
                        "DLSS 4.5 was announced at the CES trade show on 6 January "
                        "2026 and arrived in stages. First came a new network for "
                        "Super Resolution, the feature that enlarges each picture the "
                        "game draws. NVIDIA calls it a second-generation transformer, "
                        "and it was available at the announcement for all GeForce RTX "
                        "cards. Next, on 31 March 2026, came Dynamic Multi Frame "
                        "Generation and the 6X mode, which create extra pictures "
                        "between the ones the game draws. These are for GeForce RTX 50 "
                        "Series cards with GeForce driver 595.97 or newer. A "
                        "second-generation model for Ray Reconstruction, which cleans "
                        "up ray-traced lighting, followed on 25 August 2026, at first "
                        "as an early-access update in the NVIDIA app. There is also a "
                        "DLSS 5, from September 2026, for RTX 50 Series cards. It is "
                        "newer but it is a different thing. Its feature, 3D-Guided "
                        "Neural Rendering, changes lighting and materials and does not "
                        "change how many pixels are drawn. NVIDIA calls it optional "
                        "and independent of the features here, and the twin does not "
                        "model it. NVIDIA's DLSS 5 pages describe DLSS 4.5 as drawing "
                        "23 out of every 24 pixels with AI."
                    ),
                    expert=(
                        "Announced at CES, 6 January 2026, staged: second-generation "
                        "transformer Super Resolution at announcement for all RTX "
                        "cards; Dynamic Multi Frame Generation and 6X on 31 March 2026 "
                        "for RTX 50 Series (driver 595.97 or newer); second-generation "
                        "Ray Reconstruction on 25 August 2026, early access in the "
                        "NVIDIA app. DLSS 5 (September 2026, RTX 50 Series) is "
                        "separate: 3D-Guided Neural Rendering changes lighting and "
                        "materials, not pixel count, is optional and independent per "
                        "NVIDIA, and is not modelled. NVIDIA's DLSS 5 pages put DLSS "
                        "4.5 at 23 of every 24 pixels drawn with AI."
                    ),
                ),
            ),
            CatalogOption(
                id="dlss-4",
                name="DLSS 4 (January 2025)",
                summary="Introduced Multi Frame Generation and the first transformer models.",
                details=L(
                    standard=(
                        "The version NVIDIA's statement belongs to: DLSS 4 "
                        "generates 15 of every 16 pixels. It added Multi Frame "
                        "Generation, up to three generated frames per rendered "
                        "frame, for GeForce RTX 50 Series cards, and moved "
                        "Super Resolution and Ray Reconstruction from "
                        "convolutional networks to transformers for all RTX "
                        "cards. Its 4X mode is what the twin's trace plays, "
                        "and NVIDIA says 4X works in every title that supports "
                        "Multi Frame Generation, where 6X needs newer files."
                    ),
                    novice=(
                        "This is the version NVIDIA's well-known statement is about: "
                        "DLSS 4 generates 15 of every 16 pixels. It brought two "
                        "changes. It added Multi Frame Generation, which creates up to "
                        "three extra frames (pictures) for every frame the game draws, "
                        "on GeForce RTX 50 Series cards. And for all RTX cards it "
                        "rebuilt Super Resolution and Ray Reconstruction on a newer "
                        "kind of neural network, moving from convolutional networks to "
                        "transformers. The trace in this twin plays its 4X mode, one "
                        "drawn frame followed by three created ones. NVIDIA says 4X "
                        "works in every game that supports Multi Frame Generation, "
                        "while 6X needs newer files."
                    ),
                    expert=(
                        "The version behind NVIDIA's 15 of every 16 pixels. Added "
                        "Multi Frame Generation (up to three generated frames per "
                        "rendered frame, RTX 50 Series) and moved Super Resolution and "
                        "Ray Reconstruction from CNNs to transformers on all RTX "
                        "cards. The trace plays its 4X mode, which works in every MFG "
                        "title; 6X needs newer files."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="sr-mode",
        name="Super Resolution mode",
        blurb=L(
            standard=(
                "How much smaller than the display the game renders. The scale "
                "applies to width and to height, so the pixel count falls with "
                "its square."
            ),
            novice=(
                "With Super Resolution the game draws a smaller picture than "
                "the screen shows, and a neural network enlarges it. The mode "
                "sets how much smaller. The reduction applies to the width and "
                "to the height, so the number of pixels the game has to draw "
                "falls by the reduction multiplied by itself. Half the width "
                "and half the height is a quarter of the pixels."
            ),
            expert=(
                "Per-axis render scale; pixel count falls with its square."
            ),
        ),
        limits="The rendered share of each frame is the scale squared: 1/4 at Performance",
        region_ids=["renderer", "px-rendered", "px-upscaled-1", "px-upscaled-2", "px-upscaled-3"],
        options=[
            CatalogOption(
                id="quality",
                name="Quality (scaling ratio 1.5, about 67% per axis)",
                summary="2560 x 1440 rendered for a 4K display: four ninths of the pixels.",
                details=L(
                    standard=(
                        "The mildest upscaling in common use. On its own it "
                        "leaves 4 pixels in 9 rendered. NVIDIA's recommended "
                        "setting keeps the first-generation transformer, "
                        "Model K, for this mode."
                    ),
                    novice=(
                        "The gentlest setting in common use. The game draws 4 of every "
                        "9 pixels on the screen and the network fills in the rest. For "
                        "this mode NVIDIA's recommended setting stays with the older "
                        "network, the first-generation transformer called Model K."
                    ),
                    expert=(
                        "Mildest common mode: 4 in 9 pixels rendered. NVIDIA's "
                        "recommended setting keeps Model K here."
                    ),
                ),
            ),
            CatalogOption(
                id="balanced",
                name="Balanced (scaling ratio 1.724, about 58% per axis)",
                summary="Roughly 2227 x 1253 for a 4K display: about a third of the pixels.",
                details=(
                    "Between Quality and Performance. The ratio is the one "
                    "in NVIDIA's DLSS programming guide, as are the other "
                    "three. It does not "
                    "land on whole pixels at 4K, so the twin leaves it out "
                    "of its exact ledger table."
                ),
            ),
            CatalogOption(
                id="performance",
                name="Performance (scaling ratio 2.0, 50% per axis)",
                summary="1920 x 1080 rendered for a 4K display: a quarter of the pixels.",
                details=L(
                    standard=(
                        "The mode in the trace, and half of the arithmetic "
                        "behind 1 in 16. NVIDIA tuned the DLSS 4.5 Model M for "
                        "it and says Performance mode is now comparable to "
                        "native quality; that is NVIDIA's claim, and this twin "
                        "does not measure image quality."
                    ),
                    novice=(
                        "This is the mode the trace uses. The game draws half the "
                        "width and half the height of the screen, which is one pixel "
                        "in four. That quarter is the first half of the sum behind "
                        "NVIDIA's 1 in 16. NVIDIA tuned its DLSS 4.5 network called "
                        "Model M for this mode, and says Performance mode now looks "
                        "comparable to a picture drawn at full size. That is NVIDIA's "
                        "claim. This twin counts pixels and does not measure how good "
                        "they look."
                    ),
                    expert=(
                        "The trace's mode, and the 1/4 in 1/16. DLSS 4.5 Model M is "
                        "tuned for it; NVIDIA claims quality comparable to native, "
                        "which this twin does not measure."
                    ),
                ),
            ),
            CatalogOption(
                id="ultra-performance",
                name="Ultra Performance (scaling ratio 3.0, about 33% per axis)",
                summary="1280 x 720 rendered for a 4K display: one ninth of the pixels.",
                details=L(
                    standard=(
                        "The most aggressive mode. NVIDIA tuned the DLSS 4.5 "
                        "Model L for it at 4K. With 6X generation it gives "
                        "the smallest rendered share the published settings "
                        "reach: 1 pixel in 54."
                    ),
                    novice=(
                        "The strongest setting. The game draws one third of the width "
                        "and one third of the height, which is one pixel in nine. "
                        "NVIDIA tuned its DLSS 4.5 network called Model L for this "
                        "mode on 4K screens. Combined with the 6X frame generation "
                        "mode, it gives the smallest drawn share that the published "
                        "settings can reach: 1 pixel in 54."
                    ),
                    expert=(
                        "Most aggressive: 1 in 9 rendered. DLSS 4.5 Model L is tuned "
                        "for it at 4K. With 6X, the minimum published share: 1 in 54."
                    ),
                ),
            ),
            CatalogOption(
                id="dlaa",
                name="DLAA (100%)",
                summary="Render at the display's resolution and use the network only to anti-alias.",
                details=L(
                    standard=(
                        "Deep Learning Anti-Aliasing runs the same network "
                        "with no upscaling. Every pixel of every rendered "
                        "frame is rendered; the model's GPU time is still "
                        "spent."
                    ),
                    novice=(
                        "DLAA stands for Deep Learning Anti-Aliasing. Anti-aliasing "
                        "means smoothing the jagged, stair-stepped look of edges in a "
                        "computer-drawn picture. In this mode the game draws at the "
                        "screen's full size and the same network is used only to "
                        "smooth the picture, with no enlarging. Every pixel of every "
                        "frame the game draws is a drawn pixel. The network still "
                        "takes its share of the graphics card's time."
                    ),
                    expert=(
                        "The same network at 100% scale, for anti-aliasing only. Every "
                        "rendered-frame pixel is rendered; the model's GPU time is "
                        "still paid."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="sr-model",
        name="Super Resolution model",
        blurb=L(
            standard=(
                "The network that does the reconstruction. NVIDIA names the "
                "choices as presets with letters."
            ),
            novice=(
                "The neural network that turns the small drawn picture into a "
                "full-size one. There are several to choose from, and NVIDIA "
                "calls the choices presets and names them with letters."
            ),
            expert=(
                "The reconstruction network, chosen by lettered preset."
            ),
        ),
        limits="A larger model costs more GPU time per frame; older cards pay more for the newest",
        region_ids=["sr-model", "history", "tensor-cores"],
        options=[
            CatalogOption(
                id="model-m",
                name="Second-generation transformer, Model M",
                summary="DLSS 4.5's model for Performance mode.",
                details=L(
                    standard=(
                        "NVIDIA says the second-generation model uses five "
                        "times the compute of the first transformer and was "
                        "trained on a larger dataset. On GeForce RTX 40 and 50 "
                        "Series cards it runs in FP8, "
                        + term("FP8", "an 8-bit floating-point format")
                        + ", which NVIDIA says doubles inference "
                        "throughput and leaves a minor performance tradeoff "
                        "against the first-generation model."
                    ),
                    novice=(
                        "NVIDIA says this second-generation network does five times as "
                        "much computing as the first transformer, and was trained on a "
                        "larger set of examples. More computing would normally mean a "
                        "slower game. On GeForce RTX 40 and 50 Series cards the "
                        "network runs in FP8, a compact way of storing numbers in 8 "
                        "bits. NVIDIA says FP8 doubles how fast the network runs, and "
                        "that what is left is a minor cost in performance compared "
                        "with the first-generation network."
                    ),
                    expert=(
                        "5x the compute of the first transformer and a larger training "
                        "set, per NVIDIA. Runs in FP8 on RTX 40 and 50 Series, "
                        "doubling inference throughput and leaving a minor cost "
                        "against the first-generation model."
                    ),
                ),
            ),
            CatalogOption(
                id="model-l",
                name="Second-generation transformer, Model L",
                summary="DLSS 4.5's model for Ultra Performance at 4K.",
                details=(
                    "The heavier of the two new models, intended for the "
                    "case where the network has the least to work from: "
                    "one rendered pixel in nine."
                ),
            ),
            CatalogOption(
                id="model-k",
                name="First-generation transformer, Model K",
                summary="The DLSS 4 model; cheaper to run.",
                details=L(
                    standard=(
                        "NVIDIA's recommended setting keeps it for Quality, "
                        "Balanced and DLAA, and NVIDIA suggests it for GeForce "
                        "RTX 20 and 30 Series cards, which lack FP8 and take a "
                        "heavier performance cost from Models M and L."
                    ),
                    novice=(
                        "The older, lighter network. NVIDIA's recommended setting "
                        "still uses it for the Quality, Balanced and DLAA modes. "
                        "NVIDIA also suggests it for GeForce RTX 20 and 30 Series "
                        "cards. Those cards do not have FP8, the compact number format "
                        "that makes the newer networks affordable, so Models M and L "
                        "slow them down more."
                    ),
                    expert=(
                        "Kept by NVIDIA's recommended setting for Quality, Balanced "
                        "and DLAA, and suggested for RTX 20 and 30 Series, which lack "
                        "FP8 and pay more for Models M and L."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="ray-reconstruction",
        name="Ray Reconstruction",
        blurb=L(
            standard=(
                "For games with ray-traced or path-traced lighting. Tracing a "
                "few rays per pixel gives a noisy picture; something has to "
                "clean it up."
            ),
            novice=(
                "This is for games that work out their lighting by ray tracing "
                "or path tracing, which means following rays of light around "
                "the scene. A game can only afford to follow a few rays for "
                "each pixel, and that leaves the picture grainy, or noisy. "
                "Something has to clean the noise up."
            ),
            expert=(
                "Denoising for ray-traced and path-traced lighting, where few "
                "rays per pixel leave a noisy frame."
            ),
        ),
        limits="Only in games that integrate it; it does not change the pixel ledger",
        region_ids=["sr-model", "buf-color"],
        options=[
            CatalogOption(
                id="rr-on",
                name="Ray Reconstruction on",
                summary="One network denoises and upscales together.",
                details=L(
                    standard=(
                        "Ray Reconstruction replaces the hand-tuned denoisers "
                        "a ray-traced game would otherwise run with a network "
                        "that does denoising as part of reconstruction. DLSS "
                        "4 moved it to a transformer for all RTX cards. NVIDIA "
                        "released a second-generation transformer model for "
                        "it on 25 August 2026 (Preset F, early access in the "
                        "NVIDIA app at first), and says it processes 20% more "
                        "parameters at similar performance to the model "
                        "before it."
                    ),
                    novice=(
                        "A ray-traced game would normally run denoisers, "
                        "noise-removing filters that programmers tune by hand. Ray "
                        "Reconstruction replaces them with a neural network that "
                        "removes the noise as part of the same step that enlarges the "
                        "picture. DLSS 4 moved it to the transformer kind of network "
                        "for all RTX cards. On 25 August 2026 NVIDIA released a "
                        "second-generation transformer model for it, known as Preset F "
                        "and offered at first as early access in the NVIDIA app. "
                        "NVIDIA says it processes 20% more parameters, the numbers a "
                        "network learns, at similar performance to the model before it."
                    ),
                    expert=(
                        "A network that denoises as part of reconstruction, replacing "
                        "hand-tuned denoisers; a transformer on all RTX cards since "
                        "DLSS 4. Second-generation model (Preset F) released 25 August "
                        "2026, early access in the NVIDIA app: 20% more parameters at "
                        "similar performance, per NVIDIA."
                    ),
                ),
            ),
            CatalogOption(
                id="rr-off",
                name="Game denoisers",
                summary="The game's own denoisers, then Super Resolution.",
                details=(
                    "The arrangement before Ray Reconstruction, and still "
                    "the one in games that do not integrate it. The pixel "
                    "ledger is the same either way: denoising changes how "
                    "good a pixel is, not who made it."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="frame-generation",
        name="Frame generation",
        blurb=L(
            standard=(
                "Whole frames the game never drew, placed between frames it "
                "did. The multiplier is displayed frames per rendered frame."
            ),
            novice=(
                "Frame generation creates whole frames, complete pictures, "
                "that the game never drew, and slots them in between the "
                "frames it did draw. The multiplier says how many frames reach "
                "the screen for each one the game draws. At 4X, one is drawn "
                "and three are created."
            ),
            expert=(
                "Whole inferred frames between rendered ones; multiplier is "
                "displayed frames per rendered frame."
            ),
        ),
        limits="Input is read once per rendered frame at every multiplier; the rendered share of frames is 1 over the multiplier",
        region_ids=["fg-model", "frame-gen-1", "frame-gen-2", "frame-gen-3", "sample-tick"],
        options=[
            CatalogOption(
                id="fg-off",
                name="Off (1X)",
                summary="Every displayed frame is a rendered frame.",
                details=L(
                    standard=(
                        "Input is read as often as frames are shown, and "
                        "nothing is held back. With Performance upscaling "
                        "alone, one displayed pixel in four is rendered."
                    ),
                    novice=(
                        "With frame generation off, every frame on the screen is one "
                        "the game drew. The game reads the mouse and keyboard once for "
                        "each frame, so input is read as often as frames are shown, "
                        "and no frame is kept waiting. With Performance upscaling on "
                        "its own, one pixel in four on the screen is a drawn pixel."
                    ),
                    expert=(
                        "Input rate equals displayed rate; no hold-back. With "
                        "Performance upscaling alone, 1 in 4 displayed pixels is "
                        "rendered."
                    ),
                ),
            ),
            CatalogOption(
                id="fg-2x",
                name="Frame Generation (2X)",
                summary="One generated frame per rendered frame; GeForce RTX 40 and 50 Series.",
                details=(
                    "Introduced with DLSS 3. NVIDIA says the DLSS 4 model "
                    "is 40% faster and uses 30% less video memory than "
                    "the original. With Performance upscaling, one "
                    "displayed pixel in eight is rendered."
                ),
            ),
            CatalogOption(
                id="mfg-4x",
                name="Multi Frame Generation 4X",
                summary="Three generated frames per rendered frame; GeForce RTX 50 Series.",
                details=L(
                    standard=(
                        "The setting in the trace. With Performance upscaling "
                        "one displayed pixel in sixteen is rendered, which is "
                        "the arithmetic that gives NVIDIA's 15 of 16. NVIDIA's "
                        "Frame Generation programming guide says the pacer "
                        "shows three generated frames followed by one "
                        "rendered frame; by the twin's arithmetic the newest "
                        "rendered frame is therefore held back "
                        "three display intervals."
                    ),
                    novice=(
                        "This is the setting the trace uses. For every frame the game "
                        "draws, three more are created. With Performance upscaling the "
                        "game draws a quarter of each of its frames, and its frames "
                        "are a quarter of what is shown. A quarter of a quarter is one "
                        "sixteenth: one pixel in sixteen on the screen is drawn, which "
                        "is the sum behind NVIDIA's 15 of 16. There is a cost in "
                        "timing. NVIDIA's Frame Generation programming guide says the "
                        "pacer, which decides when each frame is shown, shows the "
                        "three generated frames first and then the rendered frame. By "
                        "the twin's arithmetic the newest drawn frame therefore waits "
                        "for three refreshes of the screen before it appears."
                    ),
                    expert=(
                        "The trace's setting: with Performance upscaling, 1 in 16 "
                        "displayed pixels rendered, the arithmetic behind NVIDIA's 15 "
                        "of 16. Per NVIDIA's Frame Generation programming guide the "
                        "pacer shows three generated frames, then the rendered one, so "
                        "by the twin's arithmetic the newest rendered frame is held "
                        "back three display intervals."
                    ),
                ),
            ),
            CatalogOption(
                id="mfg-6x",
                name="Multi Frame Generation 6X",
                summary="Five generated frames per rendered frame; DLSS 4.5, GeForce RTX 50 Series.",
                details=L(
                    standard=(
                        "Released 31 March 2026. NVIDIA says it raises 4K "
                        "frame rates in path-traced titles by up to 35% over "
                        "4X and aims it at 240 Hz and 360 Hz monitors. It "
                        "works in select titles with newer frame generation "
                        "files. With Performance upscaling one displayed "
                        "pixel in twenty-four is rendered, which NVIDIA states "
                        "as DLSS 4.5 drawing 23 out of every 24 pixels with "
                        "AI."
                    ),
                    novice=(
                        "Released on 31 March 2026. Five frames are created for each "
                        "one the game draws. NVIDIA says it raises frame rates at 4K "
                        "in path-traced games by up to 35% over 4X, and aims it at "
                        "monitors that refresh 240 or 360 times a second. It works in "
                        "selected games that have newer frame generation files. With "
                        "Performance upscaling, one pixel in twenty-four on the screen "
                        "is drawn. NVIDIA puts the same fact the other way round: DLSS "
                        "4.5 draws 23 out of every 24 pixels with AI."
                    ),
                    expert=(
                        "Released 31 March 2026. Up to 35% more 4K frame rate than 4X "
                        "in path-traced titles per NVIDIA, aimed at 240 Hz and 360 Hz "
                        "panels, in select titles with newer files. With Performance "
                        "upscaling, 1 in 24 rendered: NVIDIA's 23 of every 24 pixels "
                        "drawn with AI."
                    ),
                ),
            ),
            CatalogOption(
                id="mfg-dynamic",
                name="Dynamic Multi Frame Generation",
                summary="The multiplier changes as the game runs, to hold the display's refresh rate.",
                details=L(
                    standard=(
                        "NVIDIA compares it to an automatic transmission: it "
                        "watches the gap between the GPU's output and the "
                        "display's maximum refresh rate, or a frame rate the "
                        "player sets, and shifts the multiplier up when "
                        "performance dips and down when the load lightens, up "
                        "to 6X. NVIDIA notes it is not compatible with frame "
                        "rate limiters or V-Sync. The trace's last step is "
                        "one such shift, and shows what it trades."
                    ),
                    novice=(
                        "NVIDIA compares this to the automatic gearbox in a car. It "
                        "watches the gap between how many frames the graphics card is "
                        "producing and the most the screen can show, or a frame rate "
                        "the player has chosen. When the game slows down it shifts the "
                        "multiplier up, creating more frames. When the load lightens "
                        "it shifts back down. It can go as high as 6X. NVIDIA notes "
                        "that it does not work together with frame rate limiters or "
                        "V-Sync, two other ways of controlling when frames are shown. "
                        "The last step of the trace is one such shift, and it shows "
                        "what the shift costs."
                    ),
                    expert=(
                        "NVIDIA's automatic transmission: tracks the gap between GPU "
                        "output and the display's maximum refresh (or a player-set "
                        "target), shifting the multiplier up when performance dips and "
                        "down when load lightens, to 6X. Incompatible with frame rate "
                        "limiters and V-Sync. The trace's last step is one shift, with "
                        "its cost."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="pacing",
        name="Frame pacing",
        blurb=L(
            standard=(
                "Generated frames are produced in groups and must be shown "
                "evenly. Something has to keep the timetable."
            ),
            novice=(
                "Created frames come out of the network several at a time. The "
                "screen needs them one at a time, evenly spaced, or movement "
                "would look jerky. Something has to hold each frame until its "
                "turn."
            ),
            expert=(
                "Generated frames arrive in groups and must be metered out "
                "evenly."
            ),
        ),
        limits="One frame per refresh slot; the rendered frame of each interval is shown last",
        region_ids=["flip-meter", "slot-band"],
        options=[
            CatalogOption(
                id="flip-metering",
                name="Hardware flip metering",
                summary="The display engine holds each frame until its slot.",
                details=L(
                    standard=(
                        "NVIDIA says the GeForce RTX 50 Series shifted frame "
                        "pacing logic to the display engine, and that the "
                        "engine has twice the pixel processing capability of "
                        "its predecessor. TechPowerUp's technical article "
                        "(read from an archived copy) gives this hardware, "
                        "together with the cards' improved tensor cores, as "
                        "the reason Multi Frame Generation is limited to "
                        "those cards."
                    ),
                    novice=(
                        "The display engine is the part of the graphics card that "
                        "sends finished frames to the monitor. NVIDIA says the GeForce "
                        "RTX 50 Series moved the job of timing frames into the display "
                        "engine, and that this engine can process twice as many pixels "
                        "as the one before it. TechPowerUp's technical article, read "
                        "from an archived copy, gives this hardware, together with the "
                        "cards' improved tensor cores (the units that run neural "
                        "networks), as the reason only these cards have Multi Frame "
                        "Generation."
                    ),
                    expert=(
                        "RTX 50 Series moved frame pacing into the display engine, "
                        "which has twice its predecessor's pixel processing capability "
                        "(NVIDIA). TechPowerUp (archived copy) cites this and the "
                        "improved tensor cores as why Multi Frame Generation is "
                        "limited to those cards."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="latency",
        name="Latency",
        blurb=L(
            standard=(
                "How long it takes for a movement of the mouse to change what "
                "is on the screen. Frame generation raises the displayed frame "
                "rate without raising the rate at which input is read."
            ),
            novice=(
                "Latency is the delay between moving the mouse and seeing the "
                "picture change. Frame generation puts more frames on the "
                "screen each second. It does not make the game read the mouse "
                "any more often. So the picture looks smoother, and the game "
                "does not respond any sooner."
            ),
            expert=(
                "Input-to-photon delay. Frame generation raises displayed "
                "rate, not input rate."
            ),
        ),
        limits="Input rate equals the rendered frame rate; the hold-back NVIDIA documents comes to (multiplier - 1) display intervals by the twin's arithmetic",
        region_ids=["input", "game", "sample-tick"],
        options=[
            CatalogOption(
                id="reflex",
                name="NVIDIA Reflex",
                summary="The low-latency feature NVIDIA requires with frame generation.",
                details=L(
                    standard=(
                        "Reflex coordinates the game and the GPU so that "
                        "rendered frames spend less time waiting in queues. "
                        "NVIDIA says that paired with Reflex, DLSS 4.5 "
                        "generates its additional frames with minimal impact "
                        "to responsiveness. NVIDIA's developer guidelines "
                        "require Reflex whenever frame generation is on. Its "
                        "Frame Generation programming guide says plainly that "
                        "the rendered frame is held back so the generated "
                        "ones can be shown first, and calls the extra latency "
                        "of Multi Frame Generation minimal. NVIDIA gives no "
                        "latency figure per multiplier; the twin's "
                        "milliseconds are its own arithmetic."
                    ),
                    novice=(
                        "Reflex makes the game and the graphics card work in step, so "
                        "that a finished frame spends less time waiting in a queue "
                        "before it is shown. NVIDIA says that with Reflex, DLSS 4.5 "
                        "creates its extra frames with minimal impact to "
                        "responsiveness, and its guidelines for developers require "
                        "Reflex whenever frame generation is on. NVIDIA's Frame "
                        "Generation programming guide is plain about the cost. The "
                        "frame the game drew is held back so that the created frames "
                        "can be shown first. The guide calls the extra delay from "
                        "Multi Frame Generation minimal. NVIDIA gives no figure for "
                        "the delay at each multiplier. The milliseconds in this twin "
                        "are the twin's own arithmetic."
                    ),
                    expert=(
                        "Reflex cuts render-queue wait. NVIDIA: with Reflex, DLSS "
                        "4.5's extra frames have minimal impact on responsiveness; "
                        "developer guidelines require Reflex with frame generation. "
                        "The programming guide states the rendered frame is held back "
                        "for the generated ones and calls MFG's added latency minimal. "
                        "No per-multiplier latency figure from NVIDIA; the twin's "
                        "milliseconds are its own arithmetic."
                    ),
                ),
            ),
            CatalogOption(
                id="no-frame-generation",
                name="Leave frame generation off",
                summary="The setting for games where reaction time decides the outcome.",
                details=L(
                    standard=(
                        "With generation off, every displayed frame is a "
                        "rendered one, so input is read at the displayed rate "
                        "and nothing is held back. Super Resolution can stay "
                        "on: it raises the rendered frame rate, which is the "
                        "rate that responsiveness follows."
                    ),
                    novice=(
                        "With frame generation off, every frame on the screen is one "
                        "the game drew. The game reads the mouse once per frame, so it "
                        "reads it as often as the screen shows a new picture, and no "
                        "frame is kept waiting. Super Resolution can stay on. It makes "
                        "each frame cheaper to draw, so the game draws more of them "
                        "each second, and the rate at which the game draws frames is "
                        "the rate that decides how quickly it responds."
                    ),
                    expert=(
                        "Generation off: input at the displayed rate, no hold-back. "
                        "Keep Super Resolution on: it raises the rendered rate, which "
                        "is what responsiveness follows."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="gpu",
        name="Graphics card",
        blurb=L(
            standard=(
                "DLSS runs only on GeForce RTX cards, and what each generation "
                "of card can run differs."
            ),
            novice=(
                "DLSS needs an NVIDIA GeForce RTX graphics card. Not every RTX "
                "card can run every part of it. What a card can do depends on "
                "which generation it belongs to."
            ),
            expert=(
                "RTX only; feature support differs by generation."
            ),
        ),
        limits="Model time and memory come out of the same GPU the game is using",
        region_ids=["tensor-cores", "vram", "flip-meter"],
        options=[
            CatalogOption(
                id="rtx-50",
                name="GeForce RTX 50 Series",
                summary="Everything: Super Resolution, Ray Reconstruction, Multi Frame Generation to 6X, Dynamic.",
                details=L(
                    standard=(
                        "The only cards with Multi Frame Generation, the 6X "
                        "mode and Dynamic Multi Frame Generation. NVIDIA "
                        "credits their tensor cores with up to 2.5X more AI "
                        "processing performance. A tower built around one "
                        "is the "
                        "DellAlienwareArea51 twin's subject."
                    ),
                    novice=(
                        "These are the only cards that can create more than one frame "
                        "for each frame the game draws: Multi Frame Generation, its 6X "
                        "mode, and the Dynamic version that changes the multiplier as "
                        "the game runs. NVIDIA says their tensor cores, the units that "
                        "run neural networks, give up to 2.5 times more AI processing "
                        "performance. The DellAlienwareArea51 twin is about a tower PC "
                        "built around one of these cards."
                    ),
                    expert=(
                        "The only cards with Multi Frame Generation, 6X and Dynamic "
                        "MFG. Tensor cores with up to 2.5X more AI performance per "
                        "NVIDIA. See the DellAlienwareArea51 twin for a tower built "
                        "around one."
                    ),
                ),
            ),
            CatalogOption(
                id="rtx-40",
                name="GeForce RTX 40 Series",
                summary="Super Resolution, Ray Reconstruction and 2X Frame Generation.",
                details=(
                    "Has FP8, so it runs the DLSS 4.5 Super Resolution "
                    "models with the smaller performance cost, and has "
                    "the updated 2X Frame Generation model. It does not "
                    "have Multi Frame Generation."
                ),
            ),
            CatalogOption(
                id="rtx-20-30",
                name="GeForce RTX 20 and 30 Series",
                summary="Super Resolution and Ray Reconstruction; no frame generation.",
                details=L(
                    standard=(
                        "These cards run the transformer models but lack "
                        "FP8, so NVIDIA says Models M and L carry a heavier "
                        "performance impact and suggests Model K. No DLSS "
                        "frame generation of any multiplier."
                    ),
                    novice=(
                        "These older cards can run the transformer networks for Super "
                        "Resolution and Ray Reconstruction. They do not have FP8, the "
                        "compact number format that makes the newest networks fast. "
                        "NVIDIA says Models M and L therefore slow them down more, and "
                        "suggests Model K for them. They cannot create frames at all: "
                        "no DLSS frame generation at any multiplier."
                    ),
                    expert=(
                        "Transformer models run, but without FP8 Models M and L cost "
                        "more; NVIDIA suggests Model K. No DLSS frame generation at "
                        "any multiplier."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="display",
        name="Display",
        blurb=L(
            standard=(
                "The panel sets how many pixels a second there are to fill. "
                "Frame generation is only worth having if the panel has "
                "refresh slots the renderer cannot fill."
            ),
            novice=(
                "The monitor decides how many pixels have to be filled each "
                "second: its width times its height times the number of times "
                "it refreshes. Frame generation is only worth having when the "
                "monitor can show more frames a second than the game can draw."
            ),
            expert=(
                "The panel sets pixels per second; frame generation pays only "
                "where refresh slots outrun the renderer."
            ),
        ),
        limits="Pixels per second = width x height x refresh rate",
        region_ids=["panel", "slot-band", *_STRIP],
        options=[
            CatalogOption(
                id="4k-240",
                name="3840 x 2160 at 240 Hz",
                summary="The panel in the trace: 1,990,656,000 pixels a second.",
                details=L(
                    standard=(
                        "The case NVIDIA aims 6X at. At 240 Hz a 4X multiplier "
                        "needs 60 rendered frames a second and 6X needs 40. "
                        "At NVIDIA's published model costs the trace's scene "
                        "reaches 59 at 4X and its heavier scene 38 at 6X, so "
                        "the panel is a few frames short both times. "
                        "High-refresh OLED monitors are the usual example; "
                        "see DellAlienwareOLED39 for what such a panel does "
                        "with the pixels it is sent."
                    ),
                    novice=(
                        "This is the kind of screen NVIDIA aims the 6X mode at. It "
                        "refreshes 240 times a second. To fill every refresh at 4X the "
                        "game has to draw 60 frames a second, and at 6X it has to draw "
                        "40. OLED monitors with high refresh rates are the usual "
                        "example. The DellAlienwareOLED39 twin shows what such a "
                        "screen does with the pixels it is sent."
                    ),
                    expert=(
                        "NVIDIA's 6X target. At 240 Hz, 4X needs 60 rendered fps and "
                        "6X needs 40. See DellAlienwareOLED39 for what such a panel "
                        "does with the pixels."
                    ),
                ),
            ),
            CatalogOption(
                id="4k-120",
                name="3840 x 2160 at 120 Hz",
                summary="Half the slots: 995,328,000 pixels a second.",
                details=L(
                    standard=(
                        "At 120 Hz a 4X multiplier would mean 30 rendered "
                        "frames a second, so input would be read every 33 ms. "
                        "A lower multiplier on a faster rendered rate is the "
                        "better fit. DellUltraSharp52 is a 120 Hz panel "
                        "with a different pixel ledger of its own."
                    ),
                    novice=(
                        "This screen refreshes 120 times a second. At 4X the game "
                        "would be drawing only 30 frames a second, so it would read "
                        "the mouse only once every 33 milliseconds. "
                        "A lower multiplier, with the game drawing more frames itself, "
                        "suits this screen better. The DellUltraSharp52 twin is about "
                        "a 120 Hz screen with a pixel ledger of its own."
                    ),
                    expert=(
                        "At 120 Hz, 4X means 30 rendered fps and input every 33 ms; a "
                        "lower multiplier on a faster rendered rate fits better. "
                        "DellUltraSharp52 is a 120 Hz panel with its own pixel ledger."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="delivery",
        name="How a game gets it",
        blurb=L(
            standard=(
                "DLSS needs the game's cooperation: only the game can supply "
                "depth, motion vectors and jitter."
            ),
            novice=(
                "DLSS cannot be added to a game from outside. It needs "
                "information that only the game has: how far away each surface "
                "is (depth), how each point in the scene has moved since the "
                "last frame (motion vectors), and the tiny shift the game "
                "applies to the camera each frame (jitter)."
            ),
            expert=(
                "Needs game-supplied depth, motion vectors and jitter."
            ),
        ),
        limits="No game integration, no DLSS; the override changes models, not whether a game supports DLSS",
        region_ids=["game", "buf-depth", "buf-motion"],
        options=[
            CatalogOption(
                id="integration",
                name="Game integration",
                summary="The developer builds DLSS into the game.",
                details=L(
                    standard=(
                        "The game renders at the lower resolution, jitters "
                        "the camera, and passes colour, depth and motion "
                        "vectors to the DLSS library each frame. NVIDIA "
                        "counted over 400 games and apps with Super "
                        "Resolution and over 250 with Multi Frame Generation "
                        "support at the DLSS 4.5 announcement."
                    ),
                    novice=(
                        "The game's developer builds DLSS in. The game then draws its "
                        "picture at the smaller size, shifts the camera very slightly "
                        "each frame (jitter), and hands the DLSS library three things "
                        "for every frame: the colour picture, the distance of each "
                        "surface (depth), and how each point has moved (motion "
                        "vectors). When DLSS 4.5 was announced, NVIDIA counted over "
                        "400 games and apps with Super Resolution and over 250 with "
                        "Multi Frame Generation support."
                    ),
                    expert=(
                        "The game renders low, jitters the camera and passes colour, "
                        "depth and motion vectors to the DLSS library per frame. At "
                        "the DLSS 4.5 announcement NVIDIA counted over 400 games and "
                        "apps with Super Resolution and over 250 with Multi Frame "
                        "Generation."
                    ),
                ),
            ),
            CatalogOption(
                id="app-override",
                name="NVIDIA app DLSS Override",
                summary="Swap in newer models for a game that shipped with older ones.",
                details=L(
                    standard=(
                        "The NVIDIA app can replace a game's DLSS models with "
                        "the current ones and raise its frame generation "
                        "multiplier, in titles that already integrate DLSS. "
                        "This is how the DLSS 4.5 models reached most games: "
                        "NVIDIA lists Model Presets for Super Resolution and "
                        "a Frame Generation override for RTX 50 Series cards."
                    ),
                    novice=(
                        "A game ships with the DLSS networks that were current when it "
                        "was made. The NVIDIA app can swap in the current ones, and "
                        "can raise the frame generation multiplier. It can only do "
                        "this for games that already have DLSS built in. This is how "
                        "the DLSS 4.5 networks reached most games. NVIDIA lists Model "
                        "Presets for Super Resolution, and a Frame Generation override "
                        "for RTX 50 Series cards."
                    ),
                    expert=(
                        "Swaps current models into titles that already integrate DLSS "
                        "and raises their frame generation multiplier; how DLSS 4.5 "
                        "reached most games. NVIDIA lists Model Presets for Super "
                        "Resolution and a Frame Generation override for RTX 50 Series."
                    ),
                ),
            ),
        ],
    ),
]
