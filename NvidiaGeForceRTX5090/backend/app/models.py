"""Data models for the NVIDIA GeForce RTX 5090 digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, slotWatts, connectorWatts,
activeLimitWatts, wattsDrawnAboveSensedLimit, ...), so the React frontend
can consume responses directly. No field name here carries an embedded
digit or acronym that camelizes ambiguously (the sense pins' state is a
string, ``senseCode``, for exactly that reason); check
frontend/src/types.ts by hand if you add one that might.

The subject is the graphics card, not the die (``GPU/`` already draws the
GB202 die). The one idea is **one connector carries the whole card**: a
single 16-pin 12V-2x6 connector delivers almost all of the card's 575 W,
and two of its small sideband pins, SENSE0 and SENSE1, tell the card how
much the cable and supply are good for before the card draws it. The hero
counter ``wattsDrawnAboveSensedLimit``, a sustained (1 s average) figure,
exists to be zero. The honest half
is the second counter, ``pinsMonitoredIndividually``, which is also zero
on the Founders Edition, and there zero is a limitation: the sense pins
bound the total, and nothing on this card measures how the total is shared
between the six 12 V pins.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "supply",      # the PC's power supply
    "board",       # the motherboard, which feeds the slot
    "cable",       # the 12V-2x6 cable from the supply to the card
    "powerpin",    # one of the six 12 V pins of the connector
    "sense",       # SENSE0 / SENSE1, the sideband pins that state the limit
    "slot",        # the PCIe x16 slot's own power, at most 75 W
    "merge",       # the card's single 12 V input plane: six pins become one
    "controller",  # the card's power logic that reads the sense pins
    "vrm",         # the voltage regulators, 12 V in and about 1 V out
    "gpu",         # the GB202 graphics processor
    "memory",      # 32 GB of GDDR7
    "rest",        # fans, display outputs, everything else on the card
    "cooling",     # the cooler that removes all of it as heat
]

# Phases, in order. The card is seated, the one cable is connected, the PC
# is switched on, the sense pins are read (the limit exists before the load
# does), the system boots inside the lower power-up limit, the driver
# raises the card to the full sensed limit, a game loads it, it reaches
# NVIDIA's 575 W, holds it for hours (the long stage), and the load ends.
PowerPhase = Literal[
    "seated",     # in the slot, PC off, no cable yet
    "cabled",     # the 12V-2x6 cable is pushed home; sense pins mate last
    "power",      # power button: rails up, the card's logic wakes on the slot
    "sense",      # SENSE0/SENSE1 read: the limit is known before any load
    "boot",       # firmware and OS boot inside the initial (power-up) limit
    "idle",       # driver loaded: the full sensed limit is in force
    "ramp",       # a game starts and the connector begins to carry
    "full",       # 575 W: the card's whole rated power, under the limit
    "sustained",  # hours at full power: the six pins carry it all the while
    "done",       # the load ends; the limit is what it was
    "peak",
    "trip",
    "ride",
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class CardRegion(CamelModel):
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


class CardAnatomy(CamelModel):
    """The card drawn as a power map. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[CardRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class PowerState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: PowerPhase
    label: str
    description: str
    # Region ids lit at this step.
    active_regions: list[str]
    # What the sense pins say. ``sense_code`` is "unread" until the card has
    # read them, then e.g. "ground/ground" (SENSE0/SENSE1).
    sense_pins_read: bool
    sense_code: str
    # The sustained limit the sense pins state (0 until read), and the limit
    # in force on this step: the lower power-up figure until software has
    # configured the card, the sustained figure afterwards.
    sensed_limit_watts: int
    active_limit_watts: int
    # The supply ledger: the card is fed twice, and the two feeds add up to
    # the card's power exactly, on every step.
    slot_watts: int
    connector_watts: int
    card_watts: int
    # Where it goes: the same watts, counted on the way out (all of it ends
    # as heat). gpu + memory + regulator loss + rest == card, exactly.
    gpu_watts: int
    memory_watts: int
    regulator_loss_watts: int
    rest_watts: int
    # The limit in force minus what the connector carries.
    headroom_watts: int
    # Sustained (1 s average) connector draw above the limit in force. Exists
    # to be zero. Outside the supply scenarios the draw is steady, so the
    # instant and the average are the same number.
    watts_drawn_above_sensed_limit: int = Field(ge=0, le=0)
    # The connector's current, and what each of the six 12 V pins carries IF
    # the current divides evenly. The card cannot confirm that it does.
    connector_amps: float
    even_share_pin_amps: float
    pin_rating_amps: float
    # Pin rating divided by the even share (0 when no current flows).
    pin_margin: float
    # How many of the six 12 V pins this card measures individually. Zero on
    # the Founders Edition: a limitation, stated on every step.
    pins_monitored_individually: int
    # Illustrative wall-clock seconds since the card was seated.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (hours at full power) gets more.
    cycle_cost: int = 1


class SenseRow(CamelModel):
    """One state of the two sense pins and what follows from it for this
    card. The limits are the specification's; ``basis`` says how far the
    card's behaviour at that limit is reported and how far it is only
    arithmetic."""

    id: str
    sense_code: str            # SENSE0/SENSE1, e.g. "open/ground"
    initial_limit_watts: int   # permitted at power-up
    sustained_limit_watts: int # permitted after software configuration
    # What an obedient card draws: its total capped to the limit.
    card_watts: int
    slot_watts: int
    connector_watts: int
    above_limit_watts: int
    # The same connector limit ignored: what the counter would read if the
    # card drew its full power regardless. The counterfactual.
    ignored_connector_watts: int
    ignored_above_limit_watts: int
    full_power: bool           # True when the card reaches NVIDIA's 575 W
    powers_on: bool
    basis: str
    # True for the state the trace plays.
    fitted: bool = False


class SharingRow(CamelModel):
    """The same connector current divided between the six 12 V pins by a
    given set of contact resistances. A current divider, nothing more."""

    id: str
    name: str
    basis: str
    connector_watts: int
    connector_amps: float
    contact_milliohms: list[float]
    pin_amps: list[float]
    max_pin_amps: float
    pin_rating_amps: float
    pins_over_rating: int
    # The total is the same in every row, so this is zero in every row.
    above_sensed_limit_watts: int
    # Whether this card could tell the rows apart. Computed from how many
    # pins it measures individually.
    visible_to_the_card: bool


class PowerResponse(CamelModel):
    trace: list[PowerState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared HeroCounter, LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    # The sense-pin table: each state of SENSE0/SENSE1 and its consequence.
    sense_table: list[SenseRow] = Field(default_factory=list)
    # The same total current, shared evenly and unevenly.
    sharing: list[SharingRow] = Field(default_factory=list)
    # The trace page's landing prose, leveled like every other block of text
    # (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


class ScenarioInfo(CamelModel):
    """One trace this twin can play: the seated plug or its failure."""

    id: str
    name: str
    summary: str
    # The one number the scenario is about, in the UI's words.
    hero_metric: str
    # What is documented and what is this twin's reading.
    basis: str
    sources: list[SourceLink] = Field(default_factory=list)


class HalfSeatedState(PowerState):
    """One step of the half-seated-connector trace: a power state plus what
    the unseated plug adds."""

    # Regions that are not connected or never switch on: drawn in the error
    # colour.
    failed_regions: list[str] = Field(default_factory=list)
    plug_fully_seated: bool = False
    card_powers_on: bool = False
    # What the card would want at full load (NVIDIA's 575 W).
    demand_watts: int = Field(ge=0)
    # The counterfactual from the sense table: connector watts above the
    # limit if a card ignored the sense pins and ran at full power. Zero
    # until the pins are read.
    ignored_above_limit_watts: int = Field(ge=0)


class ScenarioPowerResponse(PowerResponse):
    """``GET /api/power?scenario=<id>``: the same shape, plus which scenario,
    with the failure states."""

    scenario: ScenarioInfo
    trace: list[HalfSeatedState]  # type: ignore[assignment]


class PsuState(PowerState):
    """One step of a supply scenario (``psu.py``). On the peak step
    ``connector_watts`` is instantaneous and the limit, the headroom and the
    hero counter are read against ``connector_sustained_watts``."""

    supply_id: str
    # What the supply is asked for, and what it may give for this long. None
    # before full load, where the rest of the PC is not estimated.
    system_watts: int | None
    supply_allowed_watts: int | None
    peak_duration_micros: int = Field(ge=0)
    # Average over any 1 s window holding this step, and RMS current likewise.
    connector_sustained_watts: int = Field(ge=0)
    connector_rms_amps: float
    instant_watts_above_limit: int = Field(ge=0)
    supply_tripped: bool
    restart_needed: bool
    failed_regions: list[str] = Field(default_factory=list)


class PsuSupply(CamelModel):
    id: str
    name: str
    rated_watts: int
    allowed_at_peak_watts: int
    over_current_watts: int
    basis: str


class PsuRow(CamelModel):
    """One supply rating against the 1 ms peak, for both kinds."""

    rated_watts: int
    average_over_rating: bool
    atx_allowed_watts: int
    atx_trips: bool
    older_allowed_watts: int
    older_trips: bool
    older_trips_on_long_peak: bool
    fitted: bool


class PsuPowerResponse(PowerResponse):
    """``GET /api/power?scenario=psu-trip|psu-rides-through``."""

    scenario: ScenarioInfo
    trace: list[PsuState]  # type: ignore[assignment]
    supply: PsuSupply
    psu_table: list[PsuRow]
    psu_note: str


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to the product; spell
    # out NVIDIA and PCI-SIG jargon on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Regions this category lives in (ids from anatomy.py).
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


# --- the pins over time (DCI-168, ``contact.py``; GET /api/connector) --------


class PinPath(CamelModel):
    """One 12 V path at one moment."""

    pin: int
    card_contact_mohm: float
    supply_contact_mohm: float
    wire_mohm: float
    amps: float
    contact_watts: float
    wire_watts_per_m: float
    terminal_c: float
    wire_c: float


class ConnectorState(CamelModel):
    """One aging sample. ``years`` are model years at an assumed rate."""

    years: float
    paths: list[PinPath]
    max_pin_amps: float
    pins_over_rating: int
    # No steady temperature, or a terminal at the model's ceiling.
    runaway: bool


class AgingCase(CamelModel):
    id: Literal["even", "one-worn", "reseated-badly", "uniform-hot"]
    ea_ev: float
    ambient_c: float
    start_contacts_mohm: list[float]
    stopped_at_year: float | None
    samples: list[ConnectorState]


class CrowdingRow(CamelModel):
    paths_open: int
    amps_per_wire: float
    wire_rise_k: int | None  # None: no steady state


class UnevenRow(CamelModel):
    """Path resistance four pins need for the other two to carry 22 A each."""

    good_path_mohm: float
    bad_path_mohm: int
    bad_pin_amps: float


class BlowupRow(CamelModel):
    ea_ev: float
    linearised_years: float
    linearised_ratio: float
    exact_years_to_ceiling: float


class SweepResult(CamelModel):
    """One conclusion and how much of the swept box it survives."""

    id: str
    statement: str
    holds_at_estimates: bool
    points_holding: int
    points: int
    # The part of the box whose 9.2 A temperature rise is within 30 K.
    compliant_holding: int
    compliant_points: int
    survives: bool


class ConnectorReport(CamelModel):
    title: str
    intro: str
    spec_note: str
    load_amps: float
    pin_rating_amps: float
    llcr_limit_mohm: float
    wire_mohm: float
    uneven_good_amps: float
    uneven_poor_amps: float
    peak_contact_mohm: float
    peak_contact_milliwatts: int
    even_contact_milliwatts: int
    run_amps: float
    contraction_bound: float
    gain_without_redistribution: float
    worse_pin_kelvin_per_mohm: float
    other_pin_kelvin_per_mohm: float
    critical_contact_mohm: int
    ceiling_contact_mohm: int
    rise_at_rating_k: float
    rise_limit_k: float
    crowding: list[CrowdingRow]
    uneven_needs: list[UnevenRow]
    blowup: list[BlowupRow]
    cases: list[AgingCase]
    results: list[SweepResult]
    assumptions: list[str]
