"""Data models for the security & resilience simulator (physics_specs/05).

One Archetype-E timeline engine — sim-hours tick, backups per policy,
an abstract incident script, RPO/RTO as first-class instruments — with
four product personalities: PowerProtect (backup + Cyber Vault air
gap), Cyber Detect (the detection layer and its ROC knob), MDR (the
alert-queue operations game), and Fort Zero (the access-graph mode:
blast radius = reachable set).

**Hard scope boundary (spec 05, non-negotiable, test-enforced):** these
simulators teach *defensive architecture* — backup topology, detection
placement, recovery mechanics, zero-trust structure. The "attack" is an
abstract scripted event ("corruption begins at T, spreads at X GB/h")
with zero technique detail. No exploit content, no evasion, no
offensive realism. If a scenario can't be expressed as abstract
data-corruption rates and timestamps, it doesn't belong here.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_serializer, model_validator

from twinkit.models import CamelModel

from .restore import Job, problems

SCOPE_NOTE = (
    "These simulators teach defensive architecture only: backup "
    "topology, detection placement, recovery mechanics, zero-trust "
    "structure. The 'attack' is an abstract scripted event — a data-"
    "corruption rate and a timestamp. No exploit content, no technique "
    "detail, no offensive realism."
)


class Constant(CamelModel):
    value: float
    unit: str
    source: str
    estimated: bool
    blurb: str


# --- Configuration --------------------------------------------------------

Product = Literal["powerprotect", "cyberdetect", "mdr", "fortzero"]
ResponseModel = Literal["inhouse", "mdr"]
Architecture = Literal["perimeter", "zerotrust"]


RestoreOrder = Literal["as-planned", "largest-first", "shared"]
MAX_SYSTEMS = 12


class System(CamelModel):
    """One named part of the estate for the restore order (DCI-090).
    ``cost_per_h`` is the reader's input: a relative weight for an hour of
    this system being down, not money claimed for any business."""
    id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{0,31}$")
    name: str = Field(min_length=1, max_length=40)
    tb: float = Field(gt=0, le=2000)
    cost_per_h: float = Field(0, ge=0, le=1_000_000)   # units per hour down
    needs: list[str] = Field(default_factory=list)


class ResilienceConfig(CamelModel):
    product: Product = "powerprotect"
    # The estate.
    estate_tb: float = Field(200, ge=1, le=2000)
    change_gb_day: float = Field(500, ge=10, le=20000)
    # Backup policy (PowerProtect / Cyber Detect).
    backup_every_h: int = Field(24, ge=1, le=168)
    retention_copies: int = Field(14, ge=1, le=90)
    dedupe_ratio: float = Field(10, ge=1, le=40)
    vault: bool = True
    vault_sync_every_h: int = Field(24, ge=6, le=168)
    restore_gbps: float = Field(1.0, ge=0.1, le=10)
    # Detection (Cyber Detect).
    detection: bool = False
    sensitivity: int = Field(5, ge=1, le=10)   # higher = earlier + noisier
    # Response (MDR).
    response: ResponseModel = "inhouse"
    noise_alerts_day: int = Field(40, ge=0, le=500)
    inhouse_capacity_day: int = Field(60, ge=1, le=1000)
    # Fort Zero (access-graph mode).
    architecture: Architecture = "perimeter"
    assets: int = Field(60, ge=10, le=500)     # users+devices+apps+stores
    grants_per_user: int = Field(3, ge=1, le=20)
    microseg_segments: int = Field(1, ge=1, le=20)
    review_cadence_days: int = Field(0, ge=0, le=180)  # 0 = never
    # Restore order (DCI-090). None restores the estate as one block, as
    # before; sizes that do not fill the estate leave a zero-cost remainder.
    systems: list[System] | None = Field(None, max_length=MAX_SYSTEMS)
    restore_order: RestoreOrder = "as-planned"

    @model_validator(mode="after")
    def _systems_can_be_scheduled(self) -> "ResilienceConfig":
        if self.systems is not None:
            found = problems(
                [Job(s.id, s.tb, s.cost_per_h, tuple(s.needs)) for s in self.systems],
                self.estate_tb,
            )
            if found:
                raise ValueError("; ".join(found))
        return self

    @model_serializer(mode="wrap")
    def _one_block_reads_as_before(self, handler):
        """With no systems the two restore-order keys are left off the
        wire, so every answer that carries a config is byte-identical to
        what it was before the estate could be split."""
        data = handler(self)
        if self.systems is None:
            for key in ("systems", "restore_order", "restoreOrder"):
                data.pop(key, None)
        return data


EventAction = Literal[
    "incident",          # corruption begins; value = spread GB/h
    "slow-incident",     # low-and-slow corruption; value = spread GB/h
    "attempt-restore",   # start recovery from the best known point
    "contain",           # manual containment now (stops the spread)
    "compromise",        # Fort Zero: one identity marked hostile (abstract)
    "access-review",     # Fort Zero: prune stale grants now
]


class SimEvent(CamelModel):
    at_h: int = Field(ge=0)
    action: EventAction
    value: float | None = None


class Scenario(CamelModel):
    config: ResilienceConfig = ResilienceConfig()
    duration_h: int = Field(720, ge=24, le=2160)
    events: list[SimEvent] = Field(default_factory=list)


RuleLevel = Literal["ok", "warning", "error"]


class Validation(CamelModel):
    rule_id: str
    level: RuleLevel
    message: str
    source: str


# --- Simulation output ----------------------------------------------------

class CopyMark(CamelModel):
    """One retained copy as the map draws it (DCI-056): how old it is on
    this tick, and whether it is still clean."""
    age_h: int          # t_h - the hour the copy was taken, >= 0
    intact: bool


class SimState(CamelModel):
    t_h: int
    # The estate & the (abstract) damage.
    clean_tb: float
    corrupted_tb: float
    incident_active: bool
    contained: bool
    # Backups.
    backup_storage_tb: float
    repo_copies_intact: int
    vault_copies_intact: int
    last_clean_point_age_h: float     # the RPO gauge
    # The same two lists the counts above are taken from, copy by copy
    # (DCI-056). Oldest first; never longer than retention_copies.
    repo_shelf: list[CopyMark] = Field(default_factory=list)
    vault_shelf: list[CopyMark] = Field(default_factory=list)
    next_sync_in_h: int = -1          # hours to the next vault sync; 0 in the sync hour; -1 = no vault
    retention_copies: int = 0         # slots per shelf, for the drawing
    # A detector that has fired holds the gap shut until recovery, and a
    # sync hour with nothing newer than the vault's newest copy takes none.
    sync_suspended: bool = False
    vault_copied: bool = False        # a copy crossed the gap on this tick
    # Detection.
    corruption_score: float           # 0–100, what a scanner would read
    detected: bool
    detection_latency_h: float        # incident start → first alert (once known)
    false_alarms_cum: int
    investigation_hours_cum: float
    # Response (MDR).
    alerts_backlog: int
    time_to_contain_h: float          # once containment happens
    blast_radius_gb: float
    # Recovery.
    restoring: bool
    restore_progress_pct: float
    rto_hours: float                  # live estimate (or actual once done)
    # The RTO's two terms, kept apart: deciding, then moving bytes.
    decision_hours: float = 0.0
    transfer_hours: float = 0.0
    restore_stage: Literal["", "deciding", "moving"] = ""
    restore_failed: bool = False      # a restore was tried and nothing intact was left
    rpo_realised_h: float = -1.0      # clean-copy age when the restore was ordered; -1 = none yet
    outage_hours: float = 0.0         # incident onset → recovery (live, then frozen)
    peak_blast_gb: float = 0.0        # the most data ever corrupt; survives the restore
    recovered: bool
    failed_restores: int
    # Fort Zero.
    reachable_assets: int
    policy_checks_per_session: int
    stale_grants: int
    region_load: dict[str, float]
    # Share of the systems' hourly cost that is back and clean, 0-100
    # (DCI-090). Only present when the config splits the estate.
    recovered_weight_pct: float | None = None

    @model_serializer(mode="wrap")
    def _one_block_reads_as_before(self, handler):
        data = handler(self)
        if self.recovered_weight_pct is None:
            data.pop("recovered_weight_pct", None)
            data.pop("recoveredWeightPct", None)
        return data


class LogEntry(CamelModel):
    t_h: int
    severity: Literal["info", "warning", "critical"]
    message: str


class Summary(CamelModel):
    rpo_hours: float                  # data lost at recovery, as hours of change
    rto_hours: float
    blast_radius_gb: float
    detection_latency_h: float
    time_to_contain_h: float
    false_alarms: int
    data_recovered_tb: float
    recovery_succeeded: bool
    failed_restores: int
    peak_reachable_assets: int


PlanPolicy = Literal["one-block", "largest-first", "shared", "as-planned"]


class SystemTiming(CamelModel):
    """One system under the chosen restore order. Hours are counted from
    the restore order, decision hours included."""
    id: str
    name: str
    tb: float
    cost_per_h: float                 # the reader's input, units per hour down
    needs: list[str]
    pipe_hours: float                 # tb x 1000 / (GB/s x 3600)
    start_h: float
    back_at_h: float


class PolicyOutcome(CamelModel):
    policy: PlanPolicy
    weighted_downtime: float          # sum(cost_per_h x back_at_h), unit-hours
    back_at_h: dict[str, float]       # system id -> hours from the restore order


class RestorePlan(CamelModel):
    """The restore order's outcome, once per run and not per tick (DCI-090)."""
    policy: RestoreOrder
    ordered_at_h: int                 # the hour the restore was ordered; -1 = never
    move_starts_after_h: float        # restore order -> first byte of the pass that counts
    failed_first_attempt: bool        # a corrupt first restore pushed the schedule back
    total_cost_per_h: float           # the sum of the reader's weights
    weighted_downtime: float          # the chosen policy's, unit-hours
    last_back_at_h: float             # the same under every policy
    systems: list[SystemTiming]       # in the order they come back
    policies: list[PolicyOutcome]     # one block, then the three orders
    brute_force_checked: bool         # False above eight systems
    best_weighted_downtime: float | None = None
    best_order: list[str] = Field(default_factory=list)
    greedy_is_optimal: bool | None = None   # None when not checked
    weights_note: str


class SimResponse(CamelModel):
    validations: list[Validation]
    trace: list[SimState]
    log: list[LogEntry]
    summary: Summary
    restore_plan: RestorePlan | None = None   # only with config.systems set

    @model_serializer(mode="wrap")
    def _one_block_reads_as_before(self, handler):
        data = handler(self)
        if self.restore_plan is None:
            data.pop("restore_plan", None)
            data.pop("restorePlan", None)
        return data


# --- Maps -------------------------------------------------------------------

RegionKind = Literal[
    "estate", "backup", "gap", "vault", "analytics", "queue", "responder",
    "identity", "segment", "policy",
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


class ResilienceMap(CamelModel):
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
    config: ResilienceConfig


class GuidedScenario(CamelModel):
    id: str
    title: str
    narration: list[str]
    question: str
    scenario: Scenario


class Explain(CamelModel):
    id: str
    title: str
    equation: str
    inputs: list[str]
    explanation: str
