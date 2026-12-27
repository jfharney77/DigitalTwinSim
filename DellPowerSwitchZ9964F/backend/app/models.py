"""Data models for the PowerSwitch Z9964F-ON digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, endpointsReachable, maxHops,
switchesUsed, cfTiers, regionIds, ...), so the React frontend can consume
responses directly. Field names were chosen to camelize unambiguously: the
breakout count is ``breakout_ports`` rather than anything with ``200g`` in it,
which would camelize to an awkward key (see CLAUDE.md's alias gotcha).

The subject is a switch, but the story is a fabric. The Dell PowerSwitch
Z9964F-ON (air, 3U) and Z9964FL-ON (direct liquid cooled, 2U ORv3) carry a
Broadcom Tomahawk 6 at 102.4 Tb/s. Split into 512 ports of 200 Gb/s, that
radix lets a two-tier leaf/spine reach radix**2 / 2 = 131,072 endpoints
without blocking. A 51.2 Tb/s chip at the same 200 Gb/s link speed has a
radix of 256 and a two-tier ceiling of 32,768; past that it needs a third
tier. The trace carries both fabrics side by side: the real one (``tiers``,
``switches_used`` ...) and the counterfactual (``cf_tiers``,
``cf_switches`` ...) that a lower-radix chip would need at the same scale.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "ghost",     # the third tier a 51.2T chip would need — drawn, never built
    "spine",     # the spine tier of the two-tier Clos
    "manager",   # SmartFabric Manager for SONiC — builds the fabric, then steps aside
    "optics",    # the leaf-to-spine link band (200 Gb/s links)
    "leaf",      # the leaf tier, one leaf per GPU pod
    "endpoint",  # GPU pods: the 200 Gb/s NIC ports the fabric exists to join
    "chassis",   # one switch, opened: power and cooling (air, or DLC on the FL)
    "asic",      # Broadcom Tomahawk 6, 102.4 Tb/s
    "ports",     # 64 OSFP224 cages, broken out to 512 x 200 Gb/s
    "nos",       # Enterprise SONiC Distribution by Dell Technologies
]

# Phases, in order. The first half is one switch coming up (power, the
# network OS, the breakout that sets its radix, link training); the second
# half is the fabric that radix makes possible (built, grown, steady).
FabricPhase = Literal[
    "off",        # racked and cabled, dark
    "power",      # PSUs and fans (or the DLC loop) up; the ASIC held in reset
    "nos",        # Enterprise SONiC boots and programs the Tomahawk 6
    "breakout",   # 64 x 1.6 Tb/s cages configured as 512 x 200 Gb/s: radix 512
    "linktrain",  # 512 lanes of 200G-class PAM4 SerDes train — the long stage
    "fabric",     # SmartFabric Manager builds the two-tier Clos
    "scale",      # the endpoint count grows toward the two-tier ceiling
    "steady",     # any endpoint reaches any other in at most three switch hops
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class FabricRegion(CamelModel):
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


class FabricAnatomy(CamelModel):
    """The fabric map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[FabricRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class FabricState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: FabricPhase
    label: str
    description: str
    # Region ids on the map lit up at this step.
    active_regions: list[str]
    # 200 Gb/s ports the switch presents after breakout: 0, then 512. This is
    # the radix, and the radix is the whole story.
    breakout_ports: int = Field(ge=0, le=512)
    # The real fabric (Z9964F-ON, radix 512). All zero until the fabric exists.
    tiers: int = Field(ge=0, le=3)
    endpoints_reachable: int = Field(ge=0)
    max_hops: int = Field(ge=0)
    switches_used: int = Field(ge=0)
    optics_used: int = Field(ge=0)
    fabric_max_kw: int = Field(ge=0)
    # The counterfactual: the same endpoints on a 51.2 Tb/s chip at the same
    # 200 Gb/s link speed (radix 256, Dell's Z9864F-ON class).
    cf_tiers: int = Field(ge=0, le=3)
    cf_max_hops: int = Field(ge=0)
    cf_switches: int = Field(ge=0)
    cf_optics: int = Field(ge=0)
    cf_fabric_max_kw: int = Field(ge=0)
    # Illustrative seconds since the first switch was powered. The second half
    # of the trace is a build-out, so the clock jumps to days.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (link training) gets the most.
    cycle_cost: int = 1


class Arithmetic(CamelModel):
    """The constants the trace is computed from, served so the UI can show
    the formula rather than assert it."""

    radix: int
    cf_radix: int
    link_gbps: int
    two_tier_ceiling: int
    cf_two_tier_ceiling: int
    switch_max_watts: int
    cf_switch_max_watts: int


class ThermalInput(CamelModel):
    """One input of the optics thermal model (DCI-158), with where it came
    from. ``estimated`` is False only for Dell's figures."""

    id: str
    label: str
    unit: str
    value: float
    estimated: bool
    source: str


class ThermalRow(CamelModel):
    """Both orientations at one inlet temperature: the least fan speed that
    keeps every module at its case limit, its watts, the hottest case, and
    the exhaust orientation's preheat. None above the inlet ceiling."""

    t_in: float
    intake_speed: float | None = None
    intake_fan_w: int | None = None
    intake_case_c: float | None = None
    exhaust_speed: float | None = None
    exhaust_fan_w: int | None = None
    exhaust_case_c: float | None = None
    exhaust_preheat_k: float | None = None


class ThermalResponse(CamelModel):
    """``GET /api/thermal``: the Z9964F-ON's optics and fan wall."""

    inputs: list[ThermalInput]
    rows: list[ThermalRow]
    intake_ceiling_c: float
    exhaust_ceiling_c: float
    exhaust_minimiser: float
    typical_inlet_c: float
    fl_gap_w: int
    fleet_switches: int
    fleet_endpoints: int
    fleet_orientation_mwh_year: float
    note: str


class FabricResponse(CamelModel):
    trace: list[FabricState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Additive; the trace is unchanged.
    viz: Viz | None = None
    arithmetic: Arithmetic
    # The trace page's landing prose, leveled like every other block of text
    # in the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to AI fabrics; spell
    # out jargon (radix, Clos, SerDes, SONiC, RoCE ...) on first use.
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


class ReliabilityDesign(CamelModel):
    """One fabric's part counts read as failure sources and blast radii
    (TI-063). The counts are the trace's; every rate and hour figure rests on
    the estimated MTBFs beside it."""

    id: str
    label: str
    radix: int
    tiers: int
    switches: int
    link_ends: int
    endpoints_per_leaf: int
    leaves: int
    # Link ends on the endpoint-to-leaf links: the only ones whose failure
    # cuts an endpoint off.
    access_link_ends: int
    top_switches: int
    hours_per_switch_failure: float
    hours_per_link_end_failure: float
    # Every failed part counted as stopping the job.
    interrupts_per_week: float
    # Only failures that cut an endpoint off: leaves and access link ends.
    cutting_interrupts_per_week: float
    # From leaf failures only.
    stranded_endpoint_hours_per_year: float


class ReliabilityResponse(CamelModel):
    """``GET /api/reliability``."""

    endpoints: int
    switch_mtbf_hours: int
    link_end_mtbf_hours: int
    repair_hours: int
    switch_mtbf_choices: list[int]
    link_end_mtbf_choices: list[int]
    # This design first, then the 256-port counterfactual.
    designs: list[ReliabilityDesign]
    # The leaf and pod the map outlines.
    highlight_regions: list[str]
    finding: str
    assumptions: list[str]
