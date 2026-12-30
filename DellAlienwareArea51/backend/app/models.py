"""Data models for the Alienware Area-51 desktop digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, intakeCfm, exhaustFans,
unfilteredIntakeCfm, pressurePa, ...), so the React frontend can consume
responses directly. No field here camelizes ambiguously (no embedded digits
or acronyms); check frontend/src/types.ts by hand if you add one that might.

The subject is a full-tower gaming desktop whose case is pressurised: every
fan blows in through a filter, no fan pulls out, and heated air leaves
through passive vents at the rear because the inside is at a higher pressure
than the room. The one idea is that airflow ledger. On every step

    front + bottom + top = intake = exhaust = rear vent + slot vents

and two counters exist to be zero: ``exhaust_fans`` (counted from the fan
table, not typed in) and ``unfiltered_intake_cfm`` (air that entered without
passing a filter, which is what a case at negative pressure would have).
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.flow import FlowPath
from twinkit.viz import Viz

RegionKind = Literal[
    "filter",    # a removable dust filter on an intake face
    "fan",       # a bank of intake fans (there is no other sort here)
    "radiator",  # the liquid cooler's radiator, under the top fans
    "cpu",       # the processor, under the liquid cooler's cold plate
    "memory",    # the two DDR5 modules
    "board",     # motherboard, M.2 drives, regulators, ports
    "gpu",       # the graphics card, the biggest heat source
    "supply",    # the power supply unit
    "vent",      # a passive opening at the rear: no fan behind it
]

# Phases, in order. The fans start before there is heat to move, the machine
# boots and idles, a game loads (processor first), the graphics card ramps,
# both run together, the case and the liquid loop heat-soak for the length of
# the session (the long stage), and the fans run on after the game ends.
AirflowPhase = Literal[
    "off",       # plugged in, switched off, no air moving
    "spinup",    # the fans start and the case pressurises
    "boot",      # firmware and the operating system
    "idle",      # desktop idle: little heat, little air
    "load",      # a game loads: the processor works first
    "ramp",      # the graphics card climbs toward full power
    "peak",      # processor and card together, fans still catching up
    "soak",      # the session: everything reaches its steady temperature
    "cooldown",  # the game ends; the fans run on and the case stays pressurised
    # The clogged-bottom-filter scenario, all at the peak load.
    "clean",       # filters clean, the session's peak step
    "quarter",     # the bottom filter passes a quarter less
    "half",        # the bottom filter passes half
    "compensate",  # every fan sped up until the total is back
    "cleaned",     # the filter washed; the peak step again
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class TowerRegion(CamelModel):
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


class TowerAnatomy(CamelModel):
    """The tower drawn as an airflow map, front at x = 0. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[TowerRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None
    # Where coolant, power or data travels on the map, and the trace field
    # that says how much (twinkit.flow). Optional and additive.
    flow_paths: list[FlowPath] = Field(default_factory=list)


class AirflowState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: AirflowPhase
    label: str
    description: str
    # Region ids lit at this step.
    active_regions: list[str]
    # Fan speed as a percentage of full speed (illustrative per step).
    fan_percent: int
    # Fans turning, by direction. ``exhaust_fans`` is counted from the
    # engine's fan table and exists to be zero.
    intake_fans_running: int
    exhaust_fans: int = Field(ge=0, le=0)
    # The three intake terms, in cubic feet per minute (CFM).
    front_cfm: int
    bottom_cfm: int
    top_cfm: int
    # Their sum, and the sum of what leaves. Asserted equal on every step.
    intake_cfm: int
    rear_vent_cfm: int
    slot_vent_cfm: int
    exhaust_cfm: int
    # Air that got in without crossing a filter. Zero while the case is at
    # positive pressure, because every gap then leaks outward.
    unfiltered_intake_cfm: int = Field(ge=0, le=0)
    # Case pressure above the room's, in pascals: the pressure at which the
    # passive vents pass exactly what the fans bring in.
    pressure_pa: float
    # Heat released inside the case, in watts, by its three terms.
    cpu_watts: int
    gpu_watts: int
    rest_watts: int
    heat_watts: int
    # How much warmer the exhaust is than the intake once the step has
    # settled: heat / (airflow x air's heat capacity).
    exhaust_rise_c: float
    # Illustrative wall-clock seconds since the power button.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (the heat soak) gets more.
    cycle_cost: int = 1


class AirCheckRow(CamelModel):
    """One step's exhaust rise on two air densities (DCI-320)."""

    step: int
    phase: str
    label: str
    heat_watts: int
    intake_cfm: int
    constant_rise_c: float
    ideal_rise_c: float


class AirCheckResponse(CamelModel):
    room_c: float
    altitude_m: float
    constant_kg_m3: float
    ideal_kg_m3: float
    rows: list[AirCheckRow]
    note: str


class LayoutRow(CamelModel):
    """The same case with its fans arranged another way, at full speed. A sum
    and a sign: fans in minus fans out decides whether the leaks blow out
    (filtered case) or suck in (dust)."""

    id: str
    name: str
    note: str
    intake_fans: int
    exhaust_fans: int
    fan_in_cfm: int
    fan_out_cfm: int
    # What the passive openings do to close the ledger.
    passive_out_cfm: int
    unfiltered_in_cfm: int
    pressure_pa: float
    positive: bool
    # True for the layout Dell ships and the trace plays.
    built: bool = False


class AirflowResponse(CamelModel):
    trace: list[AirflowState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; carries no numbers.
    viz: Viz | None = None
    # The full-speed arithmetic repeated for other fan layouts.
    layouts: list[LayoutRow] = Field(default_factory=list)
    # The trace page's landing prose, leveled like every other block of text
    # (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


class ClogState(AirflowState):
    """A step of the clogged-filter scenario: an ``AirflowState`` plus the
    share of its bank's flow each dirty filter takes away. A subclass, so the
    default trace's wire format does not change."""

    # Filter region id -> percent of that bank's flow lost (an estimate).
    filter_lost_percent: dict[str, int] = Field(default_factory=dict)


class SymptomRow(CamelModel):
    """One thing an owner could look at, on three steps of the scenario. Every
    figure is copied from the trace, at the same load."""

    id: str
    label: str
    unit: str
    clean: float
    clogged: float    # half the bottom filter's flow lost, same fan speed
    recovered: float  # still half lost, fans sped up
    note: str


class ClogResponse(AirflowResponse):
    """``GET /api/airflow?scenario=clogged-bottom-filter``."""

    trace: list[ClogState]
    symptoms: list[SymptomRow] = Field(default_factory=list)


class Scenario(CamelModel):
    id: str
    name: str
    summary: str


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to the product; spell
    # out Dell, AMD and NVIDIA jargon on first use.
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
