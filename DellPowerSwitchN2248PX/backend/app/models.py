"""Data models for the PowerSwitch N2248PX-ON digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire, so the React frontend can consume responses
directly.

The subject is a 1U campus access switch with 48 multigigabit PoE ports, 24
at 30 W and 24 at 60 W, whose PoE budget depends on how many supplies are
installed and on the voltage of the circuit they are plugged into. The trace
carries the budget, what is reserved against it, and the state of each of
the 48 ports on every step.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "outlet",   # the closet's AC circuit
    "supply",   # one of the two internal power supply bays
    "dcin",     # the connector for an external MPS power shelf
    "cooling",  # the three fan modules
    "poe",      # the PoE system: the budget and who holds a reservation
    "ports",    # a block of 24 PoE ports
    "uplink",   # the 4 SFP28 uplinks and 2 QSFP+ stacking ports
    "pd",       # powered devices on the far end of the cables
]

# Phases, in order. The default trace visits all eight; a closet that stays
# on 120 V has no ``high-line``.
OutletPhase = Literal[
    "off",            # racked, one supply, cord not yet live
    "boot",           # the switch is up: the feed sets a budget
    "plug",           # cameras and access points are plugged in
    "second-supply",  # a second supply goes in the empty bay
    "high-line",      # both cords move to a 200 to 240 V circuit
    "fill",           # every port has a device on it
    "supply-lost",    # one supply is pulled under load
    "restored",       # the supply is back
]

# What one PoE port is doing on a step.
PortState = Literal[
    "empty",    # nothing plugged in
    "off",      # a device is plugged in and the switch is not running
    "powered",  # holding a reservation
    "denied",   # asked, and the budget had no room
    "shed",     # was powered, turned off on this step
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class SwitchRegion(CamelModel):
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


class OpenQuestion(CamelModel):
    """Two documents that disagree, or a rule not read, shown and not resolved."""

    title: str
    detail: str


class SwitchAnatomy(CamelModel):
    """The closet map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[SwitchRegion]
    stats: list[Stat]
    open_questions: list[OpenQuestion] = Field(default_factory=list)
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class OutletState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: OutletPhase
    label: str
    description: str
    active_regions: list[str]
    # The feed: nominal volts of the closet circuit, which of Dell's two
    # lines that is, and how many internal supplies are installed and live.
    line_voltage: int
    line: Literal["low", "high"]
    supplies_installed: int = Field(ge=0, le=2)
    switch_on: bool
    # Watts the supplies deliver together, and the switch's own share.
    supply_output_w: float = Field(ge=0)
    switch_draw_w: int = Field(ge=0)
    # Dell's PoE budget for this feed (0 while the switch is off).
    poe_budget_w: int = Field(ge=0)
    # Watts set aside for powered ports, watts every plugged-in device would
    # reserve, and the estimated watts the powered devices draw.
    poe_reserved_w: float = Field(ge=0)
    poe_demand_w: float = Field(ge=0)
    poe_drawn_w: float = Field(ge=0)
    # Budget not reserved, and demand the budget cannot cover.
    headroom_w: float = Field(ge=0)
    shortfall_w: float = Field(ge=0)
    # Reserved watts above the budget. It exists to be 0.
    reserved_over_budget_w: float = Field(ge=0)
    devices_connected: int = Field(ge=0, le=48)
    ports_powered: int = Field(ge=0, le=48)
    ports_denied: int = Field(ge=0, le=48)
    # Ports that were powered on the step before and are not now, in the
    # order they were turned off, and the watts that came off with them.
    ports_shed: int = Field(ge=0, le=48)
    shed_order: list[int]
    shed_w: float = Field(ge=0)
    cameras_powered: int = Field(ge=0)
    aps_powered: int = Field(ge=0)
    # The 48 ports, port 1 first.
    port_states: list[PortState]
    # Illustrative seconds since the cord went live.
    elapsed_seconds: int
    cycle_cost: int = 1


class BudgetRow(CamelModel):
    """One row of Dell's PoE budget table, as printed, with the sum that
    reproduces it."""

    internal_supplies: int
    line: str
    line_range: str
    shelf: str
    shelf_supplies: int
    dell_w: int
    provenance: str
    read_today: bool
    arithmetic: str
    computed_w: float
    turn_on: str


class BuysRow(CamelModel):
    """What one feed's budget covers when every port reserves its round
    class figure, beside what Dell's guide says it can power."""

    internal_supplies: int
    line: str
    line_range: str
    budget_w: int
    type3_alone: int
    type2_alone: int
    both_halves_fit: bool
    both_short_w: int
    dell_turn_on: str


class DeviceAssumption(CamelModel):
    """One kind of device in the closet. Every watt here is an estimate."""

    id: str
    name: str
    port_type: int
    poe_class: int
    priority: str
    class_reserve_w: int
    ask_w: float
    draw_w: float


class PortInfo(CamelModel):
    number: int
    port_type: int
    max_w: int


class Arithmetic(CamelModel):
    """The constants the trace is computed from, served so the UI can show
    the sum rather than assert it."""

    scenario_id: str
    mode: Literal["class", "lldp"]
    type2_ports: int
    type3_ports: int
    type2_w: int
    type3_w: int
    port_sum_w: int
    own_draw_w: int
    total_poe_budget_w: int
    max_draw_w: int
    max_draw_computed_w: int
    max_btu_per_hour: int
    max_btu_computed: float
    psu_low_w: int
    psu_high_w: int
    stated_factor: float
    reproducing_factor: float
    stated_low_two_w: float
    guard_above_w: int
    guard_at_most_w: int
    budget_table: list[BudgetRow]
    buys: list[BuysRow]
    devices: list[DeviceAssumption]
    ports: list[PortInfo]
    price_cad: float
    price_date: str
    price_note: str


class ScenarioInfo(CamelModel):
    """One other run ``/api/outlet?scenario=<id>`` plays. The numbers are
    read off its own run."""

    id: str
    title: str
    summary: str
    ports_powered_on_one_low_supply: int = Field(ge=0)
    ports_shed_at_supply_loss: int = Field(ge=0)


class OutletResponse(CamelModel):
    trace: list[OutletState]
    viz: Viz | None = None
    arithmetic: Arithmetic
    scenario: str | None = None
    intro_title: str = ""
    intro: str = ""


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
