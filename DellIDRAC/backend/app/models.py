"""Data models for the iDRAC9 digital twin.

Same conventions as the PowerEdge R760 app: snake_case in Python, camelCase
over the wire (activeRegions, powerWatts, regionIds, ...), so the React
frontend can consume responses directly. None of the fields here camelize
ambiguously (no embedded numbers/acronyms), so no explicit aliases are
needed — if you add one that does, pin it with ``Field(alias=...)`` and check
frontend/src/types.ts by hand (see CLAUDE.md).

The twin's subject is a *subsystem*, not a chassis: the iDRAC9 baseboard
management controller (BMC) as a functional block diagram. So the shared
"anatomy" shape describes iDRAC's blocks and the buses that connect it to the
host and the outside world, and the "bring-up" trace is iDRAC's own firmware
boot from AC-applied standby to a ready, watching service processor.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "soc",       # the BMC system-on-chip / iDRAC service processor
    "memory",    # DRAM working memory + flash (firmware, Lifecycle Controller)
    "network",   # dedicated management NIC
    "sideband",  # host management buses: I2C/PMBus, eSPI/PECI, NC-SI
    "io",        # remote presence: virtual console, virtual media, iDRAC Direct
    "power",     # always-on standby power domain
    "security",  # silicon Root of Trust / cryptographic verification
    "sensor",    # monitoring + thermal-control engine
]

# iDRAC's own firmware bring-up, from no-AC to a ready service processor.
BringUpPhase = Literal[
    "off",       # no AC — the BMC domain is dark
    "standby",   # PSU standby rail energizes the always-on BMC domain
    "reset",     # SoC released from reset; boot ROM + Root of Trust
    "bootldr",   # first-stage bootloader (U-Boot): DRAM init, load firmware
    "kernel",    # embedded Linux boots; sideband + NIC drivers come up
    "services",  # management services + Lifecycle Controller initialize
    "ready",     # reachable, console live, watching the host out-of-band
]

# The firmware-update failure scenario (``engine.simulate_firmware_rollback``)
# starts where the bring-up ends — at ``ready`` — and walks its own phases.
# Additive: the bring-up trace never carries any of these.
UpdatePhase = Literal[
    "upload",     # the update package arrives over the management network
    "verify",     # its signature is checked against the Root of Trust
    "stage",      # the image is written to the *inactive* flash partition
    "reboot",     # iDRAC restarts; management is lost, the host is not
    "bootcheck",  # the new image is verified at boot, and fails
    "rollback",   # the bootloader falls back to the previous partition
    "restored",   # iDRAC is back on the old version, with a log entry
]

FlashPartition = Literal["A", "B"]

# The predictive-failure scenario (``predictive.simulate_predictive_failure``)
# runs on a host that is powered and working, one reading a day for sixty
# days. Additive: neither of the other traces carries any of these.
PredictPhase = Literal[
    "baseline",    # daily readings; nothing has crossed the alert rule
    "fan-alert",   # the fan's trend line reaches the limit inside the horizon
    "fan-window",  # service window booked; the fan is swapped at the end of it
    "psu-watch",   # new fan in; the power supply's line is still far out
    "psu-alert",   # the supply's trend line reaches its limit inside the horizon
    "psu-window",  # window booked; the supply is swapped at the end of it
    "renewed",     # both parts replaced; the days they would have failed pass
]

# The memory-ce-history scenario (``memhistory.simulate_memory_ce_history``):
# twelve weeks of correctable errors on a working host, read into fault modes.
# Additive: no other trace carries any of these.
MemPhase = Literal[
    "quiet",         # week 0: no correctable errors logged
    "first-errors",  # the first CEs arrive; one event says little
    "patterns",      # the addresses settle each device's fault mode
    "widening",      # one device's fault spreads into a second bank
    "verdict",       # one action per DIMM
]

MemAction = Literal["keep", "repair-row", "replace"]

PartStatus = Literal["healthy", "alert", "scheduled", "replaced", "failed", "off"]


class PartHealth(CamelModel):
    """One watched part on one day."""

    status: PartStatus
    # Fan: speed in rpm. Supply: conversion efficiency in percent. None when
    # the host is off and nothing is being read.
    reading: float | None = None
    # The fitted trend in the reading's own units, ``[[day, value], ...]``,
    # from the first reading used to the projected crossing of the limit.
    trend: list[list[float]] | None = None
    projected_limit_day: float | None = None
    days_to_limit: float | None = None


class HealthSnapshot(CamelModel):
    """What the sensors read on one day, in one branch of the scenario."""

    fan: PartHealth
    psu: PartHealth
    fan_duty_percent: float
    alive_fans: int
    airflow_cfm: float
    fan_power_watts: float
    host_dc_watts: float
    wall_ac_watts: float
    exhaust_celsius: float
    psu_ripple_millivolts: float | None = None
    psu_internal_celsius: float | None = None
    alive_psus: int
    host_powered: bool


class PartPrognosis(CamelModel):
    """The fixed facts of one part's chart: its scale, its limits and the
    days that matter. Computed by the engine for the whole trace."""

    label: str
    unit: str
    decimals: int
    healthy_value: float
    limit_value: float
    limit_label: str
    warning_value: float | None = None
    warning_label: str | None = None
    alert_day: int | None = None
    projected_day_at_alert: float | None = None
    swap_day: int | None = None
    # In the branch with no prediction: the day the part stops.
    counterfactual_failure_day: int | None = None
    # Days between the alert and that failure: the warning the trend bought.
    lead_days: int | None = None


class Prognosis(CamelModel):
    seed: int
    days: int
    window_days: int
    horizon_days: int
    persist_days: int
    fan: PartPrognosis
    psu: PartPrognosis
    # In the branch with no prediction: the day the host loses power.
    counterfactual_outage_day: int | None = None
    # Said once, next to the chart: what is Dell's and what is the twin's.
    basis: str


class Photo(CamelModel):
    """A photograph of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class Block(CamelModel):
    """One functional block of the iDRAC subsystem, placed in a normalized
    coordinate space the frontend renders as SVG."""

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


class SubsystemMap(CamelModel):
    """The iDRAC block diagram, annotated. ``width``/``height`` set the
    viewBox; ``regions`` are the functional blocks."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[Block]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class MemDevice(CamelModel):
    """One DRAM device's correctable errors and the fault mode they point to."""

    rank: int
    device: int
    events: int
    # Distinct banks, rows and columns among the events.
    distinct: list[int]
    # Posterior over bit, row, column, bank, multibank (sums to 1).
    posterior: dict[str, float]
    dominant: str


class MemRisk(CamelModel):
    """A DIMM's P(UE) and action at one growth setting and horizon."""

    growth: str
    horizon_years: int
    p_ue: float
    action: MemAction
    reason: str


class MemDimm(CamelModel):
    dimm: str
    events: int
    devices: list[MemDevice]
    # Every growth setting x every horizon, so the page's slider and toggle
    # read from the trace instead of doing arithmetic.
    risks: list[MemRisk]
    # keep only: years until P(UE) crosses the threshold, per growth setting.
    years_to_theta: dict[str, float | None] = Field(default_factory=dict)


class MemSnapshot(CamelModel):
    week: int
    dimms: list[MemDimm]
    # The DIMM with the most correctable errors so far (what a count ranks first).
    most_errors: str | None = None


class MemNumber(CamelModel):
    name: str
    value: float
    unit: str
    source: str
    estimated: bool


class MemModeRow(CamelModel):
    """One fault mode's line of the model table: S(f), its ratio to a bit
    fault, and P(UE) by the default horizon at each growth setting."""

    mode: str
    spread: float
    vs_bit: float
    p_ue: dict[str, float]


class MemFaultModel(CamelModel):
    """The memory-ce-history scenario's fixed facts, beside the trace."""

    theta: float
    horizons: list[int]
    growths: list[str]
    default_growth: str
    default_horizon: int
    ppr: bool
    modes: list[MemModeRow]
    numbers: list[MemNumber]
    basis: str


class BringUpState(CamelModel):
    """One step of the iDRAC bring-up sequence; pure data the renderer
    consumes. The clock lives in the frontend, never here."""

    step: int
    phase: BringUpPhase | UpdatePhase | PredictPhase | MemPhase
    label: str
    description: str
    # Block ids in the subsystem map lit up at this step.
    active_regions: list[str]
    # Illustrative draw of the always-on BMC power domain (a few watts).
    power_watts: int
    # iDRAC initialization progress, 0–100 (not host boot progress).
    progress_percent: int = Field(ge=0, le=100)
    # Illustrative wall-clock seconds since AC plug-in (not measured timing).
    elapsed_seconds: int
    # UI dwell ticks; long stages (Lifecycle Controller init) get more.
    cycle_cost: int = 1

    # --- Failure-scenario fields (additive) --------------------------------
    # All default to None and the bring-up trace never sets them; the trace
    # route drops None fields, so the happy path's wire format is unchanged.
    # Is the host (the server proper) powered? The scenario's first invariant:
    # it is True on every step — an iDRAC update never touches the workload.
    host_powered: bool | None = None
    # Which flash partition iDRAC is running from, and what each side holds.
    active_partition: FlashPartition | None = None
    running_version: str | None = None
    # The partition being written at this step, if any — never the active one.
    writing_partition: FlashPartition | None = None
    # True once the uploaded package's signature has been verified.
    signature_verified: bool | None = None
    # How many flash partitions iDRAC counts as holding a bootable image.
    # Never zero. It is iDRAC's view, not ground truth: between the damaged
    # write and the failed boot check it reads 2 while only A would boot,
    # and the running partition keeps the true count at 1 or more throughout.
    bootable_images: int | None = None
    # Can an administrator reach iDRAC (web console, Redfish, RACADM)?
    management_reachable: bool | None = None
    # The hero number: cumulative seconds the management plane was dark.
    # Illustrative, and bounded.
    management_outage_seconds: int | None = None
    # Blocks to draw in the error colour (a subset of the map's ids).
    failed_regions: list[str] | None = None
    # What the Lifecycle log or job queue shows the administrator at this step.
    log_entry: str | None = None

    # --- Predictive-failure fields (additive, None everywhere else) ---------
    # The day of the sixty this step belongs to.
    day: int | None = None
    # What iDRAC reads on that day, and what it would read on the same day
    # with the same wear and the same noise if nobody fitted a trend line.
    health: HealthSnapshot | None = None
    counterfactual: HealthSnapshot | None = None

    # --- Memory-fault fields (additive, None everywhere else) ---------------
    # The week of the twelve this step belongs to, and every DIMM's reading.
    week: int | None = None
    memory: MemSnapshot | None = None


class BringUpResponse(CamelModel):
    trace: list[BringUpState]
    # Only the predictive-failure scenario sets this.
    prognosis: Prognosis | None = None
    # Only the memory-ce-history scenario sets this.
    memfault: MemFaultModel | None = None
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; carries no numbers.
    viz: Viz | None = None


class ScenarioInfo(CamelModel):
    """One selectable trace: the bring-up, or a failure scenario. ``sources``
    are the documents the scenario's behaviour is drawn from."""

    id: str
    name: str
    summary: str
    phases: list[str]
    # The counter the scenario exists for, as the UI should name it.
    hero_label: str
    # What is sourced and what is illustrative, in one honest sentence.
    basis: str
    # The paragraph under the trace page's heading. It lives here, not in the
    # frontend, so that it follows the reading level like the rest of the prose.
    intro: str = ""
    sources: list[SourceLink] = Field(default_factory=list)


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to Dell systems
    # management; spell out jargon (Redfish, RACADM, NC-SI, LC, ...) on first
    # use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str  # e.g. "Enterprise license or higher"
    # Subsystem blocks this capability lives in (ids from anatomy.py).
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


# --- Power cap (TI-050) ------------------------------------------------------
# A host power model beside the bring-up, not part of it: no BringUpState
# carries any of this.


class PowerCapRequest(CamelModel):
    cap: int = Field(300, ge=100, le=2000)  # watts per server
    load: int = Field(100, ge=0, le=100)  # CPU load after the step, percent
    servers: int = Field(20, ge=1, le=200)
    circuit_w: int = Field(6600, ge=500, le=200000)  # usable watts on the circuit
    level: int = Field(3, ge=1, le=5)


class PowerCapPart(CamelModel):
    id: str
    name: str
    watts: int
    cappable: bool


class PowerCapServer(CamelModel):
    uncapped_w: int  # demand at this load with no cap
    floor_w: int  # the lowest this server can be driven at this load
    hardware_floor_w: int  # the lowest under heavy load
    delivered_w: int  # settled draw under the cap
    cap_met: bool
    performance_pct: float  # of uncapped performance at this load
    parts: list[PowerCapPart]


class PowerCapPoint(CamelModel):
    second: int
    watts: int
    phase: str  # idle | overshoot | settling | capped | uncapped


class PowerCapRack(CamelModel):
    budget_w: int  # servers x cap
    delivered_w: int  # sum of the servers
    floor_sum_w: int
    uncapped_w: int
    circuit_w: int
    budget_below_floor: bool
    budget_fits_circuit: bool
    draw_fits_circuit: bool
    peak_fits_circuit: bool  # the overshoot, before the cap acts
    servers_by_cap: int  # how many the cap arithmetic says fit
    servers_by_draw: int  # how many really fit


class PowerCapResponse(CamelModel):
    request: PowerCapRequest
    server: PowerCapServer
    rack: PowerCapRack
    timeline: list[PowerCapPoint]
    # Prose, at the reading level asked for.
    intro: str
    verdict: str
    rack_verdict: str
    breaker_note: str
    timeline_note: str
    license: str
    basis: str
    sources: list[SourceLink]


# --- Telemetry streaming budget (DCI-284) ------------------------------------
# What a reporting interval costs on the wire, at the collector and on disk.
# Beside the bring-up, like the power cap: no BringUpState carries any of it.


class TelemetryRequest(CamelModel):
    interval: int = Field(10, ge=1, le=300)  # seconds between reports
    fleet: int = Field(1000, ge=1, le=100000)  # servers streaming to one collector
    # Seconds between device polls. Unset: one sample of each metric a report.
    poll: int | None = Field(None, ge=1, le=300)
    level: int = Field(3, ge=1, le=5)


class TelemetryInput(CamelModel):
    """One number the model runs on, and where it came from."""

    id: str
    label: str
    value: float
    unit: str
    basis: str  # estimate | measured | published | read from Dell
    note: str


class TelemetryLimit(CamelModel):
    id: str  # idrac-minimum | storage | parse | network
    name: str
    used: float
    capacity: float
    unit: str
    share: float  # used / capacity; over 1 means the limit is broken
    breaks_at_s: float  # the interval below which this limit is broken
    binds: bool  # broken at the interval asked for


class TelemetryBudget(CamelModel):
    interval_s: int
    sample_period_s: int  # the shorter of the poll and the report interval
    samples_per_report: int  # of each metric
    settable: bool  # at or above the minimum the later Dell paper allows
    per_server_mbps: float
    switch_mbps: float
    uplink_share: float
    samples_per_s: float
    json_mb_per_s: float
    json_tb_per_day: float
    collector_cores: float
    stored_gb_per_day: float
    retained_gb: float
    wire_to_stored: float
    limits: list[TelemetryLimit]  # the first to break comes first
    binding_limit: str  # the limit that breaks first as the interval shortens
    verdict_id: str  # which entry of the response's verdicts applies


class TelemetryFloor(CamelModel):
    id: str
    seconds: int
    what: str
    source: SourceLink


class TelemetryVerdict(CamelModel):
    id: str
    text: str


class TelemetryResponse(CamelModel):
    request: TelemetryRequest
    budget: TelemetryBudget
    rows: list[TelemetryBudget]  # the same fleet at each interval offered
    intervals: list[int]
    fleets: list[int]
    inputs: list[TelemetryInput]
    floors: list[TelemetryFloor]
    metric_ids_listed: int
    reports_listed: int
    daily_model_interval_s: int
    # Prose, at the reading level asked for.
    intro: str
    verdicts: list[TelemetryVerdict]
    poll_note: str
    daily_note: str
    license: str
    basis: str
    sources: list[SourceLink]
