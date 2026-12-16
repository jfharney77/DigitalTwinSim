"""Data models for the storage-platforms simulator (physics_specs/02).

One shared Archetype-B engine — workload generator, M/M/1-style
queueing knee, capacity arithmetic (raw → usable → effective), rebuild
dynamics — parameterized into six product personalities: PowerStore,
PowerMax, PowerScale, ObjectScale, PowerFlex, and the Exascale
meta-simulator that partitions one rack's node pool among the others.

The clock: one tick = **one sim-hour** (storage stories happen over
rebuild-hours and capacity-months, not seconds); the frontend still owns
playback. Conventions as everywhere: camelCase wire, pure engine,
constants with sources.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_serializer

from twinkit.models import CamelModel


class Constant(CamelModel):
    value: float
    unit: str
    source: str
    estimated: bool
    blurb: str


# --- Configuration --------------------------------------------------------

Product = Literal[
    "powerstore", "powermax", "powerscale", "objectscale", "powerflex",
    "exascale",
]
# "qlc" (DCI-087): NVMe flash at four bits per cell. Treated as NVMe
# everywhere (latency, ceilings) except the wear model's rated cycles.
DriveClass = Literal["nvme", "ssd", "hdd", "qlc"]
Protection = Literal["raid5", "raid6", "mirror", "ec8+2", "ec16+4"]
Srdf = Literal["off", "sync", "async"]


class StorageConfig(CamelModel):
    product: Product = "powerstore"
    units: int = Field(2, ge=1, le=100)       # appliances / node pairs / nodes
    # Up to 93 only for a PowerStore 3200Q (product "powerstore", drive
    # class "qlc"); validation refuses more than 24 anywhere else.
    drives_per_unit: int = Field(12, ge=2, le=93)
    drive_tb: float = Field(15.36, ge=1, le=61.44)
    drive_class: DriveClass = "nvme"
    protection: Protection = "ec8+2"
    # PowerFlex: the network is the array.
    nic_gbps: int = Field(25, ge=10, le=100)
    # PowerMax replication.
    srdf: Srdf = "off"
    distance_km: int = Field(0, ge=0, le=1000)
    # ObjectScale.
    small_objects: bool = False               # small-object metadata tax
    immutable: bool = False                   # object lock / versioning
    # Exascale partition of the node pool (units must cover the sum).
    lightning_units: int = Field(0, ge=0)
    file_units: int = Field(0, ge=0)
    object_units: int = Field(0, ge=0)
    block_units: int = Field(0, ge=0)


class Workload(CamelModel):
    """The workload generator's dials (spec 02)."""

    iops_demand_k: int = Field(100, ge=0, le=20000)
    block_kb: int = Field(8, ge=4, le=1024)
    read_pct: int = Field(70, ge=0, le=100)
    sequential_pct: int = Field(20, ge=0, le=100)
    working_set_fit_pct: int = Field(60, ge=0, le=100)  # → cache-hit rate
    ingest_tb_day: float = Field(2.0, ge=0, le=500)
    snapshots_per_day: int = Field(0, ge=0, le=48)
    reduction_ratio: float = Field(3.0, ge=1.0, le=10.0)  # dedupe+compress
    # TI-142: requests the application keeps outstanding (closed loop). 0 is
    # the open-loop demand dial above, and is left off the wire so every
    # earlier answer is unchanged. When positive, iops_demand_k is not used.
    outstanding: int = Field(0, ge=0, le=10000)

    @model_serializer(mode="wrap")
    def _drop_open_loop(self, handler):  # type: ignore[no-untyped-def]
        data = handler(self)
        if not self.outstanding:
            data.pop("outstanding", None)
        return data


EventAction = Literal[
    "set-workload",
    "fail-drive",
    "fail-controller",    # PowerStore: one of the pair; PowerMax: a director
    "fail-node",          # scale-out products
    "add-nodes",          # value: how many (PowerFlex elasticity)
    "attempt-delete",     # ObjectScale immutability demo
    "write-burst",        # value: ×multiplier on write demand for 6 h
]


class SimEvent(CamelModel):
    at_h: int = Field(ge=0)
    action: EventAction
    value: float | None = None
    workload: Workload | None = None


class FlashSettings(CamelModel):
    """Turns the flash write-amplification model on for a scenario
    (``spec_flash_wear.md``). Both dials default to the constants
    ``flash_overprovision`` and ``flash_pe_cycles``; both are estimates,
    which is why they are dials."""

    overprovision_pct: float | None = Field(None, ge=0, le=50)
    pe_cycles: int | None = Field(None, ge=500, le=100000)


class Scenario(CamelModel):
    config: StorageConfig = StorageConfig()
    workload: Workload = Workload()
    duration_h: int = Field(168, ge=6, le=2160)   # a week by default
    events: list[SimEvent] = Field(default_factory=list)
    # None: fill does not move the ceiling and no wear is reported, which is
    # how every scenario behaved before the model existed.
    flash: FlashSettings | None = None
    # How p99 is computed (DCI-070). "fixed": 3 x the mean, as before.
    # "pk": from the queue (tail.py), with the service-time variability c²
    # below, or the product's constant when it is None.
    queue_tail: Literal["fixed", "pk"] = "fixed"
    service_scv: float | None = Field(None, ge=0, le=1)


RuleLevel = Literal["ok", "warning", "error"]


class Validation(CamelModel):
    rule_id: str
    level: RuleLevel
    message: str
    source: str


# --- Simulation output ----------------------------------------------------

class SimState(CamelModel):
    t_h: int
    online: bool
    # Capacity ledger (raw → usable → effective is asserted in tests).
    raw_tb: float
    usable_tb: float
    effective_tb: float
    used_tb: float
    snapshot_tb: float
    used_pct: float
    reduction_ratio: float
    capacity_alert: Literal["none", "80", "90", "95"]
    # Performance.
    iops_capacity_k: float
    iops_delivered_k: float
    iops_demand_k: float
    throughput_gbs: float
    latency_ms: float
    p99_ms: float
    utilization_pct: float
    cache_hit_pct: float
    saturated: bool
    # Resilience.
    units_online: int
    rebuilding: bool
    rebuild_pct: float
    rebuild_hours_left: float
    exposure: bool            # rebuild window: one more failure loses data
    last_rebuild_h: float = 0.0   # length of the last finished rebuild, fractional hours
    # Replication (PowerMax).
    srdf_latency_ms: float
    rpo_seconds: float
    # Exascale meta-view: per-pool utilization.
    pool_util_pct: dict[str, float]
    gpu_idle_due_to_data_pct: float
    region_load: dict[str, float]   # map coloring, 0–100
    # Flash write amplification and wear (spec_flash_wear.md). Neutral unless
    # the scenario sets ``flash`` and the pool is flash: an HDD pool reports
    # write amplification 1 and no wear.
    flash_model: bool = False          # the scenario asked for the model
    live_fraction: float = 0.0         # alpha: live data / physical flash
    write_amplification: float = 1.0   # flash pages programmed per host page
    write_cost_factor: float = 1.0     # g: write cost vs the reference fill
    ceiling_factor: float = 1.0        # ceiling vs the reference fill, this mix
    host_tb_day: float = 0.0           # delivered host writes
    flash_tb_day: float = 0.0          # host x protection x WA / reduction
    wear_pct_per_year: float = 0.0     # share of rated P/E cycles per year
    years_to_rated_wear: float | None = None   # None: nothing is being written
    wear_pct: float = 0.0              # rated cycles used so far in this run
    # The factors of latency_ms (DCI-086), so a drawing can put the curve
    # under the dot: latency_ms == service_ms * queue_factor * rebuild_factor
    # + added_ms on every online tick, to rounding. All zero while offline.
    service_ms: float = 0.0            # service time before queueing, ms
    queue_factor: float = 0.0          # 1 / (1 - min(rho, rho_clamp)); P-K under "pk" with c² < 1
    rebuild_factor: float = 0.0        # 1.6 during a rebuild or rebalance, else 1
    added_ms: float = 0.0              # SRDF round trip + failover blip, ms
    rho_clamp: float = 0.0             # where the engine stops the queue factor
    # Closed loop only (TI-142); both left off the wire otherwise.
    littles_n: float | None = None     # delivered x latency: requests in flight
    past_clamp: bool = False           # rho above rho_clamp, read off the unclamped curve

    @model_serializer(mode="wrap")
    def _drop_open_loop(self, handler):  # type: ignore[no-untyped-def]
        data = handler(self)
        if self.littles_n is None:
            for key in ("littles_n", "littlesN", "past_clamp", "pastClamp"):
                data.pop(key, None)
        return data


class LogEntry(CamelModel):
    t_h: int
    severity: Literal["info", "warning", "critical"]
    message: str


class Summary(CamelModel):
    peak_latency_ms: float
    steady_latency_ms: float
    min_delivered_ratio: float    # worst delivered/demand over the run
    hours_saturated: int
    rebuild_hours: float
    final_used_pct: float
    data_survived: bool
    # Flash model (neutral when the scenario leaves it off).
    peak_write_amplification: float = 1.0
    min_ceiling_factor: float = 1.0
    final_wear_pct: float = 0.0


class FlashCurvePoint(CamelModel):
    used_pct: float
    live_fraction: float
    write_amplification: float
    write_cost_factor: float


class FlashReadout(CamelModel):
    """What the flash panel draws that is not per-tick: the dials as the
    engine resolved them, their allowed ranges, the reference fill, the
    alert lines, and write amplification against fill for this scenario's
    over-provisioning. Built in ``main.py`` from the pure ``flash`` module."""

    enabled: bool
    flash_pool: bool                  # False for an HDD pool: model not applied
    overprovision_pct: float
    pe_cycles: int
    default_overprovision_pct: float
    default_pe_cycles: int
    overprovision_pct_range: list[float]
    pe_cycles_range: list[int]
    reference_used_pct: float
    wa_reference: float
    alert_used_pct: list[int]
    wa_log_thresholds: list[float]
    curve: list[FlashCurvePoint]
    estimated: list[str]              # which of the above are estimates


class SimResponse(CamelModel):
    validations: list[Validation]
    trace: list[SimState]
    log: list[LogEntry]
    summary: Summary
    flash: FlashReadout | None = None


# --- Product maps ----------------------------------------------------------

RegionKind = Literal[
    "controller", "media", "cache", "node", "network", "namespace",
    "replication", "pool", "client",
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


class ProductMap(CamelModel):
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
    config: StorageConfig


class WorkloadPreset(CamelModel):
    id: str
    name: str
    workload: Workload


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
