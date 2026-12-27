"""Three workloads that meet TF32, as data. Representative, not customer
accounts; every outcome is the engine's exact run on the twin's own matrices,
not a measurement of any real model."""

from __future__ import annotations

from .engine import run, sci
from .leveling import L
from .models import MatmulRequest, Stat, UseCase, UseCaseItem

REQUESTS: dict[str, MatmulRequest] = {
    "training": MatmulRequest(k=1024, signs="mixed", n=8192),
    "short-sums": MatmulRequest(k=64, signs="mixed", n=4096),
    "long-positive": MatmulRequest(k=4096, signs="positive", n=16384),
}


def _outcomes(case_id: str) -> list[Stat]:
    r = run(REQUESTS[case_id])
    return [
        Stat(label="Error, FP32 path", value=sci(r.fp32_error)),
        Stat(label="Error, TF32 path", value=f"{sci(r.tf32_error)} (x {r.error_ratio:,.0f})"),
        Stat(label="Time at peak", value=f"{r.fp32_ms:,.1f} ms FP32, {r.tf32_ms:,.1f} ms TF32"),
    ]


USE_CASES: list[UseCase] = [
    UseCase(
        id="training",
        title="Training a network in FP32",
        summary=L(
            novice="Deep-learning training tolerates rounding, so TF32's eight times the math is usually worth its error.",
            standard="The twin's default matmul: TF32 error about 140 times FP32's, for 8x peak.",
            expert="Default: x~140 error, 8x peak.",
        ),
        narrative=[
            L(novice="A team trains a model in plain FP32, the way their code was written before the A100.",
              standard="FP32 training code written before Ampere.",
              expert="Legacy FP32 training."),
            L(novice="With TF32 on, the same code runs on the Tensor Cores; NVIDIA designed it for exactly this, and convolutions in PyTorch still use it by default.",
              standard="TF32 was meant for this: no code change; PyTorch's cuDNN path still defaults to it, its matmul path does not since 1.12.",
              expert="cuDNN TF32 default on; matmul off since 1.12."),
        ],
        config=[UseCaseItem(category_id="format", option_id="tf32", qty=1, rationale="Speed."),
                UseCaseItem(category_id="setting", option_id="cudnn", qty=1, rationale="Default on.")],
        outcomes=_outcomes("training"), request=REQUESTS["training"],
    ),
    UseCase(
        id="short-sums",
        title="Short sums with cancellation",
        summary=L(
            novice="When each answer adds only a few terms of both signs, TF32's rounding is most of the error: here about 1,800 times FP32's.",
            standard="k = 64, mixed signs: FP32 has almost nothing to lose in its sums, so TF32's input rounding dominates, x ~1,800.",
            expert="k=64 mixed: x~1800.",
        ),
        narrative=[
            L(novice="A simulation multiplies small blocks whose numbers mostly cancel each other.",
              standard="Small inner dimension, cancelling terms.",
              expert="k=64, cancellation."),
            L(novice="FP32 gets these almost exactly right, so TF32's 13 lost digits stand out.",
              standard="With so few additions FP32's error is tiny; the input rounding is all that TF32 adds, and it is large by comparison.",
              expert="Input rounding dominates."),
        ],
        config=[UseCaseItem(category_id="format", option_id="fp32", qty=1, rationale="Keep the bits."),
                UseCaseItem(category_id="setting", option_id="matmul", qty=1, rationale="Off by default since 1.12.")],
        outcomes=_outcomes("short-sums"), request=REQUESTS["short-sums"],
    ),
    UseCase(
        id="long-positive",
        title="Long sums of positive terms",
        summary=L(
            novice="When thousands of positive numbers are added, FP32's own rounding grows too, and TF32 adds only about five times more error.",
            standard="k = 4096, all positive: FP32's accumulated rounding grows and TF32's input errors partly average out, x ~5.",
            expert="k=4096 positive: x~5.",
        ),
        narrative=[
            L(novice="A statistics job sums thousands of positive products for each answer.",
              standard="Long accumulations of same-sign terms.",
              expert="k=4096, same sign."),
            L(novice="Here the bigger risk is the long FP32 sum itself; TF32's rounding of the inputs adds comparatively little.",
              standard="The FP32 accumulation is now the larger error source; TF32's cost shrinks to a small factor on the twin's matrices.",
              expert="Accumulation dominates."),
        ],
        config=[UseCaseItem(category_id="format", option_id="tf32", qty=1, rationale="Small extra cost."),
                UseCaseItem(category_id="chip", option_id="sm", qty=108, rationale="All SMs.")],
        outcomes=_outcomes("long-positive"), request=REQUESTS["long-positive"],
    ),
]
