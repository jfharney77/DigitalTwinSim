"""Data models for the Dell PowerEdge R7615 digital twin.

snake_case in Python, camelCase over the wire.

The subject is a 2U, one-socket server for 4th-generation AMD EPYC. Two
lessons, both on Dell's own pages: **the speed on a DIMM's label is not the
speed it runs at** (5600 and 6400 MT/s DIMMs run at the processor's 4800), and
**a GPU is a rule system** (chassis, count, slots, fans, heat sinks).
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "storage",   # the front drive bays
    "cooling",   # the six fans
    "cpu",       # the one EPYC processor
    "dimm",      # one of the twelve DIMM slots, one per channel
    "riser",     # a PCIe riser (R1 to R4)
    "power",     # the power supplies
]

AssemblePhase = Literal[
    "default-build",   # the product page's default build
    "memory-trains",   # the DIMMs train at the processor's speed
    "upgrade-6400",    # 6400 MT/s DIMMs: same bandwidth
    "per-core",        # what each core gets
    "gpu-chassis",     # two double-width GPUs in the 12 x 3.5-inch chassis
    "gpu-fans",        # the same GPUs in 16 x 2.5-inch with the default fans
    "gpu-legal",       # HPR Gold fans and L-type heat sinks: legal
    "gpu-third",       # a third double-width GPU
]


class Photo(CamelModel):
    url: str
    caption: str
    credit: str


class ServerRegion(CamelModel):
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


class ServerAnatomy(CamelModel):
    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[ServerRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class BuildRequest(CamelModel):
    """A build by the ids ``GET /api/options`` lists. Defaults: the page's default build."""

    cpu: str = "9124"
    dimm_mts: int = 5600
    dimm_gb: int = 64
    chassis: str = "16x25"
    rear: bool = False
    riser: str = "rc2"
    gpu: str = "none"
    gpu_count: int = 0
    fans: str = "std"
    heatsink: str = "standard"


class BuildVerdict(CamelModel):
    """What Dell's pages say about one build: the memory it gets and the GPU rules' answer."""

    build: BuildRequest
    cores: int
    dimm_label_mts: int
    dimm_run_mts: int
    channels: int
    memory_gb: int
    peak_bandwidth_gbs: float
    # What the label's speed would give if the processor allowed it.
    label_bandwidth_gbs: float
    bandwidth_lost_to_label_gbs: float
    per_core_gbs: float
    legal: bool
    rule: str
    rule_text: str
    rule_source: str
    reason: str
    cable: str


class AssembleState(CamelModel):
    """One step of the story trace."""

    step: int
    phase: AssemblePhase
    label: str
    description: str
    active_regions: list[str]
    build: BuildRequest
    cores: int
    dimm_label_mts: int
    dimm_run_mts: int
    peak_bandwidth_gbs: float
    label_bandwidth_gbs: float
    bandwidth_lost_to_label_gbs: float
    per_core_gbs: float
    gpus: int
    legal: bool
    rule: str
    rule_text: str
    elapsed_seconds: int
    cycle_cost: int = 1


class AssembleResponse(CamelModel):
    trace: list[AssembleState]
    viz: Viz | None = None
    intro_title: str = ""
    intro: str = ""


PopulationPhase = Literal[
    "all-twelve",      # twelve DIMMs on twelve channels
    "dimm-errors",     # one module reports errors that cannot be corrected
    "mapped-out",      # the server restarts without it (the twin's assumption)
    "run-or-pull",     # run with eleven, or empty a second slot
    "remove-failed",   # powered off, the failed module comes out
    "restored",        # the replacement goes in
]


class PopulationState(CamelModel):
    """One step of the ``dimm-fails`` trace."""

    step: int
    phase: PopulationPhase
    label: str
    description: str
    active_regions: list[str]
    dimms_fitted: int          # modules physically in sockets
    channels_populated: int    # channels the processor is using
    memory_gb: int
    dimm_run_mts: int
    # None: an unbalanced build, for which Dell publishes no figure.
    peak_bandwidth_gbs: float | None
    healthy_removed: int
    failed_dimm: str           # region id of the failed module's socket; "" before it fails
    rule_text: str             # Dell's sentence about this population; "" when balanced
    elapsed_seconds: int
    cycle_cost: int = 1


class ScenarioInfo(CamelModel):
    id: str
    name: str
    summary: str
    hero_metric: str
    # What is sourced and what is not.
    basis: str
    sources: list[SourceLink] = Field(default_factory=list)


class PopulationResponse(CamelModel):
    scenario: ScenarioInfo
    trace: list[PopulationState]
    viz: Viz | None = None


class Option(CamelModel):
    id: str
    label: str


class Options(CamelModel):
    cpus: list[Option]
    dimm_mts: list[int]
    dimm_gb: list[int]
    chassis: list[Option]
    risers: list[Option]
    gpus: list[Option]
    fans: list[Option]
    heatsinks: list[Option]
    default: BuildRequest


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
    build: BuildRequest | None = None
