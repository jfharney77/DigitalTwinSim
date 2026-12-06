"""Click-to-photon map for NVIDIA Reflex, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 54 coordinate space that the frontend renders as SVG. It is
a functional pipeline diagram, a mental model of where a click's milliseconds
go, not a picture of any hardware (project scope guardrail).

The drawing makes the twin's argument in space. The click travels left to
right along one row, the mouse, the input buffer, simulation, render
submission, the driver, the GPU, scanout and the panel, in the order the
stages start and finish. Exactly one shape lies between the driver and the GPU:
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

from twinkit.glossary import term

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
            "map lays the stages out left to right in the order they run, with "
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
            "stages start and finish. The render queue is the only shape between "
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
            "All timings in the twin are illustrative. The trace reads "
            "the click's age off one clock and does not add stage times, "
            "because NVIDIA notes that real stages overlap; three overlaps "
            "of half a millisecond are modelled, and their size is the "
            "twin's."
        ),
        technical=(
            "Reflex Low Latency: per-frame SDK sleep ahead of the input "
            "sample, so CPU work completes just in time for the GPU; the "
            "render queue and CPU back pressure go to zero when GPU-bound. "
            "Frame rate unchanged; no effect when CPU-bound. Map: pipeline "
            "row in stage order, render queue between driver and GPU "
            "(dashed, never lit), pacer upstream of simulation, latency "
            "markers over the PC stages only, Frame Warp below the GPU "
            "(announced January 2025; still coming soon on NVIDIA's pages, "
            "November 27, 2026). Timings illustrative; stages overlap, so "
            "latency is an interval and not a stage sum."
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
            L(
                standard=(
                    "The input device. NVIDIA defines peripheral latency as "
                    + term("peripheral latency", "the time for the device to process a mechanical input and send it to the PC")
                    + ": the switch closing, the mouse's microcontroller accepting "
                    "it, and the wait for the next USB report. The trace uses 1 ms "
                    "plus an average 0.5 ms poll wait at 1,000 Hz, both "
                    "illustrative. Reflex Low Latency cannot change this stage. A "
                    "mouse that supports NVIDIA's Reflex Analyzer reports its click "
                    "time so that a compatible monitor can measure the whole chain."
                ),
                novice=(
                    "The mouse is where the click starts. NVIDIA calls the delay here "
                    "peripheral latency: the time the mouse takes to notice the "
                    "button going down and to tell the PC. That covers the switch "
                    "under the button closing, the small chip in the mouse accepting "
                    "it, and the wait until the mouse next sends a report over USB. "
                    "The trace uses 1 millisecond, plus an average wait of half a "
                    "millisecond for a mouse that reports 1,000 times a second. Both "
                    "figures are illustrative. Reflex Low Latency cannot change this "
                    "step. A mouse that supports NVIDIA's Reflex Analyzer reports the "
                    "time of its click, so that a compatible monitor can measure the "
                    "whole journey."
                ),
                expert=(
                    "Peripheral latency per NVIDIA: switch, microcontroller, wait for "
                    "the next USB report. 1 ms plus an average 0.5 ms poll wait at "
                    "1,000 Hz, illustrative. Untouched by Reflex Low Latency. A "
                    "Reflex Analyzer mouse reports its click time."
                ),
            ),
        ),
        _stage(
            "input-buffer", "input", "Input buffer", 14, 8, "pc",
            L(
                standard=(
                    "Where a click waits inside the PC: the operating system holds "
                    "the mouse report until the game next reads its input. Games "
                    "sample once per frame, so an average click waits half a frame "
                    "here, 5 ms in the trace, with Reflex on or off. What Reflex "
                    "changes is what the CPU does meanwhile: it sleeps first and "
                    "samples last, where without Reflex it sampled early and then "
                    "waited holding the input."
                ),
                novice=(
                    "This is where a click waits inside the PC. The operating system "
                    "holds on to the mouse's report until the game next asks for its "
                    "input. A game asks once for each frame. So on average a click "
                    "waits here for half the length of a frame, which is 5 "
                    "milliseconds in the trace, whether Reflex is on or off. What "
                    "Reflex changes is what the main processor does in the meantime. "
                    "With Reflex it rests first and reads the input last. Without "
                    "Reflex it read the input early and then waited, holding it."
                ),
                expert=(
                    "The OS holds the report until the game's next input read; once "
                    "per frame, so half a frame on average, 5 ms, Reflex on or off. "
                    "Reflex changes the order: sleep first, sample last."
                ),
            ),
        ),
        StageRegion(
            id="frame-pacer", kind="pacer", label="Reflex pacer",
            zone="pc", x=14, y=4, w=8, h=11,
            description=L(
                standard=(
                    "The Reflex SDK's sleep, called by the game once per frame "
                    "before it samples input. It holds the CPU back just long "
                    "enough that the frame's CPU work will finish as the GPU "
                    "comes free: 6 ms per frame in the trace, the difference "
                    "between a 10 ms GPU and a CPU side that spans 4 ms. NVIDIA's words are "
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
                novice=(
                    "The pacer is the heart of Reflex. It is a short wait that the "
                    "game asks for once in every frame, before it reads the mouse and "
                    "keyboard. It holds the main processor back just long enough that "
                    "its work for the frame will finish as the graphics processor "
                    "becomes free. In the trace that is 6 milliseconds a frame: the "
                    "difference between a graphics processor that needs 10 "
                    "milliseconds and a main processor that needs 4. In NVIDIA's "
                    "words, Reflex paces the CPU so it does not run ahead, and "
                    "submits work to the GPU just in time. NVIDIA's guide for game "
                    "developers says where the wait goes: at the very start of each "
                    "frame in the game's main loop, before any mouse or keyboard "
                    "input is read, once per frame. It says the delay that would "
                    "otherwise have been a hold-up when handing over the frame is "
                    "moved to this wait. The guide also says the driver adjusts the "
                    "wait as it goes. So a real wait is a prediction, and it will not "
                    "land as exactly as the one in the trace. The block is drawn "
                    "above the input buffer and to the left of simulation because the "
                    "wait comes before the click is read. That way the wait is never "
                    "added to the age of the click. Putting the wait there needs the "
                    "game's cooperation. That is why Reflex is a software kit built "
                    "into each game, and why the driver alone cannot do the same "
                    "thing."
                ),
                expert=(
                    "The SDK's sleep, once per frame before input sampling, sized so "
                    "CPU work ends as the GPU frees: 6 ms here (10 ms GPU less 4 ms "
                    "CPU span). Per the integration guide it sits at the start of the main "
                    "or simulation loop and absorbs what would have been a stall in "
                    "Present; the driver adapts it, so a real sleep is a prediction. "
                    "Drawn before the input buffer because the wait never ages the "
                    "click. Needs the game's cooperation, hence an SDK."
                ),
            ),
        ),
        _stage(
            "sim", "simulation", "Simulation", 25, 9, "pc",
            L(
                standard=(
                    "The game's logic for one frame: read the input, register the "
                    "shot, advance physics and animation, place the camera. 2 ms in "
                    "the trace (illustrative). From here on the frame carries the "
                    "click. NVIDIA groups this with render submission as game "
                    "latency. Reflex does not shorten the work; it decides when the "
                    "work starts."
                ),
                novice=(
                    "Simulation is the game working out what happens in one frame. It "
                    "reads the input, registers the shot, moves everything that "
                    "should move and places the camera. That takes 2 milliseconds in "
                    "the trace, an illustrative figure. From this point on, the frame "
                    "contains your click. NVIDIA counts this step together with the "
                    "next one, render submission, as game latency. Reflex does not "
                    "make this work any shorter. It decides when the work starts."
                ),
                expert=(
                    "One frame of game logic: input, hit registration, physics, "
                    "animation, camera. 2 ms (illustrative). With render submission, "
                    "NVIDIA's game latency. Reflex sets when it starts, not how long "
                    "it takes."
                ),
            ),
        ),
        _stage(
            "submit", "submission", "Render submission", 37, 9, "pc",
            L(
                standard=(
                    "The render thread turning the simulated world into draw calls "
                    "through Direct3D or Vulkan. 2 ms in the trace (illustrative). "
                    "Still CPU work, and the same with Reflex on or off."
                ),
                novice=(
                    "In render submission the game turns the world it has just worked "
                    "out into a list of drawing instructions for the graphics card. "
                    "It does this through Direct3D or Vulkan, the standard interfaces "
                    "for graphics. That takes 2 milliseconds in the trace, an "
                    "illustrative figure. It is still work for the main processor, "
                    "and it takes the same time with Reflex on or off."
                ),
                expert=(
                    "The render thread issuing draw calls through Direct3D or Vulkan. "
                    "2 ms (illustrative). CPU work, identical with Reflex on or off."
                ),
            ),
        ),
        _stage(
            "driver", "driver", "Driver", 49, 7, "pc",
            L(
                standard=(
                    "The graphics driver translating draw calls into command "
                    "buffers for the GPU: 1 ms in the trace (illustrative). The "
                    "driver also has its own setting, Low Latency Mode in the "
                    "NVIDIA Control Panel, for games without Reflex. NVIDIA says "
                    "its Ultra setting can reduce the render queue but cannot "
                    "remove the CPU back pressure, and that Reflex takes priority "
                    "when a game supports it and both are on. The SDK integration "
                    "guide calls the Ultra setting Present-block based: it "
                    "minimizes the queueing of command buffers but still exerts "
                    "backpressure on the application's threads."
                ),
                novice=(
                    "The graphics driver is NVIDIA's software that stands between the "
                    "game and the graphics card. It turns the game's drawing "
                    "instructions into commands the graphics processor understands, "
                    "which takes 1 millisecond in the trace (illustrative). The "
                    "driver also has a setting of its own for games without Reflex, "
                    "called Low Latency Mode, in the NVIDIA Control Panel. NVIDIA "
                    "says its Ultra level can shorten the line of waiting frames but "
                    "cannot stop the main processor's work being held up, and that "
                    "Reflex takes priority when a game supports it and both are "
                    "switched on. NVIDIA's guide for developers explains that the "
                    "Ultra level works by blocking the game when it hands over a "
                    "frame. That keeps commands from piling up, but the game's own "
                    "work is still held back."
                ),
                expert=(
                    "Draw calls to command buffers: 1 ms (illustrative). Its own Low "
                    "Latency Mode serves non-Reflex games; Ultra reduces the render "
                    "queue but not CPU back pressure, and Reflex takes priority when "
                    "both are on. Ultra is Present-block based: it minimizes "
                    "command-buffer queueing and still exerts backpressure."
                ),
            ),
        ),
        _stage(
            "render-queue", "queue", "Render queue", 58, 5, "pc",
            L(
                standard=(
                    term("render queue", "The buffer of finished frames between the CPU side and the GPU.")
                    + " When the GPU is the slower side and nothing paces the "
                    "CPU, frames pile up here, and NVIDIA defines render latency as "
                    "running from the moment a frame enters this queue until the "
                    "GPU finishes it. In the twin's counterfactual the click's "
                    "frame waits 10 ms here, after 6 ms blocked trying to get in. "
                    "With Reflex on the trace never lights this block: the frame "
                    "arrives as the GPU comes free and time in the queue is 0. It "
                    "is drawn dashed for that reason. The block stays on the map "
                    "because the queue still exists: NVIDIA's launch post says the "
                    "Reflex SDK does not disable the render queue, it just empties "
                    "it. In NVIDIA's own illustration the CPU is allowed to run "
                    "two frames ahead; one queued frame is the twin's choice."
                ),
                novice=(
                    "The render queue is a line of finished frames waiting between "
                    "the main processor's side and the graphics processor. When the "
                    "graphics processor is the slower side and nothing holds the main "
                    "processor back, frames pile up here. NVIDIA measures render "
                    "latency from the moment a frame enters this line until the "
                    "graphics processor has finished drawing it. In the twin's "
                    "'Reflex off' case, the frame with your click is first held up "
                    "for 6 milliseconds trying to get in, and then waits here for 10. "
                    "With Reflex on, the trace never lights this block. The frame "
                    "arrives just as the graphics processor comes free, and its time "
                    "in the line is 0. That is why the block is drawn with a dashed "
                    "outline. It stays on the map because the line still exists. "
                    "NVIDIA's launch post says the Reflex SDK does not switch the "
                    "render queue off; it just empties it. In NVIDIA's own "
                    "illustration the main processor is allowed to get two frames "
                    "ahead. One waiting frame is the twin's choice."
                ),
                expert=(
                    "Finished frames between CPU side and GPU; NVIDIA's render "
                    "latency runs from queue entry to GPU completion. Counterfactual: "
                    "6 ms blocked, then 10 ms queued. With Reflex the block never "
                    "lights (0 ms), hence dashed; the queue still exists, emptied not "
                    "disabled. NVIDIA's illustration runs two frames ahead; one is "
                    "the twin's choice."
                ),
            ),
        ),
        _stage(
            "gpu", "gpu", "GPU render", 65, 13, "pc",
            L(
                standard=(
                    "The GPU executing the frame: 10 ms in the trace "
                    "(illustrative), which makes this PC GPU-bound at 100 frames "
                    "per second. It is the widest block on the row because it is "
                    "the longest stage on the click's timeline, and Reflex does not shorten "
                    "it. NVIDIA states that Reflex supports GPUs back to the "
                    "GeForce GTX 900 Series (driver 456.38 or newer, per the SDK's "
                    "documentation). The trace holds the frame rate at exactly "
                    "100 in both runs; NVIDIA's integration checklist asks only "
                    "that Reflex not cost more than 4% of the frame rate, so a "
                    "small real cost is allowed for and not modelled."
                ),
                novice=(
                    "This is the graphics processor drawing the frame. It takes 10 "
                    "milliseconds in the trace, an illustrative figure. That makes "
                    "the graphics processor the slower side of this PC and sets the "
                    "pace at 100 frames a second. It is the widest block in the row "
                    "because it is the longest stage on the click's timeline, and Reflex does "
                    "not shorten it. NVIDIA states that Reflex works on graphics "
                    "cards as far back as the GeForce GTX 900 Series, with driver "
                    "version 456.38 or newer according to the software kit's "
                    "documentation. The trace keeps the frame rate at exactly 100 in "
                    "both runs. NVIDIA's checklist for game developers only asks that "
                    "Reflex cost no more than 4% of the frame rate. So a small real "
                    "cost is allowed, and the twin does not model it."
                ),
                expert=(
                    "10 ms (illustrative): GPU-bound at 100 fps, the largest line, "
                    "not shortened by Reflex. Supported back to the GTX 900 Series "
                    "(driver 456.38+). The trace holds 100 fps in both runs; NVIDIA's "
                    "checklist allows up to 4% frame-rate cost, not modelled."
                ),
            ),
        ),
        StageRegion(
            id="latency-markers", kind="markers", label="Reflex latency markers",
            zone="pc", x=25, y=8, w=53, h=5,
            description=L(
                standard=(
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
                    "not an accurate total. The trace follows that: each stage "
                    "has a start and an end on one clock, three neighbouring "
                    "pairs overlap by half a millisecond, and the click's "
                    "latency is read as an interval, 23.5 ms where the stage "
                    "times add to 25. The overlap amounts are the twin's."
                ),
                novice=(
                    "Latency markers are measuring points that NVIDIA's software kit "
                    "adds to a game. With them, NVIDIA says, a game can show its "
                    "delay split into input, simulation, render submission, graphics "
                    "driver, render queue and GPU render. According to the guide for "
                    "developers, the game marks the start and end of simulation, of "
                    "render submission and of the moment it hands over the frame. The "
                    "driver supplies the times for its own work, for the operating "
                    "system's line of waiting frames and for the graphics processor's "
                    "drawing. A separate marker for reading input is no longer in "
                    "use. The strip on the map covers the steps inside the PC and "
                    "stops at both ends. Software in the game cannot see the switch "
                    "in the mouse or the pixels of the monitor. Measuring those takes "
                    "hardware, which is what NVIDIA's Reflex Analyzer in compatible "
                    "monitors is for. One warning from the same guide applies to this "
                    "twin. Real steps overlap in time, so NVIDIA says adding up the "
                    "marked sections does not give an accurate total. The trace "
                    "follows that advice. Every step has a start time and an end "
                    "time on one clock, three steps each begin half a millisecond "
                    "before the step in front has ended, and the click's delay is "
                    "read from the clock: 23.5 milliseconds, where adding the steps "
                    "would give 25. How much the steps overlap is the twin's own "
                    "figure. NVIDIA does not publish one."
                ),
                expert=(
                    "SDK instrumentation: input, simulation, render submission, "
                    "driver, render queue, GPU render. The game marks simulation, "
                    "render submission and Present; the driver timestamps its own "
                    "work, the OS render queue and GPU render; the input-sample "
                    "marker is deprecated. PC stages only; mouse and pixels need "
                    "Reflex Analyzer hardware. Real stages overlap, so the marked sum "
                    "is not a true total; the trace reads latency as an interval "
                    "(23.5 ms against a 25 ms stage sum; overlap amounts the twin's)."
                ),
            ),
        ),
        StageRegion(
            id="frame-warp", kind="warp", label="Frame Warp",
            zone="pc", x=65, y=39, w=13, h=9,
            description=L(
                standard=(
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
                novice=(
                    "Frame Warp is part of Reflex 2, which NVIDIA announced in "
                    "January 2025. This is how NVIDIA describes it. After the "
                    "graphics processor has drawn a frame, the picture is shifted to "
                    "match where the camera should be pointing according to the very "
                    "latest mouse movement. The shift is done as late as possible "
                    "before the frame goes to the monitor. It leaves gaps, and those "
                    "are filled in using colour and depth information from earlier "
                    "frames. NVIDIA claims up to 75% lower delay. It says this helps "
                    "both when the main processor is the limit and when the graphics "
                    "processor is. Its announcement describes the gain as lower delay "
                    "for actions that move the in-game camera. It was announced first "
                    "for the games THE FINALS and VALORANT on GeForce RTX 50 Series "
                    "cards. A report in July 2026 found no game shipping it. When "
                    "NVIDIA's pages were read again on November 27, 2026, the Reflex "
                    "page still said coming soon and the developer page still offered "
                    "a sign-up to be notified. That is why the block is drawn with a "
                    "dashed outline and kept off the click's row."
                ),
                expert=(
                    "Reflex 2, announced January 2025: the rendered frame is warped "
                    "to the camera pose from the latest mouse input as late as "
                    "possible, holes filled from prior colour and depth. Claimed up "
                    "to 75% lower latency, CPU- or GPU-bound, for camera-shifting "
                    "actions. Announced for THE FINALS and VALORANT on RTX 50 first; "
                    "unshipped per a July 2026 report and still coming soon on "
                    "November 27, 2026. Hence dashed and off the click's row."
                ),
            ),
        ),
        _stage(
            "scanout", "scanout", "Scanout", 81, 6, "pc",
            L(
                standard=(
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
                    "it out."
                ),
                novice=(
                    "Scanout is the graphics card sending the finished frame to the "
                    "monitor, one line at a time from the top. The trace assumes a "
                    "monitor that can start a redraw whenever a frame is ready "
                    "(variable refresh) and can redraw up to 240 times a second. So "
                    "the sending starts at once, and reaching the middle of the "
                    "screen takes about 2 milliseconds, an illustrative figure. On a "
                    "monitor with a fixed beat and V-Sync switched on, a frame can "
                    "also wait here for the next beat. That wait is the subject of "
                    "the NvidiaGSync twin, not this one. The graphics card does this "
                    "work, so the block is drawn inside the PC. NVIDIA still counts "
                    "it as part of the display's delay, because it depends on how "
                    "often the monitor redraws. NVIDIA's own diagram also has a step "
                    "before this one, called composition, which is kept small when a "
                    "game runs in exclusive fullscreen. The trace leaves that step "
                    "out."
                ),
                expert=(
                    "The display output sending the frame top line first. 240 Hz VRR "
                    "assumed, so no wait for a refresh; about 2 ms to mid-screen "
                    "(illustrative). Fixed refresh with V-Sync adds a wait (the "
                    "NvidiaGSync twin). Drawn in the PC, counted by NVIDIA under "
                    "display latency. Composition, minimized in exclusive fullscreen, "
                    "is omitted."
                ),
            ),
        ),
        _stage(
            "panel", "display", "Display", 90, 8, "display",
            L(
                standard=(
                    "The monitor: its processing and the pixels' response, 1.5 ms "
                    "in the trace (illustrative). NVIDIA defines display latency as "
                    + term("display latency", "the time for the display to present the image after the GPU finishes rendering")
                    + ". An OLED panel such as the one in the "
                    "DellAlienwareOLED39 twin changes its pixels much faster than "
                    "an LCD, which shortens this stage and no other."
                ),
                novice=(
                    "This is the monitor itself. It takes a moment to process the "
                    "picture it receives and for its pixels to change colour: 1.5 "
                    "milliseconds in the trace, an illustrative figure. NVIDIA "
                    "defines display latency as the time the display takes to show "
                    "the image after the graphics processor has finished drawing it. "
                    "An OLED panel, like the one in the DellAlienwareOLED39 twin, "
                    "changes its pixels much faster than an LCD panel does. That "
                    "shortens this step and no other."
                ),
                expert=(
                    "Monitor processing and pixel response: 1.5 ms (illustrative). "
                    "NVIDIA's display latency is the time to present the image after "
                    "GPU render. An OLED (the DellAlienwareOLED39 twin) shortens this "
                    "stage only."
                ),
            ),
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
        Stat(label="Click to photons in the trace", value="23.5 ms with Reflex, 40 ms without (illustrative; read off one clock, not a sum of stage times)"),
        Stat(label="Sum of the stage times with Reflex", value="25 ms, 1.5 ms more than the click's latency: NVIDIA says the stages overlap, the amounts are the twin's"),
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
    technical="Reflex click-to-photon timeline, with the queue-on counterfactual",
    expert="Click-to-photon timeline, Reflex on vs off",
)

CLICK_INTRO = L(
    novice=(
        "Follow one mouse click from the finger to the flash on the screen. "
        "At each stop the twin reads a clock that started when the button "
        "went down: the click's age, in thousandths of a second. Beside it "
        "runs a second clock for the very same click with NVIDIA Reflex "
        "switched off. For a while the two clocks agree. Then the click's "
        "picture reaches the graphics chip. With Reflex on it goes straight "
        "in. With Reflex off it waits 16 thousandths of a second, getting "
        "older. Watch three things as you play: the time spent in the "
        "waiting line, which stays at zero; the two clocks, which end at "
        "23.5 and 40; and the pictures per second, which is 100 both times, "
        "because Reflex makes pictures fresher, not more frequent. One "
        "warning: do not add the stage times together. Some stages start "
        "before the one in front has finished, so the sum (25) is more "
        "than the clock (23.5). NVIDIA says the stages overlap; how much "
        "they overlap here is the twin's guess."
    ),
    plain=(
        "Follow one click through the mouse, the input buffer, simulation, "
        "render submission, the driver, the GPU, scanout and the display. "
        "Each stage has a start and an end on one clock, next to the same "
        "click with Reflex off. The two runs match until the hand-off to "
        "the GPU, where Reflex waits 0 ms and the queue costs 16 ms. The "
        "click reaches the screen after 23.5 ms and 40 ms; the frame rate "
        "is 100 per second in both. The stage times add to 25 ms, not "
        "23.5, because NVIDIA says stages overlap and the trace models "
        "that. Figures are illustrative."
    ),
    standard=(
        "Follow one mouse click to photons in a GPU-bound game, on one "
        "clock. Each stage has a start and an end, and end-to-end latency "
        "is the interval from the first start to the last end: 23.5 ms. "
        "It is not the sum of the stage times, which is 25 ms. NVIDIA "
        "says the stages between simulation and the end of GPU render "
        "overlap, so that adding them does not give a correct total; the "
        "trace models three such overlaps of half a millisecond, an "
        "amount that is the twin's. A second run plays beside the first: "
        "the same frame loop with Reflex off, computed by the same model, "
        "ending at 40 ms. The two agree stage for stage through "
        "the mouse, the wait to be sampled, simulation, render submission "
        "and the driver. They separate at the hand-off to the GPU. With "
        "Reflex the frame arrives as the GPU comes free and waits 0 ms in "
        "the render queue; without it the frame is blocked for 6 ms and "
        "queued for 10. The GPU's 10 ms is the same in both, and so is the "
        "frame rate. The table underneath runs the model with only the "
        "driver's setting and with the CPU as the bottleneck, where Reflex "
        "saves nothing. Every stage time is illustrative; the mechanism "
        "and the claims quoted are NVIDIA's."
    ),
    technical=(
        "Click-to-photon trace, GPU-bound (CPU span 4 ms, GPU 10 ms): "
        "peripheral, sample wait, simulation, submission, driver, queue, "
        "GPU, scanout, display, as intervals on one clock. Reflex 23.5 ms "
        "end to end (stage sum 25.0, overlap 1.5), counterfactual "
        "40.0 ms (6 back pressure + 10 queue). Frame rate equal. Mode "
        "table from the same frame-loop model. Timings illustrative."
    ),
    expert=(
        "GPU-bound click timeline: 23.5 ms Reflex (stage sum 25.0), "
        "40.0 ms off; wait 0 vs 16. fps equal. CPU-bound: nil."
    ),
)

# Regions built by helpers take their photographs here.
_REGION_PHOTOS = {"gpu": PHOTO_RTX5090_PALIT_CARD}
for _region in ANATOMY.regions:
    if _region.id in _REGION_PHOTOS:
        _region.photo = _REGION_PHOTOS[_region.id]
