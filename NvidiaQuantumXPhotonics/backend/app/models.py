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

from pydantic import Field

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
