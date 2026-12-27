"""Data models for the PowerStore digital twin.

Same conventions as the GPU and R760 apps: snake_case in Python, camelCase
over the wire (activeRegions, powerWatts, regionIds, ...), so the React
frontend can consume responses directly. None of the fields here camelize
ambiguously (no embedded numbers/acronyms), so no explicit aliases are
needed — if you add one that does, pin it with ``Field(alias=...)`` and
check frontend/src/types.ts by hand (see CLAUDE.md).
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "storage",     # NVMe drive bay + backplane
    "nvram",       # NVMe NVRAM write-cache drive slots
    "cpu",         # per-node Xeon socket + heatsink
    "memory",      # per-node DDR4/DDR5 DIMM banks
    "io",          # embedded module mezz ports, hot-swap I/O modules
    "power",       # per-node PSUs
    "cooling",     # per-node fan packs
    "battery",     # battery backup units (cache vaulting)
    "management",  # management / service ports
    "board",       # node system board, node interconnect
]

PowerPhase = Literal["off", "power", "boot", "drives", "cluster", "services", "online"]


class PhotoHotspot(CamelModel):
    """One part outlined on a photograph: a polygon for an anatomy region.

    ``points`` are ``[x, y]`` vertices in normalised photo coordinates — 0 to 1
    from the image's top-left corner — so they survive any resize. Authored
    with ``tools/hotspot_editor.html``; drawn by twin-ui's ``PhotoKey``.
    """

    region_id: str
    points: list[tuple[float, float]]


class Photo(CamelModel):
    """A photograph of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str
    hotspots: list[PhotoHotspot] | None = None


class LineArt(CamelModel):
    """A service-view line drawing made for this repo, redrawn from a vendor figure.

    Never a vendor's own artwork: ``url`` is a local SVG this repo drew, and
    ``credit`` (always rendered) says it is a redraw and names the figure and
    manual it follows. ``source_url`` is that manual. ``hotspots`` work as a
    photo's do. Shown by twin-ui's ``PhotoKey`` as a tab beside the photograph.
    """

    id: str
    label: str
    url: str
    caption: str
    credit: str
    source_label: str
    source_url: str
    hotspots: list[PhotoHotspot] | None = None


class ChassisRegion(CamelModel):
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


class ChassisAnatomy(CamelModel):
    """One appliance enclosure, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[ChassisRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None
    line_art: list[LineArt] = Field(default_factory=list)


class PowerOnState(CamelModel):
    """One step of the power-on sequence; pure data the renderer consumes."""

    step: int
    phase: PowerPhase
    label: str
    description: str
    # Region ids in the chassis anatomy lit up at this step.
    active_regions: list[str]
    power_watts: int
    fan_percent: int = Field(ge=0, le=100)
    # Illustrative wall-clock seconds since AC plug-in (not measured timing).
    elapsed_seconds: int
    # UI dwell ticks; long stages (node boot, pool assembly) get more.
    cycle_cost: int = 1


class PowerOnResponse(CamelModel):
    trace: list[PowerOnState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None


# --- Failure scenarios -------------------------------------------------------
# A scenario is a second pure trace over the same chassis map. ``PowerOnState``
# is extended only additively: ``FailoverState`` subclasses it, so the power-on
# trace's wire shape is untouched and the happy path stays byte-identical.

FailoverPhase = Literal[
    "online", "fault", "failover", "degraded",
    "rejoin", "resync", "rebalance", "restored",
]


class FailoverState(PowerOnState):
    """One step of the node-loss scenario: a ``PowerOnState`` plus the numbers
    the failure is about. All percentages are illustrative."""

    phase: FailoverPhase  # type: ignore[assignment]
    # Region ids that are down at this step; the UI draws them in the error
    # colour. Never overlaps ``active_regions``.
    failed_regions: list[str] = Field(default_factory=list)
    # The hero counter: host writes that were acknowledged and then lost.
    # It exists to be zero.
    acked_writes_lost: int = 0
    # Host I/O served, as a percentage of the rate before the fault.
    io_percent: int = Field(ge=0, le=100)
    nodes_serving: int = Field(ge=0, le=2)
    # How busy node B is. Headroom is what is left of it.
    node_b_load_percent: int = Field(ge=0, le=100)
    # Share of volumes whose hosts are on an active/optimized path.
    optimized_paths_percent: int = Field(ge=0, le=100)
    # Every acknowledged write sits on a mirrored pair of NVRAM drives.
    writes_mirrored: bool = True
    # Node A is a cluster member again (heartbeat back over the interconnect).
    node_a_joined: bool = True


class ScenarioInfo(CamelModel):
    id: str
    name: str
    summary: str
    # The one number the scenario is about, in the UI's words.
    hero_metric: str
    # What is sourced and what is not.
    basis: str
    sources: list[SourceLink] = Field(default_factory=list)


class FailoverResponse(CamelModel):
    scenario: ScenarioInfo
    trace: list[FailoverState]


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to storage arrays;
    # spell out Dell jargon (NVRAM, PowerStoreOS, vVols, ...) on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str  # e.g. "2 nodes per appliance"
    # Chassis regions this category slots into (ids from anatomy.py).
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


# --- write-burst lab (app/writeburst.py, DCI-135) ----------------------------


class BurstConstant(CamelModel):
    """One number the lab runs on, with its unit and where it comes from.
    The UI badges ``basis`` beside the value."""

    id: str
    label: str
    value: float
    unit: str
    basis: Literal["estimate", "sourced"]
    reasoning: str


class BurstDataType(CamelModel):
    id: str
    name: str
    # Data reduction ratio, logical bytes per physical byte.
    drr: float
    note: str


class BurstSeries(CamelModel):
    """The curve's corner points: seconds, cache level in GB, and the rate the
    host is acknowledged at in GB/s. Straight between points, except that the
    throttle's exponential is sampled."""

    times_s: list[float]
    cache_gb: list[float]
    host_rate: list[float]


class BurstCase(CamelModel):
    """One burst on one kind of data, with two nodes serving or one. Rates
    are logical GB/s; ``None`` in a time field means "never"."""

    data_id: str
    nodes: int = Field(ge=1, le=2)
    drr: float
    destage_rate: float
    limited_by: Literal["drives", "reduction"]
    # The burst is faster than destage, so the cache rises.
    fills: bool
    time_to_high_water_s: float | None
    tau_s: float | None
    # C / (burst - destage); None reads "unlimited".
    free_burst_s: float | None
    host_rate_after: float
    drain_from_full_s: float | None
    peak_cache_gb: float
    drain_s: float
    offered_gb: float
    acknowledged_gb: float
    # The same burst with no throttle: full rate until full, then destage.
    acknowledged_hard_wall_gb: float
    average_rate: float
    shortfall_percent: float
    verdict: str
    series: BurstSeries


class WriteBurstResponse(CamelModel):
    title: str
    explain: list[str]
    caveat: str
    constants: list[BurstConstant]
    data_types: list[BurstDataType]
    # The dials' positions: burst rates in GB/s and lengths in seconds.
    rates: list[int]
    lengths: list[int]
    rate: float
    length_s: float
    cache_gb: float
    high_water_gb: float
    # Right-hand end of the time axis, the same for every case.
    horizon_s: float
    cases: list[BurstCase]
    sources: list[SourceLink] = Field(default_factory=list)


# --- drive failure tolerance planner (app/resiliency.py, TI-139) --------------


class ResiliencyChoice(CamelModel):
    """One tolerance level at one drive count. Shares are fractions of raw."""

    tolerance: int
    data: int
    parity: int
    width: str  # "8+1"
    spare_drives: int
    parity_efficiency: float
    usable_share: float
    usable_drives: float  # usable_share x drives


class ResiliencyRow(CamelModel):
    drives: int
    single: ResiliencyChoice
    # None below the double-tolerance minimum.
    double: ResiliencyChoice | None = None
    # Drives' worth of usable capacity the second failure costs.
    second_failure_cost_drives: float | None = None


class ResiliencyRule(CamelModel):
    tolerance: int
    min_drives: int
    width: str
    basis: str  # what was read, and what is unconfirmed


class ResiliencyResponse(CamelModel):
    title: str
    explain: list[str]
    note: str
    excluded: str
    disagreement: str
    drives: int
    tolerance: int
    selected: ResiliencyChoice
    rows: list[ResiliencyRow]
    min_drives_single: int
    min_drives_double: int
    max_drives: int
    rules: list[ResiliencyRule]
    sources: list[SourceLink] = Field(default_factory=list)
