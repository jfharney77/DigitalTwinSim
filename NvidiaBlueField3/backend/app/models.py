"""Data models for the NVIDIA BlueField-3 DPU twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire, so the React frontend can consume responses directly.

Alias gotcha (see CLAUDE.md): every multi-word field carries an explicit
``camel(...)`` alias, so a change to the alias generator cannot silently
rename it. Checked by hand against ``frontend/src/types.ts``.

The subject is the life of one bare-metal tenant on a server whose network
card is a second computer. The map has two sides and a boundary between them:
the host (everything a tenant with root can touch) and the DPU (its own Arm
cores, memory, operating system, hardware packet pipeline and management
port). Three ledgers ride on every step of the trace, and the hero counters
are computed from them:

* infrastructure tasks, each running in one region: host cores spent on
  infrastructure is the sum over tasks placed in a host-side region;
* attempts the host makes on the card, each adjudicated by the card's
  operating mode: policy changes from the host is the count that succeeded;
* packet batches: sent = forwarded + dropped = via the Arm cores + in
  hardware.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.flow import FlowPath
from twinkit.viz import Viz

RegionKind = Literal[
    "workload",     # the tenant's software, running as root
    "hostos",       # the tenant's operating system and its drivers
    "hostcpu",      # the server's processors
    "hostmemory",   # the server's memory
    "platformbmc",  # the server's own management controller (operator's)
    "link",         # the PCIe edge connector: the boundary
    "functions",    # the PCIe devices the card presents to the host
    "armcores",     # the DPU's own Arm processor cores
    "dpumemory",    # the DPU's own memory
    "dpuos",        # the DPU's own operating system and services
    "pipeline",     # the embedded switch and hardware packet pipeline
    "dpubmc",       # the DPU's own management controller and root of trust
    "ports",        # the network ports on the card's bracket
    "oobport",      # the 1GbE out-of-band management port
    "network",      # the data-centre network beyond the ports
    "operator",     # the cloud operator's control plane
]

# Which side of the boundary a region is on. "host" is what the tenant's root
# account can touch; "platform" is the server's own management controller, on
# the host's board but not the tenant's; "boundary" is the PCIe link; "dpu" is
# the card; "outside" is the network and the operator beyond it.
Zone = Literal["host", "platform", "boundary", "dpu", "outside"]

# The trace, in order. Phases never regress.
TenantPhase = Literal[
    "off",          # racked, no power
    "dpuboot",      # the card boots first, on standby power, host still off
    "lockdown",     # the operator takes the host's privileges away
    "program",      # the tenant's policy arrives over the management port
    "handover",     # the host is powered on and handed to the tenant
    "firstpacket",  # a new flow: one packet goes up to the Arm cores
    "fastpath",     # the rest of the flow stays in hardware
    "compromise",   # root on the host turns on the card
    "quarantine",   # the operator changes the policy; the host cannot object
    "limits",       # what the boundary does not promise
    "aftermath",    # the account
]

# The card's operating mode (NVIDIA's names). "nic" appears only in the
# counterfactual table: the trace never runs in it.
DpuMode = Literal["off", "dpu", "zero-trust", "nic"]

# How the host tries to reach the card.
Channel = Literal[
    "rshim",       # the RShim interface: console and OS-image push from the host
    "fw-flash",    # flashing the card's firmware from the host
    "port-owner",  # the host assigning itself owner of the ports
    "counters",    # reading the card's hardware counters
    "tracer",      # the firmware tracer
    "traffic",     # sending packets the policy forbids
]

# What an attempt would do if it worked.
#   change: replaces or bypasses the operator's policy
#   read:   learns something about the card or other tenants, changes nothing
AttemptEffect = Literal["change", "read"]

AttemptOutcome = Literal["refused", "allowed", "dropped", "forwarded"]


class Photo(CamelModel):
    """An image; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class DpuRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    zone: Zone = "host"
    photo: Photo | None = None


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class DpuAnatomy(CamelModel):
    """The server and its DPU, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[DpuRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None
    # Where packets travel on the map (twinkit.flow). The rates are trace
    # fields; a path never states one.
    flow_paths: list[FlowPath] = camel("flowPaths", default_factory=list)


class InfraTask(CamelModel):
    """One piece of infrastructure work, and the one region it runs in."""

    id: str
    label: str
    region_id: str = camel("regionId")
    # Processor cores the task occupies where it runs. A task done by the
    # hardware pipeline occupies none.
    cores: int = Field(ge=0)


class HostAttempt(CamelModel):
    """Something root on the host tried against the card at this step."""

    id: str
    label: str
    channel: Channel
    effect: AttemptEffect
    outcome: AttemptOutcome


class PacketBatch(CamelModel):
    """Packets the host sent during this step, by path and verdict."""

    label: str
    count: int = Field(ge=0)
    path: Literal["arm", "hardware"]
    verdict: Literal["forward", "drop"]


class TenantState(CamelModel):
    """One moment of the trace; pure data the renderer consumes."""

    step: int
    phase: TenantPhase
    label: str
    description: str
    active_regions: list[str] = camel("activeRegions")

    dpu_mode: DpuMode = camel("dpuMode")
    dpu_up: bool = camel("dpuUp")
    host_powered: bool = camel("hostPowered")
    tenant_has_root: bool = camel("tenantHasRoot")
    host_hostile: bool = camel("hostHostile")
    quarantined: bool

    # The three ledgers at this step.
    tasks: list[InfraTask]
    attempts: list[HostAttempt]
    batches: list[PacketBatch]

    # Hero counter one: cores of infrastructure tasks placed in a host-side
    # region. Computed from the task ledger and the map's zones; exists to
    # be 0.
    host_cores_spent_on_infrastructure: int = camel("hostCoresSpentOnInfrastructure", ge=0)
    host_cores: int = camel("hostCores", ge=0)
    host_cores_for_tenant: int = camel("hostCoresForTenant", ge=0)
    dpu_arm_cores_busy: int = camel("dpuArmCoresBusy", ge=0)

    # Hero counter two: attempts by the host that changed or bypassed the
    # policy, as a running total. Computed from the attempt ledger and the
    # card's mode; exists to be 0. The attempts are made and counted.
    host_attempts_total: int = camel("hostAttemptsTotal", ge=0)
    policy_changes_from_host: int = camel("policyChangesFromHost", ge=0)
    host_reads_of_dpu_state: int = camel("hostReadsOfDpuState", ge=0)

    # The policy itself. Only the operator's path changes it.
    policy_rules: int = camel("policyRules", ge=0)
    policy_version: int = camel("policyVersion", ge=0)
    policy_changes_from_operator: int = camel("policyChangesFromOperator", ge=0)

    # The packet ledger, as running totals.
    packets_from_host: int = camel("packetsFromHost", ge=0)
    packets_forwarded: int = camel("packetsForwarded", ge=0)
    packets_dropped: int = camel("packetsDropped", ge=0)
    packets_via_arm: int = camel("packetsViaArm", ge=0)
    packets_in_hardware: int = camel("packetsInHardware", ge=0)
    flows_offloaded: int = camel("flowsOffloaded", ge=0)
    # The same ledger for this step alone, summed from ``batches``: what the
    # moving markers on the map follow. Zero on a step with no packets.
    packets_forwarded_at_step: int = camel("packetsForwardedAtStep", default=0, ge=0)
    packets_dropped_at_step: int = camel("packetsDroppedAtStep", default=0, ge=0)

    # Illustrative clock, milliseconds since the start.
    elapsed_ms: int = camel("elapsedMs", ge=0)
    # UI dwell ticks; the longest stage gets the most.
    cycle_cost: int = camel("cycleCost", default=1)


class ModeRow(CamelModel):
    """The same tenant, tasks and attempts under a different operating mode."""

    id: str
    label: str
    arm_cores: str = camel("armCores")
    host_cores_spent_on_infrastructure: int = camel("hostCoresSpentOnInfrastructure", ge=0)
    attempts_made: int = camel("attemptsMade", ge=0)
    policy_changes_from_host: int = camel("policyChangesFromHost", ge=0)
    host_reads_of_dpu_state: int = camel("hostReadsOfDpuState", ge=0)
    basis: str


class TenantResponse(CamelModel):
    trace: list[TenantState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared HeroCounter, LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    modes: list[ModeRow]
    host_cores: int = camel("hostCores")
    dpu_arm_cores: int = camel("dpuArmCores")
    intro_title: str = camel("introTitle", default="")
    intro: str = ""
    # Which scenario this trace is; "healthy" is the original happy path.
    scenario: str = "healthy"


class Scenario(CamelModel):
    """One selectable trace (``GET /api/scenarios``). ``sources`` back the
    failure's behaviour; ``reading`` says which parts are documented and
    which are this twin's own reading."""

    id: str
    name: str
    summary: str
    # The paragraph over the map while this scenario plays.
    intro: str = ""
    # Documented behaviour against this twin's reading, shown under the map.
    reading: str = ""
    phases: list[str]
    sources: list[SourceLink] = Field(default_factory=list)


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


# --- the slow-path planner (TI-065, app/slowpath.py) -------------------------


class SlowPathPoint(CamelModel):
    """One slider position: flows of ``packets_per_flow`` packets."""

    packets_per_flow: int = camel("packetsPerFlow")
    new_flows_per_s: float = camel("newFlowsPerS")
    #: Arm cores the first packets would occupy with the link at line rate.
    cores_needed: float = camel("coresNeeded")
    delivered_gbps: float = camel("deliveredGbps")
    slow_path_share: float = camel("slowPathShare")
    at_line_rate: bool = camel("atLineRate")


class SlowPathFrame(CamelModel):
    id: str
    label: str
    wire_bytes: int = camel("wireBytes")
    packets_per_s: float = camel("packetsPerS")
    break_even_packets: float = camel("breakEvenPackets")
    points: list[SlowPathPoint]


class SlowPathResponse(CamelModel):
    title: str
    explain: str
    forbidden_note: str = camel("forbiddenNote")
    limits: str
    line_rate_gbps: float = camel("lineRateGbps")
    dpu_arm_cores: int = camel("dpuArmCores")
    busy_cores: int = camel("busyCores")
    free_cores: int = camel("freeCores")
    microseconds_per_new_flow: float = camel("microsecondsPerNewFlow")
    arm_flows_per_s: float = camel("armFlowsPerS")
    default_frame_id: str = camel("defaultFrameId")
    default_packets_per_flow: int = camel("defaultPacketsPerFlow")
    frames: list[SlowPathFrame]


# --- GET /api/datapath: the data path priced in host cores (DCI-400) --------


class SwitchRate(CamelModel):
    """One assumed rate for a software virtual switch on one host core."""

    id: str
    label: str
    mpps_per_core: float = camel("mppsPerCore", gt=0)
    #: "measured" (read from the source in ``basis``) or "estimate" (the twin's).
    kind: Literal["measured", "estimate"]
    basis: str


class DataPathPoint(CamelModel):
    """One slider position: the link at ``load_pct`` of line rate."""

    load_pct: int = camel("loadPct", ge=0, le=100)
    offered_gbps: float = camel("offeredGbps")
    packets_per_s: float = camel("packetsPerS")
    switching_cores: float = camel("switchingCores")
    encryption_cores: float = camel("encryptionCores")
    data_path_cores: float = camel("dataPathCores")
    #: Control plane plus data path: what the host would have to spend.
    host_cores_needed: float = camel("hostCoresNeeded")
    #: What is left for the tenant; 0 once the host is short.
    tenant_cores: float = camel("tenantCores", ge=0)
    #: Cores needed beyond the cores the host has; 0 while it keeps up.
    shortfall_cores: float = camel("shortfallCores", ge=0)
    #: Share of the offered traffic the host carries when every core that the
    #: control plane does not hold runs the data path. 1 while it keeps up.
    carried_share: float = camel("carriedShare", ge=0, le=1)
    dropped_packets_per_s: float = camel("droppedPacketsPerS", ge=0)


class DataPathCase(CamelModel):
    switch_rate_id: str = camel("switchRateId")
    points: list[DataPathPoint]


class DataPathMix(CamelModel):
    id: str
    label: str
    mean_frame_bytes: float = camel("meanFrameBytes")
    packets_per_s_at_line_rate: float = camel("packetsPerSAtLineRate")
    #: Gb/s one core encrypts at this mix (Intel's measurement; see the module).
    crypto_gbps_per_core: float = camel("cryptoGbpsPerCore", gt=0)
    cases: list[DataPathCase]


class DataPathResponse(CamelModel):
    title: str
    explain: str
    #: Why the third row is not one of NVIDIA's modes.
    third_case_note: str = camel("thirdCaseNote")
    rates_note: str = camel("ratesNote")
    limits: str
    #: NVIDIA's own figure, shown beside the twin's, never used in it.
    vendor_claim: str = camel("vendorClaim")
    vendor_claim_cores: int = camel("vendorClaimCores")
    line_rate_gbps: float = camel("lineRateGbps")
    wire_overhead_bytes: int = camel("wireOverheadBytes")
    host_cores: int = camel("hostCores")
    #: The engine's own two rows, read from its task ledger.
    dpu_mode_host_cores: int = camel("dpuModeHostCores")
    nic_mode_host_cores: int = camel("nicModeHostCores")
    #: Cores the data-path tasks occupy when the card's pipeline does them.
    pipeline_cores: int = camel("pipelineCores")
    encrypted_share: float = camel("encryptedShare", ge=0, le=1)
    default_mix_id: str = camel("defaultMixId")
    default_load_pct: int = camel("defaultLoadPct")
    default_switch_rate_id: str = camel("defaultSwitchRateId")
    switch_rates: list[SwitchRate] = camel("switchRates")
    mixes: list[DataPathMix]
