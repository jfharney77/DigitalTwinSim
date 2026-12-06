"""Data models for the NVIDIA Grace CPU Superchip digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, dimmSlots, memoryUpgradableGb,
nodesWithinBudget, cfNodesWithinBudget, ...), so the React frontend can
consume responses directly. None of the fields here camelize ambiguously (no
digits, no acronyms mid-name), so no explicit aliases are needed. If you add
one that does, pin it with ``Field(alias=...)`` and check
frontend/src/types.ts by hand (see CLAUDE.md).

The subject is the NVIDIA Grace CPU Superchip used as a CPU-only server
processor: two 72-core Arm Neoverse V2 processors and their LPDDR5X memory on
one module. The twin's idea is where the memory is. A conventional server
puts memory in DIMM (dual in-line memory module) slots on the motherboard;
here the memory is co-packaged on the processor module and there is no slot.
The trace therefore carries two ledgers side by side: a rack of Grace nodes
filled to a fixed power budget, and a counterfactual rack of the same nodes
with their memory moved into DIMM slots, so the watts saved and the
serviceability given up can both be counted by one model.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "storage",     # front drive bay
    "cooling",     # the fan wall
    "cpu",         # the two Grace processors on the module
    "memory",      # LPDDR5X banks, on the module beside each processor
    "c2c",         # NVLink-C2C, the link between the module's two processors
    "riser",       # PCIe risers at the rear
    "network",     # a network card
    "management",  # the baseboard management controller
    "power",       # two hot-swap power supplies in the rear corners
    "feed",        # the rack's power feed: the budget the trace fills
    "rack",        # the other nodes sharing that feed
    # Where the same node's DIMM slots would be if its memory were not on
    # the module. Drawn dashed and never lit: it is the other design's part,
    # not a slot on this node. The side-by-side view promotes it.
    "ghost",
]

# Phases, in order. The first half measures one node; the second half fills
# a rack with it, and then pays the price of having no memory slot.
WattsPhase = Literal[
    "empty",     # a rack with a power budget and no nodes
    "seat",      # the first node is racked; its module is examined, unpowered
    "standby",   # AC applied: the management controller wakes
    "poweron",   # main rails up: both processors and their memory come online
    "load",      # full load: cores + memory + rest = node watts
    "fill",      # nodes are added until the next one would break the budget
    "budget",    # one more node is refused: nodes x watts <= budget
    "fault",     # one node logs uncorrectable memory errors and is drained
    "swap",      # the whole module is replaced (the long stage)
    "steady",    # the rack is back at full count; nothing can be added to it
    # The memory-fault-on-module failure scenario only (``app/scenarios.py``;
    # it also reuses "swap"):
    "serving",   # the full rack at load, before any fault
    "absorbed",  # a memory device fails and the module provisions around it
    "drained",   # a fault the module cannot absorb; the node goes to standby
    "restored",  # the node is back at load with a new module
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class NodeRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    # True for the parts that are on the Grace CPU Superchip module itself.
    # The renderer derives the module outline from these, and the anatomy
    # tests pin that every memory region is one of them.
    on_module: bool = False
    photo: Photo | None = None


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class NodeAnatomy(CamelModel):
    """The node floorplan plus a rack strip. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[NodeRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class WattsState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: WattsPhase
    label: str
    description: str
    # Region ids in the anatomy lit up at this step.
    active_regions: list[str]

    # --- the rack -------------------------------------------------------
    # The rack's power budget in watts (illustrative), fixed for the trace.
    budget_watts: int = Field(ge=0)
    nodes_racked: int = Field(ge=0)
    # Nodes running at full load.
    nodes_online: int = Field(ge=0)
    # Sum of every racked node's draw. Never above the budget.
    rack_watts: int = Field(ge=0)
    headroom_watts: int = Field(ge=0)
    # budget // full-load node watts, once the node has been measured.
    nodes_within_budget: int = Field(ge=0)
    cores_within_budget: int = Field(ge=0)

    # --- the node in focus (the one drawn) ---------------------------------
    # The ledger: cores + memory + rest == node, on every step.
    cores_watts: int = Field(ge=0)
    memory_watts: int = Field(ge=0)
    rest_watts: int = Field(ge=0)
    node_watts: int = Field(ge=0)
    memory_bandwidth_gbps: int = Field(ge=0)
    memory_on_module_gb: int = Field(ge=0)
    # The hero counters. Both are computed: the first is the slot count the
    # memory model is given (the number of DIMM slots drawn, which is none),
    # the second is what those slots could still take, which with no slots
    # is nothing. The first is the saving; the second is its price.
    dimm_slots: int = Field(ge=0)
    memory_upgradable_gb: int = Field(ge=0)
    # What had to leave the node to cure a memory fault (0 until the swap).
    memory_replaced_gb: int = Field(ge=0)
    cores_replaced_with_memory: int = Field(ge=0)
    # Illustrative minutes the node was out of service for that repair.
    service_minutes: int = Field(default=0, ge=0)
    cf_service_minutes: int = Field(default=0, ge=0)

    # --- the DIMM counterfactual -----------------------------------------
    # The same node through the same model with its memory in DIMM slots:
    # same cores, same rest, same bandwidth, same rack budget, same fault.
    # Not a product: a yardstick.
    cf_dimm_slots: int = Field(ge=0)
    cf_memory_watts: int = Field(ge=0)
    cf_node_watts: int = Field(ge=0)
    cf_nodes_online: int = Field(ge=0)
    cf_rack_watts: int = Field(ge=0)
    cf_nodes_within_budget: int = Field(ge=0)
    cf_cores_within_budget: int = Field(ge=0)
    cf_memory_upgradable_gb: int = Field(ge=0)
    cf_memory_replaced_gb: int = Field(ge=0)
    cf_cores_replaced_with_memory: int = Field(ge=0)

    # Illustrative wall-clock seconds since the first node was unpacked.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (the module swap) gets more.
    cycle_cost: int = 1


class ScenarioInfo(CamelModel):
    """One trace this twin can play: the happy path or a failure."""

    id: str
    name: str
    summary: str
    # The one number the scenario is about, in the UI's words.
    hero_metric: str
    # What must still hold while the failure plays.
    holds: str
    # What is sourced and what is this twin's reading.
    basis: str
    sources: list[SourceLink] = Field(default_factory=list)


class WattsResponse(CamelModel):
    trace: list[WattsState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared HeroCounter, LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    # The landing page's prose, leveled like every other block of text in
    # the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""
    # DCI-020 (relabel): the fault and swap are a what-if against NVIDIA's
    # datasheet. Said on the page above the fold and under the hero counter.
    premise_title: str = ""
    premise: str = ""
    hero_caption: str = ""
    premise_source: SourceLink | None = None


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to the product;
    # spell out jargon (LPDDR5X, ECC, DIMM, NVLink-C2C, ...) on first use.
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
