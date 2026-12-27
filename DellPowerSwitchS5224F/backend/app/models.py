"""Data models for the PowerSwitch S5224F-ON digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire, so the React frontend can consume responses
directly.

The subject is a 1U top-of-rack switch with 24 SFP28 ports at 25 GbE and
only four QSFP28 ports at 100 GbE. 600 Gb/s down against 400 up is 1.5:1 on
one switch; a VLT pair that ties itself together with two of the four takes
each switch to 3:1. The trace carries the uplink, the ratio and what each
server has on every step, and the role of each of the four uplink ports.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "spine",         # the two spine switches the uplinks reach
    "uplink",        # the routed 100 GbE uplinks, switch to spine
    "switch",        # one S5224F-ON: 24 SFP28 + 4 QSFP28 cages
    "power",         # a switch's two power supplies and four fan modules
    "interconnect",  # the VLT pair link (VLTi)
    "backup",        # the heartbeat over out-of-band management
    "server",        # a server with one 25 GbE cable to each switch
]

# Phases, in order. A pair visits all ten; the one-switch scenario has no
# ``vlt`` and no ``rejoin``.
PairPhase = Literal[
    "off",      # racked and cabled, dark
    "power",    # supplies and fans come up
    "nos",      # each switch boots its network OS
    "ports",    # every port up, no pair yet: one switch alone
    "vlt",      # the pair forms and the pair link takes its ports
    "serve",    # every server on both switches
    "stage",    # a new OS image is staged on switch B
    "reload",   # switch B reloads; switch A carries the rack
    "rejoin",   # switch B is back in the pair, its server ports held down
    "steady",   # whole again
]

# What one of the four QSFP28 ports is doing.
UplinkRole = Literal[
    "spine",  # carrying traffic to a spine
    "vlti",   # carrying the pair link, peer present
    "idle",   # configured for the pair link, peer absent: carries nothing
    "off",    # the switch is not forwarding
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
    """The rack map, annotated. ``width``/``height`` set the viewBox."""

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
    # Ports up across both switches: SFP28 (25 GbE) and QSFP28 (100 GbE).
    ports_up_25: int = Field(ge=0, le=48)
    ports_up_100: int = Field(ge=0, le=8)
    # Servers cabled in this build (24, or 22 when the pair link takes two
    # server ports on each switch).
    servers: int = Field(ge=0, le=24)
    # Per forwarding switch: server-facing Gb/s, Gb/s to the spines, ratio.
    down_gbps: int = Field(ge=0)
    uplink_gbps: int = Field(ge=0)
    oversub: float = Field(ge=0)
    # Gb/s to the spines across every forwarding switch: the rack's way out.
    rack_uplink_gbps: int = Field(ge=0)
    # Where the pair link sits ("100g", "25g" or "none") and how many ports
    # per switch it takes (0 before the pair forms).
    vlti_on: str
    vlti_ports: int = Field(ge=0, le=2)
    # True while the pair link has a peer at both ends.
    vlti_live: bool = False
    # The four QSFP28 ports of each switch, left to right.
    uplink_roles_a: list[UplinkRole]
    uplink_roles_b: list[UplinkRole]
    # Servers with a live link to both switches, and to one only.
    servers_dual_homed: int = Field(ge=0)
    servers_single_homed: int = Field(ge=0)
    # Gb/s each server can send through the switches that forward for it.
    server_gbps_available: int = Field(ge=0)
    # Servers with no live link at all. In a pair it exists to be 0.
    servers_down: int = Field(ge=0)
    # The counterfactual: the same rack on one switch, the one that reloads.
    single_switch_servers_down: int = Field(ge=0)
    # Illustrative seconds since power on.
    elapsed_seconds: int
    cycle_cost: int = 1


class ForwardingFigure(CamelModel):
    """One of Dell's forwarding-rate figures, as printed, and where."""

    mpps: int
    printed: str
    source: str


class PowerBand(CamelModel):
    """Dell's typical and maximum draw (quoted, not re-read) and the same
    current and heat recomputed from the maximum."""

    typical_watts: int
    max_watts: int
    headroom_watts: int
    amps_at_110: float
    amps_at_220: float
    btu_per_hour: int
    computed_amps_at_110: float
    computed_amps_at_220: float
    computed_btu_per_hour: float
    provenance: str


class BuildRow(CamelModel):
    """One row of the builds table: a way to build the rack and what it
    leaves each switch."""

    id: str
    name: str
    servers: int
    down_gbps: int
    uplink_gbps: int
    oversub: float
    rack_uplink_gbps: int
    server_gbps_available: int
    note: str
    # False when a port rule the row depends on was not read from Dell.
    confirmed: bool = True


class Arithmetic(CamelModel):
    """The constants the trace is computed from, served so the UI can show
    the formula rather than assert it."""

    build_id: str
    sfp28_ports: int
    sfp28_gbps: int
    qsfp28_ports: int
    qsfp28_gbps: int
    servers: int
    vlti_on: str
    vlti_ports: int
    down_gbps: int
    uplink_gbps_alone: int
    uplink_gbps_paired: int
    oversub_alone: float
    oversub_paired: float
    port_sum_gbps: int
    published_capacity_gbps: int
    line_rate_mpps: float
    forwarding_figures: list[ForwardingFigure]
    buffer_mb: int
    buffer_per_port_mb: float
    buffer_per_port_ms: float
    uplink_burst_fill_us: float
    latency_ns: int
    power: PowerBand
    builds: list[BuildRow]


class ScenarioInfo(CamelModel):
    """One other build ``/api/pair?scenario=<id>`` plays. The numbers are
    read off its own run."""

    id: str
    title: str
    summary: str
    oversub: float
    servers_down_at_reload: int = Field(ge=0)
    confirmed: bool = True


class FabricResponse(CamelModel):
    trace: list[FabricState]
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
