"""Data models for the Dell Pro Precision 7 R1 digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, projectDataAtDeskGb,
pixelsDownMbps, ...), so the React frontend can consume responses directly.

Alias gotcha (see CLAUDE.md): the two hero counters,
``project_data_at_desk_gb`` and ``workstation_watts_at_desk``, camelize
cleanly, but both are pinned with explicit aliases anyway so a change to the
alias generator cannot silently rename them. The other unit-suffixed fields
(``project_data_in_rack_gb``, ``desk_frame_mb``, ``pixels_down_mbps``,
``input_up_kbps``, ``round_trip_ms``) were checked by hand against the
TypeScript types.

The subject is a *session*, not a power-on: one person at a desk using a
1U rack workstation that sits in a rack somewhere else. The hero counters
exist to be zero on every step while the workstation demonstrably does work,
which is counted on the far side of the network link.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.flow import FlowPath
from twinkit.viz import Viz

RegionKind = Literal[
    # At the desk
    "display",     # the monitor: where the pixels land
    "input",       # keyboard, mouse, tablet: where the input starts
    "client",      # the small receiving device that decodes the pixel stream
    "ghost",       # the space under the desk where a tower would stand
    # Between
    "link",        # the network: the only thing joining the two sides
    # In the rack, beside the session path
    "management",  # Intel vPro: the administrator's out-of-band path
    "power",       # the 800 W supplies
    "cooling",     # the fans, which is to say the noise
    # In the rack, in the session path
    "nic",         # the Ethernet ports the session leaves through
    "sender",      # the remote-display host software: captures and encodes
    "gpu",         # the workstation graphics card
    "cpu",         # the desktop-class processor
    "memory",      # DDR5
    "storage",     # the two front bays: where the project is kept
]

# Where a region is. ``desk`` and ``network`` are what they say; the 1U
# chassis is split into ``service`` (what keeps it running: management,
# power, cooling) and ``compute`` (what a session passes through). The
# renderer outlines each zone from this field, so the boundary the twin is
# about is data.
Zone = Literal["desk", "network", "service", "compute"]

# A session's life, in order. Phases never regress.
SessionPhase = Literal[
    "racked",    # powered off in the rack; the desk has a screen and no computer
    "wake",      # an administrator powers it on out-of-band; nobody walks to it
    "boot",      # POST, the operating system, the remote-display host
    "connect",   # the one user signs in; the first frame arrives
    "load",      # the project is read from the bays into memory, in the rack
    "interact",  # input up, pixels down, on every movement
    "render",    # the long GPU job: 300 W and full fans, somewhere else
    "drop",      # the desk's link drops: the picture stops, the job does not
    "resume",    # the link returns: the same session, further along
    "finish",    # the job completes and its output is written, in the rack
    "signout",   # afterwards: the desk holds nothing, the rack holds the work
]

# The remote session as the workstation sees it.
SessionStatus = Literal["none", "active", "disconnected"]


class Photo(CamelModel):
    """An image; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class StackRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    # Which side of the link the region sits on.
    zone: Zone
    photo: Photo | None = None


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class StackAnatomy(CamelModel):
    """The desk, the link and the rack workstation, annotated.
    ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[StackRegion]
    # Where coolant, power or data travels on the map, and which trace
    # field says how much (twinkit.flow). Optional: empty draws the map
    # exactly as before.
    flow_paths: list[FlowPath] = Field(default_factory=list)
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class SessionState(CamelModel):
    """One moment of the session's life; pure data the renderer consumes."""

    step: int
    phase: SessionPhase
    label: str
    description: str
    # Region ids on the map lit at this step.
    active_regions: list[str]
    host_powered: bool
    link_up: bool
    session_status: SessionStatus
    # One workstation, one user: 0 or 1, never 2.
    users_on_host: int = Field(ge=0, le=1)
    # Hero counter: gigabytes of project data at the desk. Computed by the
    # engine's data ledger, and zero on every step.
    project_data_at_desk_gb: float = camel("projectDataAtDeskGb", ge=0)
    # The same ledger's other column: project data read into memory or
    # written to storage in the rack since the session began. The proof that
    # work happened.
    project_data_in_rack_gb: float = Field(ge=0)
    # Hero counter: watts of workstation load drawn at the desk. Computed by
    # the engine's power ledger from where each component is drawn on the
    # map, and zero on every step.
    workstation_watts_at_desk: float = camel("workstationWattsAtDesk", ge=0)
    # The other column: watts drawn in the rack. Illustrative.
    rack_watts: float = Field(ge=0)
    gpu_load_percent: int = Field(ge=0, le=100)
    # The rack fans' speed, standing in for noise; Dell publishes no
    # acoustic figure. Illustrative.
    fan_percent: int = Field(ge=0, le=100)
    # The long job's progress. It is allowed to rise while the link is down.
    job_progress_percent: int = Field(ge=0, le=100)
    # The picture on screen, held in the desk client's volatile memory.
    desk_frame_mb: float = Field(ge=0)
    # The display protocol's two directions. Illustrative.
    pixels_down_mbps: float = Field(ge=0)
    input_up_kbps: float = Field(ge=0)
    # Round trip from a movement to the changed pixel; 0 with no live session.
    round_trip_ms: float = Field(ge=0)
    # The honest cost: seconds the user could not see or steer the
    # workstation because the link was down. Cumulative. Illustrative.
    interactive_paused_seconds: int = Field(ge=0)
    # UI dwell ticks; the long job gets the most.
    cycle_cost: int = 1


class SessionResponse(CamelModel):
    trace: list[SessionState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    # The rating of one power supply, for the UI's headroom read-out (Dell).
    psu_watts: float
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


# --- How many seats a link carries (DCI-225; app/seats.py) ------------------

class SeatMixRow(CamelModel):
    """One activity of a working day: the trace's rate, an estimated share."""

    activity: str
    phase: str
    rate_mbps: int
    share_percent: int


class SeatLink(CamelModel):
    link_mbps: int
    name: str
    usable_mbps: int
    # Every seat at its peak at once, and every seat at its average.
    peak_sized: int
    average_sized: int
    average_sized_overflow: float


class SeatChoice(CamelModel):
    link_mbps: int
    link_name: str
    usable_mbps: int
    risk: float
    seats: int
    overflow_probability: float
    # Probability per bin of the combined rate, 0 to usable; the last entry
    # is "above the link".
    histogram: list[float]
    uplink_mbps: float


class SeatSensitivity(CamelModel):
    link_mbps: int
    name: str
    risk: float
    seats_low: int
    seats_high: int


class SeatsResponse(CamelModel):
    title: str
    intro: str
    mix: list[SeatMixRow]
    mean_mbps: float
    sd_mbps: float
    peak_mbps: int
    links: list[SeatLink]
    risks: list[float]
    choices: list[SeatChoice]
    # Only when the request named a link or a risk.
    chosen: SeatChoice | None = None
    sweep: list[SeatSensitivity]
    sweep_note: str
    notes: list[str]


# --- How many machines one rack carries (TI-021; app/rackfit.py) -------------

class RackBudget(CamelModel):
    budget_kw: float
    name: str


class RackFit(CamelModel):
    """One rack, one set of choices. Watts are illustrative, budgets estimates."""

    rack_u: int
    budget_kw: float
    share_rendering: float
    redundancy: str
    watts_override: float | None = None
    watts_per_machine: float
    usable_kw: float
    fit_by_space: int
    fit_by_power: int
    machines: int
    binding: str
    empty_units: int
    heat_kw: float
    btu_per_hour: float
    all_rendering_kw: float
    over_budget_if_all_render: bool
    overnight_kw: float
    machines_at_the_wall: int


class RackFitResponse(CamelModel):
    title: str
    intro: str
    default: RackFit
    choices: list[RackFit]
    # Only when the request named a choice of its own.
    chosen: RackFit | None = None
    budgets: list[RackBudget]
    shares: list[float]
    watt_choices: list[float | None]
    model_watts: float
    idle_watts: float
    caption_power: str
    caption_space: str
    caption_both: str
    peak_warning: str
    overnight: str
    notes: list[str]
