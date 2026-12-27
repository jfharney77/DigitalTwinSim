"""Data models for the Dell PowerScale H710 and A310 twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, filePool, readMbps, pathChanges ...),
so the React frontend consumes responses directly.

The twin's one idea: **a tier is the computer in front of the disks, not the
disks.** Dell's product pages give the H710 (hybrid) and the A310 (archive)
the same chassis: four nodes, sixty 3.5-inch hard drives, fifteen per node.
What differs is the node: sixteen cores and 192 GB against eight cores and
96 GB. One file is followed through a OneFS cluster of three node pools. A
SmartPools file pool policy moves it from pool to pool as it cools, its path
never changes, and its read rate falls at each move for a reason the state
names (``read_limiter``).

Two counters carry the argument. ``path_changes`` is 0 on every step, and
``moves_done`` climbs to 3: the file changed hardware three times and was
never anywhere else in the directory tree.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "namespace",     # the one file system, spanning every pool
    "pool",          # a node pool: nodes of one kind
    "cpu",           # the processors of a pool's nodes
    "media",         # the drives of a pool's nodes
    "cache",         # the cache SSDs of the hard-disk nodes
    "metrics",       # a pool's three read ceilings
    "interconnect",  # the back-end network between nodes
    "policy",        # the SmartPools file pool policy and its job
]

NodeKind = Literal["flash", "h710", "a310"]
Limiter = Literal["disk", "cpu", "network"]

# One file's life on the cluster, in order.
FilePhase = Literal[
    "ingest",      # the file is written and lands in the flash pool
    "age-flash",   # thirty days pass; reads fall
    "policy-h",    # the SmartPools job moves it to the H710 pool
    "age-hybrid",  # months pass with no read
    "policy-a",    # the job moves it to the A310 pool
    "recall",      # a read burst; the file is read where it is
    "steady",      # the job moves it back to the H710 pool; same path
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class ClusterRegion(CamelModel):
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


class Constant(CamelModel):
    """One number the read-rate model uses, with its unit and where it came
    from. ``estimated`` constants are illustrative and the UI says so."""

    id: str
    value: float
    unit: str
    source: str
    estimated: bool
    blurb: str


class Pool(CamelModel):
    """A node pool: nodes of one kind, and the three ceilings on a sequential
    read striped across all of them. Hardware counts are from Dell's product
    pages; the rates are the model's (``engine.pool_ceilings``)."""

    id: NodeKind
    kind: NodeKind
    name: str            # "H710 pool"
    platform: str        # "PowerScale H710"
    nodes: int = Field(ge=1)
    drives_per_node: int = Field(ge=1)
    drive_kind: str      # "3.5-inch HDD" | "NVMe SSD"
    drive_tb: float = Field(gt=0)
    cores_per_node: int = Field(ge=1)
    memory_gb: int = Field(ge=1)
    front_end_ports: int = Field(ge=1)
    front_end_gbps: int = Field(ge=1)
    cpu_label: str       # the page's own words for the processor
    # Derived by the engine, never typed in:
    drives: int
    raw_tb: float
    disk_ceiling_mbps: int
    cpu_ceiling_mbps: int
    network_ceiling_mbps: int
    read_mbps: int
    read_limiter: Limiter


class PolicyRule(CamelModel):
    """One file pool policy rule. Rules are tried in order and the first that
    matches wins."""

    order: int
    name: str
    matches: str     # the criterion, in words
    target: NodeKind


class SweepPool(CamelModel):
    pool_id: NodeKind
    read_mbps: int
    read_limiter: Limiter


class SweepRow(CamelModel):
    """The three pools' binding ceilings at one value of the per-core
    constant. The row whose ``is_default`` is true is what the trace uses."""

    mbps_per_core: int
    is_default: bool
    pools: list[SweepPool]


class ClusterAnatomy(CamelModel):
    """The cluster map. ``width``/``height`` set the viewBox.

    ``pools`` rides with the map because the renderer draws each pool's disk
    count and its three ceiling bars from it: numbers on the drawing come
    from the backend, never from frontend constants.
    """

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[ClusterRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None
    pools: list[Pool] = Field(default_factory=list)


class FileState(CamelModel):
    """One step in the file's life; pure data the renderer consumes.

    ``path_changes`` is the field this twin exists for. With a separate
    archive system it would climb with every move (``cf_path_changes``).
    Here it is 0 on every step, because a node pool is not a place in the
    directory tree.
    """

    step: int
    phase: FilePhase
    label: str
    description: str
    # Region ids in the cluster map lit up at this step.
    active_regions: list[str]
    # Days since the file was written. The clock of this trace.
    elapsed_days: int = Field(ge=0)
    # UI dwell ticks; the long stage is the months on the hybrid pool.
    cycle_cost: int = 1
    file_path: str
    file_size_gb: int = Field(ge=1)
    # The node pool holding the file's blocks.
    file_pool: NodeKind
    # True on a step where the SmartPools job moved the file.
    moved: bool = False
    # Exists to be 0. The file's path never changes.
    path_changes: int = Field(ge=0)
    # The same count if each tier were a separate system with its own
    # namespace: one new path per move.
    cf_path_changes: int = Field(ge=0)
    # Policy moves so far.
    moves_done: int = Field(ge=0)
    days_since_access: int = Field(ge=0)
    reads_per_day: int = Field(ge=0)
    # The three ceilings of the pool the file is on, and the least of them.
    disk_ceiling_mbps: int
    cpu_ceiling_mbps: int
    network_ceiling_mbps: int
    read_mbps: int
    read_limiter: Limiter
    # Seconds to read the whole file at ``read_mbps``.
    read_seconds: float
    # Used capacity by pool, and their sum (which a move never changes).
    flash_used_tb: float
    h710_used_tb: float
    a310_used_tb: float
    used_tb: float
    # Raw capacity of the whole cluster: the three pools' raw, summed.
    cluster_raw_tb: float


class AccessTimeState(FileState):
    """A step of the ``atime-off`` scenario. The two extra fields exist only
    here, so the default trace keeps its shape."""

    # What the policy is told: days since the access time the cluster holds.
    recorded_days_since_access: int = Field(ge=0)
    # What happened: days since the file was really last read.
    true_days_since_access: int = Field(ge=0)


class ScenarioInfo(CamelModel):
    """One what-if of ``/api/namespace``. The two rates and pools are the last
    step of each run, not authored."""

    id: str
    title: str
    summary: str
    final_pool: NodeKind
    final_read_mbps: int
    tracking_on_pool: NodeKind
    tracking_on_read_mbps: int


class NamespaceResponse(CamelModel):
    trace: list[FileState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Additive; the trace is unchanged.
    viz: Viz | None = None
    pools: list[Pool] = Field(default_factory=list)
    policy: list[PolicyRule] = Field(default_factory=list)
    constants: list[Constant] = Field(default_factory=list)
    # The binding ceiling of each pool as the one illustrative constant
    # moves. Computed by the engine; the frontend only chooses a row.
    ceiling_sweep: list[SweepRow] = Field(default_factory=list)


class AccessTimeResponse(NamespaceResponse):
    """``NamespaceResponse`` for the scenario: the same keys, with the two
    access-time fields on every step."""

    trace: list[AccessTimeState]


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Cluster regions this category slots into (ids from anatomy.py).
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


# --- the policy as a bet (DCI-235, curve.py) ---------------------------------


class CurvePoint(CamelModel):
    day: int
    reads_per_day: float


class ReadPoint(CurvePoint):
    fitted: bool  # one of the two points both curves pass through


class MoveRow(CamelModel):
    """The cost of taking the file off flash on ``day``, to the horizon."""

    day: int
    reads_per_day: float
    reads_left: float
    wait_h710_hours: float
    wait_a310_hours: float


class ReadCurve(CamelModel):
    kind: Literal["exponential", "longtail"]
    name: str
    scale_days: float
    daily_until: float    # day the rate falls to one read a day
    monthly_until: float  # ... and to one read in thirty days
    archive_day: int | None  # about when the archive rule fires; None: never
    wait_hours: float        # extra waiting under the whole policy
    quiet_probability: float  # chance of the trace's own quiet stretch
    moves: list[MoveRow]
    points: list[CurvePoint]


class PolicyBet(CamelModel):
    young_days: int
    cold_days: int
    horizon_days: int
    last_read_day: int
    read_seconds: dict[str, float]
    trace_points: list[ReadPoint]
    curves: list[ReadCurve]


# --- fan tones and the write rate (DCI-323, vibration.py) ---------------------


class VibrationInput(CamelModel):
    """One number the vibration model uses. ``sourced`` is true only for a
    figure read from the page ``basis`` names; everything else is an
    estimate and the UI says so."""

    id: str
    label: str
    value: float
    unit: str
    basis: str
    sourced: bool


class VibrationRow(CamelModel):
    fan_rpm: int
    blade_pass_hz: float
    accel_rad_per_s_sq: float  # rotational acceleration at the drive
    residual_nm: float         # off-track amplitude the servo leaves
    residual_over_write_limit: float
    write_fraction: float      # of the bench rate
    read_fraction: float
    write_ceiling_mbps: float  # the H710 pool's disk ceiling times write_fraction


class SkipChoice(CamelModel):
    """What a fan curve that skips the band does with one demanded speed."""

    drive_max_c: float
    # hold-low-hot: the far edge is past the fans' top speed, so the near
    # edge is held with the drives over the limit.
    choice: Literal["demanded", "hold-low", "jump-high", "hold-low-hot"]
    run_rpm: int
    drive_temp_c: float
    write_fraction: float
    write_ceiling_mbps: float
    fan_power_ratio: float  # against running the demanded speed


class DemandRow(VibrationRow):
    inlet_c: float  # the inlet temperature that demands this speed
    drive_temp_c: float
    choices: list[SkipChoice]


class VibrationOption(CamelModel):
    id: str
    name: str
    note: str


class VibrationResponse(CamelModel):
    drive: str
    drives: list[VibrationOption]
    forcing: float            # rad/s^2 at 6,000 rpm, before the carrier's gain peaks
    forcings: list[float]
    pool_name: str
    pool_drives: int
    bench_mbps_per_drive: float
    bench_ceiling_mbps: float
    floor: float              # the fraction that defines the band
    band_low_rpm: int | None  # None: writes never fall below the floor
    band_high_rpm: int | None
    band_power_ratio: float | None  # fan power at the high edge over the low
    worst: VibrationRow
    peak_accel_rms_rad_per_s_sq: float  # the worst tone, as an RMS figure
    sweep: list[VibrationRow]
    demands: list[DemandRow]
    drive_max_options: list[float]
    fan_max_rpm: int
    revolution_ms: float
    feed_forward_gain: float
    inputs: list[VibrationInput]


# --- drive health and the SmartFail choice (DCI-268, drivehealth.py) ----------


class HealthAnchor(CamelModel):
    """One input. ``sourced`` only for a figure read from the page ``basis``
    names; the rest are estimates."""

    id: str
    label: str
    value: float
    unit: str
    basis: str
    sourced: bool


class PolicyRow(CamelModel):
    """Events per chassis per year, with the fleet settled under the policy."""

    id: Literal["wait", "growth", "any-flag"]
    name: str
    unplanned: float
    retirements: float
    needless: float  # retirements of drives that would have reached end of life


class DriveDecision(CamelModel):
    drive: str
    node: int
    bay: int
    batch: str
    state: Literal["F", "G"]
    fail_probability: float  # of failing before end of life
    threshold: float
    decision: Literal["watch", "retire", "smartfailing"]
    reason: str


class DriveDay(CamelModel):
    day: int
    # One letter per drive, node 1 bay 1 first: H clean, F flagged, G growing,
    # S SmartFail running, R replaced.
    states: str
    alarm: bool
    batch_events: int
    running: str | None
    decisions: list[DriveDecision]


class HealthRun(CamelModel):
    """Everything that depends on the cost of an unplanned rebuild."""

    unplanned_cost: float  # u, in drives
    threshold: float
    costs: dict[str, float]  # policy id -> drives per chassis per year
    cheapest: str
    smartfails: list[str]
    days: list[DriveDay]


class ExposureRow(CamelModel):
    """Chance that two more drives fail inside one rebuild window."""

    window_hours: float
    largest_drive: bool
    per_failure: float
    per_year_waiting: float
    per_year_any_flag: float
    lot_of_fifteen: list[float]  # one per batch factor
    whole_chassis: list[float]


class DriveHealthResponse(CamelModel):
    afr: str
    afr_options: list[HealthAnchor]
    attributes: list[int]
    drives: int
    fail_if_flagged: float
    fail_if_clean: float
    odds_ratio: float
    yearly_rates: dict[str, float]
    fail_before_end_of_life: dict[str, float]
    policies: list[PolicyRow]
    crossovers: dict[str, float]
    rule_crossovers: dict[str, float]
    batch_bound: int
    batch_factors: list[float]
    suspect_batch: str
    suspect_node: int
    exposure: list[ExposureRow]
    unplanned_cost_default: float
    runs: list[HealthRun]
    anchors: list[HealthAnchor]


class BacktestRow(CamelModel):
    """One input or rate: what the twin assumes beside what one quarter of
    Backblaze's daily data shows."""

    id: str
    label: str
    unit: str
    assumed: float
    assumed_basis: str           # "Backblaze 2016" / "estimate" / "calibrated"
    measured: float
    note: str


class BacktestResponse(CamelModel):
    """DCI-268's backtest on Backblaze's Q3 2026 daily SMART data. Numbers
    and short labels, no reading level, like ``/api/drive-health``."""

    quarter: str
    first_day: str
    last_day: str
    drives: int
    drive_days: int
    failures: int
    size_tb: list[float]
    source: str
    data_file: str
    downloaded: str
    rows: list[BacktestRow]
    precision: dict[str, float]
    recall: dict[str, float]
    horizon_days: int
    lead_days: dict[str, float]
    flag_entries: int
    growth_entries: int
    fail_if_flagged: float
    fail_if_clean: float
    policies: list[PolicyRow]
    crossovers: dict[str, float]
    served_crossovers: dict[str, float]
    findings: list[str]
