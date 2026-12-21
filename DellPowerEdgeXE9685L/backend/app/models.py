"""Data models for the PowerEdge XE9685L digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, powerWatts, liquidWatts, airWatts,
gpusInDomain, ...), so the React frontend can consume responses directly.
None of the fields here camelize ambiguously. If you add one that does, pin
it with ``Field(alias=...)`` and check frontend/src/types.ts by hand (see
CLAUDE.md).

The subject is the Dell PowerEdge XE9685L: a 4U direct-liquid-cooled server
with two AMD EPYC 9005 processors and an eight-GPU NVIDIA HGX baseboard, for
the standard 19-inch Dell IR5000 rack. Dell's spec sheet says the liquid
loop captures 70% of the heat the server generates. The other 30% leaves in
air, through twelve fans. This twin is a heat ledger: every watt the server
draws is routed to liquid or to air by the kind of part that dissipates it,
and the two always sum to the draw.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.flow import FlowPath
from twinkit.viz import Viz

RegionKind = Literal[
    "gpu",         # the eight GPUs on the NVIDIA HGX baseboard (cold plates)
    "nvswitch",    # the NVLink switch complex that fuses the eight (cold plate)
    "cpu",         # the two AMD EPYC 9005 processors (cold plates)
    "memory",      # 24 DDR5 RDIMMs: air cooled
    "board",       # voltage regulators and the four PCIe switches: air cooled
    "network",     # the twelve PCIe Gen5 slots: per-GPU NICs and four more
    "storage",     # eight front U.2 NVMe drives and the BOSS-N1 boot module
    "coolant",     # the direct-liquid loop: supply and return manifolds
    "airflow",     # twelve fans in two banks: six for the CPU tray, six for the GPU tray
    "power",       # six 3,000 W power supplies
    "management",  # iDRAC9, the BMC that sequences all of this
]

# Power-on phases, in order. Liquid before silicon (as in the XE9712 and
# XE9785L twins), the host before any GPU, the NVLink fuse, the NICs, and
# last the load, which is where the heat split settles at Dell's 70/30.
PowerOnPhase = Literal[
    "off",       # racked in the IR5000, hoses and power cords connected
    "coolant",   # the rack loop verifies flow through this server's cold plates
    "standby",   # AC reaches the power supplies; iDRAC9 wakes on standby
    "post",      # the two EPYCs boot; the fans start
    "gpuinit",   # eight GPUs come out of reset; HBM trains: the long stage
    "fuse",      # NVSwitch fuses the eight GPUs into one NVLink domain
    "fabric",    # eight NICs train to the leaf, one per GPU
    "load",      # full load: the heat split settles, 70% liquid, 30% air
    # The feed-lost scenario only (feed.py).
    "feed-lost",      # one feed down: three supplies for the whole server
    "capped",         # the GPUs share what three supplies leave
    "feed-restored",  # six supplies again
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
    """The server floorplan, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[ServerRegion]
    # Where coolant, power or data travels on the map, and which trace
    # field says how much (twinkit.flow). Optional: empty draws the map
    # exactly as before.
    flow_paths: list[FlowPath] = Field(default_factory=list)
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class PowerOnState(CamelModel):
    """One step of the server power-on sequence; pure data the renderer consumes."""

    step: int
    phase: PowerOnPhase
    label: str
    description: str
    # Region ids in the server anatomy lit up at this step.
    active_regions: list[str]
    # Whole-server draw at the wall, in watts (illustrative).
    power_watts: int = Field(ge=0)
    # Heat leaving in the coolant: the parts under cold plates.
    liquid_watts: int = Field(ge=0)
    # Heat leaving in air, through the fans: everything else. On every
    # powered step this is above zero, and liquid + air == power exactly.
    air_watts: int = Field(ge=0)
    # liquid / power, as a percentage rounded to one decimal; 0 when dark.
    liquid_share_percent: float = Field(ge=0, le=100)
    # Coolant through this server's cold plates, litres per minute (illustrative).
    coolant_lpm: float
    # Return minus supply temperature, from Q = m_dot * cp * dT (illustrative).
    coolant_rise_c: float
    # Fan duty, 0-100 (illustrative). Never zero while the host is powered.
    fan_percent: int = Field(ge=0, le=100)
    # GPUs fused into the NVLink domain: 0, then exactly 8.
    gpus_in_domain: int = Field(ge=0, le=8)
    # Scale-out NICs trained onto the data-center fabric, 0 then 8.
    nics_up: int = Field(ge=0, le=8)
    # Illustrative wall-clock seconds since flow was verified.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (GPU init and HBM training) gets more.
    cycle_cost: int = 1


class RackArithmetic(CamelModel):
    """One IR5000 rack of these servers, as arithmetic on the trace's last
    step. Dell's figure is the GPU count (96); the rest follows from it."""

    gpus_per_server: int
    # Dell: up to 96 GPUs per rack.
    gpus_per_rack: int
    servers_per_rack: int
    server_rack_units: int
    rack_units_of_servers: int
    rack_watts: int
    rack_liquid_watts: int
    rack_air_watts: int
    # The air-cooled comparison: the 6U XE9680 in the same rack units.
    air_cooled_server_rack_units: int
    air_cooled_servers_in_same_units: int
    air_cooled_gpus_in_same_units: int


class PowerOnResponse(CamelModel):
    trace: list[PowerOnState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared HeroCounter, LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    # The rack the last step multiplies into (pure arithmetic, engine.py).
    rack: RackArithmetic | None = None
    # The Power-on page's landing prose, leveled like every other block of
    # text in the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


class SharePoint(CamelModel):
    """The heat split at one GPU load (DCI-209, ``sweep.py``)."""

    # 0 is the trace's GPUs-near-idle step, 1 its full-load step.
    utilisation: float = Field(ge=0, le=1)
    power_watts: int
    liquid_watts: int
    air_watts: int
    liquid_share_percent: float
    coolant_rise_c: float
    rack_air_kw: float = Field(alias="rackAirKw")
    rack_liquid_kw: float = Field(alias="rackLiquidKw")


class SweepResponse(CamelModel):
    straight: list[SharePoint]
    cube: list[SharePoint]
    dell_capture_percent: int
    gpus_per_rack: int
    servers_per_rack: int
    notes: list[str]


class FeedState(PowerOnState):
    """One step of the feed-lost scenario (``feed.py``): the power-on state
    plus what the supplies can give and what each GPU gets."""

    feeds_up: int = Field(ge=0, le=2)
    psus_live: int = Field(ge=0, le=6)
    # What the live supplies can deliver, and what the parts ask of them.
    supply_capacity_watts: int
    supply_output_watts: int
    # Demand above capacity; above zero only before the cap acts.
    shortfall_watts: int = Field(ge=0)
    gpu_watts_each: int = Field(ge=0)


class FeedRack(CamelModel):
    """One IR5000 rack with every server on one feed."""

    servers: int
    full_watts: int
    capped_watts: int
    capped_output_watts: int


class FeedResponse(CamelModel):
    trace: list[FeedState]
    viz: Viz | None = None
    rack: RackArithmetic | None = None
    feed_rack: FeedRack
    scenario: str
    mode: str
    intro_title: str = ""
    intro: str = ""


class ScenarioInfo(CamelModel):
    id: str
    name: str
    summary: str


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to GPU servers;
    # spell out Dell and NVIDIA jargon (HGX, NVLink, DLC, RDHx, ...) on
    # first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Server regions this category slots into (ids from anatomy.py).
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


# --- how warm the coolant can be (DCI-383, ``supply.py``) -----------------------

class SupplyPlate(CamelModel):
    """One GPU plate's steady state. Every figure but the inlet follows from
    estimates (``SupplyResponse.constants``)."""

    inlet_c: float
    clock: float = Field(ge=0, le=1)
    # None when no steady temperature exists even at the lowest clock.
    die_c: float | None
    gpu_watts: float | None
    leakage_watts: float | None
    loop_gain: float | None
    # 1 / (1 - loop gain): how many times an extra watt counts.
    amplification: float | None
    # What a model with the GPU held at its full watts would report.
    blind_die_c: float
    state: Literal["full", "throttled", "over-limit", "runaway"]
    limited_by: Literal["none", "temperature", "power cap", "runaway"]


class SupplyLimits(CamelModel):
    r_eff_k_per_w: float = Field(alias="rEffKPerW")
    capacity_w_per_k: float = Field(alias="capacityWPerK")
    leak_star_w: float
    t_star_c: float
    full_clock_limit_c: float
    runaway_supply_c: float
    floor_limit_c: float
    blind_limit_c: float


class SupplyCurvePoint(CamelModel):
    supply_c: float
    # The last plate on the path, which is the warmest.
    clock: float
    first_clock: float
    die_c: float | None
    gpu_watts: float | None
    state: str


class SupplyFoulingRow(CamelModel):
    foul: float
    r_eff_k_per_w: float = Field(alias="rEffKPerW")
    leak_star_w: float
    t_star_c: float
    runaway_supply_c: float
    full_clock_limit_c: float


class SupplyLayoutRow(CamelModel):
    id: str
    label: str
    plates_per_path: int
    path_flow_lpm: float
    full_clock_limit_c: float
    runaway_supply_c: float


class SupplySensitivityRow(CamelModel):
    id: str
    label: str
    full_clock_limit_c: float
    runaway_supply_c: float


class SupplyConstant(CamelModel):
    id: str
    label: str
    value: str
    # "Dell, through a summary" | "Dow" | "estimate"
    basis: str
    note: str = ""


class SupplyReference(CamelModel):
    """A vendor's coolant temperature for another product, for scale."""

    id: str
    temperature_c: float
    label: str
    note: str
    basis: str


class SupplyResponse(CamelModel):
    title: str
    supply_c: float
    foul: float
    layout: str
    cap: bool
    plates: list[SupplyPlate]
    limits: SupplyLimits
    curve: list[SupplyCurvePoint]
    fouling: list[SupplyFoulingRow]
    layouts: list[SupplyLayoutRow]
    sensitivity: list[SupplySensitivityRow]
    constants: list[SupplyConstant]
    references: list[SupplyReference]
    notes: list[str]
