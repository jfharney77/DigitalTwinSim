"""Data models for the Dell Pro Rugged 14 digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, batteriesPresent, swapsCompleted,
powerInterruptions, leftBayWh, ...), so the React frontend can consume
responses directly.

Alias gotcha (see CLAUDE.md): the bays are named ``left`` and ``right``
rather than 1 and 2 on purpose, so no JSON key carries an embedded digit that
the alias generator could camelize in a surprising way. The three hero
counters are pinned with explicit aliases anyway.

The subject is a field *shift*, not a power-on: a semi-rugged laptop with two
battery bays on one power bus. Either pack can be pulled and replaced while
the other carries the whole load, so a shift longer than any battery is run
by swapping, with no shutdown and no charger. The hero counter
``powerInterruptions`` exists to be zero, and the engine computes it from the
pack ledger instead of declaring it.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_validator

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "battery",   # a battery bay; holds one 53.5 Wh 3-cell pack, or nothing
    "latch",     # the tool-free latch that releases a pack from its bay
    "bus",       # the shared system power bus both bays feed
    "selector",  # embedded controller + power path: which bay feeds the bus
    "charger",   # DC-in and the charger; never used in this trace
    "cpu",       # the Intel Core Ultra processor
    "memory",    # DDR5 SODIMM (RB14250) or LPCAMM2 (2026 refresh)
    "storage",   # the NVMe SSD
    "display",   # the 14-inch panel: 400 or 1,100 nits
    "radio",     # 5G modem, GNSS receiver, Wi-Fi
]

# The shift, in order. Phases never regress.
ShiftPhase = Literal[
    "seated",      # two charged packs in the bays, machine off
    "boot",        # power on; the first pack carries the boot
    "work",        # the morning's work, drawn from the first pack
    "handover",    # the first pack is low; the load moves to the second
    "pull",        # the low pack is pulled; one pack alone carries everything
    "insert",      # a charged spare is seated; two packs again
    "carry",       # the afternoon's work, drawn from the second pack
    "secondswap",  # the same swap again, on the other bay
    "end",         # the last stretch and the end of the shift
]

# Which bay is feeding the bus.
Bay = Literal["left", "right", "none"]


class Photo(CamelModel):
    """An image; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class BoardRegion(CamelModel):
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


class LaptopAnatomy(CamelModel):
    """The power map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[BoardRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class ShiftState(CamelModel):
    """One stretch of the shift; pure data the renderer consumes.

    Each state describes a stretch of time ``duration_seconds`` long that
    starts at ``elapsed_seconds``, drawing ``system_watts`` from the bus the
    whole time. Bay contents and charges are the values at the *end* of the
    stretch; ``left_bay_drawn_wh`` / ``right_bay_drawn_wh`` are what each bay
    supplied during it.
    """

    step: int
    phase: ShiftPhase
    label: str
    description: str
    # Region ids on the power map lit at this step.
    active_regions: list[str]
    # The hero counter: stretches in which the bus could not be fed. Computed
    # by the ledger; the shift exists to keep it at zero.
    power_interruptions: int = camel("powerInterruptions", ge=0)
    # Packs seated right now: 2, then 1 while a bay is open, then 2 again.
    batteries_present: int = camel("batteriesPresent", ge=0, le=2)
    # Spare packs seated so far.
    swaps_completed: int = camel("swapsCompleted", ge=0)
    # Which bay feeds the bus at the end of this stretch.
    supplying_bay: Bay
    # What sits in each bay (a pack letter), or None for an open bay.
    left_bay_pack: str | None
    right_bay_pack: str | None
    # Charge left in each bay's pack; 0 for an open bay.
    left_bay_wh: float
    right_bay_wh: float
    # Energy each bay supplied during this stretch.
    left_bay_drawn_wh: float
    right_bay_drawn_wh: float
    # Load the bus could not serve in this stretch (0 in the real shift).
    unserved_wh: float
    # The load, split by where it goes. Illustrative.
    compute_watts: float
    display_watts: float
    radio_watts: float
    system_watts: float
    # Energy delivered to the load since the shift began.
    delivered_wh_total: float
    # Runtime of the supplying pack alone at this draw: its Wh / system W.
    supplying_hours: float
    # When the stretch starts, and how long it lasts (illustrative).
    elapsed_seconds: int
    duration_seconds: int = Field(gt=0)
    # UI dwell ticks; the honest cost (one pack alone, bay open) gets most.
    cycle_cost: int = 1


class ShiftResponse(CamelModel):
    trace: list[ShiftState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Additive; the trace is unchanged.
    viz: Viz | None = None
    pack_wh_full: float
    installed_wh_at_start: float
    handover_wh: float
    intro_title: str = ""
    intro: str = ""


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


# --- Other builds (DCI-217) and the cold shift (DCI-218) -----------------------
# The default shift response above is left as it was: these are separate
# subclasses, served only when a build or the cold is asked for.


class BuildFact(CamelModel):
    """One per-build constant and where it came from."""

    label: str
    value: str
    provenance: Literal["Dell", "reported", "estimate", "illustrative"]
    url: str | None = None
    read: str | None = None


class BuildShiftState(ShiftState):
    # False on a stretch the bus could not fully feed.
    powered: bool = True


class BuildShiftResponse(CamelModel):
    trace: list[BuildShiftState]
    viz: Viz | None = None
    pack_wh_full: float
    installed_wh_at_start: float
    handover_wh: float
    intro_title: str = ""
    intro: str = ""
    model: str
    second_bay: str = camel("secondBay")
    panel_label: str
    # The second of the shift at which power was lost, or None.
    power_lost_at_seconds: int | None = None
    unserved_wh_total: float
    facts: list[BuildFact]


class ColdShiftState(ShiftState):
    """A stretch of the shift in freezing air: the same ledger plus the packs'
    temperatures and the most power each could give at the end of it."""

    left_bay_temp_c: float | None = camel("leftBayTempC")
    right_bay_temp_c: float | None = camel("rightBayTempC")
    left_bay_avail_w: float | None = camel("leftBayAvailW")
    right_bay_avail_w: float | None = camel("rightBayAvailW")
    left_bay_soc: float | None
    right_bay_soc: float | None
    powered: bool
    # Heat lost in each pack's own resistance during the stretch.
    left_bay_loss_wh: float = camel("leftBayLossWh")
    right_bay_loss_wh: float = camel("rightBayLossWh")
    # Seconds of this stretch the machine had no power.
    off_seconds: int
    # What would happen if a pack pulled during this stretch were plugged in
    # where it was pulled; empty when no pack was pulled.
    charge_note: str = ""


class ColdCase(CamelModel):
    """The same scenario under one guess about where the laptop's heat goes."""

    id: str
    label: str
    power_interruptions: int
    power_lost_at_seconds: int | None
    delivered_wh: float
    unserved_wh: float
    off_seconds: int


class ColdShiftResponse(CamelModel):
    trace: list[ColdShiftState]
    viz: Viz | None = None
    pack_wh_full: float
    installed_wh_at_start: float
    handover_wh: float
    intro_title: str = ""
    intro: str = ""
    model: str
    spare: str
    ambient_c: float
    spare_temp_c: float
    boot_watts: float
    boot_threshold_c: float
    outdoor_watts: float
    outdoor_threshold_c: float
    cases: list[ColdCase]
    caveats: list[str]
    provenance: list[BuildFact]


class ColdRuntime(CamelModel):
    ambient_c: float
    watts: float
    heat_share: float
    start_temp_c: float
    hours: float
    delivered_wh: float
    # "cutoff" or "collapse"
    limit: str


class ColdResistanceRow(CamelModel):
    temp_c: float
    resistance_ohm: float
    avail_full_w: float
    avail_half_w: float
    avail_fifth_w: float


class ColdSensitivityRow(CamelModel):
    ea_kj_per_mol: float
    r25_cell_mohm: float
    g_w_per_k: float
    mass_kg: float
    outdoor_threshold_c: float
    boot_threshold_c: float
    warm_spare_hours: float


class ColdCooling(CamelModel):
    watts: float
    threshold_c: float
    minutes: float


class ColdWarming(CamelModel):
    """A cold-soaked full pack warmed by carrying the cab load."""

    heat_share: float
    minutes_to_outdoor_watts: float | None
    most_watts: float


class ColdTables(CamelModel):
    capacity_ah: float
    time_constant_s: float
    resistance: list[ColdResistanceRow]
    cold_soak: list[ColdRuntime]
    warm_spare: list[ColdRuntime]
    cooling: list[ColdCooling]
    warming: list[ColdWarming]
    sensitivity: list[ColdSensitivityRow]


# --- The spare pool (TI-023) ----------------------------------------------------


class PoolRequest(CamelModel):
    """A crew and its charging arrangement. ``packs`` counts every pack owned,
    the two in each laptop included. A bay charges one pack at a time."""

    laptops: int = Field(3, ge=1, le=12)
    shifts: int = Field(3, ge=1, le=3)
    bays: int = Field(1, ge=1, le=8)
    packs: int = Field(10, ge=2, le=60)
    # Empty to full, hours. Dell: express charge in about two.
    charge_h: float = Field(2.0, ge=1.0, le=6.0)
    outdoor_w: float = Field(17.0, ge=4.0, le=40.0)
    cab_w: float = Field(8.5, ge=4.0, le=40.0)

    @model_validator(mode="after")
    def _every_laptop_is_filled(self) -> "PoolRequest":
        if self.packs < 2 * self.laptops:
            raise ValueError("packs must be at least two for every laptop")
        return self


class PoolPack(CamelModel):
    id: int
    where: Literal["laptop", "shelf", "queue", "bay"]
    # Laptop number or bay number, where that applies.
    holder: int | None = None
    percent: int


class PoolFrame(CamelModel):
    hour: int
    on_shift: bool
    packs: list[PoolPack]
    dark_laptops: list[int]


class PoolTracePull(CamelModel):
    """A pack the one-shift trace pulled, as the pool receives it."""

    pack: str
    at_seconds: int
    wh_left: float
    soc_percent: float


class PoolResponse(CamelModel):
    inputs: PoolRequest
    intro_title: str
    intro: str
    outcome: Literal["steady", "on_stock", "short"]
    verdict: str
    assumptions: list[str]
    days: int
    shift_hours: float
    shift_wh: float
    daily_wh: float
    full_packs_per_day: float
    bay_wh_per_day: float
    laptops_per_bay: float
    bay_bound: float
    bays_needed_at_least: int
    min_bays: int | None
    min_packs: int | None
    first_no_full_seconds: int | None
    first_dark_seconds: int | None
    swaps: int
    charge_sessions: int
    peak_packs_charging_or_waiting: int
    cycles_per_pack_per_year: float
    stored_start_wh: float
    stored_end_wh: float
    charged_wh: float
    drawn_wh: float
    unserved_wh: float
    trace_pulls: list[PoolTracePull]
    frames: list[PoolFrame]
