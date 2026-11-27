"""Settings catalog for the NVIDIA DLSS twin — backend data, not frontend
code. Categories map onto the pipeline map via ``region_ids`` so the UI can
light up where an option acts. DLSS is software, so the "options" are not
parts: they are the settings a player or a game chooses, and the hardware each
one needs. Copy is written for a technically skilled reader new to the
product; vocabulary (upscaling, transformer, motion vectors, frame
generation, flip metering, FP8) is spelled out on first use. Figures are
NVIDIA's where labelled; everything else is arithmetic or illustrative."""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

_STRIP = [
    "px-rendered", "px-upscaled-1", "px-upscaled-2", "px-upscaled-3",
    "frame-gen-1", "frame-gen-2", "frame-gen-3",
]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="version",
        name="DLSS version",
        blurb=(
            "DLSS is a family of neural networks that has been replaced "
            "piece by piece. The version number names the set."
        ),
        limits="A game ships with one version; the NVIDIA app can override the models in many titles",
        region_ids=["sr-model", "fg-model"],
        options=[
            CatalogOption(
                id="dlss-4-5",
                name="DLSS 4.5 (2026)",
                summary="The current version of Super Resolution, Ray Reconstruction and frame generation: second-generation transformers and up to 6X.",
                details=(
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
            ),
            CatalogOption(
                id="dlss-4",
                name="DLSS 4 (January 2025)",
                summary="Introduced Multi Frame Generation and the first transformer models.",
                details=(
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
            ),
        ],
    ),
    CatalogCategory(
        id="sr-mode",
        name="Super Resolution mode",
        blurb=(
            "How much smaller than the display the game renders. The scale "
            "applies to width and to height, so the pixel count falls with "
            "its square."
        ),
        limits="The rendered share of each frame is the scale squared: 1/4 at Performance",
        region_ids=["renderer", "px-rendered", "px-upscaled-1", "px-upscaled-2", "px-upscaled-3"],
        options=[
            CatalogOption(
                id="quality",
                name="Quality (scaling ratio 1.5, about 67% per axis)",
                summary="2560 x 1440 rendered for a 4K display: four ninths of the pixels.",
                details=(
                    "The mildest upscaling in common use. On its own it "
                    "leaves 4 pixels in 9 rendered. NVIDIA's recommended "
                    "setting keeps the first-generation transformer, "
                    "Model K, for this mode."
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
                details=(
                    "The mode in the trace, and half of the arithmetic "
                    "behind 1 in 16. NVIDIA tuned the DLSS 4.5 Model M for "
                    "it and says Performance mode is now comparable to "
                    "native quality; that is NVIDIA's claim, and this twin "
                    "does not measure image quality."
                ),
            ),
            CatalogOption(
                id="ultra-performance",
                name="Ultra Performance (scaling ratio 3.0, about 33% per axis)",
                summary="1280 x 720 rendered for a 4K display: one ninth of the pixels.",
                details=(
                    "The most aggressive mode. NVIDIA tuned the DLSS 4.5 "
                    "Model L for it at 4K. With 6X generation it gives "
                    "the smallest rendered share the published settings "
                    "reach: 1 pixel in 54."
                ),
            ),
            CatalogOption(
                id="dlaa",
                name="DLAA (100%)",
                summary="Render at the display's resolution and use the network only to anti-alias.",
                details=(
                    "Deep Learning Anti-Aliasing runs the same network "
                    "with no upscaling. Every pixel of every rendered "
                    "frame is rendered; the model's GPU time is still "
                    "spent."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="sr-model",
        name="Super Resolution model",
        blurb=(
            "The network that does the reconstruction. NVIDIA names the "
            "choices as presets with letters."
        ),
        limits="A larger model costs more GPU time per frame; older cards pay more for the newest",
        region_ids=["sr-model", "history", "tensor-cores"],
        options=[
            CatalogOption(
                id="model-m",
                name="Second-generation transformer, Model M",
                summary="DLSS 4.5's model for Performance mode.",
                details=(
                    "NVIDIA says the second-generation model uses five "
                    "times the compute of the first transformer and was "
                    "trained on a larger dataset. On GeForce RTX 40 and 50 "
                    "Series cards it runs in FP8, an 8-bit floating-point "
                    "format, which NVIDIA says doubles inference "
                    "throughput and leaves a minor performance tradeoff "
                    "against the first-generation model."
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
                details=(
                    "NVIDIA's recommended setting keeps it for Quality, "
                    "Balanced and DLAA, and NVIDIA suggests it for GeForce "
                    "RTX 20 and 30 Series cards, which lack FP8 and take a "
                    "heavier performance cost from Models M and L."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="ray-reconstruction",
        name="Ray Reconstruction",
        blurb=(
            "For games with ray-traced or path-traced lighting. Tracing a "
            "few rays per pixel gives a noisy picture; something has to "
            "clean it up."
        ),
        limits="Only in games that integrate it; it does not change the pixel ledger",
        region_ids=["sr-model", "buf-color"],
        options=[
            CatalogOption(
                id="rr-on",
                name="Ray Reconstruction on",
                summary="One network denoises and upscales together.",
                details=(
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
        blurb=(
            "Whole frames the game never drew, placed between frames it "
            "did. The multiplier is displayed frames per rendered frame."
        ),
        limits="Input is read once per rendered frame at every multiplier; the rendered share of frames is 1 over the multiplier",
        region_ids=["fg-model", "frame-gen-1", "frame-gen-2", "frame-gen-3", "sample-tick"],
        options=[
            CatalogOption(
                id="fg-off",
                name="Off (1X)",
                summary="Every displayed frame is a rendered frame.",
                details=(
                    "Input is read as often as frames are shown, and "
                    "nothing is held back. With Performance upscaling "
                    "alone, one displayed pixel in four is rendered."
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
                details=(
                    "The setting in the trace. With Performance upscaling "
                    "one displayed pixel in sixteen is rendered, which is "
                    "the arithmetic that gives NVIDIA's 15 of 16. NVIDIA's "
                    "Frame Generation programming guide says the pacer "
                    "shows three generated frames followed by one "
                    "rendered frame; by the twin's arithmetic the newest "
                    "rendered frame is therefore held back "
                    "three display intervals."
                ),
            ),
            CatalogOption(
                id="mfg-6x",
                name="Multi Frame Generation 6X",
                summary="Five generated frames per rendered frame; DLSS 4.5, GeForce RTX 50 Series.",
                details=(
                    "Released 31 March 2026. NVIDIA says it raises 4K "
                    "frame rates in path-traced titles by up to 35% over "
                    "4X and aims it at 240 Hz and 360 Hz monitors. It "
                    "works in select titles with newer frame generation "
                    "files. With Performance upscaling one displayed "
                    "pixel in twenty-four is rendered, which NVIDIA states "
                    "as DLSS 4.5 drawing 23 out of every 24 pixels with "
                    "AI."
                ),
            ),
            CatalogOption(
                id="mfg-dynamic",
                name="Dynamic Multi Frame Generation",
                summary="The multiplier changes as the game runs, to hold the display's refresh rate.",
                details=(
                    "NVIDIA compares it to an automatic transmission: it "
                    "watches the gap between the GPU's output and the "
                    "display's maximum refresh rate, or a frame rate the "
                    "player sets, and shifts the multiplier up when "
                    "performance dips and down when the load lightens, up "
                    "to 6X. NVIDIA notes it is not compatible with frame "
                    "rate limiters or V-Sync. The trace's last step is "
                    "one such shift, and shows what it trades."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="pacing",
        name="Frame pacing",
        blurb=(
            "Generated frames are produced in groups and must be shown "
            "evenly. Something has to keep the timetable."
        ),
        limits="One frame per refresh slot; the rendered frame of each interval is shown last",
        region_ids=["flip-meter", "slot-band"],
        options=[
            CatalogOption(
                id="flip-metering",
                name="Hardware flip metering",
                summary="The display engine holds each frame until its slot.",
                details=(
                    "NVIDIA says the GeForce RTX 50 Series shifted frame "
                    "pacing logic to the display engine, and that the "
                    "engine has twice the pixel processing capability of "
                    "its predecessor. TechPowerUp's technical article "
                    "(read from an archived copy) gives this hardware, "
                    "together with the cards' improved tensor cores, as "
                    "the reason Multi Frame Generation is limited to "
                    "those cards."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="latency",
        name="Latency",
        blurb=(
            "How long it takes for a movement of the mouse to change what "
            "is on the screen. Frame generation raises the displayed frame "
            "rate without raising the rate at which input is read."
        ),
        limits="Input rate equals the rendered frame rate; the hold-back NVIDIA documents comes to (multiplier - 1) display intervals by the twin's arithmetic",
        region_ids=["input", "game", "sample-tick"],
        options=[
            CatalogOption(
                id="reflex",
                name="NVIDIA Reflex",
                summary="The low-latency feature NVIDIA requires with frame generation.",
                details=(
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
            ),
            CatalogOption(
                id="no-frame-generation",
                name="Leave frame generation off",
                summary="The setting for games where reaction time decides the outcome.",
                details=(
                    "With generation off, every displayed frame is a "
                    "rendered one, so input is read at the displayed rate "
                    "and nothing is held back. Super Resolution can stay "
                    "on: it raises the rendered frame rate, which is the "
                    "rate that responsiveness follows."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="gpu",
        name="Graphics card",
        blurb=(
            "DLSS runs only on GeForce RTX cards, and what each generation "
            "of card can run differs."
        ),
        limits="Model time and memory come out of the same GPU the game is using",
        region_ids=["tensor-cores", "vram", "flip-meter"],
        options=[
            CatalogOption(
                id="rtx-50",
                name="GeForce RTX 50 Series",
                summary="Everything: Super Resolution, Ray Reconstruction, Multi Frame Generation to 6X, Dynamic.",
                details=(
                    "The only cards with Multi Frame Generation, the 6X "
                    "mode and Dynamic Multi Frame Generation. NVIDIA "
                    "credits their tensor cores with up to 2.5X more AI "
                    "processing performance. A tower built around one "
                    "is the "
                    "DellAlienwareArea51 twin's subject."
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
                details=(
                    "These cards run the transformer models but lack "
                    "FP8, so NVIDIA says Models M and L carry a heavier "
                    "performance impact and suggests Model K. No DLSS "
                    "frame generation of any multiplier."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="display",
        name="Display",
        blurb=(
            "The panel sets how many pixels a second there are to fill. "
            "Frame generation is only worth having if the panel has "
            "refresh slots the renderer cannot fill."
        ),
        limits="Pixels per second = width x height x refresh rate",
        region_ids=["panel", "slot-band", *_STRIP],
        options=[
            CatalogOption(
                id="4k-240",
                name="3840 x 2160 at 240 Hz",
                summary="The panel in the trace: 1,990,656,000 pixels a second.",
                details=(
                    "The case NVIDIA aims 6X at. At 240 Hz a 4X multiplier "
                    "needs 60 rendered frames a second and 6X needs 40. "
                    "High-refresh OLED monitors are the usual example; "
                    "see DellAlienwareOLED39 for what such a panel does "
                    "with the pixels it is sent."
                ),
            ),
            CatalogOption(
                id="4k-120",
                name="3840 x 2160 at 120 Hz",
                summary="Half the slots: 995,328,000 pixels a second.",
                details=(
                    "At 120 Hz a 4X multiplier would mean 30 rendered "
                    "frames a second, so input would be read every 33 ms. "
                    "A lower multiplier on a faster rendered rate is the "
                    "better fit. DellUltraSharp52 is a 120 Hz panel "
                    "with a different pixel ledger of its own."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="delivery",
        name="How a game gets it",
        blurb=(
            "DLSS needs the game's cooperation: only the game can supply "
            "depth, motion vectors and jitter."
        ),
        limits="No game integration, no DLSS; the override changes models, not whether a game supports DLSS",
        region_ids=["game", "buf-depth", "buf-motion"],
        options=[
            CatalogOption(
                id="integration",
                name="Game integration",
                summary="The developer builds DLSS into the game.",
                details=(
                    "The game renders at the lower resolution, jitters "
                    "the camera, and passes colour, depth and motion "
                    "vectors to the DLSS library each frame. NVIDIA "
                    "counted over 400 games and apps with Super "
                    "Resolution and over 250 with Multi Frame Generation "
                    "support at the DLSS 4.5 announcement."
                ),
            ),
            CatalogOption(
                id="app-override",
                name="NVIDIA app DLSS Override",
                summary="Swap in newer models for a game that shipped with older ones.",
                details=(
                    "The NVIDIA app can replace a game's DLSS models with "
                    "the current ones and raise its frame generation "
                    "multiplier, in titles that already integrate DLSS. "
                    "This is how the DLSS 4.5 models reached most games: "
                    "NVIDIA lists Model Presets for Super Resolution and "
                    "a Frame Generation override for RTX 50 Series cards."
                ),
            ),
        ],
    ),
]
