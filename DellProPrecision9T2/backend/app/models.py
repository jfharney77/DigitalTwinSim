"""Data models for the Dell Pro Precision 9 T2 digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, cardAWatts, dcWatts, paperDcWatts,
paperOverWatts, ...), so the React frontend can consume responses directly.
Two fields carry digits (``cards_600w`` -> ``cards600W``, ``cards_300w`` ->
``cards300w``); frontend/src/types.ts spells them the way the wire does and
``tests/test_engine.py`` pins the spelling.

The subject is a single-socket Intel Xeon 6 tower workstation with a power
supply chosen at purchase (500, 750 or 1,500 W) and up to three graphics
cards. The one idea is that **Dell's option list is the evidence for a power
limit**: the 600 W RTX PRO 6000 is listed alone, pairs are listed only at
300 W a card, and the sum of the listed watts shows a reason. The trace
therefore keeps two ledgers on every step: what the machine as built is
drawing (``dc_watts``, never above the rating) and what a build being weighed
on the order form would draw at its listed figures (``paper_dc_watts``, which
may pass the rating; that is the refused step).
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.flow import FlowPath
from twinkit.viz import Viz

RegionKind = Literal[
    "wall",      # the AC inlet and its power cord
    "supply",    # the power supply unit, with a rated DC output
    "rail",      # the 12 V distribution every part hangs off
    "cpu",       # the Intel Xeon 600-series processor
    "gpu",       # a graphics card position (there are two drawn)
    "aux",       # the graphics power cables from the supply to the cards
    "memory",    # DDR5 registered ECC modules
    "storage",   # M.2 NVMe and 3.5-inch SATA drives
    "board",     # motherboard, fans, ports: with memory and storage, "the rest"
    "cooling",   # the processor's cooler
]

# Phases, in order. One tower runs an evening render on one 600 W card; its
# buyer then weighs two ways to a second card on the order form; the pair
# Dell does sell runs the same job.
BudgetPhase = Literal[
    "off",          # as ordered, switched off
    "idle",         # desktop idle
    "render",       # the evening's render: processor and card at their figures
    "ask",          # the job ends; the buyer wants a second card
    "second-600",   # on paper: a second 600 W card. Past the rating
    "dual-max-q",   # on paper: two 300 W Max-Q cards. Inside it
    "pair-idle",    # the tower as Dell sells it with the pair, idle
    "pair-render",  # the same render on the pair
    "done",         # the job ends
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class TowerRegion(CamelModel):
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


class TowerAnatomy(CamelModel):
    """The tower drawn as a power map. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[TowerRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None
    # Where coolant, power or data travels on the map, and the trace field
    # that says how much (twinkit.flow). Optional and additive.
    flow_paths: list[FlowPath] = Field(default_factory=list)


class BudgetState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: BudgetPhase
    label: str
    description: str
    # Region ids lit at this step.
    active_regions: list[str]
    # The running machine's DC ledger, in watts. Per-step figures are
    # illustrative, bounded by the parts' listed watts.
    cpu_watts: int
    card_a_watts: int
    card_b_watts: int
    # Both card positions together.
    gpu_watts: int
    rest_watts: int
    # Their sum: what the supply has to deliver. Asserted on every step.
    dc_watts: int
    # The fitted supply's rated output. Constant: it was chosen at purchase.
    psu_rating_watts: int
    # Rating minus DC load.
    headroom_watts: int
    # DC load above the rating. Exists to be zero: the machine as built
    # never asks for more than its supply gives.
    over_budget_watts: int = Field(ge=0, le=0)
    # DC load as a percentage of the rating.
    load_percent: int
    # Cards installed in the running machine, by their listed watts.
    cards_600w: int
    cards_300w: int
    # The build being weighed on the order form at this step, at its listed
    # figures plus the allowance. Equal to the installed build's own sizing
    # sum except on the two steps where the buyer weighs a second card.
    paper_label: str
    paper_cards_600w: int
    paper_cards_300w: int
    paper_cpu_watts: int
    paper_gpu_watts: int
    paper_rest_watts: int
    paper_dc_watts: int
    paper_load_percent: int
    paper_headroom_watts: int   # negative when the sum passes the rating
    paper_over_watts: int       # zero when it fits
    # False on the one step whose build Dell's option list does not offer.
    paper_listed: bool
    # Illustrative wall-clock seconds since the power button.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (hours of rendering) gets more.
    cycle_cost: int = 1


class MenuRow(CamelModel):
    """One graphics option, as Dell lists it, with the smallest supply whose
    rating holds its sum. ``listed`` is false for the one build the page does
    not offer, which the response carries so the gap is visible."""

    id: str
    name: str
    card_count: int
    card_watts: int            # the cards' listed maximum power, summed
    # With the 250 W processor: the worst case for every option.
    total_watts: int
    smallest_supply_watts: int | None
    load_percent: int | None   # on that supply
    # With the 150 W processor: the best case.
    total_low_watts: int
    smallest_supply_low_watts: int | None
    listed: bool = True


class WhyRow(CamelModel):
    """One row of the "Why this pair" table: a build's sum against the
    smallest supply that holds it, or against the largest when none does."""

    id: str
    label: str
    cpu_name: str
    cpu_watts: int
    cards_label: str
    card_count: int
    gpu_watts: int
    rest_watts: int            # the twin's allowance, an estimate
    total_watts: int
    supply_watts: int          # the supply the row is drawn against
    load_percent: int
    fits: bool
    headroom_watts: int        # negative when over
    over_watts: int
    # The next supply down and the share of it this build would need;
    # null when the row already sits on the smallest supply.
    smaller_supply_watts: int | None = None
    smaller_load_percent: int | None = None
    listed: bool = True
    # True for the build the trace plays first.
    fitted: bool = False


class ProcessorRow(CamelModel):
    """Two 600 W cards beside each processor Dell lists, on the 1,500 W
    supply: how much of the rating the processor and the cards leave for
    everything else, and the verdict at the twin's allowance."""

    cpu_id: str
    cpu_name: str
    cpu_watts: int
    cards_watts: int
    bare_watts: int            # processor plus cards, nothing else
    rest_room_watts: int       # rating minus that
    total_watts: int           # with the allowance
    margin_watts: int          # rating minus total; negative when over
    fits: bool


class BudgetResponse(CamelModel):
    trace: list[BudgetState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; carries no numbers.
    viz: Viz | None = None
    # The five builds that explain the menu's shape.
    why: list[WhyRow] = Field(default_factory=list)
    # Every graphics option Dell lists, then the one it does not.
    menu: list[MenuRow] = Field(default_factory=list)
    # The unlisted pair beside each processor.
    second_card: list[ProcessorRow] = Field(default_factory=list)
    # The allowance every sum uses for memory, drives, board and fans.
    rest_allowance_watts: int = 0
    # The trace page's landing prose, leveled like every other block of text
    # (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to the product; spell
    # out Dell, Intel and NVIDIA jargon on first use.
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
