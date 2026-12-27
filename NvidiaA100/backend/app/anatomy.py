"""Chip-anatomy data: the NVIDIA A100 as a block map.

A logical drawing of the package, not the die's floorplan: HBM down both
sides; across the top the 108 SMs drawn as their two kinds of math, the
6,912 FP32 cores and the 432 Tensor Cores (the twin's arithmetic: 108 x 64
and 108 x 4); the 40 MB L2 across the middle; NVLink and PCIe at the bottom.
Every SM holds both kinds of unit; drawing them as two blocks is the twin's
choice, so that a step can light the path the matmul takes.
"""

from __future__ import annotations

from .leveling import L
from .models import ChipAnatomy, ChipRegion, SourceLink, Stat
from .product import (
    A100_URL,
    AMPERE_URL,
    FP32_CORES_PER_SM,
    FP32_TFLOPS,
    PYTORCH_URL,
    SMS,
    TENSOR_CORES_PER_SM,
    TF32_TFLOPS,
)

__all__ = ["ANATOMY", "INTRO", "INTRO_TITLE"]

CUDA_CORES = SMS * FP32_CORES_PER_SM        # 6,912
TENSOR_CORES = SMS * TENSOR_CORES_PER_SM    # 432


def _hbm(side: str, x: float) -> ChipRegion:
    return ChipRegion(
        id=f"hbm-{side}", kind="gpumemory", label="HBM", x=x, y=1, w=10, h=38,
        description=L(
            novice=(
                "Stacks of fast memory beside the chip, holding the program's numbers in "
                "FP32 whichever way the math is done. TF32 does not make the data smaller: "
                "the rounding happens inside the Tensor Cores, not in memory."
            ),
            standard=(
                "HBM: 40 GB of HBM2 at 1555 GB/s (Ampere In-Depth), or 80 GB of HBM2e at "
                "2,039 GB/s on the SXM part (product page). The matrices stay FP32 here; TF32 "
                "rounding happens on the Tensor Core's inputs."
            ),
            expert="HBM2 40 GB 1555 GB/s / HBM2e 80 GB 2039 GB/s; data stays FP32.",
        ),
    )


ANATOMY = ChipAnatomy(
    id="nvidia-a100",
    name="NVIDIA A100",
    vendor="NVIDIA",
    form_factor="Data-center GPU, SXM4 module or PCIe card",
    generation="Ampere (GA100), TSMC 7nm N7",
    year=2020,
    width=100,
    height=40,
    regions=[
        _hbm("left", 1),
        ChipRegion(
            id="cuda-cores", kind="cores", label=f"FP32 cores ({CUDA_CORES:,})", x=13, y=1, w=36, h=18,
            description=L(
                novice=(
                    f"The ordinary math units: 64 in each of the 108 SMs, {CUDA_CORES:,} in all. "
                    f"They do FP32 exactly as the program wrote it, keeping all 24 binary "
                    f"digits, at up to {FP32_TFLOPS:g} trillion operations a second."
                ),
                standard=(
                    f"64 FP32 CUDA cores per SM, 108 SMs: {CUDA_CORES:,}. Peak FP32 is "
                    f"{FP32_TFLOPS:g} TFLOPS at the 1410 MHz boost (108 x 64 x 2 x 1.41 GHz = "
                    f"19.49, the twin's check). Full FP32 precision, one rounding per fused "
                    f"multiply-add."
                ),
                expert=f"{CUDA_CORES} FP32 cores; {FP32_TFLOPS:g} TFLOPS; IEEE FP32 FMA.",
            ),
        ),
        ChipRegion(
            id="tensor-cores", kind="accel", label=f"Tensor Cores ({TENSOR_CORES})", x=51, y=1, w=36, h=18,
            description=L(
                novice=(
                    f"The matrix units: 4 in each SM, {TENSOR_CORES} in all. Each multiplies "
                    f"small blocks of numbers at once. Given FP32 data they work in TF32: every "
                    f"input is rounded to 11 binary digits, and they reach {TF32_TFLOPS:g} "
                    f"trillion operations a second, eight times the FP32 cores."
                ),
                standard=(
                    f"Four third-generation Tensor Cores per SM: {TENSOR_CORES}. On FP32 data "
                    f"they \"read FP32 data and use the same range as FP32 with reduced internal "
                    f"precision, before producing a standard IEEE FP32 output\": "
                    f"{TF32_TFLOPS:g} TFLOPS dense, 312 with 2:4 sparsity."
                ),
                expert=f"{TENSOR_CORES} TCs; TF32 {TF32_TFLOPS:g} (312 sparse) TFLOPS; FP16/BF16 312.",
            ),
        ),
        _hbm("right", 89),
        ChipRegion(
            id="l2", kind="l2", label="L2 cache, 40 MB", x=13, y=21, w=74, h=6,
            description=L(
                novice="A 40 MB memory on the chip that keeps recently used numbers close to the math units.",
                standard="40 MB of L2 (Ampere In-Depth). It holds FP32 tiles on both paths.",
                expert="L2 40 MB.",
            ),
        ),
        ChipRegion(
            id="nvlink", kind="nvlink", label="NVLink, 600 GB/s", x=13, y=29, w=36, h=10,
            description=L(
                novice="The links to other GPUs in the same server.",
                standard="Third-generation NVLink, 600 GB/s (product page). Not used by this twin's matmul.",
                expert="NVLink 600 GB/s.",
            ),
        ),
        ChipRegion(
            id="pcie", kind="pcie", label="PCIe Gen4, 64 GB/s", x=51, y=29, w=36, h=10,
            description=L(
                novice=(
                    "The link to the host computer, where the program and its math library run. "
                    "The choice between the FP32 cores and TF32 is made over here, in software, "
                    "before any work reaches the chip."
                ),
                standard=(
                    "PCIe Gen4, 64 GB/s (product page). The host's library (cuBLAS, cuDNN, or a "
                    "framework's setting such as PyTorch's allow_tf32) picks the path; the "
                    "program's FP32 code does not."
                ),
                expert="PCIe Gen4 64 GB/s; host library chooses FP32 vs TF32.",
            ),
        ),
    ],
    stats=[
        Stat(label="Chip", value="GA100: 54.2 billion transistors, 826 mm2, TSMC 7nm N7"),
        Stat(label="SMs", value="108, each with 64 FP32 cores and 4 Tensor Cores"),
        Stat(label="FP32 peak", value=f"{FP32_TFLOPS:g} TFLOPS on the FP32 cores"),
        Stat(label="TF32 peak", value=f"{TF32_TFLOPS:g} TFLOPS on the Tensor Cores, 312 with sparsity"),
        Stat(label="TF32", value="1 sign, 8 exponent, 10 mantissa bits: FP32's range, FP16's precision"),
        Stat(label="Memory", value="40 GB HBM2 at 1555 GB/s, or 80 GB HBM2e at up to 2,039 GB/s"),
        Stat(label="Power", value="400 W (SXM)"),
    ],
    sources=[
        SourceLink(label="NVIDIA: NVIDIA Ampere Architecture In-Depth (2020)", url=AMPERE_URL),
        SourceLink(label="NVIDIA A100 product page", url=A100_URL),
        SourceLink(label="PyTorch: CUDA semantics, TensorFloat-32 on Ampere", url=PYTORCH_URL),
    ],
    overview=L(
        novice=(
            "The NVIDIA A100 is the data-center GPU NVIDIA launched in 2020. It has two ways "
            "to do the same FP32 math: its ordinary FP32 cores, which keep every digit, and its "
            "Tensor Cores, which first round each number to a shorter format called TF32. "
            "TF32 keeps 11 of FP32's 24 binary digits and runs eight times faster at peak. "
            "The program does not choose; its math library does, and PyTorch changed its "
            "default in version 1.12. The twin runs one matrix multiply both ways and measures the "
            "difference exactly."
        ),
        standard=(
            "Ampere's data-center GPU: 108 SMs, 40 MB of L2, 40 or 80 GB of HBM. An FP32 matmul "
            "runs either on the FP32 cores (19.5 TFLOPS, full precision) or on the Tensor Cores "
            "in TF32 (156 TFLOPS): inputs rounded to 11 significant bits, products exact, sums "
            "and output in FP32. The library default decides which; the twin computes both "
            "exactly."
        ),
        expert=(
            "A100: 108 SMs; FP32 19.5 vs TF32 TC 156 TFLOPS; TF32 = e8m10, FP32 accumulate; "
            "PyTorch matmul TF32 off by default since 1.12."
        ),
    ),
)

INTRO_TITLE = L(
    novice="The same FP32 code, two answers: thirteen binary digits for eight times the speed",
    standard="TF32 trades 13 of FP32's 24 input bits for eight times the peak math",
    expert="A100: TF32 = -13 bits, 8x peak",
)

INTRO = L(
    novice=(
        "One matrix multiply, written in ordinary FP32, followed from the program to the "
        "chip: first on the FP32 cores, then on the Tensor Cores in TF32, and finally to the "
        "setting that decides which one a program really gets. Below the story you can run "
        "your own matmul both ways."
    ),
    standard=(
        "One FP32 GEMM followed both ways: the FP32 cores, then TF32's input rounding, exact "
        "products and FP32 sums, the 8x peak and the error it costs, and the library default "
        "that picks the path. Run your own below; the twin computes every answer exactly."
    ),
    expert="FP32 GEMM, both paths, exact error; run your own below.",
)
