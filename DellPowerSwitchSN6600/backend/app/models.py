"""Data models for the PowerSwitch SN6600-LD digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, switchesFlooded, flowLpm, itWatts,
liquidWatts, airWatts, fansInRack, linksUp, ...), so the React frontend can
consume responses directly.

The subject is a rack of eight liquid-cooled Ethernet switches, the shape
Dell sells as PowerRack for networking. The story is the coolant: the
SN6600-LD has no fan units and no power supplies of its own, so its heat
leaves through two quick-disconnect couplers and its power arrives on a
48 V busbar. The trace is the order that follows from that: coolant before
power, flow before links.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.flow import FlowPath
from twinkit.viz import Viz

RegionKind = Literal[
    "power",       # the rack's 48 V DC busbar and the shelves that feed it
    "management",  # rack-level management (Dell Integrated Rack Controller)
    "manifold",    # the rack's supply and return coolant manifolds
    "switch",      # one SN6600-LD, 2RU; eight per rack
    "cdu",         # coolant distribution unit: pumps and a heat exchanger
    "facility",    # the building's water loop the CDU rejects heat into
    "optics",      # 64 OSFP cages with riding heat sinks on the coolant
    "asic",        # NVIDIA Spectrum-6, 102.4 Tb/s
    "cpu",         # the switch's x86 management board and BMC
    "coldplate",   # the coolant circuit inside one switch
    "coupling",    # the UQD8 blind-mate pair: one cold, one hot
]

# Phases, in order. The first half is plumbing, and nothing electrical
# happens in it; the second half is an ordinary switch bring-up that is only
# allowed to start because the first half finished.
BringUpPhase = Literal[
    "off",        # racked; switches still hold their factory nitrogen
    "seat",       # switches seated: couplers blind-mate, busbar clips engage
    "fill",       # the CDU floods the loop and vents the nitrogen — the long stage
    "verify",     # design flow on every switch, every connection checked for leaks
    "power",      # the 48 V busbar goes live; BMC and CPU up, ASIC in reset
    "nos",        # the network OS boots and programs the Spectrum-6
    "linktrain",  # optics power up and 1,024 ports train
    "traffic",    # line rate: every watt the switches draw leaves in coolant
    "steady",     # steady state
    # The flow-lost scenario only (TI-062); the healthy trace never reaches these.
    "flowlost",   # both pumps stop with the switches at full load
    "heating",    # standing coolant and cold plate warm
    "warning",    # NVIDIA's high-temperature warning band
    "shutdown",   # firmware shuts the ASIC down; the twin drops the busbar
    "restore",    # pumps back, no power yet
    "reverify",   # flow verified and leak-checked again
    "repower",    # busbar live again
    "relink",     # links trained again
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
    photo: Photo | None = None


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class RackAnatomy(CamelModel):
    """The rack map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[RackRegion]
    # Where coolant, power or data travels on the map, and which trace
    # field says how much (twinkit.flow). Optional: empty draws the map
    # exactly as before.
    flow_paths: list[FlowPath] = Field(default_factory=list)
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class RackState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: BringUpPhase
    label: str
    description: str
    # Region ids on the map lit up at this step.
    active_regions: list[str]
    # Switches whose coolant circuit holds liquid, not nitrogen: 0, then 8.
    switches_flooded: int = Field(ge=0, le=8)
    # Rack coolant flow, litres per minute: 8 x NVIDIA's 5.7 once verified.
    flow_lpm: float = Field(ge=0)
    # Electrical load of the eight switches, and where its heat goes.
    it_watts: int = Field(ge=0)
    liquid_watts: int = Field(ge=0)
    # Heat from any component with no cold plate under it. Exists to be 0.
    air_watts: int = Field(ge=0)
    # Fan units in the rack's switches: 8 x NVIDIA's listed count, which is 0.
    fans_in_rack: int = Field(ge=0)
    # Return-minus-supply coolant temperature at this load and flow.
    coolant_rise_c: float = Field(ge=0)
    # 800 Gb/s ports with link, of 8 x 128 = 1,024.
    links_up: int = Field(ge=0, le=1024)
    # Switching capacity in service: 0, then 8 x 102.4 = 819.2 Tb/s.
    switching_tbps: float = Field(ge=0)
    # Illustrative seconds since the rack was rolled into place.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (fill and purge) gets the most.
    cycle_cost: int = 1


class BranchState(RackState):
    """A step with one reading per switch (DCI-205). Only the opt-in
    ``starved-branch`` scenario's added step is one, so the healthy trace's
    wire format does not change."""

    # Coolant flow and rise in each switch's branch, switch 1 first.
    branch_flow_lpm: list[float]
    branch_rise_c: list[float]


class FlowLossState(RackState):
    """A step of the opt-in ``flow-lost`` scenario (TI-062). Only its added
    steps are these, so the healthy trace's wire format does not change."""

    # The lumped cold plate and standing coolant of one switch, °C.
    coolant_temp_c: float
    # Seconds since the pumps stopped; None once flow is back.
    seconds_since_flow_lost: float | None = None
    # Heat one switch's plate and coolant hold above the flowing temperature.
    heat_stored_kj: float
    # Whether design flow has been verified (the gate for power).
    flow_verified: bool


class RideThroughCase(CamelModel):
    """Seconds from pump stop to the ASIC limit for one pair of assumptions."""

    coolant_l: float
    headroom_k: float
    heat_capacity_j_per_k: float
    seconds: float


class ThermalBand(CamelModel):
    """One row of NVIDIA's ASIC temperature definitions for the SN6000."""

    asic_c: str
    status: str
    action: str


class FlowLossResponse(CamelModel):
    switch_watts: int
    copper_kg: float
    copper_cp_j_per_kg_k: float
    default_coolant_l: float
    default_headroom_k: float
    default_seconds: float
    start_temp_c: float
    limit_temp_c: float
    coolant_options_l: list[float]
    headroom_options_k: list[float]
    cases: list[RideThroughCase]
    bands: list[ThermalBand]
    intro: str
    air_cooled: str
    protection: str
    provenance: str
    sources: list[SourceLink] = Field(default_factory=list)


class Scenario(CamelModel):
    id: str
    name: str
    summary: str


class BranchCase(CamelModel):
    """One branch at ``k`` times the normal resistance, seven normal."""

    k: float
    starved_flow_lpm: float
    other_flow_lpm: float
    starved_rise_c: float
    other_rise_c: float
    rack_flow_lpm: float
    mixed_rise_c: float
    manifold_psi: float
    return_at_max_supply_c: float


class BranchPump(CamelModel):
    id: str
    name: str
    meter_note: str
    cases: list[BranchCase]


class BranchTolerance(CamelModel):
    rise_limit_c: float
    min_flow_lpm: float
    k_constant_flow: float
    k_constant_pressure: float


class BranchesResponse(CamelModel):
    switches: int
    healthy_flow_lpm: float
    healthy_rise_c: float
    design_flow_lpm: float
    switch_watts: int
    intro: str
    provenance: str
    pumps: list[BranchPump]
    tolerances: list[BranchTolerance]


class Arithmetic(CamelModel):
    """The constants the trace is computed from, served so the UI can show
    the sums. ``air_sibling_*`` describe NVIDIA's air-cooled SN6600, the same
    ASIC in a 3RU chassis, for the side-by-side."""

    switches_per_rack: int
    switch_tbps: float
    rack_tbps: float
    ports_per_switch: int
    switch_typical_watts: int
    switch_flow_lpm: float
    rack_flow_lpm: float
    fan_units_per_switch: int
    rack_units_per_switch: int
    supply_min_c: int
    supply_max_c: int
    air_sibling_typical_watts: int
    air_sibling_fan_units: int
    air_sibling_rack_units: int


class BringUpResponse(CamelModel):
    # A union, so a scenario step keeps its own fields through leveling.
    trace: list[BranchState | FlowLossState | RackState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow, TraceCharts and Timeline draw.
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
    # A paragraph for a technically skilled reader new to liquid-cooled
    # networking; spell out jargon (UQD, CDU, PG25, busbar ...) on first use.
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
