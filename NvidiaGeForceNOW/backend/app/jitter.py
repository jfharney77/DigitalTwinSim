"""The receiver's jitter buffer, sized from the path (DCI-140). Pure.

The engine holds every frame to a fixed slack, ``SLACK_US`` (16 ms, about two
frames at 120 fps): a frame is late when the bits queued ahead of it take
longer than that to drain. In the engine the arrival jitter the slack exists
to absorb is zero, so on a healthy path no frame is ever late. This module
adds the jitter.

Each frame's arrival is delayed by its queue wait ``q`` plus a random jitter
``J`` with an exponential tail of mean ``m``. It is late when ``q + J`` is
more than the slack ``s``::

    P(late) = exp(-(s - q) / m)    for q < s, else 1

and the slack that holds a late-frame target ``p`` is::

    s(p) = m * ln(1 / p),   rounded up to whole frame intervals 1 / fps.

Three things follow, and the tests hold them:

* today's two frames suit a clean wired path (about 2 ms of jitter: one late
  frame in 24.8 s) and not a busy Wi-Fi path (6 ms: 8.3 late a second); the
  Wi-Fi path needs five frames, which adds 25.7 ms to the round trip;
* the buffer is set in milliseconds by the network, not in frames by the
  display: at 360 fps the same jitter needs about three times the frames and
  nearly the same time;
* jitter and queueing share the slack: in the degrade step's reaction window
  the queue grows 6.25 ms a frame, and the three frames before it passes
  16 ms are late with probability ``exp(-(16 - 6.25 i) / m)``.

Every jitter figure here is an estimate: NVIDIA publishes no jitter figure
and no buffer size. The exponential tail is the optimistic case; real Wi-Fi
tails are heavier (bursts of retransmissions), and :func:`lognormal_slack`
shows what a lognormal tail of the same mean asks for.

No FastAPI, no IO, no timers, no ``random``: the seeded arrival series for
the adaptive estimator is a fixed linear congruential generator.
"""

from __future__ import annotations

import math

from .engine import (
    DISPLAY_US,
    FPS,
    SLACK_US,
    _steps,
    arithmetic,
    frame_bits,
    run,
)
from .leveling import L
from .models import (
    AdaptivePoint,
    DegradeTerm,
    JitterPath,
    JitterResponse,
    JitterRow,
    JitterState,
)

#: Mean arrival jitter by path, in microseconds. Estimates: NVIDIA publishes
#: none, and these are round figures for a clean wired home connection and a
#: busy shared Wi-Fi network.
PATHS: dict[str, int] = {"none": 0, "wired": 2_000, "wifi-busy": 6_000}
PATH_NAMES = {
    "none": "No jitter (the trace as it always was)",
    "wired": "Wired, clean (2 ms mean jitter, estimate)",
    "wifi-busy": "Wi-Fi, busy (6 ms mean jitter, estimate)",
}
#: The late-frame target the buffer is sized for: one frame in a thousand.
#: A choice, not a fact; players and clients trade late frames against delay
#: differently.
LATE_TARGET = 1e-3
#: The rows of the sizing table, in microseconds of mean jitter.
TABLE_MEANS = (1_000, 2_000, 4_000, 6_000)
#: The high frame rate the table compares against.
FPS_HIGH = 360
#: Shape of the heavier, lognormal tail shown beside the exponential one.
#: Estimate.
LOGNORMAL_SIGMA = 1.0

#: The online estimator: an exponentially weighted mean of the arrival
#: excess with gain 1/64, growing the buffer at once and shrinking it one
#: frame at a time, only after the estimate has asked for less on every frame
#: of a hold time. Both are this twin's choices. A larger gain follows a step
#: sooner and, because the buffer grows on every upward wobble, settles
#: further above what the path needs (1/16 reaches nine frames on the seeded
#: series below; 1/64 reaches seven and comes back to five and six).
ALPHA = 1 / 64
HOLD_FRAMES = 120  # one second at 120 fps
#: The seeded series: 2 ms of mean jitter for one second, then 6 ms for four.
SERIES_SEED = 140
SERIES_STEP_FRAME = 120
SERIES_FRAMES = 600
SERIES_SAMPLE_EVERY = 12


# ---- Closed forms -------------------------------------------------------------


def frame_interval_us(fps: int) -> float:
    return 1_000_000 / fps


def late_probability(q_us: float, slack_us: float, mean_jitter_us: float) -> float:
    """Probability a frame with queue wait ``q_us`` arrives after the slack."""
    if q_us >= slack_us:
        return 1.0
    if mean_jitter_us <= 0:
        return 0.0
    return math.exp(-(slack_us - q_us) / mean_jitter_us)


def slack_for(target: float, mean_jitter_us: float, fps: int = FPS) -> tuple[int, int]:
    """The slack that holds the late-frame ``target`` on a healthy queue,
    rounded up to whole frame intervals: ``(microseconds, frames)``."""
    exact = mean_jitter_us * math.log(1 / target)
    frames = max(1, math.ceil(exact * fps / 1_000_000 - 1e-9))
    return round(frames * frame_interval_us(fps)), frames


def expected_late(
    queue_waits_us: list[float], slack_us: float, mean_jitter_us: float
) -> float:
    """Expected late frames over a run: the sum of the per-frame
    probabilities. A frame the queue alone makes late counts 1."""
    return sum(late_probability(q, slack_us, mean_jitter_us) for q in queue_waits_us)


def inverse_normal_tail(p: float) -> float:
    """The z with P(Z > z) = p, by bisection on ``erfc``."""
    lo, hi = -10.0, 10.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if 0.5 * math.erfc(mid / math.sqrt(2)) > p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def lognormal_slack(target: float, mean_jitter_us: float, sigma: float = LOGNORMAL_SIGMA) -> int:
    """The slack a lognormal jitter of the same mean needs for ``target``
    (exact, not rounded to frames)."""
    mu = math.log(mean_jitter_us) - sigma * sigma / 2
    return round(math.exp(mu + sigma * inverse_normal_tail(target)))


def queue_waits_us(
    frames: list[int], capacity_bps: int, fps: int = FPS, backlog_bits: int = 0
) -> tuple[list[float], int]:
    """The wait ahead of each frame in the engine's queue (``run_queue``'s
    own loop), and the backlog left. A frame is queue-late exactly when its
    wait is more than the slack."""
    drain_per_frame = capacity_bps // fps
    waits: list[float] = []
    for bits in frames:
        waits.append(backlog_bits * 1_000_000 / capacity_bps)
        backlog_bits = max(0, backlog_bits + bits - drain_per_frame)
    return waits, backlog_bits


# ---- The adaptive buffer --------------------------------------------------------


def adaptive_slack(
    arrival_excess_us: list[float],
    target: float = LATE_TARGET,
    fps: int = FPS,
    alpha: float = ALPHA,
    hold_frames: int = HOLD_FRAMES,
    start_estimate_us: float = 0.0,
) -> list[tuple[float, int]]:
    """Size the buffer online from each frame's arrival excess over the
    minimum delay. Returns ``(estimate_us, slack_frames)`` per frame.

    The estimate is an exponentially weighted mean of the excess (for an
    exponential tail the excess's mean is the jitter's mean). The buffer
    grows at once when the estimate asks for more frames, and shrinks by one
    frame only after the estimate has asked for fewer on every frame of
    ``hold_frames``, so a spike does not make the buffer oscillate.
    """
    estimate = start_estimate_us
    frames = slack_for(target, estimate, fps)[1] if estimate > 0 else 1
    asked_less = 0
    out: list[tuple[float, int]] = []
    for x in arrival_excess_us:
        estimate += alpha * (x - estimate)
        want = slack_for(target, estimate, fps)[1] if estimate > 0 else 1
        if want > frames:
            frames = want
            asked_less = 0
        elif want < frames:
            asked_less += 1
            if asked_less >= hold_frames:
                frames -= 1
                asked_less = 0
        else:
            asked_less = 0
        out.append((estimate, frames))
    return out


def seeded_excess(
    seed: int = SERIES_SEED,
    frames: int = SERIES_FRAMES,
    step_frame: int = SERIES_STEP_FRAME,
    before_us: int = PATHS["wired"],
    after_us: int = PATHS["wifi-busy"],
) -> list[float]:
    """A deterministic arrival-excess series: exponential draws of mean
    ``before_us`` until ``step_frame``, then of mean ``after_us``. The
    uniforms come from a fixed linear congruential generator."""
    state = seed
    out: list[float] = []
    for i in range(frames):
        state = (1_103_515_245 * state + 12_345) % 2**31
        u = (state + 0.5) / 2**31
        mean = before_us if i < step_frame else after_us
        out.append(-mean * math.log(1 - u))
    return out


# ---- The table, the degrade window and the trace ------------------------------------


def table(target: float = LATE_TARGET) -> list[JitterRow]:
    rows = []
    for m in TABLE_MEANS:
        p = late_probability(0, SLACK_US, m)
        per_second = p * FPS
        s120, f120 = slack_for(target, m, FPS)
        s360, f360 = slack_for(target, m, FPS_HIGH)
        rows.append(
            JitterRow(
                mean_jitter_us=m,
                late_per_frame_at_today=p,
                late_per_second_at_today=per_second,
                seconds_between_late_at_today=1 / per_second,
                slack_exact_us=round(m * math.log(1 / target)),
                frames_120=f120,
                slack_120_us=s120,
                frames_360=f360,
                slack_360_us=s360,
                slack_lognormal_us=lognormal_slack(target, m),
            )
        )
    return rows


def _degrade_step() -> dict:
    return next(s for s in _steps() if s["phase"] == "degrade")


def degrade_window(slack_us: int = SLACK_US) -> list[DegradeTerm]:
    """The degrade step's reaction window, by path, at ``slack_us``."""
    s = _degrade_step()
    waits, _ = queue_waits_us(
        [frame_bits(s["bitrate"], FPS)] * s["frames"], s["capacity"]
    )
    queue_late = sum(1 for q in waits if q > slack_us)
    out = []
    for path in ("wired", "wifi-busy"):
        m = PATHS[path]
        total = expected_late(waits, slack_us, m)
        out.append(
            DegradeTerm(
                mean_jitter_us=m,
                queue_waits_us=[round(q) for q in waits],
                queue_late=queue_late,
                expected_from_jitter=total - queue_late,
            )
        )
    return out


def buffer_for(path: str, target: float = LATE_TARGET) -> tuple[int, int]:
    """The path's buffer ``(slack_us, extra_display_us)``. The no-jitter path
    keeps today's 16 ms. A buffer smaller than 16 ms adds nothing to the
    display stage (none of the offered paths needs one)."""
    m = PATHS[path]
    if m == 0:
        return SLACK_US, 0
    slack, _ = slack_for(target, m, FPS)
    return slack, max(0, slack - SLACK_US)


def path_trace(path: str = "none", target: float = LATE_TARGET) -> list[JitterState]:
    """The happy path with the path's buffer and jitter.

    The buffer replaces the 16 ms slack in the queue model, its excess over
    16 ms is added to the display stage (the buffer sits before the display,
    so the ledger still sums exactly), and each step carries the expected
    late frames jitter adds to the queue's count.
    """
    m = PATHS[path]
    slack, extra = buffer_for(path, target)
    steps = _steps()
    states = run(steps, slack_us=slack, display_us=DISPLAY_US + extra)
    backlog = 0
    from_jitter = 0.0
    out = []
    for s, st in zip(steps, states):
        if s["frames"]:
            fps = s.get("fps", FPS)
            waits, backlog = queue_waits_us(
                [frame_bits(s["bitrate"], fps)] * s["frames"],
                s["capacity"],
                fps=fps,
                backlog_bits=backlog,
            )
            inside = [q for q in waits if q <= slack]
            from_jitter += expected_late(inside, slack, m) if m else 0.0
        out.append(
            JitterState(
                **st.model_dump(),
                jitter_mean_us=m,
                jitter_buffer_us=slack,
                expected_late_frames=round(from_jitter, 3),
            )
        )
    return out


def path_info(path: str, target: float = LATE_TARGET) -> JitterPath:
    m = PATHS[path]
    slack, extra = buffer_for(path, target)
    frames = round(slack * FPS / 1_000_000)
    return JitterPath(
        id=path,
        name=PATH_NAMES[path],
        mean_jitter_us=m,
        slack_us=slack,
        slack_frames=frames,
        extra_display_us=extra,
        late_per_frame_at_today=late_probability(0, SLACK_US, m),
        basis=(
            "Today's fixed slack, with no jitter in the model."
            if m == 0
            else "Mean jitter is an estimate; the buffer is computed for one "
            "late frame in a thousand and rounded up to whole frames."
        ),
    )


NOTE = L(
    novice=(
        "A ping test reports the average delay. The buffer has to cover the "
        "slow arrivals, not the average ones. On a clean wired connection "
        "the stream's two frames of buffer are enough. On a busy Wi-Fi "
        "network it needs five, and every click then takes about 26 "
        "milliseconds longer to reach the screen. A faster screen does not "
        "help: at 360 frames a second the buffer needs more frames, and "
        "about the same number of milliseconds. All the jitter figures here "
        "are estimates; NVIDIA publishes none."
    ),
    standard=(
        "Ping is the mean; the buffer pays for the tail. The slack holding "
        "one late frame in a thousand is the mean jitter times ln 1000, "
        "rounded up to whole frames: two frames on a clean wired path, five "
        "on busy Wi-Fi, which adds 25.7 ms to the round trip. At 360 fps the "
        "same jitter needs about three times the frames and nearly the same "
        "milliseconds, so the high frame rate's gain is in render, encode "
        "and display, not in the buffer. Mean jitter by path, the late-frame "
        "target and the exponential tail are estimates; NVIDIA publishes no "
        "jitter figure or buffer size, and a heavier (lognormal) tail of the "
        "same mean needs a larger buffer."
    ),
    expert=(
        "slack = m_J ln(1/p), ceil to frames; exponential tail (optimistic). "
        "Wired 2 ms → 2 frames; busy Wi-Fi 6 ms → 5 frames, +25.7 ms. "
        "Jitter means are estimates."
    ),
)


def jitter_response(path: str = "none", target: float = LATE_TARGET) -> JitterResponse:
    slack, _ = buffer_for(path, target)
    series = seeded_excess()
    adaptive = adaptive_slack(series, target, start_estimate_us=PATHS["wired"])
    points = [
        AdaptivePoint(
            frame=i,
            true_mean_us=PATHS["wired"] if i < SERIES_STEP_FRAME else PATHS["wifi-busy"],
            estimate_us=round(est),
            slack_frames=frames,
            slack_us=round(frames * frame_interval_us(FPS)),
        )
        for i, (est, frames) in enumerate(adaptive)
        if i % SERIES_SAMPLE_EVERY == SERIES_SAMPLE_EVERY - 1
    ]
    return JitterResponse(
        path=path,
        target=target,
        fps=FPS,
        today_slack_us=SLACK_US,
        paths=[path_info(p, target) for p in PATHS],
        table=table(target),
        lognormal_sigma=LOGNORMAL_SIGMA,
        degrade_window=degrade_window(),
        adaptive=points,
        adaptive_alpha=ALPHA,
        adaptive_hold_frames=HOLD_FRAMES,
        note=NOTE,
        trace=path_trace(path, target),
        arithmetic=arithmetic().model_copy(update={"slack_us": slack}),
    )
