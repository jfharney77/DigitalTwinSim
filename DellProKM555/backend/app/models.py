"""Data models for the Dell Pro 5 Silent Compact Keyboard and Mouse (KM555)
twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, kbRemainingMah, ...), so the React
frontend can consume responses directly.

Alias gotcha (see CLAUDE.md): every field whose camelCase could be guessed
two ways carries an explicit ``camel(...)`` alias, so a change to the alias
generator cannot silently rename it. Checked against
``frontend/src/types.ts`` by ``tools/check_wire_keys.py``.

The subject is one desk: a keyboard on two AAA cells and a mouse on one AA,
followed from the box to the month each runs out. Two ledgers run through
every state, one per device, in milliamp-hours at the cell, and each closes
on every step: what the cell started with is what has been drawn, by what
drew it, plus what is left.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "battery",     # throwaway cells: two AAA in the keyboard, one AA in the mouse
    "dcdc",        # the mouse's boost converter, 1.5 V up to its rail
    "input",       # the keyboard's key matrix
    "sensor",      # the mouse's optical sensor
    "controller",  # the chip that decides awake or asleep
    "radio",       # 2.4 GHz and Bluetooth radio
    "peripheral",  # the Dell Secure Link USB receiver
    "client",      # a computer the pair is connected to
]

# The desk's story, in order. Phases never regress.
DeskPhase = Literal[
    "unbox",         # cells in, nothing drawn yet
    "pair",          # switched on and connected
    "workday",       # eight hours awake
    "evening",       # sixteen hours asleep
    "weekend",       # the first week closes with two days asleep
    "months",        # month 12 and month 24 at the same weekly pattern
    "mouse-low",     # the mouse's AA is spent
    "keyboard-low",  # the keyboard's AAA pair is spent
]

#: What one device is doing at one moment.
DeviceMode = Literal["off", "awake", "asleep", "spent"]


class Photo(CamelModel):
    """An image; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class KmRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    # Which part of the picture the region belongs to: "keyboard", "mouse"
    # or "desk". The renderer outlines the two devices from this field.
    zone: str = "keyboard"
    photo: Photo | None = None


class MapLink(CamelModel):
    """One drawn connection between two regions, by region id."""

    a: str
    b: str
    kind: Literal["power", "radio", "usb"]


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class KmAnatomy(CamelModel):
    """The map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[KmRegion]
    links: list[MapLink] = Field(default_factory=list)
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class DeskState(CamelModel):
    """One moment of the desk's story; pure data the renderer consumes."""

    step: int
    phase: DeskPhase
    label: str
    description: str
    # Region ids on the map lit at this step.
    active_regions: list[str]
    # The regions charge is moving through at this step. A subset of
    # active_regions.
    flow_regions: list[str] = camel("flowRegions", default_factory=list)

    kb_mode: DeviceMode = camel("kbMode")
    mouse_mode: DeviceMode = camel("mouseMode")

    # Days and months since the cells went in.
    day: float = Field(ge=0)
    month: float = Field(ge=0)

    # The keyboard's ledger, mAh at the cells, closed on every step:
    #   kb_capacity_mah == kb_awake_mah + kb_asleep_mah + kb_keystroke_mah
    #                      + kb_remaining_mah
    kb_capacity_mah: float = camel("kbCapacityMah", ge=0)
    kb_awake_mah: float = camel("kbAwakeMah", ge=0)
    kb_asleep_mah: float = camel("kbAsleepMah", ge=0)
    kb_keystroke_mah: float = camel("kbKeystrokeMah", ge=0)
    kb_remaining_mah: float = camel("kbRemainingMah", ge=0)
    kb_remaining_pct: float = camel("kbRemainingPct", ge=0, le=100)
    # Share of what the keyboard has drawn so far that keystrokes took.
    kb_keystroke_share: float = camel("kbKeystrokeShare", ge=0, le=1)
    # Average current at the cells since they went in, microamps.
    kb_average_ua: float = camel("kbAverageUa", ge=0)
    # Months left at the default week.
    kb_months_left: float = camel("kbMonthsLeft", ge=0)

    # The mouse's ledger, mAh at the cell, closed on every step:
    #   mouse_capacity_mah == mouse_moving_mah + mouse_idle_mah
    #                         + mouse_asleep_mah + mouse_boost_loss_mah
    #                         + mouse_remaining_mah
    mouse_capacity_mah: float = camel("mouseCapacityMah", ge=0)
    mouse_moving_mah: float = camel("mouseMovingMah", ge=0)
    mouse_idle_mah: float = camel("mouseIdleMah", ge=0)
    mouse_asleep_mah: float = camel("mouseAsleepMah", ge=0)
    mouse_boost_loss_mah: float = camel("mouseBoostLossMah", ge=0)
    mouse_remaining_mah: float = camel("mouseRemainingMah", ge=0)
    mouse_remaining_pct: float = camel("mouseRemainingPct", ge=0, le=100)
    mouse_average_ua: float = camel("mouseAverageUa", ge=0)
    mouse_months_left: float = camel("mouseMonthsLeft", ge=0)
    # Which AA the mouse is on: 1 until the first is spent.
    mouse_cell_number: int = camel("mouseCellNumber", ge=1)

    # The hero counter: milliamp-hours neither ledger can place. It exists
    # to be 0.
    unaccounted_mah: float = camel("unaccountedMah")

    elapsed_ms: int = camel("elapsedMs", ge=0)
    # UI dwell ticks; the beat that carries the idea gets the most.
    cycle_cost: int = 1


class DeskFigures(CamelModel):
    """The model the trace runs on, and what the sliders need to recompute
    it in the browser. Dell's figures are the 36 months and the cell counts;
    every other figure is the twin's estimate."""

    claim_months: float = camel("claimMonths")
    days_per_month: float = camel("daysPerMonth")
    kb_cells: int = camel("kbCells")
    mouse_cells: int = camel("mouseCells")
    kb_capacity_mah: float = camel("kbCapacityMah")
    mouse_capacity_mah: float = camel("mouseCapacityMah")
    kb_pack_v: float = camel("kbPackV")
    mouse_cell_v: float = camel("mouseCellV")
    kb_awake_ua: float = camel("kbAwakeUa")
    sleep_ua: float = camel("sleepUa")
    q_key_uc: float = camel("qKeyUc")
    mouse_move_ua: float = camel("mouseMoveUa")
    mouse_idle_ua: float = camel("mouseIdleUa")
    rail_v: float = camel("railV")
    boost_eta: float = camel("boostEta")
    # The default desk.
    awake_h: float = camel("awakeH")
    keystrokes: float
    move_h: float = camel("moveH")
    active_days: float = camel("activeDays")
    # What the default desk comes to.
    kb_months: float = camel("kbMonths")
    mouse_months: float = camel("mouseMonths")
    # The average current Dell's figure implies at each device's cells.
    kb_implied_ua: float = camel("kbImpliedUa")
    mouse_implied_ua: float = camel("mouseImpliedUa")
    # Share of the keyboard's weekly charge that keystrokes take.
    keystroke_share_of_battery: float = camel("keystrokeShareOfBattery")
    keystrokes_per_awake_hour: float = camel("keystrokesPerAwakeHour")


class WeekResponse(CamelModel):
    trace: list[DeskState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; carries no numbers.
    viz: Viz | None = None
    figures: DeskFigures
    intro_title: str = ""
    intro: str = ""
    estimate_note: str = camel("estimateNote", default="")
    average_note: str = camel("averageNote", default="")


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


# The claims page (``app/claims.py``): Dell's one sentence and what it
# implies for each device under the twin's estimates. Separate from the trace.


class ImpliedRow(CamelModel):
    """Dell's 36 months turned into an average current for one device."""

    id: str
    device: str
    cells: str
    capacity_mah: float = camel("capacityMah")
    # The average current at the cells that empties them in Dell's months.
    implied_ua: float = camel("impliedUa")
    # What the default desk draws on average, and how long that lasts.
    default_ua: float = camel("defaultUa")
    default_months: float = camel("defaultMonths")


class KeyboardRow(CamelModel):
    id: str
    label: str
    awake_h: float = camel("awakeH")
    active_days: float = camel("activeDays")
    typing_days: float = camel("typingDays")
    keystrokes: float
    awake_ua: float = camel("awakeUa")
    months: float
    # months over the default row's, minus one.
    change: float
    meets_claim: bool = camel("meetsClaim")


class MouseRow(CamelModel):
    id: str
    label: str
    move_h: float = camel("moveH")
    months: float
    # AA cells a year at this life.
    cells_per_year: float = camel("cellsPerYear")
    meets_claim: bool = camel("meetsClaim")


class ConstantRow(CamelModel):
    id: str
    label: str
    value: str
    estimated: bool
    # Whose figure it is: Dell's page, a definition, or the twin's estimate.
    origin: Literal["dell", "definition", "estimate"]
    reason: str


class ClaimsResponse(CamelModel):
    title: str
    intro: str
    dell_text: str = camel("dellText")
    dell_footnote: str = camel("dellFootnote")
    implied: list[ImpliedRow]
    implied_note: str = camel("impliedNote")
    keyboard: list[KeyboardRow]
    keyboard_note: str = camel("keyboardNote")
    # Hours awake on a working day at which the keyboard lasts Dell's months.
    kb_awake_h_for_claim: float = camel("kbAwakeHForClaim")
    keystroke_share: float = camel("keystrokeShare")
    keystrokes_per_awake_hour: float = camel("keystrokesPerAwakeHour")
    mouse: list[MouseRow]
    mouse_note: str = camel("mouseNote")
    # Hours of movement on a working day at which the mouse lasts Dell's months.
    mouse_move_h_for_claim: float = camel("mouseMoveHForClaim")
    not_modelled: str = camel("notModelled")
    constants: list[ConstantRow]
    source_label: str = camel("sourceLabel")
    source_url: str = camel("sourceUrl")
    read_on: str = camel("readOn")
