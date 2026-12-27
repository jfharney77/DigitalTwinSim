"""Data models for the NVIDIA Vera Rubin NVL72 compute-tray digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, matedConnections,
internalCablesInTray, cfInternalCables, ...), so the React frontend can
consume responses directly. None of the fields here camelize ambiguously
(no embedded digits or acronyms), so no explicit aliases are needed. If you
add one that does, pin it with ``Field(alias=...)`` and check
``frontend/src/types.ts`` by hand.

The subject is one compute tray of the NVIDIA Vera Rubin NVL72 rack (first
shown in March 2025 as "Vera Rubin NVL144", a name that counted GPU dies;
the shipping name counts GPU packages). Its one idea is that the tray has no
cables inside: every module blind-mates to a manifold and midplane
assembly. The
trace therefore carries a connection ledger, and one counter,
``internal_cables_in_tray``, which exists to be zero and is counted from the
ledger rather than asserted. Beside it runs a counterfactual: the same
modules joined the older way, one cable per medium.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "midplane",    # the manifold and midplane assembly every module mates to
    "compute",     # Vera Rubin superchip modules (2 Rubin GPUs + 1 Vera CPU each)
    "network",     # the two Type B front bays, drawn holding the ConnectX-9s
    "dpu",         # the Type C front bay, drawn holding the BlueField-4
    "power",       # the chassis's busbar clip (not a module)
    "liquid",      # the chassis's manifold run to the rear couplings
    "rackpower",   # rack side: the busbar
    "rackspine",   # rack side: the NVLink spine (cable cartridges)
    "rackcoolant", # rack side: the coolant manifold
    "fabric",      # outside the tray's face: scale-out network cabling
]

#: Kinds that belong to the rack or the room, not to the tray.
OUTSIDE_KINDS: frozenset[str] = frozenset(
    {"rackpower", "rackspine", "rackcoolant", "fabric"}
)
#: The one thing inside the tray that modules mate to.
BACKBONE_KINDS: frozenset[str] = frozenset({"midplane"})
#: In the tray but fixed in the chassis: never seated, never a join's
#: module end inside the tray.
CHASSIS_KINDS: frozenset[str] = frozenset({"power", "liquid"})

Medium = Literal["power", "data", "management", "coolant"]
Carrier = Literal["electrical", "fluid"]
# ``internal``: a module to the manifold and midplane assembly.
# ``edge``: something in the tray to something outside it.
ConnectionScope = Literal["internal", "edge"]
# How the join is made in the design being counted.
Join = Literal["blindmate", "cable", "hose"]
Design = Literal["midplane", "cabled"]

AssemblePhase = Literal[
    "kit",        # parts laid out; nothing seated
    "midplane",   # the manifold and midplane assembly seated in the tray
    "compute",    # the two superchip modules mated
    "frontbays",  # the three front-bay modules mated
    "test",       # every mate verified, the long stage
    "insert",     # the tray slid into the rack: edge mates
    "fabric",     # scale-out network cables plugged at the faceplate
    "run",        # in service
    "fault",      # one SuperNIC module reports errors
    "service",    # that module pulled and replaced
    "returned",   # back in service
    # The module-not-seated failure scenario's own steps (scenarios.py).
    # The happy path never emits them.
    "check-fails",  # the mate check finds one module missing and stops
    "held",         # the tray is held on the bench; nothing is cabled round it
    "reseat",       # the module is pulled and pushed home
    "retest",       # every mate verified, the long stage, this time passing
    # The midplane-fault scenario's own steps (scenarios.py); it also ends
    # its test on ``retest``.
    "drain",          # work moved off the tray; it stops serving
    "remove",         # the tray comes out of the rack
    "strip",          # all five modules out of the assembly
    "swap-assembly",  # the faulty manifold and midplane assembly lifted out
    "repopulate",     # the spare assembly seated, then the five modules
    "return",         # back in the rack and in service
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class TrayRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    # True for everything inside the tray's sheet metal. The frontend
    # derives the tray outline from this, so the boundary is data.
    in_tray: bool = True
    photo: Photo | None = None
    # Optional depth for the isometric view (future_enhancements/15), in
    # the map's own units: the underside's height above the floor, and how
    # tall the part is drawn. With neither, the map draws exactly as before.
    z: float | None = None
    height: float | None = None


class Connection(CamelModel):
    """One join the drawing stands for. ``scope`` and ``join`` are derived
    (see ``anatomy.scope_of`` and ``anatomy.join_of``), never hand-labelled.
    ``join`` is how the Vera Rubin (midplane) design makes it."""

    id: str
    source: str  # region id
    target: str  # region id
    carrier: Carrier
    # What the join carries. One blind-mate carries all of them; the cabled
    # counterfactual needs one cable per electrical medium.
    media: list[Medium]
    scope: ConnectionScope
    join: Join


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class TrayAnatomy(CamelModel):
    """One compute tray and the rack-side things it meets, annotated.
    ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[TrayRegion]
    connections: list[Connection] = Field(default_factory=list)
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class Ghost(CamelModel):
    """One internal join as the cabled counterfactual would make it: the
    cables or hoses a technician would fit where this tray has a blind mate.
    It is drawn as a faint dashed line and is never a part of this tray."""

    # Id of the internal connection in the anatomy's ledger.
    connection: str
    kind: Literal["cable", "hose"]
    # Cables (one per electrical medium) or hoses (supply and return).
    count: int = Field(ge=1)


class AssembleState(CamelModel):
    """One step of the tray's assembly and service; pure data."""

    step: int
    phase: AssemblePhase
    label: str
    description: str
    # Region ids lit at this step.
    active_regions: list[str]
    # Ids of every connection mated right now (not cumulative: a pulled
    # module's mate leaves the list until its replacement is seated).
    mated_connections: list[str]
    # Parts seated in the tray so far (the assembly plus modules), out of 6.
    parts_seated: int = Field(ge=0)
    # Module-to-assembly mates in place right now (IO and liquid).
    internal_mates: int = Field(ge=0)
    # Every mating action so far, including remakes during service.
    mates_made_total: int = Field(ge=0)
    # Cables inside the tray. Exists to be zero; counted from the ledger's
    # joins under the midplane design, not written down.
    internal_cables_in_tray: int = Field(ge=0)
    # Hoses inside the tray, counted the same way.
    internal_hoses_in_tray: int = Field(ge=0)
    # The counterfactual: the same seated modules joined one cable per
    # electrical medium and two hoses per coolant coupling.
    cf_internal_cables: int = Field(ge=0)
    cf_internal_hoses: int = Field(ge=0)
    # Tray-to-rack mates in place (busbar, NVLink spine x2, coolant).
    edge_mates: int = Field(ge=0)
    # Network cables plugged into the tray's faceplate. These are real
    # cables, outside the tray, and the counter is not zero.
    faceplate_cables: int = Field(ge=0)
    # Hands-on assembly time so far, seconds: parts seated x seat time.
    assembly_seconds: int = Field(ge=0)
    # The counterfactual's: the same seats plus every cable and hose.
    cf_assembly_seconds: int = Field(ge=0)
    # Hands-on time to replace the failed module, seconds (0 until service).
    service_seconds: int = Field(ge=0)
    cf_service_seconds: int = Field(ge=0)
    # Internal joins disturbed by the service action.
    mates_disturbed: int = Field(ge=0)
    cf_cables_disturbed: int = Field(ge=0)
    # Hoses the same service action undoes in the cabled counterfactual.
    cf_hoses_disturbed: int = Field(default=0, ge=0)
    # The counterfactual as drawable data (DCI-111): one entry per internal
    # connection mated right now that needs cables or hoses under the cabled
    # design. The counts sum to ``cf_internal_cables`` and
    # ``cf_internal_hoses`` on every step, by construction.
    cf_ghosts: list[Ghost] = Field(default_factory=list)
    # The serviced module's entries while a service action is counted. They
    # sum to ``cf_cables_disturbed`` and ``cf_hoses_disturbed``, except on
    # the midplane-fault trace: its cabled comparison is one faulty cable that
    # is not any particular join of the ledger, so none is drawn.
    cf_ghosts_disturbed: list[Ghost] = Field(default_factory=list)
    # Internal connection ids mated since the last whole-tray test: every
    # mated one before the test, none after it, and the replacement's two
    # after the swap, because this trace has no re-test step.
    unverified_mates: list[str] = Field(default_factory=list)
    # DCI-254: mating cycles spent on the most-used internal connector of the
    # assembly, and the rated cycles it is set against (an estimate). Both are
    # filled in by ``wear.with_wear`` from ``mated_connections``.
    cycles_used_max: int = Field(default=0, ge=0)
    cycles_rated: int = Field(default=0, ge=0)
    tray_tested: bool
    tray_in_rack: bool
    tray_serving: bool
    # Illustrative clock, seconds since the kit was laid out.
    elapsed_seconds: int = Field(ge=0)
    # UI dwell ticks; the long stage (verifying every mate) gets the most.
    cycle_cost: int = 1


MateCheck = Literal["not-run", "failed", "passed"]


class SeatCheckState(AssembleState):
    """A step of the module-not-seated failure trace: the same ledger, plus
    what the mate check found."""

    # Internal mates the finished tray must have, from the connection ledger.
    mates_expected: int = Field(ge=0)
    # Internal mates the last check found in place (0 before any check).
    mates_verified: int = Field(ge=0)
    # Modules the tray should hold, and how many answered the last check.
    modules_expected: int = Field(ge=0)
    modules_detected: int = Field(ge=0)
    # Region ids of modules in their bay but not mated to the assembly.
    modules_not_seated: list[str] = Field(default_factory=list)
    mate_check: MateCheck = "not-run"
    # Main power sequenced to the modules. False until a check has passed.
    main_power_applied: bool = False
    # Whole-tray checks run so far, the failed one included.
    checks_run: int = Field(ge=0)


class ScenarioInfo(CamelModel):
    """One trace this twin can play: the assembly, or its failure."""

    id: str
    name: str
    summary: str
    # The one number the scenario is about, in the UI's words.
    hero_metric: str
    # What is documented and what is this twin's reading.
    basis: str
    sources: list[SourceLink] = Field(default_factory=list)


class FaultRow(CamelModel):
    """One cell of the midplane-fault comparison: one fault, one design."""

    fault: Literal["bay-module", "assembly"]
    design: Design
    fault_label: str
    design_label: str
    hands_on_seconds: int = Field(ge=0)
    # Internal joins the repair breaks and remakes, in words and as a number
    # (blind mates under the midplane design, cables plus hoses when cabled).
    joins_disturbed: int = Field(ge=0)
    joins_text: str
    # Liquid connections of the ledger that the repair opens.
    liquid_joins_opened: int = Field(ge=0)
    spare: str


class Arithmetic(CamelModel):
    """The constants the counters are computed from, served so the UI does
    not hard-code them."""

    seat_seconds: int
    cable_seconds: int
    hose_seconds: int
    parts: int
    internal_mates: int
    cf_cables: int
    cf_hoses: int
    assembly_seconds: int
    cf_assembly_seconds: int


class Rating(CamelModel):
    """Rated mating cycles of one kind of connector (DCI-254)."""

    id: Literal["io", "liquid", "edge"]
    label: str
    cycles: int = Field(gt=0)
    basis: Literal["source", "estimate"]
    note: str
    # What the figure was read from; None for a bare estimate.
    source: SourceLink | None = None


class WearRow(CamelModel):
    """One service habit, per bay slot."""

    id: str
    label: str
    reseats_per_year: float = Field(ge=0)
    cycles_per_year: float = Field(gt=0)
    years_to_budget: float = Field(ge=0)
    # Shown in the table; the rest are only choices in the picker.
    in_table: bool


class WearBudget(CamelModel):
    """The assembly's mates as a cycle budget (``app/wear.py``)."""

    ratings: list[Rating]
    # The lower of the two internal ratings: one reseat spends both connectors.
    cycles_rated: int
    # Cycles already used by the mate made when the tray was built.
    factory_cycles: int
    # An estimate.
    replacements_per_year: float
    rows: list[WearRow]
    note: str


class AssembleResponse(CamelModel):
    trace: list[AssembleState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared HeroCounter, LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    arithmetic: Arithmetic | None = None
    # The landing page's prose, leveled like every other block of text in
    # the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""
    # DCI-254: rated cycles against service habits.
    wear: WearBudget | None = None


class SeatCheckResponse(CamelModel):
    """``GET /api/assemble?scenario=module-not-seated``."""

    scenario: ScenarioInfo
    trace: list[SeatCheckState]
    viz: Viz | None = None
    arithmetic: Arithmetic | None = None
    intro_title: str = ""
    intro: str = ""


class MidplaneFaultResponse(CamelModel):
    """``GET /api/assemble?scenario=midplane-fault``."""

    scenario: ScenarioInfo
    trace: list[AssembleState]
    viz: Viz | None = None
    arithmetic: Arithmetic | None = None
    intro_title: str = ""
    intro: str = ""
    # The two faults side by side for both designs.
    comparison: list[FaultRow]
    comparison_note: str


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to rack-scale
    # systems; spell out jargon (midplane, blind mate, DPU, ...) on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Regions this category slots into (ids from anatomy.py).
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


# --- Spare trays in the NVLink domain (DCI-263, app/spares.py) --------------


class SpareInput(CamelModel):
    """One input of the spares model, with what it rests on."""

    id: str
    label: str
    value: float
    unit: str
    # "source": a figure read from the linked page. "derived": arithmetic on
    # sourced figures, for a different machine. "estimate": this twin's.
    basis: Literal["source", "derived", "estimate"]
    note: str
    source: SourceLink | None = None


class SpareRate(CamelModel):
    id: str
    label: str
    multiplier: float
    fail_per_day: float
    mtbf_days: float


class SpareRepair(CamelModel):
    hours: float
    label: str


class SpareRow(CamelModel):
    """A job laid out on ``trays_used`` of the rack's trays."""

    trays_used: int
    spares: int
    # A(m): share of time at least ``trays_used`` trays are up.
    can_run: float
    # Young's first-order checkpoint interval, hours.
    tau_hours: float
    # W(m): share of running time spent on checkpoints, lost work and restarts.
    waste: float
    # G(m) = (m/n) A(m) (1 - W(m)): useful work as a share of the whole rack.
    goodput: float


class SpareCase(CamelModel):
    rate_id: str
    fail_per_day: float
    repair_hours: float
    crews: int
    rows: list[SpareRow]
    # The trays_used with the highest goodput.
    best_trays_used: int
    # Share of time 0, 1, 2 and 3 trays are down.
    down_shares: list[float]


class SpareCrossover(CamelModel):
    """The repair time at which holding one more tray back starts to pay."""

    rate_id: str
    crews: int
    from_trays: int
    to_trays: int
    # None when goodput never crosses between 1 and 2,000 hours.
    repair_hours: float | None
    # The small-rho rule of thumb for the same crossover, for comparison.
    rule_of_thumb_hours: float


class SpareQuestion(CamelModel):
    prompt: str
    answer: str


class SparesResponse(CamelModel):
    """``GET /api/spares``: every figure is an estimate built on the inputs."""

    trays: int
    gpus_per_tray: int
    title: str
    intro: str
    inputs: list[SpareInput]
    rates: list[SpareRate]
    repairs: list[SpareRepair]
    crew_choices: list[int]
    default_rate_id: str
    default_repair_hours: float
    default_crews: int
    cases: list[SpareCase]
    crossovers: list[SpareCrossover]
    # The case for the caller's own query parameters, when any was sent.
    custom: SpareCase | None = None
    question: SpareQuestion
    note: str
    limits: list[str]
