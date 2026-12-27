"""Data models for the Dell PERC H975i (PERC 13) RAID controller twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, acknowledgedWritesLost, packJoules,
...), so the React frontend can consume responses directly.

Alias gotcha (see CLAUDE.md): the hero counter and every field whose
camelCase could be guessed two ways carries an explicit ``camel(...)`` alias,
so a change to the alias generator cannot silently rename it. Checked by hand
against ``frontend/src/types.ts``.

The subject is a subsystem, not a chassis, and the trace is the life of one
burst of writes through a power cut. The hero counter
``acknowledgedWritesLost`` exists to be 0: every write the controller has
told the host is done is, on every step, on the drives, in the cache memory,
or preserved in the controller's flash.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "host",        # the server's processor and operating system: where writes come from
    "management",  # iDRAC, the server's management controller: reports the pack's health
    "power",       # the server's power rail feeding the controller
    "link",        # the PCIe link between the host and the controller
    "roc",         # the RAID-on-chip: the controller's processor
    "cache",       # the controller's cache memory (DRAM): fast and volatile
    "flash",       # on-board flash: slow to write, keeps data with no power
    "energy",      # the energy pack (a supercapacitor): pays for the save
    "backplane",   # the drive backplane the controller attaches to
    "drive",       # the NVMe drives of the array
]

# The life of the writes, in order. Phases never regress.
WritePhase = Literal[
    "charge",      # power on; the pack is below its threshold, so write-through
    "armed",       # the pack holds enough for a save: write-back is allowed
    "write",       # a burst of writes arrives and lands in cache memory
    "ack",         # the controller tells the host "done", from cache
    "parity",      # parity is computed and the flush to the drives begins
    "cut",         # server power fails with the flush half done
    "save",        # on stored energy alone, the cache is copied to flash
    "dark",        # nothing is powered; the flash holds the writes
    "restore",     # power returns; the preserved cache is found and read back
    "flush",       # the preserved writes are written to the drives
    "consistent",  # every acknowledged write is on the drives; parity agrees
    # Failure scenarios only (app/scenarios.py); the default trace has none.
    "deadcard",    # power returns and the controller does not start
    "replace",     # a different card is fitted; its flash is empty
    "import",      # the drives' configuration is imported; the array is online
    "check",       # a consistency check makes parity agree with the data
]

# What the controller does with a write before saying "done".
CachePolicy = Literal["write-through", "write-back", "off"]

# What is keeping the controller's electronics alive.
ControllerSource = Literal["server", "pack", "none"]

# The three ways to face the same power cut (the contrast table).
PolicyCase = Literal["write-back-protected", "write-through", "write-back-unprotected"]


class Photo(CamelModel):
    """An image; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class ControllerRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    # Which part of the picture the region belongs to: "server", "link",
    # "controller" or "drives". The renderer outlines the controller from
    # this field.
    zone: str = "controller"
    photo: Photo | None = None


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class ControllerAnatomy(CamelModel):
    """The block map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[ControllerRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class WriteState(CamelModel):
    """One moment in the life of the writes; pure data the renderer consumes."""

    step: int
    phase: WritePhase
    label: str
    description: str
    # Region ids on the map lit at this step.
    active_regions: list[str]

    # Is the server's power rail up, and what is running the controller.
    server_power: bool = camel("serverPower")
    controller_source: ControllerSource = camel("controllerSource")
    cache_policy: CachePolicy = camel("cachePolicy")

    # The energy pack. ``pack_armed`` is true when it holds at least the
    # energy a worst-case save needs, with margin: the condition for
    # write-back.
    pack_joules: float = camel("packJoules", ge=0)
    pack_percent: float = camel("packPercent", ge=0, le=100)
    pack_armed: bool = camel("packArmed")

    # The ledger, in whole writes. Closed on every step:
    #   acknowledged == on_drives + in_cache + in_flash + lost
    writes_pending: int = camel("writesPending", ge=0)
    writes_acknowledged: int = camel("writesAcknowledged", ge=0)
    writes_on_drives: int = camel("writesOnDrives", ge=0)
    writes_in_cache: int = camel("writesInCache", ge=0)
    writes_in_flash: int = camel("writesInFlash", ge=0)
    # Writes that were in flight when power failed and had not been
    # acknowledged. The host was never told they were done; losing them
    # breaks no promise.
    unacked_writes_dropped: int = camel("unackedWritesDropped", ge=0)
    # The hero counter: acknowledged writes that are nowhere. Exists to be 0.
    acknowledged_writes_lost: int = camel("acknowledgedWritesLost", ge=0)

    # Acknowledged data held only by the controller (cache or flash), in MiB.
    exposed_mb: float = camel("exposedMb", ge=0)
    # How far the cache-to-flash save has got, 0 to 100.
    save_percent: float = camel("savePercent", ge=0, le=100)
    # Time from a write's arrival to its acknowledgement at this step, in
    # microseconds; None on steps where nothing is acknowledged.
    ack_latency_us: float | None = camel("ackLatencyUs", default=None)

    # Illustrative clock, milliseconds since power-on.
    elapsed_ms: int = camel("elapsedMs", ge=0)
    # UI dwell ticks; the honest cost of the promise gets the most.
    cycle_cost: int = 1


class PolicyOutcome(CamelModel):
    """The same writes and the same power cut under one cache policy."""

    case: PolicyCase
    label: str
    pack_joules_at_cut: float = camel("packJoulesAtCut")
    ack_latency_us: float = camel("ackLatencyUs")
    writes_acknowledged: int = camel("writesAcknowledged")
    exposed_at_cut: int = camel("exposedAtCut")
    acknowledged_writes_lost: int = camel("acknowledgedWritesLost")
    basis: str


class EnergyBudget(CamelModel):
    """The arithmetic behind "the pack holds enough", all in one place."""

    cache_gb: float = camel("cacheGb")
    flash_write_mb_per_s: float = camel("flashWriteMbPerS")
    save_seconds: float = camel("saveSeconds")
    save_watts: float = camel("saveWatts")
    save_joules: float = camel("saveJoules")
    pack_new_joules: float = camel("packNewJoules")
    pack_aged_joules: float = camel("packAgedJoules")
    arm_threshold_joules: float = camel("armThresholdJoules")
    margin_new: float = camel("marginNew")
    margin_aged: float = camel("marginAged")
    basis: str


class WriteResponse(CamelModel):
    trace: list[WriteState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; carries no numbers.
    viz: Viz | None = None
    write_kib: int = camel("writeKib")
    energy: EnergyBudget
    policies: list[PolicyOutcome]
    intro_title: str = ""
    intro: str = ""


class ScenarioInfo(CamelModel):
    """One failure scenario of ``/api/write``. The counts are the last step
    of that scenario's own run, not authored."""

    id: str
    title: str
    summary: str
    writes_on_drives: int = camel("writesOnDrives", ge=0)
    acknowledged_writes_lost: int = camel("acknowledgedWritesLost", ge=0)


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


# --- The energy pack's life (app/pack.py, DCI-363) -------------------------


class PackCell(CamelModel):
    """One calibration of the pack model. Every number is an estimate or a
    reading of a cell maker's datasheet, never Dell's; ``basis`` says which,
    keyed by the field's wire name."""

    id: str
    label: str
    c0_f: float = camel("c0F")
    esr0_mohm: float = camel("esr0Mohm")
    v_rated: float = camel("vRated")
    cells_in_series: int = camel("cellsInSeries")
    v_min_stack: float = camel("vMinStack")
    efficiency: float
    save_watts: float = camel("saveWatts")
    ref_temp_c: float = camel("refTempC")
    tau_eol_h: float = camel("tauEolH")
    temp_doubling_c: float = camel("tempDoublingC")
    volt_doubling_v: float = camel("voltDoublingV")
    fade_at_eol: float = camel("fadeAtEol")
    esr_growth_at_eol: float = camel("esrGrowthAtEol")
    basis: dict[str, str]


class PackAge(CamelModel):
    """The pack at one learn cycle."""

    years: float
    fade_fraction: float = camel("fadeFraction")
    capacitance_f: float = camel("capacitanceF")
    esr_mohm: float = camel("esrMohm")
    charge_v_per_cell: float = camel("chargeVPerCell")
    usable_j: float = camel("usableJ")
    arm_j: float = camel("armJ")
    write_back: bool = camel("writeBack")


class PackLifeRow(CamelModel):
    """Years of write-back under one policy at one pack temperature."""

    policy: str
    policy_label: str = camel("policyLabel")
    pack_c: float = camel("packC")
    guard: float
    years_of_write_back: float = camel("yearsOfWriteBack")
    final_charge_v: float = camel("finalChargeV")
    # True when write-back was still on at the end of the horizon, so the
    # figure is a floor and the UI prints it with a plus sign.
    beyond_horizon: bool = camel("beyondHorizon")


class PackUsableRow(CamelModel):
    charge_v_per_cell: float = camel("chargeVPerCell")
    usable_j: float = camel("usableJ")
    # The same pack with no internal resistance (the spec's Lemma 1).
    ideal_j: float = camel("idealJ")
    write_back: bool = camel("writeBack")


class PackBestFixed(CamelModel):
    pack_c: float = camel("packC")
    guard: float
    charge_v_per_cell: float = camel("chargeVPerCell")
    years: float


class PackGuardRow(CamelModel):
    guard: float
    least_charge_new_v: float = camel("leastChargeNewV")
    years_of_write_back: float = camel("yearsOfWriteBack")
    beats_best_fixed: bool = camel("beatsBestFixed")


class PackTwinCheck(CamelModel):
    """The trace's two flat pack figures beside what the model gives."""

    trace_new_j: float = camel("traceNewJ")
    model_new_j: float = camel("modelNewJ")
    trace_aged_fraction: float = camel("traceAgedFraction")
    model_eol_fraction: float = camel("modelEolFraction")
    trace_aged_j: float = camel("traceAgedJ")
    pack_c: float = camel("packC")
    # When a pack held at full charge is down to the trace's aged figure.
    years_to_trace_aged: float = camel("yearsToTraceAged")


class PackForecast(CamelModel):
    """A replacement date projected from the first learn cycles."""

    id: str
    label: str
    pack_c: float = camel("packC")
    measured_years: float = camel("measuredYears")
    # What the model's own constants predict with no measurement.
    nameplate_years: float = camel("nameplateYears")
    # What a fit to the measured capacitance and resistance predicts.
    fitted_years: float = camel("fittedYears")
    # What the simulated pack actually did.
    actual_years: float = camel("actualYears")


class PackCalibration(CamelModel):
    cell: PackCell
    rows: list[PackLifeRow]
    note: str


class PackLifeResponse(CamelModel):
    title: str
    intro: str
    basis: str
    arm_j: float = camel("armJ")
    guard: float
    learn_days: int = camel("learnDays")
    horizon_years: float = camel("horizonYears")
    # Where learnDays, guard and horizonYears come from, keyed by wire name.
    policy_basis: dict[str, str] = camel("policyBasis")
    cell: PackCell
    usable_new: list[PackUsableRow] = camel("usableNew")
    least_charge_new_v: float = camel("leastChargeNewV")
    rows: list[PackLifeRow]
    best_fixed: PackBestFixed = camel("bestFixed")
    best_fixed_same_guard: PackBestFixed = camel("bestFixedSameGuard")
    guard_rows: list[PackGuardRow] = camel("guardRows")
    break_even_guard: float = camel("breakEvenGuard")
    trajectory: list[PackAge]
    twin_check: PackTwinCheck = camel("twinCheck")
    forecasts: list[PackForecast]
    alternative: PackCalibration
    notes: list[str]
