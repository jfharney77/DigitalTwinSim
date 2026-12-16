"""Data models for the Dell PowerEdge HS5610 digital twin.

snake_case in Python, camelCase over the wire. The subject is where a
technician stands: the trace tells one server's story (rack, power, run,
DIMM swap, run) for two builds side by side, the standard rear-I/O build
and the cold-aisle-service build on blind-mate power rails.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "cpu",         # an Intel Xeon processor
    "dimm",        # a DDR5 DIMM slot
    "storage",     # front or rear drive bays
    "boot",        # the BOSS-N1 boot device
    "network",     # the OCP card
    "riser",       # the PCIe risers
    "management",  # the BMC: iDRAC9 or Open Server Manager
    "fan",         # the fan wall
    "power",       # a power supply
    "rail",        # a blind-mate power pass-through bracket
    "airflow",     # an aisle: where the technician stands
]

# Phases, in order: the life of one server from racking to a repaired DIMM.
ServicePhase = Literal[
    "install",   # racked and powered for the first time
    "running",   # in service, then a DIMM reports errors
    "service",   # powered down, out of the rack, DIMM swapped, back in
    "restored",  # running again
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


Build = Literal["rear-io", "cold-aisle"]
Where = Literal["cold", "hot", "away"]


class BuildState(CamelModel):
    """One build's side of a story step: where the technician stands and
    what that has cost so far."""

    build: Build
    action: str                 # what the technician does at this step, in this build
    tech_location: Where
    hot_aisle_entries: int      # walks from the cold aisle into the hot aisle so far
    hot_aisle_minutes: float    # time spent in the hot aisle so far (illustrative)
    power_cords_touched: int    # power-cord plug or unplug actions so far
    server_powered: bool
    server_position: Literal["racked", "slid-out"]
    exhaust_c: float            # this server's exhaust air, from the energy balance
    tech_air_c: float           # the air the technician stands in; 0 when away
    # The step is Dell's documented procedure (source 2), not the twin's.
    dell_documented: bool


class ServiceState(CamelModel):
    """One step of the story, told for both builds side by side."""

    step: int
    phase: ServicePhase
    label: str
    description: str
    active_regions: list[str]
    rear: BuildState
    cold: BuildState
    inlet_c: float
    # The least the hot aisle can be while servers like this one run.
    hot_aisle_floor_c: float
    # Hot-aisle entries, rear-io minus cold-aisle, so far.
    entries_saved: int
    # Flat copies for the shared charts (twinkit.viz reads top-level fields).
    rear_entries: int
    cold_entries: int
    rear_exhaust_c: float
    cycle_cost: int = 1


# --- The psu-fails scenario (a second response; the default one is untouched) --

class PsuSide(BuildState):
    """One policy's side of a power-supply step."""

    downtime_minutes: float     # power-off to back in service so far (illustrative)


class PsuState(CamelModel):
    step: int
    phase: ServicePhase
    label: str
    description: str
    active_regions: list[str]
    rear: PsuSide
    walk: PsuSide               # cold-aisle build, walks round the back
    stay: PsuSide               # cold-aisle build, stays in front
    inlet_c: float
    hot_aisle_floor_c: float
    # Flat copies for the shared charts.
    rear_entries: int
    walk_entries: int
    stay_entries: int
    rear_downtime: float
    walk_downtime: float
    stay_downtime: float
    cycle_cost: int = 1


class PolicyCost(CamelModel):
    """What one fault of each kind costs a policy."""

    id: Literal["rear", "walk", "stay"]
    name: str
    dimm_entries: int
    dimm_downtime_minutes: float
    psu_entries: int
    psu_downtime_minutes: float


class PsuResponse(CamelModel):
    scenario: Literal["psu-fails"]
    trace: list[PsuState]
    viz: Viz | None = None
    policies: list[PolicyCost]
    assumptions: list[str]
    intro_title: str
    intro: str


class ScenarioInfo(CamelModel):
    id: str
    name: str
    summary: str


class ConfigCheck(CamelModel):
    """A configuration asked for, and Dell's answer with its reason."""

    id: str
    build: Build
    cma: bool
    rear_cable_without_blind_mate: bool
    allowed: bool
    reason: str
    source: str


class EnergyBalance(CamelModel):
    """The twin's one physics line, with its labelled inputs."""

    inlet_c: float
    power_w: float
    airflow_cfm: float
    airflow_m3s: float
    rho_cp: float
    rise_k: float
    exhaust_c: float


class ServiceResponse(CamelModel):
    trace: list[ServiceState]
    viz: Viz | None = None
    checks: list[ConfigCheck] = Field(default_factory=list)
    balance: EnergyBalance | None = None
    intro_title: str = ""
    intro: str = ""


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to the product; spell
    # out Dell and AMD jargon on first use.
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
