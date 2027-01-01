"""Data models for the fleet-operations simulator (physics_specs/04).

One Archetype-D fleet engine — sites × nodes, workload placement, N+1
HA math, deterministic MTBF faults, config drift, and the teaching
core: every operation costs **admin-hours**, and central automation vs
manual changes that cost by an order of magnitude. Five product
personalities: VxRail (lifecycle bundle), Dell Private Cloud (stack
pluralism + catalog), APEX (pure Archetype-F economics), NativeEdge /
Distributed Private Cloud (zero-touch at 10–1,000 sites), and
Automation Studio (the pipeline integrator, built last).

Tick = one sim-day. Faults are deterministic (a fault every N
node-days, rotating around the fleet) — no randomness, per the suite's
purity rule.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, SerializerFunctionWrapHandler, model_serializer, model_validator

from twinkit.models import CamelModel


class Constant(CamelModel):
    value: float
    unit: str
    source: str
    estimated: bool
    blurb: str


# --- Configuration --------------------------------------------------------

Product = Literal["vxrail", "privatecloud", "apex", "nativeedge", "automationstudio"]
OpsMode = Literal["manual", "automated"]
DemandCurve = Literal["steady", "seasonal", "spiky"]
SiteClass = Literal["factory", "store", "clinic"]


RolloutMode = Literal["all-at-once", "constant-rate", "stages", "optimal"]


class RolloutStage(CamelModel):
    nodes: int = Field(ge=1, le=16000)          # cumulative nodes on the release
    soak_d: float = Field(ge=0, le=60)         # days to watch before widening


class RolloutPolicy(CamelModel):
    """How a release reaches the fleet (DCI-083). The default is today's
    single wave: every existing trace is unchanged."""
    mode: RolloutMode = "all-at-once"
    stages: list[RolloutStage] = Field(default_factory=list)
    stop_on_symptom: bool = True
    detection_delay_d: float = Field(0.0, ge=0, le=7)
    # "optimal" and "constant-rate": the rollout's length; None = the time
    # the team needs to patch the whole fleet at its daily hour budget.
    duration_d: float | None = Field(None, gt=0, le=60)
    stage_count: int = Field(5, ge=1, le=12)    # "optimal": stages before "all"
    # Patching speed is bounded by admin hours (patch h/node, h/day). Off
    # only to show the instant-patching optimum the formulas assume.
    respect_patch_budget: bool = True


class ReleaseRisk(CamelModel):
    """A bad release's symptom law. Every number here is illustrative."""
    p_bad: float = Field(0.05, ge=0, le=1)
    hazard_per_node_day: float = Field(0.05, gt=0, le=10)
    hazard_shape: float | None = Field(None, ge=0.2, le=1000)  # None = known; else Gamma shape


_ROLLOUT_DEFAULT = RolloutPolicy().model_dump(by_alias=True)
_RISK_DEFAULT = ReleaseRisk().model_dump(by_alias=True)


class FleetConfig(CamelModel):
    product: Product = "vxrail"
    sites: int = Field(1, ge=1, le=1000)
    nodes_per_site: int = Field(4, ge=1, le=16)
    ops_mode: OpsMode = "automated"
    # VxRail.
    ftt: int = Field(1, ge=1, le=2)          # failures to tolerate (vSAN policy)
    # Private Cloud.
    stacks: int = Field(1, ge=1, le=2)       # e.g. vSphere + OpenShift
    catalog: bool = True                     # catalog deploys vs artisanal
    # APEX economics.
    committed_vms: int = Field(100, ge=10, le=5000)
    buffer_pct: int = Field(20, ge=0, le=100)
    demand_curve: DemandCurve = "steady"
    # NativeEdge.
    site_class: SiteClass = "store"
    two_node_ha: bool = True
    wan_reliable: bool = True
    # Automation Studio.
    test_gate: bool = True
    # DCI-083: staged rollout of a release (a bad-change event's release).
    rollout: RolloutPolicy = RolloutPolicy()

    @model_serializer(mode="wrap")
    def _omit_default_rollout(self, handler: SerializerFunctionWrapHandler):
        data = handler(self)
        for k in ("rollout",):
            if k in data and data[k] in (_ROLLOUT_DEFAULT, RolloutPolicy().model_dump()):
                del data[k]
        return data


class Workload(CamelModel):
    vms_per_site: int = Field(20, ge=1, le=1000)
    growth_pct_month: int = Field(3, ge=0, le=50)
    vm_size_capacity: int = Field(10, ge=1, le=100)  # VMs one node can host


EventAction = Literal[
    "deploy-sites",      # value: how many new sites
    "node-fault",        # force one now (on top of the MTBF schedule)
    "cluster-update",    # the monthly patch, on demand
    "bad-change",        # Automation Studio's gate demo
    "wan-outage",        # value: days (NativeEdge disconnected operation)
    "demand-spike",      # value: ×multiplier for 30 days (APEX)
]


class SimEvent(CamelModel):
    at_d: int = Field(ge=0)
    action: EventAction
    value: float | None = None

    @model_validator(mode="after")
    def _at_least_one_site(self):
        if self.action == "deploy-sites" and self.value is not None and not self.value >= 1:
            raise ValueError("deploy-sites takes a value of 1 or more")
        return self


class Scenario(CamelModel):
    config: FleetConfig = FleetConfig()
    workload: Workload = Workload()
    duration_d: int = Field(180, ge=10, le=730)
    events: list[SimEvent] = Field(default_factory=list)
    release: ReleaseRisk = ReleaseRisk()

    @model_serializer(mode="wrap")
    def _omit_default_release(self, handler: SerializerFunctionWrapHandler):
        data = handler(self)
        if data.get("release") in (_RISK_DEFAULT, ReleaseRisk().model_dump()):
            del data["release"]
        return data


RuleLevel = Literal["ok", "warning", "error"]


class Validation(CamelModel):
    rule_id: str
    level: RuleLevel
    message: str
    source: str


# --- Simulation output ----------------------------------------------------

class SimState(CamelModel):
    t_d: int
    # The teaching core: the admin-hours ledger.
    admin_hours_today: float
    admin_hours_cum: float
    admin_hours_per_month: float      # trailing-30-day rate
    # Fleet state.
    sites_deployed: int
    nodes_total: int
    nodes_healthy: int
    vms_running: int
    vms_demand: int
    capacity_vms: int
    headroom_pct: float
    exposure: bool                    # a failure now would lose service
    # Days exposed so far, per average site: whole days at one site; across
    # sites a day counts for the share of sites exposed on it.
    exposure_days_cum: int | float = 0
    # Sites exposed today; present only when the fleet has more than one.
    exposed_sites: int | None = None
    # Private Cloud: workload deployments charged to the ledger.
    workloads_deployed: int = 0
    deploy_hours_cum: float = 0.0
    # Software currency & drift.
    version_current_pct: float
    drift_count: int
    # Availability.
    outage_minutes_cum: float
    availability_pct: float
    truck_rolls: int
    faults_cum: int
    updating: bool
    # APEX economics.
    monthly_bill: float
    commitment_utilization_pct: float
    cost_per_vm_hour_asvc: float
    cost_per_vm_hour_capex: float
    region_load: dict[str, float]
    # DCI-083, staged rollouts of a bad release only (absent otherwise).
    rollout_nodes_on_release: float | None = None
    rollout_exposure_node_days: float | None = None
    rollout_posterior_bad_pct: float | None = None

    @model_serializer(mode="wrap")
    def _omit_rollout_series(self, handler: SerializerFunctionWrapHandler):
        return _omit_none(handler(self), _ROLLOUT_FIELDS + ("exposedSites", "exposed_sites"))


class LogEntry(CamelModel):
    t_d: int
    severity: Literal["info", "warning", "critical"]
    message: str


class Summary(CamelModel):
    admin_hours_total: float
    availability_pct: float
    outage_minutes: float
    truck_rolls: int
    faults: int
    exposure_days: int | float = 0    # per average site
    workloads_deployed: int = 0
    deploy_hours: float = 0.0
    final_version_current_pct: float
    total_bill: float
    mean_cost_per_vm_hour_asvc: float
    mean_cost_per_vm_hour_capex: float
    # DCI-083: nodes on the bad release when the rollout stopped, in this
    # trace (symptom at the median exposure) and in expectation.
    blast_radius_nodes: float | None = None
    blast_radius_expected: float | None = None

    @model_serializer(mode="wrap")
    def _omit_blast(self, handler: SerializerFunctionWrapHandler):
        return _omit_none(handler(self), _ROLLOUT_FIELDS)


_ROLLOUT_FIELDS = (
    "rolloutNodesOnRelease", "rolloutExposureNodeDays", "rolloutPosteriorBadPct",
    "blastRadiusNodes", "blastRadiusExpected",
    "rollout_nodes_on_release", "rollout_exposure_node_days", "rollout_posterior_bad_pct",
    "blast_radius_nodes", "blast_radius_expected",
)


def _omit_none(data: dict, keys: tuple[str, ...]) -> dict:
    for k in keys:
        if k in data and data[k] is None:
            del data[k]
    return data


class RolloutReport(CamelModel):
    """The bad release's plan beside the optimum for the same days (DCI-083).
    Paths are [[day, nodes on the release], ...] from the rollout's start."""
    plan_path: list[list[float]]
    optimum_path: list[list[float]]
    duration_d: float
    patch_window_d: float
    stop_d: float | None
    plan_blast_expected: float
    optimum_blast: float
    constant_rate_blast: float
    median_exposure_node_days: float
    budget_bound: bool


class SimResponse(CamelModel):
    validations: list[Validation]
    trace: list[SimState]
    log: list[LogEntry]
    summary: Summary
    rollout: RolloutReport | None = None

    @model_serializer(mode="wrap")
    def _omit_rollout(self, handler: SerializerFunctionWrapHandler):
        return _omit_none(handler(self), ("rollout",))


# --- Fleet maps ------------------------------------------------------------

RegionKind = Literal[
    "controlplane", "site", "node", "workload", "ops", "economics",
    "pipeline", "catalog", "wan",
]


class MapRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str


class FleetMap(CamelModel):
    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[MapRegion]
    overview: str
    sources: list[dict[str, str]] = Field(default_factory=list)


# --- Presets & teaching layer ---------------------------------------------

class ConfigPreset(CamelModel):
    id: str
    name: str
    blurb: str
    # V8: the canonical foil to run beside this preset (A/B compare).
    compare_preset_id: str | None = None
    config: FleetConfig


class WorkloadPreset(CamelModel):
    id: str
    name: str
    workload: Workload


class ScenarioVariant(CamelModel):
    """One build to run beside a guided scenario's own: the same
    workload, events and duration under a different config."""
    label: str
    config: FleetConfig


class GuidedScenario(CamelModel):
    id: str
    title: str
    narration: list[str]
    question: str
    scenario: Scenario
    # The first variant is the scenario as loaded; the UI runs them all
    # and tabulates the results beside the narration.
    variants: list[ScenarioVariant] = Field(default_factory=list)


class GlossaryTerm(CamelModel):
    term: str
    gloss: str


class Intro(CamelModel):
    """The page's opening paragraph and the instrument glossary — served
    so both follow the reading level like the rest of the teaching prose."""
    body: str
    glossary: list[GlossaryTerm]


class Explain(CamelModel):
    id: str
    title: str
    equation: str
    inputs: list[str]
    explanation: str
