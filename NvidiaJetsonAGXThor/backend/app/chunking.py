"""Deadline or buffer (DCI-203): the chunked reading of the same loop.

The trace in ``engine.py`` is one design: call the model every tick and use
the answer before the next one. This module works out the other design the
model's output allows. The policy is called every ``h`` ticks, returns a
chunk of future actions, and the robot keeps playing the last chunk while
the next one is computed. Same purity rule as the engine: arithmetic only,
no IO, no timers, no random numbers.

Nothing here is in the default trace. Stage times and watts are read from
the engine, never typed again. What is added:

* ``SIGMA_*``: the spread of inference time, modelled as log-normal about
  the median, ``X * exp(sigma * Z)``. **Estimate.** NVIDIA's Jetson AI Lab
  recipe prints one spread, mean 41.0 ± 1.8 ms against a median of 39.9 ms
  over 20 timed calls, which is too few to fix a tail.
* The action spacing, one action per 50 ms tick. **Assumption** that matches
  the 20 fps of the LIBERO demonstration data the timed checkpoint was
  tuned on. NVIDIA's real-robot guide recommends 30 FPS execution.
* The chunk length. 40 is the base GR00T N1.7 model's action horizon. The
  LIBERO checkpoint NVIDIA times returns 16 actions per call.
* The module's idle draw while nothing runs, the engine's 42 W slack figure.
  **Illustrative**, like every stage wattage.
"""

from __future__ import annotations

import math

from .engine import (
    ACTIONS_PER_CHUNK,
    INFERENCE_PHASES,
    PERIOD_US,
    _SLACK,
    _ceil_div,
    _work_stages,
)
from .leveling import L
from .models import (
    BufferSetup,
    ChunkMode,
    ChunkPlan,
    ChunkingResponse,
    CorrelatedMisses,
    SourceLink,
    SyncMissRow,
)
from .scenarios import _ledger as overrun_ledger

#: Spreads tabulated (log-normal sigma). Estimates.
SIGMAS = (0.02, 0.04, 0.08)
SIGMA_DEFAULT = 0.04
SIGMA_WORST = 0.08

#: The Jetson AI Lab recipe's printed mean and standard deviation, ms
#: (20 timed calls; the median is the engine's 39.9 ms).
NVIDIA_MEAN_MS = 41.0
NVIDIA_STD_MS = 1.8

#: GPU clocks of NVIDIA's MAXN and 120W stock modes, MHz.
MAXN_GPU_MHZ = 1575
MODE_120W_GPU_MHZ = 1386

#: Actions the LIBERO checkpoint NVIDIA times returns per call
#: (processor_config.json, ``libero_sim`` action delta_indices 0..15).
TIMED_CHECKPOINT_ACTIONS = 16

#: What NVIDIA's own tools execute per call (``--execution-horizon``).
EVAL_DEFAULT_HORIZON = 16
REALTIME_HORIZON = 8

#: Re-plan intervals served.
H_MAX = ACTIONS_PER_CHUNK


# --- read from the engine -------------------------------------------------

def _stages() -> list[dict]:
    return _work_stages()


def _inference(stages: list[dict]) -> list[dict]:
    return [s for s in stages if s["phase"] in INFERENCE_PHASES]


def inference_ms() -> float:
    """NVIDIA's end-to-end call, as the engine charges it."""
    return sum(s["us"] for s in _inference(_stages())) / 1000


def inference_uj() -> int:
    return sum(s["us"] * s["watts"] for s in _inference(_stages()))


def _before_inference_us() -> int:
    """Tick, sense and ingest: from the period's start to the model call."""
    total = 0
    for s in _stages():
        if s["phase"] in INFERENCE_PHASES:
            return total
        total += s["us"]
    return total


def _check_us() -> int:
    return next(s["us"] for s in _stages() if s["phase"] == "check")


def _other_us() -> int:
    """Every stage of a tick that is not the model."""
    return sum(s["us"] for s in _stages() if s["phase"] not in INFERENCE_PHASES)


def _other_uj() -> int:
    return sum(
        s["us"] * s["watts"]
        for s in _stages()
        if s["phase"] not in INFERENCE_PHASES
    )


def idle_watts() -> int:
    return _SLACK["watts"]


def capped_inference(cap_watts: int) -> tuple[float, int]:
    """(ms, µJ) of the model call under the twin's cap model."""
    us = uj = 0
    for s in _inference(_stages()):
        t = (
            _ceil_div(s["us"] * s["watts"], cap_watts)
            if s["watts"] > cap_watts
            else s["us"]
        )
        us += t
        uj += t * min(s["watts"], cap_watts)
    return us / 1000, uj


def clock_scaled_inference() -> tuple[float, int]:
    """(ms, µJ) in 120W if inference is bound by the GPU clock. Stage watts
    are left as they are, so the energy is an upper estimate."""
    us = uj = 0
    for s in _inference(_stages()):
        t = _ceil_div(s["us"] * MAXN_GPU_MHZ, MODE_120W_GPU_MHZ)
        us += t
        uj += t * s["watts"]
    return us / 1000, uj


# --- the arithmetic ---------------------------------------------------------

def _tail(z: float) -> float:
    """P(Z > z) for a standard normal Z."""
    return 0.5 * math.erfc(z / math.sqrt(2))


def exceed_probability(sigma: float, x_ms: float, limit_ms: float) -> float:
    """P(X·exp(sigma·Z) > limit)."""
    if limit_ms <= 0:
        return 1.0
    return _tail(math.log(limit_ms / x_ms) / sigma)


def sync_limit_ms() -> float:
    """The longest model call a synchronous tick can hold: T − W0."""
    return (PERIOD_US - _other_us()) / 1000


def sync_miss_probability(sigma: float, x_ms: float) -> float:
    """The synchronous loop misses a tick when W0 + X > T."""
    return exceed_probability(sigma, x_ms, sync_limit_ms())


def dry_limit_ms(h: int, horizon: int, spacing_ms: float) -> float:
    """The longest model call that still lands before the buffer empties."""
    return (horizon - h) * spacing_ms - (
        _before_inference_us() + _check_us()
    ) / 1000


def max_replan_interval(x_ms: float, horizon: int, spacing_ms: float) -> int:
    """The largest h that does not run dry at the median time (0 if none)."""
    h = 0
    while h + 1 < horizon and x_ms <= dry_limit_ms(h + 1, horizon, spacing_ms):
        h += 1
    return h


def chunk_plan(
    h: int,
    x_ms: float,
    horizon: int = ACTIONS_PER_CHUNK,
    spacing_ms: float = PERIOD_US / 1000,
    call_uj: int | None = None,
) -> ChunkPlan:
    """Re-plan every ``h`` action ticks with a call of ``x_ms``.

    ``call_uj`` is the call's energy; by default the engine's (the cap model:
    the same joules, taking longer). Every non-inference stage runs on every
    tick. The rest of the interval draws the idle wattage. When the check and
    actuate of one tick overlap the next call, the same formula takes one
    idle baseline back out of the overlap (an estimate).
    """
    if h < 1:
        raise ValueError("h must be at least 1")
    if call_uj is None:
        call_uj = inference_uj()
    before = _before_inference_us() / 1000
    interval = h * spacing_ms
    feasible = interval > before + x_ms
    dry = x_ms > dry_limit_ms(h, horizon, spacing_ms)
    plan = ChunkPlan(
        h=h,
        feasible=feasible,
        runs_dry=dry,
        gpu_duty=round(x_ms / interval, 3),
        underrun_probability=exceed_probability(
            SIGMA_WORST, x_ms, dry_limit_ms(h, horizon, spacing_ms)
        ),
        overlap_probability=exceed_probability(
            SIGMA_DEFAULT, x_ms, interval - before
        ),
    )
    if not feasible or dry:
        return plan
    delay = math.ceil((before + x_ms + _check_us() / 1000) / spacing_ms - 1e-9)
    idle_ms = h * (spacing_ms - _other_us() / 1000) - x_ms
    energy_uj = h * _other_uj() + call_uj + idle_ms * 1000 * idle_watts()
    plan.delay_ticks = delay
    plan.mean_age_ms = round(delay * spacing_ms + (h - 1) * spacing_ms / 2, 1)
    plan.max_age_ms = round(delay * spacing_ms + (h - 1) * spacing_ms, 1)
    plan.average_watts = round(energy_uj / (interval * 1000), 2)
    return plan


def correlated_misses(
    persistence: float,
    hot_share: float = 0.1,
    hot_factor: float = 1.075,
    sigma: float = SIGMA_DEFAULT,
) -> CorrelatedMisses:
    """A two-state (cool, hot) Markov chain over ticks. ``persistence`` is
    the lag-1 correlation of the state. All four inputs are illustrative.

    With miss probabilities ``p_c`` and ``p_h`` in the two states and hot
    share ``q``: the miss rate is ``p = (1−q)p_c + q·p_h`` whatever the
    persistence, P(two in a row) is ``p² + persistence·q(1−q)(p_h−p_c)²``,
    and the mean run of misses is ``p / (p − P2)``.
    """
    x = inference_ms()
    p_c = sync_miss_probability(sigma, x)
    p_h = sync_miss_probability(sigma, x * hot_factor)
    p = (1 - hot_share) * p_c + hot_share * p_h
    two = p * p + persistence * hot_share * (1 - hot_share) * (p_h - p_c) ** 2
    return CorrelatedMisses(
        persistence=persistence,
        miss_probability=p,
        two_in_a_row_probability=two,
        mean_run_ticks=round(p / (p - two), 3),
        pairs_per_hour=round(two * 3600 * 1_000_000 / PERIOD_US, 1),
    )


# --- the served table ----------------------------------------------------

def _mode_specs() -> list[dict]:
    x = inference_ms()
    x_clock, uj_clock = clock_scaled_inference()
    x90, uj90 = capped_inference(90)
    x70, uj70 = capped_inference(70)
    over = _inference(overrun_ledger())
    return [
        dict(id="maxn", label="MAXN or 120W, the twin's cap model", x=x,
             uj=inference_uj(), horizon=ACTIONS_PER_CHUNK,
             basis="NVIDIA's time, measured in MAXN. The 120W reading is the "
                   "twin's cap model."),
        dict(id="120w-clock", label="120W, if inference is GPU-bound",
             x=x_clock, uj=uj_clock, horizon=ACTIONS_PER_CHUNK,
             basis="Estimate: NVIDIA's time scaled by its two GPU clocks, "
                   "1,575 / 1,386 MHz. Watts unchanged, so power is an upper "
                   "estimate."),
        dict(id="90w", label="90W", x=x90, uj=uj90, horizon=ACTIONS_PER_CHUNK,
             basis="Estimate: the twin's cap model."),
        dict(id="70w", label="70W", x=x70, uj=uj70, horizon=ACTIONS_PER_CHUNK,
             basis="Estimate: the twin's cap model."),
        dict(id="n16", label="N1.6, plain TensorRT (loop-overruns)",
             x=sum(s["us"] for s in over) / 1000,
             uj=sum(s["us"] * s["watts"] for s in over),
             horizon=TIMED_CHECKPOINT_ACTIONS,
             basis="NVIDIA's stage times; a 16-action horizon, N1.6's own."),
    ]


def plan_table() -> list[ChunkMode]:
    return [
        ChunkMode(
            id=m["id"],
            label=m["label"],
            inference_ms=round(m["x"], 3),
            horizon=m["horizon"],
            basis=m["basis"],
            sync_misses=[
                SyncMissRow(
                    sigma=s,
                    miss_probability=sync_miss_probability(s, m["x"]),
                )
                for s in SIGMAS
            ],
            max_replan_interval=max_replan_interval(
                m["x"], m["horizon"], PERIOD_US / 1000
            ),
            plans=[
                chunk_plan(h, m["x"], m["horizon"], call_uj=m["uj"])
                for h in range(1, H_MAX + 1)
            ],
        )
        for m in _mode_specs()
    ]


def buffer_setups() -> list[BufferSetup]:
    """The dry condition under other chunk lengths and action rates."""
    x = inference_ms()
    x70 = capped_inference(70)[0]
    setups = (
        ("40 actions, 20 per second", ACTIONS_PER_CHUNK, 20,
         "This page's assumption: the base model's horizon, one action a tick."),
        ("16 actions, 20 per second", TIMED_CHECKPOINT_ACTIONS, 20,
         "The LIBERO checkpoint NVIDIA times, at its data's 20 fps."),
        ("40 actions, 30 per second", ACTIONS_PER_CHUNK, 30,
         "The base horizon at the 30 FPS NVIDIA's real-robot guide recommends."),
        ("16 actions, 30 per second", TIMED_CHECKPOINT_ACTIONS, 30,
         "The short chunk at 30 FPS."),
    )
    return [
        BufferSetup(
            label=label,
            horizon=horizon,
            actions_per_second=rate,
            max_h_maxn=max_replan_interval(x, horizon, 1000 / rate),
            max_h_70w=max_replan_interval(x70, horizon, 1000 / rate),
            basis=basis,
        )
        for label, horizon, rate, basis in setups
    ]


INTRO = L(
    novice=(
        "The robot on this page asks its AI model for new movements every "
        "twentieth of a second and waits for the answer. That is one way to "
        "build it. The model hands back a whole run of future movements each "
        "time, so the robot can carry on with the run it already has while "
        "the next one is worked out. Then a slow answer costs nothing as long "
        "as the stored movements last. What it costs instead is freshness: a "
        "movement made from a picture taken a while ago. Choose below how "
        "often the robot asks again."
    ),
    standard=(
        "The cycle above is one design: call the model every tick and use the "
        "answer before the next one. The model returns a chunk of future "
        "actions, so a robot can instead call it every h ticks and keep "
        "playing the last chunk meanwhile. The deadline then becomes the "
        "length of what is left in the buffer. The costs move to the age of "
        "the observation behind each action and to the energy the GPU "
        "spends. The loop still closes on the robot in both designs."
    ),
    expert=(
        "Synchronous versus chunked. Deadline becomes buffer depth; the "
        "price is observation age and GPU energy. On-robot either way."
    ),
)

ASSUMPTIONS = L(
    novice=(
        "Some of this is measured by NVIDIA and some is assumed. NVIDIA "
        "gives the model's running time. The spread of that time, one stored "
        "movement every twentieth of a second, and the power used are this "
        "model's estimates. The version NVIDIA timed returns 16 movements a "
        "time, not 40, and NVIDIA's own tools use 8 or 16 of them before "
        "asking again. The last table shows what that changes."
    ),
    standard=(
        "NVIDIA's numbers: the 39.9 ms median (mean 41.0 ± 1.8 ms over 20 "
        "calls), the base model's 40-action horizon, the two GPU clocks, and "
        "the execution horizon its tools use, 16 by default in open-loop "
        "evaluation and 8 as a common real-time choice. Estimates: the "
        "log-normal spread, one action per 50 ms tick, the capped and "
        "clock-scaled times, and every watt. The LIBERO checkpoint NVIDIA "
        "times returns 16 of the model's 40 actions, and its real-robot "
        "guide recommends executing 30 a second; the last table gives the "
        "buffer condition for those."
    ),
    expert=(
        "Sourced: 39.9 ms median, 41.0 ± 1.8 ms (n = 20), H = 40 base and "
        "16 LIBERO, clocks, execution horizon 16/8. Estimated: sigma, "
        "spacing, caps, watts."
    ),
)

AGE_NOTE = L(
    novice=(
        "Old pictures make worse movements. How much worse depends on the "
        "task, and this model has no way to know, so it reports how old they "
        "are and stops there."
    ),
    standard=(
        "A stale action has a cost that only a task model can price. This "
        "page reports observation age and adds no penalty. A robot with a "
        "stocked buffer keeps moving; whether an old action is still good "
        "enough is a question for closed-loop testing."
    ),
    expert="Age reported, not priced; closed-loop success not modelled.",
)

_SOURCES = [
    SourceLink(
        label="Jetson AI Lab, GR00T N1.7 on Thor (median, mean and spread)",
        url="https://www.jetson-ai-lab.com/tutorials/groot_n17_on_thor/",
    ),
    SourceLink(
        label="Isaac-GR00T policy guide (execution horizon)",
        url="https://github.com/NVIDIA/Isaac-GR00T/blob/main/getting_started/policy.md",
    ),
    SourceLink(
        label="Isaac-GR00T real-world deployment guide (30 FPS, asynchronous inference)",
        url="https://github.com/NVIDIA/Isaac-GR00T/blob/main/getting_started/real_world_deployment.md",
    ),
    SourceLink(
        label="GR00T-N1.7-LIBERO libero_10 processor configuration (16 actions)",
        url="https://huggingface.co/nvidia/GR00T-N1.7-LIBERO/blob/main/libero_10/processor_config.json",
    ),
    SourceLink(
        label="Isaac-GR00T LIBERO demonstration data (20 fps)",
        url="https://github.com/NVIDIA/Isaac-GR00T/blob/main/demo_data/libero_demo/meta/info.json",
    ),
]


def chunking() -> ChunkingResponse:
    """Everything ``GET /api/chunking`` serves."""
    return ChunkingResponse(
        period_ms=PERIOD_US / 1000,
        horizon=ACTIONS_PER_CHUNK,
        sync_limit_ms=sync_limit_ms(),
        sigma=SIGMA_DEFAULT,
        sigma_from_nvidia_spread=round(NVIDIA_STD_MS / NVIDIA_MEAN_MS, 3),
        eval_default_horizon=EVAL_DEFAULT_HORIZON,
        realtime_horizon=REALTIME_HORIZON,
        intro=INTRO,
        assumptions=ASSUMPTIONS,
        age_note=AGE_NOTE,
        modes=plan_table(),
        buffers=buffer_setups(),
        correlation=[correlated_misses(r) for r in (0.0, 0.9, 0.99)],
        sources=_SOURCES,
    )
