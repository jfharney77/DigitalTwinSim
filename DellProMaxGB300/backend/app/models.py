"""Data models for the Dell Pro Max with GB300 digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, coherentMemoryGb, weightsHbmGb,
explicitCopiesGb, ...), so the React frontend can consume responses
directly. One field camelizes ambiguously: ``c2c_gbps`` would become
``c2CGbps`` under ``to_camel``, so it is pinned to ``c2cGbps`` with
``camel(...)`` — check frontend/src/types.ts by hand if you add another
(see CLAUDE.md's cross-cutting gotcha).

The subject is a deskside AI workstation built on the NVIDIA GB300 Grace
Blackwell Ultra Desktop Superchip: a 72-core Grace CPU with 496 GB of
LPDDR5X and a Blackwell Ultra GPU with 252 GB of HBM3e, joined by
NVLink-C2C into one cache-coherent address space (748 GB as shipped). The
one idea is **one coherent memory**: a model bigger than the GPU's HBM is
mapped once into that single space and runs with no explicit host-to-device
copy. The hero counter ``explicitCopiesGb`` exists to be zero.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.flow import FlowPath
from twinkit.viz import Viz

RegionKind = Literal[
    "addressspace",  # the one coherent address space both memories form
    "cpumemory",     # 496 GB LPDDR5X on SOCAMM modules, the big slow pool
    "gpumemory",     # 252 GB HBM3e stacked beside the GPU, the small fast pool
    "cpu",           # the 72-core Grace CPU (Arm Neoverse V2)
    "c2c",           # NVLink-C2C: the chip-to-chip link that makes it coherent
    "gpu",           # the Blackwell Ultra GPU
    "pcie",          # the PCIe lanes off the CPU — peripherals only
    "storage",       # four M.2 NVMe SSDs
    "display",       # the small RTX PRO card that drives the monitors
    "network",       # ConnectX-8 SuperNIC, two 400 Gb/s ports
    "cooling",       # Dell MaxCool custom liquid loop
    "power",         # the 1,600 W supply
]

# Phases, in order. Power and memory come up, the OS boots from NVMe, the
# model is mapped into the one address space (the long stage: a disk read),
# then the prompt is processed and tokens stream.
InferencePhase = Literal[
    "off",        # on the floor beside a desk, dark
    "power",      # PSU energizes, the liquid loop's pump starts
    "post",       # firmware trains both memories and the NVLink-C2C link
    "boot",       # Ubuntu with NVIDIA's AI developer stack boots from NVMe
    "map",        # the model is read from disk into the unified space
    "prefill",    # the prompt is processed — compute-bound, the power peak
    "decode",     # tokens stream; the GPU reads both pools with plain loads
    "sustained",  # an hour later: nothing paged, nothing copied, same rate
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class DeskRegion(CamelModel):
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


class DeskAnatomy(CamelModel):
    """The workstation drawn as a block map. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[DeskRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None
    # Optional: where data travels on the map, and the trace field that says
    # how much (twinkit.flow). Additive.
    flow_paths: list[FlowPath] = Field(default_factory=list)


class InferenceState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: InferencePhase
    label: str
    description: str
    # Region ids lit at this step.
    active_regions: list[str]
    # Whole-machine DC load in watts, what the supply delivers; its rating,
    # 1,600 W, is an output rating. Illustrative.
    power_watts: int
    # What the wall delivers for it, ``power_watts`` over the supply's
    # estimated efficiency (app/circuits.py); 0 when off.
    wall_watts: int = 0
    # Memory the GPU can address with ordinary loads: 0 until firmware has
    # trained both pools and the C2C link, then 748 (496 + 252).
    coherent_memory_gb: int
    # Model weights resident in each pool. Their sum is larger than the HBM
    # alone could hold — that is the point — and placement never changes
    # after the map.
    weights_hbm_gb: int
    weights_lpddr_gb: int
    # Bytes moved by an explicit host-to-device copy. Exists to be zero.
    explicit_copies_gb: int = Field(ge=0, le=0)
    # Bytes read from the NVMe drives so far: the model is read once.
    storage_read_gb: int
    # GPU loads crossing NVLink-C2C to reach LPDDR5X-resident weights, GB/s.
    # Data does move — as reads by the GPU, not as copies — and never faster
    # than LPDDR5X can supply it.
    c2c_gbps: int = camel("c2cGbps")
    # Generated tokens per second (illustrative).
    tokens_per_second: int
    # Illustrative wall-clock seconds since the power button.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (reading the model off disk) gets more.
    cycle_cost: int = 1


class InferenceResponse(CamelModel):
    trace: list[InferenceState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Additive; the trace is unchanged.
    viz: Viz | None = None
    # The trace page's landing prose, leveled like every other block of text
    # (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


class CircuitCheck(CamelModel):
    """One load against one circuit (TI-013, ``app/circuits.py``)."""

    id: str
    label: str
    volts: int
    breaker_amps: int
    breaker_watts: int
    continuous_watts: int
    wall_watts: int
    amps: float
    margin_w: int
    fits: bool


class CircuitLoad(CamelModel):
    id: str
    label: str
    dc_watts: int
    wall_watts: int
    circuits: list[CircuitCheck]


class CircuitResponse(CamelModel):
    """``GET /api/circuits``: supply output against what a circuit carries."""

    title: str
    efficiency: float
    continuous_fraction: float
    loads: list[CircuitLoad]
    summary: str
    note: str


class LoadStage(CamelModel):
    """One wait before the first token (DCI-279, ``app/load.py``)."""

    phase: str
    label: str
    seconds: int
    ends_at_seconds: int


class LoadChoice(CamelModel):
    id: str
    label: str


class LoadCase(CamelModel):
    """One loader on one drive layout, with or without dropping pages."""

    id: str
    loader: str
    layout: str
    drop_after_copy: bool
    loader_label: str
    layout_label: str
    rate_gbps: float
    drives_gbps: float
    load_seconds: float
    load_bound_by: Literal["loader", "one-drive", "four-drives"]
    load_bound_label: str
    lpddr_peak_gb: int
    lpddr_margin_gb: int
    fits: bool
    stages: list[LoadStage]
    first_token_seconds: int
    longest_stage: str
    longest_label: str
    longest_seconds: int
    shorter_than_boot: bool
    shorter_than_post: bool


class LoadResponse(CamelModel):
    """``GET /api/load``: where the map stage's 240 s comes from."""

    title: str
    model_gb: int
    pool_gb: int
    os_reserve_gb: int
    drives: int
    drive_gbps: float
    link_gbps: float
    mmap_gbps: float
    parallel_efficiency: float
    staging_seconds: float
    trace_map_seconds: int
    default_id: str
    loaders: list[LoadChoice]
    layouts: list[LoadChoice]
    cases: list[LoadCase]
    summary: str
    memory_note: str
    estimates: list[str]
    source_label: str
    source_url: str


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to the product; spell
    # out Dell and NVIDIA jargon (NVLink-C2C, HBM, SOCAMM, ...) on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Regions this category lives in (ids from anatomy.py).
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
    narrative: list[str]  # paragraphs
    config: list[UseCaseItem]
    outcomes: list[Stat] = Field(default_factory=list)


class PlacementCase(CamelModel):
    """One placement of the model across the two memories (DCI-154,
    ``app/placement.py``): what sits in each pool and the token rate it gives."""

    id: str
    label: str
    context_tokens: int
    kv_cache_gb: float
    kv_in_hbm: bool
    # HBM kept free of weights and KV cache, GB (the engine keeps 32).
    reserve_gb: float
    # Router popularity exponent (Zipf); 0 is a flat router.
    zipf_s: float
    # What sits in HBM3e, GB.
    hbm_dense_gb: float
    experts_in_hbm_gb: float
    hbm_kv_gb: float
    hbm_free_gb: float
    # What sits in LPDDR5X, GB.
    lpddr_experts_gb: float
    lpddr_kv_gb: float
    # Bytes each token reads from each pool, GB.
    hbm_read_gb_per_token: float
    lpddr_read_gb_per_token: float
    tokens_per_second: float


class PlacementResponse(CamelModel):
    """``GET /api/placement``: fill the HBM by read density. Opt-in; the
    trace is unchanged."""

    id: str
    title: str
    zipf_s: float
    hbm_gb: float
    lpddr_gb: float
    dense_gb: float
    experts: int
    experts_gb: float
    kv_mb_per_token: float
    # Read density of the hottest expert left in LPDDR5X at zero context,
    # GB read per token per GB stored; the KV cache's is 1.
    marginal_expert_density: float
    long_context_tokens: int
    # Context sweep, KV cache in HBM and in LPDDR5X, 32 GB kept free.
    cases: list[PlacementCase]
    # The same with no HBM kept free, and with a flat router (s = 0).
    variants: list[PlacementCase]
    estimates: list[str]
    summary: str
