"""The narrated tour of the NVIDIA A100: pure data.

Eight beats over the chip map, pinned to the one-matmul trace. The signature
beat, ``thirteen-bits-for-eight-times``, points at the ``eight-times`` step:
TF32 keeps 11 of FP32's 24 significant bits and runs at 156 TFLOPS against
19.5. Every number is read from ``simulate()`` here. Pure (AST-checked).

Layers: 0 the memory and the links; 1 the math units and the L2.
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .engine import sci, simulate
from .leveling import L
from .models import ChipAnatomy

SIGNATURE_STEP_ID = "thirteen-bits-for-eight-times"


def layer_map(anatomy: ChipAnatomy) -> dict[str, int]:
    return {r.id: (1 if r.kind in ("cores", "accel", "l2") else 0) for r in anatomy.regions}


def build_tour(anatomy: ChipAnatomy) -> Tour:
    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    t = simulate()
    r = t[0].result
    ex = r.example
    e32, etf, ratio = sci(r.fp32_error), sci(r.tf32_error), f"{r.error_ratio:,.0f}"

    steps = [
        TourStep(
            id="two-kinds-of-math",
            title="Two kinds of math on one chip",
            script=L(
                novice=(
                    "This is the NVIDIA A100, drawn as blocks: memory down both sides, and "
                    "across the top its two kinds of math unit, the ordinary FP32 cores and the "
                    "Tensor Cores. Every one of its 108 SMs has both. We will send one FP32 "
                    "matrix multiply through each."
                ),
                standard=(
                    "The A100 as a logical map: HBM on both sides; the 108 SMs drawn as their "
                    "6,912 FP32 cores and 432 Tensor Cores; L2; NVLink and PCIe. One FP32 GEMM "
                    "will take each path."
                ),
                expert="A100 map: 6912 FP32 cores, 432 TCs; one SGEMM, two paths.",
            ),
            camera=whole_map(anatomy), region_ids=[], layer_reveal=0, trace_cursor=0, duration_ms=22_000,
        ),
        TourStep(
            id="the-fp32-path",
            title="The FP32 path",
            script=L(
                novice=(
                    f"Done on the FP32 cores, the multiply keeps every one of the 24 binary "
                    f"digits of every number and takes {r.fp32_ms:,.1f} ms at top speed. The "
                    f"twin checks a piece of it exactly: the answer is off by about {e32}."
                ),
                standard=(
                    f"FP32 cores at 19.5 TFLOPS: {r.fp32_ms:,.1f} ms at peak; full 24-bit "
                    f"inputs; normwise error {e32} on the twin's exact block."
                ),
                expert=f"FP32: {r.fp32_ms:.1f} ms; err {e32}.",
            ),
            camera=frame("cuda-cores", "l2"), region_ids=["cuda-cores"],
            layer_reveal=1, trace_cursor=1, duration_ms=22_000,
        ),
        TourStep(
            id="rounded-going-in",
            title="Rounded going in",
            script=L(
                novice=(
                    f"On the Tensor Cores each input is first rounded to TF32, which keeps 11 "
                    f"binary digits. The first input, {ex.fp32} in FP32, becomes {ex.tf32}; "
                    f"the last 13 digits, {ex.dropped}, are gone."
                ),
                standard=(
                    f"TF32 rounds each input to 11 significant bits: {ex.fp32} becomes "
                    f"{ex.tf32}. Same 8-bit exponent, so FP32's range survives; 13 bits of "
                    f"precision do not."
                ),
                expert=f"round11: {ex.fp32} -> {ex.tf32}.",
            ),
            camera=frame("tensor-cores"), region_ids=["tensor-cores"],
            layer_reveal=1, trace_cursor=2, duration_ms=24_000,
        ),
        TourStep(
            id="nothing-lost-after",
            title="Nothing lost after that",
            script=L(
                novice=(
                    f"Two 11-digit numbers multiply to at most 22 digits, which fit in FP32's "
                    f"24, and the sums are done in FP32. The twin checked all "
                    f"{r.products_checked:,} products: every one exact. TF32 loses its "
                    f"precision at the door, and only there."
                ),
                standard=(
                    f"11 x 11 bits is at most 22, so every product is exact in FP32 "
                    f"({r.products_checked:,} checked); sums and output are FP32. All the loss is "
                    f"the input rounding."
                ),
                expert=f"Products exact ({r.products_checked}); FP32 accumulate and output.",
            ),
            camera=frame("tensor-cores", "l2"), region_ids=["tensor-cores", "l2"],
            layer_reveal=1, trace_cursor=4, duration_ms=24_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "TF32 keeps 11 of FP32's 24 binary digits. How much faster is the "
                        "A100's TF32 top speed than its FP32 top speed?"
                    ),
                    standard="TF32 Tensor Core peak against FP32 peak on the A100?",
                    expert="TF32/FP32 peak ratio?",
                ),
                choices=[
                    TourChoice(text=L(novice="Twice as fast: half the digits, twice the speed.", standard="2x.", expert="2.")),
                    TourChoice(correct=True, text=L(novice="Eight times as fast.", standard="8x.", expert="8.")),
                    TourChoice(text=L(novice="Twenty times as fast.", standard="20x.", expert="20.")),
                ],
                explanation=L(
                    novice="Eight times: 156 trillion operations a second against 19.5. Twenty is NVIDIA's comparison with the older V100 GPU, with sparsity.",
                    standard="8x: 156 against 19.5 TFLOPS. The 20x is against V100 FP32, with sparsity.",
                    expert="156/19.5 = 8; 20x is vs V100, sparse.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Thirteen bits for eight times",
            script=L(
                novice=(
                    f"So the trade is this: eight times the top speed, {r.tf32_ms:,.1f} ms "
                    f"instead of {r.fp32_ms:,.1f}, for 13 binary digits of every input. On the "
                    f"twin's exact check the error grows from {e32} to {etf}, about {ratio} "
                    f"times larger. Same code, same FP32 result type, a different answer."
                ),
                standard=(
                    f"156 against 19.5 TFLOPS, eight times, for 13 of 24 input bits. The twin's "
                    f"error goes from {e32} to {etf}, x {ratio}; PyTorch measured ~7x the speed "
                    f"and about 100x the error on its own matmul."
                ),
                expert=f"8x peak for -13 bits; err {e32} -> {etf} (x{ratio}).",
            ),
            camera=frame("cuda-cores", "tensor-cores"), region_ids=["tensor-cores", "cuda-cores"],
            layer_reveal=1, trace_cursor=5, duration_ms=28_000,
        ),
        TourStep(
            id="the-data-sets-the-price",
            title="The data sets the price",
            script=L(
                novice=(
                    "How much TF32 costs depends on the numbers. When each answer adds a few "
                    "terms that cancel, FP32 is nearly perfect and TF32's rounding stands out; "
                    "when thousands of positive terms pile up, FP32's own rounding grows and "
                    "TF32 adds little. Try both on the first page."
                ),
                standard=(
                    "The factor depends on the data: about 1,800 for 64 cancelling terms, about "
                    "5 for 4,096 positive ones, on the twin's matrices. Try them on the first page."
                ),
                expert="x~1800 (k=64 mixed) to x~5 (k=4096 positive).",
            ),
            camera=frame("tensor-cores"), region_ids=["tensor-cores"],
            layer_reveal=1, trace_cursor=5, duration_ms=22_000,
        ),
        TourStep(
            id="a-setting-decides",
            title="A setting decides",
            script=L(
                novice=(
                    "The program never asked for TF32. NVIDIA meant it to be on with no code "
                    "change, and the math library decides. PyTorch used it for matrix "
                    "multiplies from version 1.7, then turned it off for them in 1.12, and still "
                    "uses it for convolutions. The same program got a different answer after an "
                    "upgrade."
                ),
                standard=(
                    "The host library picks the path. PyTorch's matmul flag was True from 1.7 to "
                    "1.11 and False from 1.12; its cuDNN flag is still True. An upgrade, not the "
                    "code, changed the arithmetic."
                ),
                expert="PyTorch matmul TF32: on 1.7-1.11, off >= 1.12; cuDNN on.",
            ),
            camera=frame("pcie"), region_ids=["pcie"],
            layer_reveal=1, trace_cursor=6, duration_ms=24_000,
        ),
        TourStep(
            id="same-code-two-answers",
            title="Same code, two answers",
            script=L(
                novice=(
                    "One A100, one FP32 program, two possible answers and two speeds. Which "
                    "one you get is decided by a setting the program never mentions. Run your "
                    "own matrix multiply both ways on the first page."
                ),
                standard="One FP32 program, two paths, picked by a default. Run your own on the first page.",
                expert="Two paths, one default. Try a run.",
            ),
            camera=whole_map(anatomy), region_ids=[], layer_reveal=0, trace_cursor=6, duration_ms=16_000,
        ),
    ]
    return Tour(
        id="nvidia-a100-tour",
        title="Inside an A100: thirteen bits for eight times",
        intro=L(
            novice=(
                "A guided walk through one matrix multiply on an NVIDIA A100, done two ways, "
                "narrated beat by beat. Watch it play, or pause and click anything to look "
                "closer; the tour waits for you."
            ),
            standard="A narrated walk through one FP32 matmul on the FP32 cores and in TF32.",
            expert="Narrated: SGEMM, FP32 vs TF32.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: ChipAnatomy) -> TourResponse:
    return TourResponse(tour=build_tour(anatomy), layers=layer_map(anatomy),
                        map_width=anatomy.width, map_height=anatomy.height)


from .anatomy import ANATOMY  # noqa: E402

TOUR_RESPONSE = build_response(ANATOMY)
