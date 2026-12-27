"""A rate controller for the stream on a path that changes (DCI-308). Pure.

The trace reacts to its one capacity drop by a script: twelve frames at
42 Mbit/s, then 18 Mbit/s, and it never comes back. That gives the 9 and 38
late frames the trace shows, and it is not a controller: nothing in it says
when to react, by how much, or how to return. This module is the controller
the trace implies, on the engine's own queue model:

* **Detect.** The receiver reports each frame's queue wait; the sender sees
  the report ``lag`` frames later. A report over the threshold is a drop.
* **Back off.** The report also carries the delivery rate; with a queue that
  is the path's capacity. The rate becomes ``backoff`` times it.
* **Climb.** A dwell after the last change, and only if the reports since
  have been quiet, the rate steps up by ``margin`` times a bound::

      bound = (slack - threshold) / ((lag + 2) frame intervals)

  A step that overshoots the capacity by no more than the bound is caught
  and undone before any frame waits longer than the slack. The two extra
  frame intervals are what sending whole frames costs; the catalog spec's
  continuous bound, (slack - threshold) / lag, is too large and does make
  late frames (``SPEC_RULE`` in :func:`sweep`). ``spec_ratecontrol.md`` has
  the argument and :func:`safe_margin` the margin it proves.

Everything is in integers (bits, microseconds, per cent, parts per million)
so the frontend's copy of the loop (``frontend/src/ratecontrol.ts``) and the
independent one in ``tools/geforce_now_rate_tables.py`` agree frame for
frame. ``/api/stream`` and the trace are untouched; this is served on
``/api/ratecontrol``.

The capacities, bitrates and slack are the engine's illustrative constants.
Feedback lag, jitter, threshold, back-off, dwell, quiet level and margin are
estimates or this twin's choices. None is an NVIDIA figure, and real cloud
gaming controllers also change resolution, frame rate and error correction.

No FastAPI, no IO, no timers, no ``random``: the seeded draws come from a
fixed linear congruential generator.
"""

from __future__ import annotations

import math

from .engine import (
    BITRATE_4K,
    BITRATE_ADAPTED,
    CAPACITY_DEGRADED,
    CAPACITY_GOOD,
    FPS,
    REACTION_FRAMES,
    SLACK_US,
    frame_bits,
    run_queue,
)
from .leveling import L
from .models import (
    ClimbPolicy,
    ClimbRow,
    FalseAlarmRow,
    FrontierPoint,
    LadderChange,
    LadderRun,
    LadderSegment,
    MarginRow,
    OnsetRow,
    PathModel,
    ProbeCost,
    RateControlResponse,
    RateController,
    RecoveryRow,
    SourceLink,
    SweepResult,
    TwinToday,
)
from .scenarios import BITRATE_FLOOR

US = 1_000_000

# ---- The controller's settings: estimates and choices --------------------------

#: A queue wait over this is read as a drop. Choice: the lowest threshold
#: that keeps false alarms rarer than one in a few minutes under 2 ms of
#: Gaussian jitter, and it leaves half the slack for the climb.
THRESHOLD_US = 8_000
#: The rate after a drop, as a percentage of the measured delivery rate.
#: Choice; 75% of the 24 Mbit/s path is the trace's own 18 Mbit/s.
BACKOFF_PCT = 75
#: How long a receiver report takes to change the sender's rate. Estimate:
#: the trace's one-way delay is 10 ms, so 20 ms is one trip there and back.
FEEDBACK_LAG_US = 20_000
#: The least time between rate changes on the way up. Choice.
DWELL_US = 100_000
#: The climb waits until the mean reported wait over the dwell is under
#: this. Choice.
QUIET_US = 1_000
#: The fraction of the bound one step takes. Choice, under the smallest
#: :func:`safe_margin` for lags of 10 to 40 ms (0.725).
MARGIN_PCT = 70
#: Rates move in steps of 0.1 Mbit/s.
RATE_QUANTUM = 100_000
#: Jitter on the reported wait, as a Gaussian's standard deviation.
#: Estimate; ``jitter.py`` uses the same 2 ms as an exponential mean.
JITTER_SIGMA_US = 2_000
PATH_SEED = 2026
JITTER_SEED = 308
#: The two-state path of the frontier: mean seconds good, mean seconds bad.
#: Estimates.
MEAN_GOOD_S = 20.0
MEAN_BAD_S = 5.0
FRONTIER_SECONDS = 120

THRESHOLDS_US = (4_000, 6_000, 8_000, 10_000, 12_000)
BACKOFFS_PCT = (60, 75, 90)
LAGS_US = (10_000, 20_000, 30_000, 40_000)

#: The catalog spec's four onset rows: threshold, back-off, lag.
ONSET_CASES = (
    (8_000, 75, 20_000),
    (8_000, 90, 20_000),
    (8_000, 60, 20_000),
    (16_000, 75, 20_000),
)

POLICIES = (
    ClimbPolicy(id="hold", name="Hold 18 Mbit/s (the trace today)", kind="none",
                step_pct=0, quiet=True, dwell_us=DWELL_US),
    ClimbPolicy(id="bound", name="Climb by the bound", kind="bound",
                step_pct=MARGIN_PCT, quiet=True, dwell_us=DWELL_US),
    ClimbPolicy(id="ratio-1.4", name="Fixed steps of 1.4 times", kind="ratio",
                step_pct=40, quiet=False, dwell_us=DWELL_US),
    ClimbPolicy(id="ratio-1.3", name="Fixed steps of 1.3 times", kind="ratio",
                step_pct=30, quiet=False, dwell_us=DWELL_US),
    ClimbPolicy(id="jump-50ms", name="Jump back to 42 Mbit/s after 50 ms", kind="jump",
                step_pct=0, quiet=False, dwell_us=50_000),
    ClimbPolicy(id="jump-250ms", name="Jump back to 42 Mbit/s after 250 ms", kind="jump",
                step_pct=0, quiet=False, dwell_us=250_000),
)

#: The start rates of the sweep, in bits per second.
START_RATES = tuple(m * 1_000_000 for m in (12, 18, 24, 30, 36, 42))
#: The ladder drawn on the page: half a second good, five bad, 2.5 good.
LADDER_FRAMES = 960
LADDER_CAPACITY = ((0, CAPACITY_GOOD), (60, CAPACITY_DEGRADED), (660, CAPACITY_GOOD))

#: The probing comparison: late frames a second of 18 instead of 42 Mbit/s
#: is counted as. A value judgement, shown as such.
PROBE_WEIGHT = 20.0


# ---- Frames ---------------------------------------------------------------------


def lag_frames(lag_us: int, fps: int = FPS) -> int:
    """The feedback lag in whole frames, rounded to the nearest."""
    return (2 * lag_us * fps + US) // (2 * US)


def dwell_frames(dwell_us: int, lag: int, fps: int = FPS) -> int:
    """The bounded climb's dwell in frames: what was asked, and never less
    than 2.5 lags or ``lag + 2`` (the quiet test needs two reports)."""
    return max(lag_frames(dwell_us, fps), -(-5 * lag // 2), lag + 2)


def plain_dwell_frames(dwell_us: int, lag: int, fps: int = FPS) -> int:
    """The other policies' dwell: what was asked, at least ``lag + 2``."""
    return max(lag_frames(dwell_us, fps), lag + 2)


def bound_ppm(threshold_us: int, lag: int, slack_us: int = SLACK_US, fps: int = FPS) -> int:
    """The step bound in parts per million of the capacity."""
    return max(0, (slack_us - threshold_us) * fps // (lag + 2))


def spec_bound_ppm(threshold_us: int, lag_us: int, slack_us: int = SLACK_US) -> int:
    """The catalog spec's bound, (slack - threshold) / lag."""
    return (slack_us - threshold_us) * US // lag_us


def safe_margin(
    threshold_us: int,
    lag: int,
    dwell: int,
    quiet_us: int = QUIET_US,
    slack_us: int = SLACK_US,
    fps: int = FPS,
) -> float:
    """The largest margin for which a step cannot make a late frame.

    The quiet test passes a rate that is over the capacity by up to
    ``unseen = 2 quiet / ((dwell - lag - 1) frame intervals)``, so the step
    lands at ``(1 + unseen)(1 + margin * bound)`` times the capacity, and
    that must be no more than ``1 + bound``.
    """
    bound = bound_ppm(threshold_us, lag, slack_us, fps) / US
    if bound == 0:
        return 0.0
    unseen = 2 * quiet_us * fps / ((dwell - lag - 1) * US)
    return ((1 + bound) / (1 + unseen) - 1) / bound


# ---- Seeded draws -------------------------------------------------------------------


def _uniforms(seed: int):
    state = seed
    while True:
        state = (1_103_515_245 * state + 12_345) % 2**31
        yield (state + 0.5) / 2**31


def gaussian_jitter(frames: int, sigma_us: int = JITTER_SIGMA_US, seed: int = JITTER_SEED) -> list[int]:
    """Whole-microsecond Gaussian draws (Box-Muller on the seeded uniforms)."""
    u = _uniforms(seed)
    out = []
    for _ in range(frames):
        u1, u2 = next(u), next(u)
        out.append(round(sigma_us * math.sqrt(-2 * math.log(u1)) * math.cos(2 * math.pi * u2)))
    return out


def markov_path(
    frames: int,
    mean_good_s: float = MEAN_GOOD_S,
    mean_bad_s: float = MEAN_BAD_S,
    seed: int = PATH_SEED,
    fps: int = FPS,
) -> list[int]:
    """Per-frame capacity of the two-state path: exponential stays, seeded,
    starting good."""
    u = _uniforms(seed)
    caps: list[int] = []
    good = True
    while len(caps) < frames:
        mean = (mean_good_s if good else mean_bad_s) * fps
        stay = max(1, math.ceil(-mean * math.log(1 - next(u))))
        caps.extend([CAPACITY_GOOD if good else CAPACITY_DEGRADED] * stay)
        good = not good
    return caps[:frames]


def expand(segments, frames: int) -> list[int]:
    """Per-frame capacities from ``(first_frame, capacity)`` segments."""
    caps: list[int] = []
    for i, (start, cap) in enumerate(segments):
        end = segments[i + 1][0] if i + 1 < len(segments) else frames
        caps.extend([cap] * (end - start))
    return caps


# ---- The frame loop ----------------------------------------------------------------------


def run_controller(
    capacities: list[int],
    start_bps: int,
    *,
    threshold_us: int = THRESHOLD_US,
    backoff_pct: int = BACKOFF_PCT,
    lag: int,
    dwell: int,
    kind: str = "bound",
    step_pct: int = MARGIN_PCT,
    quiet: bool = True,
    quiet_us: int = QUIET_US,
    rate_max: int = BITRATE_4K,
    rate_floor: int = BITRATE_FLOOR,
    jitter_us: list[int] | None = None,
    slack_us: int = SLACK_US,
    fps: int = FPS,
) -> dict:
    """Run the controller over ``capacities`` (one per frame).

    Per frame, exactly as ``engine.run_queue``: the frame is late when the
    bits queued ahead of it take longer than the slack to drain, then the
    backlog gains the frame and loses one interval of capacity. After frame
    ``n`` is sent the sender holds the report on frame ``n - lag`` and may
    change the rate of frame ``n + 1``.
    """
    backlog = 0
    rate = start_bps
    changed = -1
    waits: list[int] = []  # reported, whole microseconds, with jitter
    delivered: list[int] = []
    rates: list[int] = []
    late_frames: list[int] = []
    events: list[tuple[int, str, int]] = []
    peak = 0
    step_ppm = step_pct * bound_ppm(threshold_us, lag, slack_us, fps) // 100
    span = dwell - lag
    for n, cap in enumerate(capacities):
        drain = cap // fps
        bits = rate // fps
        if backlog * US > slack_us * cap:
            late_frames.append(n)
        wait = backlog * US // cap
        peak = max(peak, wait)
        waits.append(wait + (jitter_us[n] if jitter_us else 0))
        delivered.append(min(backlog + bits, drain) * fps)
        rates.append(rate)
        backlog = max(0, backlog + bits - drain)

        seen = n - lag
        if seen < 0:
            continue
        if waits[seen] > threshold_us:
            down = max(rate_floor, delivered[seen] * backoff_pct // 100 // RATE_QUANTUM * RATE_QUANTUM)
            if down < rate:
                rate, changed = down, n
                events.append((n, "backoff", rate))
        elif kind != "none" and rate < rate_max and n - changed >= dwell:
            if quiet and sum(waits[seen - span + 1 : seen + 1]) > quiet_us * span:
                continue
            if kind == "jump":
                up = rate_max
            elif kind == "ratio":
                up = rate + rate * step_pct // 100
            else:
                up = rate + rate * step_ppm // US
            up = min(rate_max, up // RATE_QUANTUM * RATE_QUANTUM)
            if up > rate:
                rate, changed = up, n
                events.append((n, "step", rate))
    return {
        "late": len(late_frames),
        "late_frames": late_frames,
        "rates": rates,
        "events": events,
        "peak_us": peak,
        "mean_rate_bps": sum(rates) // len(rates),
        "backoffs": sum(1 for e in events if e[1] == "backoff"),
        "steps": sum(1 for e in events if e[1] == "step"),
    }


def run_policy(policy: ClimbPolicy, capacities: list[int], start_bps: int, lag_us: int, **kw) -> dict:
    lag = lag_frames(lag_us)
    dwell = (
        dwell_frames(policy.dwell_us, lag)
        if policy.kind == "bound"
        else plain_dwell_frames(policy.dwell_us, lag)
    )
    return run_controller(
        capacities, start_bps, lag=lag, dwell=dwell, kind=policy.kind,
        step_pct=policy.step_pct, quiet=policy.quiet, **kw,
    )


# ---- The onset, in closed form ----------------------------------------------------------------


def onset_late_frames(
    rate_bps: int,
    capacity_bps: int,
    threshold_us: int,
    lag: int,
    backoff_pct: int,
    slack_us: int = SLACK_US,
    fps: int = FPS,
    rate_floor: int = BITRATE_FLOOR,
) -> dict[str, int]:
    """Late frames when ``rate_bps`` meets ``capacity_bps`` with an empty
    queue, with no loop over the drain.

    The backlog grows ``grow`` bits a frame. Frame ``first_over`` is the
    first whose reported wait is over the threshold; its report lands after
    frame ``last_old = first_over + lag``, the last sent at the old rate.
    Frames up to there are late when their own wait is over the slack; the
    peak is frame ``last_old + 1``'s, and after it the backlog falls
    ``drain`` bits a frame until the wait is back inside the slack.
    """
    grow = rate_bps // fps - capacity_bps // fps
    first_over = threshold_us * capacity_bps // (grow * US) + 1
    while (first_over - 1) * grow * US // capacity_bps > threshold_us:
        first_over -= 1
    last_old = first_over + lag
    limit = slack_us * capacity_bps  # backlog * US must be more than this
    rising = sum(1 for n in range(last_old + 1) if n * grow * US > limit)
    peak_bits = (last_old + 1) * grow
    new_rate = max(
        rate_floor,
        (capacity_bps // fps) * fps * backoff_pct // 100 // RATE_QUANTUM * RATE_QUANTUM,
    )
    drain = capacity_bps // fps - new_rate // fps
    over = peak_bits * US - limit
    draining = -(-over // (drain * US)) if over > 0 else 0
    return {
        "first_over": first_over,
        "last_old": last_old,
        "rising": rising,
        "draining": draining,
        "late": rising + draining,
        "peak_us": peak_bits * US // capacity_bps,
        "new_rate_bps": new_rate,
    }


def twin_today() -> TwinToday:
    """The trace's own 9 and 38, from ``engine.run_queue``, and the lag at
    which this controller gives the same 38."""
    old = [frame_bits(BITRATE_4K, FPS)] * REACTION_FRAMES
    first = run_queue(old, CAPACITY_DEGRADED)
    rest = run_queue(
        [frame_bits(BITRATE_ADAPTED, FPS)] * (2 * FPS - REACTION_FRAMES),
        CAPACITY_DEGRADED,
        backlog_bits=first["backlog"],
    )
    first_over = onset_late_frames(
        BITRATE_4K, CAPACITY_DEGRADED, THRESHOLD_US, 0, BACKOFF_PCT
    )["first_over"]
    lag = REACTION_FRAMES - 1 - first_over
    same = run_controller(
        [CAPACITY_DEGRADED] * (2 * FPS), BITRATE_4K, lag=lag,
        dwell=plain_dwell_frames(DWELL_US, lag), kind="none",
    )
    return TwinToday(
        reaction_frames=REACTION_FRAMES,
        late_before_reacting=first["late"],
        late=first["late"] + rest["late"],
        peak_us=max(first["peak"], rest["peak"]) * US // CAPACITY_DEGRADED,
        equivalent_lag_frames=lag,
        equivalent_lag_us=lag * US // FPS,
        late_at_equivalent_lag=same["late"],
    )


# ---- The tables ----------------------------------------------------------------------------------


def onset_rows() -> list[OnsetRow]:
    rows = []
    for threshold, pct, lag_us in ONSET_CASES:
        lag = lag_frames(lag_us)
        c = onset_late_frames(BITRATE_4K, CAPACITY_DEGRADED, threshold, lag, pct)
        sim = run_controller(
            [CAPACITY_DEGRADED] * (5 * FPS), BITRATE_4K, threshold_us=threshold,
            backoff_pct=pct, lag=lag, dwell=dwell_frames(DWELL_US, lag), kind="none",
        )
        rows.append(
            OnsetRow(
                threshold_us=threshold,
                backoff_pct=pct,
                feedback_lag_us=lag_us,
                first_over_frame=c["first_over"],
                last_old_frame=c["last_old"],
                late_rising=c["rising"],
                late_draining=c["draining"],
                late=c["late"],
                late_simulated=sim["late"],
                peak_us=c["peak_us"],
                new_rate_bps=c["new_rate_bps"],
            )
        )
    return rows


def false_alarm_rows(sigma_us: int = JITTER_SIGMA_US) -> list[FalseAlarmRow]:
    rows = []
    for threshold in (4_000, 6_000, 8_000, 10_000):
        tail = math.exp(-threshold / sigma_us)
        rows.append(
            FalseAlarmRow(
                threshold_us=threshold,
                gaussian_per_second=FPS * 0.5 * math.erfc(threshold / sigma_us / math.sqrt(2)),
                exponential_per_second=FPS * tail,
                exponential_three_in_a_row_per_second=FPS * tail**3,
            )
        )
    return rows


def climb_rows(seconds: int = 10) -> list[ClimbRow]:
    caps = [CAPACITY_DEGRADED] * (seconds * FPS)
    rows = []
    for policy in POLICIES:
        for lag_us in (20_000, 30_000, 40_000):
            r = run_policy(policy, caps, BITRATE_ADAPTED, lag_us)
            rows.append(
                ClimbRow(policy=policy.id, feedback_lag_us=lag_us, late=r["late"],
                         mean_rate_bps=r["mean_rate_bps"], peak_us=r["peak_us"])
            )
    return rows


def recovery_rows() -> list[RecoveryRow]:
    caps = [CAPACITY_GOOD] * FPS
    rows = []
    for policy in POLICIES:
        r = run_policy(policy, caps, BITRATE_ADAPTED, FEEDBACK_LAG_US)
        top = next((i for i, rate in enumerate(r["rates"]) if rate == BITRATE_4K), None)
        rows.append(
            RecoveryRow(policy=policy.id, late=r["late"],
                        mean_rate_bps=r["mean_rate_bps"], frames_to_top=top)
        )
    return rows


def margin_rows() -> list[MarginRow]:
    rows = []
    for lag_us in LAGS_US:
        lag = lag_frames(lag_us)
        dwell = dwell_frames(DWELL_US, lag)
        rows.append(
            MarginRow(
                feedback_lag_us=lag_us,
                lag_frames=lag,
                dwell_frames=dwell,
                bound_ppm=bound_ppm(THRESHOLD_US, lag),
                spec_bound_ppm=spec_bound_ppm(THRESHOLD_US, lag_us),
                safe_margin=safe_margin(THRESHOLD_US, lag, dwell),
            )
        )
    return rows


BOUND_RULE = "bound"
SPEC_RULE = "spec"


def sweep(
    rule: str = BOUND_RULE,
    margin_pct: int = MARGIN_PCT,
    seconds: int = 4,
    step_mbps: int = 1,
    lags_us: tuple[int, ...] = LAGS_US,
    threshold_us: int = THRESHOLD_US,
) -> SweepResult:
    """Late frames of a climb over every start rate at or under the
    capacity, every lag and every capacity from 18 to 100 Mbit/s, jitter
    off. ``SPEC_RULE`` steps by the catalog spec's bound instead."""
    cases = late = worst = 0
    for lag_us in lags_us:
        lag = lag_frames(lag_us)
        dwell = dwell_frames(DWELL_US, lag)
        if rule == SPEC_RULE:
            kind = "ratio"
            pct = margin_pct * spec_bound_ppm(threshold_us, lag_us) // US
        else:
            kind, pct = "bound", margin_pct
        for cap in range(18_000_000, 100_000_001, step_mbps * 1_000_000):
            caps = [cap] * (seconds * FPS)
            for start in START_RATES:
                if start > cap:
                    continue
                r = run_controller(caps, start, threshold_us=threshold_us, lag=lag,
                                   dwell=dwell, kind=kind, step_pct=pct, quiet=True)
                cases += 1
                late += r["late"]
                worst = max(worst, r["late"])
    return SweepResult(rule=rule, margin_pct=margin_pct, cases=cases, late=late, worst=worst)


FRONTIER_GRID = tuple(
    (threshold, pct, margin, dwell_us)
    for threshold in (6_000, 8_000, 10_000, 12_000)
    for pct in BACKOFFS_PCT
    for margin in (35, 70)
    for dwell_us in (100_000, 200_000)
)


def frontier(seconds: int = FRONTIER_SECONDS) -> list[FrontierPoint]:
    """Late frames a minute against mean bitrate over a grid of settings,
    on the seeded two-state path with jitter on, and which points no other
    point beats on both."""
    frames = seconds * FPS
    caps = markov_path(frames)
    noise = gaussian_jitter(frames)
    lag = lag_frames(FEEDBACK_LAG_US)
    raw = []
    for threshold, pct, margin, dwell_us in FRONTIER_GRID:
        r = run_controller(
            caps, BITRATE_4K, threshold_us=threshold, backoff_pct=pct, lag=lag,
            dwell=dwell_frames(dwell_us, lag), kind="bound", step_pct=margin,
            jitter_us=noise,
        )
        raw.append((threshold, pct, margin, dwell_us, r["late"] * 60 / seconds,
                    r["mean_rate_bps"], r["backoffs"]))
    points = []
    for p in raw:
        beaten = any(
            q[4] <= p[4] and q[5] >= p[5] and (q[4] < p[4] or q[5] > p[5]) for q in raw
        )
        points.append(
            FrontierPoint(threshold_us=p[0], backoff_pct=p[1], margin_pct=p[2],
                          dwell_us=p[3], late_per_minute=p[4], mean_rate_bps=p[5],
                          backoffs=p[6], pareto=not beaten)
        )
    return points


def probe_cost(late_per_probe: int, bad_spell_s: float = MEAN_BAD_S, weight: float = PROBE_WEIGHT) -> ProbeCost:
    """Jumping back every ``period`` costs ``late_per_probe`` a failed probe
    while the path is bad and half a period of smaller picture once it is
    good; the sum is least at ``sqrt(2 * spell * late / weight)``. The climb
    pays only for the picture it has not yet regained in its first second
    back."""
    period = math.sqrt(2 * bad_spell_s * late_per_probe / weight)
    back = run_policy(POLICIES[1], [CAPACITY_GOOD] * FPS, BITRATE_ADAPTED, FEEDBACK_LAG_US)
    short = sum(BITRATE_4K - r for r in back["rates"]) / (BITRATE_4K - BITRATE_ADAPTED) / FPS
    return ProbeCost(
        bad_spell_s=bad_spell_s,
        late_per_probe=late_per_probe,
        weight=weight,
        period_s=period,
        cost_per_spell=bad_spell_s / period * late_per_probe + weight * period / 2,
        climb_cost_per_spell=weight * short,
    )


def ladder_run() -> LadderRun:
    caps = expand(LADDER_CAPACITY, LADDER_FRAMES)
    r = run_policy(POLICIES[1], caps, BITRATE_4K, FEEDBACK_LAG_US)
    return LadderRun(
        frames=LADDER_FRAMES,
        start_rate_bps=BITRATE_4K,
        capacity=[LadderSegment(frame=f, capacity_bps=c) for f, c in LADDER_CAPACITY],
        changes=[LadderChange(frame=-1, rate_bps=BITRATE_4K, event="start")]
        + [LadderChange(frame=n, rate_bps=rate, event=ev) for n, ev, rate in r["events"]],
        late_frames=r["late_frames"],
        late=r["late"],
        mean_rate_bps=r["mean_rate_bps"],
        peak_us=r["peak_us"],
    )


def controller() -> RateController:
    lag = lag_frames(FEEDBACK_LAG_US)
    bound = bound_ppm(THRESHOLD_US, lag)
    return RateController(
        threshold_us=THRESHOLD_US,
        backoff_pct=BACKOFF_PCT,
        feedback_lag_us=FEEDBACK_LAG_US,
        lag_frames=lag,
        dwell_us=DWELL_US,
        dwell_frames=dwell_frames(DWELL_US, lag),
        quiet_us=QUIET_US,
        margin_pct=MARGIN_PCT,
        rate_max_bps=BITRATE_4K,
        rate_floor_bps=BITRATE_FLOOR,
        rate_quantum_bps=RATE_QUANTUM,
        bound_ppm=bound,
        step_ppm=MARGIN_PCT * bound // 100,
    )


NOTE = L(
    novice=(
        "When the connection gets worse, the stream has to send a smaller "
        "picture, and when the connection gets better it should send the big "
        "picture again. The stream cannot see the connection. It can only "
        "see that frames have started to wait. So it does three things. It "
        "watches how long frames wait, and when that passes 8 milliseconds "
        "it decides the connection has dropped. It then sends at three "
        "quarters of what the connection carried, so the frames that piled "
        "up can clear. After that it tries a little more every tenth of a "
        "second, and each try is small enough that if the connection cannot "
        "take it, the stream finds out and goes back before any frame "
        "arrives late. Doing this, the drop costs 10 late frames, not 38, "
        "and coming back costs none. Jumping straight back to the big "
        "picture to test the connection costs hundreds. How fast the stream "
        "hears back and how noisy the waiting times are, are estimates; "
        "NVIDIA does not publish how its stream decides."
    ),
    plain=(
        "The stream cannot measure the connection directly; it sees frames "
        "start to queue. The controller here reads a queue wait over 8 ms as "
        "a drop, cuts the bitrate to 75% of the rate the connection actually "
        "delivered so the queue drains, and then climbs back in small steps "
        "a tenth of a second apart. Each step is sized so that, if it turns "
        "out to be too much, it is caught and undone before any frame is "
        "late. The drop then costs 10 late frames where the trace's fixed "
        "reaction costs 38, and the climb costs none; jumping straight back "
        "to 4K costs hundreds while the path is still bad. The feedback "
        "delay (20 ms) and the jitter (2 ms) are estimates, and NVIDIA "
        "publishes no controller."
    ),
    standard=(
        "Detect, back off, climb. A reported queue wait over 8 ms is a drop; "
        "the report arrives two frames late, so the queue peaks at 31 ms and "
        "the drop costs 10 late frames where the trace's twelve-frame "
        "reaction costs 38. Backing off to 75% of the measured delivery rate "
        "drains the queue; 90% doubles the cost. The climb steps by a share "
        "of a bound: a step that overshoots the capacity by no more than "
        "(slack - threshold) / (lag + 2 frames) is caught before any frame "
        "waits past the slack. The two extra frames are the price of sending "
        "whole frames; without them the same rule makes late frames. Feedback "
        "lag, jitter, threshold, back-off and dwell are estimates or "
        "choices, the capacities and bitrates are the trace's illustrative "
        "ones, and NVIDIA publishes no controller."
    ),
    technical=(
        "Delay-based detection (reported wait > 8 ms, seen L = 2 frames "
        "late), multiplicative back-off to 0.75 of the measured delivery "
        "rate, and a climb of 0.7 of the bound (S - theta) / ((L + 2) T) a "
        "step, after a dwell of at least 2.5 L with mean reported wait under "
        "1 ms. Onset: 2 late rising + 8 draining = 10, peak 31.25 ms; the "
        "trace's script is the same controller at L = 9. The bound's L + 2 "
        "replaces the continuous L: one frame because the wait is first over "
        "the threshold by up to one frame's growth, one because the peak is "
        "the frame after the last at the old rate. Lag, jitter and the "
        "settings are estimates or choices."
    ),
    expert=(
        "theta 8 ms, L 2 frames, alpha 0.75, step 0.7 (S - theta)/((L + 2)T) "
        "= 16.8%, dwell max(100 ms, 2.5 L), quiet mean < 1 ms. Onset 2 + 8 = "
        "10 late (script: 38, L = 9). Zero late on the climb, jitter off. "
        "Lag and jitter are estimates."
    ),
)

BASIS = (
    "The capacities (100 and 24 Mbit/s), the bitrates (42, 18 and 12 Mbit/s) "
    "and the 16 ms slack are the trace's illustrative figures. The 20 ms "
    "feedback lag, the 2 ms jitter, the two-state path and every controller "
    "setting are estimates or this twin's choices. NVIDIA publishes none of "
    "them and does not describe GeForce NOW's rate control; real controllers "
    "also change resolution, frame rate and error correction. For scale, the "
    "published Google Congestion Control draft backs off to 0.85 of the "
    "measured incoming rate and raises it by at most 8% a second; the climb "
    "here takes up to 16.8% a tenth of a second, which is safe only because "
    "this model's path has a fixed capacity and one stream on it."
)

#: A published controller of the same family, read 2026-12-19, for scale
#: only: it is the IETF draft of Google Congestion Control for WebRTC, not
#: anything of NVIDIA's. It thresholds an estimate of the delay's trend
#: (12.5 ms to start, adapted, over-use held for 10 ms), backs off to 0.85 of
#: the measured incoming rate (0.8 to 0.95), and in its multiplicative phase
#: raises the rate by at most 8% a second.
SOURCES = [
    SourceLink(
        label=(
            "IETF draft-ietf-rmcat-gcc-02, A Google Congestion Control "
            "Algorithm for Real-Time Communication (back off to 0.85 of the "
            "measured incoming rate; at most 8% a second on the way up)"
        ),
        url="https://www.ietf.org/archive/id/draft-ietf-rmcat-gcc-02.txt",
    ),
]

_CACHE: list[RateControlResponse] = []


def ratecontrol_response() -> RateControlResponse:
    """Built once: the frontier and the sweeps are a few hundred thousand
    frames, and nothing in the answer depends on the request."""
    if _CACHE:
        return _CACHE[0]
    onset = onset_rows()
    response = RateControlResponse(
        fps=FPS,
        slack_us=SLACK_US,
        controller=controller(),
        path=PathModel(
            capacity_good_bps=CAPACITY_GOOD,
            capacity_bad_bps=CAPACITY_DEGRADED,
            mean_good_s=MEAN_GOOD_S,
            mean_bad_s=MEAN_BAD_S,
            jitter_sigma_us=JITTER_SIGMA_US,
            feedback_lag_us=FEEDBACK_LAG_US,
            path_seed=PATH_SEED,
            jitter_seed=JITTER_SEED,
            seconds=FRONTIER_SECONDS,
        ),
        twin_today=twin_today(),
        onset=onset,
        false_alarms=false_alarm_rows(),
        policies=list(POLICIES),
        climb=climb_rows(),
        recovery=recovery_rows(),
        margins=margin_rows(),
        sweeps=[
            sweep(BOUND_RULE, MARGIN_PCT, seconds=3, step_mbps=2),
            sweep(SPEC_RULE, 100, seconds=3, step_mbps=2),
        ],
        frontier=frontier(),
        probe=probe_cost(onset[0].late),
        ladder=ladder_run(),
        thresholds_us=list(THRESHOLDS_US),
        backoffs_pct=list(BACKOFFS_PCT),
        lags_us=list(LAGS_US),
        note=NOTE,
        basis=BASIS,
        sources=SOURCES,
    )
    _CACHE.append(response)
    return response
