"""Pacing generated frames when render times wobble (DCI-353).

The trace's ``pace`` step spaces 236 frames over 240 slots and treats every
rendered frame as taking the same 16.87 ms. This module makes the render
interval a random variable and asks what a pacer can then do. Nothing here
is in the default trace or in any scenario; ``GET /api/pacing`` serves it.

The model, in full in ``spec_pacing.md``:

* Rendered frame k completes ``T_k`` after frame k-1: normal about the mean,
  standard deviation ``cv * mean``, floored at a quarter of the mean.
* After frame k completes, the batch of ``M`` frames between k-1 and k is
  shown: M-1 generated frames, then the rendered frame. Frame j's content
  instant is ``c[k-1] + j T_k / M``.
* The pacer shows the first frame of a batch at once and plans frame j at
  ``start + (j-1) * beta * P_k / M``, so the rendered frame is held back
  M - 1 intervals, as in the trace. ``P_k`` is an exponential average of
  earlier intervals; it does not include ``T_k``. (DCI-353 simulated
  ``j`` in place of ``j-1``; ``delay_first`` reproduces that.)
* ``queue`` starts a batch when the frame has completed and the previous
  batch's plan has ended. ``preempt`` starts at completion and drops what
  the previous batch has not shown by then.
* The panel shows frames at least one refresh interval apart (variable
  refresh), or only on its fixed grid.

Pure like the engine: no IO, no clock. Randomness is one seeded generator,
so one input always gives one answer. **Every figure is an estimate.** NVIDIA
publishes the three per-frame times the mean is built from; it does not
publish a render-time spread, its pacing predictor or any of these results.

``tools/dlss_pacing_tables.py`` works the same tables a second time without
importing this module, and ``tests/test_pacing.py`` compares the two.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, replace
from functools import lru_cache
from typing import Literal

from .engine import (
    NVIDIA_FG_US_4K_RTX_5090,
    hold_back_intervals,
    PANEL_HZ,
    OUTPUT_WIDTH_PX,
    UPSCALE_US_PER_FRAME,
    frame_us,
    render_size,
    render_us_per_frame,
)
from .leveling import L
from .models import (
    PacingCheck,
    PacingCurve,
    PacingInputs,
    PacingMetrics,
    PacingPoint,
    PacingResponse,
    PacingRow,
    PacingRunLength,
    PacingSource,
)

SCENE = "standard"
MODE = "performance"
MULTIPLIER = 4

#: Estimates. None is NVIDIA's.
CV = 0.10
ALPHA = 0.25
PLAN_SHORT = 0.95
CAP_FPS = 225
SEED = 351
FRAMES = 20_000
WARMUP = 100
#: A pan of one screen width a second on the 4K panel, px/s.
PAN_PX_PER_S = OUTPUT_WIDTH_PX
CV_STEPS = (0.0, 0.05, 0.10, 0.15, 0.20)
RUN_LENGTHS = (2_000, 20_000, 100_000)
AR1_STEPS = (0.0, 0.5, 0.8)
#: A refresh rate high enough that the panel never holds a frame back.
NO_PANEL_HZ = 1_000_000


def mean_frame_ms(multiplier: int = MULTIPLIER) -> float:
    """What one rendered frame costs in the trace: render, Super Resolution
    and frame generation, from the engine's own figures (16.87 ms at 4X)."""
    return frame_us(SCENE, MODE, multiplier, True, True) / 1000


@dataclass(frozen=True)
class PacingInput:
    multiplier: int = MULTIPLIER
    mean_ms: float = 16.87
    cv: float = CV
    alpha: float = ALPHA
    plan_factor: float = 1.0
    policy: Literal["queue", "preempt"] = "queue"
    refresh: Literal["vrr", "fixed"] = "vrr"
    panel_hz: int = PANEL_HZ
    frames: int = FRAMES
    seed: int = SEED
    #: Correlation between neighbouring render times (0 = independent).
    ar1: float = 0.0
    #: A frame limiter that waits: no interval is shorter than this.
    limiter_ms: float | None = None
    warmup: int = WARMUP
    #: DCI-353's reading: the first frame of a batch waits one planned
    #: interval. Off, it is presented at once (NVIDIA's guide), and the
    #: rendered frame is held back M - 1 intervals, as in the trace.
    delay_first: bool = False


@dataclass(frozen=True)
class PacingResult:
    latency_ms: float
    judder_ms: float
    p99_ms: float
    dropped_share: float
    shown_per_s: float
    judder_px: float
    #: Of the frames dropped, the share that were rendered frames.
    dropped_rendered_share: float
    #: Measured spread of the predictor's miss, T - P.
    sigma_e_ms: float


# --- closed forms ------------------------------------------------------------


def predictor_sd(sigma_ms: float, alpha: float = ALPHA) -> float:
    """Spread of an exponential average of independent intervals."""
    return sigma_ms * math.sqrt(alpha / (2 - alpha))


def sigma_e(cv: float, mean_ms: float, alpha: float = ALPHA) -> float:
    """Spread of the miss ``T - P``: the interval and the average of earlier
    ones are independent, so the variances add to 2 sigma^2 / (2 - alpha)."""
    return cv * mean_ms * math.sqrt(2 / (2 - alpha))


def judder_no_carry(
    sigma_ms: float, m: int, alpha: float = ALPHA, delay_first: bool = False
) -> float:
    """Judder when every batch starts at its own completion and nothing
    carries over. Frame j is shown ``T (1 - j/m) + P (j-1)/m`` after its
    content instant; the mean is the same for every j, so the variance is
    the average over j of ``sigma^2 (1 - j/m)^2 + Var(P) ((j-1)/m)^2``. Both
    sums are ``(m-1)(2m-1)/(6m)``, which leaves
    ``sigma_e^2 (m-1)(2m-1) / (6 m^2)``: the form DCI-353 printed.

    With ``delay_first`` (the timing DCI-353 simulated) the predictor's term
    runs over ``j/m`` instead and the sum is ``(m+1)(2m+1)/(6m)``."""
    own = (m - 1) * (2 * m - 1)
    lead = (m + 1) * (2 * m + 1) if delay_first else own
    return sigma_ms * math.sqrt((own + lead * alpha / (2 - alpha)) / (6 * m * m))


def drop_late_delayed_closed(sigma_ms: float, m: int, alpha: float = ALPHA) -> tuple[float, float]:
    """DCI-353's timing only: (latency below the mean interval, judder) for
    the drop-late pacer on a panel with no minimum interval. There the
    rendered frame that ends a batch is planned a whole interval after it
    completed, so it is shown only when its plan ``P`` ends before the next
    completion: half the time, and the short plans. That frame's mean wait
    falls by ``delta = sqrt(2/pi) Var(P) / sigma_e`` and its variance by
    ``delta^2``."""
    var_p = sigma_ms * sigma_ms * alpha / (2 - alpha)
    s_e = math.sqrt(sigma_ms * sigma_ms + var_p)
    delta = math.sqrt(2 / math.pi) * var_p / s_e
    shift = delta / (2 * m - 1)  # the pooled mean sits this far under mu
    generated = (sigma_ms * sigma_ms + var_p) * (m - 1) * (2 * m - 1) / (6 * m)
    pooled = generated + (m - 1) * shift * shift
    pooled += 0.5 * (var_p - delta * delta + (delta - shift) ** 2)
    return shift, math.sqrt(pooled / (m - 0.5))


def kingman_wait(rho: float, ca: float, cs: float, service_ms: float) -> float | None:
    """Kingman's heavy-traffic waiting time for one server. None at or past
    full utilisation, where the formula has no value."""
    if rho >= 1:
        return None
    return rho / (1 - rho) * (ca * ca + cs * cs) / 2 * service_ms


def panel_batch_ms(m: int, panel_hz: int = PANEL_HZ) -> float:
    """The least time the panel needs to show one batch."""
    return m * 1000 / panel_hz


def utilisation(m: int, mean_ms: float, panel_hz: int = PANEL_HZ) -> float:
    return panel_batch_ms(m, panel_hz) / mean_ms


def _pdf(z: float) -> float:
    return math.exp(-z * z / 2) / math.sqrt(2 * math.pi)


def _cdf(z: float) -> float:
    return 0.5 * math.erfc(-z / math.sqrt(2))


def planned_service(
    m: int, mean_ms: float, cv: float, beta: float,
    alpha: float = ALPHA, panel_hz: int = PANEL_HZ,
) -> tuple[float, float]:
    """Mean and standard deviation of ``max(beta P, m refresh intervals)``
    with P normal: the service time DCI-353's third closed form names."""
    floor = panel_batch_ms(m, panel_hz)
    mu, sd = beta * mean_ms, beta * predictor_sd(cv * mean_ms, alpha)
    if sd == 0:
        return max(mu, floor), 0.0
    z = (floor - mu) / sd
    below, above = _cdf(z), 1 - _cdf(z)
    first = floor * below + mu * above + sd * _pdf(z)
    second = floor * floor * below + (mu * mu + sd * sd) * above + sd * (floor + mu) * _pdf(z)
    return first, math.sqrt(max(0.0, second - first * first))


def fixed_refresh_floor(panel_hz: int = PANEL_HZ) -> tuple[float, float]:
    """Waiting for the next slot of a fixed grid at a uniformly spread phase:
    half a slot of delay and slot / sqrt(12) of judder."""
    slot = 1000 / panel_hz
    return slot / 2, slot / math.sqrt(12)


# --- the simulation ----------------------------------------------------------


@lru_cache(maxsize=256)
def simulate_pacing(inp: PacingInput) -> PacingResult:
    """One streaming pass: each batch is planned, put through the panel and
    measured as soon as the next frame's completion time is known."""
    rng = random.Random(inp.seed)
    m, beta, n = inp.multiplier, inp.plan_factor, inp.frames
    slot = 1000 / inp.panel_hz
    fixed = inp.refresh == "fixed"
    preempt = inp.policy == "preempt"
    spread = math.sqrt(1 - inp.ar1 * inp.ar1)
    state = {"x": 0.0, "drawn": 0}

    def draw() -> float:
        z = rng.gauss(0.0, 1.0)
        first = state["drawn"] == 0
        state["x"] = z if first or inp.ar1 == 0 else inp.ar1 * state["x"] + spread * z
        state["drawn"] += 1
        t = max(inp.mean_ms * (1 + inp.cv * state["x"]), inp.mean_ms / 4)
        return t if inp.limiter_ms is None else max(t, inp.limiter_ms)

    waits: list[float] = []
    first_shown = last_shown = 0.0
    dropped = dropped_rendered = 0
    err_sum = err_sq = 0.0
    done_prev = 0.0  # completion of frame k-1
    predictor = inp.mean_ms
    plan_end = -math.inf
    panel_last = -math.inf
    t = draw()
    for k in range(n):
        done = done_prev + t
        t_next = draw() if k + 1 < n else None
        counted = k >= inp.warmup
        if counted:
            err_sum += t - predictor
            err_sq += (t - predictor) ** 2
        start = done if preempt else max(done, plan_end)
        step = beta * predictor / m
        plan_end = start + beta * predictor
        for j in range(1, m + 1):
            show = start + (j if inp.delay_first else j - 1) * step
            if fixed:
                show = max(math.ceil(show / slot - 1e-9) * slot, panel_last + slot)
            elif show < panel_last + slot:
                show = panel_last + slot
            if preempt and t_next is not None and show > done + t_next:
                if counted:
                    dropped += 1
                    dropped_rendered += j == m
                continue
            panel_last = show
            if counted:
                if not waits:
                    first_shown = show
                last_shown = show
                waits.append(show - (done_prev + j * t / m))
        predictor = inp.alpha * t + (1 - inp.alpha) * predictor
        done_prev = done
        if t_next is not None:
            t = t_next

    count = len(waits)
    latency = math.fsum(waits) / count
    judder = math.sqrt(math.fsum((w - latency) ** 2 for w in waits) / count)
    waits.sort()
    batches = n - inp.warmup
    err_mean = err_sum / batches
    return PacingResult(
        latency_ms=latency,
        judder_ms=judder,
        p99_ms=waits[min(count - 1, math.ceil(0.99 * count) - 1)],
        dropped_share=dropped / (dropped + count),
        shown_per_s=(count - 1) / (last_shown - first_shown) * 1000,
        judder_px=judder * PAN_PX_PER_S / 1000,
        dropped_rendered_share=dropped_rendered / dropped if dropped else 0.0,
        sigma_e_ms=math.sqrt(max(0.0, err_sq / batches - err_mean * err_mean)),
    )


# --- the served tables -------------------------------------------------------


def _metrics(r: PacingResult) -> PacingMetrics:
    return PacingMetrics(
        latency_ms=round(r.latency_ms, 2),
        judder_ms=round(r.judder_ms, 2),
        p99_ms=round(r.p99_ms, 2),
        judder_px=round(r.judder_px, 1),
        dropped_share=round(r.dropped_share, 4),
        shown_per_s=round(r.shown_per_s, 1),
    )


def cap_mean_ms(multiplier: int = MULTIPLIER, fps: int = CAP_FPS) -> float:
    """The mean interval at which ``multiplier`` frames a batch come to
    ``fps`` shown: the cap as DCI-353 models it."""
    return multiplier * 1000 / fps


def base_input() -> PacingInput:
    return PacingInput(mean_ms=mean_frame_ms())


def row_inputs() -> list[tuple[str, str, str, PacingInput, str]]:
    """(id, label, pacer, input, basis) for every row of the table."""
    base = base_input()
    short = replace(base, plan_factor=PLAN_SHORT)
    own_3x = mean_frame_ms(3)
    return [
        ("every", "4X as in the trace", "show every frame", base,
         "Each batch starts when its frame is ready and the batch before has "
         "run its plan."),
        ("short", "4X as in the trace", "plan 5% short", short,
         "The same, with each batch planned over 95% of the predicted interval."),
        ("drop", "4X as in the trace", "drop frames that are late",
         replace(base, policy="preempt"),
         "Each batch starts when its frame is ready. A frame is late if the "
         "panel has not shown it when the next rendered frame completes."),
        ("cap", f"4X capped at {CAP_FPS} a second", "plan 5% short",
         replace(short, mean_ms=cap_mean_ms()),
         "The cap as a slower game: it moves the mean interval to "
         f"{cap_mean_ms():.2f} ms and keeps the 10% wobble about it."),
        ("limiter", f"4X with a limiter that waits ({CAP_FPS} a second)", "plan 5% short",
         replace(short, limiter_ms=cap_mean_ms()),
         "The cap as a limiter: it holds a fast frame back and cannot speed "
         "up a slow one, so no interval is shorter than "
         f"{cap_mean_ms():.2f} ms."),
        ("3x-same", "3X at the same rendered rate", "plan 5% short",
         replace(short, multiplier=3),
         "Three frames a batch at the 4X interval; the rendered frame is held "
         "back two intervals, not three."),
        ("3x-own", f"3X at its own cost ({own_3x:.2f} ms)", "plan 5% short",
         replace(short, multiplier=3, mean_ms=own_3x),
         "The interval the engine gives 3X, on the twin's "
         "straight-line generation time. NVIDIA publishes no 3X time."),
        ("still-every", "4X, no wobble", "show every frame", replace(base, cv=0.0),
         "The trace's even spacing: the rendered frame is held back three "
         "intervals."),
        ("still-short", "4X, no wobble", "plan 5% short", replace(short, cv=0.0),
         "Planning short is not free even here: the panel stretches the plan "
         "back out."),
    ]


def pacing_rows() -> list[PacingRow]:
    out = []
    for rid, label, pacer, inp, basis in row_inputs():
        out.append(
            PacingRow(
                id=rid,
                label=label,
                pacer=pacer,
                multiplier=inp.multiplier,
                mean_ms=round(inp.mean_ms, 3),
                cv=inp.cv,
                utilisation=round(utilisation(inp.multiplier, inp.mean_ms), 4),
                vrr=_metrics(simulate_pacing(inp)),
                fixed=_metrics(simulate_pacing(replace(inp, refresh="fixed"))),
                basis=basis,
            )
        )
    return out


def pacing_curves() -> list[PacingCurve]:
    """Latency and judder against the wobble, one line per pacer, on
    variable refresh. The 10% points are the table's rows."""
    lines = [r for r in row_inputs() if r[0] in ("every", "short", "drop", "cap")]
    out = []
    for rid, label, pacer, inp, _ in lines:
        points = []
        for cv in CV_STEPS:
            r = simulate_pacing(replace(inp, cv=cv))
            points.append(
                PacingPoint(
                    cv=cv,
                    latency_ms=round(r.latency_ms, 2),
                    judder_ms=round(r.judder_ms, 2),
                    dropped_share=round(r.dropped_share, 4),
                )
            )
        name = pacer if rid != "cap" else f"capped at {CAP_FPS} a second, {pacer}"
        out.append(PacingCurve(id=rid, label=name, points=points))
    return out


def run_lengths() -> list[PacingRunLength]:
    base = base_input()
    return [
        PacingRunLength(
            frames=n,
            every_ms=round(simulate_pacing(replace(base, frames=n)).latency_ms, 2),
            short_ms=round(
                simulate_pacing(replace(base, frames=n, plan_factor=PLAN_SHORT)).latency_ms, 2
            ),
        )
        for n in RUN_LENGTHS
    ]


def queueing_added_ms() -> float:
    """What the wobble adds to the plan-5%-short row: its latency less the
    same pacer's latency with no wobble."""
    short = replace(base_input(), plan_factor=PLAN_SHORT)
    return simulate_pacing(short).latency_ms - simulate_pacing(replace(short, cv=0.0)).latency_ms


def kingman_panel_ms() -> float:
    """Kingman with the panel as the server: a batch takes four refresh
    intervals, every time."""
    mean = mean_frame_ms()
    service = panel_batch_ms(MULTIPLIER)
    return kingman_wait(service / mean, CV, 0.0, service)


def kingman_planned(beta: float) -> tuple[float, float | None]:
    """(utilisation, wait) with DCI-353's service time, max(beta P, panel)."""
    mean = mean_frame_ms()
    s, sd = planned_service(MULTIPLIER, mean, CV, beta)
    return s / mean, kingman_wait(s / mean, CV, sd / s, s)


def _diff(closed: float, simulated: float) -> float:
    return round((closed - simulated) / simulated, 3)


def pacing_checks() -> list[PacingCheck]:
    base = base_input()
    sigma = CV * base.mean_ms
    drop = simulate_pacing(replace(base, policy="preempt"))
    free = simulate_pacing(replace(base, policy="preempt", panel_hz=NO_PANEL_HZ))
    still = simulate_pacing(replace(base, cv=0.0))
    still_fixed = simulate_pacing(replace(base, cv=0.0, refresh="fixed"))
    added = queueing_added_ms()
    rho_s, wait_s = kingman_planned(PLAN_SHORT)
    half, rms = fixed_refresh_floor()
    closed_e = sigma_e(CV, base.mean_ms)
    closed_j = judder_no_carry(sigma, MULTIPLIER)
    return [
        PacingCheck(
            id="prediction-error",
            label="How far the predictor misses",
            formula="sigma x sqrt(2 / (2 - alpha))",
            closed=round(closed_e, 3),
            simulated=round(drop.sigma_e_ms, 3),
            unit="ms",
            difference=_diff(closed_e, drop.sigma_e_ms),
            note="Spread of the interval less the prediction, measured over the run.",
        ),
        PacingCheck(
            id="judder-no-carry",
            label="Judder when nothing carries over",
            formula="sigma_e x sqrt((M-1)(2M-1) / (6 M^2))",
            closed=round(closed_j, 3),
            simulated=round(free.judder_ms, 3),
            unit="ms",
            difference=_diff(closed_j, free.judder_ms),
            note=(
                "Against the drop-late pacer with the panel's limit removed. At "
                f"240 Hz the minimum interval raises that row to {drop.judder_ms:.2f} ms."
            ),
        ),
        PacingCheck(
            id="kingman-panel",
            label="Backlog, with the panel as the server",
            formula="rho/(1-rho) x CV^2/2 x 16.67 ms, rho = 16.67/16.87",
            closed=round(kingman_panel_ms(), 2),
            simulated=round(added, 2),
            unit="ms",
            difference=_diff(kingman_panel_ms(), added),
            note=(
                "Against what the wobble adds to the plan-5%-short row over the "
                "same pacer with no wobble."
            ),
        ),
        PacingCheck(
            id="kingman-planned",
            label="Backlog, with the plan's own length as the service time",
            formula="rho/(1-rho) x (CV^2 + c_s^2)/2 x E[S], S = max(0.95 P, 16.67 ms)",
            closed=round(wait_s, 2),
            simulated=round(added, 2),
            unit="ms",
            difference=_diff(wait_s, added),
            note=(
                f"The plan sometimes runs longer than the panel's minimum, so E[S] "
                f"is above 16.67 ms and utilisation is {rho_s:.4f}. The formula "
                "then overshoots: it takes service and arrivals as independent, "
                "and here a long plan follows long intervals."
            ),
        ),
        PacingCheck(
            id="fixed-latency",
            label="Fixed refresh, added delay with no wobble",
            formula="half a refresh interval",
            closed=round(half, 3),
            simulated=round(still_fixed.latency_ms - still.latency_ms, 3),
            unit="ms",
            difference=_diff(half, still_fixed.latency_ms - still.latency_ms),
            note="Fixed 240 Hz less variable refresh, show every frame.",
        ),
        PacingCheck(
            id="fixed-judder",
            label="Fixed refresh, judder with no wobble",
            formula="a refresh interval / sqrt(12)",
            closed=round(rms, 3),
            simulated=round(still_fixed.judder_ms, 3),
            unit="ms",
            difference=_diff(rms, still_fixed.judder_ms),
            note="Fixed 240 Hz, show every frame.",
        ),
    ]


def correlated_points() -> list[PacingPoint]:
    """The plan-5%-short row with neighbouring render times correlated
    (``cv`` here carries the correlation, not the wobble, which stays 10%)."""
    short = replace(base_input(), plan_factor=PLAN_SHORT)
    out = []
    for phi in AR1_STEPS:
        r = simulate_pacing(replace(short, ar1=phi))
        out.append(
            PacingPoint(
                cv=phi,
                latency_ms=round(r.latency_ms, 2),
                judder_ms=round(r.judder_ms, 2),
                dropped_share=round(r.dropped_share, 4),
            )
        )
    return out


INTRO = L(
    novice=(
        "The trace shows 236 pictures in a second on a screen with room for "
        "240, and treats every picture the game draws as taking the same "
        "time. Games are not that steady. Between two drawn pictures the "
        "card makes three more, and it has to decide when to show them "
        "before it knows when the next drawn picture will be ready. When the "
        "guess is wrong the pictures either wait in a line, land unevenly, "
        "or get thrown away. This page works out how much of each, with the "
        "screen nearly full as it is in the trace. Every number here is this "
        "twin's own estimate; NVIDIA publishes none of them."
    ),
    plain=(
        "The trace puts 236 frames into 240 slots and assumes every rendered "
        "frame takes the same 16.87 ms. Real render times vary. The pacer "
        "must schedule three generated frames before it knows when the next "
        "rendered frame will arrive, so a wrong guess costs something: a "
        "queue (more delay), uneven spacing (judder), or dropped frames. "
        "This page measures each cost at the trace's settings. All figures "
        "are the twin's estimates, not NVIDIA's."
    ),
    standard=(
        "The pace step spaces 236 frames over 240 slots, which is exact only "
        "if every rendered frame takes 16.87 ms. Here the render interval "
        "wobbles and the pacer plans each batch of four from an average of "
        "earlier intervals. The error becomes latency, judder or dropped "
        "frames, depending on the pacer. Every figure is an estimate from "
        "the twin's model; NVIDIA publishes the three per-frame times behind "
        "16.87 ms and nothing else used here."
    ),
    technical=(
        "Render interval T ~ N(16.87 ms, CV x 16.87), independent draws; "
        "predictor P is an EWMA (alpha 0.25) that excludes the current "
        "interval; frame j of M is planned at start + (j-1) beta P / M against a "
        "content instant of j T / M past the previous completion. The panel "
        "enforces 4.167 ms between flips (VRR) or its fixed grid. Metrics: "
        "mean and RMS of display minus content. Estimates throughout."
    ),
    expert=(
        "T ~ N(16.87, CV), EWMA predictor alpha 0.25, plan start + (j-1) beta P/M, "
        "panel floor 4.167 ms. Mean and RMS of display minus content. Estimates."
    ),
)

LESSONS = [
    L(
        novice=(
            "With 236 of 240 places taken, the screen has almost no spare "
            "room. One late picture pushes the next one back, and the line "
            "takes a long time to clear because the screen can only show a "
            "picture every 4.17 ms however the card plans. With steady "
            "drawing each picture reaches the screen 12.65 ms behind the "
            "moment it belongs to. With a 10% wobble and every picture "
            "shown, that more than doubles, to about 29 ms."
        ),
        plain=(
            "At 236 of 240 slots the panel is 98.8% busy. A late frame starts "
            "a backlog that drains slowly, because the panel's 4.167 ms "
            "minimum interval sets the drain rate. Showing every frame takes "
            "latency from 12.65 ms to about 29 ms."
        ),
        standard=(
            "Near the ceiling the pacer cannot catch up. The panel is a queue "
            "at 98.8% utilisation, so a late frame starts a backlog that "
            "drains at the panel's 4.167 ms minimum interval whatever the "
            "plan says. Showing every frame takes latency from 12.65 ms, the "
            "three intervals the rendered frame is held back, to 28.82 ms "
            "with 8.34 ms of judder."
        ),
        technical=(
            "Utilisation 16.67/16.87 = 0.988. Backlog drains at 0.2 ms a "
            "batch, so excursions last tens of batches. Show-every-frame: "
            "28.82 ms latency against 12.65 ms with no wobble, 8.34 ms RMS "
            "judder at CV 10%."
        ),
        expert="rho 0.988: 28.82 ms (12.65 at CV 0), 8.34 ms judder at CV 10%.",
    ),
    L(
        novice=(
            "Planning each batch a little short does not fix it. The card "
            "can ask for pictures closer together, but the screen will not "
            "show them faster than its limit, so the line still forms. The "
            "delay comes down to about 20 ms and the unevenness barely moves."
        ),
        plain=(
            "Planning 5% short helps the delay (19.61 ms) and barely helps "
            "judder (7.88 ms). The plan asks for less than the panel's "
            "minimum interval, so the panel sets the pace anyway."
        ),
        standard=(
            "Planning 5% short does not buy headroom. The plan then asks for "
            "4.01 ms between frames, under the panel's 4.167 ms, so the panel "
            "is the server: 19.61 ms and 7.88 ms of judder. Kingman's formula "
            "with the panel as the server predicts the backlog the simulation "
            "shows."
        ),
        technical=(
            "beta 0.95: planned spacing 4.007 ms < 4.167 ms, panel-limited. "
            "Latency 19.61 ms, judder 7.88 ms. Kingman (c_s = 0, S = 16.67 ms) "
            "agrees with the added wait within a few percent."
        ),
        expert="beta 0.95: 19.61 / 7.88 ms; Kingman panel form within 5%.",
    ),
    L(
        novice=(
            "What does fix it is leaving room. Ask for 225 pictures a second "
            "on a 240 screen, or make two extra pictures instead of three, "
            "and the unevenness falls from about 8 ms to about 1.5 ms with "
            "nothing thrown away. Throwing away a picture that is still "
            "waiting when the next batch is ready is smoother still, and in "
            "this model it costs about one picture in fifty-six. The one "
            "lost is nearly always a picture the game really drew."
        ),
        plain=(
            "Headroom is the fix. Capping output at 225 a second, or using "
            "3X, cuts judder from about 8 ms to about 1.5 ms and drops "
            "nothing. Dropping late frames gets to 1.00 ms and loses 1.8% of "
            "frames, nearly all of them rendered ones."
        ),
        standard=(
            "Headroom is the fix, not a better predictor. A cap 6% under the "
            "panel, or 3X, turns 8 ms of judder into about 1.5 ms without "
            "losing a frame. Dropping late frames reaches 1.00 ms and loses "
            "1.8% of frames; a batch ends on its rendered frame, so that is "
            "the one a late batch loses."
        ),
        technical=(
            "Cap at 225/s (rho 0.9375): 14.25 / 1.55 ms. 3X at the same "
            "rendered rate (rho 0.741): 11.85 / 1.26 ms. Preempt: 13.76 / "
            "1.00 ms with 1.8% dropped, 99% of them the batch's last "
            "(rendered) frame."
        ),
        expert="Cap 225: 14.25 / 1.55 ms. 3X: 11.85 / 1.26. Preempt: 13.76 / 1.00 ms, 1.8% dropped.",
    ),
    L(
        novice=(
            "A screen that only changes on a fixed beat adds its own cost "
            "even when the game is perfectly steady: each picture waits for "
            "the next beat, about 2 ms on average, and not always the same "
            "amount. A screen that can change when the picture is ready has "
            "neither cost."
        ),
        plain=(
            "A fixed 240 Hz panel adds a floor with no wobble at all: half a "
            "slot of delay (2.08 ms) and 1.20 ms of judder, because each "
            "frame waits for the next slot. Variable refresh removes both."
        ),
        standard=(
            "Fixed refresh adds a floor. With no wobble a fixed 240 Hz panel "
            "adds half a slot of mean delay, 2.08 ms, and slot/sqrt(12) = "
            "1.20 ms of judder; variable refresh inside its range adds "
            "neither."
        ),
        technical=(
            "Fixed grid, uniform phase: +slot/2 = 2.083 ms latency, "
            "slot/sqrt(12) = 1.203 ms RMS. VRR: zero for both at CV 0."
        ),
        expert="Fixed grid: +2.083 ms, 1.203 ms RMS at CV 0.",
    ),
]

RUN_LENGTH_NOTE = L(
    novice=(
        "One row never fully settles. When the card shows every picture and "
        "plans at exactly its average, the line has no spare room to drain, "
        "so a longer test finds a slightly longer line. It grows slowly: "
        "under 3 ms more for a test fifty times as long. The 29 ms in the "
        "table belongs to a test of 20,000 drawn pictures."
    ),
    plain=(
        "The show-every-frame row depends on how long the run is. With no "
        "headroom in the plan the backlog has no steady value; it creeps up "
        "with run length, by under 3 ms between 2,000 and 100,000 rendered "
        "frames. The table's 28.82 ms is the 20,000-frame figure."
    ),
    standard=(
        "The show-every-frame row is a 20,000-frame figure and grows with "
        "run length, slowly. Planned service equals the arrival mean, so the "
        "queue has no steady state; but the predictor follows the intervals, "
        "which keeps the backlog near a slowly rising level instead of "
        "letting it run away. The plan-5%-short row does settle."
    ),
    technical=(
        "beta = 1: the plan backlog is a stationary sum reflected at zero, "
        "so its mean rises like sqrt(2 ln n) times about 3 ms, not like "
        "sqrt(n). beta = 0.95 is stationary. DCI-353 said the beta = 1 queue "
        "does not settle; that holds, at this much slower rate."
    ),
    expert="beta 1: no steady state, growth ~ sqrt(ln n). beta 0.95: stationary.",
)

ASSUMPTIONS = L(
    novice=(
        "What is assumed, none of it from NVIDIA: how much the drawing time "
        "varies (10%), that each drawing time is independent of the last, "
        "how the card guesses the next one (an average that leans a quarter "
        "on the newest), that the first made-up picture is shown the moment "
        "it is ready, and that a made-up picture belongs to the moment "
        "halfway, a quarter or three quarters between two drawn ones. The "
        "movement on screen is taken as one screen width a second; slower "
        "movement shrinks the pixel figures in proportion. What is NVIDIA's: "
        "the 12.5 ms scene is the twin's, and the 1.05 ms and 3.32 ms model "
        "times on top of it are NVIDIA's for the RTX 5090 at 4K."
    ),
    plain=(
        "Assumed, not sourced: a 10% wobble, independent render times, an "
        "exponential-average predictor with weight 0.25, the first generated "
        "frame presented at once, content instants "
        "evenly spaced between rendered frames, and a pan of 3,840 pixels a "
        "second for the pixel figures. Sourced: NVIDIA's 1.05 ms Super "
        "Resolution and 3.32 ms 4X frame generation times on the RTX 5090 at "
        "4K. The 12.5 ms render time is the twin's standard scene."
    ),
    standard=(
        "Estimated: the 10% coefficient of variation, independence between "
        "frames, the exponential-average predictor and its weight of 0.25, "
        "the 5% plan margin, the 225 a second cap and the 3,840 px/s pan. "
        "NVIDIA does not publish its flip-metering predictor. Sourced: 1.05 "
        "ms and 3.32 ms per rendered frame (NVIDIA, RTX 5090, 4K); the 12.5 "
        "ms render is the twin's standard scene. Correlated render times "
        "make every queueing row worse; the table uses independent draws."
    ),
    technical=(
        "Estimates: CV 0.10, i.i.d. normal intervals floored at mean/4, EWMA "
        "alpha 0.25 excluding the current interval, beta 0.95, cap 225/s "
        "modelled as a shifted mean, pan 3,840 px/s, seed 351, 20,000 "
        "frames, 100 warm-up. Sourced: SR 1.05 ms, FG 4X 3.32 ms (NVIDIA "
        "programming guides, RTX 5090, 4K)."
    ),
    expert=(
        "Estimates: CV, i.i.d., EWMA 0.25, beta, cap, pan. Sourced: SR 1.05 "
        "ms, FG 3.32 ms."
    ),
)

_SOURCES = [
    PacingSource(
        label="NVIDIA, DLSS Frame Generation programming guide (4x cost 3.32 ms, RTX 5090, 4k)",
        url="https://github.com/NVIDIA/DLSS/blob/main/doc/DLSS-FG%20Programming%20Guide.pdf",
    ),
    PacingSource(
        label="NVIDIA, DLSS Super Resolution programming guide (Preset M 1.05 ms, RTX 5090, 3840x2160)",
        url="https://github.com/NVIDIA/DLSS/blob/main/doc/DLSS_Programming_Guide_Release.pdf",
    ),
]


@lru_cache(maxsize=1)
def pacing() -> PacingResponse:
    """Everything ``GET /api/pacing`` serves."""
    w, h = render_size(MODE)
    mean = mean_frame_ms()
    return PacingResponse(
        title="When render times wobble",
        intro=INTRO,
        lessons=LESSONS,
        run_length_note=RUN_LENGTH_NOTE,
        assumptions=ASSUMPTIONS,
        inputs=PacingInputs(
            multiplier=MULTIPLIER,
            render_ms=render_us_per_frame(SCENE, w, h) / 1000,
            upscale_ms=UPSCALE_US_PER_FRAME / 1000,
            generate_ms=NVIDIA_FG_US_4K_RTX_5090[MULTIPLIER] / 1000,
            mean_ms=mean,
            rendered_per_s=round(1000 / mean, 1),
            shown_per_s=round(MULTIPLIER * 1000 / mean, 1),
            panel_hz=PANEL_HZ,
            slot_ms=round(1000 / PANEL_HZ, 3),
            utilisation=round(utilisation(MULTIPLIER, mean), 4),
            hold_back_intervals=hold_back_intervals(MULTIPLIER, True),
            hold_back_ms=round(hold_back_intervals(MULTIPLIER, True) * mean / MULTIPLIER, 3),
            cv=CV,
            alpha=ALPHA,
            plan_short=PLAN_SHORT,
            cap_fps=CAP_FPS,
            seed=SEED,
            frames=FRAMES,
            warmup=WARMUP,
            pan_px_per_s=PAN_PX_PER_S,
        ),
        rows=pacing_rows(),
        curves=pacing_curves(),
        checks=pacing_checks(),
        run_lengths=run_lengths(),
        correlated=correlated_points(),
        sources=_SOURCES,
    )
