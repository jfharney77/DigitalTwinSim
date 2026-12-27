"""Data models for the PowerSwitch S5212F-ON digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire, so the React frontend can consume responses
directly. Field names camelize unambiguously: where a port speed is part of
a name it sits at the end (``ports_up_25`` -> ``portsUp25``).

The subject is a half-width switch, and the story is the arithmetic on its
faceplate. Twelve SFP28 ports at 25 GbE face the servers and three QSFP28
ports at 100 GbE face up: 300 Gb/s each way, so one switch on its own is
non-blocking. Two of them share one rack unit in a tandem tray and run as a
VLT pair, and the link that ties the pair together comes out of the uplinks.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "spine",         # the two upstream switches the uplinks reach
    "uplink",        # the routed 100 GbE uplinks, switch to upstream
    "switch",        # one half-width S5212F-ON: 12 SFP28 + 3 QSFP28 cages
    "power",         # a switch's fixed power supplies and fans
    "interconnect",  # the VLT pair link, on QSFP28 ports
    "backup",        # the heartbeat over out-of-band management
    "tray",          # the tandem tray that holds both switches in 1U
    "server",        # a server with one 25 GbE cable to each switch
]

# Phases, in order. The first half builds one switch, then the pair; the
# second half loses a fan on one switch and replaces the whole switch.
PairPhase = Literal[
    "off",             # racked in the tandem tray and cabled, dark
    "power",           # fixed supplies and fans come up
    "nos",             # each switch boots its network OS
    "ports",           # every port up, no pair yet: one switch is 1:1
    "vlt",             # one QSFP28 per switch becomes the pair link: 1.5:1
    "serve",           # every server dual-homed, 50 Gb/s each
    "burst",           # an incast into one port, absorbed by the buffer
    "fail",            # a fan fails on switch B; the fans are fixed
    "serve-degraded",  # switch B is out; every server on switch A alone
    "replace",         # a new switch B is racked and rejoins the pair
    "steady",          # whole again, and no server ever went down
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


class OpenQuestion(CamelModel):
    """Two Dell documents that disagree, shown side by side and not resolved."""

    title: str
    detail: str


class FabricAnatomy(CamelModel):
    """The tray-and-rack map, annotated. ``width``/``height`` set the viewBox."""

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
    open_questions: list[OpenQuestion] = Field(default_factory=list)
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class FabricState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: PairPhase
    label: str
    description: str
    active_regions: list[str]
    # Switches that are powered and running a network OS.
    switches_up: list[str]
    # Switches whose server-facing ports are forwarding.
    switches_forwarding: list[str]
    # True while the two switches run as one VLT domain.
    pair_formed: bool = False
    # Ports up across the tray: SFP28 (25 GbE, 0..24) and QSFP28 (100 GbE,
    # 0..6, the pair-link ports included).
    ports_up_25: int = Field(ge=0, le=24)
    ports_up_100: int = Field(ge=0, le=6)
    # Per forwarding switch: server-facing Gb/s, uplink Gb/s, and their ratio.
    down_gbps: int = Field(ge=0)
    up_gbps: int = Field(ge=0)
    oversubscription: float = Field(ge=0)
    # QSFP28 ports per switch given to the VLT pair link (0 before the pair).
    vlt_link_ports: int = Field(ge=0, le=3)
    # Servers with a live link to both switches, and to one only.
    servers_dual_homed: int = Field(ge=0)
    servers_single_homed: int = Field(ge=0)
    # Gb/s each server can send through the switches that forward for it.
    server_gbps_each: int = Field(ge=0)
    # The hero counter: servers with no live link at all. It exists to be 0.
    servers_down: int = Field(ge=0)
    # The counterfactual: the same room on one S5212F-ON, and it is the one
    # that loses the fan.
    single_switch_servers_down: int = Field(ge=0)
    # Switch A's draw, illustrative per load, inside Dell's 304 W maximum.
    switch_watts: int = Field(ge=0, le=304)
    # Packet buffer in use on switch A, and the time a full-rate incast into
    # one port would take to fill all of it (an upper bound).
    buffer_used_mb: float = Field(ge=0)
    burst_absorb_ms: float = Field(ge=0)
    # Illustrative seconds since power on.
    elapsed_seconds: int
    cycle_cost: int = 1


class Arithmetic(CamelModel):
    """The constants the trace is computed from, served so the UI can show
    the formula rather than assert it."""

    sfp28_ports: int
    sfp28_gbps: int
    qsfp28_ports: int
    qsfp28_gbps: int
    servers: int
    vlt_link_ports: int
    down_gbps: int
    up_gbps_alone: int
    up_gbps_paired: int
    oversubscription_alone: float
    oversubscription_paired: float
    port_capacity_gbps: int
    published_capacity_gbps: int
    buffer_mb: int
    incast_senders: int
    burst_absorb_ms: float


class FabricResponse(CamelModel):
    trace: list[FabricState]
    viz: Viz | None = None
    arithmetic: Arithmetic
    intro_title: str = ""
    intro: str = ""


class BufferPlan(CamelModel):
    """One burst into one port. ``fill_time_ms`` is None when the buffer
    never fills; every other time is an upper bound."""

    receiver: str
    servers: int
    uplinks: int
    burst_ms: float
    ingress_gbps: int
    egress_gbps: int
    fill_time_ms: float | None
    wanted_mb: float
    parked_mb: float
    dropped_mb: float
    #: "never", "fits" or "drops": which of the response's verdicts applies.
    outcome: str


class BufferExample(CamelModel):
    label: str
    plan: BufferPlan


class BufferVerdicts(CamelModel):
    never: str
    fits: str
    drops: str


class BufferResponse(CamelModel):
    burst_ms: float
    buffer_mb: int
    plans: list[BufferPlan]
    examples: list[BufferExample]
    verdicts: BufferVerdicts
    notes: list[str]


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
