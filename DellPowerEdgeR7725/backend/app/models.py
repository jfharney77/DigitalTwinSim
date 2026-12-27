"""Data models for the Dell PowerEdge R7725 digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, memoryOnlineGb, residentCxlGb,
applicationChanges, ...), so the React frontend can consume responses
directly. No field here camelizes ambiguously (no embedded digits or
acronyms in a field name); check frontend/src/types.ts by hand if you add
one that does (see CLAUDE.md's cross-cutting gotcha).

The subject is a 2U two-socket server: two AMD EPYC 9005 processors (up to
192 cores each) and 24 DDR5 DIMM slots. The one idea is **memory that is not
in one of the 24 DIMM slots**: CXL Type 3 add-in cards add capacity that the operating
system sees as a NUMA node with memory and no processors, so applications
use it unchanged. It sits behind a CXL link and is slower, so the OS tiers:
hot pages stay in the DIMMs and cold pages move out. The hero counter
``applicationChanges`` exists to be zero, and ``swappedToDiskGb`` stays at
zero because the overflow lands in memory instead of on a swap device.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import Field, model_serializer

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "numanode",    # what the operating system sees: one NUMA node per band
    "dimm",        # a socket's twelve DDR5 DIMM slots, one per memory channel
    "cpu",         # an AMD EPYC 9005 processor
    "cxllink",     # the CXL lanes (PCIe Gen5 electricals) out to the modules
    "cxlmemory",   # CXL Type 3 add-in cards: memory outside the 24 slots
    "riser",       # the remaining PCIe riser slots the cards share
    "storage",     # NVMe drives in the front bays
    "boot",        # the BOSS boot device
    "network",     # the OCP network card
    "management",  # iDRAC, the baseboard management controller
    "cooling",     # the fan row
    "power",       # the two power supplies
]

# Phases, in order. The platform comes up, firmware finds memory in two
# places, the OS turns the second place into a NUMA node, and a workload
# larger than the DIMMs fills one tier, spills into the other and is sorted.
MemoryPhase = Literal[
    "off",        # racked, AC applied, dark
    "power",      # standby rail: iDRAC wakes, the supplies energize
    "post",       # firmware trains 24 DDR5 DIMMs
    "enumerate",  # firmware finds the CXL memory devices on their links
    "boot",       # the OS boots and brings the CXL memory online as a node
    "fill",       # a workload fills the DIMMs
    "spill",      # the DIMMs are full; new pages land on the CXL node
    "tier",       # the kernel demotes cold pages and promotes hot ones
    "steady",     # hot pages in DIMMs, cold pages in CXL, nothing on disk
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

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
    """The server drawn as a block map. ``width``/``height`` set the viewBox."""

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


class ThermalPoint(CamelModel):
    """One operating point of the drive row, sinks and fans
    (``twinkit.nvme_thermal``). Per drive where it says drive."""

    airflow_cfm: float
    fan_watts: float
    drive_watts: float
    throughput_percent: float   # assumed proportional to active drive power
    drive_temp_c: float
    cpu_temp_c: float
    preheat_kelvin: float       # rise of the processors' inlet from drive heat
    binds: Literal["drives", "processors"]
    throttled: bool


class ThermalBlock(CamelModel):
    """The front-bay thermal view of one step, under both fan policies."""

    ambient_c: float
    drive_count: int
    drive_demand_watts: float
    crossover_watts: float
    cool_drives: ThermalPoint
    hold_fans: ThermalPoint
    note: str


class MemoryState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: MemoryPhase
    label: str
    description: str
    # Region ids lit at this step.
    active_regions: list[str]
    # Whole-server draw in watts (illustrative).
    power_watts: int
    # Memory firmware has trained or enumerated and described to the OS:
    # the DIMM total after POST, the DIMM total plus the CXL total once the
    # CXL devices enumerate.
    memory_online_gb: int
    # NUMA nodes the OS has brought up, and how many of them have memory
    # and no processors. The CXL memory is the one processor-less node.
    numa_nodes: int
    cpuless_nodes: int
    # The workload's resident memory in each tier.
    resident_dimm_gb: int
    resident_cxl_gb: int
    # The part of the workload's hot set sitting in CXL memory: the number
    # tiering exists to drive down.
    hot_in_cxl_gb: int
    # Cumulative gigabytes the kernel has migrated between tiers (demotions
    # plus promotions). Migration is a copy and a remap; nothing is lost.
    migrated_gb: int
    # Workload memory that did not fit in RAM and went to a swap device.
    # Computed, and zero here because the overflow fits in CXL memory.
    swapped_to_disk_gb: int
    # Changes made to the application to use the CXL memory. Exists to be 0.
    application_changes: int = Field(ge=0, le=0)
    # Share of memory accesses served from CXL memory, in percent, and the
    # resulting mean access latency in nanoseconds (illustrative model).
    cxl_access_percent: float
    mean_access_ns: int
    # Illustrative wall-clock seconds since AC power.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (tiering) gets more.
    cycle_cost: int = 1
    # Only on the drive-heat scenarios, and left off the wire otherwise, so
    # the memory trace answers byte for byte as it did before.
    thermal: ThermalBlock | None = None

    @model_serializer(mode="wrap")
    def _omit_empty_thermal(self, handler: Any) -> Any:
        data = handler(self)
        if self.thermal is None:
            data.pop("thermal", None)
        return data


class ThermalConstant(CamelModel):
    name: str
    value: float
    unit: str
    basis: str  # where it came from, or that it is an estimate


class ThermalSummary(CamelModel):
    """What does not change from step to step on a drive-heat scenario."""

    ambient_c: float
    crossover_watts: float
    crossover_cfm: float
    fan_ratio: float            # unthrottled drive fan watts, 35 over 25 degrees
    fan_ratio_laminar: float
    binds_fraction_15w: float   # share of perturbed constants where drives bind
    binds_fraction_20w: float
    finding: str
    robustness: str
    assumption: str
    constants: list[ThermalConstant]


class ScenarioInfo(CamelModel):
    id: str
    name: str
    summary: str
    hero_metric: str
    basis: str
    sources: list[SourceLink] = Field(default_factory=list)


class CurveSample(CamelModel):
    cxl_share_percent: float
    ceiling_gbps: float


class BandwidthMarker(CamelModel):
    """One placement on the ceiling curve."""

    id: Literal["spill", "tiered", "peak"]
    label: str
    cxl_share_percent: float
    ceiling_gbps: float
    mean_access_ns: int
    limited_by: Literal["dimms", "cards", "both"]


class BandwidthCurve(CamelModel):
    """The bandwidth-limited view of the same two tiers: peak GB/s against
    the share of traffic sent to CXL. Arithmetic ceilings, not measurements."""

    dimm_gbps: float
    cxl_gbps: float
    combined_gbps: float
    samples: list[CurveSample]
    markers: list[BandwidthMarker]
    # Linux weighted-interleave weights for nodes 0, 1 and 2 that ask for the
    # peak's split, and the largest evenly scanned data set that can have it.
    interleave_weights: list[int]
    largest_scan_at_peak_gb: int
    shape_note: str
    latency_note: str
    policy_note: str
    scan_note: str
    assumption_note: str
    sources: list[SourceLink] = Field(default_factory=list)


class MemoryResponse(CamelModel):
    trace: list[MemoryState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    # The trace page's landing prose, leveled like every other block of text
    # (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""
    # Ceiling against CXL traffic share, for the trace page's bandwidth view.
    bandwidth_curve: BandwidthCurve | None = None
    # Only on the drive-heat scenarios; see ``MemoryState.thermal``.
    thermal_summary: ThermalSummary | None = None

    @model_serializer(mode="wrap")
    def _omit_empty_summary(self, handler: Any) -> Any:
        data = handler(self)
        if self.thermal_summary is None:
            data.pop("thermalSummary", None)
            data.pop("thermal_summary", None)
        return data


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to the product; spell
    # out Dell, AMD and CXL jargon on first use.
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
