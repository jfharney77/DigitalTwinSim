"""Data models for the Dell Secure Connect Gateway digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, activeFlows,
inboundConnectionsFromDell, ...), so the React frontend can consume
responses directly. Every field name here was checked by hand against
``frontend/src/types.ts``; none contains a digit or an acronym that the
alias generator would mangle.

The subject is software, so both metaphors adapt the way the CloudIQ twin's
do. The "anatomy" is a left-to-right map of a support connection: the
customer's site, the gateway inside it, the customer's firewall, and Dell's
support backend. The "power-on trace" is the life of one hardware fault,
from an alert inside the site to an audited, closed remote session.

What is new in this twin's map is that the connections are data too. Every
:class:`Flow` names the region that opens it (``source``) and the region
that accepts it (``target``). The hero counter,
``inboundConnectionsFromDell``, is computed from that: it counts the flows
in use whose source is on Dell's side of the firewall and whose target is
on the customer's. It exists to be zero.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    # The customer's site
    "admin",        # the customer's administrator: approves or denies
    "policy",       # Policy Manager: separate, optional, customer-run software
    "bmc",          # iDRAC: the controller that notices the fault
    "device",       # the monitored Dell systems
    # Inside the gateway
    "policycache",  # the gateway's local copy of the Policy Manager rules
    "audit",        # the gateway's audit log
    "listener",     # where device alerts arrive, inside the site
    "collector",    # gathers system state from a device
    "comms",        # the outbound client: the only part that dials Dell
    "remote",       # the remote-access proxy: dials out, forwards to a device
    # The boundary
    "firewall",     # the customer's internet firewall
    # Dell's support backend
    "ingest",       # Dell's enterprise servers: where alerts and telemetry land
    "casework",     # alert analysis and case creation
    "broker",       # the MQTT message broker the gateway subscribes to
    "logistics",    # parts dispatch
    "relay",        # a Global Access Server: where both halves of a session meet
    "portal",       # the remote support portal engineers sign in to
    "agent",        # a Dell support engineer
]

# Which side of the customer's firewall a region is on. The renderer outlines
# each zone from this field, and the tests derive "inbound" from it, so the
# boundary the twin is about is data.
Zone = Literal["site", "gateway", "boundary", "dell"]

# The life of one fault, in order. Phases never regress.
SupportPhase = Literal[
    "watch",     # nothing wrong: heartbeat and telemetry go out
    "alert",     # a drive fails; the server's controller tells the gateway
    "forward",   # the gateway sends the alert and a collection out to Dell
    "case",      # Dell's backend opens a support case
    "dispatch",  # a replacement part is dispatched
    "request",   # a Dell engineer asks for a remote session
    "policy",    # the customer's policy decides; a person approves
    "tunnel",    # the gateway dials out to the relay Dell named
    "session",   # the engineer works through the tunnel
    "closed",    # session ended, drive replaced, case closed, all audited
]

CaseStatus = Literal["none", "open", "closed"]
PartStatus = Literal["none", "dispatched", "installed"]
SessionStatus = Literal["none", "requested", "approved", "open", "ended", "denied"]


class Photo(CamelModel):
    """An image; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class MapRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    zone: Zone
    photo: Photo | None = None


class Flow(CamelModel):
    """One connection on the map. ``source`` is the region that opens it."""

    id: str
    source: str
    target: str
    # TCP port where Dell's documents state one; None where the port is
    # device-specific or not something this twin could verify.
    port: int | None = None
    protocol: str
    label: str


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class GatewayMap(CamelModel):
    """The site, the gateway, the firewall and Dell's backend, annotated.
    ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[MapRegion]
    flows: list[Flow]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class SupportState(CamelModel):
    """One moment in the life of the fault; pure data the renderer consumes."""

    step: int
    phase: SupportPhase
    label: str
    description: str
    # Region ids on the map lit at this step.
    active_regions: list[str]
    # Flow ids in use at this step.
    active_flows: list[str]
    # The hero counter: connections in use at this step that were opened
    # from Dell's side towards the customer's. Computed by the engine's
    # connection ledger from the map's flows; zero on every step.
    inbound_connections_from_dell: int = Field(ge=0)
    # Cumulative: distinct inbound ports the customer's internet firewall
    # has had to accept so far. Same ledger; zero on every step.
    inbound_firewall_ports_opened: int = Field(ge=0)
    # The other column of the same ledger: connections crossing the
    # firewall right now that the gateway opened. This is the proof that
    # things do cross.
    outbound_connections_open: int = Field(ge=0)
    # Distinct destination ports the gateway has dialled so far.
    outbound_ports_used: list[int]
    # Remote sessions, counted at each stage. The second hero counter is
    # the difference of two of them.
    sessions_requested: int = Field(ge=0)
    sessions_approved: int = Field(ge=0)
    sessions_opened: int = Field(ge=0)
    sessions_without_policy_approval: int = Field(ge=0)
    session_status: SessionStatus
    case_status: CaseStatus
    part_status: PartStatus
    alerts_forwarded: int = Field(ge=0)
    # Megabytes of system state sent out to Dell so far. Illustrative.
    telemetry_sent_mb: float = Field(ge=0)
    # Entries in the customer-side audit trail so far.
    audit_records: int = Field(ge=0)
    # The honest cost: minutes Dell's engineer waited for the customer's
    # approval. Cumulative. Illustrative.
    approval_wait_minutes: int = Field(ge=0)
    # Minutes since the drive failed (negative before it does is avoided:
    # the trace starts one minute before the fault). Illustrative.
    elapsed_minutes: int = Field(ge=0)
    # UI dwell ticks; the wait for a person gets the most.
    cycle_cost: int = 1


class SupportResponse(CamelModel):
    trace: list[SupportState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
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


class RestartState(SupportState):
    """A step of ``drive-fails-during-gateway-restart`` (restart.py). The
    usual trace carries none of these fields."""

    alerts_sent: int = Field(ge=0)
    alerts_received: int = Field(ge=0)
    alerts_lost: int = Field(ge=0)
    # Minutes the server has been degraded with no report at Dell.
    minutes_degraded_unreported: float = Field(ge=0)
    gateway_restarting: bool


class RestartResponse(CamelModel):
    scenario: str
    transport: str
    outage_seconds: int
    retry_window_seconds: int
    trace: list[RestartState]
    viz: Viz | None = None
    intro_title: str = ""
    intro: str = ""


class ScenarioInfo(CamelModel):
    id: str
    name: str
    summary: str
    # Shown beside the fault step of the usual trace, which stays unchanged.
    fault_step_note: str
    hero_metric: str
    basis: str
    sources: list[SourceLink] = Field(default_factory=list)
