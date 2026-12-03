"""Click-to-photon map for NVIDIA Reflex, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 54 coordinate space that the frontend renders as SVG. It is
a functional pipeline diagram, a mental model of where a click's milliseconds
go, not a picture of any hardware (project scope guardrail).

The drawing makes the twin's argument in space. The click travels left to
right along one row, the mouse, the input buffer, simulation, render
submission, the driver, the GPU, scanout and the panel, in the order the
ledger adds them up. Exactly one shape lies between the driver and the GPU:
the render queue, the thinnest thing on the row, and with Reflex on the trace
never lights it. The Reflex frame pacer is not on the row at all. It sits
above the input buffer, entirely to the left of simulation, because the wait
it imposes happens before the click is sampled and so never ages it. The
SDK's latency markers are a strip over the PC stages only, simulation to GPU:
software in the game cannot see the mouse or the monitor. Frame Warp hangs
below the GPU, off the row, and is drawn dashed: it was announced and had not
been released when this twin was last verified (NVIDIA's pages still read
"coming soon" on November 27, 2026).
"""

from __future__ import annotations

from .leveling import L
from .models import Photo, PipelineAnatomy, SourceLink, Stat, StageRegion

# Photographs of real parts, attached to the regions they illustrate. Local
# files under frontend/public/photos, fetched and locked by
# scripts/fetch_images.py (images.json, photos.lock.json); url, caption and
# credit are literals copied from the lock.
PHOTO_RTX5090_PALIT_CARD = Photo(
    url="/photos/rtx5090-palit-card-1600.webp",
    caption=(
        "A GeForce RTX 5090 (a Palit GameRock card). Reflex is software in "
        "the game and the driver; this is an example of the graphics card the"
        " GPU stage of the pipeline is."
    ),
    credit="PantheraLeo1359531 · CC BY 4.0 · Wikimedia Commons",
)

#: The row every stage on the click's path shares.
PATH_Y = 20.0
PATH_H = 14.0


def _stage(rid: str, kind: str, label: str, x: float, w: float, zone: str,
           description: str) -> StageRegion:
    return StageRegion(
        id=rid, kind=kind, label=label, zone=zone,
        x=x, y=PATH_Y, w=w, h=PATH_H, description=description,
    )


ANATOMY = PipelineAnatomy(
    id="nvidia-reflex",
    name="NVIDIA Reflex · click to photons",
    vendor="NVIDIA",
    form_factor="Software: an SDK integrated by each game, plus a driver; no hardware of its own",
    generation="Reflex Low Latency (2020); Reflex 2 with Frame Warp announced January 2025, not released (still coming soon on NVIDIA's pages on November 27, 2026)",
    year=2020,
    width=100,
    height=54,
    overview=L(
        novice=(
            "When you click a mouse in a game, the flash on the screen does "
            "not appear at once. The click has to travel: through the mouse, "
            "into the PC, through the game's logic, through the graphics "
            "chip (the GPU) that draws the picture, down the cable and into "
            "the monitor. Each stop takes a few thousandths of a second, "
            "called milliseconds, and the total is known as system latency. "
            "NVIDIA Reflex is software that removes one particular stop. "
            "When the GPU is the slowest part of the PC, the processor (the "
            "CPU) finishes its share of each picture early, and the finished "
            "work stands in a waiting line called the render queue. While "
            "it stands there, the click inside it gets older. Reflex makes "
            "the CPU rest first and start later, so its work is finished at "
            "the very moment the GPU is free, and the line is empty. The map "
            "shows every stop in a row from left to right. The waiting line "
            "is the thin dashed box in front of the GPU. Two honest limits: "
            "Reflex does not make the game show more pictures per second, "
            "and it helps only when the GPU is the slow part. A game has to "
            "be built with Reflex for it to work."
        ),
        plain=(
            "NVIDIA Reflex reduces system latency, the time from a mouse "
            "click to the pixels changing. It targets one cause. When a PC "
            "is GPU-bound, the CPU finishes each frame's work early and the "
            "frame waits in the render queue until the GPU can take it, so "
            "the input it carries is already old when rendering starts. A "
            "game that integrates the Reflex SDK lets it pace the CPU: the "
            "CPU waits first, samples input as late as possible, and "
            "finishes just as the GPU comes free. The queue is empty. The "
            "map lays the stages out left to right in ledger order, with "
            "the render queue as the thin dashed box before the GPU and "
            "the frame pacer above the input buffer. Reflex does not raise "
            "the frame rate, and NVIDIA says it is most effective when the "
            "PC is GPU bottlenecked."
        ),
        standard=(
            "NVIDIA Reflex is a low-latency technology for games: an SDK "
            "the game integrates, working with the graphics driver, that "
            "shortens end-to-end system latency, the time from a mouse "
            "click to the resulting change in the display's pixels. Its "
            "Low Latency mode addresses one mechanism. When the GPU is the "
            "bottleneck, the CPU completes its part of each frame "
            "(simulation, render submission, driver work) sooner than the "
            "GPU can accept it. Finished frames wait in the render queue, "
            "and the CPU, blocked behind a full queue, has already sampled "
            "the input for the frame after. Every click is therefore old "
            "before its frame starts to render. Reflex has the game call a "
            "sleep before it samples input, sized so that the CPU's work "
            "lands just in time for the GPU; NVIDIA describes the result as "
            "effectively eliminating the render queue, and its 2020 launch "
            "post is exact about what that means: the SDK does not disable "
            "the queue, it empties it. The map is the "
            "click's path as one row, left to right, in the order the "
            "ledger sums it. The render queue is the only shape between "
            "the driver and the GPU and is drawn dashed because the trace "
            "never puts a frame in it. The frame pacer sits above the "
            "input buffer and wholly to the left of simulation: its wait "
            "comes before the sample. The limits are part of the picture. "
            "The frame rate does not rise, and when the CPU is the "
            "bottleneck there is no queue to remove; NVIDIA says the mode "
            "is most effective when a PC is GPU bottlenecked. Reflex 2 "
            "with Frame Warp, announced in January 2025, appears below the "
            "GPU and had not been released: NVIDIA's own pages still "
            "listed it as coming soon when re-read on November 27, 2026. "
            "All timings in the twin are illustrative, and the ledger adds "
            "its stages end to end where NVIDIA notes that real stages "
            "overlap."
        ),
        technical=(
            "Reflex Low Latency: per-frame SDK sleep ahead of the input "
            "sample, so CPU work completes just in time for the GPU; the "
            "render queue and CPU back pressure go to zero when GPU-bound. "
            "Frame rate unchanged; no effect when CPU-bound. Map: pipeline "
            "row in ledger order, render queue between driver and GPU "
            "(dashed, never lit), pacer upstream of simulation, latency "
            "markers over the PC stages only, Frame Warp below the GPU "
            "(announced January 2025; still coming soon on NVIDIA's pages, "
            "November 27, 2026). Timings illustrative; real stages overlap."
        ),
        expert=(
            "JIT frame pacing: sleep pre-sample, queue and back pressure "
            "to 0 when GPU-bound; fps unchanged, nil when CPU-bound. Frame "
            "Warp announced, unreleased (November 2026)."
        ),
    ),
    regions=[
        _stage(
            "mouse", "peripheral", "Mouse", 2, 9, "peripheral",
            "The input device. NVIDIA defines peripheral latency as the time "
            "for the device to process a mechanical input and send it to the "
            "PC: the switch closing, the mouse's microcontroller accepting "
            "it, and the wait for the next USB report. The trace uses 1 ms "
            "plus an average 0.5 ms poll wait at 1,000 Hz, both "
            "illustrative. Reflex Low Latency cannot change this stage. A "
            "mouse that supports NVIDIA's Reflex Analyzer reports its click "
            "time so that a compatible monitor can measure the whole chain.",
        ),
        _stage(
            "input-buffer", "input", "Input buffer", 14, 8, "pc",
            "Where a click waits inside the PC: the operating system holds "
            "the mouse report until the game next reads its input. Games "
            "sample once per frame, so an average click waits half a frame "
            "here, 5 ms in the trace, with Reflex on or off. What Reflex "
            "changes is what the CPU does meanwhile: it sleeps first and "
            "samples last, where without Reflex it sampled early and then "
            "waited holding the input.",
        ),
        StageRegion(
            id="frame-pacer", kind="pacer", label="Reflex pacer",
            zone="pc", x=14, y=4, w=8, h=11,
            description=(
                "The Reflex SDK's sleep, called by the game once per frame "
                "before it samples input. It holds the CPU back just long "
                "enough that the frame's CPU work will finish as the GPU "
                "comes free: 5 ms per frame in the trace, the difference "
                "between a 10 ms GPU and a 5 ms CPU. NVIDIA's words are "
                "that Reflex paces the CPU so it does not run ahead and "
                "submits work to the GPU just in time. NVIDIA's Reflex SDK "
                "integration guide places the call at the start of the "
                "main / simulation thread's per-frame loop, before any "
                "mouse or keyboard input is gathered, once per frame, and "
                "says the delay that would have been a stall in Present is "
                "moved to this call. The guide also says the driver adapts "
                "the sleep dynamically, so a real sleep is a prediction "
                "and will not land exactly as the trace's does. It is drawn above "
                "the input buffer and to the left of simulation because its "
                "wait happens before the click is read, so the wait is "
                "never added to the click's age. This placement needs the "
                "game's cooperation, which is why Reflex is an SDK and why "
                "the driver alone cannot do the same."
            ),
        ),
        _stage(
            "sim", "simulation", "Simulation", 25, 9, "pc",
            "The game's logic for one frame: read the input, register the "
            "shot, advance physics and animation, place the camera. 2 ms in "
            "the trace (illustrative). From here on the frame carries the "
            "click. NVIDIA groups this with render submission as game "
            "latency. Reflex does not shorten the work; it decides when the "
            "work starts.",
        ),
        _stage(
            "submit", "submission", "Render submission", 37, 9, "pc",
            "The render thread turning the simulated world into draw calls "
            "through Direct3D or Vulkan. 2 ms in the trace (illustrative). "
            "Still CPU work, and the same with Reflex on or off.",
        ),
        _stage(
            "driver", "driver", "Driver", 49, 7, "pc",
            "The graphics driver translating draw calls into command "
            "buffers for the GPU: 1 ms in the trace (illustrative). The "
            "driver also has its own setting, Low Latency Mode in the "
            "NVIDIA Control Panel, for games without Reflex. NVIDIA says "
            "its Ultra setting can reduce the render queue but cannot "
            "remove the CPU back pressure, and that Reflex takes priority "
            "when a game supports it and both are on. The SDK integration "
            "guide calls the Ultra setting Present-block based: it "
            "minimizes the queueing of command buffers but still exerts "
            "backpressure on the application's threads.",
        ),
        _stage(
            "render-queue", "queue", "Render queue", 58, 5, "pc",
            "The buffer of finished frames between the CPU side and the "
            "GPU. When the GPU is the slower side and nothing paces the "
            "CPU, frames pile up here, and NVIDIA defines render latency as "
            "running from the moment a frame enters this queue until the "
            "GPU finishes it. In the twin's counterfactual the click's "
            "frame waits 10 ms here, after 5 ms blocked trying to get in. "
            "With Reflex on the trace never lights this block: the frame "
            "arrives as the GPU comes free and time in the queue is 0. It "
            "is drawn dashed for that reason. The block stays on the map "
            "because the queue still exists: NVIDIA's launch post says the "
            "Reflex SDK does not disable the render queue, it just empties "
            "it. In NVIDIA's own illustration the CPU is allowed to run "
            "two frames ahead; one queued frame is the twin's choice.",
        ),
        _stage(
            "gpu", "gpu", "GPU render", 65, 13, "pc",
            "The GPU executing the frame: 10 ms in the trace "
            "(illustrative), which makes this PC GPU-bound at 100 frames "
            "per second. It is the widest block on the row because it is "
            "the largest line in the ledger, and Reflex does not shorten "
            "it. NVIDIA states that Reflex supports GPUs back to the "
            "GeForce GTX 900 Series (driver 456.38 or newer, per the SDK's "
            "documentation). The trace holds the frame rate at exactly "
            "100 in both runs; NVIDIA's integration checklist asks only "
            "that Reflex not cost more than 4% of the frame rate, so a "
            "small real cost is allowed for and not modelled.",
        ),
        StageRegion(
            id="latency-markers", kind="markers", label="Reflex latency markers",
            zone="pc", x=25, y=8, w=53, h=5,
            description=(
                "Instrumentation the SDK adds to a game, from which NVIDIA "
                "says a game can show latency broken down into input, "
                "simulation, render submission, graphics driver, render "
                "queue and GPU render. Per the SDK integration guide the "
                "game sets start and end markers for simulation, render "
                "submission and the Present call, and the driver supplies "
                "the timestamps for its own work, the operating system's "
                "render queue and GPU rendering; the separate input-sample "
                "marker is deprecated. The strip covers the PC stages and "
                "stops at both ends, because software in the game sees "
                "neither the mouse switch nor the monitor's pixels. "
                "Measuring those takes hardware, which is what NVIDIA's "
                "Reflex Analyzer in compatible monitors is for. One caution "
                "from the same guide applies to this twin: real stages "
                "overlap, so NVIDIA says the sum of the marked regions is "
                "not an accurate total. The trace's ledger adds its stages "
                "end to end with no overlap, which is a simplification."
            ),
        ),
        StageRegion(
            id="frame-warp", kind="warp", label="Frame Warp",
            zone="pc", x=65, y=39, w=13, h=9,
            description=(
                "Reflex 2's Frame Warp, as NVIDIA announced it in January "
                "2025: after the GPU has rendered a frame, the frame is "
                "shifted to the camera position computed from the latest "
                "mouse input, as late as possible before it is sent to the "
                "display, and the holes the shift leaves are filled from "
                "prior frames' colour and depth. NVIDIA claims up to 75% "
                "lower latency and says it helps in both CPU- and "
                "GPU-bottlenecked cases; its announcement describes the "
                "gain as reduced latency for actions that shift the in-game "
                "camera. It was announced for THE FINALS "
                "and VALORANT on GeForce RTX 50 Series first. A July 2026 "
                "report found no game shipping it, and when NVIDIA's pages "
                "were re-read on November 27, 2026 the Reflex page still "
                "said coming soon and the developer page still offered a "
                "sign-up to be notified, so it is drawn dashed and "
                "off the click's row."
            ),
        ),
        _stage(
            "scanout", "scanout", "Scanout", 81, 6, "pc",
            "The GPU's display output sending the finished frame to the "
            "monitor, top line first. The trace assumes a 240 Hz "
            "variable-refresh monitor, so the scan starts when the frame is "
            "ready, and reaching mid-screen takes about 2 ms (illustrative). "
            "With a fixed refresh rate and V-Sync, a frame can also wait "
            "here for the next refresh; that wait is the NvidiaGSync twin's "
            "subject, not this one's. The GPU does this work, so the block "
            "is drawn inside the PC, but NVIDIA counts scanout under "
            "display latency because it depends on the refresh rate. "
            "NVIDIA's own pipeline also has a composition stage before "
            "scanout, minimized in exclusive fullscreen; the trace leaves "
            "it out.",
        ),
        _stage(
            "panel", "display", "Display", 90, 8, "display",
            "The monitor: its processing and the pixels' response, 1.5 ms "
            "in the trace (illustrative). NVIDIA defines display latency as "
            "the time for the display to present the image after the GPU "
            "finishes rendering. An OLED panel such as the one in the "
            "DellAlienwareOLED39 twin changes its pixels much faster than "
            "an LCD, which shortens this stage and no other.",
        ),
    ],
    stats=[
        Stat(label="What it is", value="An SDK each game integrates, plus the driver"),
        Stat(label="Supported GPUs (NVIDIA)", value="GeForce GTX 900 Series and newer, driver 456.38+"),
        Stat(label="NVIDIA's claim, Low Latency", value="Average 50% lower PC latency in top competitive games; up to 33% in the 2020 launch post"),
        Stat(label="When it helps (NVIDIA)", value="Most effective when the PC is GPU bottlenecked"),
        Stat(label="Frame rate", value="Not raised"),
        Stat(label="Games with Reflex (NVIDIA, January 2025)", value="Over 100"),
        Stat(label="Reflex 2 Frame Warp", value="Announced January 2025; not released (still coming soon on NVIDIA's pages, November 27, 2026)"),
        Stat(label="NVIDIA's claim, Frame Warp", value="Up to 75% lower latency"),
        Stat(label="Click to photons in the trace", value="25 ms with Reflex, 40 ms without (illustrative)"),
        Stat(label="Every stage time in the trace", value="Illustrative"),
    ],
    sources=[
        SourceLink(
            label="NVIDIA — Introducing NVIDIA Reflex (September 2020: latency definitions, render queue and back pressure, Low Latency Boost, driver Ultra Low Latency, GTX 900 support)",
            url="https://www.nvidia.com/en-us/geforce/news/reflex-low-latency-platform/",
        ),
        SourceLink(
            label="NVIDIA Developer — Optimizing System Latency with the Reflex SDK (latency markers and their stages; up to 33%)",
            url="https://developer.nvidia.com/blog/optimizing-system-latency-for-esports-with-nvidia-reflex-sdk",
        ),
        SourceLink(
            label="NVIDIA — Reflex 2 with Frame Warp (January 2025: how Frame Warp works, THE FINALS and VALORANT figures, RTX 50 first, GPU-bound statement)",
            url="https://www.nvidia.com/en-us/geforce/news/reflex-2-even-lower-latency-gameplay-with-frame-warp",
        ),
        SourceLink(
            label="NVIDIA — Reflex technology page (Frame Warp listed as coming soon, re-read November 27, 2026; Reflex Analyzer)",
            url="https://www.nvidia.com/en-us/geforce/technologies/reflex/",
        ),
        SourceLink(
            label="NVIDIA — Reflex SDK Integration Guide, document v1.6 (where the sleep is called; Ultra Low Latency as Present-block based; marker list; overlap caution; QA checklist)",
            url="https://github.com/NVIDIA-RTX/REFLEX/blob/main/NVIDIA%20Reflex%20SDK%20Integration%20Guide.pdf",
        ),
        SourceLink(
            label="NVIDIA — Streamline Reflex programming guide, version 2.14.16 (GeForce 900 Series and newer, driver 456.38+; supported-configurations table)",
            url="https://github.com/NVIDIA-RTX/Streamline/blob/main/docs/ProgrammingGuideReflex.md",
        ),
        SourceLink(
            label="NVIDIA — Streamline DLSS Frame Generation programming guide (Reflex integration is required)",
            url="https://github.com/NVIDIA-RTX/Streamline/blob/main/docs/ProgrammingGuideDLSS_G.md",
        ),
        SourceLink(
            label="NVIDIA Developer — Reflex page (Frame Warp: sign up to be notified, re-read November 27, 2026)",
            url="https://developer.nvidia.com/performance-rendering-tools/reflex",
        ),
        SourceLink(
            label="Hardware Busters — Reflex 2 is 18 months old and still hasn't shipped (July 28, 2026)",
            url="https://hwbusters.com/news/nvidia-reflex-2-is-18-months-old-and-still-hasnt-shipped/",
        ),
    ],
)


CLICK_INTRO_TITLE = L(
    novice="One click, followed all the way to the screen",
    plain="One click to photons, counted in milliseconds",
    standard="The render queue is deleted",
    technical="Reflex click-to-photon ledger, with the queue-on counterfactual",
    expert="Click-to-photon ledger, Reflex on vs off",
)

CLICK_INTRO = L(
    novice=(
        "Follow one mouse click from the finger to the flash on the screen. "
        "At each stop the twin adds the time it took, in thousandths of a "
        "second, to a running total: the click's age. Beside it runs a "
        "second total for the very same click with NVIDIA Reflex switched "
        "off. For a while the two totals are equal. Then the click's "
        "picture reaches the graphics chip. With Reflex on it goes straight "
        "in. With Reflex off it stands in a waiting line for 15 thousandths "
        "of a second, getting older. Watch three things as you play: the "
        "time spent in the waiting line, which stays at zero; the two "
        "totals, which end at 25 and 40; and the pictures per second, which "
        "is 100 both times, because Reflex makes pictures fresher, not "
        "more frequent."
    ),
    plain=(
        "Follow one click through the mouse, the input buffer, simulation, "
        "render submission, the driver, the GPU, scanout and the display. "
        "Each stage adds its milliseconds to a ledger, next to a second "
        "ledger for the same click with Reflex off. They match until the "
        "hand-off to the GPU, where Reflex adds 0 ms and the queue adds "
        "15 ms. The totals are 25 ms and 40 ms; the frame rate is 100 per "
        "second in both. Figures are illustrative."
    ),
    standard=(
        "Follow one mouse click to photons in a GPU-bound game, as a "
        "millisecond ledger that sums exactly to end-to-end latency. A "
        "second ledger runs beside it: the same frame loop with Reflex off, "
        "computed by the same model. The two agree line for line through "
        "the mouse, the wait to be sampled, simulation, render submission "
        "and the driver. They separate at the hand-off to the GPU. With "
        "Reflex the frame arrives as the GPU comes free and waits 0 ms in "
        "the render queue; without it the frame is blocked for 5 ms and "
        "queued for 10. The GPU's 10 ms is the same in both, and so is the "
        "frame rate. The table underneath runs the model with only the "
        "driver's setting and with the CPU as the bottleneck, where Reflex "
        "saves nothing. Every stage time is illustrative; the mechanism "
        "and the claims quoted are NVIDIA's."
    ),
    technical=(
        "Click-to-photon trace, GPU-bound (CPU 5 ms, GPU 10 ms): "
        "peripheral, sample wait, simulation, submission, driver, queue, "
        "GPU, scanout, display. Reflex ledger 25.0 ms, counterfactual "
        "40.0 ms (5 back pressure + 10 queue). Frame rate equal. Mode "
        "table from the same frame-loop model. Timings illustrative."
    ),
    expert=(
        "GPU-bound click ledger: 25.0 ms Reflex, 40.0 ms off; queue 0 vs "
        "15. fps equal. CPU-bound: nil."
    ),
)

# Regions built by helpers take their photographs here.
_REGION_PHOTOS = {"gpu": PHOTO_RTX5090_PALIT_CARD}
for _region in ANATOMY.regions:
    if _region.id in _REGION_PHOTOS:
        _region.photo = _REGION_PHOTOS[_region.id]
