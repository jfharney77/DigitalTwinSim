"""Data models for the Dell Pro 7 Rechargeable Compact Keyboard and Mouse
(KM746) twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, cellV, usableJ, ...), so the React
frontend can consume responses directly.

Alias gotcha (see CLAUDE.md): the hero counter and every field whose
camelCase could be guessed two ways carries an explicit ``camel(...)`` alias,
so a change to the alias generator cannot silently rename it. Checked by hand
against ``frontend/src/types.ts``.

The subject is one supercapacitor cell in one keyboard, followed from a full
charge to the cut-off, through a five-second charge, a year in a drawer and
back to full. Two quantities run through every state and are never allowed
to be confused: the joules stored in the cell, and the joules of those that
the electronics can reach (the ones above the cut-off voltage).
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "adapter",     # whatever supplies USB power: a charger or a computer port
    "dcin",        # the keyboard's USB-C charging port
    "charger",     # the charge circuit between the port and the cell
    "store",       # the supercapacitor: one band above the cut-off, one below
    "loss",        # the cell's own leakage
    "dcdc",        # the boost converter between the cell and the electronics
    "input",       # the key matrix
    "soc",         # the keyboard's controller
    "radio",       # the 2.4 GHz and Bluetooth radio
    "client",      # the computer, with the Dell Secure Link receiver in it
    "peripheral",  # the mouse, MS746, with a cell of its own
]

# The cell's story, in order. Phases never regress.
CellPhase = Literal[
    "full",       # a full charge
    "typing",     # weeks of use, the voltage falling the whole way
    "cutoff",     # the boost converter stops; the keyboard is off
    "turbo",      # five seconds on USB-C from the cut-off
    "day",        # the day of typing the five seconds bought
    "drawer",     # a year unused: leakage alone
    "no-turbo",   # five seconds from below the cut-off: nothing usable
    "recharge",   # a full charge from below the cut-off
]

#: What the keyboard is doing at one moment.
CellMode = Literal["in-use", "off", "charging", "stored"]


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
    # Which part of the picture the region belongs to: "supply", "keyboard"
    # or "desk". The renderer outlines the keyboard from this field.
    zone: str = "keyboard"
    photo: Photo | None = None


class MapLink(CamelModel):
    """One drawn connection between two regions, by region id."""

    a: str
    b: str
    kind: Literal["charge", "discharge", "power", "leak", "radio"]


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


class CellState(CamelModel):
    """One moment of the cell's story; pure data the renderer consumes."""

    step: int
    phase: CellPhase
    label: str
    description: str
    # Region ids on the map lit at this step.
    active_regions: list[str]
    # The regions energy is moving through at this step: the charging path
    # or the discharge path. A subset of active_regions.
    flow_regions: list[str] = camel("flowRegions", default_factory=list)

    mode: CellMode
    # Whether the keyboard works: the cell is above the cut-off.
    powered: bool

    cell_v: float = camel("cellV", ge=0)
    # stored_j == usable_j + below_cutoff_j on every step.
    stored_j: float = camel("storedJ", ge=0)
    usable_j: float = camel("usableJ", ge=0)
    below_cutoff_j: float = camel("belowCutoffJ", ge=0)
    # Days of the average week's typing left, leakage included.
    days_left: float = camel("daysLeft", ge=0)
    # Seconds on the charger before the first usable joule arrives; 0 at or
    # above the cut-off.
    seconds_to_cutoff: float = camel("secondsToCutoff", ge=0)

    # What this step's charge did, if it had one.
    step_charge_s: float = camel("stepChargeS", ge=0, default=0.0)
    step_added_j: float = camel("stepAddedJ", ge=0, default=0.0)
    step_usable_added_j: float = camel("stepUsableAddedJ", ge=0, default=0.0)

    # The ledger since step 0, closed on every step:
    #   energy_in_j == delivered_j + converter_loss_j + leaked_j
    #                  + usable_j + below_cutoff_j
    start_j: float = camel("startJ", ge=0)
    charged_j: float = camel("chargedJ", ge=0)
    energy_in_j: float = camel("energyInJ", ge=0)
    delivered_j: float = camel("deliveredJ", ge=0)
    converter_loss_j: float = camel("converterLossJ", ge=0)
    leaked_j: float = camel("leakedJ", ge=0)
    # The hero counter: joules the ledger cannot place. It exists to be 0.
    unaccounted_j: float = camel("unaccountedJ")

    # Days since the full charge the trace starts on.
    day: float = Field(ge=0)
    elapsed_ms: int = camel("elapsedMs", ge=0)
    # UI dwell ticks; the beat that carries the idea gets the most.
    cycle_cost: int = 1


class CellFigures(CamelModel):
    """The cell the trace runs on. Every figure is the twin's: the
    capacitance is the one Dell's run time implies under the estimates."""

    capacitance_f: float = camel("capacitanceF")
    v_max: float = camel("vMax")
    v_cut: float = camel("vCut")
    usable_full_j: float = camel("usableFullJ")
    usable_full_wh: float = camel("usableFullWh")
    below_cutoff_full_j: float = camel("belowCutoffFullJ")
    load_uw: float = camel("loadUw")
    boost_eta: float = camel("boostEta")
    leak_kohm: float = camel("leakKohm")
    charger_w: float = camel("chargerW")
    charger_limit_a: float = camel("chargerLimitA")
    day_j: float = camel("dayJ")


class ChargeResponse(CamelModel):
    trace: list[CellState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; carries no numbers.
    viz: Viz | None = None
    cell: CellFigures
    intro_title: str = ""
    intro: str = ""
    estimate_note: str = camel("estimateNote", default="")
    drawer_note: str = camel("drawerNote", default="")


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


# The claims page (``app/claims.py``): Dell's sentences and what each one
# implies under the twin's estimates. Separate from the trace.


class RuntimeClaim(CamelModel):
    dell_text: str = camel("dellText")
    days: float
    load_uw: float = camel("loadUw")
    capacitance_f: float = camel("capacitanceF")
    usable_j: float = camel("usableJ")
    usable_wh: float = camel("usableWh")
    no_leak_days: float = camel("noLeakDays")
    leak_cost_days: float = camel("leakCostDays")
    # leak_cost_days as a share of no_leak_days.
    leak_share: float = camel("leakShare")
    explanation: str


class TurboRow(CamelModel):
    """Five seconds from the cut-off under one reading of the charger."""

    id: str
    label: str
    # True when the current in this row is Dell's own figure.
    dells_figure: bool = camel("dellsFigure")
    # Constant current into the cell, or None for a constant-power row.
    cell_a: float | None = camel("cellA", default=None)
    # Constant power into the cell, or None for a constant-current row.
    cell_w: float | None = camel("cellW", default=None)
    added_j: float = camel("addedJ")
    # added_j over the run's average joules per day.
    days_at_average: float = camel("daysAtAverage")
    # Days of typing until the cut-off is reached again, closed form.
    days_typing: float = camel("daysTyping")
    meets_claim: bool = camel("meetsClaim")
    # Seconds to the cut-off from an empty cell, then on to full.
    empty_to_cutoff_s: float = camel("emptyToCutoffS")
    cutoff_to_full_s: float = camel("cutoffToFullS")


class TurboClaim(CamelModel):
    dell_text: str = camel("dellText")
    seconds: float
    day_j: float = camel("dayJ")
    rows: list[TurboRow]
    # The constant cell current that buys exactly one average day.
    one_day_cell_a: float = camel("oneDayCellA")
    # The exception: the same five seconds from a cell left far below the
    # cut-off, on the trace's charger.
    empty_v: float = camel("emptyV")
    empty_usable_added_j: float = camel("emptyUsableAddedJ")
    empty_seconds_to_cutoff: float = camel("emptySecondsToCutoff")
    explanation: str
    readings_note: str = camel("readingsNote")
    exception_note: str = camel("exceptionNote")


class MouseRow(CamelModel):
    id: str
    dell_text: str = camel("dellText")
    where: str
    days: float
    # The average draw that empties the keyboard's cell in this time.
    load_at_keyboard_cell_uw: float = camel("loadAtKeyboardCellUw")
    # The capacitance this time implies at the low and the high draw estimate.
    capacitance_low_f: float = camel("capacitanceLowF")
    capacitance_high_f: float = camel("capacitanceHighF")


class MouseClaim(CamelModel):
    rows: list[MouseRow]
    load_low_uw: float = camel("loadLowUw")
    load_high_uw: float = camel("loadHighUw")
    explanation: str
    charging_note: str = camel("chargingNote")


class ShapeFacts(CamelModel):
    """The half C V squared curve in three numbers, and one what-if."""

    below_cutoff_energy_share: float = camel("belowCutoffEnergyShare")
    below_cutoff_time_share: float = camel("belowCutoffTimeShare")
    half_energy_v: float = camel("halfEnergyV")
    hybrid_v_max: float = camel("hybridVMax")
    hybrid_v_cut: float = camel("hybridVCut")
    hybrid_capacitance_f: float = camel("hybridCapacitanceF")
    hybrid_below_cutoff_energy_share: float = camel("hybridBelowCutoffEnergyShare")
    explanation: str
    hybrid_note: str = camel("hybridNote")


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
    runtime: RuntimeClaim
    turbo: TurboClaim
    mouse: MouseClaim
    shape: ShapeFacts
    constants: list[ConstantRow]
    source_label: str = camel("sourceLabel")
    source_url: str = camel("sourceUrl")
    read_on: str = camel("readOn")
