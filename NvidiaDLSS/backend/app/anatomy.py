"""Pipeline map for NVIDIA DLSS (DLSS 4.5).

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 58 coordinate space that the frontend renders as SVG, and the
wires between them listed as data too. Geometry is a functional block diagram,
a mental model of where pixels come from, not a chip layout or NVIDIA's
internal design (project scope guardrail).

The drawing makes the twin's argument in space, twice.

The top half is the pipeline, left to right: the game and the player's input,
the renderer, the three buffers it hands on, the two neural networks, the
frame history and the pacing hardware, and the panel. Input is wired to the
game and to nothing else, and the frame generation model is wired to neither:
a generated frame cannot contain an input sample because nothing on the map
could carry one to it.

The bottom half is the ledger: the four frames the panel shows during one
rendered-frame interval at 4X, drawn in the panel's true 3840 : 2160
proportion. The first is the rendered frame, cut into four equal quarters, of
which one is marked rendered and three upscaled. The other three frames are
generated. The rendered quarter is exactly one sixteenth of the strip's area,
which is the hero counter drawn to scale. Under the strip run the panel's four
refresh slots, and under the first frame alone, the one input sample.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import Photo, PipelineAnatomy, PipelineRegion, SourceLink, Stat, Wire

# Photographs of real parts, attached to the regions they illustrate. Local
# files under frontend/public/photos, fetched and locked by
# scripts/fetch_images.py (images.json, photos.lock.json); url, caption and
# credit are literals copied from the lock.
PHOTO_RTX5090_PALIT_CARD = Photo(
    url="/photos/rtx5090-palit-card-1600.webp",
    caption=(
        "A GeForce RTX 5090 (a Palit GameRock card). DLSS is software; this "
        "is the kind of hardware it runs on. The tensor cores and the video "
        "memory this map draws are under the cooler."
    ),
    credit="PantheraLeo1359531 · CC BY 4.0 · Wikimedia Commons",
)

#: The ledger strip: four frames of 20 x 11.25 (exactly 3840 : 2160), 2 apart.
_FRAME_W = 20.0
_FRAME_H = 11.25
_STRIP_X = 7.0
_STRIP_Y = 31.0
_GAP = 2.0

_LEDGER_NOTE = (
    " The strip along the bottom of the map is one rendered-frame interval as "
    "the panel shows it with Performance upscaling and 4X Multi Frame "
    "Generation: four frames, each drawn in the panel's 3840 x 2160 "
    "proportion. Areas are to scale, so the rendered quarter is exactly one "
    "sixteenth of the strip. At 6X the strip would hold six frames and the "
    "rendered quarter would be one twenty-fourth; the map draws 4X."
)


def _quarter(rid: str, kind: str, label: str, col: int, row: int, description: str) -> PipelineRegion:
    return PipelineRegion(
        id=rid, kind=kind, label=label, zone="ledger",
        x=_STRIP_X + col * _FRAME_W / 2, y=_STRIP_Y + row * _FRAME_H / 2,
        w=_FRAME_W / 2, h=_FRAME_H / 2,
        description=description + _LEDGER_NOTE,
    )


def _generated(n: int) -> PipelineRegion:
    return PipelineRegion(
        id=f"frame-gen-{n}", kind="generated", label=f"Generated frame {n}", zone="ledger",
        x=_STRIP_X + n * (_FRAME_W + _GAP), y=_STRIP_Y, w=_FRAME_W, h=_FRAME_H,
        description=(
            f"Generated frame {n} of 3: a whole 3840 x 2160 frame, 8,294,400 "
            "pixels, that the game never drew. The frame generation model "
            "made it from the rendered frames on either side of it. No game "
            "code ran for it, so it holds no new input and no new game "
            "state; it shows a moment between two moments the game did "
            "compute." + _LEDGER_NOTE
        ),
    )


_UPSCALED = (
    "Three quarters of the rendered frame's displayed pixels: 6,220,800 of "
    "its 8,294,400. Super Resolution inferred them from the 2,073,600 "
    "rendered samples, the depth buffer, the motion vectors and its own "
    "previous output. Counting them separately from the rendered quarter is "
    "an accounting convention: the model writes the whole output frame, and "
    "the ledger credits one output pixel to the renderer for each pixel it "
    "shaded."
)

ANATOMY = PipelineAnatomy(
    id="dlss-4-5",
    name="NVIDIA DLSS 4.5 · Super Resolution, Ray Reconstruction, Multi Frame Generation",
    vendor="NVIDIA",
    form_factor="Software: neural networks run on a GeForce RTX GPU's tensor cores, delivered through game integrations, drivers and the NVIDIA app",
    generation="DLSS 4.5 (2026): second-generation transformer Super Resolution and Ray Reconstruction, Multi Frame Generation up to 6X, Dynamic Multi Frame Generation",
    year=2026,
    width=100,
    height=58,
    overview=L(
        novice=(
            "DLSS is software from NVIDIA that runs on its GeForce RTX "
            "graphics cards while a game is playing. Its job is to let the "
            "card show far more picture than it actually draws. A game "
            "picture is made of pixels, small coloured dots, and working out "
            "each one is expensive. DLSS has the game draw fewer of them and "
            "uses neural networks, programs trained on a great many example "
            "pictures, to work out the rest. It does this in two ways. Super "
            "Resolution has the game draw each picture small and enlarges it "
            "to the screen's full size, using what it remembers from the "
            "pictures just before. Multi Frame Generation invents whole "
            "extra pictures to go in between the ones the game drew. A third "
            "part, Ray Reconstruction, cleans up the grainy lighting that "
            "realistic light simulation produces. The version these parts "
            "belong to is DLSS 4.5, released in stages during 2026. In "
            "September 2026 NVIDIA added DLSS 5, a separate network that "
            "changes how lighting and materials look and adds no pixels, "
            "so this page does not follow it. With the settings "
            "this page follows, only 1 pixel in every 16 you see was drawn "
            "by the game; NVIDIA itself says DLSS generates 15 of every 16. "
            "The top of the map is the path a picture takes from the game to "
            "the screen. The strip along the bottom is that 1 in 16 drawn to "
            "scale. The page also follows what this costs: the game reacts "
            "to your hands only as often as it truly draws, and the networks "
            "take time and memory of their own."
        ),
        plain=(
            "DLSS (Deep Learning Super Sampling) is NVIDIA's set of neural "
            "rendering features for GeForce RTX graphics cards. Super "
            "Resolution renders each frame at a lower resolution and "
            "reconstructs it at the display's resolution. Ray "
            "Reconstruction does the same while also replacing the "
            "denoisers that ray-traced lighting needs. Frame Generation "
            "creates whole frames between rendered ones, and Multi Frame "
            "Generation creates several. The current version of these "
            "features is DLSS 4.5: a "
            "second-generation transformer model for Super Resolution "
            "(January 2026), Dynamic Multi Frame Generation and a 6X mode "
            "(March 2026, RTX 50 Series only), and second-generation Ray "
            "Reconstruction (25 August 2026, as an early-access release). "
            "DLSS 5 (September 2026, RTX 50 Series) adds a neural "
            "rendering stage for lighting and materials; it is optional, "
            "changes no pixel count, and is not modelled here. This twin follows "
            "one second of 4K output at 240 Hz as a pixel ledger. With "
            "Performance upscaling and 4X generation, 1 displayed pixel in "
            "16 is rendered; NVIDIA's statement for DLSS 4 is that it "
            "generates 15 of every 16. The costs get their own steps: input "
            "is read at the rendered frame rate, and the models use GPU "
            "time and video memory."
        ),
        standard=(
            "DLSS is NVIDIA's neural rendering stack for GeForce RTX GPUs, "
            "and this twin is about one property of it: most of the pixels "
            "it puts on the screen were never rendered. Super Resolution "
            "has the game render at a fraction of the output resolution and "
            "reconstructs each frame from jittered samples, depth, motion "
            "vectors and its own previous output. Ray Reconstruction is the "
            "variant that also replaces the denoisers of ray-traced "
            "lighting. Multi Frame Generation then produces whole frames "
            "between rendered ones: up to three per rendered frame in DLSS "
            "4 (January 2025), up to five in DLSS 4.5, whose 6X mode and "
            "Dynamic Multi Frame Generation shipped on 31 March 2026 for "
            "GeForce RTX 50 Series cards. DLSS 4.5 also replaced the Super "
            "Resolution transformer with a second-generation model in "
            "January 2026. DLSS 5, released in September 2026 for RTX 50 "
            "Series cards, adds 3D-Guided Neural Rendering, which "
            "alters lighting and materials one frame in, one frame out; "
            "NVIDIA calls it optional and independent of the features "
            "followed here, and it adds no term to the pixel ledger, so "
            "Super Resolution and Multi Frame Generation are still the "
            "DLSS 4.5 ones. The map has two halves. The top is the pipeline, "
            "left to right, from the game and the player's input to the "
            "panel; input is wired to the game and nowhere else. The bottom "
            "is the ledger drawn to scale: one rendered frame cut in "
            "quarters beside the three frames generated after it, so the "
            "rendered quarter is one sixteenth of the strip. The trace "
            "follows one second of 3840 x 2160 at 240 Hz and keeps "
            "rendered + upscaled + generated equal to displayed, to the "
            "pixel. NVIDIA states the result for DLSS 4 as 15 of every 16 "
            "pixels generated, and for DLSS 4.5 as 23 of every 24. Then it shows what that buys and what it "
            "does not: 236 frames a second of motion on a panel with room "
            "for 240, input read 59 times a second, and a quarter of the "
            "GPU's time spent on inference. The pixel arithmetic is exact. "
            "The two model run times are NVIDIA's published figures for a "
            "GeForce RTX 5090 at 4K, the two video-memory figures are "
            "NVIDIA's approximate ones, the scene's render time is "
            "illustrative, and image quality is not modelled."
        ),
        technical=(
            "DLSS 4.5 on GeForce RTX: Super Resolution (second-generation "
            "transformer, Models M and L; all RTX GPUs, FP8 on RTX 40/50), "
            "Ray Reconstruction (second-generation, 25 August 2026, early access), "
            "Multi Frame Generation to 6X and Dynamic MFG (RTX 50, 31 March "
            "2026, with flip metering in the display engine). Map: pipeline "
            "above (game, renderer, colour / depth / motion-vector buffers, "
            "SR and FG models, history, flip metering, panel); ledger strip "
            "below (one rendered frame in quarters + three generated "
            "frames, areas to scale: 1 : 3 : 12). Trace: one second of "
            "3840 x 2160 at 240 Hz; rendered + upscaled + generated = "
            "displayed exactly; share 1/16 at Performance + 4X (NVIDIA: 15 "
            "of 16 generated), 1/24 at 6X (NVIDIA: 23 of 24). Input sampled "
            "at the rendered rate. Model run times: NVIDIA's RTX 5090 rows "
            "at 4K (SR 1.05 ms, FG 4X 3.32 ms), so 59 rendered frames and "
            "236 displayed at 4X; render time illustrative; "
            "VRAM from NVIDIA's guides. DLSS 5 neural rendering (September "
            "2026, RTX 50) is not modelled: no pixel-count change."
        ),
        expert=(
            "DLSS 4.5: SR, RR, MFG to 6X. Pipeline map above a to-scale "
            "1 : 3 : 12 ledger strip. Share 1/16 at Performance + 4X, 1/24 "
            "at 6X; input at the rendered rate."
        ),
    ),
    regions=[
        # --- the PC ----------------------------------------------------
        PipelineRegion(
            id="game", kind="engine", label="Game", zone="pc",
            x=3, y=5, w=13, h=11,
            description=L(
                standard=(
                    "The game itself, running on the CPU: physics, animation, "
                    "game logic, and the reading of the player's mouse and "
                    "keyboard. It runs once for each frame it asks the renderer "
                    "to draw. It is the only place on the map where input "
                    "enters the picture, and it does not run for a generated "
                    "frame. With frame generation on, the game still runs at "
                    "the rendered frame rate, whatever the display shows."
                ),
                novice=(
                    "The game itself, running on the computer's main processor, "
                    "the CPU. It works out physics, animation and the rules of the "
                    "game, and it reads the player's mouse and keyboard. It does "
                    "all of this once for every frame it asks the graphics card to "
                    "draw. It is the only place on the map where the player's "
                    "input comes into the picture. It does not run for a frame "
                    "that DLSS creates. So with frame generation on, the game "
                    "still runs only as often as frames are drawn, whatever number "
                    "of frames the screen shows."
                ),
                expert=(
                    "Game simulation on the CPU: physics, animation, logic, input "
                    "sampling, once per rendered frame. The only entry point for "
                    "input; it does not run for generated frames, so it runs at "
                    "the rendered rate whatever is displayed."
                ),
            ),
        ),
        PipelineRegion(
            id="input", kind="input", label="Mouse and keyboard", zone="pc",
            x=3, y=19, w=13, h=4,
            description=L(
                standard=(
                    "The player's input. Its one connection on the map goes to "
                    "the game. Nothing connects it to either neural network, "
                    "which is the latency lesson in one wire: a frame the game "
                    "did not run for has no way of knowing what the player did. "
                    "NVIDIA Reflex, the low-latency feature NVIDIA requires with "
                    "frame generation, works on this path by reducing how long "
                    "a rendered frame waits in queues; NVIDIA says the "
                    "additional frames then have minimal impact on "
                    "responsiveness. A further technique, Reflex Frame Warp, "
                    "was announced in January 2025: NVIDIA's research page "
                    "describes it as shifting an already rendered frame to "
                    "the newest camera position just before display. Its "
                    "current availability was not checked for this twin."
                ),
                novice=(
                    "The player's mouse and keyboard. On the map they have one "
                    "connection, and it goes to the game. Nothing connects them to "
                    "either neural network. That one wire holds the lesson about "
                    "delay: a frame that the game did not run for cannot know what "
                    "the player did. NVIDIA Reflex is the low-delay feature NVIDIA "
                    "requires whenever frame generation is on. It works on this "
                    "path, by cutting the time a drawn frame waits in queues. "
                    "NVIDIA says the extra frames then have minimal impact on "
                    "responsiveness. A further technique, Reflex Frame Warp, was "
                    "announced in January 2025. NVIDIA's research page describes "
                    "it as shifting a frame that has already been drawn to the "
                    "newest camera position just before it is shown. Whether it is "
                    "available now was not checked for this twin."
                ),
                expert=(
                    "Input, wired only to the game and to neither network: a frame "
                    "the game did not run for carries no input. Reflex, required "
                    "with frame generation, shortens queue time on this path; "
                    "NVIDIA says the added frames then have minimal impact on "
                    "responsiveness. Reflex Frame Warp (announced January 2025) "
                    "reprojects a rendered frame to the newest camera position "
                    "before display; current availability unchecked."
                ),
            ),
        ),
        # --- the GPU ---------------------------------------------------
        PipelineRegion(
            id="renderer", kind="render", label="Renderer · 1920 x 1080", zone="gpu",
            x=21, y=5, w=13, h=11,
            description=L(
                standard=(
                    "The conventional part of the GPU's work: rasterisation or "
                    "path tracing, working out the colour of each pixel from "
                    "the scene's geometry, materials and lights. With DLSS "
                    "Super Resolution in Performance mode it draws at half the "
                    "output's width and half its height, so 2,073,600 pixels "
                    "per frame where the panel has 8,294,400. It also shifts "
                    "the camera by a fraction of a pixel each frame (jitter), "
                    "so that successive frames sample slightly different "
                    "points of the scene. NVIDIA's DLSS programming guide gives "
                    "the scaling ratio of each mode: 1.5 for Quality, 1.724 "
                    "for Balanced, 2.0 for Performance and 3.0 for Ultra "
                    "Performance, which is about 67%, 58%, 50% and 33% of "
                    "the output on each axis."
                ),
                novice=(
                    "The renderer is the traditional part of a graphics card's "
                    "work. It works out the colour of every pixel from the shapes, "
                    "surfaces and lights in the scene, by one of two methods "
                    "called rasterisation and path tracing. With DLSS Super "
                    "Resolution in Performance mode it draws a picture half as "
                    "wide and half as tall as the screen. That is 2,073,600 pixels "
                    "per frame, where the screen has 8,294,400. It also moves the "
                    "camera by a fraction of a pixel each frame, which is called "
                    "jitter, so that one frame after another samples slightly "
                    "different points of the scene. NVIDIA's DLSS programming "
                    "guide gives the scaling ratio for each mode: 1.5 for Quality, "
                    "1.724 for Balanced, 2.0 for Performance and 3.0 for Ultra "
                    "Performance. In terms of the screen's width or height, those "
                    "are about 67%, 58%, 50% and 33%."
                ),
                expert=(
                    "Rasterisation or path tracing. In Performance mode it renders "
                    "half width and half height: 2,073,600 pixels per frame "
                    "against the panel's 8,294,400, with sub-pixel camera jitter "
                    "each frame. Scaling ratios per NVIDIA's DLSS programming "
                    "guide: 1.5 Quality, 1.724 Balanced, 2.0 Performance, 3.0 "
                    "Ultra Performance (about 67%, 58%, 50%, 33% per axis)."
                ),
            ),
        ),
        PipelineRegion(
            id="buf-color", kind="buffer", label="Colour", zone="gpu",
            x=38, y=5, w=11, h=3,
            description=L(
                standard=(
                    "The rendered frame: 1920 x 1080 pixels of colour, jittered "
                    "by a sub-pixel offset. In a path-traced game it is noisy, "
                    "because only a few light rays are traced per pixel; "
                    "cleaning that up is Ray Reconstruction's part."
                ),
                novice=(
                    "The frame the game drew: a picture of 1920 x 1080 coloured "
                    "pixels, with the camera shifted by a fraction of a pixel "
                    "(jitter). In a path-traced game this picture is grainy, or "
                    "noisy, because only a few rays of light are followed for each "
                    "pixel. Cleaning that up is the job of Ray Reconstruction."
                ),
                expert=(
                    "The rendered colour buffer, 1920 x 1080, sub-pixel jittered. "
                    "Noisy under path tracing at few rays per pixel; Ray "
                    "Reconstruction handles that."
                ),
            ),
        ),
        PipelineRegion(
            id="buf-depth", kind="buffer", label="Depth", zone="gpu",
            x=38, y=9, w=11, h=3,
            description=L(
                standard=(
                    "For each rendered pixel, how far from the camera the "
                    "surface in it is. The networks use it to tell which "
                    "surface is in front when things overlap or come apart "
                    "between frames. A video has no such information; a game "
                    "has it for free, because it computed it to draw the frame."
                ),
                novice=(
                    "A record, for every pixel the game drew, of how far from the "
                    "camera the surface in that pixel is. The networks use it to "
                    "tell which surface is in front when things overlap, or when "
                    "they move apart between one frame and the next. An ordinary "
                    "video carries no such information. A game has it at no extra "
                    "cost, because it had to work it out in order to draw the "
                    "frame."
                ),
                expert=(
                    "Per-pixel depth. Lets the networks resolve occlusion and "
                    "disocclusion between frames. Free to a game, absent from "
                    "video."
                ),
            ),
        ),
        PipelineRegion(
            id="buf-motion", kind="buffer", label="Motion vectors", zone="gpu",
            x=38, y=13, w=11, h=3,
            description=L(
                standard=(
                    "For each rendered pixel, where that point of the scene was "
                    "in the previous frame. The game knows this exactly because "
                    "it moved the objects and the camera itself. Super "
                    "Resolution uses the vectors to line its history up with "
                    "the present frame. Frame generation uses them as well: "
                    "NVIDIA's Frame Generation programming guide lists its "
                    "inputs as the colour buffers of the current and previous "
                    "frames, with depth, per-pixel motion vectors, camera "
                    "matrices and optional user-interface hints, combined "
                    "with an optical flow that an AI model predicts (DLSS 3 "
                    "took that flow from dedicated hardware)."
                ),
                novice=(
                    "A record, for every pixel the game drew, of where that point "
                    "of the scene was in the frame before. The game knows this "
                    "exactly, because it moved the objects and the camera itself. "
                    "Super Resolution uses these motion vectors to line up what it "
                    "remembers from earlier frames with the present one. Frame "
                    "generation uses them too. NVIDIA's Frame Generation "
                    "programming guide lists what goes into it: the colour "
                    "pictures of the current and previous frames, depth, the "
                    "motion vector for each pixel, the camera's position data "
                    "(camera matrices), and optional hints about the on-screen "
                    "interface. These are combined with an optical flow, an "
                    "estimate of how the picture is moving, that an AI model "
                    "predicts. In DLSS 3 that estimate came from dedicated "
                    "hardware."
                ),
                expert=(
                    "Per-pixel motion vectors, exact because the game moved "
                    "everything itself. Super Resolution uses them to align "
                    "history; frame generation takes current and previous colour, "
                    "depth, motion vectors, camera matrices and optional UI hints "
                    "(NVIDIA's Frame Generation programming guide), combined with "
                    "AI-predicted optical flow (hardware optical flow in DLSS 3)."
                ),
            ),
        ),
        PipelineRegion(
            id="sr-model", kind="model", label="Super Resolution", zone="gpu",
            x=53, y=5, w=13, h=5,
            description=L(
                standard=(
                    "The upscaling network. It takes the rendered frame, depth, "
                    "motion vectors and its own previous output frames, and "
                    "produces a frame at the display's resolution. DLSS 4 "
                    "(January 2025) moved it from a convolutional network to a "
                    "transformer, which NVIDIA said had double the parameters. "
                    "DLSS 4.5 (January 2026) replaced that with a "
                    "second-generation transformer that NVIDIA says uses five "
                    "times the compute of the first: Model M tuned for "
                    "Performance mode and Model L for Ultra Performance at 4K, "
                    "with the earlier Model K kept for the other modes. Ray "
                    "Reconstruction is the variant of this network for "
                    "ray-traced games, which also takes over from the "
                    "hand-tuned denoisers; NVIDIA released a second-generation "
                    "version of it on 25 August 2026, at first as an "
                    "early-access update in the NVIDIA app."
                ),
                novice=(
                    "The network that enlarges the picture. It takes four things: "
                    "the frame the game drew, the depth record, the motion "
                    "vectors, and the frames it produced itself a moment ago. From "
                    "them it produces a frame at the screen's full size. DLSS 4, "
                    "in January 2025, changed it from a convolutional network to a "
                    "transformer, a newer kind of neural network, which NVIDIA "
                    "said had twice as many parameters (the numbers a network "
                    "learns). DLSS 4.5, in January 2026, replaced that with a "
                    "second-generation transformer, which NVIDIA says does five "
                    "times the computing of the first. It comes as Model M, tuned "
                    "for Performance mode, and Model L, tuned for Ultra "
                    "Performance at 4K. The earlier Model K is kept for the other "
                    "modes. Ray Reconstruction is the version of this network for "
                    "ray-traced games. It also takes over from the noise-removing "
                    "filters that programmers used to tune by hand. NVIDIA "
                    "released a second-generation version of it on 25 August 2026, "
                    "at first as an early-access update in the NVIDIA app."
                ),
                expert=(
                    "The upscaler: rendered frame, depth, motion vectors and its "
                    "own prior outputs in, display-resolution frame out. CNN to "
                    "transformer in DLSS 4 (January 2025, double the parameters "
                    "per NVIDIA); second-generation transformer in DLSS 4.5 "
                    "(January 2026, 5x the compute): Model M for Performance, "
                    "Model L for Ultra Performance at 4K, Model K elsewhere. Ray "
                    "Reconstruction is the ray-tracing variant that also replaces "
                    "hand-tuned denoisers; second generation released 25 August "
                    "2026, early access in the NVIDIA app."
                ),
            ),
        ),
        PipelineRegion(
            id="fg-model", kind="model", label="Frame generation", zone="gpu",
            x=53, y=11, w=13, h=5,
            description=L(
                standard=(
                    "The network that makes whole frames. It takes two "
                    "consecutive finished frames and produces the frames "
                    "between them: one in Frame Generation (2X), up to three in "
                    "DLSS 4's Multi Frame Generation (4X), up to five in DLSS "
                    "4.5's 6X mode. NVIDIA says the DLSS 4 model needs to run only "
                    "once per rendered frame to generate multiple frames (its "
                    "research page says half of the network runs once per pair "
                    "of frames and a much smaller half once per generated "
                    "frame), and is 40% "
                    "faster and uses 30% less video memory than the DLSS 3 "
                    "model it replaced. Look at its wires: frames from Super "
                    "Resolution, depth and motion vectors from the buffers, "
                    "and out to the pacing hardware. Nothing reaches it from "
                    "the game or the input. Multi Frame Generation needs a "
                    "GeForce RTX 50 Series card; RTX 40 Series cards have the "
                    "2X mode."
                ),
                novice=(
                    "The network that creates whole frames. It takes two finished "
                    "frames, one after the other, and produces the frames that go "
                    "between them. It makes one in Frame Generation (2X), up to "
                    "three in DLSS 4's Multi Frame Generation (4X), and up to five "
                    "in the 6X mode of DLSS 4.5. NVIDIA says the DLSS 4 model "
                    "needs to run only once for each drawn frame to create "
                    "several. Its research page explains that half of the network "
                    "runs once for each pair of frames, and a much smaller half "
                    "runs once for each created frame. NVIDIA also says it is 40% "
                    "faster and uses 30% less video memory than the DLSS 3 model "
                    "it replaced. Look at its wires on the map. Frames come in "
                    "from Super Resolution, depth and motion vectors come in from "
                    "the buffers, and its output goes to the pacing hardware. "
                    "Nothing reaches it from the game or from the player's input. "
                    "Multi Frame Generation needs a GeForce RTX 50 Series card. "
                    "RTX 40 Series cards have the 2X mode."
                ),
                expert=(
                    "The frame-generation network: interpolates between two "
                    "consecutive finished frames, one frame at 2X, up to three at "
                    "4X (DLSS 4), up to five at 6X (DLSS 4.5). Runs once per "
                    "rendered frame (half per frame pair, a much smaller half per "
                    "generated frame, per NVIDIA's research page); 40% faster and "
                    "30% less VRAM than the DLSS 3 model. Inputs: Super Resolution "
                    "frames, depth, motion vectors; output to pacing. No wire from "
                    "game or input. MFG needs RTX 50 Series; RTX 40 Series has 2X."
                ),
            ),
        ),
        PipelineRegion(
            id="history", kind="history", label="Frame history", zone="gpu",
            x=69, y=5, w=10, h=5,
            description=L(
                standard=(
                    "The upscaler's own previous output frames, fed back in. "
                    "Because the renderer jitters the camera, the last several "
                    "frames between them hold samples at more positions than "
                    "any single frame does. The history is where the detail of "
                    "an upscaled frame comes from, and also where its typical "
                    "faults come from: when the history is wrong for the "
                    "present frame, for instance where something has just "
                    "been uncovered, the result can ghost or smear until new "
                    "samples arrive."
                ),
                novice=(
                    "The frames that the enlarging network itself produced a "
                    "moment ago, fed back into it. Because the game shifts the "
                    "camera slightly every frame, the last several frames between "
                    "them have sampled the scene at more points than any one frame "
                    "has. This history is where the fine detail in an enlarged "
                    "frame comes from. It is also where the typical faults come "
                    "from. Sometimes the history does not fit the present frame, "
                    "for example where something has just come into view from "
                    "behind another object. Then the result can show ghost images "
                    "or smears until fresh samples arrive."
                ),
                expert=(
                    "The upscaler's fed-back outputs. Jitter means recent frames "
                    "jointly hold more sample positions than any one; the source "
                    "of upscaled detail and of its artefacts: where history is "
                    "invalid, as at disocclusions, ghosting or smearing persists "
                    "until new samples arrive."
                ),
            ),
        ),
        PipelineRegion(
            id="flip-meter", kind="pacing", label="Flip metering", zone="gpu",
            x=69, y=11, w=10, h=5,
            description=L(
                standard=(
                    "The display engine: "
                    + term("display engine", "the part of the GPU that hands finished frames to the monitor")
                    + ". Generated frames come out "
                    "of the model in a group, not evenly, so something has to "
                    "hold each frame until its moment. NVIDIA says the GeForce "
                    "RTX 50 Series shifted that frame pacing logic into the "
                    "display engine and calls it hardware flip metering. The "
                    "order it keeps is the one NVIDIA's Frame Generation "
                    "programming guide sets out: the generated frames go "
                    "first, and the rendered frame that completes the "
                    "interval, which was held back for them, is shown last."
                ),
                novice=(
                    "The display engine is the part of the graphics card that "
                    "hands finished frames to the monitor. Created frames come out "
                    "of the network in a group, not at even intervals, so "
                    "something has to hold each one until its moment. NVIDIA says "
                    "the GeForce RTX 50 Series moved that timing job into the "
                    "display engine, and calls it hardware flip metering. The "
                    "order it keeps is the one in NVIDIA's Frame Generation "
                    "programming guide. The created frames are shown first. The "
                    "frame the game drew, which completes the interval and was "
                    "held back for them, is shown last."
                ),
                expert=(
                    "The display engine, which presents frames. Generated frames "
                    "arrive in a group, so each is held to its slot; RTX 50 Series "
                    "does this pacing in the display engine as hardware flip "
                    "metering (NVIDIA). Order per the Frame Generation programming "
                    "guide: generated frames first, the held-back rendered frame "
                    "last."
                ),
            ),
        ),
        PipelineRegion(
            id="vram", kind="memory", label="Video memory", zone="gpu",
            x=21, y=19, w=28, h=4,
            description=L(
                standard=(
                    "The GPU's memory. The networks' weights and working "
                    "buffers live here beside the game's textures and "
                    "geometry. The twin uses 456 MB for upscaling and 598 MB for "
                    "frame generation at 4K. Both are NVIDIA's approximate "
                    "figures from its programming guides: 456.02 MB for the "
                    "Super Resolution model Preset M at 3840 x 2160, and an "
                    "estimate of 598 MB for frame generation at 4K, which "
                    "NVIDIA says hardly changes with the multiplier. On a card with little memory this is a real "
                    "trade: memory given to the models is memory taken from "
                    "the game."
                ),
                novice=(
                    "The graphics card's own memory. The networks keep their "
                    "weights (the numbers they learned) and their working data "
                    "here, next to the game's textures and shapes. The twin uses "
                    "456 MB for enlarging and 598 MB for frame generation at 4K. "
                    "Both are approximate figures from NVIDIA's programming "
                    "guides: 456.02 MB for the Super Resolution model Preset M at "
                    "3840 x 2160, and an estimate of 598 MB for frame generation "
                    "at 4K, which NVIDIA says hardly changes with the multiplier. "
                    "On a card with little memory this is a real trade. Memory "
                    "given to the networks is memory taken from the game."
                ),
                expert=(
                    "VRAM, shared by model weights and buffers with the game's "
                    "assets. 456 MB for upscaling (Preset M at 3840 x 2160: 456.02 "
                    "MB) and an estimated 598 MB for frame generation at 4K, "
                    "nearly multiplier-independent; both NVIDIA's approximate "
                    "programming-guide figures. On a small card, model memory is "
                    "taken from the game."
                ),
            ),
        ),
        PipelineRegion(
            id="tensor-cores", kind="compute", label="Tensor cores", zone="gpu",
            photo=PHOTO_RTX5090_PALIT_CARD,
            x=53, y=19, w=26, h=4,
            description=L(
                standard=(
                    "The GPU hardware that runs the networks: "
                    + term("tensor core", "units built for the matrix arithmetic of neural network inference")
                    + ", the "
                    "subject of the tensor-core mode in this collection's GPU "
                    "twin. Every millisecond they spend on DLSS comes out of "
                    "the same frame the renderer is working in. NVIDIA says "
                    "GeForce RTX 40 and 50 Series cards run the DLSS 4.5 Super "
                    "Resolution model in FP8, an 8-bit floating-point format "
                    "that doubles inference throughput, and that RTX 20 and 30 "
                    "Series cards, lacking FP8, take a heavier performance "
                    "cost."
                ),
                novice=(
                    "The part of the graphics card that runs the neural networks. "
                    "Tensor cores are units built for the kind of arithmetic on "
                    "grids of numbers that a neural network needs. The GPU twin in "
                    "this collection has a tensor-core mode about them. Every "
                    "millisecond they spend on DLSS comes out of the same slice of "
                    "time in which the card is drawing the frame. NVIDIA says "
                    "GeForce RTX 40 and 50 Series cards run the DLSS 4.5 Super "
                    "Resolution model in FP8, a compact way of storing numbers in "
                    "8 bits that doubles how fast the network runs. RTX 20 and 30 "
                    "Series cards do not have FP8, and NVIDIA says the model slows "
                    "them down more."
                ),
                expert=(
                    "Tensor cores: matrix hardware for inference (see the GPU "
                    "twin's tensor-core mode). DLSS time comes out of the "
                    "renderer's frame. RTX 40 and 50 Series run DLSS 4.5 Super "
                    "Resolution in FP8, doubling inference throughput; RTX 20 and "
                    "30 Series lack FP8 and pay more (NVIDIA)."
                ),
            ),
        ),
        # --- the display -----------------------------------------------
        PipelineRegion(
            id="panel", kind="display", label="4K panel · 240 Hz", zone="display",
            x=84, y=5, w=13, h=18,
            description=L(
                standard=(
                    "The monitor: 3840 x 2160 pixels refreshed 240 times a "
                    "second, so 1,990,656,000 pixels shown every second. It "
                    "cannot tell a rendered pixel from an inferred one; it "
                    "shows what it is sent. A 4K 240 Hz panel is the case "
                    "NVIDIA aims the 6X mode at. Displays are the subject of "
                    "the DellAlienwareOLED39 and DellUltraSharp52 twins."
                ),
                novice=(
                    "The monitor. It has 3840 x 2160 pixels and refreshes them 240 "
                    "times a second, so it shows 1,990,656,000 pixels every "
                    "second. It cannot tell a pixel the game drew from one a "
                    "network worked out. It shows whatever it is sent. A 4K screen "
                    "at 240 Hz is the kind NVIDIA aims the 6X mode at. Two other "
                    "twins are about displays: DellAlienwareOLED39 and "
                    "DellUltraSharp52."
                ),
                expert=(
                    "3840 x 2160 at 240 Hz: 1,990,656,000 pixels a second, "
                    "rendered and inferred indistinguishable. The 6X target case. "
                    "See DellAlienwareOLED39 and DellUltraSharp52."
                ),
            ),
        ),
        # --- the ledger strip -------------------------------------------
        _quarter(
            "px-rendered", "rendered", "Rendered", 0, 0,
            "The only part of the strip the game drew: 1920 x 1080 = "
            "2,073,600 pixels, one quarter of one frame out of four. It is "
            "one sixteenth of everything the panel shows in this interval.",
        ),
        _quarter("px-upscaled-1", "upscaled", "Upscaled", 1, 0, _UPSCALED),
        _quarter("px-upscaled-2", "upscaled", "Upscaled", 0, 1, _UPSCALED),
        _quarter("px-upscaled-3", "upscaled", "Upscaled", 1, 1, _UPSCALED),
        _generated(1),
        _generated(2),
        _generated(3),
        PipelineRegion(
            id="slot-band", kind="slots", label="Four refresh slots · 4.167 ms each", zone="ledger",
            x=_STRIP_X, y=45, w=4 * _FRAME_W + 3 * _GAP, h=3,
            description=L(
                standard=(
                    "The panel's refresh slots across one rendered-frame "
                    "interval: four at 4X, each 1/240 of a second. Flip "
                    "metering gives each frame its moment. Over the second "
                    "there are 240 slots and, at NVIDIA's model costs, 236 "
                    "frames in the trace."
                ),
                novice=(
                    "Each time the screen refreshes, there is a slot for one "
                    "frame. This band shows the slots that pass while the game "
                    "draws one frame. At 4X there are four, each lasting 1/240 of "
                    "a second. Flip metering gives each frame its moment. "
                    "Over a whole second the screen has 240 slots, and in the "
                    "trace there are 236 frames to put in them, because the "
                    "networks take some of the graphics card's time."
                ),
                expert=(
                    "Refresh slots per rendered-frame interval: four at 4X, 1/240 "
                    "s each, paced by flip metering. 240 slots, 236 frames a "
                    "second in the trace."
                ),
            ),
        ),
        PipelineRegion(
            id="sample-tick", kind="sample", label="Input read once", zone="ledger",
            x=_STRIP_X, y=50.5, w=_FRAME_W, h=3,
            description=L(
                standard=(
                    "The one input sample in this interval, drawn under the "
                    "only frame it reaches. Nothing is drawn under the three "
                    "generated frames because they contain none. Four frames "
                    "are shown for each time the game reads the mouse, so in "
                    "the trace input arrives 59 times a second under a 236 Hz "
                    "picture."
                ),
                novice=(
                    "The one moment in this interval when the game reads the "
                    "player's input. The mark is drawn under the only frame that "
                    "the reading reaches. Nothing is drawn under the three created "
                    "frames, because they contain no input at all. Four frames are "
                    "shown for each time the game reads the mouse. So in the "
                    "trace the picture changes 236 times a second, and input "
                    "arrives 59 times a second."
                ),
                expert=(
                    "The interval's single input sample, under the only frame it "
                    "reaches; the three generated frames carry none. Four frames "
                    "per input read: 59 Hz input under a 236 Hz picture."
                ),
            ),
        ),
    ],
    wires=[
        Wire(a="input", b="game", path="input"),
        Wire(a="game", b="renderer", path="control"),
        Wire(a="renderer", b="buf-color", path="frames"),
        Wire(a="renderer", b="buf-depth", path="data"),
        Wire(a="renderer", b="buf-motion", path="data"),
        Wire(a="buf-color", b="sr-model", path="frames"),
        Wire(a="buf-depth", b="sr-model", path="data"),
        Wire(a="buf-motion", b="sr-model", path="data"),
        Wire(a="buf-depth", b="fg-model", path="data"),
        Wire(a="buf-motion", b="fg-model", path="data"),
        Wire(a="sr-model", b="history", path="frames"),
        Wire(a="sr-model", b="fg-model", path="frames"),
        Wire(a="sr-model", b="flip-meter", path="frames"),
        Wire(a="fg-model", b="flip-meter", path="frames"),
        Wire(a="flip-meter", b="panel", path="frames"),
        Wire(a="tensor-cores", b="fg-model", path="compute"),
    ],
    stats=[
        Stat(label="Version followed", value="DLSS 4.5 (Super Resolution 6 January 2026; Dynamic and 6X Multi Frame Generation 31 March 2026; Ray Reconstruction 25 August 2026)"),
        Stat(label="Newest DLSS release (not modelled)", value="DLSS 5, 3D-Guided Neural Rendering: September 2026, RTX 50 Series, optional, no pixel-count change"),
        Stat(label="Super Resolution model (NVIDIA)", value="Second-generation transformer, five times the compute of the first; Models M and L"),
        Stat(label="Multi Frame Generation (NVIDIA)", value="Up to 3 generated frames per rendered frame in DLSS 4; up to 5 (6X) in DLSS 4.5"),
        Stat(label="Pixels generated (NVIDIA, DLSS 4)", value="15 of every 16"),
        Stat(label="Pixels drawn with AI (NVIDIA, DLSS 4.5)", value="23 of every 24"),
        Stat(label="This twin's ledger at Performance + 4X", value="1 rendered pixel in 16, exactly"),
        Stat(label="This twin's ledger at Performance + 6X", value="1 rendered pixel in 24, exactly"),
        Stat(label="Display in the trace", value="3840 x 2160 at 240 Hz: 1,990,656,000 pixels a second"),
        Stat(label="GPU support (NVIDIA)", value="Super Resolution on all RTX; 2X Frame Generation on RTX 40 and 50; Multi Frame Generation, Dynamic and 6X on RTX 50"),
        Stat(label="6X against 4X (NVIDIA's claim)", value="Up to 35% higher 4K frame rate in path-traced titles"),
        Stat(label="Render scales (NVIDIA programming guide)", value="Scaling ratio 1.5 Quality, 1.724 Balanced, 2.0 Performance, 3.0 Ultra Performance"),
        Stat(label="Video memory at 4K (NVIDIA programming guides, approximate)", value="456 MB Super Resolution Preset M; 598 MB frame generation"),
        Stat(label="Model run times in the trace (NVIDIA programming guides, GeForce RTX 5090, 4K)", value="1.05 ms Super Resolution Preset M; 3.32 ms 4X frame generation per rendered frame (1.72 ms at 2X)"),
        Stat(label="Scene render time; 5X and 6X generation time", value="Illustrative; the twin's straight line through NVIDIA's 2X and 4X figures (4.12 and 4.92 ms)"),
        Stat(label="Latency hold-back", value="Ordering documented by NVIDIA (rendered frame held back, shown last); the milliseconds are the twin's arithmetic, NVIDIA publishes none"),
    ],
    sources=[
        SourceLink(
            label="NVIDIA — DLSS 4 introduces Multi Frame Generation (January 2025: '15 out of every 16 pixels', up to three generated frames per rendered frame, up to 8X, the frame generation model's speed and memory figures, flip metering, transformer models, GPU support)",
            url="https://www.nvidia.com/en-us/geforce/news/dlss4-multi-frame-generation-ai-innovations/",
        ),
        SourceLink(
            label="NVIDIA — DLSS 4.5: Dynamic Multi Frame Generation, 6X mode and second-generation transformer Super Resolution (6 January 2026: five times the compute, Models M and L, FP8, the 35% claim)",
            url="https://www.nvidia.com/en-us/geforce/news/dlss-4-5-dynamic-multi-frame-gen-6x-2nd-gen-transformer-super-res/",
        ),
        SourceLink(
            label="NVIDIA — DLSS 4.5 Dynamic Multi Frame Generation and 6X mode released (31 March 2026: availability, driver 595.97, RTX 50 Series only, Dynamic mode's limits)",
            url="https://www.nvidia.com/en-us/geforce/news/dlss-4-5-dynamic-multi-frame-generation-6x-mode-released/",
        ),
        SourceLink(
            label="NVIDIA — DLSS Super Resolution Programming Guide, revision 310.6.0 (March 2026: the scaling ratio of each mode, the required inputs and sub-pixel jitter, motion vector definition, execution times and video memory per preset)",
            url="https://github.com/NVIDIA/DLSS/blob/main/doc/DLSS_Programming_Guide_Release.pdf",
        ),
        SourceLink(
            label="NVIDIA — DLSS Frame Generation SDK Programming Guide, version 310.7.0 (June 2026: frame generation's inputs, the held-back rendered frame and presentation order, execution times, 598 MB at 4K)",
            url="https://github.com/NVIDIA/DLSS/blob/main/doc/DLSS-FG%20Programming%20Guide.pdf",
        ),
        SourceLink(
            label="NVIDIA — RTX UI Developer Guidelines (2026: Reflex required with frame generation; 2X on RTX 40 Series or higher, Dynamic and 3X to 6X on RTX 50 Series)",
            url="https://github.com/NVIDIA/DLSS/blob/main/doc/RTX%20UI%20Developer%20Guidelines.pdf",
        ),
        SourceLink(
            label="NVIDIA Research — DLSS 4 (frame generation as interpolation with motion vectors and depth, the split network, about 1 ms per generated 4K frame on an RTX 5090, Reflex Frame Warp)",
            url="https://research.nvidia.com/labs/adlr/DLSS4",
        ),
        SourceLink(
            label="NVIDIA — GeForce at Gamescom 2026: DLSS 4.5 Ray Reconstruction available now (25 August 2026: second-generation transformer Ray Reconstruction, early access, Preset F)",
            url="https://www.nvidia.com/en-us/geforce/news/gamescom-2026-nvidia-geforce-rtx-dlss-4-5-announcements/",
        ),
        SourceLink(
            label="NVIDIA — DLSS 5 available now: 3D-Guided Neural Rendering (1 September 2026: RTX 50 Series, optional and independent of the other features; 'DLSS 4.5 technologies can use AI to draw 23 out of every 24 pixels')",
            url="https://www.nvidia.com/en-us/geforce/news/dlss-5-3d-guided-neural-rendering/",
        ),
        SourceLink(
            label="NVIDIA Developer — DLSS (overview, last updated October 2026: DLSS 4.5 feature list, SDK 310.9.16)",
            url="https://developer.nvidia.com/rtx/dlss",
        ),
        SourceLink(
            label="TechPowerUp — GeForce RTX 50 technical deep dive (January 2025, read from the Internet Archive copy: Multi Frame Generation limited to RTX 50 because of the flip-metering hardware and the improved tensor cores)",
            url="https://www.techpowerup.com/review/nvidia-geforce-rtx-50-technical-deep-dive/4.html",
        ),
        SourceLink(
            label="HotHardware — NVIDIA debuts DLSS 4.5 Ray Reconstruction (25 August 2026, read from the Internet Archive copy: second-generation Ray Reconstruction; no figure quoted)",
            url="https://hothardware.com/news/nvidia-debuts-dlss-45-ray-reconstruction",
        ),
        SourceLink(
            label="Wikipedia — Deep Learning Super Sampling (wikitext read: quality-preset table, which agrees with NVIDIA's programming guide; DLSS 5 and Ray Reconstruction dates, each checked against NVIDIA's own pages)",
            url="https://en.wikipedia.org/wiki/Deep_Learning_Super_Sampling",
        ),
    ],
)


PIXELS_INTRO_TITLE = L(
    novice="Most of the pixels you see were never drawn",
    plain="One second of 4K, counted pixel by pixel",
    standard="Most of the pixels you see were never rendered",
    technical="DLSS 4.5 pixel ledger: one second of 3840 x 2160 at 240 Hz",
    expert="DLSS 4.5 pixel ledger",
)

PIXELS_INTRO = L(
    novice=(
        "Follow one second of a game on a 4K screen that refreshes 240 "
        "times a second. That is nearly two billion coloured dots. First "
        "the game draws all of them itself and manages only 20 pictures a "
        "second. Then DLSS is switched on a piece at a time. The game draws "
        "each picture at a quarter of the size. One network enlarges it. "
        "Another invents three more pictures for each one. Watch the "
        "counter that says what share of the dots the game really drew. It "
        "falls from 1 in 1 to 1 in 4 to 1 in 16, and the three kinds of "
        "dots always add up exactly to what the screen shows. Then watch "
        "what was paid for it: how often the game listens to your hands, "
        "and how much of the graphics card the networks use."
    ),
    plain=(
        "Follow one second of 3840 x 2160 output at 240 Hz as a ledger of "
        "pixels. It starts with every pixel rendered, at 20 frames a "
        "second. Then the render resolution drops to a quarter, Super "
        "Resolution fills each frame out, Multi Frame Generation adds "
        "three frames per rendered frame, and flip metering spaces them. "
        "Rendered plus upscaled plus generated always equals displayed. "
        "The rendered share goes from 1 in 1 to 1 in 16, and to 1 in 24 "
        "at 6X. The last steps show the costs: input is read at the "
        "rendered rate, and the models take GPU time and memory."
    ),
    standard=(
        "Follow one second of 3840 x 2160 at 240 Hz, 1,990,656,000 pixels, "
        "as it is assembled. Rendered natively the scene reaches 20 frames "
        "a second. With DLSS in Performance mode the game renders 1920 x "
        "1080; Super Resolution reconstructs each frame at 4K; Multi "
        "Frame Generation at 4X adds three frames per rendered frame; flip "
        "metering spaces them evenly. The two models cost what NVIDIA "
        "publishes for a GeForce RTX 5090, and at that cost the second "
        "holds 59 rendered frames and 236 on the panel, four short of its "
        "240. Three ledgers run beside the map. "
        "Pixels: rendered + upscaled + generated = displayed, exactly, "
        "with the rendered share falling to 1/16, the figure NVIDIA states "
        "as 15 of every 16 generated. Frames: rendered + generated, "
        "counted against the panel's 240 slots. GPU time: render + upscale "
        "+ generate + unspent = one second. The costs each get a step: "
        "input is read 59 times a second under a 236 Hz picture, and the "
        "newest rendered "
        "frame waits behind the generated ones. The last step shifts to "
        "DLSS 4.5's 6X mode, where the share is 1/24, NVIDIA's 23 of every "
        "24. The pixel arithmetic is exact; the scene's render time is "
        "illustrative, and the model times and memory figures are NVIDIA's."
    ),
    technical=(
        "Pixel trace: native 4K at 20 fps; 1080p60 render with depth and "
        "motion vectors; SR to 2160p (share 1/4); MFG 4X at NVIDIA's RTX "
        "5090 cost to 59 + 177 = 236 frames "
        "(share 1/16; NVIDIA: 15 of 16 generated); flip metering; panel; "
        "latency (input 59 Hz, hold-back 12.712 ms); GPU time and VRAM; "
        "Dynamic MFG to 6X at 38 fps (share 1/24). Ledgers: rendered + "
        "upscaled + generated = displayed; displayed + short = 3840 x 2160 "
        "x 240; GPU microseconds sum to 1,000,000. Render time illustrative."
    ),
    expert=(
        "Native, 1080p render, SR, MFG 4X, pacing, panel, latency, cost, "
        "6X. Pixel, frame and GPU-time ledgers close."
    ),
)


# --- Flow paths (future_enhancements/11, 52) --------------------------------
# What the two networks add to the picture, for the moving markers on the
# pixel page. The rates are never stated here: they are the trace's
# ``upscaled_pixels`` and ``generated_frames``, both zero until the step that
# switches the network on, so each path has a step with nothing moving on it.
#
# Both paths leave their model's right edge, run through flip metering and
# stop at the panel's edge. They keep to the bands just inside the top and
# the bottom of the flip-metering block, clear of the label on its centre
# line, and never enter a block whose label they would cross.
from twinkit.flow import FlowPath  # noqa: E402

_R = {r.id: r for r in ANATOMY.regions}
_INSET = 0.8  # how far inside a block's edge a path runs, in map units

for _a, _b in (("sr-model", "flip-meter"), ("fg-model", "flip-meter"), ("flip-meter", "panel")):
    assert any((w.a, w.b) == (_a, _b) for w in ANATOMY.wires), (_a, _b)


def _upscaled_route() -> list[tuple[float, float]]:
    """Out of Super Resolution near its lower edge, down the gap between
    the models and the pacing column, then along the top band of flip
    metering to the panel's edge."""
    sr, flip, panel = _R["sr-model"], _R["flip-meter"], _R["panel"]
    y_out = sr.y + sr.h - _INSET
    y_run = flip.y + _INSET
    x_gap = (sr.x + sr.w + flip.x) / 2
    return [(sr.x + sr.w, y_out), (x_gap, y_out), (x_gap, y_run), (panel.x, y_run)]


def _generated_route() -> list[tuple[float, float]]:
    """Out of frame generation near its lower edge, straight along the
    bottom band of flip metering to the panel's edge."""
    fg, flip, panel = _R["fg-model"], _R["flip-meter"], _R["panel"]
    y_run = flip.y + flip.h - _INSET
    return [(fg.x + fg.w, y_run), (panel.x, y_run)]


ANATOMY = ANATOMY.model_copy(update={"flow_paths": [
    FlowPath(
        id="upscaled-pixels", kind="data",
        label="Pixels filled in by Super Resolution",
        rate_field="upscaled_pixels", rate_key="upscaledPixels",
        unit="pixels a second", points=_upscaled_route(),
    ),
    FlowPath(
        id="generated-frames", kind="data",
        label="Frames made by frame generation",
        rate_field="generated_frames", rate_key="generatedFrames",
        unit="frames a second", points=_generated_route(),
    ),
]})
