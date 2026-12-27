"""Pure frame-presentation engine for the NVIDIA G-SYNC twin.

``simulate()`` returns the deterministic trace of one stretch of play: 68
frames with fixed, uneven render times, in six steps. Same purity rule as
every twin in this repo: no FastAPI, no IO, no timers, no randomness. The
frontend owns the playback clock.

One list of render times is presented three ways by three small functions
that share every assumption:

* ``present_tearing``  fixed refresh, V-SYNC off: a finished frame is switched
  in at once, so a frame that finishes mid-scan tears.
* ``present_vsync``    fixed refresh, V-SYNC on: a finished frame waits for
  the next refresh, and the GPU waits with it.
* ``present_variable`` variable refresh: the display starts its scan when the
  frame arrives, as long as the previous scan has finished (the ceiling) and
  the panel has not been left unrefreshed too long (the floor).

The one idea is the pair of hero counters, ``torn_frames`` and
``ms_waited_for_refresh``: what the variable-refresh path did to frames that
arrived inside the panel's range. They are computed from the run and are zero
on every step. The fixed-refresh counterfactuals of the same frames are not
zero, and neither are the edges: below the floor the display re-scans the old
frame (low framerate compensation), and above the ceiling a frame arrives
while a scan is under way and must wait or tear.

All time is integer ticks of 1/72,000 s, so every ledger is exact:
``elapsed == render + wait`` on every path at every step.

What is sourced and what is not: the 360 Hz ceiling, the 90 frames-a-second
default floor for G-SYNC Pulsar and its 25% pulse are NVIDIA's published
figures for the January 2026 Pulsar monitors. The 48 Hz panel floor, every
render time, the rule low framerate compensation uses to place its repeats,
and the simplification that a scan takes exactly one ceiling period are the
twin's own, and are labelled illustrative wherever they are shown.

Two documented facts sit beside the floor and the placement rule, and the
copy states both. TFTCentral's review of one of those monitors reports that
since firmware 1.1.4 it offers the driver a 1 to 360 Hz range and that low
framerate compensation "is not used at any frame rate any more" (75 to 360 Hz
with LFC below on the launch firmware); how long the panel itself is left
between scans is not published, so the 48 Hz hold limit stays illustrative.
And PC Perspective measured the 2013-era module in 2015: the module, inside
the monitor, re-scanned the panel, with repeats centred between incoming
frames, and it repeated more often than the minimum required (a frame at 14
frames a second was drawn four times on a 30 to 144 Hz monitor), which is not
this twin's smallest-whole-number rule.
"""

from __future__ import annotations

from .leveling import L
from .models import FrameRecord, FramesState, PathTotals

# --- the clock ----------------------------------------------------------------

#: Ticks per second. Divisible by 360, 240, 144, 120, 90, 60 and 48, so every
#: refresh period used here is a whole number of ticks.
TICKS_PER_SECOND = 72_000
TICKS_PER_MS = 72

# --- the display, as sourced ---------------------------------------------------

#: Maximum refresh rate of the January 2026 G-SYNC Pulsar monitors (NVIDIA).
MAX_REFRESH_HZ = 360
#: Frames a second from which Pulsar strobes, by default (NVIDIA).
PULSAR_MIN_HZ = 90
#: The backlight pulse lasts a quarter of a frame time (NVIDIA).
PULSE_DIVISOR = 4

# --- the twin's own numbers (illustrative) --------------------------------------

#: Slowest rate the panel can be left between scans. The pairing with a
#: 360 Hz Pulsar panel is the twin's own (trace_decision.json, DCI-020:
#: relabel). A 48 Hz minimum is real elsewhere: NVIDIA's monitor list gives
#: it for 1,053 of 1,258 G-SYNC Compatible monitors (read 2026-12-05). It is not
#: the range these monitors report: TFTCentral gives 1 to 360 Hz for the ASUS
#: model since firmware 1.1.4. The panel's own hold limit is not published.
MIN_REFRESH_HZ = 48

#: One scan at the ceiling rate, in ticks. The twin takes every scan to last
#: exactly this long (no separate blanking interval).
SCAN_TICKS = TICKS_PER_SECOND // MAX_REFRESH_HZ          # 200
#: Longest the panel may go between scan starts.
HOLD_TICKS = TICKS_PER_SECOND // MIN_REFRESH_HZ          # 1500
#: Longest frame interval Pulsar strobes for.
PULSAR_MAX_TICKS = TICKS_PER_SECOND // PULSAR_MIN_HZ     # 800

#: Fixed refresh rates the whole frame list is replayed on, for the table.
FIXED_TABLE_HZ = (60, 144, 360)

# --- the frames (illustrative render times, in ticks) ---------------------------

#: Twelve frames of exactly two ceiling periods each: 180 frames a second.
MATCHED = [400] * 12
#: Sixteen uneven frames between 100 and 250 frames a second.
UNEVEN = [420, 310, 655, 288, 510, 700, 365, 444, 590, 301, 720, 333, 475, 612, 398, 529]
#: Eight frames between 25 and 44 frames a second: slower than the floor.
LOW = [1800, 2100, 1650, 2400, 2880, 1700, 2000, 2100]
#: Sixteen frames between 379 and 600 frames a second: faster than the ceiling.
CEILING = [150, 130, 180, 125, 160, 190, 140, 170, 135, 155, 185, 120, 165, 145, 175, 128]
#: Sixteen frames between 100 and 300 frames a second, each a multiple of four
#: ticks so a quarter-frame backlight pulse is a whole number of ticks.
PULSAR = [400, 320, 240, 280, 520, 360, 640, 300, 440, 260, 720, 380, 480, 340, 560, 420]

PHASE_FRAMES: list[tuple[str, list[int]]] = [
    ("idle", []),
    ("matched", MATCHED),
    ("uneven", UNEVEN),
    ("low", LOW),
    ("ceiling", CEILING),
    ("pulsar", PULSAR),
]

ALL_FRAMES: list[int] = [d for _, frames in PHASE_FRAMES for d in frames]

#: Phases whose frames are meant to sit inside the panel's range.
IN_RANGE_PHASES = ("matched", "uneven", "pulsar")
#: The phase in which the backlight strobes.
PULSAR_PHASES = ("pulsar",)

# --- the map --------------------------------------------------------------------

#: The signal chain, in order, as lit while frames flow.
CHAIN = ["game", "framebuffer", "output", "cable", "scaler", "tcon", "panel"]
#: The one region that starts a scan-out.
TRIGGER = "output"


def ms(ticks: int) -> float:
    """Ticks as milliseconds, for reading. The ledgers are kept in ticks."""
    return round(ticks / TICKS_PER_MS, 3)


def fps(ticks: int) -> float:
    return round(TICKS_PER_SECOND / ticks, 1)


def band_of(render_ticks: int, repeating: bool) -> str:
    """Where a frame falls against the panel's range.

    ``above``: it finished sooner than one scan takes. ``below``: it took
    longer than the panel may be left unrefreshed, or it followed such a frame
    closely enough that the display was still placing repeat scans. ``in``:
    neither; the display could simply wait for it.
    """
    if render_ticks < SCAN_TICKS:
        return "above"
    if render_ticks > HOLD_TICKS or repeating:
        return "below"
    return "in"


# --- three presentations of one frame list ---------------------------------------

def present_tearing(frames: list[int], period: int = SCAN_TICKS) -> list[dict]:
    """Fixed refresh, V-SYNC off. The display scans every ``period`` ticks on
    its own clock. The GPU renders back to back and each finished frame is
    switched in at once. If that instant is not the start of a scan, the scan
    under way shows the old frame above the switch and the new one below it:
    a tear, at ``offset / period`` of the way down the screen."""
    out: list[dict] = []
    t = 0
    for d in frames:
        done = t + d
        offset = done % period
        out.append(dict(
            done=done, flip=done, wait=0, torn=offset != 0,
            tear_fraction=(offset / period) if offset else None, repeats=0,
        ))
        t = done
    return out


def present_vsync(frames: list[int], period: int = SCAN_TICKS) -> list[dict]:
    """Fixed refresh, V-SYNC on. A finished frame is held until the next scan
    starts, and the GPU does not begin the next frame until then (two
    buffers). Nothing tears; every frame waits ``flip - done`` ticks, and the
    previous frame is re-scanned ``repeats`` times in the meantime."""
    out: list[dict] = []
    t = 0
    prev_flip = 0
    for d in frames:
        done = t + d
        flip = -(-done // period) * period
        out.append(dict(
            done=done, flip=flip, wait=flip - done, torn=False,
            tear_fraction=None, repeats=(flip - prev_flip) // period - 1,
        ))
        t = flip
        prev_flip = flip
    return out


def present_variable(
    frames: list[int],
    scan: int = SCAN_TICKS,
    hold: int = HOLD_TICKS,
) -> tuple[list[dict], list[int]]:
    """Variable refresh. The display starts a scan when a frame arrives.

    Two limits apply, and they are the panel's range. A scan takes ``scan``
    ticks, so a frame that arrives sooner than that after the last scan
    started has to wait for it to finish (the ceiling). And the panel may not
    go more than ``hold`` ticks without a scan, so when a frame is late the
    display scans the previous frame again (the floor).

    Repeat scans are placed by low framerate compensation. If the previous
    frame interval was longer than ``hold``, the next one is expected to be
    too, and repeats are spaced at that interval divided by the smallest
    whole number that brings it inside the range; otherwise a repeat happens
    only when the hold limit is reached. A frame that arrives while a repeat
    scan is under way waits for it. That placement rule is the twin's reading
    of a published behaviour, not a published algorithm. PC Perspective's
    2015 oscilloscope measurements of a G-SYNC module agree that repeats are
    spaced evenly between incoming frames and that a frame can arrive during
    one; they disagree on the multiple (doubling began near 37 frames a second,
    and on a 30 to 144 Hz monitor 14 frames a second was drawn four times,
    where three would fit).

    Returns the per-frame records and the list of every scan start, so tests
    can check that no two scans are closer than ``scan`` or further apart
    than ``hold``. The wait in the records is with V-SYNC on at the edges;
    with V-SYNC off each waiting frame would be switched in mid-scan instead.
    """
    out: list[dict] = []
    scans: list[int] = [0]  # the desktop's last scan starts at tick 0
    t = 0
    prev_flip = 0
    last_scan = 0
    predicted = scan
    for d in frames:
        done = t + d
        repeating = predicted > hold
        if repeating:
            divisor = -(-predicted // hold)  # smallest n with predicted / n <= hold
            spacing = predicted // divisor
        else:
            spacing = hold
        repeats = 0
        while last_scan + spacing < done:
            last_scan += spacing
            scans.append(last_scan)
            repeats += 1
        earliest = last_scan + scan
        flip = max(done, earliest)
        wait = flip - done
        last_scan = flip
        scans.append(flip)
        out.append(dict(
            done=done, flip=flip, wait=wait, torn=False, tear_fraction=None,
            repeats=repeats, collided=wait > 0 and repeats > 0,
            band=band_of(d, repeating), interval=flip - prev_flip,
        ))
        t = flip
        predicted = flip - prev_flip
        prev_flip = flip
    return out, scans


def strobes(interval_ticks: int, scan_ticks: int = SCAN_TICKS) -> bool:
    """Whether G-SYNC Pulsar pulses the backlight for a frame interval: from
    90 frames a second up to the panel's maximum (NVIDIA's default).
    ``scan_ticks`` is that maximum on a lab's own panel."""
    return scan_ticks <= interval_ticks <= PULSAR_MAX_TICKS


def fixed_refresh_table(frames: list[int] | None = None) -> list[dict]:
    """The whole frame list on fixed-refresh displays at 60, 144 and 360 Hz.
    ``frames`` defaults to the trace's own list."""
    frames = ALL_FRAMES if frames is None else frames
    rows = []
    for hz in FIXED_TABLE_HZ:
        period = TICKS_PER_SECOND // hz
        tearing = present_tearing(frames, period)
        vsync = present_vsync(frames, period)
        rows.append(dict(
            refresh_hz=hz,
            period_ms=ms(period),
            torn_frames=sum(1 for r in tearing if r["torn"]),
            ms_waited=ms(sum(r["wait"] for r in vsync)),
            worst_wait_ms=ms(max(r["wait"] for r in vsync)),
        ))
    return rows


# --- totals ---------------------------------------------------------------------

def _totals(records: list[dict], frames: list[int], start: int, end: int,
            with_scans: bool) -> PathTotals:
    upto = records[:end]
    step = records[start:end]
    render = sum(frames[:end])
    wait = sum(r["wait"] for r in upto)
    elapsed = upto[-1]["flip"] if upto else 0
    step_wait = sum(r["wait"] for r in step)
    repeats = sum(r["repeats"] for r in upto)
    return PathTotals(
        frames=end,
        torn_frames=sum(1 for r in upto if r["torn"]),
        wait_ticks=wait,
        ms_waited=ms(wait),
        render_ticks=render,
        elapsed_ticks=elapsed,
        elapsed_ms=ms(elapsed),
        scans=(end + repeats) if with_scans else None,
        repeat_scans=repeats if with_scans else None,
        step_torn_frames=sum(1 for r in step if r["torn"]),
        step_wait_ticks=step_wait,
        step_ms_waited=ms(step_wait),
        step_worst_wait_ms=ms(max((r["wait"] for r in step), default=0)),
    )


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


# --- the prose --------------------------------------------------------------------

def _describe(phase: str, n: dict) -> tuple[str, str]:
    """Label and leveled description for a step. ``n`` holds the step's
    computed numbers, already formatted, so the prose cannot drift from the
    arithmetic."""
    if phase == "idle":
        return "The desktop — the display on its own clock", L(
            novice=(
                "Nothing is being drawn yet. Start with how a monitor "
                "normally works. It redraws its picture from top to bottom "
                "again and again at a steady beat; this one can do it up to "
                "360 times a second. Each top-to-bottom pass is called a "
                "scan, or a refresh. The monitor keeps that beat by itself, "
                "like a metronome, whether or not the computer has a new "
                "picture ready. A game does not work to a beat. Its graphics "
                "processor (GPU) finishes each picture, called a frame, "
                "whenever the work is done, and some frames take longer "
                "than others. So there are two clocks, and they do not "
                "agree. The rest of this page shows the same 68 frames "
                "handled three ways. All the counters are at zero. The "
                "monitor here is made up for the lesson: as fast as the "
                "January 2026 G-SYNC Pulsar monitors, 360 redraws a second, but "
                "no slower than 48 a second, which is the slowest rate "
                "NVIDIA lists for most G-SYNC Compatible monitors. The "
                "real Pulsar monitors are listed as going down to 1."
            ),
            plain=(
                "Nothing is being rendered. A display normally scans out "
                "(redraws the picture top to bottom) on its own fixed "
                "clock: here up to 360 times a second, one scan every 2.78 "
                "ms. A game's graphics processor (GPU) finishes frames at "
                "uneven moments that have nothing to do with that clock. "
                "The steps that follow push the same 68 frames through "
                "three arrangements: a fixed refresh that shows each frame "
                "at once, a fixed refresh that makes each frame wait, and "
                "variable refresh, where the display waits for the frame. "
                "Every counter is at zero. The panel is the twin's own: "
                "a 360 Hz maximum like the January 2026 Pulsar monitors, with the "
                "48 Hz minimum NVIDIA lists for most G-SYNC Compatible "
                "monitors. The Pulsar monitors are listed at 1 to 360 Hz."
            ),
            standard=(
                "Nothing is being rendered yet. A display scans out on its "
                "own clock: at 360 Hz it starts a new top-to-bottom scan "
                "every 2.78 ms whether or not a new frame exists. A game's "
                "graphics processor (GPU) finishes frames when the work is "
                "done, at uneven intervals unrelated to that clock. The "
                "trace renders one list of 68 frames and presents it three "
                "ways with one model: fixed refresh with V-SYNC (vertical "
                "synchronisation) off, fixed refresh with V-SYNC on, and "
                "variable refresh, which is what G-SYNC is. Time is kept in "
                "ticks of 1/72,000 s so that a 360 Hz scan is exactly 200 "
                "ticks and every ledger closes without rounding. All "
                "counters are zero. The panel is the twin's own: the 360 "
                "Hz ceiling of the January 2026 Pulsar monitors with a 48 Hz "
                "minimum, the figure NVIDIA's monitor list gives for "
                "1,053 of 1,258 G-SYNC Compatible monitors. The Pulsar "
                "monitors themselves are listed at 1 to 360 Hz."
            ),
            technical=(
                "Idle. Display free-runs at 360 Hz (200 ticks of 1/72,000 "
                "s per scan). 68 frames with fixed render times follow, "
                "presented by present_tearing (fixed, V-SYNC off), "
                "present_vsync (fixed, V-SYNC on, double-buffered) and "
                "present_variable (scan on arrival, range 48 to 360 Hz). "
                "The 48 Hz minimum is the common G-SYNC Compatible "
                "listing (NVIDIA: 1,053 of 1,258), not the Pulsar "
                "monitors' listed 1 to 360 Hz. Counters zero."
            ),
            expert=(
                "Idle, 360 Hz free-run. 68 frames, three presentations, "
                "integer ticks. Counters zero. Twin's panel, 48 to 360 "
                "Hz; Pulsar monitors list 1 to 360 Hz."
            ),
        )
    if phase == "matched":
        return "Frames that fit the refresh — nothing to choose", L(
            novice=(
                f"The game starts, and for these {n['frames']} frames it is "
                "lucky: every frame takes exactly 5.56 ms, which is exactly "
                "two of the monitor's 2.78 ms scans. So every frame is "
                "finished at the very moment a scan is about to start. "
                "Nothing has to be cut in half and nothing has to wait. "
                "Look at the three columns of counters: all three ways of "
                "showing the frames give the same result, with no torn "
                "frames and no waiting. This matters for what comes next. "
                "A fixed beat is not a problem in itself. The problem only "
                "appears when frames stop landing on the beat, and in real "
                "games they almost never land on it."
            ),
            plain=(
                f"{n['frames']} frames that each take exactly 5.56 ms, two "
                "scans of a 360 Hz display. Every frame finishes exactly "
                "when a scan is due to start, so the fixed-refresh display "
                "has nothing to decide: no frame is cut by a scan in "
                "progress and no frame waits. All three presentations "
                "agree, with 0 torn frames and 0 ms waited. The only "
                "difference is on the display side: the fixed display "
                "scans each frame twice, and the variable one scans it "
                "once and holds it. The trouble starts when frame times "
                "stop being a multiple of the refresh period."
            ),
            standard=(
                f"{n['frames']} frames at a steady 180 a second: each takes "
                "400 ticks, exactly two 360 Hz scan periods. Every frame "
                "completes on a scan boundary, so the fixed-refresh display "
                "is never asked to choose between tearing and waiting. "
                "V-SYNC off counts "
                f"{n['tear_torn']} torn frames, V-SYNC on waits "
                f"{n['vsync_wait']} ms, and variable refresh does the same. "
                "The counters are computed, not assumed, and this is the "
                "case where the computation gives zero everywhere. On the "
                f"display side the fixed panel re-scans each frame once "
                f"({n['vsync_repeats']} repeat scans), while the variable "
                "panel scans each frame once and holds it for 5.56 ms. "
                "Render times are illustrative."
            ),
            technical=(
                f"{n['frames']} frames x 400 ticks (180 fps) = 2 scan "
                "periods each; completions land on scan boundaries. Fixed "
                f"V-SYNC off: {n['tear_torn']} torn. Fixed V-SYNC on: "
                f"{n['vsync_wait']} ms waited, {n['vsync_repeats']} repeat "
                "scans. Variable: 0 torn, 0 waited, 0 repeats, scan "
                "interval 400 ticks. All bands 'in'."
            ),
            expert=(
                "180 fps on 360 Hz: integer ratio, all three paths "
                "identical, 0 torn, 0 waited."
            ),
        )
    if phase == "uneven":
        return "Uneven frames — the display waits for the GPU", L(
            novice=(
                f"Now the game behaves like a real one. These {n['frames']} "
                "frames take anywhere from 4 to 10 ms each, with no "
                "pattern. Follow the three columns. In the first, the "
                "monitor keeps its own beat and the computer shows each "
                "frame the instant it is ready. The frame arrives while "
                "the monitor is partway down the screen, so the top of the "
                "screen shows the old picture and the bottom shows the new "
                "one, with a visible line between them. That is called "
                f"tearing, and it happened to {n['tear_torn']} of the "
                f"{n['frames']} frames. In the second column the computer "
                "is told to hold each finished frame until the monitor's "
                "next beat. Nothing tears, but the frames waited "
                f"{n['vsync_wait']} ms in total, and what you see lags "
                "behind what you did. In the third column the monitor "
                "gives up its beat. It simply waits, and starts drawing "
                "when the frame arrives. Torn frames: zero. Time waited: "
                "zero. That is the whole idea of G-SYNC."
            ),
            plain=(
                f"{n['frames']} frames with uneven render times, between "
                f"{n['slow_fps']} and {n['fast_fps']} frames a second. On "
                "the fixed 360 Hz refresh with V-SYNC off, each frame is "
                "shown the moment it finishes, which is almost never the "
                f"start of a scan: {n['tear_torn']} of {n['frames']} frames "
                "tear. With V-SYNC on, each finished frame is held for the "
                f"next scan: no tears, but {n['vsync_wait']} ms of waiting "
                f"in total and up to {n['vsync_worst']} ms for one frame, "
                "which is added delay between input and picture. With "
                "variable refresh the display starts its scan when the "
                "frame arrives. Every one of these frames lands inside the "
                "panel's range, so nothing tears and nothing waits."
            ),
            standard=(
                f"{n['frames']} frames with uneven render times between "
                f"{n['slow_fps']} and {n['fast_fps']} frames a second, all "
                "inside the panel's 48 to 360 Hz range. On a fixed 360 Hz "
                "refresh with V-SYNC off, a finished frame is switched in "
                "at once; the scan under way shows the old frame above the "
                f"switch and the new one below. {n['tear_torn']} of "
                f"{n['frames']} frames tear. With V-SYNC on, a finished "
                "frame is held until the next scan starts and the GPU "
                f"waits with it: 0 tears, {n['vsync_wait']} ms waited in "
                f"total, {n['vsync_worst']} ms at worst, and the batch "
                f"takes {n['vsync_extra']} ms longer. With variable "
                "refresh the display waits for the GPU and starts each "
                "scan when the frame arrives: 0 torn frames and 0 ms "
                "waited, computed from the same model as the other two. "
                "On a 60 Hz display the same wait would be up to 16.7 ms "
                "a frame. Render times are illustrative."
            ),
            technical=(
                f"{n['frames']} frames, {n['slow_fps']} to {n['fast_fps']} "
                "fps, all in band (200 <= interval <= 1500 ticks). Fixed "
                f"360 Hz, V-SYNC off: {n['tear_torn']} torn (completion "
                "mod 200 != 0). V-SYNC on: wait = ceil-to-scan minus "
                f"completion, total {n['vsync_wait']} ms, worst "
                f"{n['vsync_worst']} ms, GPU blocked, {n['vsync_repeats']} "
                "repeat scans. Variable: scan start = arrival; tornFrames "
                "= 0, msWaitedForRefresh = 0, 0 repeats. Ledger: elapsed = "
                "render + wait on each path."
            ),
            expert=(
                f"In-range jitter. Fixed: {n['tear_torn']} tears or "
                f"{n['vsync_wait']} ms waited. VRR: 0 / 0."
            ),
        )
    if phase == "low":
        return "Below the floor — the display repeats frames", L(
            novice=(
                f"A heavy scene: these {n['frames']} frames take 23 to 40 "
                "ms each. Now the waiting monitor meets a limit of its "
                "own. A liquid-crystal screen cannot hold a picture "
                "indefinitely; if it is not redrawn often enough the "
                "picture fades and flickers. This twin's panel must be "
                "redrawn at least 48 times a second (an illustrative "
                "figure), so it can wait at most 20.8 ms. When a frame "
                "takes longer than that, the monitor stops waiting and "
                "draws the previous frame again, and then goes back to "
                "waiting. This is called low framerate compensation. It "
                f"happened {n['var_repeats']} times here. It is not free. "
                "A redraw takes 2.78 ms and cannot be interrupted, so the "
                "monitor guesses when the next frame will come and tries "
                "to keep its redraws clear of that moment. "
                f"{n['collision_words']} This is the honest edge of the "
                "idea: the display waits for the GPU, but only for so "
                "long. Two things about real monitors belong here. The "
                "48 is this twin's figure, not a published one: a "
                "reviewer, TFTCentral, reports that the January 2026 "
                "monitors accept frames from 360 a second down to 1 a "
                "second, and nobody has published how often the screen "
                "inside is really redrawn. And when PC Perspective "
                "measured an early G-SYNC monitor in 2015, the redraws "
                "were spaced evenly between frames, as here, but there "
                "were more of them than this twin's rule would make."
            ),
            plain=(
                f"{n['frames']} slow frames, between {n['slow_fps']} and "
                f"{n['fast_fps']} frames a second. That is below the "
                "panel's minimum refresh rate, 48 Hz in this twin "
                "(illustrative): the panel cannot be left more than 20.8 "
                "ms without a scan. So the display cannot simply wait. It "
                "scans the previous frame again, which is called low "
                "framerate compensation (LFC), and places those repeat "
                "scans where it expects them to be out of the way of the "
                f"next frame. It made {n['var_repeats']} repeat scans. "
                f"{n['collision_words']} The fixed-refresh display still "
                f"tears {n['tear_torn']} frames or waits "
                f"{n['vsync_wait']} ms. This step stays on screen longest: "
                "it is the limit of the idea. The 48 Hz is the twin's own "
                "figure. TFTCentral reports that the January 2026 Pulsar "
                "monitors offer the driver a range of 1 to 360 Hz since "
                "firmware 1.1.4; how long the panel inside is really left "
                "between scans is not published. PC Perspective's 2015 "
                "measurements of a G-SYNC module show evenly spaced "
                "repeats, as here, but more of them than this rule makes."
            ),
            standard=(
                f"{n['frames']} frames between {n['slow_fps']} and "
                f"{n['fast_fps']} frames a second, slower than the panel's "
                "minimum refresh. A liquid-crystal panel has to be "
                "rescanned within a hold time or its picture drifts; the "
                "twin uses 48 Hz, 1,500 ticks, as an illustrative floor. "
                "Below it the display cannot wait any longer and re-scans "
                "the previous frame: low framerate compensation (LFC). "
                "The twin's LFC takes the last frame interval as its "
                "guess for the next, and spaces repeats at that interval "
                "divided by the smallest whole number that fits the "
                f"range. It made {n['var_repeats']} repeat scans. A scan "
                "cannot be interrupted, so a frame that arrives during a "
                f"repeat waits for it. {n['collision_words']} That wait is "
                "counted outside the hero counters, which cover frames "
                "inside the range and still read zero. The fixed display "
                f"tears {n['tear_torn']} of these frames or waits "
                f"{n['vsync_wait']} ms. What is documented differs from "
                "this model in two ways. First, the range: NVIDIA says "
                "its processor-based G-SYNC displays work from 1 Hz, and "
                "TFTCentral reports that the January 2026 Pulsar monitors "
                "have offered the driver 1 to 360 Hz since firmware 1.1.4, "
                "with LFC 'not used at any frame rate any more' (on the "
                "launch firmware it was 75 to 360 Hz with LFC below). "
                "The driver therefore never sees a floor on these "
                "monitors; how long the panel is left between scans "
                "inside them is not published, and the 48 Hz hold limit "
                "is the twin's. Second, the rule: PC Perspective measured "
                "a module-based G-SYNC monitor in 2015 and found the "
                "module itself re-scanning the panel, with repeats "
                "centred between incoming frames, as here, but doubling "
                "from about 37 frames a second and, on a 30 to 144 Hz "
                "monitor, drawing a 14 frames-a-second frame four times "
                "where three would fit. That is more repeats than the "
                "smallest whole number this twin uses."
            ),
            technical=(
                f"{n['frames']} frames, {n['slow_fps']} to {n['fast_fps']} "
                "fps: interval > hold (1,500 ticks, 48 Hz, illustrative). "
                "LFC: predicted = previous flip interval; if predicted > "
                "hold, repeat spacing = predicted // ceil(predicted / "
                "hold), else a forced repeat at hold. Variable path: "
                f"{n['var_repeats']} repeat scans, {n['collisions_txt']}, "
                f"{n['var_wait']} ms waited (bounded by one "
                "scan, 2.78 ms, per frame). Scan intervals stay within "
                "200 to 1,500 ticks. In-range hero counters unchanged at "
                f"0. Fixed: {n['tear_torn']} torn or {n['vsync_wait']} ms. "
                "Longest dwell. Documented, and different: the Pulsar "
                "monitors report 1 to 360 Hz to the driver since firmware "
                "1.1.4, no driver LFC (TFTCentral); panel hold time "
                "unpublished. The 2015 module (PC Perspective, measured) "
                "centred its repeats but multiplied early: x2 from about "
                "37 fps, x4 at 14 fps on a 30 to 144 Hz monitor."
            ),
            expert=(
                f"Below floor: LFC, {n['var_repeats']} repeats, "
                f"{n['collisions_txt']}, {n['var_wait']} ms. "
                "In-range counters still 0. Floor and rule illustrative; "
                "shipped range is 1 to 360 Hz (TFTCentral)."
            ),
        )
    if phase == "ceiling":
        return "Above the ceiling — the old trade returns", L(
            novice=(
                f"An easy scene: these {n['frames']} frames take about 2 "
                "ms each, faster than the monitor can draw. A scan takes "
                "2.78 ms and cannot be hurried, so each new frame arrives "
                "while the monitor is still drawing the one before. The "
                "monitor cannot wait for the GPU now, because the GPU is "
                "the one that is early. So the old choice comes back. "
                "Either the finished frame waits until the scan ends, or "
                "it is shown at once and tears. A setting in the graphics "
                "driver picks which. This trace uses waiting: the "
                f"{n['frames']} frames waited {n['var_wait']} ms in total, "
                "exactly as much as on the fixed display with V-SYNC on, "
                "because above the ceiling the two are the same thing. "
                "People who care about delay avoid this by capping the "
                "game's frame rate a little below 360, so that every "
                "frame arrives after the scan has finished."
            ),
            plain=(
                f"{n['frames']} fast frames, between {n['slow_fps']} and "
                f"{n['fast_fps']} frames a second, above the panel's 360 "
                "Hz maximum. A scan takes 2.78 ms, so each frame arrives "
                "while the previous scan is still under way and the "
                "display has nothing to wait for. The fixed-refresh trade "
                "returns: the frame waits for the scan to finish (V-SYNC "
                "on in the driver) or is switched in mid-scan and tears "
                "(V-SYNC off). This trace uses V-SYNC on: "
                f"{n['var_wait']} ms waited, the same as the fixed display "
                f"with V-SYNC on. With it off, these {n['mid_scan']} "
                "frames would tear. A frame-rate cap just below the "
                "maximum keeps a game out of this region."
            ),
            standard=(
                f"{n['frames']} frames between {n['slow_fps']} and "
                f"{n['fast_fps']} frames a second, faster than the panel's "
                "360 Hz ceiling. A scan takes 200 ticks and cannot be "
                "shortened, so every frame here arrives while a scan is "
                "under way. The display cannot wait for a GPU that is "
                "early, and the fixed-refresh trade returns. With V-SYNC "
                "on in the driver the frame waits for the scan to end: "
                f"{n['var_wait']} ms in this step, tick for tick what the "
                f"fixed display with V-SYNC on waits ({n['vsync_wait']} "
                "ms), because above the ceiling variable refresh is fixed "
                "refresh at the maximum rate. With V-SYNC off the frame "
                f"is switched in mid-scan, and all {n['mid_scan']} would "
                "tear. These waits are counted outside the hero counters, "
                "which cover frames inside the range and still read zero. "
                "The usual remedy is a frame-rate cap a few frames a "
                "second under the ceiling."
            ),
            technical=(
                f"{n['frames']} frames, {n['slow_fps']} to {n['fast_fps']} "
                "fps: render < scan (200 ticks). Arrival precedes "
                "last_scan + 200, so flip = last_scan + 200. Variable "
                f"path, V-SYNC on at the ceiling: {n['var_wait']} ms "
                f"waited = fixed V-SYNC on ({n['vsync_wait']} ms). V-SYNC "
                f"off: {n['mid_scan']} mid-scan arrivals would tear. Fixed "
                f"V-SYNC off: {n['tear_torn']} torn. In-range hero "
                "counters unchanged at 0."
            ),
            expert=(
                f"Above ceiling: VRR degenerates to V-SYNC at 360 Hz, "
                f"{n['var_wait']} ms, or {n['mid_scan']} tears. Cap fps."
            ),
        )
    return "G-SYNC Pulsar — the backlight follows the frame", L(
        novice=(
            f"Back to ordinary play: {n['frames']} uneven frames, all "
            "inside the monitor's range, so again nothing tears and "
            "nothing waits. This step adds the newest part of G-SYNC, "
            "called Pulsar, which went on sale in January 2026. A "
            "liquid-crystal screen has a lamp behind it, the backlight, "
            "that is normally on all the time. Because each frame stays "
            "lit until the next one, your eye smears anything that moves. "
            "Pulsar keeps the backlight dark for most of each frame and "
            "flashes it briefly, for a quarter of the frame time, once "
            "the frame has been drawn. Moving things look much sharper. "
            "Flashing a lamp to a steady beat is easy. Here the beat "
            "changes with every frame, and the flash has to follow it "
            "without the brightness seeming to waver. In this step the "
            f"backlight was on for {n['strobe_on']} ms out of "
            f"{n['strobe_span']} ms, exactly one quarter. NVIDIA says "
            "Pulsar works from 90 frames a second upward by default; "
            "the reviewer TFTCentral reports that it switches off below "
            "that so the flashing is not seen as flicker."
        ),
        plain=(
            f"{n['frames']} uneven frames between {n['slow_fps']} and "
            f"{n['fast_fps']} frames a second, inside the range: 0 torn, "
            "0 ms waited, as before. This step turns on G-SYNC Pulsar, "
            "shipping since January 2026. Instead of staying lit, the "
            "backlight pulses once per frame for a quarter of the frame "
            "time, which cuts the smear the eye adds to moving objects "
            "on a display that holds each frame. The pulse has to follow "
            "a frame time that changes every frame. Here the backlight "
            f"was on for {n['strobe_on']} ms of {n['strobe_span']} ms, "
            "one quarter. NVIDIA's default is that Pulsar works from 90 "
            "frames a second to the monitor's maximum, so the slow "
            "frames of the earlier step would not have been strobed."
        ),
        standard=(
            f"{n['frames']} uneven frames between {n['slow_fps']} and "
            f"{n['fast_fps']} frames a second, inside the range again: 0 "
            "torn, 0 ms waited. This step enables G-SYNC Pulsar, the "
            "current addition to G-SYNC, on sale since 7 January 2026 in "
            "four 27-inch 2560 x 1440, 360 Hz monitors. A display that "
            "holds each frame until the next is blurred by the eye's own "
            "tracking; strobing the backlight shortens the time each "
            "frame is visible. Strobing at a fixed rate is old. Pulsar "
            "strobes at a rate that changes with every frame: NVIDIA "
            "describes a pulse lasting 25% of the frame time, fired "
            "section by section down the backlight before the next "
            f"scan. In this step the backlight is on for {n['strobe_on']} "
            f"ms of {n['strobe_span']} ms, exactly a quarter, and all "
            f"{n['strobed']} scans are strobed. By default Pulsar works "
            "from 90 frames a second to the maximum, so the frames of "
            "the below-floor step would not qualify. The 'over 1,000 Hz "
            "effective motion clarity' figure is NVIDIA's claim. The "
            "twin treats each pulse as a quarter of the interval just "
            "measured, which is a simplification."
        ),
        technical=(
            f"{n['frames']} frames, {n['slow_fps']} to {n['fast_fps']} "
            "fps, all in band and all within the Pulsar window (200 to "
            "800 ticks, i.e. 360 down to 90 fps, NVIDIA default). "
            f"Variable path: 0 torn, 0 waited, 0 repeats. {n['strobed']} "
            "strobed scans; backlight on = interval / 4 per scan, "
            f"{n['strobe_on']} of {n['strobe_span']} ms; 4 x on-ticks = "
            "strobed ticks exactly. Rolling-scan sections and the "
            "brightness compensation NVIDIA describes are not modelled."
        ),
        expert=(
            f"In range + Pulsar: 0 / 0; {n['strobed']} strobed scans, "
            "25% duty, 90 fps floor (NVIDIA default)."
        ),
    )


# --- the trace --------------------------------------------------------------------

_CYCLE_COST = {
    "idle": 1, "matched": 2, "uneven": 3, "low": 5, "ceiling": 2, "pulsar": 3,
}

_ACTIVE = {
    "idle": [],
    "matched": CHAIN,
    "uneven": CHAIN,
    "low": CHAIN + ["policy"],
    "ceiling": CHAIN + ["policy"],
    "pulsar": CHAIN + ["backlight"],
}


def simulate() -> list[FramesState]:
    """The full trace: one state per batch of frames."""
    return build_trace(PHASE_FRAMES, _describe, _ACTIVE, _CYCLE_COST, PULSAR_PHASES)


def build_trace(
    phase_frames: list[tuple[str, list[int]]],
    describe,
    active: dict[str, list[str]],
    cycle_cost: dict[str, int],
    pulsar_phases: tuple[str, ...] = (),
) -> list[FramesState]:
    """One state per batch of frames, for any list of batches. ``simulate``
    runs it over the twin's own 68 frames; a scenario (``scenarios.py``)
    runs the same arithmetic over a different list with its own prose."""
    from .blur import blur_px, phase_blur  # blur reads this module's constants
    all_frames: list[int] = [d for _, frames in phase_frames for d in frames]
    tearing = present_tearing(all_frames)
    vsync = present_vsync(all_frames)
    variable, _scans = present_variable(all_frames)

    # Which frame belongs to which phase.
    phase_of: list[str] = [p for p, frames in phase_frames for _ in frames]

    # Backlight ledger, frame by frame, on the variable-refresh path.
    strobed_flags = [
        phase_of[i] in pulsar_phases and strobes(r["interval"])
        for i, r in enumerate(variable)
    ]

    states: list[FramesState] = []
    start = 0
    prev_elapsed = 0
    for step, (phase, frames) in enumerate(phase_frames):
        end = start + len(frames)
        upto = variable[:end]
        here = variable[start:end]

        in_range = [r for r in upto if r["band"] == "in"]
        outside = [r for r in upto if r["band"] != "in"]

        strobed_ticks = sum(
            r["interval"] for r, s in zip(upto, strobed_flags[:end]) if s
        )
        steady_ticks = sum(
            r["interval"] for r, s in zip(upto, strobed_flags[:end]) if not s
        )
        step_strobed = sum(
            r["interval"] for r, s in zip(here, strobed_flags[start:end]) if s
        )

        f_tear = _totals(tearing, all_frames, start, end, with_scans=False)
        f_vsync = _totals(vsync, all_frames, start, end, with_scans=True)
        f_var = _totals(variable, all_frames, start, end, with_scans=True)

        collisions_here = sum(1 for r in here if r["collided"])
        collision_wait = sum(r["wait"] for r in here if r["collided"])
        if collisions_here:
            collision_words = (
                f"The guess is not always right: {_plural(collisions_here, 'frame')} "
                f"arrived while a repeat scan was under way and waited "
                f"{ms(collision_wait)} ms for it to finish."
            )
        else:
            collision_words = "No frame arrived during a repeat scan."

        numbers = dict(
            frames=len(frames),
            slow_fps=fps(max(frames)) if frames else 0,
            fast_fps=fps(min(frames)) if frames else 0,
            tear_torn=f_tear.step_torn_frames,
            vsync_wait=f_vsync.step_ms_waited,
            vsync_worst=f_vsync.step_worst_wait_ms,
            vsync_repeats=sum(r["repeats"] for r in vsync[start:end]),
            vsync_extra=ms(
                (vsync[end - 1]["flip"] - (vsync[start - 1]["flip"] if start else 0))
                - sum(frames)
            ) if frames else 0,
            var_wait=f_var.step_ms_waited,
            var_repeats=sum(r["repeats"] for r in here),
            collisions=collisions_here,
            collisions_txt=_plural(collisions_here, "collision"),
            collision_words=collision_words,
            mid_scan=sum(1 for r in here if r["wait"] > 0),
            strobed=sum(1 for s in strobed_flags[start:end] if s),
            strobe_on=ms(step_strobed // PULSE_DIVISOR),
            strobe_span=ms(step_strobed),
        )
        label, description = describe(phase, numbers)

        records = [
            FrameRecord(
                index=i,
                render_ticks=all_frames[i],
                render_ms=ms(all_frames[i]),
                band=variable[i]["band"],
                tear_fraction=(
                    round(tearing[i]["tear_fraction"], 4)
                    if tearing[i]["tear_fraction"] is not None else None
                ),
                vsync_wait_ticks=vsync[i]["wait"],
                variable_wait_ticks=variable[i]["wait"],
                variable_repeats=variable[i]["repeats"],
                variable_interval_ticks=variable[i]["interval"],
                strobed=strobed_flags[i],
                blur_px=round(blur_px(variable[i]["interval"], strobed_flags[i]), 3),
                held_blur_px=round(blur_px(variable[i]["interval"], False), 3),
            )
            for i in range(start, end)
        ]
        step_blur, step_held_blur = phase_blur(records)

        states.append(FramesState(
            step=step,
            phase=phase,
            label=label,
            description=description,
            active_regions=list(active[phase]),
            frames_rendered=end,
            step_frames=len(frames),
            step_slowest_fps=numbers["slow_fps"],
            step_fastest_fps=numbers["fast_fps"],
            frames_in_range=len(in_range),
            frames_below_range=sum(1 for r in upto if r["band"] == "below"),
            frames_above_range=sum(1 for r in upto if r["band"] == "above"),
            torn_frames=sum(1 for r in in_range if r["torn"]),
            ms_waited_for_refresh=ms(sum(r["wait"] for r in in_range)),
            fixed_tearing=f_tear,
            fixed_vsync=f_vsync,
            variable=f_var,
            repeated_scans=sum(r["repeats"] for r in upto),
            repeat_collisions=sum(1 for r in upto if r["collided"]),
            ms_waited_outside_range=ms(sum(r["wait"] for r in outside)),
            torn_frames_if_ceiling_tears=sum(1 for r in upto if r["wait"] > 0),
            pulsar_enabled=phase in pulsar_phases,
            strobed_scans=sum(1 for s in strobed_flags[:end] if s),
            strobed_ticks=strobed_ticks,
            backlight_on_ticks=steady_ticks + strobed_ticks // PULSE_DIVISOR,
            frames=records,
            blur_px=round(step_blur, 4),
            held_blur_px=round(step_held_blur, 4),
            elapsed_ms=f_var.elapsed_ms,
            duration_ms=ms(f_var.elapsed_ticks - prev_elapsed),
            cycle_cost=cycle_cost[phase],
        ))
        prev_elapsed = f_var.elapsed_ticks
        start = end
    return states


# --- a reader's scenario (future_enhancements/27) -----------------------------
#
# Everything above plays one fixed panel and one fixed frame list. The
# functions below run the same three presentations for a panel range, a
# frame-rate cap and a frame list the reader chose (``models.Scenario``). The
# prose is keyed to the phase, never to a number: every count the reader sees
# is a field of the step. ``simulate()`` and ``build_trace`` are untouched.

from .models import RunSummary, Scenario  # noqa: E402

_RUN_LISTS: list[tuple[str, str, list[int]]] = [
    ("matched", "matched_frames", MATCHED),
    ("uneven", "uneven_frames", UNEVEN),
    ("low", "low_frames", LOW),
    ("ceiling", "fast_frames", CEILING),
    ("pulsar", "pulsar_frames", PULSAR),
]


def scenario_scan_ticks(sc: Scenario) -> int:
    """One scan at the scenario panel's maximum rate."""
    return TICKS_PER_SECOND // sc.max_refresh_hz


def scenario_hold_ticks(sc: Scenario) -> int:
    """Longest the scenario's panel may go between scan starts."""
    return TICKS_PER_SECOND // sc.min_refresh_hz


def scenario_phase_frames(sc: Scenario) -> list[tuple[str, list[int]]]:
    """The batches the scenario's GPU produces. A frame-rate cap makes a
    frame that would finish sooner take exactly one cap period."""
    floor = TICKS_PER_SECOND // sc.frame_cap_fps if sc.frame_cap_fps else 0
    out: list[tuple[str, list[int]]] = [("idle", [])]
    for phase, field, frames in _RUN_LISTS:
        count = getattr(sc, field)
        if count:
            out.append((phase, [max(d, floor) for d in frames[:count]]))
    return out


def _scenario_band(render_ticks: int, repeating: bool, scan: int, hold: int) -> str:
    if render_ticks < scan:
        return "above"
    if render_ticks > hold or repeating:
        return "below"
    return "in"


def _scenario_variable(sc: Scenario, frames: list[int]) -> tuple[list[dict], list[int]]:
    """``present_variable`` for the scenario's panel, with each frame's band
    read against that panel's own range."""
    scan, hold = scenario_scan_ticks(sc), scenario_hold_ticks(sc)
    records, scans = present_variable(frames, scan, hold)
    predicted = scan
    for d, r in zip(frames, records):
        r["band"] = _scenario_band(d, predicted > hold, scan, hold)
        predicted = r["interval"]
    return records, scans


# One label and one description per phase. No numbers: the counters carry them.
_RUN_STEPS: dict[str, tuple[str, str]] = {
    "idle": (
        "The desktop: no game frames yet",
        L(
            standard=(
                "Nothing is being rendered. The panel has the refresh range "
                "you gave it, and the frame list is the one you chose. The "
                "same frames will be presented three ways: on a fixed "
                "refresh with V-SYNC off, on a fixed refresh with V-SYNC "
                "on, and with variable refresh. Every counter starts at "
                "zero."
            ),
            novice=(
                "No game is running yet. The monitor has the slowest and "
                "fastest redraw rates you picked, and the game will produce "
                "the frames you chose. The page shows those same frames "
                "handled three ways: a monitor on a fixed beat that shows "
                "each frame at once, a monitor on a fixed beat that makes "
                "each frame wait for the next beat, and a monitor that "
                "waits for the game. All the counters start at zero."
            ),
            expert="Idle. Your range, your cap, your frame list; three presentations of one list.",
        ),
    ),
    "matched": (
        "Evenly paced frames",
        L(
            standard=(
                "These frames all take the same time. Read the in-range "
                "count: if the frame time sits between one scan at the "
                "panel's maximum and the panel's hold limit, the display "
                "starts each scan when the frame arrives and nothing waits "
                "or tears."
            ),
            novice=(
                "The game is producing frames at a perfectly steady pace. "
                "Look at how many of them count as in range. A frame is in "
                "range when it takes longer than one redraw at the "
                "monitor's fastest rate, and no longer than the monitor "
                "can safely go without redrawing. For those frames the "
                "monitor simply waits for the game, so nothing is cut in "
                "two and nothing is kept waiting."
            ),
            expert="Even pacing. In range means scan time ≤ frame time ≤ hold limit: no wait, no tear.",
        ),
    ),
    "uneven": (
        "Uneven frames",
        L(
            standard=(
                "The frame times now vary from one frame to the next. "
                "Compare the three lanes: the fixed refresh tears these "
                "frames or makes them wait, and variable refresh does "
                "neither for every frame that is inside the range you set. "
                "A frame faster than the panel's maximum is counted above "
                "the range."
            ),
            novice=(
                "Now each frame takes a different amount of time, as in a "
                "real game. Compare the three rows of the picture. A "
                "monitor on a fixed beat either shows a frame in two "
                "pieces or holds it back until the next beat. The monitor "
                "that waits for the game does neither, as long as the "
                "frame is inside the range you chose. Frames that come "
                "faster than the monitor can redraw are counted "
                "separately."
            ),
            expert="Uneven pacing. Fixed refresh tears or waits; VRR does neither inside your range.",
        ),
    ),
    "low": (
        "Slow frames",
        L(
            standard=(
                "These frames take a long time. A frame slower than the "
                "panel's hold limit is below the range: the display cannot "
                "wait for it, so it scans the previous frame again. Read "
                "the repeated scans, and the collisions, where a new frame "
                "arrived while a repeat was under way and had to wait."
            ),
            novice=(
                "The game has slowed down. If a frame takes longer than "
                "the monitor can go without redrawing, the monitor gives "
                "up waiting and shows the previous frame again to keep the "
                "picture alive. The telemetry counts those repeats. "
                "Sometimes the new frame turns up in the middle of a "
                "repeat and has to wait for it to finish. That is counted "
                "as a collision."
            ),
            expert="Slow frames. Below the hold limit the panel re-scans; a frame landing mid-repeat waits.",
        ),
    ),
    "ceiling": (
        "Fast frames",
        L(
            standard=(
                "These frames finish quickly. A frame faster than one scan "
                "at the panel's maximum arrives while a scan is under way, "
                "and must wait for it or tear. Read the wait outside the "
                "range. A frame-rate cap at or under the maximum keeps the "
                "GPU from finishing a frame the display cannot start."
            ),
            novice=(
                "The game is now producing frames very quickly. If a frame "
                "is ready before the monitor has finished drawing the last "
                "one, it has to wait, or be shown in two pieces. The "
                "telemetry adds up that waiting. A frame-rate cap tells "
                "the game not to go faster than a set speed, so that no "
                "frame is ready before the monitor is."
            ),
            expert="Fast frames. Above the ceiling a frame lands mid-scan: wait or tear. A cap removes it.",
        ),
    ),
    "pulsar": (
        "Frames with the backlight strobing",
        L(
            standard=(
                "The backlight pulses once per frame for these frames, "
                "when the frame rate is inside the strobing band. Read the "
                "strobed scans against the frames in this step: a frame "
                "outside that band is lit steadily instead."
            ),
            novice=(
                "For these frames the light behind the screen flashes once "
                "for each frame instead of staying on, which makes moving "
                "things look sharper. It only does that while frames "
                "arrive fast enough and no faster than the monitor can "
                "redraw. The telemetry counts how many redraws were lit "
                "with a flash."
            ),
            expert="Strobe per frame inside the strobing band; outside it the backlight is steady.",
        ),
    ),
}


def simulate_scenario(sc: Scenario) -> list[FramesState]:
    """A reader's scenario: one state per batch of frames. Pure and
    deterministic. The arithmetic is ``build_trace``'s, run for the
    scenario's own panel."""
    from .blur import blur_px, phase_blur  # blur reads this module's constants

    phase_frames = scenario_phase_frames(sc)
    scan = scenario_scan_ticks(sc)
    all_frames = [d for _, frames in phase_frames for d in frames]
    tearing = present_tearing(all_frames, scan)
    vsync = present_vsync(all_frames, scan)
    variable, _scans = _scenario_variable(sc, all_frames)
    phase_of = [p for p, frames in phase_frames for _ in frames]
    strobed_flags = [
        phase_of[i] in PULSAR_PHASES and strobes(r["interval"], scan)
        for i, r in enumerate(variable)
    ]

    states: list[FramesState] = []
    start = 0
    prev_elapsed = 0
    for step, (phase, frames) in enumerate(phase_frames):
        end = start + len(frames)
        upto = variable[:end]
        in_range = [r for r in upto if r["band"] == "in"]
        outside = [r for r in upto if r["band"] != "in"]
        strobed_ticks = sum(r["interval"] for r, s in zip(upto, strobed_flags) if s)
        steady_ticks = sum(r["interval"] for r, s in zip(upto, strobed_flags) if not s)
        f_var = _totals(variable, all_frames, start, end, with_scans=True)
        label, description = _RUN_STEPS[phase]
        records = [
            FrameRecord(
                index=i,
                render_ticks=all_frames[i],
                render_ms=ms(all_frames[i]),
                band=variable[i]["band"],
                tear_fraction=(
                    round(tearing[i]["tear_fraction"], 4)
                    if tearing[i]["tear_fraction"] is not None else None
                ),
                vsync_wait_ticks=vsync[i]["wait"],
                variable_wait_ticks=variable[i]["wait"],
                variable_repeats=variable[i]["repeats"],
                variable_interval_ticks=variable[i]["interval"],
                strobed=strobed_flags[i],
                blur_px=round(blur_px(variable[i]["interval"], strobed_flags[i]), 3),
                held_blur_px=round(blur_px(variable[i]["interval"], False), 3),
            )
            for i in range(start, end)
        ]
        step_blur, step_held_blur = phase_blur(records)
        states.append(FramesState(
            step=step,
            phase=phase,
            label=label,
            description=description,
            active_regions=list(_ACTIVE[phase]),
            frames_rendered=end,
            step_frames=len(frames),
            step_slowest_fps=fps(max(frames)) if frames else 0,
            step_fastest_fps=fps(min(frames)) if frames else 0,
            frames_in_range=len(in_range),
            frames_below_range=sum(1 for r in upto if r["band"] == "below"),
            frames_above_range=sum(1 for r in upto if r["band"] == "above"),
            torn_frames=sum(1 for r in in_range if r["torn"]),
            ms_waited_for_refresh=ms(sum(r["wait"] for r in in_range)),
            fixed_tearing=_totals(tearing, all_frames, start, end, with_scans=False),
            fixed_vsync=_totals(vsync, all_frames, start, end, with_scans=True),
            variable=f_var,
            repeated_scans=sum(r["repeats"] for r in upto),
            repeat_collisions=sum(1 for r in upto if r["collided"]),
            ms_waited_outside_range=ms(sum(r["wait"] for r in outside)),
            torn_frames_if_ceiling_tears=sum(1 for r in upto if r["wait"] > 0),
            pulsar_enabled=phase in PULSAR_PHASES,
            strobed_scans=sum(1 for s in strobed_flags[:end] if s),
            strobed_ticks=strobed_ticks,
            backlight_on_ticks=steady_ticks + strobed_ticks // PULSE_DIVISOR,
            frames=records,
            blur_px=round(step_blur, 4),
            held_blur_px=round(step_held_blur, 4),
            elapsed_ms=f_var.elapsed_ms,
            duration_ms=ms(f_var.elapsed_ticks - prev_elapsed),
            cycle_cost=1,
        ))
        prev_elapsed = f_var.elapsed_ticks
        start = end
    return states


def scenario_summary(sc: Scenario) -> RunSummary:
    """The run's totals on the variable-refresh path, from the frame records."""
    all_frames = [d for _, frames in scenario_phase_frames(sc) for d in frames]
    scan = scenario_scan_ticks(sc)
    variable, _scans = _scenario_variable(sc, all_frames)
    tearing = present_tearing(all_frames, scan)
    vsync = present_vsync(all_frames, scan)
    trace = simulate_scenario(sc)
    elapsed = variable[-1]["flip"] if variable else 0
    return RunSummary(
        frames=len(all_frames),
        frames_in_range=sum(1 for r in variable if r["band"] == "in"),
        frames_below_range=sum(1 for r in variable if r["band"] == "below"),
        frames_above_range=sum(1 for r in variable if r["band"] == "above"),
        repeated_scans=sum(r["repeats"] for r in variable),
        repeat_collisions=sum(1 for r in variable if r["collided"]),
        ms_waited_outside_range=ms(sum(r["wait"] for r in variable)),
        worst_wait_ms=ms(max((r["wait"] for r in variable), default=0)),
        strobed_frames=trace[-1].strobed_scans,
        elapsed_ms=ms(elapsed),
        frames_per_second=(
            round(len(all_frames) * TICKS_PER_SECOND / elapsed, 1) if elapsed else 0.0
        ),
        fixed_torn_frames=sum(1 for r in tearing if r["torn"]),
        fixed_ms_waited=ms(sum(r["wait"] for r in vsync)),
        fastest_fps=fps(min(all_frames)) if all_frames else 0.0,
        slowest_fps=fps(max(all_frames)) if all_frames else 0.0,
    )


def scenario_fixed_refresh_table(sc: Scenario) -> list[dict]:
    """The scenario's frames on the fixed-refresh displays of the table. An
    empty frame list has no rows."""
    all_frames = [d for _, frames in scenario_phase_frames(sc) for d in frames]
    return fixed_refresh_table(all_frames) if all_frames else []
