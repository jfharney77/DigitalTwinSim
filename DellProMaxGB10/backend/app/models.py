"""Data models for the Dell Pro Max with GB10 digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, memoryPoolGb, switchesBetweenUnits,
weightsFirstGb, cableKbPerToken, ...), so the React frontend can consume
responses directly. No field here camelizes ambiguously (the names avoid
embedded digits and acronyms on purpose; ``tests/test_engine.py`` pins the
wire keys) — check frontend/src/types.ts by hand if you add one that does.

The subject is a 150 mm desktop box (Dell's build of NVIDIA DGX Spark, model
FCM1253) on the NVIDIA GB10 system-on-chip: a 20-core Arm CPU and a Blackwell
GPU sharing one 128 GB pool of LPDDR5X. The one idea is **two boxes on one
cable become one node**: when a model does not fit in 128 GB, a second unit
is cabled port to port and the model is split across both. The hero counter
``switchesBetweenUnits`` exists to be zero; ``memoryPoolGb`` goes 128 then
256 when the link is up; and ``addressSpaces`` goes 1 then 2 and never back
to 1, which is the honest half: the pair pools capacity, not addresses.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "memory",   # one unit's 128 GB of LPDDR5X, shared by its CPU and GPU
    "cpu",      # the GB10's 20 Arm cores (10 Cortex-X925 + 10 Cortex-A725)
    "gpu",      # the GB10's Blackwell GPU
    "storage",  # one M.2 NVMe SSD per unit
    "nic",      # the ConnectX-7 with its two QSFP ports
    "cable",    # the one direct-attach cable between the two units
    "power",    # each unit's 280 W USB-C adapter
]

# Phases, in order. One unit comes up and runs a model that fits; a larger
# model is refused; the second unit is cabled, the link trains, the model is
# split across both and tokens flow, slower than the model that fitted.
PairPhase = Literal[
    "off",        # one unit on a desk, dark
    "power",      # the USB-C adapter energizes the first unit
    "boot",       # DGX OS boots; one 128 GB pool, one address space
    "fits",       # a model that fits is read from the drive
    "single",     # tokens stream from one box; the QSFP ports are dark
    "refused",    # a larger model is checked against 128 GB and not loaded
    "cable",      # a second unit is cabled port to port and powered
    "linktrain",  # the link trains: 256 GB pooled, still two address spaces
    "split",      # the model is split; half of it crosses the cable, once
    "prefill",    # the prompt runs through both halves in turn
    "decode",     # tokens stream; each one crosses the cable and comes back
    "steady",     # an hour later: same split, same rate, still no switch
    # Only in the ``peer-lost`` scenario, which starts from ``steady``.
    "peerlost",   # the second unit drops off; half the model is left
    "failed",     # the request fails: no half can generate alone
    "rejoin",     # the second unit has booted again; no link yet
    "retrain",    # the link trains: 256 GB again, nothing answering yet
    "reload",     # both halves are read and placed again
    "recovered",  # the same split, the same rate
    "fallback",   # the other choice: a smaller model on the surviving box
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class UnitRegion(CamelModel):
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


class PairAnatomy(CamelModel):
    """Two units and the cable, as a block map. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[UnitRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class PairState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: PairPhase
    label: str
    description: str
    # Region ids lit at this step.
    active_regions: list[str]
    # Units drawing power: 0, 1, then 2.
    units_powered: int
    # Switches on the path between the two units. Exists to be zero.
    switches_between_units: int = Field(ge=0, le=0)
    # True once the direct link has trained.
    link_up: bool
    # Memory a model can be placed in: 128 per booted unit, but the second
    # unit's 128 counts only once the link is up.
    memory_pool_gb: int
    # Separate address spaces behind that pool: one per booted unit. Two
    # boxes are two; the cable does not merge them.
    address_spaces: int
    # Size of the model being asked for at this step, GB (0 when none).
    requested_model_gb: int
    # True on the step where the requested model was checked and not loaded.
    load_refused: bool = False
    # Weights resident in each unit, GB.
    weights_first_gb: int
    weights_second_gb: int
    # Bytes read from NVMe so far, GB (cumulative across both models).
    storage_read_gb: int
    # Weights carried across the cable so far, GB: the second unit's half,
    # once.
    cable_transferred_gb: int
    # Bytes crossing the cable per generated token, kB: activations out and
    # the result back. Zero whenever one box does all the work.
    cable_kb_per_token: float
    # Wire rate on the cable at this step, Gb/s. The port is 200 Gb/s.
    cable_gbps: float
    # Generated tokens per second (illustrative, computed in the engine).
    tokens_per_second: float
    # Wall draw of both units together, watts; each adapter is 280 W.
    power_watts: int
    # Illustrative wall-clock seconds since the first power button.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (splitting the model) gets more.
    cycle_cost: int = 1


class TokenSegment(CamelModel):
    """One piece of one token's time (DCI-266)."""

    # Unit 1, unit 2, or the cable between them.
    who: Literal["a", "b", "cable"]
    ms: float


class TokenStrip(CamelModel):
    """One generated token as segments that tile its time, in order."""

    model_gb: int
    read_gb_per_unit: list[float]
    segments: list[TokenSegment]
    token_ms: float
    tokens_per_second: float


class TokenSegments(CamelModel):
    """The turn strip's two rows and the memory bars' two constants. Sits
    beside the trace, so no step changes."""

    single: TokenStrip
    pair: TokenStrip
    unit_memory_gb: int
    reserve_gb_per_unit: int


class PairResponse(CamelModel):
    trace: list[PairState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    # The trace page's landing prose, leveled like every other block of text
    # (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""
    # How one token's time is spent, for the turn strip (DCI-266).
    token_segments: TokenSegments | None = None


class PeerState(PairState):
    """One step of the ``peer-lost`` scenario (TI-012). A subclass, so the
    default trace's wire format does not change."""

    # Seconds in which no model at all was answering, added up so far.
    outage_seconds: int
    # Tokens not produced in those seconds, against the pair's healthy rate.
    tokens_lost: int
    # Units taking part in producing tokens right now: 2, 0 or 1.
    units_able_to_serve: int
    # GB of a model resident on a unit that cannot generate with it.
    partial_model_gb: int


class ScenarioInfo(CamelModel):
    id: str
    title: str
    summary: str


class PeerLostResponse(CamelModel):
    """``GET /api/pair?scenario=peer-lost``."""

    scenario: str
    trace: list[PeerState]
    viz: Viz | None = None
    intro_title: str
    intro: str
    # What the scenario assumes and no vendor source states.
    assumptions: list[str]


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to the product; spell
    # out Dell and NVIDIA jargon (QSFP, RoCE, unified memory, ...) on first use.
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


class SplitRow(CamelModel):
    """One way to run the split model (DCI-145, ``app/split.py``)."""

    id: str
    label: str
    # "layer" (units take turns) or "tensor" (both units read every layer).
    split_mode: Literal["layer", "tensor"]
    # Independent streams decoding at once.
    streams: int
    # Cost of one crossing, microseconds (the latency part, not the bytes).
    crossing_us: float
    crossings_per_token: int
    # One token's time split into memory reads and crossings, ms.
    memory_ms: float
    crossing_ms: float
    ms_per_token: float
    # Rate each stream sees, and the pair's total across streams.
    tokens_per_second: float
    aggregate_tokens_per_second: float


class SplitSweepPoint(CamelModel):
    crossing_us: float
    tensor_tokens_per_second: float


class SplitChoiceResponse(CamelModel):
    """``GET /api/split``: the split-choice comparison. Opt-in; the trace is
    unchanged."""

    id: str
    title: str
    layers: int
    layers_is_estimate: bool
    tensor_crossing_us: float
    break_even_us: float
    layer_tokens_per_second: float
    rows: list[SplitRow]
    sweep: list[SplitSweepPoint]
    summary: str
