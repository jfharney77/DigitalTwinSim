"""Scenario: a GPU that can outrun a G-SYNC display, with V-SYNC on (TI-030).

The same frame loop as ``engine.py`` with one more consumer in it. A display
with V-SYNC takes at most one frame per refresh period, so the loop is run
with that period, or the GPU's own time if longer, as the time between frames
being taken: ``max(gpu, period)``. The render stage still lasts the GPU's
time. Three lanes: V-SYNC on with no pacing, Reflex with its cap just under
the refresh rate, and Reflex with V-SYNC off.

Same purity rule as the engine (AST-checked in ``tests/test_ceiling.py``).

What is sourced and what is not. NVIDIA's system latency guide says that
with G-SYNC, keeping V-SYNC on while using Reflex "will automatically cap the
framerate below the refresh rate, preventing VSYNC backpressure", and that
this is slightly higher in latency than running uncapped with Reflex. It
gives no number for the cap. ``cap_fps`` is the formula the community uses,
an estimate. The stage times are the twin's, and so is the model of the
display as a queue in front of the GPU that holds one frame.
"""

from __future__ import annotations

from .engine import (
    STAGES,
    build_states,
    cpu_span,
    end_to_end,
    ledger,
    overlap_total,
    overlap_with_previous,
    stage_sum,
)
from .leveling import L
from .models import (
    CapRow,
    CeilingStudy,
    ClickState,
    ModeRow,
    ScenarioInfo,
    SourceLink,
    StageSpan,
)

CEILING_ID = "refresh-ceiling"

#: The display in the trace, Hz.
REFRESH_HZ = 240
#: The other displays in the table.
TABLE_REFRESH_HZ = (144, 165, 240, 360)

#: The cap rule, ``r - r*r / CAP_DIVISOR``, rounded to a whole frame rate.
#: Community-derived; NVIDIA publishes no formula. An estimate.
CAP_DIVISOR = 3600.0
CAP_RULE = "r - r*r/3600, rounded (community formula; an estimate, not NVIDIA's)"

#: A light scene on a fast GPU: the CPU side spans 3 ms, the GPU takes 3 ms.
CEILING_WORK = dict(sim=1.5, submit=1.5, driver=1.0, gpu=3.0)


def cap_fps(refresh_hz: float) -> int:
    """The frame rate Reflex is taken to hold under a V-SYNC ceiling."""
    return round(refresh_hz - refresh_hz * refresh_hz / CAP_DIVISOR)


def ceiling_ledger(
    mode: str,
    refresh_hz: float = REFRESH_HZ,
    vsync: bool = True,
    **work: float,
) -> dict:
    """``engine.ledger`` with the display in the loop. With V-SYNC on, frames
    are taken no faster than the refresh rate, and Reflex lowers that to its
    cap; with it off, the GPU sets the pace and the picture tears."""
    work = {**CEILING_WORK, **work}
    period = None
    if vsync:
        period = 1000.0 / (cap_fps(refresh_hz) if mode == "reflex" else refresh_hz)
    return ledger(mode, consumer=period, **work)


def _r(x: float) -> float:
    return round(x, 2)


def _rounded(model):
    """The model with its floats at two decimals: refresh periods are not
    multiples of anything a page should print."""
    update = {}
    for name, value in model:
        if isinstance(value, float):
            update[name] = _r(value)
        elif isinstance(value, list) and value and isinstance(value[0], StageSpan):
            update[name] = [_rounded(v) for v in value]
    return model.model_copy(update=update)


_LANES = [
    ("ceiling-off", "V-SYNC on, Reflex off", "off", True,
     "NVIDIA: V-SYNC causes back pressure from the display. One frame waits for the next refresh."),
    ("ceiling-reflex", "V-SYNC on, Reflex with its cap", "reflex", True,
     "NVIDIA: the frame rate is capped below the refresh rate, preventing that back pressure. The cap's value is an estimate."),
    ("ceiling-vsync-off", "V-SYNC off, Reflex on (tears)", "reflex", False,
     "Uncapped. NVIDIA: slightly lower latency than the capped setting, at the price of tearing above the refresh rate."),
]


def ceiling_mode_rows() -> list[ModeRow]:
    work = CEILING_WORK
    rows: list[ModeRow] = []
    baseline = 0.0
    for rid, label, mode, vsync, basis in _LANES:
        row = ceiling_ledger(mode, vsync=vsync)
        # Rounded before subtracting, so a saving is the difference of the
        # two figures on the page.
        total = _r(end_to_end(row))
        if mode == "off":
            baseline = total
        rows.append(
            _rounded(ModeRow(
                id=rid,
                label=label,
                bottleneck="display-bound",
                mode=mode,
                cpu_ms=cpu_span(work["sim"], work["submit"], work["driver"]),
                cpu_stage_sum_ms=work["sim"] + work["submit"] + work["driver"],
                gpu_ms=work["gpu"],
                frame_period_ms=row["_period"],
                frames_per_second=1000.0 / row["_period"],
                back_pressure_ms=row["_back_pressure"],
                queue_ms=row["_queue"],
                pacer_sleep_ms=row["_sleep"],
                end_to_end_ms=total,
                stage_sum_ms=stage_sum(row),
                overlap_ms=overlap_total(row),
                saved_ms=baseline - total,
                basis=basis,
                spans_ms=[
                    StageSpan(
                        stage=stage,
                        start_ms=row["_spans"][stage][0],
                        end_ms=row["_spans"][stage][1],
                        overlap_ms=overlap_with_previous(row, stage),
                    )
                    for stage in STAGES
                ],
            ))
        )
    return rows


def cap_row(refresh_hz: int, **work: float) -> CapRow:
    off = ceiling_ledger("off", refresh_hz, **work)
    on = ceiling_ledger("reflex", refresh_hz, **work)
    vsync_fps = 1000.0 / off["_period"]
    reflex_fps = 1000.0 / on["_period"]
    return _rounded(CapRow(
        refresh_hz=refresh_hz,
        cap_fps=cap_fps(refresh_hz),
        vsync_fps=vsync_fps,
        reflex_fps=reflex_fps,
        frames_given_up=vsync_fps - reflex_fps,
        wait_removed_ms=off["queue"] - on["queue"],
        saved_ms=_r(end_to_end(off)) - _r(end_to_end(on)),
    ))


def study() -> CeilingStudy:
    return CeilingStudy(
        refresh_hz=REFRESH_HZ,
        refresh_period_ms=_r(1000.0 / REFRESH_HZ),
        cap_fps=cap_fps(REFRESH_HZ),
        cap_rule=CAP_RULE,
        rows=[cap_row(r) for r in TABLE_REFRESH_HZ],
        summary=L(
            novice=(
                "Capping gives up a few pictures a second and removes a wait "
                "of several milliseconds, as long as the graphics chip can "
                "draw faster than the screen can show. The bottom row is the "
                "exception: this machine draws about 333 pictures a second, "
                "which is fewer than a 360 Hz screen takes, so nothing was "
                "waiting. The cap then costs pictures and saves no time."
            ),
            standard=(
                "Where the machine outruns the display, the cap trades a few "
                "frames a second for the whole wait at the hand-off. At "
                "360 Hz this machine makes about 333 frames a second, so the "
                "display never fills: Reflex's cap still applies and there is "
                "no wait for it to remove."
            ),
            expert=(
                "Outrunning the display: few fps for the whole hand-off wait. "
                "360 Hz row: ~333 fps never fills it; cap costs fps, saves nothing."
            ),
        ),
        model_note=L(
            novice=(
                "The cap numbers come from a rule of thumb that players "
                "worked out; NVIDIA says there is a cap but not what it is. "
                "The model also lets only one finished picture wait for the "
                "screen. A real game may let more wait, and then the cap "
                "would save more than shown."
            ),
            standard=(
                "The cap values are the community formula, an estimate: "
                "NVIDIA says the cap exists and gives no number. The model "
                "lets one frame wait for the display, ahead of the GPU; real "
                "swap chains can hold more, so read the saving as a floor."
            ),
            expert=(
                "Cap = community formula (estimate). One waiting frame, "
                "modelled ahead of the GPU; deeper swap chains save more."
            ),
        ),
        range_note=L(
            novice=(
                "The G-SYNC model has a lab about frame caps too. There the "
                "cap keeps pictures inside the range of speeds the screen can "
                "follow. Here it keeps them from waiting in line."
            ),
            standard=(
                "The G-SYNC twin's lab also caps the frame rate, to keep "
                "frames inside the variable-refresh range. This cap is for "
                "latency: it stops frames queuing at the range's top."
            ),
            expert="NvidiaGSync caps for the range; this caps for latency.",
        ),
    )


CEILING_INFO = ScenarioInfo(
    id=CEILING_ID,
    name="GPU outruns the display",
    summary=(
        "A G-SYNC display at 240 Hz with V-SYNC on, and a GPU fast enough to "
        "fill it. Frames wait for the display until Reflex caps the rate "
        "just under 240, which lowers the frame rate and the delay together."
    ),
    hero_metric="waiting in render queue",
    basis=(
        "Documented: NVIDIA says that with G-SYNC, V-SYNC plus Reflex caps "
        "the frame rate below the refresh rate and prevents the back "
        "pressure V-SYNC causes, and that running uncapped with Reflex is "
        "slightly lower in latency still. It gives no cap value: 224 at "
        "240 Hz is a community formula, an estimate. Stage times are "
        "illustrative, and the one-frame wait is this twin's model."
    ),
    sources=[
        SourceLink(
            label=(
                "NVIDIA — How To Reduce Lag: A Guide To Better System Latency "
                "(October 2020: G-SYNC, V-SYNC and Reflex cap the frame rate)"
            ),
            url="https://www.nvidia.com/en-us/geforce/guides/system-latency-optimization-guide/",
        )
    ],
)


def _steps() -> list[dict]:
    return [
        dict(
            phase="idle",
            stage=None,
            label="A fast GPU under a 240 Hz display, before the click",
            description=L(
                novice=(
                    "Now the graphics chip (the GPU) is quick: it draws a "
                    "picture in 3 thousandths of a second (milliseconds), and "
                    "the processor (the CPU) needs 3 as well. The screen can "
                    "only show 240 pictures a second, one every 4.17 "
                    "milliseconds, and V-SYNC, the setting that stops "
                    "tearing, makes finished pictures wait for it. NVIDIA "
                    "says Reflex then holds the game just under that limit. "
                    "The model uses 224 pictures a second, a rule of thumb "
                    "and not NVIDIA's number, so the CPU rests 1.46 "
                    "milliseconds before each frame. Without Reflex the game "
                    "shows 240 pictures a second: with it, 16 fewer. Nobody "
                    "has clicked yet."
                ),
                standard=(
                    "CPU span 3 ms (stages of 1.5, 1.5 and 1, overlapping), "
                    "GPU 3 ms: the machine could make 333 frames a second. "
                    "The G-SYNC display refreshes at most 240 times a second "
                    "and V-SYNC is on. Reflex caps the rate at 224 (the cap "
                    "is an estimate), sleeping 1.46 ms per frame; with Reflex "
                    "off the same machine runs at 240. So this time Reflex "
                    "lowers the frame rate, unlike the GPU-bound click. Both "
                    "clocks read zero."
                ),
                expert=(
                    "CPU 3 / GPU 3 ms, 240 Hz, V-SYNC on. Cap 224 (est.), "
                    "sleep 1.46; 224 vs 240 fps. Clocks 0."
                ),
            ),
            active_regions=["frame-pacer", "sim", "submit", "driver", "gpu",
                            "scanout", "panel"],
        ),
        dict(
            phase="peripheral",
            stage="peripheral",
            label="The switch closes, at the same speed as ever",
            description=L(
                novice=(
                    "The player presses the button. The mouse needs about "
                    "1.5 milliseconds to check the press and report it. "
                    "Nothing about the screen or Reflex changes this."
                ),
                standard=(
                    "The switch, the mouse's microcontroller and the USB poll "
                    "take 1.5 ms. The same in all three lanes."
                ),
                expert="Peripheral 1.5 ms, all lanes.",
            ),
            active_regions=["mouse"],
        ),
        dict(
            phase="sample",
            stage="sample",
            label="The capped game samples a little less often",
            description=L(
                novice=(
                    "The game looks at the mouse once per frame. With the cap "
                    "a frame starts every 4.46 milliseconds instead of 4.17, "
                    "so an average click waits 2.23 rather than 2.08. That is "
                    "the price of the cap, about 0.15 of a millisecond. The "
                    "CPU does its resting here, before it looks."
                ),
                standard=(
                    "Mean wait is half a frame: 2.23 ms at 224 frames a "
                    "second against 2.08 ms at 240. The cap costs 0.15 ms "
                    "here. Reflex's 1.46 ms sleep sits ahead of the sample."
                ),
                expert="Sample wait 2.23 vs 2.08 ms; sleep precedes it.",
            ),
            active_regions=["input-buffer", "frame-pacer"],
        ),
        dict(
            phase="simulate",
            stage="simulate",
            label="Simulation, a light scene",
            description=L(
                novice=(
                    "The game reads the click and works out what happens. "
                    "That takes 1.5 milliseconds in this light scene."
                ),
                standard=(
                    "The game samples the click and runs 1.5 ms of "
                    "simulation. Reflex does not speed up work."
                ),
                expert="Simulation 1.5 ms.",
            ),
            active_regions=["sim", "latency-markers"],
        ),
        dict(
            phase="submit",
            stage="submit",
            label="Render submission for a light frame",
            description=L(
                novice=(
                    "The game writes the drawing instructions, another 1.5 "
                    "milliseconds, starting half a millisecond before the "
                    "step before has finished."
                ),
                standard=(
                    "Render submission, 1.5 ms, overlapping simulation by "
                    "0.5 ms."
                ),
                expert="Submit 1.5 ms, 0.5 overlap.",
            ),
            active_regions=["submit", "latency-markers"],
        ),
        dict(
            phase="driver",
            stage="driver",
            label="Driver: the CPU's 3 ms are done",
            description=L(
                novice=(
                    "The graphics driver translates the instructions in 1 "
                    "millisecond, also starting early. The processor's part "
                    "has taken 3 milliseconds on the clock."
                ),
                standard=(
                    "The driver takes 1 ms, overlapping submission by 0.5 ms. "
                    "The CPU side spans 3 ms."
                ),
                expert="Driver 1 ms; CPU span 3 ms.",
            ),
            active_regions=["driver", "latency-markers"],
        ),
        dict(
            phase="queue",
            stage="queue",
            label="The wait V-SYNC builds, and the cap removes",
            description=L(
                novice=(
                    "With the cap, the screen is always ready for the next "
                    "picture, so this one goes straight through: no waiting. "
                    "Without Reflex the screen is the slow part. The finished "
                    "work is held 1.17 milliseconds at a full line and then "
                    "waits 4.17, one whole refresh, in it. That is 5.33 "
                    "milliseconds of doing nothing, on a machine whose "
                    "graphics chip is fast."
                ),
                standard=(
                    "Capped: 0 ms blocked, 0 ms queued. V-SYNC with no "
                    "pacing: 1.17 ms of back pressure, then 4.17 ms in the "
                    "queue, one refresh period, 5.33 ms in all. NVIDIA: "
                    "VSYNC causes back pressure from the display through the "
                    "whole system. The queue here is the display's doing, "
                    "not the GPU's; the model places the wait ahead of the "
                    "render."
                ),
                expert="Capped 0+0; unpaced 1.17 blocked + 4.17 queued.",
            ),
            active_regions=["driver", "gpu"],
        ),
        dict(
            phase="render",
            stage="render",
            label="GPU render, three milliseconds",
            description=L(
                novice=(
                    "The graphics chip draws the picture in 3 milliseconds, "
                    "the same with or without the cap."
                ),
                standard=(
                    "The GPU renders in 3 ms in every lane. The cap slows "
                    "how often it is asked, not how long it takes."
                ),
                expert="GPU 3 ms.",
            ),
            active_regions=["gpu", "latency-markers"],
        ),
        dict(
            phase="scanout",
            stage="scanout",
            label="Scanout without tearing",
            description=L(
                novice=(
                    "The picture is sent to the screen, about 2 milliseconds "
                    "to reach the middle. With V-SYNC on it arrives whole. "
                    "With V-SYNC off the chip would swap pictures partway "
                    "down the screen, which shows as a tear."
                ),
                standard=(
                    "About 2 ms to mid-screen. V-SYNC keeps the frame whole. "
                    "The third lane, V-SYNC off, runs past 240 frames a "
                    "second and tears."
                ),
                expert="Scanout 2 ms. V-SYNC off lane tears.",
            ),
            active_regions=["scanout", "panel"],
        ),
        dict(
            phase="photons",
            stage="photons",
            label="Photons: fewer frames, less delay",
            description=L(
                novice=(
                    "The screen changes its pixels. With Reflex and its cap "
                    "the click took 12.73 milliseconds; without, 18.42. The "
                    "game drew 16 fewer pictures a second and reacted 5.69 "
                    "milliseconds sooner. Turning V-SYNC off instead would "
                    "be a little quicker still, 12 milliseconds, but the "
                    "picture would tear. NVIDIA says the same: the capped "
                    "setting is slightly slower than running free with "
                    "Reflex."
                ),
                standard=(
                    "12.73 ms with the cap, 18.42 ms with V-SYNC and no "
                    "pacing: 5.69 ms saved for 16 frames a second (240 to "
                    "224). V-SYNC off with Reflex reads 12.0 ms and 333 "
                    "frames a second, and tears. NVIDIA says the capped "
                    "setting has slightly higher latency than running "
                    "uncapped with Reflex. The amounts are the twin's."
                ),
                expert=(
                    "12.73 vs 18.42 ms; 224 vs 240 fps. V-SYNC off + Reflex "
                    "12.0 ms, 333 fps, tears."
                ),
            ),
            active_regions=["mouse", "input-buffer", "sim", "submit", "driver",
                            "gpu", "scanout", "panel"],
        ),
    ]


def simulate_ceiling() -> list[ClickState]:
    """The capped click beside the V-SYNC click with no pacing."""
    states = build_states(
        _steps(), ceiling_ledger("reflex"), ceiling_ledger("off")
    )
    return [_rounded(s) for s in states]
