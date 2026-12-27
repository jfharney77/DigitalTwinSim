"""Data models for the PowerSwitch Z9432F-ON digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire, so the React frontend can consume responses
directly.

The subject is a 1U spine switch with 32 QSFP56-DD cages at 400 GbE. Each
plugged optic is a load in watts, and the direction the fans push air
decides how many watts a cage may hold. The trace carries every cage's
optic, its ceiling and the verdict on every step, with the optics ledger,
the fans and the supplies.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "air",     # the air on one side of the chassis: intake or exhaust
    "supply",  # one of the two hot-swap power supplies
    "fan",     # one of the seven hot-swap fan modules
    "cpu",     # the control-plane processor and its memory
    "asic",    # the switch chip
    "optics",  # the 32 QSFP56-DD cages and the optics in them
    "ports",   # the two 10 GbE SFP+ ports
]

SwitchPhase = Literal[
    "off",       # racked, optics in their cages, no power
    "standby",   # AC on both supplies, fans turning
    "boot",      # the network OS loads
    "optics",    # every plugged optic is checked against the airflow's rule
    "links",     # accepted optics bring their links up
    "traffic",   # frames flow; the forwarding arithmetic
    "fanfault",  # one fan fails (two in one scenario)
    "psufault",  # one supply is pulled
    "steady",    # whole again
]

Airflow = Literal["io-to-psu", "psu-to-io"]
LineVoltage = Literal["200-240", "100-127"]
Verdict = Literal["fits", "fits-high-power", "to-confirm", "rejected", "empty"]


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
    """Something Dell's pages leave unsaid or this project could not read,
    shown and not resolved."""

    title: str
    detail: str


class SwitchAnatomy(CamelModel):
    """The chassis map, annotated. ``width``/``height`` set the viewBox."""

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


class PortOptic(CamelModel):
    """One QSFP56-DD cage on one step."""

    port: int = Field(ge=1, le=32)
    # The plugged optic's class in watts (illustrative; no Dell part named).
    watts: int = Field(ge=0)
    # The most this cage may hold in this build (Dell, quoted): 15, or 20 in
    # one of the four high-power ports on normal airflow.
    ceiling_watts: int
    verdict: Verdict
    # Why it was refused; empty unless ``verdict`` is "rejected".
    reason: str = ""
    # True once the switch has checked the optic. Before that the verdict is
    # what the check will say, and the page draws the cage unjudged.
    checked: bool = False
    # True while the switch is powering the optic.
    powered: bool = False
    # True while the port's link is up.
    link_up: bool = False


class SwitchState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: SwitchPhase
    label: str
    description: str
    active_regions: list[str]
    # Which way the fans push: set at install, never changed in a trace.
    airflow: Airflow
    line_voltage: LineVoltage
    # True while the switch has power; False when dark.
    switch_on: bool = False
    # True while the network OS is running.
    nos_up: bool = False
    supplies_ok: int = Field(ge=0, le=2)
    # Dell (quoted): 1+1 on 200-240 V with both supplies in; never on 100-127 V.
    supplies_redundant: bool = False
    fans_ok: int = Field(ge=0, le=7)
    # Dell (quoted): 6+1, so six of seven is inside the rating.
    cooling_within_rating: bool = True
    port_optics: list[PortOptic]
    # Optics in cages, whatever the verdict.
    optics_plugged: int = Field(ge=0, le=32)
    # Class watts of every optic the switch is powering now.
    optics_watts: int = Field(ge=0)
    # Class watts of every plugged optic, accepted or not.
    optics_asked_watts: int = Field(ge=0)
    # Every port at the most this airflow allows: 500 or 480.
    optics_ceiling_watts: int = Field(ge=0)
    high_power_ports_used: int = Field(ge=0, le=4)
    high_power_ports_allowed: int = Field(ge=0, le=4)
    # Ports whose optic the build refuses; empty before the check.
    rejected_optics: list[int]
    # The hero counter: optics refused. It exists to be 0.
    optics_over_budget: int = Field(ge=0)
    # The counterfactual: the same port map checked on reverse airflow.
    reverse_airflow_over_budget: int = Field(ge=0)
    # Optics at or under 15 W on reverse airflow: threshold not published.
    optics_to_confirm: int = Field(ge=0)
    links_up: int = Field(ge=0, le=32)
    link_gbps: int = Field(ge=0)
    # Illustrative seconds since AC was applied.
    elapsed_seconds: int
    cycle_cost: int = 1


class CeilingCase(CamelModel):
    """One row of the ceiling table: a way to fill the faceplate, in watts."""

    id: str
    name: str
    sum: str
    optics_watts: int
    share_of_max_percent: float
    chassis_estimate_watts: int
    note: str


class BuildRow(CamelModel):
    """One build of the switch and what its port check says."""

    id: str
    name: str
    airflow: Airflow
    line_voltage: LineVoltage
    optics_asked_watts: int
    optics_watts: int
    optics_over_budget: int
    optics_to_confirm: int
    links_up: int
    survives_supply_loss: bool
    note: str


class Forwarding(CamelModel):
    """Dell's 5.2 Bpps beside what 32 x 400 GbE can carry. Every figure but
    ``published_bpps`` is the twin's arithmetic."""

    published_bpps: float
    # 5.2 Bpps / 32, read as one direction and as both.
    pps_per_port_mpps: float
    pps_per_port_both_ways_mpps: float
    # Smallest frame at which line rate fits in that share (estimate).
    line_rate_floor_bytes: float
    line_rate_floor_both_ways_bytes: float
    # A 400 GbE port at 64-byte frames, and all 32.
    min_frame_port_mpps: float
    min_frame_box_bpps: float
    assumption: str


class PowerBand(CamelModel):
    """Dell's typical and maximum draw (quoted, not re-read) and what the
    twin computes from the maximum."""

    typical_watts: int
    max_watts: int
    headroom_watts: int
    computed_btu_per_hour: float
    computed_amps_at_200: float
    computed_amps_at_100: float
    supplies: int
    fans: int
    fans_needed: int
    provenance: str


class Arithmetic(CamelModel):
    """The constants the trace is computed from, served so the UI can show
    the formula rather than assert it."""

    build_id: str
    airflow: Airflow
    line_voltage: LineVoltage
    qsfp_dd_ports: int
    qsfp_dd_gbps: int
    sfp_plus_ports: int
    port_sum_gbps: int
    published_capacity_gbps: int
    switch_chip: str
    all_port_watts: int
    high_power_watts: int
    high_power_ports: int
    optics_asked_watts: int
    optics_watts: int
    optics_ceiling_watts: int
    optics_share_of_max_percent: float
    chassis_assumption: str
    reverse_threshold: str
    which_four_ports: str
    ceilings: list[CeilingCase]
    builds: list[BuildRow]
    forwarding: Forwarding
    buffer_mb: int
    buffer_per_port_mb: float
    buffer_per_port_us: float
    power: PowerBand


class ScenarioInfo(CamelModel):
    """One other build ``/api/optics?scenario=<id>`` plays. The numbers are
    read off its own run."""

    id: str
    title: str
    summary: str
    optics_over_budget: int = Field(ge=0)
    optics_watts: int = Field(ge=0)
    links_up_after_supply_loss: int = Field(ge=0)


class SwitchResponse(CamelModel):
    trace: list[SwitchState]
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
