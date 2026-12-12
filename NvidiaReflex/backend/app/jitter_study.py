"""The ``jitter`` scenario's data: ``jitter.py`` run over a range of margins,
with the words that go beside it. Pure; built once, on first request."""

from __future__ import annotations

from functools import lru_cache

from . import jitter as j
from .leveling import L
from .models import JitterPoint, JitterQuantile, JitterStudy

#: The slider's stops: 0 to 4 ms in quarter milliseconds.
MARGINS = [i * 0.25 for i in range(17)]
IDLE_PROBABILITIES = [0.20, 0.10, 0.05, 0.01]
PREDICTOR = "previous GPU start plus the mean GPU time"


def point(margin_ms: float) -> JitterPoint:
    sigma = j.sigma_of(j.SIGMA_CPU_MS, j.SIGMA_GPU_MS)
    stats = j.run(margin_ms)
    return JitterPoint(
        margin_ms=round(margin_ms, 4),
        mean_latency_ms=round(stats.mean_latency_ms, 4),
        p99_latency_ms=round(stats.p99_latency_ms, 4),
        gpu_idle_pct=round(100 * stats.gpu_idle_fraction, 4),
        closed_form_idle_pct=round(
            100 * j.idle_fraction_closed_form(margin_ms, sigma), 4
        ),
        idle_frame_pct=round(100 * j.idle_probability(margin_ms, sigma), 4),
    )


@lru_cache(maxsize=1)
def study() -> JitterStudy:
    sigma = j.sigma_of(j.SIGMA_CPU_MS, j.SIGMA_GPU_MS)
    best = point(j.margin_for(j.LATENCY_WEIGHT, sigma))
    exact = j.off_latency_ms(mode="reflex")
    off = j.off_latency_ms()
    margin = f"{best.margin_ms:.1f}"
    mean = f"{best.mean_latency_ms:.1f}"
    idle = f"{best.gpu_idle_pct:.2f}"
    return JitterStudy(
        sigma_cpu_ms=j.SIGMA_CPU_MS,
        sigma_gpu_ms=j.SIGMA_GPU_MS,
        sigma_ms=round(sigma, 4),
        cpu_ms=j.CPU_SPAN_MS,
        gpu_ms=j.GPU_MS,
        frames=j.FRAMES,
        seed=j.SEED,
        predictor=PREDICTOR,
        latency_weight=j.LATENCY_WEIGHT,
        best=best,
        exact_latency_ms=exact,
        off_latency_ms=off,
        points=[point(m) for m in MARGINS],
        quantiles=[
            JitterQuantile(
                idle_frame_pct=round(100 * p, 4),
                margin_ms=round(j.margin_for(p, sigma), 4),
            )
            for p in IDLE_PROBABILITIES
        ],
        summary=L(
            novice=(
                "Real frames do not all take the same time, so the rest "
                "Reflex gives the processor has to be a guess. Guess too "
                "long and the graphics chip stands waiting. So the processor "
                f"starts a little early. Starting {margin} thousandths of a "
                "second (milliseconds) early, the chip waits for "
                f"{idle}% of its time. From the moment the game reads the "
                f"mouse to the finished picture takes {mean} milliseconds on "
                f"average, against {exact:.1f} if every frame were the same "
                f"and {off:.1f} with Reflex switched off."
            ),
            standard=(
                "Frame times wobble, so a sleep sized on predicted times "
                "either starts the CPU too late, and the GPU waits, or "
                "carries a margin, and latency comes back. At the margin "
                f"this twin's rule picks, {margin} ms, the GPU is idle for "
                f"{idle}% of its time and the mean from input sample to "
                f"render end is {mean} ms: {exact:.1f} ms with exact frame "
                f"times, {off:.1f} ms with Reflex off and exact times."
            ),
            expert=(
                f"m = {margin} ms: GPU idle {idle}%, mean sample-to-render "
                f"{mean} ms (exact {exact:.1f}, Reflex off {off:.1f})."
            ),
        ),
        model_note=L(
            novice=(
                "How much the frame times wobble, and how much a "
                "millisecond of delay matters next to a millisecond of an "
                "idle chip, are this twin's guesses. NVIDIA does not publish "
                "them, and this is not a description of how its driver "
                "decides the rest."
            ),
            standard=(
                f"The jitter (CPU {j.SIGMA_CPU_MS:g} ms, GPU "
                f"{j.SIGMA_GPU_MS:g} ms standard deviation, independent and "
                f"normal) and the latency weight ({j.LATENCY_WEIGHT:g}) are "
                "illustrative estimates. The margin rule is this twin's "
                "model of the trade, not a statement of how NVIDIA's driver "
                "sizes its sleep."
            ),
            expert=(
                f"Illustrative: sigma_cpu {j.SIGMA_CPU_MS:g}, sigma_gpu "
                f"{j.SIGMA_GPU_MS:g} ms, w/k {j.LATENCY_WEIGHT:g}. A model, "
                "not the driver's algorithm."
            ),
        ),
    )
