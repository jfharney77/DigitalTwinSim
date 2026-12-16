"""Data models for the Dell Pro Precision 5 digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, installedMemoryGb,
mainboardsReplaced, ...), so the React frontend can consume responses
directly. Two fields carry digits or abbreviations and are pinned with
``camel(...)`` so the wire key is what ``frontend/src/types.ts`` declares:
``memory_speed_mtps`` and the ``cf_*`` counterfactual fields.

The subject is a 16-inch mobile workstation whose LPDDR5X memory is not
soldered to the mainboard: it sits on one LPCAMM2 module, pressed against
the board by screws. The one idea is **the memory comes out and the
mainboard stays**. The trace is an upgrade (16 GB to 64 GB); the hero
counter ``mainboardsReplaced`` exists to be zero, and beside it runs the
ledger of what the same job costs when the memory is soldered down.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "cpu",        # the Intel Core Ultra Series 3 (Panther Lake) processor
    "connector",  # the compression connector between the board and the module
    "memory",     # the LPCAMM2 module: LPDDR5X on a removable board
    "gpu",        # the optional NVIDIA RTX PRO Blackwell graphics chip
    "gpumemory",  # the graphics chip's own GDDR7, soldered beside it
    "storage",    # one M.2 NVMe solid-state drive
    "power",      # USB-C power delivery and battery charging
    "cooling",    # fans and heat pipes
    "battery",    # the 64 Wh or 96 Wh pack
    "cover",      # the base cover, the only thing between you and the module
]

# How a part is held in the machine. This is the field the repair ledger
# reads: a part soldered to the mainboard can only leave with the mainboard.
Attach = Literal[
    "soldered",  # reflowed onto the mainboard; leaves only with the board
    "module",    # its own small board, held by screws or a socket
    "separate",  # a part of the chassis, cabled or screwed in
]

# Phases, in order: an upgrade from 16 GB to 64 GB with the machine's own
# first boot afterwards (memory training) as the long stage.
UpgradePhase = Literal[
    "running",   # at work on 16 GB, and short of memory
    "shutdown",  # shut down, adapter out, battery isolated
    "open",      # base cover off
    "remove",    # the 16 GB module unscrewed and lifted out
    "fit",       # the 64 GB module seated and screwed down
    "close",     # cover back on, power reconnected
    "train",     # first power-on: firmware trains the new module
    "boot",      # the operating system starts and counts the memory
    "upgraded",  # the same work again, with room
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class BoardRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    # How the part is held in the machine (see ``Attach``).
    attach: Attach
    photo: Photo | None = None


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class LaptopAnatomy(CamelModel):
    """The laptop with its base cover off. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[BoardRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class RepairLedger(CamelModel):
    """What leaves the machine when one part is replaced.

    Computed by ``engine.repair_ledger`` from the anatomy's ``attach``
    fields, never typed in: ``parts_retired`` is the replaced part plus
    everything that has to go with it."""

    part_id: str
    parts_retired: list[str]
    mainboards_replaced: int


class UpgradeState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: UpgradePhase
    label: str
    description: str
    # Region ids lit at this step.
    active_regions: list[str]
    # Memory physically in the machine, and memory firmware has trained and
    # the operating system can use. They differ between fitting and training.
    installed_memory_gb: int
    usable_memory_gb: int
    # Transfer rate the trained memory runs at, in MT/s (0 while untrained).
    # The same before and after: the module changed, the speed did not.
    memory_speed_mtps: int = camel("memorySpeedMtps")
    # Of the illustrative 40 GB working set, how much the OS has had to push
    # out to the SSD because it does not fit in memory.
    paged_to_disk_gb: int
    # The repair ledger so far. Parts that have left the machine, and
    # mainboards replaced: the second exists to be zero.
    parts_retired: int
    mainboards_replaced: int = Field(ge=0, le=0)
    # The same job on the same machine with the memory soldered down
    # (the counterfactual, computed from the same anatomy with one field
    # flipped): a mainboard, and every part soldered to it.
    cf_parts_retired: int = camel("cfPartsRetired")
    cf_mainboards_replaced: int = camel("cfMainboardsReplaced")
    # Whole-machine draw in watts (illustrative).
    power_watts: int
    # Illustrative minutes since the job started.
    elapsed_minutes: int
    # UI dwell ticks; the long stage (first-boot memory training) gets more.
    cycle_cost: int = 1


class UpgradeResponse(CamelModel):
    trace: list[UpgradeState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    # The trace page's landing prose, leveled like every other block of text
    # (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""
    # The two ledgers the trace's counters are read from, served so the UI
    # can name the parts and not only count them.
    ledger: RepairLedger | None = None
    soldered_ledger: RepairLedger | None = None


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to the product; spell
    # out Dell and JEDEC jargon (LPCAMM2, LPDDR5X, SO-DIMM, ...) on first use.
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


# Where a model's weights run: the card's memory, system memory, or neither.
FitVerdict = Literal["gpu", "system", "pages"]


class FitCell(CamelModel):
    """One model size on one module size (TI-020)."""

    memory_gb: int
    where: FitVerdict
    #: A ceiling. ``None`` on the card, whose bandwidth is not computed.
    tokens_per_second: float | None
    #: True where the figure leans on the SSD estimate.
    estimate: bool


class FitRow(CamelModel):
    model_gb: float
    same_size_as_working_set: bool
    cells: list[FitCell]


class FitResponse(CamelModel):
    title: str
    intro: str
    note: str
    memory_speed_mtps: int = camel("memorySpeedMtps")
    bus_width_bits: int
    peak_gbps: float
    soldered_peer_gbps: float
    os_reserved_gb: int
    ssd_read_gbps: float
    gpu_gb: int
    rows: list[FitRow]
