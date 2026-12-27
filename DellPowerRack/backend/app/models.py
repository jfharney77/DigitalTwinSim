"""Data models for the Dell PowerRack digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, madeConnections, racksValidated,
switchingTbps, siteHours, ...), so the React frontend can consume responses
directly. None of the fields here camelize ambiguously (no embedded digits
or acronyms), so no explicit aliases are needed; ``switching_tbps`` becomes
``switchingTbps``, which ``frontend/src/types.ts`` matches. If you add one
that does, pin it with ``Field(alias=...)`` and check types.ts by hand.

The subject is Dell PowerRack, the rack-scale family Dell announced at Dell
Technologies World on May 18, 2026: PowerRack for compute, for networking
and for Exascale storage, each managed by the Dell Integrated Rack
Controller. Its one idea is where the work happens. Every connection
inside a rack is made and tested at the factory, so the site lands only the
services that cross a rack's boundary: power, coolant and uplinks. The
trace therefore carries a connection ledger, and one counter,
``in_rack_connections_made_on_site``, which exists to be zero and is
counted from the ledger rather than asserted.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "dock",         # a rack's service entry: where a site service lands
    "power",        # the rack's power shelves and busbar
    "management",   # the Dell Integrated Rack Controller, one per rack
    "compute",      # GPU compute trays (PowerRack for compute)
    "switch",       # PowerSwitch SN6600 switches (PowerRack for networking)
    "storage",      # Exascale storage nodes (PowerRack for storage)
    "cabling",      # the factory-installed cabling inside a rack
    "cdu",          # in-rack coolant distribution (PowerCool CDU class)
    "air",          # the air-cooled rack's fans and rear airflow
    "sitepower",    # the site's power feeds
    "sitenetwork",  # the site's network: uplinks and rack-to-rack trunks
    "facility",     # facility water
]

#: Kinds that belong to the site, not to any rack.
SITE_KINDS: frozenset[str] = frozenset({"sitepower", "sitenetwork", "facility"})

RackId = Literal["compute", "network", "storage"]
ConnectionMedium = Literal["power", "coolant", "data", "management"]
# ``internal``: both ends inside one rack. ``site``: a site service to a dock.
ConnectionScope = Literal["internal", "site"]
Location = Literal["factory", "transit", "site"]

# Delivery phases, in order. The first three happen at Dell's factory, the
# fourth on a truck, the rest at the customer's site.
DeliveryPhase = Literal[
    "order",      # the configuration is fixed; nothing is built
    "integrate",  # factory: devices racked, every in-rack connection made
    "burnin",     # factory: end-to-end test of each rack as a unit, the long stage
    "ship",       # racks travel assembled
    "position",   # site: racks rolled into place, nothing connected
    "power",      # site: power feeds landed; rack controllers wake
    "coolant",    # site: facility water joined to the liquid-cooled racks
    "uplinks",    # site: uplinks and rack-to-rack trunks landed
    "verify",     # site: each rack rechecked against its factory record
    "online",     # workloads running
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class RackRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    # Which rack the region belongs to; ``None`` for site services. The
    # frontend derives each rack's outline from this, so the racks are data.
    rack: RackId | None = None
    photo: Photo | None = None


class Connection(CamelModel):
    """One connection the drawing stands for. ``scope`` is derived from the
    two ends (see ``anatomy.scope_of``), never hand-labelled."""

    id: str
    source: str  # region id
    target: str  # region id
    medium: ConnectionMedium
    scope: ConnectionScope


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class RackAnatomy(CamelModel):
    """Three racks on a site, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[RackRegion]
    connections: list[Connection] = Field(default_factory=list)
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class DeliveryState(CamelModel):
    """One step of the delivery; pure data the renderer consumes."""

    step: int
    phase: DeliveryPhase
    label: str
    description: str
    # Region ids lit at this step.
    active_regions: list[str]
    # Where the racks are.
    location: Location
    # Ids of every connection made so far (cumulative), from the ledger.
    made_connections: list[str]
    # Connections made at the factory so far.
    connections_made_at_factory: int = Field(ge=0)
    # Connections made at the customer's site so far: service landings only.
    connections_made_on_site: int = Field(ge=0)
    # In-rack connections made at the customer's site. Exists to be zero,
    # and is counted from the ledger, not written down.
    in_rack_connections_made_on_site: int = Field(ge=0)
    # Service landings still to make on site.
    site_connections_remaining: int = Field(ge=0)
    # Racks that have passed the factory's end-to-end test: 0 or 3.
    racks_validated: int = Field(ge=0, le=3)
    # Racks running workloads: 0 or 3.
    racks_online: int = Field(ge=0, le=3)
    # Switching capacity online in the networking rack, Tb/s: 0 until the
    # rack is online, then switches x per-switch capacity.
    switching_tbps: float = Field(ge=0)
    # Hours since the racks were delivered (0 before delivery). The total is
    # Dell's claim; the split between steps is illustrative.
    site_hours: float = Field(ge=0)
    # Illustrative hours since the order was fixed.
    elapsed_hours: float = Field(ge=0)
    # UI dwell ticks; the long stage (factory end-to-end test) gets the most.
    cycle_cost: int = 1


class DeliveryResponse(CamelModel):
    trace: list[DeliveryState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    # The landing page's prose, leveled like every other block of text in
    # the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to rack-scale systems; spell
    # out Dell jargon (IRC, CDU, busbar, ...) on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Rack regions this category slots into (ids from anatomy.py).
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


class FactoryStage(CamelModel):
    """One stage of an order's life, from the trace's own clock (DCI-215)."""

    id: str
    label: str
    hours: float


class FactoryRow(CamelModel):
    rate_per_week: float
    test_busy_percent: float
    integration_busy_percent: float
    station_wait_hours: float | None  # the test alone, random arrivals
    integration_wait_hours: float | None
    test_wait_hours: float | None
    lead_time_hours: float | None  # None: the queue grows without limit
    method: str  # "exact", "approximate", "simulated" or "unstable"


class Factory(CamelModel):
    rate_per_week: float
    test_bays: int
    retest_percent: float
    arrivals: str
    stages: list[FactoryStage]
    mean_test_hours: float
    integration_bays_needed: int
    test_bays_needed: int
    max_racks_per_week: float
    selected: FactoryRow
    table: list[FactoryRow]
    line_note: str
    station_note: str
    labels_note: str


class FactoryRequest(CamelModel):
    rate_per_week: float = Field(default=2, ge=0.1, le=4)
    test_bays: int = Field(default=1, ge=1, le=4)
    retest_pct: float = Field(default=10, ge=0, le=50)
    arrivals: Literal["random", "scheduled"] = "random"
    level: int = Field(default=3, ge=1, le=5)


# --- failure scenario: a link that did not survive transit (TI-081) ----------
# Separate models, so the default ``/api/delivery`` answer is unchanged.

ScenarioPhase = Literal[
    "order", "integrate", "burnin", "ship", "position", "power", "coolant",
    "uplinks",
    "verify-fails",  # one rack's recheck fails; that rack is held
    "two-online",    # the other two racks go live on the nominal clock
    "reseat",        # in-rack work on site
    "reverify",      # the held rack is rechecked
    "online",
]


class ScenarioState(DeliveryState):
    phase: ScenarioPhase
    # Racks held back from production.
    held_racks: list[RackId] = Field(default_factory=list)
    # Connections currently failing the comparison with the factory record.
    failed_connections: list[str] = Field(default_factory=list)
    # Connections unmade and made again at the customer's site so far.
    remade_connections: list[str] = Field(default_factory=list)


class ScenarioClock(CamelModel):
    """Site hours for the held rack, from delivery to live, one way of
    finding the fault."""

    id: str
    label: str
    what_if: bool
    links_tested: int = Field(ge=0)
    search_hours: float = Field(ge=0)
    site_hours: float = Field(ge=0)
    hours_over_claim: float


class ScenarioResponse(CamelModel):
    scenario: str
    trace: list[ScenarioState]
    viz: Viz | None = None
    intro_title: str = ""
    intro: str = ""
    failed_link_label: str = ""
    claim_hours: float = 0
    clocks: list[ScenarioClock] = Field(default_factory=list)
    clock_note: str = ""


class ScenarioInfo(CamelModel):
    id: str
    name: str
    summary: str
