"""Settings catalog for the NVIDIA Reflex twin — backend data, not frontend
code. Categories map onto the click-to-photon map via ``region_ids`` so the
UI can light up where an option acts. Reflex is software, so nothing here is
a part you order: the options are settings, the situations that decide
whether they help, and the tools that measure the result. Copy is written
for a technically skilled reader new to the subject; latency vocabulary
(system latency, render queue, back pressure, GPU-bound, polling rate,
variable refresh) is spelled out on first use. Claims are NVIDIA's where
cited; every millisecond is the twin's illustrative model."""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="reflex-mode",
        name="Reflex Low Latency mode",
        blurb=(
            "The in-game setting, present only in games that integrate the "
            "Reflex SDK. It changes when the CPU starts each frame, not how "
            "long anything takes."
        ),
        limits="Needs game support; most effective when the PC is GPU bottlenecked (NVIDIA); does not raise the frame rate",
        region_ids=["frame-pacer", "render-queue"],
        options=[
            CatalogOption(
                id="reflex-off",
                name="Off",
                summary="The CPU starts every frame as soon as it can.",
                details=L(
                    standard=(
                        "With the GPU as the slower side, the CPU runs ahead and "
                        "finished frames wait in the render queue. In the twin's "
                        "model the click's frame is blocked for 6 ms and queued "
                        "for 10 ms, and click to photons is 40 ms. This is the "
                        "counterfactual run in the trace."
                    ),
                    novice=(
                        "A game's picture is made in two steps. The main processor (CPU) "
                        "works out what has happened, and the graphics processor (GPU) "
                        "draws it. When the GPU is the slower of the two, the CPU gets "
                        "ahead. Frames it has finished have to wait in a line, called the "
                        "render queue, until the GPU is free. Your click is inside one of "
                        "those waiting frames. In the twin's model the click's frame is "
                        "held up for 6 milliseconds trying to get into the line and then "
                        "waits 10 milliseconds in it, and the time from click to light on "
                        "the screen is 40 milliseconds. This is the 'what if Reflex were "
                        "off' column in the trace."
                    ),
                    expert=(
                        "GPU-bound and unpaced, the CPU runs ahead and frames wait in the "
                        "render queue: 6 ms blocked, 10 ms queued, 40 ms click to photons "
                        "in the model. The trace's counterfactual run."
                    ),
                ),
            ),
            CatalogOption(
                id="reflex-on",
                name="On",
                summary="The CPU sleeps before sampling input, and finishes just in time.",
                details=L(
                    standard=(
                        "NVIDIA: Reflex paces the CPU so it does not run ahead, "
                        "submitting work to the GPU just in time and effectively "
                        "eliminating the render queue; starting the CPU work "
                        "later also lets input be sampled closer to submission. "
                        "In the twin's model the queue wait is 0 ms and click to "
                        "photons is 23.5 ms, at the same 100 frames per second. "
                        "NVIDIA's own figure is an average 50% lower PC latency "
                        "in top competitive games. NVIDIA's SDK guide puts the "
                        "sleep at the start of the frame loop, before input is "
                        "gathered, and its checklist allows Reflex to cost up "
                        "to 4% of the frame rate; the model costs none."
                    ),
                    novice=(
                        "With Reflex on, the main processor (CPU) is made to wait a "
                        "moment before it starts each frame, so that it finishes just as "
                        "the graphics processor (GPU) is ready for more. NVIDIA says this "
                        "stops the CPU running ahead and effectively removes the line of "
                        "waiting frames, the render queue. Because the CPU starts later, "
                        "it also reads the mouse later, closer to the moment the frame is "
                        "handed over, so your click is fresher. In the twin's model the "
                        "queue wait is 0 milliseconds and click to light is 23.5 "
                        "milliseconds, at the same 100 frames a second. NVIDIA's own "
                        "figure is 50% lower PC latency on average in top competitive "
                        "games. NVIDIA's guide for game developers puts the wait at the "
                        "very start of each frame, before the game reads any input. Its "
                        "checklist lets Reflex cost up to 4% of the frame rate. The "
                        "twin's model costs none."
                    ),
                    expert=(
                        "NVIDIA: paces the CPU to submit just in time, effectively "
                        "eliminating the render queue, and samples input closer to "
                        "submission. Model: queue 0 ms, 23.5 ms click to photons at the "
                        "same 100 fps. NVIDIA's figure: average 50% lower PC latency. The "
                        "SDK sleeps at frame start before input; its checklist allows up "
                        "to 4% frame-rate cost, the model none."
                    ),
                ),
            ),
            CatalogOption(
                id="reflex-boost",
                name="On + Boost",
                summary="Also keeps GPU clocks high when the CPU is the bottleneck.",
                details=L(
                    standard=(
                        "NVIDIA: Low Latency Boost overrides the GPU's power "
                        "saving so its clocks stay high when the game is heavily "
                        "CPU-bound, which can slightly reduce latency and can "
                        "significantly increase power consumption. The twin does "
                        "not model Boost; its CPU-bound rows show plain Reflex "
                        "saving nothing."
                    ),
                    novice=(
                        "Boost is an extra setting on top of Reflex. Normally a graphics "
                        "processor (GPU) slows its internal clocks to save power when it "
                        "has little to do. NVIDIA says Boost overrides that power saving "
                        "and keeps the clocks high when the game is held back mainly by "
                        "the main processor (CPU). NVIDIA says this can slightly reduce "
                        "the delay and can significantly increase how much power is used. "
                        "The twin does not model Boost. Its rows for a CPU-limited game "
                        "show plain Reflex saving nothing."
                    ),
                    expert=(
                        "NVIDIA: overrides GPU power saving to hold clocks high when "
                        "heavily CPU-bound; slight latency gain, possibly significant "
                        "power cost. Not modelled; the CPU-bound rows show plain Reflex "
                        "saving nothing."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="driver-mode",
        name="Driver Low Latency Mode",
        blurb=(
            "A setting in the NVIDIA Control Panel that works without game "
            "support. It acts from the driver, downstream of the point where "
            "the game samples input."
        ),
        limits="Cannot move the input sample; Reflex takes priority when a game supports it and both are on (NVIDIA)",
        region_ids=["driver", "render-queue"],
        options=[
            CatalogOption(
                id="driver-llm-off",
                name="Off",
                summary="The driver lets the game queue frames.",
                details=(
                    "The default behaviour the counterfactual run models, "
                    "with one frame waiting in the render queue. Real queue "
                    "depths vary by game and driver; one is the twin's "
                    "choice. The example in NVIDIA's launch post lets the "
                    "CPU run two frames ahead."
                ),
            ),
            CatalogOption(
                id="driver-llm-ultra",
                name="Ultra",
                summary="The driver hands frames over just in time; the game still samples early.",
                details=L(
                    standard=(
                        "NVIDIA: Ultra Low Latency gives partial improvements "
                        "for games without Reflex; it can reduce the render "
                        "queue but cannot remove the increased CPU back "
                        "pressure, so the SDK's results are generally much "
                        "better. NVIDIA's SDK guide describes the mechanism: "
                        "the Ultra setting is Present-block based, minimizes "
                        "the queueing of command buffers, and still exerts "
                        "backpressure on the application's threads. The twin "
                        "models it as a queue of depth 0: the "
                        "10 ms queue wait goes, the 6 ms blocked in the driver "
                        "stays, and click to photons is 30 ms."
                    ),
                    novice=(
                        "The driver is NVIDIA's software that sits between a game and the "
                        "graphics card. Its Ultra Low Latency setting is for games that "
                        "do not have Reflex built in. NVIDIA says it gives part of the "
                        "benefit. It can shorten the line of waiting frames, but it "
                        "cannot stop the game's main processor work from being held up "
                        "behind the graphics card, which NVIDIA calls back pressure. So "
                        "Reflex, built into the game, generally does much better. "
                        "NVIDIA's guide for developers explains that the Ultra setting "
                        "works by blocking the game at the moment it hands over a frame. "
                        "The twin models it as a line with no frames waiting. The "
                        "10-millisecond wait in the line goes, the 6 milliseconds spent "
                        "blocked in the driver stays, and click to light is 30 "
                        "milliseconds."
                    ),
                    expert=(
                        "NVIDIA: partial gains for non-Reflex games; reduces the render "
                        "queue but not CPU back pressure. The SDK guide: Present-block "
                        "based, minimizes command-buffer queueing, still exerts "
                        "backpressure. Modelled as queue depth 0: the 10 ms queue wait "
                        "goes, 6 ms blocked stays, 30 ms click to photons."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="bottleneck",
        name="Which side is the bottleneck",
        blurb=(
            "Not a setting but the condition that decides everything. A game "
            "is GPU-bound when the GPU needs longer per frame than the CPU, "
            "and CPU-bound when it is the other way round."
        ),
        limits="Changes scene by scene with resolution, settings and the game itself",
        region_ids=["sim", "submit", "driver", "gpu"],
        options=[
            CatalogOption(
                id="gpu-bound",
                name="GPU-bound",
                summary="The CPU finishes early; a queue can form.",
                details=L(
                    standard=(
                        "The trace: a CPU side that spans 4 ms against 10 ms of GPU work. "
                        "High resolutions and heavy graphics settings push a "
                        "game this way. This is where Reflex Low Latency has "
                        "something to remove: 16.5 ms in the model."
                    ),
                    novice=(
                        "'GPU-bound' means the graphics processor is the slower of the "
                        "PC's two processors, so it sets the pace. In the trace, the main "
                        "processor needs 4 milliseconds for each frame and the graphics "
                        "processor needs 10. A high screen resolution and heavy picture "
                        "settings push a game this way. The main processor finishes "
                        "early, so finished frames can pile up waiting. This is the case "
                        "where Reflex has something to take away: 16.5 milliseconds in the "
                        "model."
                    ),
                    expert=(
                        "The trace: 4 ms CPU span against 10 ms GPU, as high resolution and "
                        "heavy settings produce. Here Reflex Low Latency has something to "
                        "remove: 16.5 ms in the model."
                    ),
                ),
            ),
            CatalogOption(
                id="cpu-bound",
                name="CPU-bound",
                summary="The GPU waits for the CPU; no queue forms.",
                details=L(
                    standard=(
                        "The contrast rows: 8 ms of CPU work against 4 ms of GPU "
                        "work. Every frame is taken by the GPU the moment it is "
                        "ready, so the queue line is 0 ms with Reflex off, and "
                        "turning it on changes nothing in the model. NVIDIA says "
                        "Low Latency mode is most effective when the PC is GPU "
                        "bottlenecked."
                    ),
                    novice=(
                        "'CPU-bound' means the main processor is the slower of the PC's "
                        "two processors. In the comparison rows it needs 8 milliseconds "
                        "for each frame and the graphics processor needs only 4. The "
                        "graphics processor is always waiting, so it takes every frame "
                        "the moment the frame is ready. No line of waiting frames ever "
                        "forms. The queue line reads 0 milliseconds with Reflex off, and "
                        "switching Reflex on changes nothing in the model. NVIDIA says "
                        "its Low Latency mode works best when the graphics processor is "
                        "what holds the PC back."
                    ),
                    expert=(
                        "Contrast rows: 8 ms CPU against 4 ms GPU. Frames are taken as "
                        "soon as they are ready, so the queue is 0 ms with Reflex off and "
                        "on changes nothing in the model. NVIDIA: most effective when GPU "
                        "bottlenecked."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="frame-rate-cap",
        name="Frame-rate cap",
        blurb=(
            "A cap holds the game below what the GPU could do. It is the "
            "older way to keep the render queue empty, paid for in frames. "
            "NVIDIA makes the comparison itself."
        ),
        limits="Lowers the frame rate by design; not modelled in the trace",
        region_ids=["frame-pacer", "gpu"],
        options=[
            CatalogOption(
                id="uncapped",
                name="Uncapped",
                summary="The game runs as fast as its slower side allows.",
                details=(
                    "The trace's setting. GPU-bound and unpaced, this is "
                    "where the queue forms."
                ),
            ),
            CatalogOption(
                id="capped-below-gpu",
                name="Capped below the GPU's limit",
                summary="The GPU always has spare time, so nothing queues.",
                details=L(
                    standard=(
                        "If frames are released more slowly than the GPU can "
                        "draw them, the GPU is idle when each one arrives. In "
                        "the twin's terms the cap makes the CPU side the pacing "
                        "side, which is the CPU-bound row. NVIDIA's launch "
                        "post draws the same comparison: Reflex is like a good "
                        "in-game framerate limiter that stalls the game in the "
                        "right spots, except that the frame rate is not locked, "
                        "a dynamic framerate limiter in NVIDIA's words. Its SDK "
                        "guide says the lowest latency used to need a fixed "
                        "framerate cap. The price of a cap is a lower frame "
                        "rate; Reflex keeps the rate the GPU can manage. No "
                        "figure here is NVIDIA's."
                    ),
                    novice=(
                        "A frame-rate cap is a setting that stops a game from producing "
                        "more than a chosen number of frames a second. If the cap is set "
                        "below what the graphics processor can draw, the graphics "
                        "processor is always free when a new frame arrives, so nothing "
                        "waits in line. In the twin's terms, the cap makes the main "
                        "processor's side the one that sets the pace, which is the "
                        "CPU-bound row. NVIDIA's launch post makes the same comparison. "
                        "It says Reflex is like a good limiter inside the game that "
                        "pauses the game at the right moments, except that the frame rate "
                        "is not fixed: a dynamic framerate limiter, in NVIDIA's words. "
                        "Its guide for developers says the lowest delay used to need a "
                        "fixed cap. The price of a cap is a lower frame rate, while "
                        "Reflex keeps the rate the graphics processor can manage. None of "
                        "the figures here is NVIDIA's."
                    ),
                    expert=(
                        "A cap below the GPU's rate leaves the GPU idle at each arrival, "
                        "making the CPU side the pacer: the CPU-bound row. NVIDIA calls "
                        "Reflex a dynamic framerate limiter that stalls the game in the "
                        "right spots without locking the rate; lowest latency used to "
                        "need a fixed cap. A cap costs frame rate. No figure here is "
                        "NVIDIA's."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="peripheral",
        name="Mouse",
        blurb=(
            "Peripheral latency is the first stage on the timeline: the switch, "
            "the mouse's microcontroller and the wait for the next USB "
            "report."
        ),
        limits="Outside what Reflex Low Latency can change",
        region_ids=["mouse", "input-buffer"],
        options=[
            CatalogOption(
                id="mouse-1000hz",
                name="1,000 Hz polling",
                summary="A report every 1 ms; an average 0.5 ms wait.",
                details=(
                    "The trace's mouse: 1 ms to register the press plus an "
                    "average half-interval wait for the poll. Both figures "
                    "are illustrative."
                ),
            ),
            CatalogOption(
                id="mouse-8000hz",
                name="8,000 Hz polling",
                summary="A report every 0.125 ms.",
                details=(
                    "Arithmetic only: the average poll wait would fall from "
                    "0.5 ms to about 0.06 ms, a saving of under half a "
                    "millisecond on a 23.5 ms click. Not modelled in the "
                    "trace."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="display",
        name="Display",
        blurb=(
            "The last two stages on the timeline: scanning the frame out and "
            "the panel showing it."
        ),
        limits="Outside what Reflex Low Latency can change",
        region_ids=["scanout", "panel"],
        options=[
            CatalogOption(
                id="vrr-240",
                name="240 Hz variable refresh",
                summary="The scan starts when the frame is ready.",
                details=L(
                    standard=(
                        "The trace's monitor. Variable refresh rate, NVIDIA's "
                        "G-SYNC being one form, lets the display begin a "
                        "refresh when a frame arrives; reaching mid-screen takes "
                        "about 2 ms and the panel 1.5 ms, both illustrative. "
                        "The NvidiaGSync twin covers the mechanism; an OLED "
                        "panel such as the DellAlienwareOLED39 twin's shortens "
                        "the panel line."
                    ),
                    novice=(
                        "This is the monitor in the trace. An ordinary monitor redraws "
                        "its picture on a fixed beat. One with variable refresh rate "
                        "starts a redraw whenever a new frame arrives; NVIDIA's G-SYNC is "
                        "one form of this. The monitor draws from the top line down, so "
                        "reaching the middle of the screen takes about 2 milliseconds, "
                        "and the panel itself takes 1.5 milliseconds to change its "
                        "pixels. Both figures are illustrative. This repo's NvidiaGSync "
                        "twin explains how variable refresh works. A monitor with an OLED "
                        "panel, like the one in the DellAlienwareOLED39 twin, changes its "
                        "pixels faster and so shortens the panel line."
                    ),
                    expert=(
                        "The trace's monitor. VRR (G-SYNC being one form) starts the scan "
                        "when the frame arrives; about 2 ms to mid-screen and 1.5 ms of "
                        "panel, both illustrative. See the NvidiaGSync twin; an OLED such "
                        "as the DellAlienwareOLED39's shortens the panel line."
                    ),
                ),
            ),
            CatalogOption(
                id="fixed-vsync",
                name="Fixed refresh with V-Sync",
                summary="A finished frame may wait for the next refresh.",
                details=L(
                    standard=(
                        "With a fixed refresh rate and V-Sync on, a frame that "
                        "misses a refresh waits for the next one, which adds a "
                        "wait at scanout that the trace does not have. Not "
                        "modelled here."
                    ),
                    novice=(
                        "A monitor with a fixed refresh rate redraws on a steady beat. "
                        "V-Sync is a setting that makes the PC send a new frame only on "
                        "that beat, so the picture never shows parts of two frames at "
                        "once. The cost is that a frame which just misses a beat has to "
                        "wait for the next one. That adds a wait at the last step, when "
                        "the frame is sent to the screen, which the trace does not have. "
                        "It is not modelled here."
                    ),
                    expert=(
                        "A frame that misses a refresh waits for the next, adding a "
                        "scanout wait the trace does not have. Not modelled."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="frame-warp",
        name="Reflex 2 Frame Warp",
        blurb=(
            "A late shift of the finished frame to the newest camera "
            "position. Announced by NVIDIA in January 2025."
        ),
        limits="Not released: still coming soon on NVIDIA's pages on November 27, 2026; announced for GeForce RTX 50 Series first",
        region_ids=["frame-warp", "gpu", "scanout"],
        options=[
            CatalogOption(
                id="frame-warp-announced",
                name="Frame Warp (announced)",
                summary="Re-reads the mouse after rendering and warps the frame before display.",
                details=L(
                    standard=(
                        "NVIDIA's description: the CPU computes the next "
                        "camera position from the latest input while the GPU "
                        "renders, the frame is warped to it as late as "
                        "possible, and the holes are filled by predictive "
                        "rendering from prior frames' colour and depth. "
                        "NVIDIA's claims: up to 75% lower latency; THE FINALS "
                        "at 4K on an RTX 5070 at 56 ms without Reflex, 27 ms "
                        "with it and 14 ms with Frame Warp; under 3 ms in "
                        "VALORANT on an RTX 5090. It was announced for those "
                        "two games, with other RTX GPUs to follow at an "
                        "unstated date. A July 2026 report found no public "
                        "release, no driver toggle and no shipping game. When "
                        "NVIDIA's pages were re-read on November 27, 2026 the "
                        "Reflex page still said coming soon and the developer "
                        "page still offered a sign-up to be notified when "
                        "Frame Warp is available for general integration. The "
                        "twin's 6 ms aim "
                        "age is its own arithmetic on a stand-in warp cost."
                    ),
                    novice=(
                        "Frame Warp is a feature NVIDIA has announced but not released. "
                        "Here is NVIDIA's description. While the graphics processor is "
                        "drawing a frame, the main processor reads the mouse again and "
                        "works out where the camera should now be pointing. Just before "
                        "the frame goes to the screen, the finished picture is shifted to "
                        "match. The shift leaves gaps at the edges, and those are filled "
                        "in using colour and depth information from earlier frames. "
                        "NVIDIA claims up to 75% lower delay. Its examples are THE FINALS "
                        "at 4K on an RTX 5070, at 56 milliseconds without Reflex, 27 with "
                        "it and 14 with Frame Warp, and under 3 milliseconds in VALORANT "
                        "on an RTX 5090. It was announced for those two games, with other "
                        "RTX cards to follow at a date NVIDIA did not give. A report in "
                        "July 2026 found no public release, no setting in the driver and "
                        "no game shipping it. When NVIDIA's pages were read again on "
                        "November 27, 2026, the Reflex page still said coming soon, and "
                        "the developer page still offered a sign-up to be told when Frame "
                        "Warp is available for general integration. The 6 milliseconds "
                        "the twin shows for the age of your aim is its own arithmetic, "
                        "using a stand-in figure for what the shift costs."
                    ),
                    expert=(
                        "NVIDIA: camera pose recomputed from the latest input during "
                        "rendering, late warp, holes inpainted from prior colour and "
                        "depth. Claims: up to 75% lower latency; THE FINALS 4K on RTX "
                        "5070 at 56, 27 and 14 ms; under 3 ms in VALORANT on RTX 5090. "
                        "Unreleased: no public build per a July 2026 report, and still "
                        "coming soon on NVIDIA's pages on November 27, 2026. The twin's 6 "
                        "ms aim age is its own arithmetic on a stand-in warp cost."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="measurement",
        name="Measuring latency",
        blurb=(
            "A latency you cannot see is hard to tune. Two tools cover "
            "different lengths of the chain."
        ),
        limits="Software sees only the PC stages; the whole chain needs hardware",
        region_ids=["latency-markers", "mouse", "panel"],
        options=[
            CatalogOption(
                id="latency-markers",
                name="SDK latency markers",
                summary="Per-stage PC latency reported by the game.",
                details=L(
                    standard=(
                        "NVIDIA: the SDK provides latency metrics broken down "
                        "by pipeline stage, input, simulation, render "
                        "submission, graphics driver, render queue and GPU "
                        "render. They cover neither the mouse nor the display. "
                        "The SDK guide warns that the marked regions overlap, "
                        "so their sum is not an accurate total. The twin's "
                        "trace follows that: stages overlap and latency is read "
                        "as an interval, 23.5 ms against a 25 ms stage sum; the "
                        "overlap amounts are the twin's, not NVIDIA's. The "
                        "SDK's PC Latency Stats work on any vendor's GPU; the "
                        "low-latency mode is NVIDIA-only."
                    ),
                    novice=(
                        "A game that includes NVIDIA's Reflex software kit (the SDK) can "
                        "report how long each step inside the PC took. NVIDIA lists the "
                        "steps: input, simulation, render submission, graphics driver, "
                        "render queue and GPU render. These figures cover neither the "
                        "mouse nor the monitor, because software in the game cannot see "
                        "those. The guide warns that the measured steps overlap in time, "
                        "so adding them up does not give an accurate total. The twin's "
                        "trace does the same: its steps overlap, and the click's delay "
                        "is read from a clock (23.5 milliseconds) and not added up (25). "
                        "How much the steps overlap is the twin's own figure. The latency "
                        "statistics work on a graphics card from any maker. The "
                        "low-latency mode itself works only on NVIDIA cards."
                    ),
                    expert=(
                        "Per-stage PC latency from the SDK: input, simulation, render "
                        "submission, driver, render queue, GPU render; neither mouse nor "
                        "display. Marked regions overlap, so their sum is not an accurate "
                        "total; the trace models overlap (23.5 ms vs 25 ms summed). PC Latency Stats are "
                        "vendor-neutral; the low-latency mode is NVIDIA-only."
                    ),
                ),
            ),
            CatalogOption(
                id="reflex-analyzer",
                name="Reflex Analyzer",
                summary="A monitor that times the click against the pixels.",
                details=L(
                    standard=(
                        "NVIDIA: built into compatible G-SYNC displays, it "
                        "detects clicks from Reflex-compatible mice and "
                        "measures the time for the resulting pixels to change "
                        "on screen. This is the end-to-end interval the trace "
                        "reads off its clock, not a sum of stage times."
                    ),
                    novice=(
                        "Reflex Analyzer is a measuring tool built into some monitors. "
                        "NVIDIA says it is found in compatible G-SYNC displays. It "
                        "notices a click from a mouse that supports Reflex and measures "
                        "how long it takes for the pixels on screen to change as a "
                        "result. That is the whole journey from click to light, the same "
                        "end-to-end figure that the trace reads from its clock."
                    ),
                    expert=(
                        "NVIDIA: built into compatible G-SYNC displays, timing clicks "
                        "from Reflex-compatible mice against the resulting pixel change. "
                        "The end-to-end interval the trace reports."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="gpu-support",
        name="GPU support",
        blurb="Which graphics cards the two generations of Reflex are stated to run on.",
        limits="Reflex 2's wider support is promised without a date",
        region_ids=["gpu"],
        options=[
            CatalogOption(
                id="gtx-900-up",
                name="Reflex Low Latency: GeForce GTX 900 Series and newer",
                summary="NVIDIA's stated support for the original SDK.",
                details=(
                    "NVIDIA's 2020 launch post says the SDK supports GPUs "
                    "back to 2014's GeForce GTX 900 Series. The SDK's "
                    "current documentation (Streamline 2.14.16, October "
                    "2026) says the same and adds a minimum driver, 456.38."
                ),
            ),
            CatalogOption(
                id="rtx-50-first",
                name="Reflex 2: GeForce RTX 50 Series first",
                summary="Announced; other RTX GPUs in a future update.",
                details=(
                    "From NVIDIA's January 2025 announcement. Neither had "
                    "happened publicly in the July 2026 reporting found, "
                    "and NVIDIA's pages still read coming soon on November "
                    "27, 2026. An "
                    "unofficial demo built from test-build files in October "
                    "2025 was reported to run on older RTX cards; NVIDIA "
                    "neither released nor endorsed it."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="companions",
        name="What Reflex is paired with",
        blurb="Reflex removes waiting; these change other stages of the same timeline.",
        limits="Cross-references to sibling twins; none is modelled here",
        region_ids=["gpu", "scanout", "panel"],
        options=[
            CatalogOption(
                id="with-upscaling",
                name="Rendering fewer pixels",
                summary="Shortens the GPU line itself.",
                details=L(
                    standard=(
                        "The 10 ms GPU line is the one Reflex cannot touch. "
                        "Rendering at a lower resolution and upscaling, the "
                        "subject of the NvidiaDLSS twin, shortens it and "
                        "raises the frame rate, which also shortens the wait "
                        "to be sampled. Generated frames are a different "
                        "matter: they raise the displayed frame rate without "
                        "sampling new input. NVIDIA's Streamline guide for "
                        "DLSS Frame Generation says a Reflex integration is "
                        "required, and the Reflex guide's table of supported "
                        "configurations lists a latency reduction when "
                        "GPU-bound with frame generation on or off, and none "
                        "when CPU-bound. How much latency frame generation "
                        "itself adds is the NvidiaDLSS twin's subject and was "
                        "not researched for this one."
                    ),
                    novice=(
                        "The 10 milliseconds the graphics processor spends drawing is the "
                        "one line Reflex cannot touch. Drawing the picture with fewer "
                        "pixels and then enlarging it, called upscaling and covered in "
                        "the NvidiaDLSS twin, does shorten that line. It raises the frame "
                        "rate, which also shortens the wait before your click is read. "
                        "Generated frames are a different matter. They are extra frames "
                        "made up between real ones. They raise the frame rate you see, "
                        "but no new input is read for them. NVIDIA's guide for DLSS Frame "
                        "Generation says a game must include Reflex to use it. The Reflex "
                        "guide's table lists a reduction in delay when the graphics "
                        "processor is the limit, with frame generation on or off, and "
                        "none when the main processor is the limit. How much delay frame "
                        "generation itself adds is the NvidiaDLSS twin's subject and was "
                        "not researched for this one."
                    ),
                    expert=(
                        "The 10 ms GPU line is beyond Reflex; upscaling (the NvidiaDLSS "
                        "twin) shortens it and the sampling wait. Generated frames raise "
                        "displayed rate without sampling input. Streamline requires "
                        "Reflex for DLSS Frame Generation; the Reflex guide lists a "
                        "reduction when GPU-bound with FG on or off, none when CPU-bound. "
                        "FG's own latency cost was not researched here."
                    ),
                ),
            ),
            CatalogOption(
                id="with-variable-refresh",
                name="Variable refresh",
                summary="Removes the wait for a fixed refresh at scanout.",
                details=(
                    "See the NvidiaGSync twin. The trace assumes it, so "
                    "its scanout line has no wait for a refresh tick."
                ),
            ),
        ],
    ),
]
