"""Data models for the Dell Pro Premium Wireless ANC Headset (WL7024) twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, chargeMah, ledgerGapMah, ...), so the
React frontend can consume responses directly.

Alias gotcha (see CLAUDE.md): the hero counter and every field whose
camelCase could be guessed two ways carries an explicit ``camel(...)`` alias,
so a change to the alias generator cannot silently rename it. Checked by hand
against ``frontend/src/types.ts``.

The subject is one charge of the pack across one working day. Every figure
carries a ``basis``: ``dell`` (read from a Dell page), ``derived`` (Dell's
figures divided or subtracted, nothing assumed) or ``assumed`` (the twin's
estimate). The hero counter ``ledgerGapMah`` exists to be 0 on every step.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "charger",  # where charge comes in: the charging dock, the USB-C cable
    "battery",  # the 750 mAh pack
    "soc",      # the radio and controller
    "driver",   # the ear cups and their drivers
    "mode",     # Adaptive ANC, and the busy light
    "model",    # the seven microphones and the AI noise cancellation
    "usb",      # the USB-C wireless audio receiver
    "host",     # the laptop and phone the headset talks to
]

# The day, in order. Phases never regress.
DayPhase = Literal[
    "undocked",        # 08:00, lifted off the dock with a full pack
    "morning-music",   # music with ANC on
    "first-call",      # a one-hour call: the step that carries the idea
    "focus",           # two hours of music with ANC on
    "lunch",           # switched off
    "afternoon-call",  # ninety minutes on a call
    "between-calls",   # half an hour of music
    "second-call",     # ninety more minutes on a call
    "wrap-up",         # the last half hour of the worn day
    "dock",            # fifteen minutes on the dock
    "evening",         # an hour of listening with ANC off
]

#: Whose number it is.
Basis = Literal["dell", "derived", "assumed"]

#: What the headset is doing during a step.
Activity = Literal["start", "listen", "talk", "off", "dock"]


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
    # "headset". The renderer outlines the headset and the pack from this.
    zone: str = "headset"
    photo: Photo | None = None


class MapLink(CamelModel):
    """One drawn connection between two regions, by region id."""

    a: str
    b: str
    kind: Literal["charge", "supply", "radio"]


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


class DayState(CamelModel):
    """One stretch of the day; pure data the renderer consumes."""

    step: int
    phase: DayPhase
    label: str
    description: str
    # Region ids on the map lit at this step.
    active_regions: list[str]
    # The regions charge is moving between at this step: the pack and the
    # blocks drawing from it, or the dock filling it. A subset of
    # active_regions; the renderer draws these links heavy.
    flow_regions: list[str] = camel("flowRegions", default_factory=list)

    # The clock at the end of the step, and how long the step lasted.
    clock: str
    elapsed_min: float = camel("elapsedMin", ge=0)
    duration_min: float = camel("durationMin", ge=0)

    activity: Activity
    anc: bool
    # Average current out of the pack during the step: Dell's capacity over
    # Dell's hours for the mode (derived), 0 when off or on the dock.
    current_ma: float = camel("currentMa", ge=0)
    # Charge the step took out (positive) or put in (negative).
    step_mah: float = camel("stepMah")

    # The ledger, closed on every step:
    #   supplied_mah == charge_mah + listen_mah + talk_mah
    # where supplied_mah is the full pack plus whatever the dock has added.
    rated_mah: float = camel("ratedMah", gt=0)
    docked_mah: float = camel("dockedMah", ge=0)
    supplied_mah: float = camel("suppliedMah", gt=0)
    charge_mah: float = camel("chargeMah", ge=0)
    charge_pct: float = camel("chargePct", ge=0, le=100)
    listen_mah: float = camel("listenMah", ge=0)
    talk_mah: float = camel("talkMah", ge=0)
    used_mah: float = camel("usedMah", ge=0)
    # The hero counter: the charge counted step by step, minus the charge the
    # hours in each mode account for. It exists to be 0.
    ledger_gap_mah: float = camel("ledgerGapMah")

    # Hours so far, by what the headset was doing.
    listen_h: float = camel("listenH", ge=0)
    talk_h: float = camel("talkH", ge=0)
    # What the charge now in the pack would give at Dell's ANC-on rates.
    listen_left_h: float = camel("listenLeftH", ge=0)
    talk_left_h: float = camel("talkLeftH", ge=0)

    charging: bool = False
    # UI dwell ticks; the beat that carries the idea gets the most.
    cycle_cost: int = 1


class ModeRow(CamelModel):
    """One published run time and the average current it implies."""

    id: str
    label: str
    hours: float
    # capacity / hours. ``derived``: nothing is assumed.
    current_ma: float = camel("currentMa")
    # The currents Dell's whole hour allows if it is rounded to the nearest
    # hour (the twin's reading).
    current_low_ma: float = camel("currentLowMa")
    current_high_ma: float = camel("currentHighMa")
    dell_text: str = camel("dellText")


class CostRow(CamelModel):
    """What one feature costs: one published current minus another."""

    id: str
    label: str
    ma: float
    low_ma: float | None = camel("lowMa", default=None)
    high_ma: float | None = camel("highMa", default=None)
    sum: str
    note: str = ""


class QuickChargeRow(CamelModel):
    """Dell's fast-charge line read in one of the two listening modes."""

    id: str
    label: str
    anc: bool
    mah: float
    charge_ma: float = camel("chargeMa")
    share_of_pack_pct: float = camel("shareOfPackPct")
    # Estimates: they rest on the assumed cell voltage.
    volts: float
    cell_w: float = camel("cellW")
    efficiency_pct: float = camel("efficiencyPct")
    dells: bool
    note: str = ""


class DayRow(CamelModel):
    """One working day on the ledger (an estimate: the day is the twin's)."""

    calls_h: float = camel("callsH", ge=0)
    listen_h: float = camel("listenH", ge=0)
    hours: float
    anc: bool
    talk_ma: float = camel("talkMa")
    listen_ma: float = camel("listenMa")
    calls_mah: float = camel("callsMah", ge=0)
    listen_mah: float = camel("listenMah", ge=0)
    mah: float = Field(ge=0)
    share_of_pack_pct: float = camel("shareOfPackPct")
    days_per_charge: float | None = camel("daysPerCharge", default=None)
    quick_charge_share_of_day_pct: float | None = camel("quickChargeShareOfDayPct", default=None)


class LineRow(CamelModel):
    """A Dell headset's published figures and the currents divided from them."""

    id: str
    model: str
    name: str
    twin: str
    capacity_mah: float = camel("capacityMah")
    modes: list[ModeRow]
    fast_charge: str = camel("fastCharge")
    microphones: str
    price: str
    source: str
    source_url: str = camel("sourceUrl")
    read_on: str = camel("readOn")


class Figure(CamelModel):
    """One number the page shows, with whose it is."""

    id: str
    label: str
    value: str
    basis: Basis
    note: str = ""


class Estimate(CamelModel):
    """One value that is not Dell's, with its unit and the reason."""

    id: str
    value: float
    unit: str
    why: str


class Ledger(CamelModel):
    """Everything the page tabulates beside the trace."""

    capacity_mah: float = camel("capacityMah")
    modes: list[ModeRow]
    costs: list[CostRow]
    costs_note: str = camel("costsNote")
    quick_charge: list[QuickChargeRow] = camel("quickCharge")
    quick_charge_note: str = camel("quickChargeNote")
    days: list[DayRow]
    days_note: str = camel("daysNote")
    line: list[LineRow]
    line_note: str = camel("lineNote")
    estimates: list[Estimate]


class PlanResponse(CamelModel):
    """One day on the ledger, for the planner."""

    result: DayRow
    capacity_mah: float = camel("capacityMah")
    # Dell's four hours, so the page can repeat the sum without the server.
    listen_anc_off_h: float = camel("listenAncOffH")
    listen_anc_on_h: float = camel("listenAncOnH")
    talk_anc_off_h: float = camel("talkAncOffH")
    talk_anc_on_h: float = camel("talkAncOnH")
    quick_charge_mah: float = camel("quickChargeMah")
    max_hours: float = camel("maxHours")
    title: str
    intro: str
    assumption: str


class DayResponse(CamelModel):
    trace: list[DayState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; carries no numbers.
    viz: Viz | None = None
    ledger: Ledger
    # Every figure of the trace, with whose it is.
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
