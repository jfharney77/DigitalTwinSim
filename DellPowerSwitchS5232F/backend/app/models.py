"""Data models for the PowerSwitch S5232F-ON digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire, so the React frontend can consume responses
directly.

The subject is a 1U switch with 32 ports of 100 GbE used as a spine. Its
port count is how many leaves the fabric can have, and the number of spines
is how much of a leaf's uplink survives one of them failing. The trace
carries the leaves, the ports used on each spine, a leaf's uplink and ratio,
and the paths a server has, on every step.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "spine",     # one S5232F-ON: 32 QSFP28 cages
    "leaf",  # a VLT pair of leaves (two S5248F-ON in this twin)
    "server",    # the 25 GbE server ports under the leaves
]

RowPhase = Literal[
    "off",      # two spines racked, dark
    "cable",    # eight leaf pairs cabled, two links per leaf per spine
    "routes",   # a routing session on every link
    "serve",    # traffic at 3:1
    "reload",   # spine B reloads; every leaf at 6:1
    "rejoin",   # spine B back
    "grow",     # spines C and D added; one link per leaf per spine
    "fill",     # sixteen more leaves join: 32
    "fail",     # spine C fails; every leaf at 4:1
    "steady",   # repaired
]

# What one spine is doing.
SpineState = Literal[
    "absent",     # not installed yet
    "dark",       # racked, not powered
    "up",         # forwarding
    "reloading",  # powered, not forwarding (an upgrade)
    "failed",     # not forwarding (a fault)
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class RowRegion(CamelModel):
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
    """Dell documents that disagree, shown side by side and not resolved."""

    title: str
    detail: str


class RowAnatomy(CamelModel):
    """The row map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[RowRegion]
    stats: list[Stat]
    open_questions: list[OpenQuestion] = Field(default_factory=list)
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class RowState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: RowPhase
    label: str
    description: str
    active_regions: list[str]
    # The four spine positions, A to D.
    spine_states: list[SpineState]
    spines: int = Field(ge=0, le=4)        # installed
    spines_up: int = Field(ge=0, le=4)     # forwarding
    # 100 GbE links from one leaf to one spine: 2 with two spines, 1 with four.
    links_per_leaf_per_spine: int = Field(ge=1, le=4)
    leaves: int = Field(ge=0, le=32)
    leaf_pairs: int = Field(ge=0, le=16)
    server_ports: int = Field(ge=0)
    # Ports in use on each installed spine, of 32.
    spine_ports_used: int = Field(ge=0, le=32)
    spine_ports_free: int = Field(ge=0, le=32)
    # Leaf-to-spine links that are up, across the fabric.
    links_up: int = Field(ge=0)
    # One leaf: Gb/s from its servers, Gb/s to the spines that are up, ratio.
    leaf_down_gbps: int = Field(ge=0)
    leaf_uplink_gbps: int = Field(ge=0)
    leaf_oversub: float = Field(ge=0)
    leaf_ratio: str
    # Leaf-to-spine links a dual-homed server's traffic can leave on.
    paths_per_server: int = Field(ge=0)
    # Server ports with no way to another rack. It exists to be 0.
    server_ports_cut_off: int = Field(ge=0)
    # The counterfactual: the same leaves under a single spine, when it is
    # the one that reloads or fails.
    one_spine_server_ports_cut_off: int = Field(ge=0)
    # Installed spines x Dell's typical draw (quoted, not re-read).
    spine_watts: int = Field(ge=0)
    # Illustrative seconds since the start.
    elapsed_seconds: int
    cycle_cost: int = 1


class ForwardingFigure(CamelModel):
    """One of Dell's packet-rate figures, as printed, where, and the frame
    size at which it is exactly line rate for 3.2 Tb/s."""

    bpps: float
    printed: str
    source: str
    line_rate_frame_bytes: float


class DesignRow(CamelModel):
    """One row of the table: a number of spines and what follows from it."""

    spines: int
    links_per_leaf_per_spine: int
    leaves: int
    leaf_pairs: int
    server_ports: int
    oversub: float
    uplink_gbps_one_down: int
    oversub_one_down: float
    share_lost_pct: float
    typical_watts: int


class Arithmetic(CamelModel):
    """The constants the trace is computed from, served so the UI can show
    the formula rather than assert it."""

    spine_ports: int
    port_gbps: int
    fibre_ports: int
    fibre_gbps: int
    capacity_gbps: int
    port_sum_gbps: int
    min_frame_bpps: float
    forwarding_figures: list[ForwardingFigure]
    buffer_mb: int
    latency_ns: int
    buffer_share_estimate: float
    incast_senders: int
    incast_share_ms: float
    incast_whole_ms: float
    leaf_server_ports: int
    leaf_server_gbps: int
    leaf_uplinks: int
    leaf_down_gbps: int
    typical_watts: int
    max_watts: int
    power_provenance: str
    designs: list[DesignRow]
    leaf_design_note: str


class RowResponse(CamelModel):
    trace: list[RowState]
    viz: Viz | None = None
    arithmetic: Arithmetic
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
