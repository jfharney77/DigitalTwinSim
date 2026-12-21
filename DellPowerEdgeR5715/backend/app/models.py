"""Data models for the Dell PowerEdge R5715 digital twin.

snake_case in Python, camelCase over the wire.

The subject is a 2U, one-socket server with twelve 3.5-inch bays, run as a
backup target. The lesson: **the disks set every clock and the processor sets
none**. Ingest is sequential and fast; restore and verify are seek-bound and
slow; the 8-core processor waits for the drives in all three.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "storage",     # the twelve front drive bays
    "cooling",     # the fan row
    "controller",  # the PERC RAID controller
    "cpu",         # the one EPYC processor
    "dimm",        # a bank of twelve DIMM slots
    "riser",       # the PCIe slots
    "nic",         # an OCP network card slot
    "boot",        # the BOSS-N1 boot card
    "power",       # the power supplies
]

Phase = Literal["idle", "ingest", "restore", "verify", "done"]
Stage = Literal["ingest", "restore", "verify"]
Binding = Literal["disks-sequential", "disks-seek", "network", "processor"]
ProcessorId = Literal["9015", "9135", "9255", "9335"]


class Photo(CamelModel):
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


class Build(CamelModel):
    """What a reader can change. The array itself is fixed to the build
    StorageReview tested for Dell: twelve 20 TB drives in RAID 6."""

    processor: ProcessorId = "9015"
    strip_kib: Literal[64, 256, 1024] = 64        # model inputs: Dell's PERC guide could not be read
    nic_gbe: Literal[1, 10, 25] = 25
    ports: Literal[1, 2] = 1
    verify_readers: Literal[1, 4, 16, 32] = 16    # Proxmox allows 1 to 32; its default is 1


class StageCpu(CamelModel):
    """The processor's share of one stage."""

    stage: Stage
    busy_cores: float
    idle_cores: float
    busy_pct: float


class BackupClock(CamelModel):
    """The three times for one build. Every figure is an estimate."""

    usable_tb: float
    stored_tb: float
    nightly_tb: float
    restore_tb: float
    network_mbs: float
    disks_sequential_mbs: float
    ingest_mbs: float
    restore_mbs: float
    verify_mbs: float
    ingest_minutes: float
    restore_hours_per_tb: float
    verify_days: float
    binding: dict[Stage, Binding]
    cores: int
    cpu: list[StageCpu]
    cpu_busy_cores: float          # cores the verify's decompression and hashing occupy
    cpu_peak_cores: float          # the busiest stage's cores
    # The hero counter: stages the processor limits. It exists to be 0.
    cpu_bound_stages: int = Field(ge=0)


class BuildRow(CamelModel):
    """One build and its clock, compact, for the page's own controls."""

    processor: ProcessorId
    strip_kib: int
    nic_gbe: int
    ports: int
    verify_readers: int
    ingest_minutes: float
    restore_hours_per_tb: float
    verify_days: float
    ingest_binding: Binding
    restore_binding: Binding
    verify_binding: Binding
    cpu_peak_cores: float
    cpu_bound_stages: int


class ProcessorRow(CamelModel):
    """One of Dell's four processors in the scenario's build."""

    id: ProcessorId
    model: str
    cores: int
    tdp_w: int
    price_delta_usd: float
    ingest_minutes: float
    restore_hours_per_tb: float
    verify_days: float
    cpu_peak_cores: float
    cpu_idle_cores_at_peak: float
    cpu_bound_stages: int


class Measured(CamelModel):
    """A published measurement shown beside the model's figure for the same thing."""

    what: str
    measured: str
    model: str
    note: str


class BackupState(CamelModel):
    """One step of the trace: a night's ingest, one restore, the full verify."""

    step: int
    phase: Phase
    label: str
    description: str
    active_regions: list[str]
    tb_written: float
    tb_read: float
    elapsed_hours: float
    rate_mbs: float                 # what the stage is moving, stored megabytes a second
    binding: Binding | None         # what sets that rate; None when nothing is moving
    cpu_busy_cores: float
    cpu_idle_cores: float
    cpu_bound_stages: int = Field(ge=0)
    # The same job on Dell's largest processor for this server, for the counterfactual.
    largest_cpu_elapsed_hours: float
    clock: BackupClock
    elapsed_seconds: int
    cycle_cost: int = 1


class ScenarioInfo(CamelModel):
    id: str
    name: str
    summary: str
    hero_metric: str
    # What is sourced and what is not.
    basis: str
    sources: list[SourceLink] = Field(default_factory=list)


class ContrastLink(CamelModel):
    """A sibling twin whose lesson sits beside this one."""

    twin: str
    title: str
    frontend_port: int
    note: str


class BackupResponse(CamelModel):
    scenario: ScenarioInfo
    build: Build
    trace: list[BackupState]
    clock: BackupClock
    processors: list[ProcessorRow]
    measured: list[Measured]
    estimates: list[str]
    contrast: list[ContrastLink]
    viz: Viz | None = None
    intro_title: str = ""
    intro: str = ""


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
    # The scenario whose trace this use case is, for the "See it play" link.
    scenario: str | None = None
