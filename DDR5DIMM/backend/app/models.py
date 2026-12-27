"""Data models for the DDR5 RDIMM digital twin.

snake_case in Python, camelCase over the wire.

The subject is one 64 GB DDR5 registered DIMM. It takes 12 V from the board
and makes its own DRAM rail, and it is two independent 40-bit subchannels
that share one registering clock driver. Each subchannel returns a whole
64-byte cache line in one 16-beat burst, so **one module is two channels**:
twice the requests in flight, and the same peak a 64-bit bus has at the same
transfer rate.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "memory",      # the data DRAMs of one subchannel
    "ecc-memory",  # the ECC DRAMs of one subchannel
    "buffer",      # the registering clock driver
    "power",       # the PMIC
    "management",  # the SPD hub and the two temperature sensors
    "connector",   # one half of the gold edge
]

BurstPhase = Literal[
    # the default trace
    "slot-power",      # the board gives 12 V and nothing at DRAM voltage
    "pmic-rails",      # the module's PMIC makes 1.1 V
    "spd-hub",         # the host reads what the module is, over I3C
    "rcd-shared",      # one RCD, two command buses
    "one-burst",       # one 64-byte line on subchannel A
    "two-at-once",     # a second line on B in the same burst time
    "same-peak",       # the module's peak, against a 64-bit bus
    # #scenario=ddr4
    "ddr4-one-bus",
    "ddr4-one-line",
    "ddr4-peak",
    # #scenario=one-sided
    "all-on-a",
    "b-waits",
    "interleaved",
]


class Photo(CamelModel):
    url: str
    caption: str
    credit: str


class ModuleRegion(CamelModel):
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


class ModuleAnatomy(CamelModel):
    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[ModuleRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class BurstState(CamelModel):
    """One step from slot power to the module's peak. A sequence of
    situations, not a timeline, so it carries no clock."""

    step: int
    phase: BurstPhase
    label: str
    description: str
    active_regions: list[str]
    generation: Literal["DDR5", "DDR4"]
    mts: int
    board_volts: float              # what the slot supplies to power the DRAM
    dram_volts: float               # 0 until the rail exists
    rail_made_on: Literal["module", "board", "none"]
    channels: int                   # independent channels on the module
    bus_bits: int                   # data bits per channel
    lines_in_flight: int            # cache lines moving in this burst window
    channels_busy: int
    data_bytes: int                 # data moved in this burst window
    ecc_bytes: int
    burst_ns: float                 # one burst on one channel; 0 before data moves
    peak_gbs: float                 # data only, all channels busy
    delivered_gbs: float            # data only, for this step's request stream
    cycle_cost: int = 1


class ScenarioInfo(CamelModel):
    id: str
    name: str
    summary: str
    hero_metric: str
    basis: str


class BurstResponse(CamelModel):
    scenario: ScenarioInfo
    trace: list[BurstState]
    viz: Viz | None = None
    intro_title: str = ""
    intro: str = ""


class ModuleRequest(CamelModel):
    """A module and a request stream, by the values ``GET /api/options`` lists."""

    mts: int = 5600
    lines: int = 1024                  # 64-byte cache lines to read
    share_on_a: int = 50               # percent of the lines that map to subchannel A


class ChannelLoad(CamelModel):
    id: Literal["a", "b"]
    lines: int
    data_bytes: int
    ecc_bytes: int
    busy_ns: float


class ModuleVerdict(CamelModel):
    request: ModuleRequest
    burst_ns: float
    subchannel_gbs: float
    peak_gbs: float
    channels: list[ChannelLoad]
    finish_ns: float                   # the busier subchannel's time, at peak rate
    delivered_gbs: float
    of_peak: float                     # delivered / peak, 0 to 1
    ddr4_gbs: float                    # a DDR4-3200 RDIMM's peak, for the side-by-side
    wide_bus_gbs: float         # any 64-bit bus at this transfer rate
    note: str


class Options(CamelModel):
    speeds: list[int]
    default: ModuleRequest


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
    build: ModuleRequest | None = None
