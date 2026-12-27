"""Data models for the CloudIQ / Dell AIOps digital twin.

CloudIQ is not a box — it is Dell's cloud-native AIOps observability SaaS
(renamed APEX AIOps Infrastructure Observability in 2024, then **Dell
AIOps** in 2025). So the shared
"anatomy" is not a chassis floorplan but a **platform architecture diagram**
(the telemetry-to-insight pipeline), and the "power-on trace" is the
**lifecycle of a batch of telemetry becoming an actionable insight**. The
model shapes are renamed to fit — ``PlatformMap`` / ``PlatformRegion`` instead
of ``ChassisAnatomy`` / ``ChassisRegion``, and ``PipelineState`` instead of
``PowerOnState`` — but the wire shape and camelCase rules are identical to the
hardware twins, so the frontend and its tests carry over. (Same move the
iDRAC twin made with ``SubsystemMap`` / ``Block``.)

snake_case in Python, camelCase over the wire (activeRegions, healthScore,
regionIds, ...). None of the fields camelize ambiguously, so no explicit
aliases are needed — if you add one that does, pin it with ``Field(alias=...)``
and check frontend/src/types.ts by hand (see CLAUDE.md).
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "source",     # monitored Dell systems (storage, servers, network, ...)
    "gateway",    # Secure Connect Gateway / AIOps Collector / SupportAssist
    "ingest",     # cloud ingestion + data lake
    "analytics",  # the ML engine: health scoring, anomaly detection, forecast
    "security",   # cybersecurity monitoring engine
    "insight",    # surfaced insights + the CloudIQ / AIOps web & mobile app
    "assistant",  # the generative-AI AIOps Assistant
    "action",     # notifications & integrations (webhooks, ITSM, email/mobile)
]

# The lifecycle of telemetry becoming an insight — the "trace".
PipelinePhase = Literal[
    "idle",      # systems healthy and connected; nothing anomalous in flight
    "collect",   # telemetry gathered on the monitored Dell systems
    "transmit",  # Secure Connect Gateway sends it one-way to Dell's cloud
    "ingest",    # cloud ingests + normalizes across the fleet
    "analyze",   # ML engine scores health, detects anomalies, forecasts
    "detect",    # a risk crosses threshold — health score drops
    "surface",   # the insight appears in the CloudIQ / AIOps UI
    "assist",    # the AIOps Assistant explains it and recommends a fix
    "notify",    # notifications / ITSM / webhooks fire; a later collection rescoring
    # --- the "connected, no data" failure scenario (engine.simulate_scenario).
    # Additive: the happy path never enters these phases.
    "register",  # the system is onboarded in the portal; no score exists yet
    "handshake", # the gateway's connection test to Dell passes — "connected"
    "blocked",   # the telemetry upload is refused at the customer's own egress
    "starved",   # collection intervals pass and the cloud receives nothing
    "stale",     # the portal lists the system as not sending; still no score
    "repair",    # the admin unblocks the upload at the proxy, customer side
    "backfill",  # the waiting telemetry flows, one way, as always
    "resume",    # a first real Health Score, computed from delivered data
]

# What the Health Score readout is allowed to claim. "fresh" — computed from
# telemetry that actually arrived. "no-data" — nothing has arrived, so there is
# no score to show: CloudIQ draws a grey dash, never a green number.
ScoreState = Literal["fresh", "no-data"]


class Photo(CamelModel):
    """An illustration of the component; ``credit`` must always be rendered."""

    url: str
    caption: str
    credit: str


class PlatformRegion(CamelModel):
    """One functional block of the AIOps platform, placed in the diagram."""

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
    """The AIOps platform architecture diagram. ``width``/``height`` set the
    viewBox; the flow runs left (telemetry in) to right (insights & actions)."""

    id: str
    name: str
    vendor: str
    form_factor: str  # e.g. "Cloud-native SaaS" (kept for wire-shape parity)
    generation: str
    year: int
    width: float
    height: float
    regions: list[PlatformRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class PipelineState(CamelModel):
    """One step of the telemetry-to-insight pipeline; pure data the renderer
    consumes. Replaces the hardware twins' watts/fan telemetry with the
    signature CloudIQ metrics: pipeline progress and the Health Score."""

    step: int
    phase: PipelinePhase
    label: str
    description: str
    # Platform regions in the architecture diagram lit up at this step.
    active_regions: list[str]
    # Pipeline progress, 0 → 100, monotonic.
    progress_percent: int = Field(ge=0, le=100)
    # The CloudIQ Health Score (0–100): 100 when healthy, drops when a risk is
    # detected, recovers once a later collection shows the issue cleared.
    health_score: int = Field(ge=0, le=100)
    # Telemetry data points processed so far across the fleet (illustrative).
    data_points: int = 0
    # Illustrative pipeline latency in seconds (not measured timing).
    elapsed_seconds: int
    # UI dwell ticks; the ML analyze stage gets the most.
    cycle_cost: int = 1
    # --- additive fields for failure scenarios; the defaults are the happy
    # path's truth, so its trace is unchanged in every original field.
    # Regions that are failing at this step (drawn in the error colour).
    failed_regions: list[str] = Field(default_factory=list)
    # Whether ``health_score`` may be shown at all (see ScoreState).
    score_state: ScoreState = "fresh"
    # Minutes the cloud has gone without telemetry from the system (illustrative).
    minutes_without_data: int = Field(default=0, ge=0)
    # Telemetry collected on the system but not yet delivered (illustrative).
    backlog_points: int = Field(default=0, ge=0)


class PipelineResponse(CamelModel):
    trace: list[PipelineState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Additive; the trace is unchanged.
    viz: Viz | None = None
    # Which trace this is: "healthy" (the default) or a failure scenario id.
    scenario: str = "healthy"
    # Data points one five-minute collection gathers (illustrative): the unit
    # the map's waiting pile is drawn in (DCI-350). The trace is unchanged.
    points_per_interval: int = Field(default=0, ge=0)


class ScenarioInfo(CamelModel):
    """One selectable trace. ``sources`` carries the research a failure
    scenario's behaviour is anchored to; the UI renders them."""

    id: str
    name: str
    summary: str
    # The pipeline page's opening paragraph and the counters panel's note while
    # this scenario plays. Backend data so they follow the reading level like
    # the step prose beside them.
    intro: str = ""
    note: str = ""
    # The counter the scenario exists for, as a PipelineState field name
    # (camelCase, as on the wire).
    hero_field: str
    phases: list[str]
    sources: list[SourceLink] = Field(default_factory=list)


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to AIOps; spell out
    # Dell/observability jargon (SCG, telemetry, health score, ...) on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str  # e.g. "Included with ProSupport and above"
    # Platform regions this capability maps to (ids from anatomy.py).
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


# --- capacity forecast (DCI-183): additive, beside the pipeline trace -------

CapacitySeriesId = Literal["capacity-forecast", "growth-step"]


class CapacityRequest(CamelModel):
    series: CapacitySeriesId = "capacity-forecast"
    lead_days: int = Field(default=45, ge=7, le=180)
    alpha: float = Field(default=0.05, ge=0.01, le=0.5)


class CapacityDay(CamelModel):
    day: int
    used_tb: float
    # Predictive percentiles of the days still to go; None is past the horizon.
    p10: float | None
    p50: float | None
    p90: float | None


class CapacityForecast(CamelModel):
    """The forecast on one day (``capacity.Forecast`` on the wire)."""

    day: int
    headroom_tb: float
    mu_hat: float
    sigma_hat: float
    window_days: int
    days_to_full_median: float | None
    days_to_full_p10: float | None
    days_to_full_p90: float | None
    plain_days_to_full: float | None
    p_full_within_lead: float
    order_now: bool
    regime_change_day: int | None


class CapacityRule(CamelModel):
    id: str
    label: str
    order_day: int | None  # on the drawn array
    run_out: float  # share of simulated arrays that filled first
    median_spare_days: float
    median_order_day: float | None


class CapacityOneDay(CamelModel):
    headroom_tb: float
    plain_days: float
    known: float
    n365: float
    n90: float
    n30: float


class CapacityResponse(CamelModel):
    series: CapacitySeriesId
    title: str
    intro: str
    lead_days: int
    alpha: float
    capacity_tb: float
    mu: float
    sigma: float
    mu_after: float | None
    step_day: int | None
    history_days: int
    fill_day: int
    alarm_day: int | None
    order_day: int | None
    days: list[CapacityDay]
    forecast: CapacityForecast
    rules: list[CapacityRule]
    paths: int
    one_day: list[CapacityOneDay]
    alpha_note: str
    cusum_note: str
    honesty: str


class AlarmRequest(CamelModel):
    """The reader's fleet and rule (TI-049). Every field is an estimate."""

    systems: int = Field(default=500, ge=1, le=10_000)
    metrics: int = Field(default=10, ge=1, le=200)
    sigma: float = Field(default=3.0, ge=1.5, le=6.0)
    persist: int = Field(default=3, ge=1, le=12)
    rho: float = Field(default=0.0, ge=0.0, le=0.95)
    cycle: float = Field(default=0.0, ge=0.0, le=6.0)
    shift: float = Field(default=2.0, ge=0.5, le=6.0)
    spike: float = Field(default=5.0, ge=1.0, le=10.0)


class AlarmPersistRow(CamelModel):
    persist: int
    flags_per_day: float
    alarms_per_day: float
    shift_delay_minutes: float
    spike_delay_minutes: float
    one_sample_spike_caught: float | None  # worked for independent samples only


class AlarmSigmaRow(CamelModel):
    sigma: float
    flags_per_day: float
    shift_delay_minutes: float


class AlarmRhoRow(CamelModel):
    rho: float
    flags_per_day_single: float  # persist = 1
    flags_per_day: float  # at the chosen persistence


class AlarmCycle(CamelModel):
    flat_flags_per_day: float
    seasonal_flags_per_day: float
    fitted_half_width: float  # a flat band whose sigma is fitted on the whole day
    fitted_flat_flags_per_day: float


class AlarmMarks(CamelModel):
    outside: list[int]
    flagged: list[int]


class AlarmResponse(CamelModel):
    systems: int
    metrics: int
    sigma: float
    persist: int
    rho: float
    cycle: float
    shift: float
    spike: float
    interval_seconds: int
    samples_per_day: int
    tail_probability: float
    flags_per_day: float
    alarms_per_day: float
    persist_rows: list[AlarmPersistRow]
    sigma_rows: list[AlarmSigmaRow]
    rho_rows: list[AlarmRhoRow]
    cycle_case: AlarmCycle | None
    series: list[float]  # one value a sample, in noise sigmas
    load: list[float]  # the daily swing under it
    spike_slot: int
    shift_slot: int
    flat_marks: AlarmMarks
    seasonal_marks: AlarmMarks
    heading: str
    intro: str
    count_note: str
    persist_note: str
    rho_note: str
    cycle_note: str
    delay_note: str
    honesty: str
    dell_note: str
    source: SourceLink
