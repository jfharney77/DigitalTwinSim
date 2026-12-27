"""Data models for the NVIDIA A100 digital twin.

snake_case in Python, camelCase over the wire.

The subject is one FP32 matrix multiply run two ways on one A100: on the FP32
cores, and on the Tensor Cores in TF32, which keeps 11 of FP32's 24
significant bits for eight times the peak math.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "cores",      # the FP32 CUDA cores, 64 per SM
    "accel",      # the Tensor Cores, 4 per SM
    "l2",         # the 40 MB L2 cache
    "gpumemory",  # the HBM stacks
    "nvlink",     # NVLink to other GPUs
    "pcie",       # PCIe Gen4 to the host
]

MatmulPhase = Literal[
    "fp32-code",       # the program asks for an FP32 matmul
    "cuda-cores",      # run on the FP32 cores: 19.5 TFLOPS, 24 bits kept
    "round-inputs",    # TF32: every input rounded to 11 significant bits
    "exact-products",  # a TF32 x TF32 product fits in FP32 exactly
    "fp32-sums",       # the products are added in FP32 and FP32 comes out
    "eight-times",     # 156 against 19.5 TFLOPS, and the error (signature)
    "who-decides",     # the library default decides, and PyTorch changed it
]

Path = Literal["fp32", "tf32"]
Signs = Literal["mixed", "positive"]


class Photo(CamelModel):
    url: str
    caption: str
    credit: str


class ChipRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    photo: Photo | None = None


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class ChipAnatomy(CamelModel):
    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[ChipRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class MatmulRequest(CamelModel):
    """A matmul to run both ways, by the values ``GET /api/options`` lists."""

    k: int = 1024           # the inner dimension: products summed per output
    signs: Signs = "mixed"  # the inputs' signs
    n: int = 8192           # the square GEMM size the time is figured for


class Bits(CamelModel):
    """One input value, as FP32 holds it and as TF32 rounds it."""

    value: float
    fp32: str               # "1." and 23 bits
    tf32: str               # "1." and 10 bits
    dropped: str            # the 13 bits TF32 does not keep
    exponent: int           # the power of two both share
    changed_by: float       # relative change from rounding


class MatmulResult(CamelModel):
    """The same matmul both ways: the error against exact, and the time at peak."""

    request: MatmulRequest
    outputs: int                 # output elements computed exactly (4 x 4)
    products_checked: int        # TF32 products checked to be exact in FP32
    products_exact: bool
    fp32_error: float            # max |C - exact| / max |exact|
    tf32_error: float
    error_ratio: float           # tf32_error / fp32_error
    input_change_max: float      # largest relative change TF32 rounding made to an input
    fp32_ms: float               # 2 n^3 at FP32 peak
    tf32_ms: float               # 2 n^3 at TF32 Tensor Core peak
    speedup: float
    example: Bits


class MatmulState(CamelModel):
    """One step of the story trace."""

    step: int
    phase: MatmulPhase
    label: str
    description: str
    active_regions: list[str]
    path: Path
    result: MatmulResult
    # Flattened for the charts: the path this step is about.
    significand_bits: float
    peak_tflops: float
    error_ppm: float
    elapsed_seconds: int
    cycle_cost: int = 1


class MatmulResponse(CamelModel):
    trace: list[MatmulState]
    viz: Viz | None = None
    intro_title: str = ""
    intro: str = ""


class Options(CamelModel):
    ks: list[int]
    signs: list[str]
    ns: list[int]
    default: MatmulRequest


class Setting(CamelModel):
    """A library setting that decides whether FP32 code reaches TF32."""

    name: str
    default: str
    effect: str


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    region_ids: list[str] = Field(default_factory=list)
    options: list[CatalogOption]


class UseCaseItem(CamelModel):
    category_id: str
    option_id: str
    qty: int
    rationale: str


class UseCase(CamelModel):
    id: str
    title: str
    summary: str
    narrative: list[str]
    config: list[UseCaseItem]
    outcomes: list[Stat] = Field(default_factory=list)
    request: MatmulRequest | None = None
