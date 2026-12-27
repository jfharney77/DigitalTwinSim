"""Reflex when frame times wobble (DCI-180): the sleep needs a margin.

The trace runs on fixed frame times, so its sleep is exact. Here the same
frame loop (``engine.frame_loop``) runs with sampled CPU and GPU times. The
sleep is sized on the previous GPU start plus the mean GPU time, and the CPU
starts ``margin_ms`` earlier than that.

With the prediction error e = (c - C) - (g - G) and independent normal
jitter, e is normal with sigma = sqrt(sigma_cpu^2 + sigma_gpu^2). The GPU
waits max(0, e - m) in a frame, whose mean is the normal loss function
sigma * phi(m / sigma) - m * Q(m / sigma). A frame idles with probability
Q(m / sigma). Charging w for a millisecond of latency and k for a millisecond
of idle GPU, the cost w * m + k * E[idle] is least where Q(m / sigma) = w / k
(the newsvendor rule).

That expected wait is per frame. As a share of GPU *time* it is
E / (G + E), because a frame in which the GPU waited is that much longer.
E / G reads high by that factor.

Pure like the engine: no IO, no clock. Randomness is a seeded generator, so
one set of inputs always gives one answer. The jitter sizes and the latency
weight are estimates; no NVIDIA source gives them or describes a margin, and
this is not a statement of how the driver sizes its sleep.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from statistics import NormalDist

from .engine import (
    DRIVER_GPU_LEAD_MS,
    GPU_BOUND,
    GPU_MS,
    cpu_span,
    frame_loop,
    frame_timing,
)

CPU_SPAN_MS = cpu_span(GPU_BOUND["sim"], GPU_BOUND["submit"], GPU_BOUND["driver"])

#: Standard deviation of the CPU span and of the GPU time, ms. Estimates.
SIGMA_CPU_MS = 1.0
SIGMA_GPU_MS = 1.5
#: w / k. An illustrative choice: a millisecond of latency is taken to be
#: worth a tenth of a millisecond of idle GPU.
LATENCY_WEIGHT = 0.10
FRAMES = 40_000
SEED = 7

_STD = NormalDist()


@dataclass(frozen=True)
class JitterStats:
    mean_latency_ms: float  # input sample to end of GPU render
    p99_latency_ms: float
    gpu_idle_fraction: float  # idle time over elapsed GPU time


def sigma_of(sigma_cpu: float, sigma_gpu: float) -> float:
    """Spread of the prediction error when the two jitters are independent."""
    return math.hypot(sigma_cpu, sigma_gpu)


def run(
    margin_ms: float,
    sigma_cpu: float = SIGMA_CPU_MS,
    sigma_gpu: float = SIGMA_GPU_MS,
    cpu_ms: float = CPU_SPAN_MS,
    gpu_ms: float = GPU_MS,
    lead_ms: float = DRIVER_GPU_LEAD_MS,
    frames: int = FRAMES,
    seed: int = SEED,
) -> JitterStats:
    """The Reflex frame loop with sampled times. A time is never drawn below
    ``lead_ms``. With both sigmas zero this is the trace's own timeline."""
    rng = random.Random(seed)
    cpu_times: list[float] = []
    gpu_times: list[float] = []
    for _ in range(frames):
        cpu_times.append(max(lead_ms, rng.gauss(cpu_ms, sigma_cpu)))
        gpu_times.append(max(lead_ms, rng.gauss(gpu_ms, sigma_gpu)))
    loop = frame_loop(
        "reflex", cpu_times, gpu_times, lead_ms, cpu_ms, gpu_ms, margin_ms
    )
    latency = sorted(
        g + t - s for g, t, s in zip(loop.gpu_start, gpu_times, loop.start)
    )
    # The GPU waits from the end of one frame to the start of the next. The
    # first frame's wait for the very first input is left out.
    idle = sum(
        loop.gpu_start[i] - (loop.gpu_start[i - 1] + gpu_times[i - 1])
        for i in range(1, frames)
    )
    elapsed = loop.gpu_start[-1] + gpu_times[-1] - loop.gpu_start[0]
    return JitterStats(
        mean_latency_ms=sum(latency) / frames,
        p99_latency_ms=latency[int(0.99 * frames)],
        gpu_idle_fraction=idle / elapsed,
    )


def idle_closed_form(margin_ms: float, sigma: float) -> float:
    """Expected GPU wait per frame, ms: sigma * phi(z) - m * Q(z)."""
    if sigma == 0:
        return max(0.0, -margin_ms)
    z = margin_ms / sigma
    return sigma * _STD.pdf(z) - margin_ms * (1.0 - _STD.cdf(z))


def idle_fraction_closed_form(
    margin_ms: float, sigma: float, gpu_ms: float = GPU_MS
) -> float:
    """The same wait as a share of GPU time: E / (G + E)."""
    e = idle_closed_form(margin_ms, sigma)
    return e / (gpu_ms + e)


def idle_probability(margin_ms: float, sigma: float) -> float:
    """Chance a frame finds the GPU idle: Q(m / sigma)."""
    if sigma == 0:
        return 0.0
    return 1.0 - _STD.cdf(margin_ms / sigma)


def margin_for(probability: float, sigma: float) -> float:
    """The margin that leaves the GPU idle in that share of frames."""
    return sigma * _STD.inv_cdf(1.0 - probability)


def off_latency_ms(
    cpu_ms: float = CPU_SPAN_MS, gpu_ms: float = GPU_MS, mode: str = "off"
) -> float:
    """Input sample to end of GPU render with exact times, from the trace's
    own frame loop."""
    t = frame_timing(mode, cpu_ms, gpu_ms)
    return cpu_ms + t.back_pressure + t.queue - t.lead + gpu_ms
