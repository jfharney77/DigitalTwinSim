"""Data models for the PowerSwitch S3248T-ON digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire, so the React frontend can consume responses
directly.

The subject is a 1U switch with 48 copper ports at 1 GbE whose job is the
out-of-band management network: every server's iDRAC, every data-fabric
switch's management port, every rack PDU. The trace carries how many of
those are linked and reachable on every step, how many copper ports are
left, and the load on each power supply.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "core",     # the site's management core the two uplinks reach
    "uplink",   # the two 100 GbE uplinks
    "switch",   # the S3248T-ON: 48 RJ45, 4 SFP+, 2 QSFP28
    "power",    # one 550 W supply bay
    "rack",     # a rack of management endpoints
    "fabric",   # the data fabric: a separate network this one does not use
]

OobPhase = Literal[
    "off",          # racked and cabled, dark
    "power",        # AC on one cord, the network OS boots
    "redundant",    # the second supply joins
    "endpoints",    # the copper ports link, rack by rack
    "uplinks",      # both 100 GbE uplinks reach the management core
    "fabric-down",  # the data fabric stops forwarding in one rack
    "supply-pull",  # one supply is pulled; the other carries the switch
    "port-fail",    # a copper port fails and one endpoint goes dark
    "steady",       # the endpoint is on a spare port; whole again
]

# What one copper port is doing.
PortState = Literal[
    "off",     # the switch is not powered
    "free",    # nothing cabled
    "linked",  # an endpoint is linked
    "failed",  # the port has failed
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class OobRegion(CamelModel):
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
    """Two Dell statements that disagree, shown side by side and not resolved."""

    title: str
    detail: str


class OobAnatomy(CamelModel):
    """The row map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[OobRegion]
    stats: list[Stat]
    open_questions: list[OpenQuestion] = Field(default_factory=list)
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class OobState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: OobPhase
    label: str
    description: str
    active_regions: list[str]
    # Supplies delivering power (0 to 2) and whether the switch forwards.
    supplies_on: int = Field(ge=0, le=2)
    switch_up: bool = False
    # Each supply's load as a percentage of 550 W if the switch drew Dell's
    # 212 W maximum: a worst case, not a measurement.
    supply_load_pct: float = Field(ge=0, le=100)
    # Racks this switch manages in this build, and how many are linked.
    racks: int = Field(ge=0, le=3)
    endpoints_per_rack: int = Field(ge=0)
    endpoints_total: int = Field(ge=0, le=48)
    # Endpoints with a live copper link, per rack and in all.
    rack_endpoints_linked: list[int]
    endpoints_linked: int = Field(ge=0, le=48)
    # Endpoints the site's management core can reach through this switch.
    endpoints_reachable: int = Field(ge=0, le=48)
    idracs_total: int = Field(ge=0)
    idracs_reachable: int = Field(ge=0)
    # iDRACs that were reachable and are not now. It exists to be 0.
    idracs_cut_off: int = Field(ge=0)
    # The counterfactual: the same servers managed in-band, over the data
    # fabric that has stopped.
    in_band_idracs_cut_off: int = Field(ge=0)
    # The 48 copper ports: in use, failed, and free. used + failed + free = 48.
    ports_used: int = Field(ge=0, le=48)
    ports_failed: int = Field(ge=0, le=48)
    ports_free: int = Field(ge=0, le=48)
    port_states: list[PortState]
    # The endpoint without a link (a region-row id such as "rack-3:pdu:0"),
    # if any.
    endpoint_down: str | None = None
    uplinks_up: int = Field(ge=0, le=2)
    # Gb/s of copper with a link, and of uplink.
    linked_gbps: int = Field(ge=0)
    uplink_gbps: int = Field(ge=0)
    # True while the data fabric is not forwarding in the affected rack.
    fabric_down: bool = False
    # Illustrative seconds since power on.
    elapsed_seconds: int
    cycle_cost: int = 1


class ForwardingFigure(CamelModel):
    """One of Dell's forwarding-rate figures, as printed, and where."""

    mpps: int
    printed: str
    source: str


class RackRow(CamelModel):
    """One kind of management endpoint in a rack (illustrative)."""

    id: str
    label: str
    count: int


class BuildRow(CamelModel):
    """One way to cable the row and what it leaves on the switch."""

    id: str
    name: str
    endpoints_per_rack: int
    racks: int
    ports_used: int
    ports_free: int
    note: str


class Arithmetic(CamelModel):
    """The constants the trace is computed from, served so the UI can show
    the formula rather than assert it."""

    build_id: str
    copper_ports: int
    copper_gbps: int
    fibre_ports: int
    fibre_gbps: int
    uplink_ports: int
    uplink_gbps: int
    port_sum_gbps: int
    fabric_gbps: int
    comparison_capacity_gbps: int
    min_frame_mpps: float
    forwarding_figures: list[ForwardingFigure]
    # Frame size at which the comparison page's 400 Mpps is exactly line
    # rate for the port sum.
    comparison_line_rate_frame_bytes: float
    downlink_gbps: int
    uplink_total_gbps: int
    down_over_up: float
    buffer_mb: int
    latency_us: float
    max_watts: int
    psu_watts: int
    load_pct_one_supply: float
    load_pct_two_supplies: float
    btu_published: float
    btu_from_watts: float
    watts_from_btu: float
    rack_rows: list[RackRow]
    second_bmc: bool
    endpoints_per_rack: int
    racks: int
    ports_used: int
    ports_free: int
    builds: list[BuildRow]
    illustrative_note: str


class ScenarioInfo(CamelModel):
    """One other build ``/api/oob?scenario=<id>`` plays. The numbers are
    read off its own run."""

    id: str
    title: str
    summary: str
    endpoints_per_rack: int
    racks: int
    ports_free: int


class OobResponse(CamelModel):
    trace: list[OobState]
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
