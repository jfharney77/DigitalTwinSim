"""Data models for the PowerProtect Data Domain dedupe physics simulator.

Same conventions as every twin: snake_case in Python, camelCase over the
wire. Same trace pattern as the R760 thermal twin: ``POST /api/simulate``
takes a ``Scenario`` (appliance, dataset properties, schedule, timed
events) and returns the deterministic trace — one ``SimState`` per
simulated backup day. The frontend owns only the playback clock.

The one idea, and the reason this app exists apart from the narrative
DellPowerProtect twin: **the dedupe ratio is emergent, not configured.**
Nothing in the scenario sets a ratio. It falls out of the data's own
properties — daily change rate, retention length, entropy — the same way
the R760 twin's exhaust temperature falls out of watts and airflow.

Scope framing: this is an analytic model of chunk liveness, not a
hash-level simulation. Correct relationships and orders of magnitude;
every constant lives in ``constants.py`` with a source field.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel


# --- Constants (served to the UI so there is no second copy) -------------

class Constant(CamelModel):
    value: float
    unit: str
    source: str
    estimated: bool
    blurb: str


# --- Configuration ---------------------------------------------------------

ApplianceId = Literal["dd3410", "dd6410", "dd9910", "dd-all-flash"]


class CapacityTier(CamelModel):
    """One hardware configuration of an appliance whose capacity is sold as a
    licence on top of installed disks (DCI-052). ``active_tbu`` is the most a
    licence can unlock on this hardware."""

    label: str
    raw_tb: float
    active_tbu: float
    data_drives: int


class Appliance(CamelModel):
    """One Data Domain model — capacity, index RAM, and ingest headroom.
    Values come from constants.py-adjacent APPLIANCES data with the same
    honesty rule (sources cited, estimates flagged)."""

    id: ApplianceId
    name: str
    usable_tb: float
    # RAM given to the fingerprint structures: the Summary Vector and the
    # segment cache share it (constants: filter_ram_fraction).
    index_ram_gb: float
    # What the lookups and the writes run on (DCI-053).
    data_drives: int
    drive_kind: Literal["hdd", "ssd"] = "hdd"
    # The ceiling on logical ingest: Dell's maximum with DD Boost.
    boost_max_tb_per_hr: float
    blurb: str
    source: str
    estimated: bool
    # Licensed capacity (DCI-052). Absent on appliances sold at one size.
    licence_step_tbu: float | None = None
    min_licence_tbu: float | None = None
    tiers: list[CapacityTier] | None = None
    default_tier: int | None = None


class Dataset(CamelModel):
    """The protected data's own properties — the inputs the ratio
    emerges from."""

    full_tb: float = Field(50, gt=0, le=2000, description="Logical size of one full backup")
    daily_change_pct: float = Field(2.0, ge=0, le=100)
    entropy_pct: float = Field(30, ge=0, le=100, description="0 text-like, 100 encrypted/random")


class Schedule(CamelModel):
    retention_days: int = Field(30, ge=1, le=3650, description="Generations kept")


EventAction = Literal[
    "set-change-rate",        # value = %/day
    "set-entropy",            # value = 0–100
    "enable-host-encryption",  # source encrypts before backup — fresh session keys daily
    "disable-host-encryption",
    "ransomware-start",       # value = % of dataset newly encrypted per day
    "ransomware-stop",
    "add-licence",            # value = TBu to add, rounded up to the licence step
    "add-shelf",              # value = lead time in days until the shelf arrives
]


class SimEvent(CamelModel):
    """A timed intervention, in sim-days — deterministic so the engine
    stays pure and the trace reproducible."""

    at_day: int = Field(ge=0)
    action: EventAction
    value: float | None = None


class Scenario(CamelModel):
    appliance: ApplianceId = "dd9910"
    dataset: Dataset = Dataset()
    schedule: Schedule = Schedule()
    duration_days: int = Field(90, ge=2, le=730)
    events: list[SimEvent] = Field(default_factory=list)
    # Licensed capacity (DCI-052); read only on an appliance that has tiers.
    # Left out, the appliance's default hardware is installed and fully
    # licensed.
    licensed_tbu: float | None = Field(None, gt=0, le=4096)
    installed_tier: int | None = Field(None, ge=0, le=5)


# --- Validation rules -------------------------------------------------------

RuleLevel = Literal["ok", "warning", "error"]


class Validation(CamelModel):
    rule_id: str
    level: RuleLevel
    message: str
    source: str


# --- Simulation output ------------------------------------------------------

class SimState(CamelModel):
    """One backup day; pure data the renderer consumes."""

    day: int
    generations_retained: int
    # The capacity ledger — the identity the tests assert:
    # dedupe_ratio == logical_tb / physical_tb, every day.
    logical_tb: float
    physical_tb: float
    dedupe_ratio: float
    todays_logical_tb: float
    todays_novel_physical_tb: float
    gc_reclaimed_tb: float
    # Today's stream, stage by stage (DCI-051): logical bytes that matched
    # nothing already stored (after dedupe, before compression), and the
    # physical bytes that moved from the current image into history.
    todays_unique_logical_tb: float = 0.0
    todays_stranded_tb: float = 0.0
    capacity_used_pct: float
    # Licensed capacity (DCI-052): what capacity_used_pct is measured against,
    # the most the installed disks could be licensed to, and how full that
    # is. None on an appliance sold at one size.
    licensed_tbu: float | None = None
    installed_ceiling_tbu: float | None = None
    ceiling_used_pct: float | None = None
    # Capacity-side detection: the pre-disturbance straight line projected
    # forward (0 until something disturbs the estate), and whether physical
    # has left it by more than the notice margin yet.
    capacity_trend_tb: float = 0.0
    capacity_noticed: bool = False
    # The entropy instrument — the smoke alarm.
    stream_entropy_pct: float
    entropy_alarm: bool
    host_encrypted: bool
    ransomware_active: bool
    encrypted_fraction_pct: float
    # The fingerprint index (DCI-053). index_gb is the size of the full
    # index, which lives on disk; RAM holds the Summary Vector and the cache.
    unique_chunks_m: float
    index_gb: float
    # Incremental backups since the full the image descends from.
    chain_depth: int = 0
    lpc_miss_rate: float = 0.0          # cache misses per duplicate chunk
    filter_bits_per_chunk: float = 0.0  # Summary Vector bits / unique chunks
    filter_fpr: float = 0.0             # its false-positive rate
    io_per_chunk: float = 0.0           # random disk reads per incoming chunk
    # The three ceilings on logical ingest, GB/s; None where a ceiling does
    # not exist today (no lookup reaches disk, nothing novel to write).
    disk_ceiling_gbps: float | None = None
    write_ceiling_gbps: float | None = None
    cpu_ceiling_gbps: float = 0.0
    ingest_limit: Literal["idle", "disk", "write", "cpu"] = "idle"
    ingest_gbps: float                  # novel physical bytes written per second
    logical_ingest_gbps: float          # the lowest ceiling
    backup_window_hours: float
    # Restoring the whole of tonight's backup (TI-091). Modelled, not a Dell
    # figure: GB/s of logical data, the hours for all of it, the disks' own
    # ceiling before the DD Boost cap, and the logical MB one container read
    # hands back. All 0 (disk ceiling None) before the first backup.
    restore_gbps: float = 0.0
    restore_hours: float = 0.0
    restore_disk_gbps: float | None = None
    restore_mb_per_read: float = 0.0
    # Region id → activity 0..1, keys pinned to the anatomy in tests.
    region_load: dict[str, float]


class LogEntry(CamelModel):
    day: int
    severity: Literal["info", "warning", "critical"]
    message: str


class Summary(CamelModel):
    final_ratio: float
    final_logical_tb: float
    final_physical_tb: float
    peak_stream_entropy_pct: float
    alarm_day: int          # -1 if the alarm never fired
    capacity_full_day: int  # -1 if the store never filled
    capacity_notice_day: int = -1  # -1 if physical never left its trend
    final_capacity_used_pct: float
    peak_backup_window_hours: float = 0.0
    worst_restore_hours: float = 0.0    # modelled (TI-091)
    # What the appliance's index RAM buys (DCI-053): the Summary Vector's
    # size and the number of containers the segment cache holds.
    summary_vector_gb: float = 0.0
    lpc_containers: float = 0.0


class SimResponse(CamelModel):
    validations: list[Validation]
    trace: list[SimState]
    log: list[LogEntry]
    summary: Summary


# --- Pipeline map (the "anatomy": stream → chunk → index → store) ----------

RegionKind = Literal["source", "transport", "chunk", "index", "store", "clean"]


class PipelineRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str


class PipelineMap(CamelModel):
    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[PipelineRegion]
    overview: str
    sources: list[dict[str, str]] = Field(default_factory=list)


# --- Presets & teaching layer ----------------------------------------------

class DatasetPreset(CamelModel):
    id: str
    name: str
    blurb: str
    appliance: ApplianceId
    dataset: Dataset
    schedule: Schedule


class GuidedScenario(CamelModel):
    """A scripted walkthrough: sets the scenario, narrates what to watch,
    ends with a question the user can verify by experiment."""

    id: str
    title: str
    narration: list[str]
    question: str
    scenario: Scenario


class Explain(CamelModel):
    """Explain-mode content: the arithmetic behind a readout, with
    placeholders the frontend substitutes with live values."""

    id: str
    title: str
    equation: str
    inputs: list[str]
    explanation: str
