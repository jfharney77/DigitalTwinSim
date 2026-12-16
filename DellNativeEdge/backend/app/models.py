"""Data models for the Dell NativeEdge digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, endpointsOnline, operatorActions,
regionIds, ...), so the React frontend can consume responses directly. None
of the fields here camelize ambiguously (no embedded numbers/acronyms), so
no explicit aliases are needed — if you add one that does, pin it with
``Field(alias=...)`` and check frontend/src/types.ts by hand (see CLAUDE.md).

Like the CloudIQ twin, the subject is **software, not a box**, so both
shared metaphors adapt: the "anatomy" is a platform architecture diagram
(edge endpoints on the far left, many and identical; the Orchestrator
central and singular; blueprints, catalog, policy, and observability to the
right), and the "power-on trace" is the **zero-touch onboarding of one
site's endpoints** — from a sealed crate to a managed estate.

The one idea: **nobody touches the device.** Every hardware twin in this
repo assumes a person at the moment of truth — someone presses the R760's
power button, racks the XE9712, plugs in the Alienware. Edge estates break
that assumption at scale: four hundred sites, no IT staff at any of them.
NativeEdge inverts the direction of trust — the device wakes, proves
cryptographically that it is the machine Dell built, and asks the
Orchestrator what it should become. ``operator_actions`` is this twin's
``droppedPackets``: it exists to be **1** (power and a network cable), and
it never increments again.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "endpoint",       # the edge devices themselves — many, identical, remote
    "network",        # the WAN between sites and the Orchestrator
    "identity",       # secure device onboarding: attestation, device identity
    "orchestrator",   # the NativeEdge Orchestrator — central and singular
    "blueprint",      # declarative site definitions: what each site runs
    "catalog",        # the application catalog (Dell, ISV, customer apps)
    "policy",         # Zero Trust and security policy enforcement
    "observability",  # telemetry, health, and AIOps integration
]

# The zero-touch onboarding of one site, in order. The only human action in
# the entire sequence is the `power` phase — everything downstream is
# pulled by the device, never pushed by a person.
OnboardPhase = Literal[
    "crated",     # the box arrives at the site; nothing is configured
    "power",      # power + network applied — the ONLY human action
    "attest",     # the device proves hardware integrity and identity
    "onboard",    # the Orchestrator claims it into the estate
    "provision",  # OS and platform software land
    "blueprint",  # the declarative site definition is applied
    "workload",   # applications from the catalog start
    "managed",    # steady state: policy enforced, telemetry flowing
    # The three phases below appear only in failure scenarios
    # (app/scenarios.py); the happy path never reaches them.
    "quarantine",  # a device fails attestation and is refused
    "replace",     # the failed unit is swapped — a second human action
    "recovered",   # the replacement attests and the site is whole
    # The voucher-missing scenario (app/voucher.py): nothing fails, one
    # device has no owner registered for it yet.
    "looking",     # the devices ask the rendezvous server for their owner
    "waiting",     # the others serve while one keeps asking
    "registered",  # head office loads the missing voucher
    "proving",     # the late device attests
    "claimed",     # the late device joins the estate
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class PlatformRegion(CamelModel):
    """One functional block of the edge platform, placed in the diagram."""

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


class PlatformMap(CamelModel):
    """The edge-platform architecture diagram. ``width``/``height`` set the
    viewBox; the flow runs left (the estate) to right (control & insight)."""

    id: str
    name: str
    vendor: str
    form_factor: str  # e.g. "Edge operations software platform"
    generation: str
    year: int
    width: float
    height: float
    regions: list[PlatformRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class OnboardState(CamelModel):
    """One step of the zero-touch onboarding; pure data the renderer consumes.

    ``operator_actions`` exists to be 1. It is 0 while the crate sits
    sealed, becomes 1 when someone supplies power and a network cable, and
    never increments again — no state in this trace requires a local
    operator, which is the platform's entire reason for existing.
    """

    step: int
    phase: OnboardPhase
    label: str
    description: str
    # Region ids in the platform map lit up at this step.
    active_regions: list[str]
    # Endpoints claimed into the estate and reporting, 0 → N. The
    # Orchestrator itself is never counted — it is the thing doing the
    # claiming, not the thing being claimed.
    endpoints_online: int = Field(ge=0)
    # Local human actions taken so far. Reaches 1 at the power phase
    # (power + network cable) and stays there forever.
    operator_actions: int = Field(ge=0, le=1)
    # Whether the device has cryptographically proven it is the machine
    # Dell built. Nothing runs before this is true; once true, never false.
    trust_established: bool = False
    # Site bring-up progress, monotonic 0 → 100.
    progress_percent: int = Field(ge=0, le=100)
    # Illustrative wall-clock seconds since the crate was opened.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (attestation) gets more.
    cycle_cost: int = 1


class OnboardResponse(CamelModel):
    trace: list[OnboardState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None


class ScenarioState(OnboardState):
    """One step of a failure scenario: an ``OnboardState`` extended only
    additively, so the happy path's wire format is untouched.

    In a failure scenario the site-level ``trust_established`` flag is not
    enough — trust is a property of each device, and the per-endpoint map
    below is the authority. ``operator_actions`` keeps its meaning and its
    ceiling of 1 (power and a network cable); the human work a failure
    costs is counted separately and honestly in ``recovery_actions``.
    """

    # Attestation verdict per endpoint region id. False until that device
    # has proven itself; a device that fails stays False.
    endpoint_trust: dict[str, bool] = Field(default_factory=dict)
    # Endpoint region ids currently quarantined: attestation failed, nothing
    # is sent to them, and they are excluded from ``endpoints_online``.
    failed_endpoints: list[str] = Field(default_factory=list)
    # Endpoint region ids that hold any delivered payload (OS, blueprint,
    # workload). Exists to prove a negative: a quarantined id never appears.
    deployed_to: list[str] = Field(default_factory=list)
    # Local human actions the failure cost, beyond the one plug-in.
    recovery_actions: int = Field(default=0, ge=0)


class ScenarioInfo(CamelModel):
    """A selectable trace. ``id`` is what ``?scenario=`` and ``#scenario=``
    carry; ``sources`` cite what the behaviour is grounded in, and
    ``illustrative`` says plainly what the twin invents."""

    id: str
    title: str
    summary: str
    hero_label: str
    sources: list[SourceLink] = Field(default_factory=list)
    illustrative: str = ""
    # The page introduction for this trace (leveled prose). A failure
    # scenario needs its own: the happy path's promise of exactly one
    # on-site action is not what the failure trace goes on to show.
    intro: str = ""


class ScenarioResponse(CamelModel):
    scenario: ScenarioInfo
    trace: list[ScenarioState]


class VoucherState(ScenarioState):
    """A step of the voucher-missing scenario. A separate shape so the other
    scenario's bytes do not change."""

    # Devices powered and connected with no owner claiming them.
    waiting_endpoints: list[str] = Field(default_factory=list)
    # Head-office actions this site needed during the bring-up.
    central_actions: int = Field(default=0, ge=0)
    # Illustrative seconds the late device has been asking for its owner;
    # frozen once it is claimed.
    waiting_seconds: int = Field(default=0, ge=0)


class ComparisonRow(CamelModel):
    case: str
    wrong: str
    acts: str
    goes_back: str


class VoucherResponse(CamelModel):
    scenario: ScenarioInfo
    trace: list[VoucherState]
    # Map blocks drawn for this scenario only, on top of the anatomy.
    extra_regions: list[PlatformRegion]
    comparison: list[ComparisonRow]


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to edge operations;
    # spell out jargon (zero-touch, attestation, blueprint, ISV, ZTP, ...)
    # on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str  # e.g. "one Orchestrator instance per estate"
    # Platform regions this category slots into (ids from anatomy.py).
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


class AvailabilityCase(CamelModel):
    """Downtime of one configuration, or of one cause (DCI-210)."""

    id: str
    label: str
    down_fraction: float
    hours_per_site: float
    site_hours: float  # across the fleet, per year


class AvailabilityLever(CamelModel):
    id: str
    label: str
    mtbf_hours: float
    repair_hours: float
    witness_availability: float
    site_hours: float


class Availability(CamelModel):
    mtbf_hours: float
    repair_hours: float
    witness_availability: float
    witness_outage_hours: float
    sites: int
    cases: list[AvailabilityCase]
    causes: list[AvailabilityCase]  # of the two-nodes-and-witness case
    first_order_down: float
    repair_visits_per_year: float
    exposed_site_hours: float
    levers: list[AvailabilityLever]
    quorum_rule: str
    visits_note: str
    use_case_note: str
    sources: list[SourceLink]


class AvailabilityRequest(CamelModel):
    mtbf_hours: float = Field(default=100_000, ge=1_000, le=1_000_000)
    repair_hours: float = Field(default=72, ge=1, le=720)
    witness_availability: float = Field(default=0.999, ge=0.9, le=0.999999)
    witness_outage_hours: float = Field(default=4, ge=0.1, le=168)
    sites: int = Field(default=400, ge=1, le=100_000)
    level: int = Field(default=3, ge=1, le=5)


# --- Provisioning over a slow or failing WAN (DCI-265, app/wan.py) ---------


class WanRequest(CamelModel):
    """Every default is illustrative."""

    endpoints: int = Field(default=4, ge=1, le=16)
    image_gb: float = Field(default=6.0, ge=0.5, le=50)
    link_mbps: float = Field(default=1000.0, ge=10, le=10_000)
    up_min: float = Field(default=190.0, ge=30, le=100_000)
    down_min: float = Field(default=10.0, ge=0, le=1_440)
    reconnect_s: float = Field(default=30.0, ge=0, le=600)
    install_s: float = Field(default=48.0, ge=0, le=200)
    level: int = Field(default=3, ge=1, le=5)


class WanInput(CamelModel):
    id: str
    label: str
    value: float
    unit: str
    basis: str  # "illustrative": no Dell figure was used


class WanRow(CamelModel):
    link_mbps: float
    clean_min: float  # no outages
    resume_min: float  # expected, progress kept
    restart_min: float  # expected, progress lost at every outage
    expected_outages: float  # during the transfer, when it resumes


class WanProvision(CamelModel):
    inputs: list[WanInput]
    total_gb: float
    trace_provision_s: float
    implied_link_mbps: float  # the outage-free link the trace's step assumes
    link_up_fraction: float
    selected: WanRow
    rows: list[WanRow]
    lesson: str
