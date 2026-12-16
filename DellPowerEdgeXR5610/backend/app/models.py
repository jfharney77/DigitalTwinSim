"""Data models for the Dell PowerEdge XR5610 digital twin.

Same conventions as the other twins: snake_case in Python, camelCase over
the wire. The subject is a 1U short-depth single-socket edge server sold in
two chassis that cannot be converted into each other, front accessed and
rear accessed. The one idea: **which way it faces is a thermal choice made
on the order form.** Dell's thermal restriction matrix gives the same parts
different ceilings in the two chassis; the trace orders one build, racks it,
powers it from a -48 V DC plant and warms the cabinet to its line, with
``partsRunningAboveTheirLine`` held at 0 on every step.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, SerializerFunctionWrapHandler, model_serializer

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "cpu",         # the one Xeon processor and its heat sink
    "dimm",        # a bank of four DDR5 DIMM slots
    "gpu",         # a PCIe Gen5 x16 slot holding a 75 W accelerator
    "storage",     # the 2.5-inch drive bays
    "boot",        # the BOSS-N1 boot module
    "network",     # the OCP 3.0 slot
    "management",  # iDRAC
    "cooling",     # the six cold-swap fans
    "power",       # a power supply
    "filter",      # the bezel and its dust filter
]

OrderPhase = Literal[
    "order",     # the build is picked, then the chassis: once, for good
    "rack",      # racked with its cables on the side the chassis puts them
    "power-on",  # fed from the -48 V DC plant, both supplies online
    "warm",      # the cabinet warms toward the build's line
    "filter",    # the bezel's pressure sensor asks for a filter change
    "psu-failed",  # scenario psu-fail only: one supply stops
    "cooled",      # scenario psu-fail only: the cabinet brought down to the line
    "replaced",    # scenario psu-fail only: the pair is whole again
]

Chassis = Literal["front", "rear"]


#: Fields only the ``psu-fail`` scenario sets. Left out of the answer when
#: unset, so the default order is byte-for-byte what it was (TI-035).
_SCENARIO_ONLY = {
    "server_up", "serverUp", "ceiling_now_c", "ceilingNowC", "failed_supply", "failedSupply",
    "parts_above_their_line", "partsAboveTheirLine", "scenario", "supply_rows", "supplyRows",
}


class _DropUnsetScenarioFields:
    @model_serializer(mode="wrap")
    def _drop_unset(self, handler: SerializerFunctionWrapHandler):
        data = handler(self)
        if isinstance(data, dict):
            for key in [k for k in data if k in _SCENARIO_ONLY and data[k] is None]:
                del data[key]
        return data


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


class PartLine(CamelModel):
    """One part's own ceiling in each chassis, from Dell's tables."""

    part_id: str
    name: str
    kind: str
    region_ids: list[str] = Field(default_factory=list)
    front_c: float | None       # None: no row, or not supported at any class
    rear_c: float | None
    front_table: str
    rear_table: str
    in_build: bool = False


class BuildRow(CamelModel):
    """One pinned build in both chassis."""

    id: str
    name: str
    parts: list[str]
    front_c: float | None
    rear_c: float | None
    orientation_cost_c: float | None
    front_binding: list[str]
    rear_binding: list[str]
    why: str


class OrderState(_DropUnsetScenarioFields, CamelModel):
    """One step of the trace, as pure data."""

    step: int
    phase: OrderPhase
    label: str
    description: str
    active_regions: list[str]
    # The chassis this order is built in; decided at step 1 and never again.
    chassis: str
    chassis_chosen: bool
    altitude_m: int
    # Cabinet inlet temperature, °C. 0 before the server is racked.
    ambient_c: float
    # This build's ceiling in this chassis, and in the other one.
    ceiling_c: float
    other_ceiling_c: float
    orientation_cost_c: float
    binding_parts: list[str]
    headroom_c: float
    # Parts whose own ceiling equals the ambient on this step.
    parts_at_their_line: list[str]
    # The hero counter: exists to be 0 in the chassis ordered.
    parts_running_above_their_line: int
    # The same build at the same ambient in the other chassis.
    other_chassis_parts_above_their_line: int
    # Power: the -48 V DC feed and the supplies online.
    feed: str
    psus_online: int
    # The front-accessed bezel's pressure sensor; false in the rear chassis.
    filter_change_due: bool
    cycle_cost: int = 1
    # Scenario psu-fail only. ceiling_c stays the ordered build's line;
    # ceiling_now_c is the line with the supplies working on this step.
    server_up: bool | None = None
    ceiling_now_c: float | None = None
    failed_supply: str | None = None          # map region id of the dead bay
    parts_above_their_line: list[str] | None = None


class SupplyRow(CamelModel):
    """One build's ceiling with two supplies working and with one."""

    build_id: str
    name: str
    chassis: str
    two_supplies_c: float | None
    one_supply_c: float | None


class ScenarioInfo(CamelModel):
    """One selectable trace for ``GET /api/order?scenario=``."""

    id: str
    name: str
    summary: str


class RegionLine(CamelModel):
    """The lowest line among the build's parts in one map region."""

    region_id: str
    front_c: float | None
    rear_c: float | None


class OrderResponse(_DropUnsetScenarioFields, CamelModel):
    build_id: str
    build_name: str
    trace: list[OrderState]
    viz: Viz | None = None
    parts: list[PartLine] = Field(default_factory=list)
    builds: list[BuildRow] = Field(default_factory=list)
    region_lines: list[RegionLine] = Field(default_factory=list)
    altitude_case: list[str] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
    intro_title: str = ""
    intro: str = ""
    # Scenario psu-fail only.
    scenario: str | None = None
    supply_rows: list[SupplyRow] | None = None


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
