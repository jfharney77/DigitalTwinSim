"""Data models for the Dell Pro 5 Wireless ANC Headset (WL527) twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, capacityMah, packsFitted, ...), so the
React frontend can consume responses directly.

Alias gotcha (see CLAUDE.md): the hero counter and every field whose
camelCase could be guessed two ways carries an explicit ``camel(...)`` alias,
so a change to the alias generator cannot silently rename it. Checked by hand
against ``frontend/src/types.ts``.

The subject is one battery pack's life inside a headset whose pack can be
changed. Every figure carries a ``basis``: ``dell`` (read from a Dell page),
``derived`` (Dell's figures divided or multiplied, nothing assumed) or
``assumed`` (the twin's estimate). The hero counter ``headsetsReplaced``
exists to be 0 on every step.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "charger",  # where charge comes in: the USB-C port, the charging stand
    "battery",  # a pack: the one in the bay, the replacement on the desk
    "soc",      # the radio and controller
    "driver",   # the speakers
    "mode",     # Adaptive ANC
    "model",    # the microphones and the AI noise model
    "usb",      # the USB-C wireless audio receiver
    "host",     # the laptop and phone the headset talks to
]

# The pack's life, in order. Phases never regress.
PackPhase = Literal[
    "new",         # a full 750 mAh pack and Dell's four run times
    "week",        # one week of use and one charge
    "first-year",  # a year of weeks
    "warranty",    # the end of Dell's 3-year warranty
    "faded",       # the pack reaches 80 % of its capacity
    "swap",        # the pack comes out; the headset stays
    "renewed",     # a new pack in the same headset
]

#: Whose number it is.
Basis = Literal["dell", "derived", "assumed"]

AncMode = Literal["on", "off"]


class Photo(CamelModel):
    """An image; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class HeadsetRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    # Which part of the picture the region belongs to: "outside", "bay" or
    # "headset". The renderer outlines the headset and the bay from this.
    zone: str = "headset"
    photo: Photo | None = None


class MapLink(CamelModel):
    """One drawn connection between two regions, by region id."""

    a: str
    b: str
    kind: Literal["charge", "swap", "supply", "radio"]


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class HeadsetAnatomy(CamelModel):
    """The map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[HeadsetRegion]
    links: list[MapLink] = Field(default_factory=list)
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class PackState(CamelModel):
    """One moment of the pack's life; pure data the renderer consumes."""

    step: int
    phase: PackPhase
    label: str
    description: str
    # Region ids on the map lit at this step.
    active_regions: list[str]
    # The regions charge is moving between at this step: the pack and the
    # blocks drawing from it, or the port filling it, or the two packs of a
    # swap. A subset of active_regions; the renderer draws these links heavy.
    flow_regions: list[str] = camel("flowRegions", default_factory=list)

    # The headset's age and the age of the pack now in the bay.
    headset_years: float = camel("headsetYears", ge=0)
    pack_years: float = camel("packYears", ge=0)

    # The ledger of the pack in the bay, closed on every step:
    #   rated_mah == capacity_mah + cycle_fade_mah + calendar_fade_mah
    rated_mah: float = camel("ratedMah", gt=0)
    capacity_mah: float = camel("capacityMah", ge=0)
    cycle_fade_mah: float = camel("cycleFadeMah", ge=0)
    calendar_fade_mah: float = camel("calendarFadeMah", ge=0)
    capacity_pct: float = camel("capacityPct", ge=0, le=100)
    # Full-charge equivalents this pack has delivered.
    cycles_used: float = camel("cyclesUsed", ge=0)

    # What a full charge of this pack gives: Dell's four run times scaled by
    # the capacity left (the scaling is the twin's assumption).
    listen_anc_off_h: float = camel("listenAncOffH", ge=0)
    listen_anc_on_h: float = camel("listenAncOnH", ge=0)
    talk_anc_off_h: float = camel("talkAncOffH", ge=0)
    talk_anc_on_h: float = camel("talkAncOnH", ge=0)

    # Packs this headset has had, and the hero counter: headsets bought to
    # get a fresh battery. The second exists to be 0.
    packs_fitted: int = camel("packsFitted", ge=1)
    headsets_replaced: int = camel("headsetsReplaced", ge=0)

    charging: bool = False
    in_warranty: bool = camel("inWarranty", default=True)

    # Days since the headset was unboxed. The two days around the swap are
    # illustrative spacing, not a claim about how long a swap takes.
    elapsed_days: float = camel("elapsedDays", ge=0)
    # UI dwell ticks; the beat that carries the idea gets the most.
    cycle_cost: int = 1


class RunTime(CamelModel):
    """One published run time and the average current it implies."""

    id: str
    label: str
    hours: float | None = None
    # capacity / hours. ``derived``: nothing is assumed.
    current_ma: float | None = camel("currentMa", default=None)
    note: str = ""


class LineRow(CamelModel):
    """One headset of the line, with Dell's figures and the divisions."""

    id: str
    model: str
    name: str
    status: str
    capacity_mah: float = camel("capacityMah")
    replaceable: bool
    replaceable_note: str = camel("replaceableNote")
    run_times: list[RunTime] = camel("runTimes")
    fast_charge: str = camel("fastCharge")
    full_charge_min: float | None = camel("fullChargeMin", default=None)
    price: str = ""
    source: str
    source_url: str = camel("sourceUrl")
    read_on: str = camel("readOn")
    # Whether the planner can run it: all four run times are published.
    plannable: bool


class Figure(CamelModel):
    """One number the page shows, with whose it is."""

    id: str
    label: str
    value: str
    basis: Basis
    note: str = ""


class SecondEstimateRest(CamelModel):
    """The shared ageing model's calendar term for one resting charge level."""

    id: str
    label: str
    rest_soc_pct: float = camel("restSocPct")
    # Capacity share lost per day ** z_cal.
    cal_coef: float = camel("calCoef")


class SecondEstimate(CamelModel):
    """Coefficients of ``twinkit.battery_aging`` under constant conditions,
    so the page can solve for 80 % without a second copy of the constants:

        loss(years) = cal_coef * (365 years) ** z_cal
                    + cyc_coef * (cycles_per_year * years) ** z_cyc
    """

    rests: list[SecondEstimateRest]
    cyc_coef: float = camel("cycCoef")
    z_cal: float = camel("zCal")
    z_cyc: float = camel("zCyc")
    temp_c: float = camel("tempC")
    horizon_years: float = camel("horizonYears")
    note: str


class PlanPreset(CamelModel):
    id: str
    label: str
    headset: str
    call_h: float = camel("callH", ge=0)
    listen_h: float = camel("listenH", ge=0)
    anc: AncMode


class PlanHeadset(CamelModel):
    """What the planner needs of one headset: Dell's capacity and hours."""

    id: str
    label: str
    capacity_mah: float = camel("capacityMah")
    listen_anc_off_h: float = camel("listenAncOffH")
    listen_anc_on_h: float = camel("listenAncOnH")
    talk_anc_off_h: float = camel("talkAncOffH")
    talk_anc_on_h: float = camel("talkAncOnH")
    replaceable: bool
    end_note: str = camel("endNote")


class PlanResult(CamelModel):
    """The linear fade estimate for one headset and one week."""

    headset: str
    call_h: float = camel("callH", ge=0)
    listen_h: float = camel("listenH", ge=0)
    anc: AncMode
    talk_ma: float = camel("talkMa")
    listen_ma: float = camel("listenMa")
    week_mah: float = camel("weekMah", ge=0)
    cycles_per_week: float = camel("cyclesPerWeek", ge=0)
    cycles_per_year: float = camel("cyclesPerYear", ge=0)
    # Share of rated capacity lost per year, by cause (percent).
    cycle_fade_pct_per_year: float = camel("cycleFadePctPerYear", ge=0)
    calendar_fade_pct_per_year: float = camel("calendarFadePctPerYear", ge=0)
    fade_pct_per_year: float = camel("fadePctPerYear", ge=0)
    years_to_end: float = camel("yearsToEnd", ge=0)
    cycles_at_end: float = camel("cyclesAtEnd", ge=0)
    # Of the fade at the end of life, the share that came from age.
    calendar_share: float = camel("calendarShare", ge=0, le=1)
    capacity_at_warranty_pct: float = camel("capacityAtWarrantyPct")
    outlives_warranty: bool = camel("outlivesWarranty")
    # Packs a pool of 100 headsets on this week uses a year, in steady state.
    packs_per_100_per_year: float = camel("packsPer100PerYear", ge=0)
    # Dell's "up to" listening hours with ANC off, at the end of life.
    listen_anc_off_h_at_end: float = camel("listenAncOffHAtEnd", ge=0)


class PlanResponse(CamelModel):
    result: PlanResult
    headsets: list[PlanHeadset]
    presets: list[PlanPreset]
    # The twin's assumptions, as numbers the page repeats beside the result.
    cycle_fade_per_cycle: float = camel("cycleFadePerCycle")
    calendar_fade_per_year: float = camel("calendarFadePerYear")
    weeks_per_year: float = camel("weeksPerYear")
    end_of_life: float = camel("endOfLife")
    warranty_years: float = camel("warrantyYears")
    second: SecondEstimate
    title: str
    intro: str
    assumption: str
    second_note: str = camel("secondNote")
    sealed_note: str = camel("sealedNote")


class PackResponse(CamelModel):
    trace: list[PackState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; carries no numbers.
    viz: Viz | None = None
    # The line, with Dell's figures and the currents divided from them.
    line: list[LineRow]
    line_note: str = camel("lineNote", default="")
    # Every figure of the default trace, with whose it is.
    figures: list[Figure]
    figures_note: str = camel("figuresNote", default="")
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
