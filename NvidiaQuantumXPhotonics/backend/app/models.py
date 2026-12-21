"""Data models for the NVIDIA co-packaged-optics switch twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, portsUp, pluggableTransceivers,
cfPluggableTransceivers, lasersLit, opticsWatts, regionIds, ...), so the React
frontend can consume responses directly.

The subject is NVIDIA's co-packaged-optics (CPO) switch family: Quantum-X
Photonics (InfiniBand, the Q3450-LD, shipping since early 2026) and
Spectrum-X Ethernet Photonics (SN6810 and SN6800). The twin is built on the
Q3450-LD because its internals are the ones NVIDIA has published. The one
idea: the pluggable transceiver is deleted. The optical engine sits on the
switch package beside the ASIC, the light comes from external laser source
modules in the faceplate, and the electrical path from ASIC to optics shrinks
from a board trace plus a DSP-retimed module to under half an inch. The trace
carries both builds side by side: the real one (``pluggable_transceivers``,
``lasers_lit`` ...) and the counterfactual (``cf_*``) of the same 144 ports
built with pluggable modules, as on the Quantum-X800 Q3400-RA.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, SerializerFunctionWrapHandler, model_serializer

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "cooling",    # the liquid loop: the whole switch is liquid cooled
    "power",      # the 48 V DC busbar feed
    "asic",       # one Quantum-X800 switch ASIC on its package (one of four)
    "engine",     # an optical sub-assembly: three silicon-photonics engines
    "fiber",      # fibre inside the chassis: data lanes out, laser light in
    "ghost",      # what a pluggable switch needs here: drawn, never built
    "faceplate",  # the 144 MPO fibre connectors
    "laser",      # the external laser source (ELS) modules
    "farend",     # the fibre plant and whatever is at the other end
    "package",    # the other three ASIC packages, drawn as one block
]

# Phases, in order. The first half follows light and one bit out through a
# port; then the ledger; then the two failures that price the idea.
LightPhase = Literal[
    "dark",        # racked, plumbed and cabled, no light
    "power",       # coolant flowing, busbar live, ASICs up
    "light",       # the external laser sources switch on
    "serdes",      # a bit crosses the package: under half an inch of copper
    "modulate",    # a micro-ring modulator puts the bit on the light
    "faceplate",   # out through a fibre connector, with no transceiver
    "link",        # the far end answers; 144 ports up
    "ledger",      # the power and loss ledger against the pluggable build
    "laserswap",   # a laser module fails and is swapped at the faceplate
    "enginefault", # an optical sub-assembly fails: no faceplate swap exists
    "steady",      # repaired and carrying traffic
    "resiliency",  # a year on: what the ten-times claim needs (DCI-130)
    # The laser-source-fails scenario's own phases (app/scenarios.py). The
    # happy path never reaches them.
    "laserfault",  # one external laser source stops emitting
    "located",     # telemetry names the module and its eight connectors
    "servicecall", # the owner waits for NVIDIA service; nothing is opened
    "extract",     # the module is pulled at the faceplate, system powered
    "inspect",     # the fibre connector is scoped and cleaned
    "seat",        # the replacement module is seated
    "relit",       # the eight links retrain
    "restored",    # 144 ports up; the chassis was never opened
    # The one-port-dark scenario's phases (TI-067). Which of them a branch
    # reaches depends on the cause.
    "porterror",   # one port stops; the switch says which
    "clean",       # clean and reseat the connector at the faceplate
    "movefibre",   # trade fibres with a working port
    "loopback",    # a loop plug says which side of it the fault is on
    "moduleswap",  # NVIDIA service replaces the laser module, as a test
    "verdict",     # the part is named, or cannot be separated further
    # The thermal scenario's phases (DCI-238, app/thermal.py).
    "fulltraffic", # every ring locked, the ASICs at full traffic
    "trafficstop", # traffic stops: the steepest the rings ever cool
    "coldsoak",    # idle long enough to settle: the coldest the rings get
    "burst",       # traffic returns at once: the steepest they ever warm
    "hotsoak",     # settled at full traffic on a warm supply: the hottest
    "ringledger",  # the three mechanisms against their limits
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class SwitchRegion(CamelModel):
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


class SwitchAnatomy(CamelModel):
    """The switch map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[SwitchRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class Resiliency(CamelModel):
    """Expected port-hours lost per switch per year, both builds, on the
    estimated rates in ``constants.py`` (``app/availability.py``, DCI-130).
    Carried by the ``resiliency`` step only. Every figure is conditional on
    those estimates."""

    # This build, with engines that never fail: its laser modules alone.
    port_hours_per_year: float = Field(ge=0)
    # The same 144 ports on pluggable modules.
    cf_port_hours_per_year: float = Field(ge=0)
    # cf over ours at an engine rate of zero: the most the estimates allow.
    resiliency_ratio: float = Field(ge=0)
    # What each FIT of engine failure rate adds to this build's loss.
    port_hours_per_engine_fit: float = Field(ge=0)
    # The engine rate, in FIT, above which this build loses more than the
    # pluggable one.
    engine_fit_for_parity: float | None = None
    # The engine rate at or below which the ratio reaches 10; None when no
    # engine rate reaches it.
    engine_fit_for_ten_x: float | None = None


class RingSide(CamelModel):
    """The 576 rings of one build at one moment of the thermal scenario.
    The model's numbers, on the estimates in ``app/ring_constants.py``."""

    asic_watts: int
    # Kelvins from the temperature the rings were set up at.
    kelvin: float
    # Steepest rate of change at this step, K/s; 0 once settled.
    ramp_k_per_s: float
    # How far the lock trails that ramp, in kelvins.
    lag_k: float
    heater_watts: float
    # Rings whose heater is at one end of its range.
    lanes_out_of_range: int = Field(ge=0, le=576)
    # Rings that have lost more than the twin's 1 dB threshold.
    lanes_faded: int = Field(ge=0, le=576)
    # Rings whose slope has changed sign. Exists to be 0 with liquid.
    lanes_flipped: int = Field(ge=0, le=576)
    # None when a ring has flipped: the loss is then not a number of dB.
    worst_penalty_db: float | None = None
    # Further cooling the worst ring could take, unlocked, before it flips.
    ring_lock_margin_k: float = Field(ge=0)


class RingThermal(CamelModel):
    liquid: RingSide
    air: RingSide


class LightState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: LightPhase
    label: str
    description: str
    # Region ids on the map lit up at this step.
    active_regions: list[str]
    # 800 Gb/s ports carrying traffic, of 144.
    ports_up: int = Field(ge=0, le=144)
    # The hero counter. Pluggable transceivers in the switch's optical path:
    # computed from the path model, and it exists to be 0.
    pluggable_transceivers: int = Field(ge=0, le=0)
    # The same 144 ports on pluggable optics: one twin-port module per cage.
    cf_pluggable_transceivers: int = Field(ge=0)
    # Lasers switched on: 144 in the external sources, against one per lane.
    lasers_lit: int = Field(ge=0)
    cf_lasers_lit: int = Field(ge=0)
    # Electrical loss between ASIC and optics, in dB (NVIDIA's figures); 0
    # until the trace reaches that part of the path.
    electrical_loss_db: int = Field(ge=0)
    cf_electrical_loss_db: int = Field(ge=0)
    # Optics power for the whole switch, in watts: the twin's arithmetic on
    # NVIDIA's per-interface figures.
    optics_watts: int = Field(ge=0)
    cf_optics_watts: int = Field(ge=0)
    # Ports taken down by the failure a step shows, in each build.
    ports_down: int = Field(ge=0)
    cf_ports_down: int = Field(ge=0)
    # Whether the repair the step needs can be made at the faceplate with the
    # switch running. False on exactly one step.
    repair_at_faceplate: bool = True
    # Illustrative seconds since the switch was powered.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (the sub-assembly fault) gets the most.
    cycle_cost: int = 1
    # Failure-scenario fields (app/scenarios.py). All sit at their
    # nothing-is-wrong defaults on every step of the happy path.
    # Which of the 18 laser modules has failed, 1 to 18; None when none has.
    failed_els: int | None = None
    # Minutes the failed module's slot has stood empty. NVIDIA's manual
    # allows at most 30.
    slot_empty_minutes: int = Field(default=0, ge=0, le=30)
    # The outage as a running count: ports down times minutes down.
    port_minutes_lost: int = Field(default=0, ge=0)
    # Drawing fields (DCI-126): which marks on the map a failure touches.
    # The sub-assembly that has failed, as a region id; None when none has.
    failed_osa: str | None = None
    # Port indices, 0 to 143, that are down and come back with a faceplate
    # repair (a laser module), and those that do not (a sub-assembly).
    # Together they are exactly ``ports_down`` ports. Which ports sit behind
    # which unit is the twin's reading (``engine.ports_of``): NVIDIA
    # publishes no slot-to-connector table.
    dark_ports: list[int] = Field(default_factory=list)
    crossed_ports: list[int] = Field(default_factory=list)
    # The resiliency model's result (DCI-130); None on every step but the
    # ``resiliency`` one.
    resiliency: Resiliency | None = None
    # The ring-lock model's numbers (DCI-238). Left out of the wire form when
    # unset, so every trace but the thermal scenario's is byte for byte what
    # it was before the field existed.
    thermal: RingThermal | None = None

    @model_serializer(mode="wrap")
    def _drop_unset_thermal(self, handler: SerializerFunctionWrapHandler):
        data = handler(self)
        if isinstance(data, dict) and data.get("thermal", 0) is None:
            del data["thermal"]
        return data


class Arithmetic(CamelModel):
    """The constants the trace is computed from, served so the UI can show
    the sums rather than assert them."""

    ports: int
    lanes: int
    asic_packages: int
    optical_sub_assemblies: int
    optical_engines: int
    els_modules: int
    lasers: int
    cf_modules: int
    cf_lasers: int
    ports_per_els: int
    ports_per_sub_assembly: int
    ports_per_module: int
    watts_per_interface: int
    cf_watts_per_interface: int
    optics_watts_saved: int
    electrical_loss_db: int
    cf_electrical_loss_db: int
    loss_ratio: int
    switch_watts: int
    cf_switch_watts: int
    switch_watts_saved: int
    switch_watts_not_itemised: int


class LightpathResponse(CamelModel):
    trace: list[LightState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared HeroCounter, LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    arithmetic: Arithmetic
    # The trace page's landing prose, leveled like every other block of text
    # in the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""
    # Which scenario this trace is; "healthy" is the original happy path.
    scenario: str = "healthy"


class Scenario(CamelModel):
    """One selectable trace. ``sources`` back the failure's behaviour."""

    id: str
    name: str
    summary: str
    # Page prose that belongs to the scenario, leveled like everything else:
    # the paragraph over the map, the note under the telemetry panel (which
    # says what is documented and what is this twin's reading), and the
    # playback hint.
    intro: str = ""
    telemetry_note: str = ""
    playback_hint: str = ""
    phases: list[str]
    sources: list[SourceLink] = Field(default_factory=list)


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to co-packaged optics;
    # spell out jargon (SerDes, DSP, MPO, ELS ...) on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Map regions this category lives in (ids from anatomy.py).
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


# --- the resiliency model (app/availability.py, DCI-130) ----------------------


class ResiliencyRate(CamelModel):
    """One failure rate or repair time. All are estimates; ``basis`` says
    why the value is what it is."""

    id: str
    label: str
    unit: str
    value: float
    # Slider range. ``slider`` is False for the rates the page holds fixed.
    min: float
    max: float
    step: float
    slider: bool = False
    basis: str
    blurb: str


class ResiliencyCounts(CamelModel):
    """The part counts the closed forms use, all from engine functions."""

    ports: int
    modules: int
    lasers_per_module: int
    ports_per_module: int
    lasers: int
    els_modules: int
    ports_per_laser: int
    ports_per_els: int
    engines: int
    ports_per_osa: int


class ResiliencyResult(CamelModel):
    """The model at one set of rates. Port-hours lost per switch per year."""

    pluggable_lasers: float
    pluggable_electronics: float
    cpo_lasers: float
    cpo_els: float
    cpo_engines: float
    pluggable: float
    cpo_faceplate: float
    cpo: float
    ratio: float
    ceiling_ratio: float
    port_hours_per_engine_fit: float
    engine_fit_for_parity: float | None = None
    engine_fit_for_ten_x: float | None = None
    # Part failures a year, pluggable over co-packaged, whatever each costs.
    incident_ratio: float


class BreakEvenRow(CamelModel):
    module_fit: float
    osa_dark_hours: float
    ceiling_ratio: float
    engine_fit_for_parity: float | None = None
    engine_fit_for_ten_x: float | None = None


class SourceRead(CamelModel):
    """A page opened while looking for rates, and why it is not one."""

    label: str
    url: str
    says: str
    is_not: str


class ResiliencyResponse(CamelModel):
    title: str
    summary: str
    # Whether the ten-times claim survives, in one paragraph.
    verdict: str
    # What the model leaves out or assumes, one sentence each.
    assumptions: list[str]
    rates: list[ResiliencyRate]
    counts: ResiliencyCounts
    # The model at the default rates.
    result: ResiliencyResult
    table: list[BreakEvenRow]
    # Engine-hours of failure-free running needed to show, at 95%
    # confidence, an engine rate no higher than the parity rate.
    engine_hours_to_show_parity: float | None = None
    hours_per_year: int
    fit_hours: int
    sources: list[SourceRead] = Field(default_factory=list)


# --- fault finding from the dark-port count (app/diagnosis.py, TI-067) --------


class DecisionRow(CamelModel):
    ports_down: int = Field(ge=1)
    candidates: list[str]
    first_action: str
    field_repair: str


class DiagnosisCause(CamelModel):
    """One true cause the reader can pick, with both builds' sequences."""

    id: str
    label: str
    verdict: str
    part_replaced: str
    steps: list[str]
    pluggable_steps: list[str]


class DiagnosisResponse(CamelModel):
    title: str
    summary: str
    table: list[DecisionRow]
    causes: list[DiagnosisCause]
    notes: list[str]
    sources: list[SourceLink] = Field(default_factory=list)


# --- why liquid: the ring-lock model (app/ringlock.py, DCI-238) ---------------


class RingConstantRow(CamelModel):
    label: str
    unit: str
    value: float
    low: float
    high: float
    estimated: bool
    source: str
    url: str = ""


class MechanismBar(CamelModel):
    """One candidate reason for liquid, against its own limit."""

    id: str
    label: str
    unit: str
    limit: float
    limit_label: str
    liquid: float
    air: float
    # value / limit for each build; at or above 1 the limit is passed.
    liquid_share: float
    air_share: float
    basis: str


class CurvePoint(CamelModel):
    kelvin: float
    # dB lost by a ring whose lock has stopped; None once it has flipped.
    heated: float | None = None
    # The same ring at vanishing optical power, with no self-heating.
    unheated: float | None = None


class RingCase(CamelModel):
    id: str
    label: str
    note: str
    linewidth_pm: int
    bias_pm: int
    flip_k: float
    flip_k_unheated: float
    reach_k: float
    # Self-heating's resistance to drift at the bias point; 1 is none.
    stiffness: float
    red_side_limit_mw: float
    air_out_of_range: int
    air_faded: int
    air_flipped: int
    mechanisms: list[MechanismBar]
    curve: list[CurvePoint]


class RingPowerRow(CamelModel):
    bus_mw: float
    flip_k: float
    tolerance_cooling_k: float
    tolerance_warming_k: float
    air_out_of_range: int
    air_faded: int
    air_flipped: int


class RingSweepRow(CamelModel):
    q: int
    drift_pm_per_k: int
    # An unlocked, unheated ring's cooling to the flip.
    flip_k_unheated: float
    reach_k: float
    loop_hz_needed: float
    watts_share: float
    liquid_reach_share: float
    air_reach_share: float


class HeaterRow(CamelModel):
    label: str
    mw_per_ring: float
    watts_all_rings: float
    budget_share: float
    within_range: bool


class RingSource(CamelModel):
    label: str
    url: str
    settles: str


class RingLockResponse(CamelModel):
    title: str
    summary: str
    verdict: str
    basis: str
    lanes: int
    budget_watts: int
    liquid_band_k: float
    air_band_k: float
    # Cooler resistance at which each build's band equals the heater's reach.
    liquid_sink_at_reach: float
    air_sink_at_reach: float
    worst_ramp_k_per_s: float
    cases: list[RingCase]
    power_rows: list[RingPowerRow]
    sweep: list[RingSweepRow]
    heater_rows: list[HeaterRow]
    assumptions: list[str]
    constants: list[RingConstantRow]
    sources: list[RingSource]
