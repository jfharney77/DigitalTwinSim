"""Data models for the PowerVault ME5 storage physics simulator.

Same conventions as every twin: snake_case in Python, camelCase over the
wire. Same pattern as the R760 thermal simulator: ``POST /api/simulate``
takes a ``Scenario`` (array configuration, workload dials, timed events)
and returns the deterministic trace; the frontend owns only the playback
clock.

Scope framing: this is the suite's *first* storage sim on purpose — the
ME5 is Dell's entry SAN, and its physics is classic RAID with nothing
else in the way. No dedupe on the array, and no tiering or snapshots in the model: drive
mechanics, RAID write penalties, dual controllers, and the rebuild
window. Correct relationships and orders of magnitude, not a benchmark.
Every constant lives in ``constants.py`` with a source field.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import Field, model_serializer

from twinkit.models import CamelModel, camel


# --- Constants (served to the UI so there is no second copy) -------------

class Constant(CamelModel):
    value: float
    unit: str
    source: str
    estimated: bool
    blurb: str


# --- Configuration ---------------------------------------------------------

ArrayModel = Literal["ME5012", "ME5024"]
DriveType = Literal["hdd-7.2k", "hdd-10k", "ssd"]
RaidLevel = Literal["1", "5", "6", "10", "adapt"]
# ADAPT stripe width: k data chunks + 2 parity chunks (Dell: 8+2 or 16+2).
AdaptWidth = Literal[8, 16]
HostInterface = Literal["iSCSI", "SAS", "FC"]

# Populated-slot ceilings per enclosure model (base enclosure only — the
# real ME5 chains expansion shelves; one shelf is enough for the physics).
MODEL_MAX_DRIVES: dict[str, int] = {"ME5012": 12, "ME5024": 24}

DRIVE_TB_OPTIONS = [2, 4, 8, 12, 16, 20]

# RAID write penalty: how many physical disk I/Os one host write costs.
# This is arithmetic, not an estimate: mirrors write twice; RAID 5 must
# read old data + old parity, then write new data + new parity (4); RAID 6
# does the same against two parities (6).
WRITE_PENALTY: dict[str, int] = {"1": 2, "10": 2, "5": 4, "6": 6, "adapt": 6}
# ADAPT (DCI-089) is dual-parity erasure coding, so a small random write
# updates one data chunk and two parity chunks: the RAID 6 arithmetic, ×6.

# Concurrent drive failures a healthy group survives. RAID 10's true answer
# is "1 guaranteed, more if you're lucky about which mirror" — the engine
# deliberately models the unlucky case and says so in the log.
FAILURE_TOLERANCE: dict[str, int] = {"1": 1, "10": 1, "5": 1, "6": 2, "adapt": 2}

# ADAPT's spare capacity: Dell's default target is "the sum of the largest
# two disks" in the group (ME5 Administrator's Guide, "ADAPT"). The twin's
# drives are all one size, so it is two drives' worth.
ADAPT_SPARE_DRIVES = 2


class ArrayConfig(CamelModel):
    model: ArrayModel = "ME5024"
    drive_type: DriveType = "hdd-10k"
    drive_count: int = Field(24, ge=2, le=24)   # populated slots
    drive_tb: int = 2                            # one of DRIVE_TB_OPTIONS
                                                 # (10k SAS tops out at 2.4 TB)
    raid_level: RaidLevel = "6"
    spares: int = Field(1, ge=0, le=4)           # global hot spares
    controllers: int = Field(2, ge=1, le=2)
    host_interface: HostInterface = "iSCSI"
    # ADAPT (DCI-089): stripe width k of k+2, ignored by the other levels.
    adapt_width: AdaptWidth = 8
    # Quick rebuild (DCI-089): the share of the group's capacity that holds
    # user data. A rebuild reconstructs only the allocated stripes first, so
    # the window scales with it. Dell's guide says quick rebuild applies to
    # every RAID level of a virtual disk group; the twin treats its one group
    # as virtual. 100 is a full pool, and every trace from before reads 100.
    allocated_pct: int = Field(100, ge=1, le=100)
    # SSD read cache (DCI-094). 0 means none. One or two SSDs in their own
    # read-cache disk group, which takes enclosure slots but adds no capacity.
    read_cache_tb: float = Field(0.0, ge=0, le=16)
    read_cache_ssds: int = Field(1, ge=1, le=2)
    # How many read-cache disk groups this pool asks for. Dell allows one; the
    # field exists so the rule can be stated and checked.
    read_cache_groups: int = Field(1, ge=1, le=4)
    # Zipf skew of read popularity over the hot volume's 4 MiB pages
    # (0.8 broad, 1.0 typical, 1.2 hot set), and the size of that volume.
    read_skew_alpha: float = Field(1.0, ge=0.0, le=2.0)
    hot_volume_tb: float = Field(20.0, gt=0, le=2000)
    # Queue depth per drive (DCI-278): how many commands the controller lets
    # each 7.2k drive hold so it can pick the nearest. None (the default) is
    # the twin's pinned 80 IOPS and 10 ms; a number switches a 7.2k array to
    # the drive model in app/queuedepth.py. Ignored, with a warning, on the
    # 10k drive and SSDs. Left out of the wire form when None, so every
    # served scenario from before is byte-identical.
    queue_depth: int | None = Field(None, ge=1, le=32)

    @model_serializer(mode="wrap")
    def _omit_unset_queue_depth(self, handler: Any) -> Any:
        out = handler(self)
        if isinstance(out, dict) and self.queue_depth is None:
            out.pop("queueDepth", None)
            out.pop("queue_depth", None)
        return out


class Workload(CamelModel):
    """Host offered load. ``offered_kiops`` is what the hosts are asking
    for; the array serves what its drives and controllers can carry."""

    offered_kiops: float = Field(2.0, ge=0, le=500)
    read_pct: int = Field(70, ge=0, le=100)
    block_kb: int = Field(8, ge=1, le=1024)


EventAction = Literal[
    "set-workload",       # swap the workload dials mid-run
    "fail-drive",         # index into populated slots
    "replace-drive",      # insert a fresh drive into a failed slot
    "fail-controller",    # one controller drops
    "restore-controller",
    "set-offered",        # value = kIOPS
]


class SimEvent(CamelModel):
    """A timed intervention — clicks on the array become deterministic
    events so the engine stays pure and every run is reproducible."""

    at_min: int = Field(ge=0)
    action: EventAction
    index: int | None = None
    value: float | None = None
    workload: Workload | None = None


class Scenario(CamelModel):
    config: ArrayConfig = ArrayConfig()
    workload: Workload = Workload()
    duration_min: int = Field(720, ge=10, le=200000)
    tick_minutes: int = Field(1, ge=1, le=120)   # storage time is long; rebuilds are days
    events: list[SimEvent] = Field(default_factory=list)


# --- Validation rules ------------------------------------------------------

RuleLevel = Literal["ok", "warning", "error"]


class Validation(CamelModel):
    rule_id: str
    level: RuleLevel
    message: str
    source: str


# --- Simulation output -----------------------------------------------------

class SimState(CamelModel):
    """One sim tick (t in sim-minutes); pure data the renderer consumes."""

    t: int
    online: bool
    # Service.
    offered_kiops: float
    served_read_kiops: float
    served_write_kiops: float
    served_kiops: float
    throughput_mbps: float
    latency_ms: float          # read and write latency, mixed by read share
    # The disk-side ledger — the IOPS-balance identity asserted in tests:
    # backend_disk_kiops == reads×read_cost + writes×write_penalty.
    backend_disk_kiops: float
    read_cost: float           # 1.0 healthy; >1 while degraded (reconstruct reads)
    write_penalty: int
    disk_util_pct: float
    saturated: bool
    # Hardware.
    controllers_alive: int
    drives_serving: int
    drives_failed: int
    spares_left: int
    degraded: bool
    rebuilding: bool
    rebuild_pct: float
    rebuild_hours_remaining: float
    risk_index: float          # 0–100 second-failure exposure, illustrative
    # Capacity ledger — raw = usable + protection overhead + spares, exact.
    raw_tb: float
    usable_tb: float
    overhead_tb: float
    spare_tb: float
    # Region id → state string for the enclosure drawing. Keys must exist
    # in the anatomy (asserted in tests). States: ok | failed | rebuilding
    # | spare | empty | offline | degraded.
    region_states: dict[str, str]
    # The running rebuild, as region ids (DCI-046). ``rebuild_target`` is the
    # drive being written; ``rebuild_replaces`` is the slot the lost member
    # sat in (the same id when a fresh drive rebuilds in place); and
    # ``rebuild_reads`` is every drive the rebuild reads, in slot order:
    # all surviving members for RAID 5 and 6, the one mirror partner for
    # RAID 1 and 10. None / empty whenever no rebuild is running.
    rebuild_target: str | None = None
    rebuild_replaces: str | None = None
    rebuild_reads: list[str] = Field(default_factory=list)
    # ADAPT (DCI-089): the rebuild writes into spare space on every survivor
    # instead of onto one drive, so ``rebuild_target`` is None and this is
    # True. ``spare_space_drives`` is the spare capacity left, in drives.
    rebuild_distributed: bool = False
    spare_space_drives: float | None = None
    # SSD read cache (DCI-094). All zero with no cache. ``cache_read_kiops``
    # is the reads the SSDs answered, so the IOPS balance reads
    # backend = (reads − cache reads) × read_cost + writes × penalty.
    cache_hit_ratio: float = 0.0
    cache_warm_pct: float = 0.0
    cache_promote_mbps: float = 0.0
    cache_read_kiops: float = 0.0
    # Read and write latency (TI-141); None while the array is offline.
    # With two controllers a write is acknowledged from mirrored cache
    # ("write-back") until that cache fills; with one, every write waits for
    # the drives ("write-through"). ``cache_dirty_pct`` is how full of
    # not-yet-written data the write cache is.
    read_latency_ms: float | None = None
    write_latency_ms: float | None = None
    write_cache_mode: Literal["write-back", "write-through"] | None = None
    cache_dirty_pct: float = 0.0


class LogEntry(CamelModel):
    t: int
    severity: Literal["info", "warning", "critical"]
    message: str


class DurabilityOption(CamelModel):
    """The same drives and group size at another RAID level, for comparison."""

    raid_level: RaidLevel
    usable_tb: float
    mttdl_years: float
    mttdl_years_no_ure: float
    p_loss_5y: float = camel("pLoss5y")


class Durability(CamelModel):
    """What the Markov model in ``twinkit/durability.py`` says about this build
    (DCI-008). A property of the configuration, not of the run: it does not
    change from tick to tick. Every figure is the model's illustration, not
    a Dell durability figure; ``MODEL.md`` lists what it leaves out.

    Two MTTDL figures bracket the answer. ``mttdl_years`` treats the drive
    datasheet's unrecoverable-read-error ceiling as the real rate, which is
    pessimistic; ``mttdl_years_no_ure`` ignores unreadable sectors, which is
    optimistic."""

    raid_level: RaidLevel
    members: int
    afr_pct: float                  # annualized drive failure rate used
    bits_per_error: float           # one unreadable sector per this many bits
    repair_hours: float             # mean time from failure to redundancy back
    waits_for_drive: bool           # no hot spare: repair includes the wait
    drives_read: int                # drives an unprotected rebuild must read
    p_ure_per_rebuild: float        # chance that read hits an unreadable sector
    mttdl_years: float
    mttdl_years_no_ure: float
    mttdl_years_correlated: float   # failures `correlated_factor` times likelier mid-rebuild
    correlated_factor: float
    p_loss_1y: float = camel("pLoss1y")
    p_loss_5y: float = camel("pLoss5y")
    p_loss_1y_no_ure: float = camel("pLoss1yNoUre")
    p_loss_5y_no_ure: float = camel("pLoss5yNoUre")
    ure_share: float                # share of losses that are the URE path
    dominant: Literal["ure", "failure"]
    dominant_text: str              # the dominant loss path, in words
    alternatives: list[DurabilityOption] = Field(default_factory=list)


class Summary(CamelModel):
    peak_served_kiops: float
    peak_latency_ms: float
    steady_served_kiops: float
    rebuild_hours_total: float
    data_lost: bool
    offline_reason: str = ""
    usable_tb: float
    # None only for a group the durability model cannot describe (too few
    # members for its RAID level, or an odd mirror count).
    durability: Durability | None = None
    # DCI-089: the rebuild window at this build and at the traditional
    # rebuild onto one spare, both unloaded; None unless the level is ADAPT.
    adapt: "AdaptSummary | None" = None
    # DCI-094: hit ratio against cache size for this skew; None with no cache.
    read_cache: "ReadCacheSummary | None" = None


class AdaptSummary(CamelModel):
    """ADAPT's rebuild arithmetic for this build, unloaded (DCI-089).

    ``rate_mbps`` is (survivors × per-drive rate) ÷ (k + 1): each lost chunk
    costs k reads and one write, spread over every surviving drive. The
    per-drive rate is the twin's rebuild constant, an estimate; the ratio
    ``speedup`` is the robust part."""

    width: int
    survivors: int
    per_drive_mbps: float
    rate_mbps: float
    allocated_pct: int
    window_hours: float
    traditional_hours: float
    speedup: float


class ReadCachePoint(CamelModel):
    cache_tb: float
    hit_ratio: float


class ReadCacheSummary(CamelModel):
    """The read cache at full warmth and the curve it sits on (DCI-094)."""

    cache_tb: float
    alpha: float
    hot_volume_tb: float
    pages: int
    hot_pages: int
    hit_ratio: float
    fill_hours: float
    page_mib: float
    promote_mbps: float
    curve: list[ReadCachePoint]


Summary.model_rebuild()


class SimResponse(CamelModel):
    validations: list[Validation]
    trace: list[SimState]
    log: list[LogEntry]
    summary: Summary


# --- Enclosure map ---------------------------------------------------------

RegionKind = Literal["drive", "controller", "power", "cache"]


class ArrayRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str


class ArrayMap(CamelModel):
    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[ArrayRegion]
    overview: str
    sources: list[dict[str, str]] = Field(default_factory=list)


# --- Presets & teaching layer ----------------------------------------------

class ConfigPreset(CamelModel):
    id: str
    name: str
    blurb: str
    config: ArrayConfig


class WorkloadPreset(CamelModel):
    id: str
    name: str
    workload: Workload


class GuidedScenario(CamelModel):
    """A scripted walkthrough: sets the scenario, narrates what to watch,
    and ends with a question the user can verify by experiment."""

    id: str
    title: str
    narration: list[str]
    question: str
    scenario: Scenario


class Explain(CamelModel):
    """Explain-mode content: the equation behind a readout, with
    placeholders the frontend substitutes with live values."""

    id: str
    title: str
    equation: str
    inputs: list[str]
    explanation: str
