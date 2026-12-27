"""Data models for the Connectrix ED-DCX7 director digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, devicesLoggedIn, framesOutsideZone,
regionIds, ...), so the React frontend can consume responses directly. Field
names were chosen to camelize unambiguously (see CLAUDE.md's alias gotcha):
nothing here ends in a digit or an acronym.

The subject is a Fibre Channel director, the Dell-branded Brocade X7, but the
story is a conversation being allowed. A host does not find its storage by
being plugged in. It logs in to the fabric, registers with the name server,
is told which targets its zones let it see, logs in to one of them, and only
then sends I/O, one buffer credit per frame. ``frames_outside_zone`` is the
hero counter and exists to be zero: the trace offers a frame to a target the
sender was never zoned with and counts where it went.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.flow import FlowPath
from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "host",       # initiators: servers with Fibre Channel host bus adapters
    "storage",    # targets: array front-end ports
    "portblade",  # FC64-48 port blades: where devices attach and zoning is enforced
    "core",       # CR64-8 core routing blades: blade-to-blade switching
    "control",    # control processor blades (active/standby): Fabric OS
    "service",    # fabric services at well-known addresses: login, name server, zoning
    "manager",    # SANnav Management Portal: where the zones are written
    "chassis",    # power supplies and fan trays
]

# Phases, in order. The first half is permission (the director boots, links
# come up, devices log in, register, are zoned, and log in to each other);
# the second half is traffic, tested twice: by a frame aimed outside its zone
# and by a device that stops returning credits.
FabricPhase = Literal[
    "off",         # racked and cabled, dark
    "boot",        # control processors boot Fabric OS; blades run POST — the long stage
    "link",        # every device link negotiates speed and comes up
    "flogi",       # fabric login: each port gets a 24-bit address and its credits
    "nameserver",  # each port registers its name and protocol with the name server
    "zoning",      # hosts ask who is out there; the answer is filtered by zone
    "plogi",       # port login: each host opens a session with its zoned target
    "io",          # I/O flows, one buffer-to-buffer credit per frame
    "probe",       # a logged-in host aims a frame outside its zone
    "slowdrain",   # one host stops returning credits; a neighbour waits
    "quarantine",  # the slow device's traffic is moved out of the way
    "steady",      # zoned pairs only, credits on every frame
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


class FabricAnatomy(CamelModel):
    """The fabric map, annotated. ``width``/``height`` set the viewBox."""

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
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None
    # Where I/O travels on the map (twinkit.flow); the rate is a trace field.
    flow_paths: list[FlowPath] = Field(default_factory=list)


class FabricState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: FabricPhase
    label: str
    description: str
    # Region ids on the map lit up at this step.
    active_regions: list[str]
    # Ports that have completed fabric login (FLOGI) and hold an address.
    devices_logged_in: int = Field(ge=0, le=5)
    # Ports registered with the name server.
    names_registered: int = Field(ge=0, le=5)
    # Zones in the active zone set that the hosts have been told about.
    zones_active: int = Field(ge=0, le=3)
    # Host-to-target sessions opened with port login (PLOGI).
    port_logins: int = Field(ge=0, le=3)
    # Illustrative Gb/s per host-target pair, keyed "host-h1>stor-s1".
    flow_gbps: dict[str, float] = Field(default_factory=dict)
    io_gbps: float = Field(ge=0)
    # The hero counter: frames that reached a port their sender was not
    # zoned with. Computed from the offers in the engine; exists to be 0.
    frames_outside_zone: int = Field(ge=0, le=0)
    # Cumulative frames the port blade discarded for being outside every
    # zone the sender is in. Non-zero from the probe on, which is what makes
    # the zero above a tested zero.
    frames_discarded_by_zoning: int = Field(ge=0)
    # Frames put on a link without a buffer-to-buffer credit. Zero by
    # construction, the same rule as the Quantum-X800 twin.
    frames_sent_without_credit: int = Field(ge=0, le=0)
    # Microseconds per second an innocent flow spends waiting for a credit
    # because it shares a port with a slow-draining device.
    victim_stall_micros_per_sec: int = Field(ge=0, le=1_000_000)
    # [source, destination] of an attempt the fabric refused at this step.
    blocked_path: list[str] = Field(default_factory=list)
    # Regions waiting on credits at this step (drawn in the warning colour).
    stalled_regions: list[str] = Field(default_factory=list)
    # Illustrative seconds since AC was applied.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (director boot and POST) gets the most.
    cycle_cost: int = 1


class CreditFabricState(FabricState):
    """A step of the credit-flow model (DCI-148; ``app/slowdrain.py``). Served
    only by ``GET /api/slowdrain``, so ``GET /api/fabric`` is unchanged."""

    # Share of time each switch port toward a device held no transmit credit,
    # in percent. The slow device's port sits near 98 %; the victim's near 0.
    tx_credit_zero_pct: dict[str, float] = Field(default_factory=dict)
    # The same signal as Fabric OS would count it: ticks per second at zero
    # credit (tick resolution an estimate).
    tx_credit_zero_ticks_per_sec: dict[str, int] = Field(default_factory=dict)
    # Flows below their demand: what a throughput-drop alarm would flag.
    flows_below_demand: list[str] = Field(default_factory=list)
    # What relieves the victim where it meets the slow device, and why.
    remedy: str = ""
    # Cumulative frames discarded at the hold time (stuck regime only).
    frames_discarded_hold_time: int = Field(default=0, ge=0)


class SlowDrainModel(CamelModel):
    """The figures the credit model used, with their status."""

    model: str
    scenario: str
    line_gbps: float
    credits: int
    hold_time_ms: float
    zero_credit_tick_us: float
    drain_gbps: float
    interleave: str
    notes: list[str]


class SlowDrainResponse(CamelModel):
    trace: list[CreditFabricState]
    model: SlowDrainModel


class Zone(CamelModel):
    """One zone of the active zone set, served so the UI shows the rule the
    counters are computed from."""

    name: str
    members: list[str]


class ZoningZone(CamelModel):
    """A planned zone (TI-056). ``principal`` is set for a peer zone only."""

    name: str
    members: list[str]
    principal: str | None = None


class ZoningPairs(CamelModel):
    """Unordered port pairs that may talk, split by what the two ends are."""

    total: int
    host_target: int
    host_host: int
    target_target: int


class ZoningRow(CamelModel):
    style: str
    name: str
    zone_count: int
    allowed_pairs: int
    host_host_pairs: int
    host_port: str
    host_flap_recipients: int
    target_port: str
    target_flap_recipients: int


class ZoningPlanResponse(CamelModel):
    style: str
    name: str
    hosts: int
    targets: int
    zone_count: int
    first_zone: ZoningZone
    pairs: ZoningPairs
    # port -> the other ports notified when it changes state.
    recipients: dict[str, list[str]]
    # Whether the trace's refused probe (h3 to s1) would be permitted.
    probe_allowed: bool
    explanation: str
    notes: list[str]
    comparison: list[ZoningRow]


class RscnLoad(CamelModel):
    """One zoning style's control-plane load on the scaled fabric (DCI-324)."""

    style: str
    name: str
    zones: int
    # Notifications sent while every port logs in, one after another.
    rscn_boot: int
    # Name-server directory entries returned to the ports that then ask.
    entries_boot: int
    # Name-server queries: one per notification, one per port that logs in.
    queries_boot: int
    # Notifications when one host link goes down and comes back.
    rscn_per_bounce: int
    # The same for the array port with the most hosts.
    rscn_per_array_bounce: int
    # queries_boot at the model's estimated query rate.
    drain_seconds: float


class RscnModel(CamelModel):
    """The boot storm and the link bounce under every style. Served only by
    ``GET /api/rscn``; the trace is not involved."""

    hosts: int
    array_ports: int
    targets_per_host: int
    ports: int
    chassis_ports: int
    # An estimate: no Fabric OS figure was found.
    ns_queries_per_sec: float
    ns_queries_per_sec_is_estimate: bool = True
    rows: list[RscnLoad]
    lead: str
    notes: list[str]


class DeviceRung(CamelModel):
    """How far one device has got up the login ladder (DCI-321)."""

    device: str
    kind: Literal["host", "storage"]
    # 0 none, 1 address (FLOGI), 2 registered, 3 zoned, 4 session (hosts only).
    rung: int = Field(ge=0, le=4)
    # Illustrative 24-bit address, "DD AA PP" in hex, once rung >= 1.
    fcid: str | None = None
    # What the name server told a host: visible_targets(device), once zoned.
    sees: list[str] = Field(default_factory=list)
    # Targets this device aimed at and was refused, from the probe on.
    refused: list[str] = Field(default_factory=list)
    # Sessions open: a host's port logins, or the hosts logged in to a target.
    sessions: int = Field(default=0, ge=0)


class RungStep(CamelModel):
    phase: FabricPhase
    devices: list[DeviceRung]


class RungsResponse(CamelModel):
    """Per-device login state for every phase of the trace. Served only by
    ``GET /api/rungs``, so ``GET /api/fabric`` is unchanged."""

    rung_names: list[str]
    phases: list[RungStep]
    # The addresses are an illustration; this says so.
    address_note: str


class FabricResponse(CamelModel):
    trace: list[FabricState]
    zones: list[Zone]
    # The trace page's landing prose, leveled like every other block of text
    # in the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; holds no numbers.
    viz: Viz | None = None


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to storage networks;
    # spell out jargon (WWN, FLOGI, zoning, ISL, FICON ...) on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Map regions this category lives in (ids from anatomy.py).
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
