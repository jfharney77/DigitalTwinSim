"""How many colleagues one deskside box serves (DCI-165). Pure.

The trace follows one task that found two ahead of it. This module asks the
sizing question the trace cannot: with tasks arriving at random over a day,
how long does one wait as the workgroup grows, and what changes if the model
decodes several tasks together.

* One task at a time is an M/D/1 queue (random arrivals, one fixed service
  time), which has a closed form: ``md1_wait``.
* Batched decode is simulated: up to ``batch`` tasks share the model, each
  running at 1 / (1 + c(b - 1)) of its solo speed, the rest waiting in order
  (``ps_batched``). The arrivals are seeded, so the answer is the same every
  time it is asked.

The service time is read from the trace (its task time less its queue wait).
``c`` is not measured: 0.15 and 0.30 are estimates, and one ``c`` treats
reading the prompt, generating and the tool calls alike.

What the serving software does, as read on 12 December 2026: NemoClaw's
default local server is Ollama, whose FAQ gives one parallel request per model
as the default outside Apple hardware; vLLM, which NemoClaw also supports,
batches continuously, and its NemoClaw profiles allow one to four sequences at
once. So one at a time is a real configuration and so is four together.
"""

from __future__ import annotations

from collections import deque
from functools import lru_cache
from math import inf, log
from typing import NamedTuple

from .engine import simulate
from .leveling import L
from .models import (
    CapacityLimit,
    CapacityMode,
    CapacityResponse,
    CapacityRow,
    SourceLink,
)

BATCH = 4
C_VALUES = [0.15, 0.30]  # estimates
SEED = 1
ARRIVALS = 20_000  # simulated tasks behind each served figure
COLLEAGUE_CHOICES = [2, 5, 10, 15, 20, 25, 30, 40]
RATE_CHOICES = [1, 2, 3, 4]  # tasks per person per hour
DEFAULT_COLLEAGUES = 10
DEFAULT_RATE = 3  # 30 tasks an hour, whose mean wait is near the trace's 48 s


class Stats(NamedTuple):
    mean_wait_s: float  # waiting for a place on the model
    mean_response_s: float  # arrival to finish
    p90_response_s: float


def arrival_times(rate_per_hour: float, seed: int, n: int) -> list[float]:
    """``n`` Poisson arrival times in seconds. The uniform draws come from a
    SplitMix64 sequence written out here, so the module needs no ``random``
    and the same seed gives the same arrivals everywhere."""
    mask = (1 << 64) - 1
    state, clock, times = seed & mask, 0.0, []
    mean_gap = 3600 / rate_per_hour
    for _ in range(n):
        state = (state + 0x9E3779B97F4A7C15) & mask
        z = state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & mask
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & mask
        uniform = ((z ^ (z >> 31)) >> 11) / (1 << 53)  # in [0, 1)
        clock -= log(1.0 - uniform) * mean_gap
        times.append(clock)
    return times


def service_seconds() -> float:
    """One task alone on the box: the trace's task time less its wait."""
    last = simulate()[-1]
    return round(last.task_seconds - last.queue_wait_seconds, 3)


def offered_load(rate_per_hour: float, service_s: float) -> float:
    return rate_per_hour * service_s / 3600


def md1_wait(rate_per_hour: float, service_s: float) -> float:
    """Mean seconds waiting in an M/D/1 queue; ``inf`` once it cannot keep up."""
    rho = offered_load(rate_per_hour, service_s)
    if rho >= 1:
        return inf
    return rho * service_s / (2 * (1 - rho))


@lru_cache(maxsize=4096)
def ps_batched(
    rate_per_hour: float,
    service_s: float,
    batch: int = BATCH,
    c: float = C_VALUES[0],
    seed: int = SEED,
    n: int = ARRIVALS,
) -> Stats:
    """Simulate ``n`` Poisson arrivals. All tasks on the model do the same
    work at the same speed, so they finish in the order they were admitted."""
    if rate_per_hour <= 0:
        return Stats(0.0, service_s, service_s)
    if offered_load(rate_per_hour, service_s) >= batch / (1 + c * (batch - 1)):
        return Stats(inf, inf, inf)
    arrivals = arrival_times(rate_per_hour, seed, n)

    now = done_work = 0.0  # done_work: solo-seconds each running task has had
    running: deque[tuple[float, float]] = deque()  # (finishes at work, arrived)
    waiting: deque[float] = deque()
    waits = 0.0
    responses: list[float] = []
    nxt = 0
    while len(responses) < n:
        slow = 1 + c * (len(running) - 1) if running else 1.0
        finish_at = now + (running[0][0] - done_work) * slow if running else inf
        if nxt < n and arrivals[nxt] < finish_at:
            t = arrivals[nxt]
            if running:
                done_work += (t - now) / slow
            now = t
            if len(running) < batch:
                running.append((done_work + service_s, t))
            else:
                waiting.append(t)
            nxt += 1
            continue
        done_work, arrived = running.popleft()
        now = finish_at
        responses.append(now - arrived)
        if waiting:
            queued = waiting.popleft()
            waits += now - queued
            running.append((done_work + service_s, queued))
    responses.sort()
    return Stats(waits / n, sum(responses) / n, responses[(9 * n) // 10])


def extra_seconds(
    rate_per_hour: float,
    service_s: float,
    batch: int = 1,
    c: float = 0.0,
    seed: int = SEED,
    n: int = ARRIVALS,
) -> float:
    """Mean seconds a task takes beyond running alone: the wait, plus the
    slowdown from sharing. One at a time it is the closed-form wait."""
    if batch == 1:
        return md1_wait(rate_per_hour, service_s)
    return ps_batched(rate_per_hour, service_s, batch, c, seed, n).mean_response_s - service_s


def colleagues(
    tasks_per_person_hour: float,
    target_wait_s: float,
    service_s: float,
    batch: int = 1,
    c: float = 0.0,
    seed: int = SEED,
    n: int = ARRIVALS,
) -> int:
    """The largest workgroup whose tasks lose no more than ``target_wait_s``
    on average to waiting and sharing."""

    def ok(people: int) -> bool:
        rate = people * tasks_per_person_hour
        return extra_seconds(rate, service_s, batch, c, seed, n) <= target_wait_s

    low, high = 0, 1
    while ok(high):
        low, high = high, high * 2
    while high - low > 1:
        mid = (low + high) // 2
        if ok(mid):
            low = mid
        else:
            high = mid
    return low


def _finite(value: float) -> float | None:
    return None if value == inf else round(value, 1)


def _row(rate: int, service_s: float) -> CapacityRow:
    wait = md1_wait(rate, service_s)
    modes = [CapacityMode(
        batch=1, c=0.0, keeps_up=wait != inf,
        mean_wait_s=_finite(wait),
        mean_response_s=_finite(wait + service_s),
        p90_response_s=None,
    )]
    for c in C_VALUES:
        stats = ps_batched(rate, service_s, BATCH, c)
        modes.append(CapacityMode(
            batch=BATCH, c=c, keeps_up=stats.mean_response_s != inf,
            mean_wait_s=_finite(stats.mean_wait_s),
            mean_response_s=_finite(stats.mean_response_s),
            p90_response_s=_finite(stats.p90_response_s),
        ))
    return CapacityRow(
        tasks_per_hour=rate,
        utilisation=round(offered_load(rate, service_s), 3),
        modes=modes,
    )


OLLAMA_FAQ_URL = "https://raw.githubusercontent.com/ollama/ollama/main/docs/faq.mdx"
VLLM_URL = "https://docs.vllm.ai/en/latest/"
NEMOCLAW_CHOOSE_URL = "https://docs.nvidia.com/nemoclaw/user-guide/openclaw/inference/local-inference/choose-local-inference-server.md"  # noqa: E501
NEMOCLAW_VLLM_URL = "https://docs.nvidia.com/nemoclaw/user-guide/openclaw/inference/local-inference/set-up-vllm.md"  # noqa: E501

SOURCES = [
    SourceLink(label="NVIDIA NemoClaw: choose a local inference server (Ollama is the default)",
               url=NEMOCLAW_CHOOSE_URL),
    SourceLink(label="NVIDIA NemoClaw: set up vLLM (concurrent sequences per profile)",
               url=NEMOCLAW_VLLM_URL),
    SourceLink(label="Ollama FAQ: OLLAMA_NUM_PARALLEL and request queuing", url=OLLAMA_FAQ_URL),
    SourceLink(label="vLLM documentation: continuous batching of incoming requests", url=VLLM_URL),
]


@lru_cache(maxsize=1)
def capacity_response() -> CapacityResponse:
    """Built on first use: the batched rows are simulations."""
    service = service_seconds()
    trace = simulate()
    rates = sorted({p * r for p in COLLEAGUE_CHOICES for r in RATE_CHOICES})
    limits = [
        CapacityLimit(
            tasks_per_person_hour=r,
            batch=batch,
            c=c,
            colleagues=colleagues(r, service, service, batch, c),
        )
        for r in RATE_CHOICES
        for batch, c in [(1, 0.0)] + [(BATCH, c) for c in C_VALUES]
    ]
    return CapacityResponse(
        title="How many colleagues this box serves",
        intro=L(
            novice=(
                "The task above found two others ahead of it. Over a whole day "
                "tasks arrive at random, and how long each one waits depends "
                "on how many people share the machine. Choose a team size and "
                "how often each person asks for something."
            ),
            standard=(
                "The trace is one task that found two ahead. Choose a workgroup "
                "and a rate of asking to see the average wait over a day, with "
                "the model taking one task at a time or four together."
            ),
            expert="Mean delay against offered load: M/D/1, or four-way shared decode.",
        ),
        notes=L(
            novice=(
                "These are estimates, not measurements. Real tasks vary in "
                "length, which makes waits longer than shown. How much four "
                "tasks slow each other down has not been measured, so two "
                "guesses are offered. The team sizes are the most people for "
                "whom the average time lost stays no longer than one task."
            ),
            standard=(
                "Estimates. Every task is taken to be the trace's 68 s; tasks "
                "of varying length wait longer (by (1 + C²)/2 one at a time, "
                "where C is the spread of task length over its mean). The "
                "sharing penalty is not measured: 0.15 and 0.30 are guesses. "
                "A team fits while the average time lost to waiting and "
                "sharing is no longer than the task."
            ),
            expert=(
                "Fixed service time (M/G/1 adds (1 + C²)/2), unmeasured c, "
                "limit at mean delay equal to S."
            ),
        ),
        service_seconds=service,
        trace_tasks_ahead=max(s.tasks_ahead for s in trace),
        trace_wait_seconds=trace[-1].queue_wait_seconds,
        batch_size=BATCH,
        c_values=C_VALUES,
        colleague_choices=COLLEAGUE_CHOICES,
        rate_choices=RATE_CHOICES,
        default_colleagues=DEFAULT_COLLEAGUES,
        default_rate=DEFAULT_RATE,
        rows=[_row(rate, service) for rate in rates],
        limits=limits,
        sources=SOURCES,
    )
