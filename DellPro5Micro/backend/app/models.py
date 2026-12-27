"""Data models for the Dell Pro 5 Micro digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, overBudgetWatts, systemWatts, ...),
so the React frontend can consume responses directly.

Alias gotcha (see CLAUDE.md): the two hero counters are pinned with explicit
aliases so a change to the alias generator cannot silently rename them. The
other fields were checked by hand against ``frontend/src/types.ts``.

The subject is a working day on an external power adapter. The Dell Pro 5
Micro (P5M1260) is a 1.17-litre desktop built from laptop parts: a mobile
processor, SO-DIMM memory, M.2 storage, and a power supply that is a brick
on the floor. The adapter's rating is the machine's whole power budget, and
the trace is an exact ledger against it.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.flow import FlowPath
from twinkit.viz import Viz

RegionKind = Literal[
    # Outside the box
    "mains",       # the wall outlet
    "adapter",     # the external AC adapter: the only AC-to-DC conversion
    "peripheral",  # bus-powered devices the ports feed
    # On the chassis edge
    "dcin",        # the DC-in jack: where the budget enters
    "usb",         # the USB ports: where part of the budget leaves again
    "video",       # HDMI / DisplayPort outputs
    "network",     # the wired Ethernet port
    "module",      # the one configurable port bay
    # Inside the box
    "regulator",   # on-board voltage regulators: DC to DC only
    "management",  # embedded controller + Intel vPro: awake on standby power
    "soc",         # the Intel Core Ultra mobile processor
    "cooling",     # the heatsink and its one blower
    "memory",      # two DDR5 SO-DIMM slots
    "storage",     # two M.2 SSD slots
    "wireless",    # the M.2 2230 Wi-Fi card
]

# Whether a region is inside the 1.17-litre chassis or outside it. The
# renderer outlines each zone from this field, so the boundary the twin is
# about is data.
Zone = Literal["outside", "chassis"]

# A day's life, in order. Phases never regress.
DayPhase = Literal[
    "off",        # nothing plugged in
    "plug",       # the adapter is connected: standby power, management awake
    "boot",       # power button to desktop
    "idle",       # a desktop with nothing to do
    "burst",      # the first seconds of an all-core job
    "sustained",  # the same job half an hour later
    "loaded",     # the job still running, and the USB ports now feeding devices
    "standby",    # sleep at the end of the day
]

class Photo(CamelModel):
    """An image; ``credit`` must always be rendered by the UI."""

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
    # Inside the chassis, or outside it.
    zone: Zone
    photo: Photo | None = None


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class DeskAnatomy(CamelModel):
    """The box, its adapter and what it feeds, annotated.
    ``width``/``height`` set the viewBox."""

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
    # Where the watts travel on the map (twinkit.flow). The rate along each
    # path is a trace field; the anatomy states no number.
    flow_paths: list[FlowPath] = Field(default_factory=list)


class PowerState(CamelModel):
    """One stretch of the day at constant draw; pure data for the renderer."""

    step: int
    phase: DayPhase
    label: str
    description: str
    # Region ids on the map lit at this step.
    active_regions: list[str]
    adapter_connected: bool
    # The adapter's DC rating: the budget. 90 W in this trace (sourced).
    adapter_rating_watts: float = Field(ge=0)
    # The ledger's five columns: what each part of the machine draws from the
    # adapter's DC output. Illustrative.
    package_watts: float = Field(ge=0)
    memory_watts: float = Field(ge=0)
    storage_watts: float = Field(ge=0)
    platform_watts: float = Field(ge=0)
    ports_watts: float = Field(ge=0)
    # Their sum, computed by the engine's ledger.
    system_watts: float = Field(ge=0)
    # Rating minus draw.
    headroom_watts: float
    # Hero counter: watts drawn above the adapter's rating. Computed by the
    # ledger as max(0, draw - rating), and zero on every step.
    over_budget_watts: float = camel("overBudgetWatts", ge=0)
    # Hero counter: AC-to-DC supplies inside the chassis, counted from the
    # anatomy. Zero.
    internal_power_supplies: int = camel("internalPowerSupplies", ge=0)
    # What the wall socket supplies, and the conversion heat the adapter
    # sheds outside the chassis. Efficiency is illustrative.
    wall_watts: float = Field(ge=0)
    adapter_loss_watts: float = Field(ge=0)
    # Heat the one blower has to remove: draw minus what left via the ports.
    chassis_heat_watts: float = Field(ge=0)
    # Blower duty. Illustrative.
    fan_percent: int = Field(ge=0, le=100)
    # All-core throughput as a percentage of the first pass of the job; 0
    # when no job is running. The sustained figure follows StorageReview's
    # 30-minute Cinebench loop.
    performance_percent: int = Field(ge=0, le=100)
    # UI dwell ticks; the sustained run gets the most.
    cycle_cost: int = 1


class WorkdayResponse(CamelModel):
    trace: list[PowerState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    adapter_rating_watts: float
    intro_title: str = ""
    intro: str = ""


class SourceStep(CamelModel):
    """One step of the day against one source rating. Pure arithmetic."""

    step: int
    phase: DayPhase
    label: str
    system_watts: float = Field(ge=0)
    # Source rating minus draw; negative when the step asks more.
    headroom_watts: float
    over_watts: float = Field(ge=0)
    # Source rating less every load except the ports; may be negative.
    ports_allowed_watts: float


class SourceColumn(CamelModel):
    """The whole day against one USB-C source rating."""

    source_watts: float = Field(gt=0)
    # "dell-names-it" or "unpublished": whether Dell states this machine
    # accepts a USB-C source of this rating.
    acceptance: Literal["dell-names-it", "unpublished"]
    acceptance_note: str
    steps: list[SourceStep]


class MonitorExample(CamelModel):
    """A monitor twin in this repo whose USB-C port offers a given rating."""

    name: str
    source_watts: float
    basis: str
    directory: str
    dev_port: int


class SourcesResponse(CamelModel):
    title: str
    intro: str
    caveat: str
    sources: list[SourceColumn]
    examples: list[MonitorExample]


class SupplyStep(CamelModel):
    """One step of the day on one supply, counted at the board (DCI-249)."""

    step: int
    phase: DayPhase
    # At the supply's nominal voltage, then at the low end of its tolerance.
    headroom_watts: float
    over_watts: float = Field(ge=0)
    headroom_low_watts: float
    over_low_watts: float = Field(ge=0)
    # None when the step asks more than the board can get: what would flow
    # then is not known. The cable is also None for the barrel adapter.
    source_watts: float | None = None
    cable_loss_watts: float | None = None
    wall_watts: float | None = None
    adapter_loss_watts: float | None = None


class Supply(CamelModel):
    """A supply and its cable, and the whole day on them."""

    id: str
    name: str
    source_rating_watts: float = Field(gt=0)
    # None for the barrel adapter, whose rating is taken at the plug.
    cable_amps: float | None = None
    contract_amps: float | None = None
    cable_ohms: float | None = None
    board_max_watts: float = Field(gt=0)
    board_max_low_watts: float = Field(gt=0)
    steps: list[SupplyStep]


class CableFigure(CamelModel):
    label: str
    value: str
    basis: str


class SuppliesResponse(CamelModel):
    title: str
    intro: str
    caveat: str
    nominal_volts: float
    low_volts: float
    figures: list[CableFigure]
    supplies: list[Supply]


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
