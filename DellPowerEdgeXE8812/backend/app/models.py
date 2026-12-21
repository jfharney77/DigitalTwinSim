"""Data models for the PowerEdge XE8812 digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, itWatts, liquidWatts, airWatts,
flowLpm, gpusInDomain, ...), so the React frontend can consume responses
directly. None of the fields here camelize ambiguously (no embedded
numbers or acronyms), so no explicit aliases are needed. If you add one
that does, pin it with ``Field(alias=...)`` and check frontend/src/types.ts
by hand (see CLAUDE.md).

The subject is Dell's fanless HPC/AI rack platform built on NVIDIA Vera
Rubin NVL4 (announced June 22, 2026; Dell says globally available early
2027). Its one idea is an absence: there are no fans. Every watt the
electronics dissipate leaves in liquid, so the trace carries ``air_watts``,
which exists to be zero, and the heat identity ``liquid_watts ==
it_watts`` holds exactly on every step. That is the IR7000 twin's balance
with the air term deleted. The secondary lesson is the deliberately small
NVLink domain: four GPUs per board (NVL4), with scale-out left to the
fabric by design, the opposite bet from the XE9712's NVL72.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.flow import FlowPath
from twinkit.viz import Viz

RegionKind = Literal[
    "gpu",        # Rubin GPUs, four per NVL4 board
    "cpu",        # the two Vera CPUs on each NVL4 board, drawn as one block
    "nvlink",     # the board's NVLink: the whole scale-up domain, four GPUs wide
    "network",    # the board's ConnectX-9 SuperNICs, the way off the board
    "coldplate",  # the cold-plate branch under each board: where every watt goes
    "sensor",     # per-branch leak and flow sensing
    "manifold",   # rack supply and return manifolds
    "cdu",        # coolant distribution: pumps and the liquid-to-liquid exchanger
    "facility",   # facility water, where the heat finally leaves the rack
    "power",      # the rack's power shelves and busbar
    "management", # rack management and the trays' iDRAC controllers
]

# Heat-producing kinds: the electronics whose dissipation the heat ledger
# counts. Every region of these kinds must sit on a cold-plate branch
# (tests/test_anatomy.py), because there is nowhere else for the heat to go.
HEAT_KINDS: frozenset[str] = frozenset({"gpu", "cpu", "network"})

# Bring-up phases, in order. Liquid comes first and the check of every branch
# comes before the first watt: in a rack with no fans, no flow means no
# cooling at all, not reduced cooling.
PowerOnPhase = Literal[
    "off",      # racked and plumbed, dry and dark
    "fill",     # the loop fills, degasses, and pumps start
    "verify",   # every branch checked for leaks and flow: the long stage
    "power",    # busbar energizes, management wakes on standby
    "boot",     # the Vera CPUs boot on every board
    "gpuinit",  # the Rubin GPUs wake and train their HBM4
    "fuse",     # each board's NVLink fuses its four GPUs: 36 NVL4 domains
    "fabric",   # SuperNICs train onto the scale-out fabric
    "load",     # a job ramps the rack to full load
    "steady",   # steady state: the heat balance still holds, and still no air
    # The board-leak scenario only (app/scenarios.py).
    "leak",      # a leak sensor trips on one drawn board
    "boardoff",  # that board's power is cut: four GPUs gone, 35 domains left
    "service",   # its tray is unseated (the twin's reading)
    "reverify",  # its branch is leak and flow checked before power
    "rejoin",    # the board is back: 36 domains again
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
    """The rack elevation, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[RackRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None
    # Where coolant, power or data travels on the map, and the trace field
    # that says how much (twinkit.flow). Optional and additive.
    flow_paths: list[FlowPath] = Field(default_factory=list)


class PowerOnState(CamelModel):
    """One step of the rack bring-up; pure data the renderer consumes."""

    step: int
    phase: PowerOnPhase
    label: str
    description: str
    # Region ids in the rack anatomy lit up at this step.
    active_regions: list[str]
    # Electrical load of the compute trays, in watts (illustrative; Dell
    # states the rack supports more than 300 kW).
    it_watts: int = Field(ge=0)
    # Heat carried away by the coolant. Equal to it_watts, exactly, always.
    liquid_watts: int = Field(ge=0)
    # Heat carried away by air. Exists to be zero: there is no fan to move it.
    air_watts: int = Field(ge=0)
    # Fans in the rack's compute trays. A constant, and the constant is zero.
    fans_installed: int = Field(ge=0)
    # Coolant flow through the rack's branches, litres per minute.
    flow_lpm: int = Field(ge=0)
    # Return-minus-supply coolant temperature, °C, from Q = m_dot * cp * dT
    # (illustrative PG25-class coolant). The heat shows up here, not in air.
    coolant_rise_c: float = Field(ge=0)
    # The three fields below are the rack boundary (``room.py``), not the
    # trays': what the whole rack takes from the facility, and the range of
    # heat that reaches the room from the power shelves, the busbar and the
    # warm outer surfaces. Estimates throughout; ``air_watts`` above is the
    # trays' and stays zero. Left off the wire when unset.
    room_watts_low: int | None = Field(default=None, ge=0, exclude_if=lambda v: v is None)
    room_watts_high: int | None = Field(default=None, ge=0, exclude_if=lambda v: v is None)
    facility_watts: int | None = Field(default=None, ge=0, exclude_if=lambda v: v is None)
    # GPUs in one board's NVLink domain: 0, or 4 once fused. Never more.
    gpus_in_domain: int = Field(ge=0, le=4)
    # NVL4 domains fused across the rack: 0 or 36 (144 GPUs / 4).
    domains_fused: int = Field(ge=0, le=36)
    # True once the SuperNICs have trained onto the scale-out fabric.
    fabric_up: bool = False
    # Illustrative wall-clock seconds since the loop began to fill.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (per-branch verification) gets the most.
    cycle_cost: int = 1
    # The two fields below belong to the failure scenario. They are left off
    # the wire when unset, so the default trace serialises exactly as before.
    # GPUs powered and in service across the rack.
    gpus_available: int | None = Field(
        default=None, ge=0, le=144, exclude_if=lambda v: v is None
    )
    # Regions out of service at this step, drawn as failed.
    failed_regions: list[str] = Field(default_factory=list, exclude_if=lambda v: not v)


class ScenarioInfo(CamelModel):
    """A trace ``GET /api/poweron?scenario=<id>`` can serve."""

    id: str
    name: str
    summary: str


class Comparison(CamelModel):
    """The same kind of fault on another twin, stated with a link to it."""

    text: str
    link_label: str
    directory: str
    port: int
    hash: str


class PowerOnResponse(CamelModel):
    trace: list[PowerOnState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; carries no numbers.
    viz: Viz | None = None
    # The Power-on page's landing prose, leveled like every other block of
    # text in the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""
    # Failure scenarios only; left off the default answer.
    comparison: Comparison | None = Field(default=None, exclude_if=lambda v: v is None)
    sources: list[SourceLink] = Field(default_factory=list, exclude_if=lambda v: not v)


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to liquid-cooled HPC;
    # spell out Dell and NVIDIA jargon (NVL4, CDU, SuperNIC, ...) on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Rack regions this category slots into (ids from anatomy.py).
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
