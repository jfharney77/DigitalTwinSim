"""Data models for the Dell PowerEdge R6725 digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, heatToLiquidWatts, faceVelocityMs,
...), so the React frontend can consume responses directly. Field names that
carry a digit are spelled so the camelizer is unambiguous: ``..._two_u_ms``
becomes ``...TwoUMs``; check frontend/src/types.ts by hand if you add one.

The subject is a 1U two-socket server: two AMD EPYC 9005 processors of up to
500 W each. The one idea is that **the processor you pick is also the
cooling you pick**. Dell's thermal restriction matrix names, for every
processor in every drive chassis, either a fan type and an inlet limit or
the words "Require DLC". The trace walks one order from the pick to that
verdict and then runs the box, with ``heatToLiquidWatts + heatToAirWatts ==
systemWatts`` on every step.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_serializer

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "cpu",         # an AMD EPYC 9005 processor
    "coldplate",   # what sits on a processor: a heat sink, or a DLC module
    "coolant",     # the coolant tubes to the rear (DLC builds only)
    "dimm",        # a processor's twelve DDR5 DIMM slots, one per channel
    "cooling",     # the fan wall: four dual-fan modules
    "storage",     # the front drive bays
    "boot",        # the BOSS-N1 boot module
    "network",     # the OCP NIC 3.0 card
    "management",  # the DC-SCM card that carries iDRAC
    "riser",       # the PCIe riser slots
    "power",       # the two power supplies
]

# Phases, in order. Three happen on the configurator before the box exists;
# three happen in the rack.
CoolingPhase = Literal[
    "pick-cpu",        # two processors are chosen
    "thermal-config",  # Dell's matrix answers: a fan type, or liquid
    "ambient-class",   # the room's ASHRAE class is applied
    "power-on",        # standby, then the host comes up
    "load",            # package power ramps to TDP
    "steady",          # the heat split, settled
]

VerdictKind = Literal["air", "air-restricted", "dlc-required", "not-supported", "not-listed"]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class ServerRegion(CamelModel):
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


class ServerAnatomy(CamelModel):
    """The server drawn as a block map. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[ServerRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class TableConflict(CamelModel):
    """Table 37 and the chassis's air table giving different A2 answers for
    one processor. The verdict is Table 37's."""

    matrix_table: str
    matrix_kind: VerdictKind
    matrix_max_inlet_c: int | None
    air_table: str
    air_kind: VerdictKind
    air_max_inlet_c: int | None
    # Both readings in one sentence, at the reading level.
    note: str


def _omit_agreement(data: dict) -> dict:
    """``conflict`` is on the wire only where the tables disagree."""
    if data.get("conflict") is None:
        data.pop("conflict", None)
    return data


class VerdictCell(CamelModel):
    """Dell's answer for one processor in one chassis at one ASHRAE class."""

    chassis_id: str
    ashrae: str
    kind: VerdictKind
    # "STD", "HPR Silver", "HPR Platinum", or "" where Dell names no fan.
    fan: str
    # The inlet limit Dell states for the cell; None where it states none.
    max_inlet_c: int | None
    # Set on an ``alternatives`` cell where Dell's two tables disagree.
    conflict: TableConflict | None = None

    @model_serializer(mode="wrap")
    def _serialize(self, handler):
        return _omit_agreement(handler(self))


class Order(CamelModel):
    """The order the trace follows, and what Dell's tables say about it.
    Every field is a table lookup or a count, except the two marked
    illustrative."""

    cpu_model: str
    cpu_cores: int
    cpu_tdp_watts: int
    cpu_group: str
    chassis_id: str
    chassis_label: str
    drive_bays: int
    ashrae: str
    class_max_inlet_c: int
    verdict: VerdictCell
    # True iff the verdict for this processor, chassis and class is "Require DLC".
    dlc_required: bool
    # True when the order cannot be built as picked on what Dell publishes.
    refused: bool
    # One plain sentence: which table row decided it.
    reason: str
    # What else the class takes away (Tables 38 to 44), empty at A2.
    conditions: list[str]
    dimm_slots: int
    dimm_gb: int
    memory_gb: int
    # Illustrative: chosen from the store's ratings to carry the modelled
    # peak, which is itself illustrative. 0 when the order is refused.
    psu_watts: int
    psu_mode: str
    # The same processor in every chassis at every class: 24 cells.
    alternatives: list[VerdictCell]
    # The second reading for this order's own cell; absent where the tables
    # agree (and at A3 and A4).
    conflict: TableConflict | None = None

    @model_serializer(mode="wrap")
    def _serialize(self, handler):
        return _omit_agreement(handler(self))


ChangeKind = Literal["cpu", "chassis", "class"]


class Move(CamelModel):
    """One other order Dell's tables allow on air, and what moving to it
    changes (``app/nearest.py``). Every field is a table lookup or a
    difference of two counts."""

    cpu_model: str
    cpu_cores: int
    cpu_tdp_watts: int
    chassis_id: str
    chassis_label: str
    drive_bays: int
    ashrae: str
    cell: VerdictCell
    # Against the order asked about: positive is more.
    cores_delta: int
    bays_delta: int
    # The cell's inlet ceiling: 30 for a ** cell, else the class maximum.
    inlet_cap_c: int
    changes: list[ChangeKind]
    # The chassis takes a different drive type (2.5-inch, 3.5-inch, E3.S, none).
    drive_type_changed: bool
    # One sentence naming the table the cell was read from.
    note: str


class NearestResponse(CamelModel):
    """``/api/nearest``: the order asked about, and the nearest air orders."""

    cpu: str
    chassis: str
    ashrae: str
    verdict: VerdictCell
    class_max_inlet_c: int
    # What was held fixed in the search.
    keep: list[ChangeKind]
    # Ranked, cheapest first. Empty when the order is already on air.
    moves: list[Move]
    # The cheapest move per set of changes whose cell allows the class
    # maximum. Empty when the order already does.
    full_class: list[Move]
    # Leveled prose: how the list is ranked, and why cores do not decide.
    ranking: str
    explain_title: str
    explain: str


class NearestRequest(CamelModel):
    """The body of ``POST /api/nearest``. Defaults are the default order,
    with the room class held fixed."""

    cpu: str = "9755"
    chassis: str = "10x25"
    ashrae: str = "A2"
    keep: list[str] = Field(default_factory=lambda: ["class"])


class CoolingState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: CoolingPhase
    label: str
    description: str
    # Region ids lit at this step.
    active_regions: list[str]
    # Where the watts come from. Processor watts are a share of Dell's TDP;
    # the other three are illustrative.
    cpu_watts: int
    memory_watts: int
    drives_watts: int
    other_watts: int
    system_watts: int
    # Where they go. The two always sum to ``system_watts``.
    heat_to_liquid_watts: int
    heat_to_air_watts: int
    # The processor's share of each sink (the ledger's bands).
    cpu_to_liquid_watts: int
    cpu_to_air_watts: int
    # DLC modules fitted: 0 until the matrix has answered, then 0 or 2.
    cold_plates: int
    # The air needed to carry ``heat_to_air_watts`` at the illustrative
    # temperature rise, and its speed through the whole 1U face and through
    # a face twice as tall.
    airflow_m3h: float
    face_velocity_ms: float
    face_velocity_two_u_ms: float
    # The same speed through the 1U face if every watt had to leave in air.
    all_air_velocity_ms: float
    # Illustrative wall-clock seconds since the order was opened.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (reaching steady temperature) gets more.
    cycle_cost: int = 1


class CoolingResponse(CamelModel):
    order: Order
    trace: list[CoolingState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    # The trace page's landing prose, leveled like every other block of text
    # (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


# DCI-320: "constant" is the 1.2 kg/m^3 every served trace uses; "ideal-gas"
# is dry air at the order's class limit.
AirModel = Literal["constant", "ideal-gas"]


class OrderRequest(CamelModel):
    """The body of ``POST /api/cooling``: one processor, chassis and class,
    by the ids ``GET /api/options`` lists. Defaults are the default order."""

    cpu: str = "9755"
    chassis: str = "10x25"
    ashrae: str = "A2"
    # Left out of serialization on "constant", so the orders the use cases
    # carry are unchanged.
    air_model: AirModel = "constant"

    @model_serializer(mode="wrap")
    def _omit_default_air_model(self, handler):
        data = handler(self)
        if self.air_model == "constant":
            data.pop("air_model", None)
            data.pop("airModel", None)
        return data


class CpuOption(CamelModel):
    model: str
    cores: int
    tdp_watts: int
    # False for a processor the store lists and the manual's matrix does not.
    in_matrix: bool


class ChassisOption(CamelModel):
    id: str
    label: str
    drive_bays: int


class ClassOption(CamelModel):
    id: str
    min_c: int
    max_c: int


class Options(CamelModel):
    """What ``GET /api/cooling`` accepts, so the UI hard-codes none of it."""

    cpus: list[CpuOption]
    chassis: list[ChassisOption]
    classes: list[ClassOption]
    default_cpu: str
    default_chassis: str
    default_ashrae: str
    # Dell's configurator line, quoted with its source.
    store_heatsink_line_watts: int
    store_heatsink_line_source: str


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to the product; spell
    # out Dell, AMD and cooling jargon on first use.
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
    # The order the trace page opens for this use case.
    order: OrderRequest | None = None
