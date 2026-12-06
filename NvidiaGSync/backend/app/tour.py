"""The narrated tour of NVIDIA G-SYNC — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats that
move a camera along the signal chain from the GPU to the panel, pin the frame
trace at the steps that carry the story, and narrate each one. The frontend
player owns the clock; nothing here knows about time, IO or the web
(AST-checked in ``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``display-waits-for-the-gpu``: on the uneven frames the
fixed-refresh display tears or waits, and the variable-refresh display does
neither, because it starts its scan when the frame arrives. Every claim the
scripts make is one the engine, the anatomy or ``tests/test_engine.py``
already makes; each beat's ``trace_cursor`` is the step whose description
says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``ChainAnatomy`` is unchanged:

    0  the computer and the cable
    1  the monitor's electronics: scaler, the 2013 module, timing controller
    2  the panel and its backlight
"""

from __future__ import annotations

from twinkit.tour import (
    TourChoice,
    TourQuestion,
    CameraTarget,
    Tour,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import ChainAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "display-waits-for-the-gpu"

_COMPUTER = 0
_ELECTRONICS = 1
_PANEL = 2

# Trace steps the beats pin (see engine.PHASE_FRAMES).
_IDLE, _MATCHED, _UNEVEN, _LOW, _CEILING, _PULSAR = range(6)


def layer_map(anatomy: ChainAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"panel", "backlight"}:
            layers[region.id] = _PANEL
        elif region.kind in {"scaler", "history", "tcon"}:
            layers[region.id] = _ELECTRONICS
        else:
            layers[region.id] = _COMPUTER
    return layers


def build_tour(anatomy: ChainAnatomy) -> Tour:
    """The G-SYNC tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 3.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="two-clocks",
            title="Two clocks that do not agree",
            script=L(
                novice=(
                    "This is a map of how a picture gets from a game to "
                    "your eyes. Read it from left to right. On the left is "
                    "the computer: the game, the memory where finished "
                    "pictures are kept, and the socket the monitor plugs "
                    "into. In the middle is the cable. On the right is the "
                    "monitor: two chips that prepare the picture, and the "
                    "screen itself. There are two clocks in this story. A "
                    "game finishes each picture, called a frame, whenever "
                    "the work is done. A monitor normally redraws its "
                    "screen to a steady beat of its own. They do not "
                    "agree, and G-SYNC, from NVIDIA, is about which one "
                    "gives way. One note before we start. The monitor in "
                    "this tour is made up for the lesson. It is as fast "
                    "as the January 2026 G-SYNC Pulsar monitors, but it cannot "
                    "redraw slower than 48 times a second, which is the "
                    "limit NVIDIA lists for most G-SYNC Compatible "
                    "monitors. The real Pulsar monitors are listed as "
                    "going down to 1."
                ),
                standard=(
                    "NVIDIA G-SYNC, drawn as the path a frame takes: the "
                    "game and GPU, the frame buffers, the GPU's display "
                    "output, the cable, then the monitor's scaler, timing "
                    "controller and panel. Two clocks meet on this path. "
                    "The GPU finishes frames at uneven moments. A "
                    "fixed-refresh display scans out on its own clock, "
                    "every 2.78 ms at 360 Hz. Nothing is being rendered "
                    "yet and every counter reads zero. The panel in this "
                    "tour is the twin's own: a 360 Hz ceiling with a 48 "
                    "Hz minimum, the figure NVIDIA lists for most G-SYNC "
                    "Compatible monitors. The January 2026 Pulsar monitors are "
                    "listed at 1 to 360 Hz."
                ),
                expert=(
                    "Signal chain, source to panel. GPU frame completion "
                    "is aperiodic; fixed scan-out is periodic. Idle. "
                    "Panel is the twin's, 48 to 360 Hz; Pulsar monitors "
                    "list 1 to 360 Hz."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_COMPUTER,
            trace_cursor=_IDLE,
            duration_ms=28_000,
        ),
        TourStep(
            id="tear-or-wait",
            title="A fixed refresh: tear or wait",
            script=L(
                novice=(
                    "Stay on the computer's side. A frame has just been "
                    "finished and is sitting in memory. The monitor is "
                    "partway through redrawing the screen and will not "
                    "start again for a moment. There are two things the "
                    "computer can do. It can show the new frame right "
                    "now, so the top of the screen is the old picture "
                    "and the bottom is the new one, with a break between "
                    "them called a tear. Or it can hold the frame until "
                    "the monitor's next beat, so nothing tears but the "
                    "picture is late. In the trace, sixteen uneven frames "
                    "tore sixteen times the first way, and waited more "
                    "than twenty milliseconds in total the second way."
                ),
                standard=(
                    "The frame buffers and the display output, on a fixed "
                    "refresh. A finished frame almost never coincides "
                    "with the start of a scan. With V-SYNC (vertical "
                    "synchronisation) off, the buffers flip at once and "
                    "the scan under way shows part of each frame: a tear. "
                    "With V-SYNC on, the flip waits for the next scan and "
                    "the GPU waits with it. In the trace's sixteen uneven "
                    "frames the first costs 16 torn frames and the second "
                    "21.5 ms of waiting, on a 360 Hz display. Frame times "
                    "are illustrative."
                ),
                expert=(
                    "Fixed 360 Hz, 16 in-range frames: 16 tears with "
                    "V-SYNC off, 21.5 ms waited with it on."
                ),
            ),
            camera=frame("framebuffer", "output", "policy", "game"),
            region_ids=["framebuffer", "output"],
            layer_reveal=_COMPUTER,
            trace_cursor=_UNEVEN,
            duration_ms=32_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "On an ordinary screen these sixteen pictures either tear, "
                        "all 16 of them, or wait, 21.5 ms in total. Now the same "
                        "sixteen are shown on a screen that starts drawing whenever "
                        "a picture arrives. What do you expect the two counts to "
                        "be?"
                    ),
                    standard=(
                        "The same sixteen frames cost 16 tears or 21.5 ms of "
                        "waiting on a fixed refresh. With variable refresh, what do "
                        "the two counters read?"
                    ),
                    expert=(
                        "Same 16 frames under VRR. Tears and wait?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "No pictures tear, but they still wait, much as they do "
                            "on an ordinary screen with V-SYNC switched on"
                        ),
                        standard=(
                            "No tears, but the frames still wait, as with V-SYNC on"
                        ),
                        expert=(
                            "0 tears, wait remains"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "Something in between: fewer torn pictures and less "
                            "waiting than before, but not none of either"
                        ),
                        standard=(
                            "A compromise: fewer tears and a shorter wait, neither "
                            "at zero"
                        ),
                        expert=(
                            "Both reduced, neither zero"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "Neither happens. The counts read 0 torn frames and 0 "
                            "ms waited, because the screen starts drawing when each "
                            "picture arrives"
                        ),
                        standard=(
                            "0 torn frames and 0 ms waited: each scan starts when "
                            "the frame arrives"
                        ),
                        expert=(
                            "0 torn frames and 0 ms waited"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "With variable refresh the screen does not keep its own "
                        "beat. The graphics processor's output holds off until the "
                        "next picture is ready and then sends it, and the monitor "
                        "starts drawing when it arrives. The screen waits for the "
                        "graphics processor. So the counts read 0 torn frames and 0 "
                        "ms waited. They come from the same model that counted 16 "
                        "tears and 21.5 ms on the ordinary screen. They hold for "
                        "every picture that falls inside the range of rates the "
                        "panel can manage."
                    ),
                    standard=(
                        "The GPU's display output stretches the idle gap until the "
                        "next frame is ready, and the display starts its scan when "
                        "the frame arrives. The display waits for the GPU: 0 torn "
                        "frames and 0 ms waited, from the same model that counted "
                        "16 tears and 21.5 ms on the fixed refresh. It holds for "
                        "every frame inside the panel's range."
                    ),
                    expert=(
                        "Output stretches blanking; scan starts on arrival. 0 torn "
                        "frames and 0 ms waited, same model, in range only."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The display waits for the GPU",
            script=L(
                novice=(
                    "Now the other way round, and the whole idea of "
                    "G-SYNC. The monitor gives up its own beat. The "
                    "computer's display output, lit on the left of the "
                    "cable, sends each frame the moment it is finished, "
                    "and the monitor starts redrawing when the frame "
                    "arrives. Until then it simply holds the last "
                    "picture. Look at where the lit part starts: on the "
                    "computer's side. Nothing on the monitor's side "
                    "decides when a redraw begins. For the same sixteen "
                    "frames, the counters for this way of doing it read "
                    "zero torn frames and zero milliseconds waited. "
                    "Nothing was cut and nothing was late."
                ),
                standard=(
                    "The same sixteen frames with variable refresh. The "
                    "GPU's display output stretches the idle gap between "
                    "frames until the next one is ready and then sends "
                    "it; the scaler and timing controller start the scan "
                    "when it arrives. The one region that starts a scan "
                    "is on the GPU's side of the cable. The display waits "
                    "for the GPU. Torn frames: 0. Milliseconds waited for "
                    "a refresh: 0. Both are computed by the same model "
                    "that counted 16 tears and 21.5 ms on the fixed "
                    "refresh, and they hold for every frame inside the "
                    "panel's range."
                ),
                expert=(
                    "VRR: scan start = frame arrival, source-timed. Same "
                    "16 frames: tornFrames 0, msWaitedForRefresh 0."
                ),
            ),
            camera=frame("output", "cable", "scaler", "tcon", "panel", pad=2.0),
            region_ids=["output", "cable", "scaler", "tcon", "panel"],
            layer_reveal=_COMPUTER,
            trace_cursor=_UNEVEN,
            duration_ms=36_000,
        ),
        TourStep(
            id="module-became-a-scaler",
            title="The module that became part of the scaler",
            script=L(
                novice=(
                    "A short piece of history. When G-SYNC first went on "
                    "sale in 2013, a monitor needed a special circuit "
                    "board from NVIDIA inside it. That board is the "
                    "dashed box at the top, and it is dashed because it "
                    "is no longer how new monitors are built. Since 2019 "
                    "most monitors with a G-SYNC badge have no NVIDIA "
                    "part in them at all; they use a shared industry "
                    "standard and NVIDIA tests them. And in 2024 NVIDIA "
                    "and the chip maker MediaTek announced that NVIDIA's "
                    "own features would be built into the scaler, a chip "
                    "every monitor already has. The first of those "
                    "monitors went on sale in January 2026."
                ),
                standard=(
                    "What G-SYNC is has changed. In 2013 it was a "
                    "dedicated NVIDIA module in the monitor, drawn dashed "
                    "here as history. In 2019 NVIDIA added G-SYNC "
                    "Compatible: standard Adaptive-Sync displays with no "
                    "NVIDIA hardware, validated for artifacts and for a "
                    "range of at least 2.4 to 1. In August 2024 NVIDIA "
                    "and MediaTek announced G-SYNC integrated into "
                    "MediaTek's scalers, which in NVIDIA's words "
                    "eliminates the need for a separate module. The "
                    "first such monitors went on sale on 7 January 2026."
                ),
                expert=(
                    "2013 module; 2019 G-SYNC Compatible (>= 2.4:1); "
                    "2024 MediaTek scaler integration; shipping January "
                    "2026."
                ),
            ),
            camera=frame("module-2013", "scaler", "tcon"),
            region_ids=["scaler", "module-2013"],
            layer_reveal=_COMPUTER,
            trace_cursor=_UNEVEN,
            duration_ms=30_000,
        ),
        TourStep(
            id="below-the-floor",
            title="Too slow: the display repeats the frame",
            script=L(
                novice=(
                    "The waiting has a limit. A liquid-crystal screen "
                    "cannot hold a picture for long without being "
                    "redrawn. This twin's screen can wait about twenty "
                    "milliseconds, an illustrative figure. When a heavy "
                    "scene makes frames take longer than that, the "
                    "monitor stops waiting and draws the old frame "
                    "again. In the trace it did that thirteen times for "
                    "eight slow frames. A redraw cannot be interrupted, "
                    "so once a new frame arrived in the middle of one "
                    "and had to wait just over a millisecond. The "
                    "display waits for the GPU, but not for ever. The "
                    "twenty milliseconds is this twin's own figure: a "
                    "reviewer reports that the 2026 monitors accept "
                    "frames as slow as one a second, and how often the "
                    "screen inside them is really redrawn is not "
                    "published."
                ),
                standard=(
                    "Below the panel's minimum refresh the display "
                    "cannot keep waiting, because the panel must be "
                    "rescanned within a hold time: 20.8 ms here, an "
                    "illustrative 48 Hz. It re-scans the previous frame, "
                    "which is low framerate compensation. For eight "
                    "frames at 25 to 44 a second the twin's display "
                    "makes 13 repeat scans, and one frame arrives during "
                    "a repeat and waits 1.39 ms. That wait is counted "
                    "apart from the hero counters, which cover frames "
                    "inside the range. This is the step the trace dwells "
                    "on longest. The floor and the placement rule are "
                    "the twin's. TFTCentral reports that the 2026 Pulsar "
                    "monitors offer the driver 1 to 360 Hz since firmware "
                    "1.1.4, and PC Perspective's 2015 measurements of a "
                    "G-SYNC module show more repeats than this rule "
                    "makes."
                ),
                expert=(
                    "Below floor (48 Hz, illustrative; shipped range 1 "
                    "to 360 Hz per TFTCentral): LFC, 13 repeats, 1 "
                    "collision, 1.39 ms."
                ),
            ),
            camera=frame("scaler", "tcon", "panel", "backlight", pad=2.0),
            region_ids=["scaler", "tcon", "panel"],
            layer_reveal=_COMPUTER,
            trace_cursor=_LOW,
            duration_ms=32_000,
        ),
        TourStep(
            id="above-the-ceiling",
            title="Too fast: the old trade returns",
            script=L(
                novice=(
                    "The other limit. Redrawing the screen takes a fixed "
                    "time, a little under three milliseconds on this "
                    "monitor. If the game finishes frames faster than "
                    "that, each one arrives while the monitor is still "
                    "busy with the last. The monitor cannot wait for a "
                    "computer that is early. So the old choice is back: "
                    "the frame waits, or it tears. A setting in the "
                    "driver, the box lit at the top, picks which. Players "
                    "who care usually limit the game to slightly fewer "
                    "frames than the monitor can show, so that it never "
                    "gets here."
                ),
                standard=(
                    "Above the panel's maximum a frame arrives while a "
                    "scan is still under way, and a scan cannot be "
                    "shortened. The display has nothing to wait for, so "
                    "the fixed-refresh trade returns and a driver setting "
                    "decides it: V-SYNC on, and the frame waits for the "
                    "scan to end; V-SYNC off, and it tears. The trace's "
                    "sixteen fast frames wait 10.4 ms in total, exactly "
                    "what the fixed-refresh V-SYNC path waits. A "
                    "frame-rate cap just under the maximum avoids the "
                    "region."
                ),
                expert=(
                    "Above ceiling: VRR = V-SYNC at 360 Hz, 10.4 ms for "
                    "16 frames, or 16 tears. Cap below maximum."
                ),
            ),
            camera=frame("policy", "output", "framebuffer", "cable", "tcon", pad=2.0),
            region_ids=["policy", "output", "tcon"],
            layer_reveal=_COMPUTER,
            trace_cursor=_CEILING,
            duration_ms=30_000,
        ),
        TourStep(
            id="pulsar-follows-the-frame",
            title="Pulsar: the backlight follows the frame",
            script=L(
                novice=(
                    "The newest part, on sale since January 2026, is "
                    "called G-SYNC Pulsar. Behind the screen is a lamp, "
                    "the strip lit at the bottom. Normally it is always "
                    "on, and because each picture stays lit until the "
                    "next, your eyes smear anything that moves. Pulsar "
                    "keeps the lamp dark most of the time and flashes it "
                    "once for each frame, for a quarter of the time the "
                    "frame lasts. Moving things look sharper. The hard "
                    "part is that the frames do not come to a steady "
                    "beat, so the flashes cannot either. NVIDIA says it "
                    "works when the game runs at ninety frames a second "
                    "or more."
                ),
                standard=(
                    "G-SYNC Pulsar, in four 360 Hz monitors since 7 "
                    "January 2026. The backlight pulses once per frame "
                    "for 25% of the frame time, which shortens how long "
                    "each frame is visible and sharpens motion. Fixed-rate "
                    "strobing is old; Pulsar strobes at a rate that "
                    "changes every frame, alongside variable refresh. In "
                    "the trace's last sixteen frames the backlight is on "
                    "for exactly a quarter of the time, and nothing tears "
                    "or waits. By default it works from 90 frames a "
                    "second upward. The 'over 1,000 Hz' motion clarity "
                    "figure is NVIDIA's claim."
                ),
                expert=(
                    "Pulsar: variable-frequency strobe, 25% duty, 90 fps "
                    "default floor. 16 strobed scans, 0 torn, 0 waited."
                ),
            ),
            camera=frame("panel", "backlight", pad=2.0),
            region_ids=["panel", "backlight"],
            layer_reveal=_PANEL,
            trace_cursor=_PULSAR,
            duration_ms=32_000,
        ),
        TourStep(
            id="the-time-ledger",
            title="Where the time went",
            script=L(
                novice=(
                    "Step back and add it up. All 68 frames took the "
                    "same time to draw whichever way they were shown. "
                    "On the steady-beat monitor, showing them at once "
                    "tore 53 of them, and making them wait cost about "
                    "61 milliseconds of waiting. On the waiting monitor, "
                    "every frame that arrived inside its range was shown "
                    "whole and at once. The only waiting it did was at "
                    "the two edges: once when a slow frame met a repeat, "
                    "and for the frames that came too fast. Every "
                    "millisecond is accounted for: time spent drawing "
                    "plus time spent waiting equals the total, exactly."
                ),
                standard=(
                    "The whole trace. All three presentations rendered "
                    "the same 68 frames, and on each one elapsed time "
                    "equals render time plus wait time, in whole ticks. "
                    "Fixed refresh at 360 Hz: 53 torn frames with V-SYNC "
                    "off, or 61.2 ms waited with it on. Variable "
                    "refresh: 0 torn and 0 ms waited for the 44 frames "
                    "inside the range, and 11.8 ms at the two edges. On "
                    "a 60 Hz display the same model has the frames wait "
                    "753 ms. The display waits for the GPU wherever the "
                    "panel's range lets it."
                ),
                expert=(
                    "68 frames. Fixed 360 Hz: 53 tears or 61.2 ms. VRR: "
                    "0 / 0 in range, 11.8 ms at the edges. Ledgers exact."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_COMPUTER,
            trace_cursor=_PULSAR,
            duration_ms=28_000,
        ),
    ]

    return Tour(
        id="nvidia-gsync-tour",
        title="Sixty-eight frames through G-SYNC",
        intro=L(
            novice=(
                "A guided walk along the path a frame takes from the game "
                "to the screen, narrated beat by beat. Sit back and watch, "
                "or pause and click anything to look closer; the tour "
                "waits for you."
            ),
            standard=(
                "A narrated walk through one frame trace. Watch it play, "
                "or pause and explore; Resume tour brings the camera back."
            ),
            expert="Narrated frame trace. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: ChainAnatomy) -> TourResponse:
    """The ``GET /api/tour`` payload: the tour plus the layer map and bounds."""
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
