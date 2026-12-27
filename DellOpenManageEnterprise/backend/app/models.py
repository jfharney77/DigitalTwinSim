"""Data models for the OpenManage Enterprise digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, devicesOutOfBaseline,
unplannedReboots, regionIds, ...), so the React frontend can consume
responses directly.

The subject is Dell OpenManage Enterprise (OME, 4.x): the one-to-many
systems-management console for PowerEdge servers. It runs as a virtual
appliance and reaches every server through that server's iDRAC (the
integrated Dell Remote Access Controller, the management processor on the
motherboard). ``DellIDRAC/`` is one such controller seen from the inside.
This twin is the view from above: a fleet managed against a declared
firmware baseline, not one server at a time.

The trace is one baseline's life across six servers in three groups. Every
step carries the whole fleet as data (``devices``), and each device carries
three versions per firmware component: what is installed on the server, what
the console last read in an inventory, and what is waiting in the iDRAC's
job queue. Every counter on the state is computed from that table by the
engine; none is typed in.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "catalog",    # where the desired versions come from: Dell's online catalog or a custom repository
    "console",    # the OpenManage Enterprise appliance: one band over every group
    "inventory",  # discovery and inventory: what the console knows about each server
    "baseline",   # the firmware baseline: a catalog bound to a set of devices or groups
    "report",     # the compliance report: inventory compared with the baseline
    "jobs",       # the job engine: update jobs sent to the servers' iDRACs
    "config",     # configuration compliance: settings checked against a template
    "group",      # a device group, the unit a baseline targets
    "idrac",      # a server's management controller: the only thing the console talks to
    "server",     # the host itself: the part that reboots
    "workload",   # what the servers are for; never passes through the console
]

# Phases, in order: the life of one firmware baseline.
BaselinePhase = Literal[
    "unmanaged",    # six servers in service; the console knows none of them
    "discover",     # a discovery job finds the six iDRACs and onboards them
    "inventory",    # the console reads each server's installed firmware
    "catalog",      # a catalog is chosen: the list of versions to hold the fleet to
    "baseline",     # the baseline is declared: this catalog, these groups
    "check",        # compliance report: drift, per server, per component
    "stage",        # update packages go to the iDRAC job queues; no host reboots
    "window",       # the maintenance window: planned reboots apply what was staged
    "reinventory",  # a fresh inventory: the only evidence the console accepts
    "compliant",    # the report is re-run against the fresh inventory
]

ComponentId = Literal["bios", "idrac", "nic", "raid"]
PowerState = Literal["serving", "rebooting"]
ReportStatus = Literal["none", "drift", "stale", "compliant"]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class ConsoleRegion(CamelModel):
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


class ConsoleAnatomy(CamelModel):
    """The map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[ConsoleRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class ComponentInfo(CamelModel):
    """One firmware component the baseline covers."""

    id: ComponentId
    label: str
    # Whether applying it needs the host to restart. The iDRAC's own firmware
    # does not: the controller restarts itself and the host keeps running.
    needs_host_reboot: bool
    # The version the baseline holds the fleet to (illustrative string).
    baseline_version: str


class ComponentState(CamelModel):
    """One component on one server, seen three ways."""

    component: ComponentId
    # What is actually on the server. The twin can see this; the console
    # cannot, except by taking an inventory.
    installed: str
    # What the console read at its last inventory; None before the first one.
    inventoried: str | None = None
    # A version waiting in the iDRAC job queue to be applied at the next
    # host reboot; None when nothing is queued.
    staged: str | None = None


class DeviceState(CamelModel):
    """One server at one step."""

    id: str
    name: str
    group: str
    # Map region ids for the host and its iDRAC (anatomy.py).
    host_region: str
    idrac_region: str
    discovered: bool = False
    power: PowerState = "serving"
    # True on the step where the iDRAC restarts itself to load its own new
    # firmware. The host does not restart with it.
    bmc_restarting: bool = False
    components: list[ComponentState]
    # Components where the console's inventory differs from the baseline.
    # Computed by the engine; empty before a baseline and an inventory exist.
    drift: list[ComponentId] = Field(default_factory=list)
    # Illustrative minutes this server has spent out of service so far.
    downtime_minutes: int = 0


class BaselineState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: BaselinePhase
    label: str
    description: str
    # Region ids on the map lit up at this step.
    active_regions: list[str]
    # The fleet, as data. Every counter below is computed from it.
    devices: list[DeviceState]
    catalog_chosen: bool = False
    baseline_defined: bool = False
    report_status: ReportStatus = "none"
    window_open: bool = False
    devices_discovered: int = Field(ge=0)
    devices_inventoried: int = Field(ge=0)
    # The console's view: servers whose inventory differs from the baseline.
    # None until a baseline and an inventory both exist.
    devices_out_of_baseline: int | None = None
    components_out_of_baseline: int | None = None
    # The twin's view: servers whose installed firmware differs from the
    # baseline. The console never sees this number directly.
    devices_actually_drifted: int | None = None
    # Whether the console's inventory still matches what is on the servers.
    inventory_current: bool = False
    # Update packages waiting in iDRAC job queues right now.
    updates_staged: int = Field(ge=0)
    # Update packages sent to servers so far (cumulative).
    packages_written: int = Field(ge=0)
    # Host reboots so far, split by whether a window was open.
    planned_reboots: int = Field(ge=0)
    # Exists to be 0: the model refuses any other value.
    unplanned_reboots: int = Field(ge=0, le=0)
    servers_serving: int = Field(ge=0)
    # Illustrative minutes since the console was deployed.
    elapsed_minutes: int
    # UI dwell ticks; the maintenance window gets the most.
    cycle_cost: int = 1


class BaselineInfo(CamelModel):
    """The baseline itself, served beside the trace so the UI lists its
    targets instead of asserting them."""

    name: str
    catalog: str
    groups: list[str]
    components: list[ComponentInfo]


class BaselineResponse(CamelModel):
    trace: list[BaselineState]
    baseline: BaselineInfo
    # The trace page's landing prose, leveled like every other block of text
    # in the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; holds no numbers.
    viz: Viz | None = None


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to systems
    # management; spell out jargon (iDRAC, baseline, DUP ...) on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Map regions this category lives in (ids from anatomy.py).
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


# --- maintenance-window planner (DCI-150; app/windows.py) -----------------------

PlanFleet = Literal["today", "seeded48"]


class GroupLoadIn(CamelModel):
    """How busy one group is: the share of the group's capacity in use, 0..1."""

    group: str
    utilization: float = Field(ge=0.0, le=1.0)


class PlanRequest(CamelModel):
    """Inputs to ``POST /api/plan``. With no loads and no ``max_down`` every
    group rolls one server at a time, which is the trace's own rule."""

    fleet: PlanFleet = "today"
    loads: list[GroupLoadIn] = Field(default_factory=list)
    ceiling: float = Field(default=0.9, gt=0.0, le=1.0)
    window_minutes: int = Field(default=120, ge=1, le=24 * 60)
    max_down: int | None = Field(default=None, ge=1, le=64)


class PlanServer(CamelModel):
    id: str
    group: str
    updates: int
    minutes: int


class GroupPlan(CamelModel):
    group: str
    servers: int
    utilization: float | None
    down_allowed: int
    lanes: list[list[PlanServer]]
    makespan: int
    lower_bound: int
    windows: list[list[list[PlanServer]]]
    blocked: str | None


class Plan(CamelModel):
    fleet: PlanFleet
    window_minutes: int
    ceiling: float
    lockstep_minutes: int
    lockstep_waves: list[int]
    independent_minutes: int
    independent_lower_bound: int
    windows_needed: int | None
    groups: list[GroupPlan]
    rule_note: str


class StalenessRow(CamelModel):
    """The console's view at one inventory interval (DCI-214)."""

    hours: float
    misreported: float  # servers shown compliant while drifted, on average
    right_together: float  # P(whole view right), all servers inventoried at once
    right_spread: float  # the same with inventories spread over the interval
    mean_hours_to_see: float


class BestInterval(CamelModel):
    weight: float
    hours: float


class Staleness(CamelModel):
    servers: int
    days_between_changes: float
    inventory_minutes: float
    weight: float
    selected: StalenessRow
    table: list[StalenessRow]
    best_hours: float
    best_by_weight: list[BestInterval]
    assumption_note: str
    schedule_note: str


class StalenessRequest(CamelModel):
    n: int = Field(default=500, ge=1, le=8000)
    days_between_changes: float = Field(default=90, ge=1, le=3650)
    c: float = Field(default=4, ge=0.1, le=120)  # minutes per server
    w: float = Field(default=0.05, ge=0.001, le=10)
    hours: float = Field(default=24, ge=1, le=720)
    level: int = Field(default=3, ge=1, le=5)


class CanarySize(CamelModel):
    """One canary size against the same defect (TI-051)."""

    size: int
    contains: float  # P(the canary holds an affected server)
    detection: float  # ... and the fault shows within the soak


class CanaryCell(CamelModel):
    """One server in the example draw."""

    affected: bool
    in_canary: bool
    variant: int | None  # 0 is the affected variant
    in_variant_canary: bool


class CanaryVariants(CamelModel):
    """One per variant against a random canary of the same size."""

    variants: int
    random_contains: float
    random_detection: float
    stratified_contains: float
    stratified_detection: float


class Canary(CamelModel):
    fleet: int
    affected: int
    size: int
    soak_days: float
    mean_days_to_show: float
    contains: float
    shows: float
    detection: float
    detection_independent: float
    servers_after_canary: int
    affected_exposed_if_missed: float  # expected, given the canary missed
    days_added: float
    table: list[CanarySize]
    by_variant: CanaryVariants | None
    cells: list[CanaryCell]
    placement_note: str
    soak_note: str
    timing_note: str
    procedure_note: str
    variant_note: str
    example_note: str


class CanaryRequest(CamelModel):
    fleet: int = Field(default=48, ge=2, le=400)
    affected: int = Field(default=3, ge=1, le=400)
    size: int = Field(default=2, ge=1, le=400)
    soak_days: float = Field(default=1, ge=0, le=90)
    mean_days_to_show: float = Field(default=7, ge=0, le=365)
    variants: int = Field(default=3, ge=2, le=8)
    draw: int = Field(default=1, ge=1, le=1000)
    level: int = Field(default=3, ge=1, le=5)
