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
                details=(
                    "With the GPU as the slower side, the CPU runs ahead and "
                    "finished frames wait in the render queue. In the twin's "
                    "model the click's frame is blocked for 5 ms and queued "
                    "for 10 ms, and click to photons is 40 ms. This is the "
                    "counterfactual ledger in the trace."
                ),
            ),
            CatalogOption(
                id="reflex-on",
                name="On",
                summary="The CPU sleeps before sampling input, and finishes just in time.",
                details=(
                    "NVIDIA: Reflex paces the CPU so it does not run ahead, "
                    "submitting work to the GPU just in time and effectively "
                    "eliminating the render queue; starting the CPU work "
                    "later also lets input be sampled closer to submission. "
                    "In the twin's model the queue line is 0 ms and click to "
                    "photons is 25 ms, at the same 100 frames per second. "
                    "NVIDIA's own figure is an average 50% lower PC latency "
                    "in top competitive games. NVIDIA's SDK guide puts the "
                    "sleep at the start of the frame loop, before input is "
                    "gathered, and its checklist allows Reflex to cost up "
                    "to 4% of the frame rate; the model costs none."
                ),
            ),
            CatalogOption(
                id="reflex-boost",
                name="On + Boost",
                summary="Also keeps GPU clocks high when the CPU is the bottleneck.",
                details=(
                    "NVIDIA: Low Latency Boost overrides the GPU's power "
                    "saving so its clocks stay high when the game is heavily "
                    "CPU-bound, which can slightly reduce latency and can "
                    "significantly increase power consumption. The twin does "
                    "not model Boost; its CPU-bound rows show plain Reflex "
                    "saving nothing."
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
                    "The default behaviour the counterfactual ledger models, "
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
                details=(
                    "NVIDIA: Ultra Low Latency gives partial improvements "
                    "for games without Reflex; it can reduce the render "
                    "queue but cannot remove the increased CPU back "
                    "pressure, so the SDK's results are generally much "
                    "better. NVIDIA's SDK guide describes the mechanism: "
                    "the Ultra setting is Present-block based, minimizes "
                    "the queueing of command buffers, and still exerts "
                    "backpressure on the application's threads. The twin "
                    "models it as a queue of depth 0: the "
                    "10 ms queue wait goes, the 5 ms blocked in the driver "
                    "stays, and click to photons is 30 ms."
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
                details=(
                    "The trace: 5 ms of CPU work against 10 ms of GPU work. "
                    "High resolutions and heavy graphics settings push a "
                    "game this way. This is where Reflex Low Latency has "
                    "something to remove: 15 ms in the model."
                ),
            ),
            CatalogOption(
                id="cpu-bound",
                name="CPU-bound",
                summary="The GPU waits for the CPU; no queue forms.",
                details=(
                    "The contrast rows: 8 ms of CPU work against 4 ms of GPU "
                    "work. Every frame is taken by the GPU the moment it is "
                    "ready, so the queue line is 0 ms with Reflex off, and "
                    "turning it on changes nothing in the model. NVIDIA says "
                    "Low Latency mode is most effective when the PC is GPU "
                    "bottlenecked."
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
                details=(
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
            ),
        ],
    ),
    CatalogCategory(
        id="peripheral",
        name="Mouse",
        blurb=(
            "Peripheral latency is the first line of the ledger: the switch, "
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
                    "millisecond on a 25 ms ledger. Not modelled in the "
                    "trace."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="display",
        name="Display",
        blurb=(
            "The last two lines of the ledger: scanning the frame out and "
            "the panel showing it."
        ),
        limits="Outside what Reflex Low Latency can change",
        region_ids=["scanout", "panel"],
        options=[
            CatalogOption(
                id="vrr-240",
                name="240 Hz variable refresh",
                summary="The scan starts when the frame is ready.",
                details=(
                    "The trace's monitor. Variable refresh rate, NVIDIA's "
                    "G-SYNC being one form, lets the display begin a "
                    "refresh when a frame arrives; reaching mid-screen takes "
                    "about 2 ms and the panel 1.5 ms, both illustrative. "
                    "The NvidiaGSync twin covers the mechanism; an OLED "
                    "panel such as the DellAlienwareOLED39 twin's shortens "
                    "the panel line."
                ),
            ),
            CatalogOption(
                id="fixed-vsync",
                name="Fixed refresh with V-Sync",
                summary="A finished frame may wait for the next refresh.",
                details=(
                    "With a fixed refresh rate and V-Sync on, a frame that "
                    "misses a refresh waits for the next one, which adds a "
                    "wait at scanout that the trace does not have. Not "
                    "modelled here."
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
                details=(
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
                details=(
                    "NVIDIA: the SDK provides latency metrics broken down "
                    "by pipeline stage, input, simulation, render "
                    "submission, graphics driver, render queue and GPU "
                    "render. They cover neither the mouse nor the display. "
                    "The SDK guide warns that the marked regions overlap, "
                    "so their sum is not an accurate total; the twin's "
                    "ledger has no overlap, which is a simplification. The "
                    "SDK's PC Latency Stats work on any vendor's GPU; the "
                    "low-latency mode is NVIDIA-only."
                ),
            ),
            CatalogOption(
                id="reflex-analyzer",
                name="Reflex Analyzer",
                summary="A monitor that times the click against the pixels.",
                details=(
                    "NVIDIA: built into compatible G-SYNC displays, it "
                    "detects clicks from Reflex-compatible mice and "
                    "measures the time for the resulting pixels to change "
                    "on screen. This is the end-to-end figure the trace's "
                    "ledger sums to."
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
        blurb="Reflex removes waiting; these change other lines of the same ledger.",
        limits="Cross-references to sibling twins; none is modelled here",
        region_ids=["gpu", "scanout", "panel"],
        options=[
            CatalogOption(
                id="with-upscaling",
                name="Rendering fewer pixels",
                summary="Shortens the GPU line itself.",
                details=(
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
