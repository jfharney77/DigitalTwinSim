"""Data models for the NVIDIA Omniverse / OpenUSD composition twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, composedMaxSpeed, layersOnStage,
sourceLayersModifiedByOthers, fileConversions, regionIds, ...), so the React
frontend consumes responses directly. None of the fields here camelize
ambiguously (no embedded numbers or acronyms), so no explicit aliases are
needed — if you add one that does, pin it with ``Field(alias=...)`` and
check frontend/src/types.ts by hand (see CLAUDE.md).

The subject is software, and the smallest piece of it that explains the
rest. NVIDIA Omniverse is a set of libraries, a development kit and reference
workflows for building applications on OpenUSD (Universal Scene
Description), the open scene format Pixar released in 2016. What every
Omniverse application reads is a *stage*: one scene, computed on demand from
many files called layers. Each layer holds opinions — "this robot's speed
limit is 2.0" — and when two layers disagree the stronger one wins. Nobody's
file is rewritten to make that happen.

So the trace is the life of one value on one stage, and the state carries
what proves the claim: the composed value, every opinion behind it, a
content digest of every file, and the two counters that exist to be zero.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "runtime",    # what reads the composed stage: a Kit app or the libraries
    "tool",       # an authoring tool; each owns exactly the files it writes
    "rootlayer",  # the stage's root layer: holds the ordered sublayer list
    "sublayer",   # a layer in the root layer stack; position is strength
    "asset",      # a layer reached through a reference arc, not the stack
    "resolver",   # composition: orders the opinions, picks the strongest
    "stage",      # the composed result; stored in no file
    "storage",    # where the layer files live; composition does not care
]

# The life of one value on a factory-cell stage.
ComposePhase = Literal[
    "empty",      # three tools and a reviewer, no files yet
    "asset",      # the CAD tool exports the robot as a USD layer
    "root",       # the layout tool authors the root layer; a stage exists
    "reference",  # the layout sublayer references the robot and places it
    "simulate",   # the simulation tool's sublayer sets a stronger opinion
    "override",   # the reviewer writes an override file, not yet on the stage
    "resolve",    # the override joins the stack; the stage is recomposed
    "mute",       # the override is muted; the earlier value returns
    "update",     # the CAD tool re-exports beneath everyone; nothing breaks
    # The flattened-handoff scenario's own step (flatten.py).
    "flatten",    # the composed stage is written into one file
    # The broken-reference failure scenario's own steps (scenarios.py). The
    # happy path never emits them.
    "composed",   # four files on disk, the stage composed, nothing wrong
    "missing",    # the referenced file is gone from where the reference points
    "reads",      # a tool reads the stage that composed without it
    "restored",   # the owner puts the file back; nobody else wrote anything
    # The variants-and-payloads scenario's steps (variants.py).
    "stock",      # an asset with a mode variant set and a geometry payload
    "select",     # the layout tool selects a variant; stronger layers hide it
    "unmask",     # sim and review muted; the asset's own local value wins
    "variant",    # the asset authors the speed only inside its variants
    "unload",     # the geometry payload is unloaded
    "deselect",   # the layer holding the selection is muted
    # The inherits-and-specializes scenario's steps (classes.py).
    "one-robot",     # the happy path at its mute step: one robot at 1.5 m/s
    "second-robot",  # the layout layer references the same asset again
    "class",         # the asset's robot inherits an empty class
    "safety",        # one opinion on the class, in a new file in the stack
    "mute-safety",   # that file is muted; the asset's value returns
    "default",       # the gripper specializes a base that holds a default
    "strip",         # the asset stops authoring the value; the default shows
]

ArcKind = Literal[
    "local", "inherit", "variant", "reference", "payload", "specialize"
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class StageRegion(CamelModel):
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


class StageAnatomy(CamelModel):
    """The composition map. ``width``/``height`` set the viewBox.

    Drawn as a layer stack read top to bottom, strongest first, with the
    tools that own each file on the left and the composed stage on the
    right. Strength is position, never size: every layer is the same box.
    """

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[StageRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class Opinion(CamelModel):
    """One layer's say on the watched attribute, in strength order."""

    # Region id of the layer that holds the opinion (``layer-sim`` ...).
    layer: str
    # How the resolver reached it: in the root layer stack, or across a
    # reference arc.
    arc: ArcKind
    # The authored value, metres per second.
    value: float
    # Exactly one opinion per resolved value is the winner.
    wins: bool


class LayerFile(CamelModel):
    """One file's row in the ledger at this step."""

    # Region id of the layer.
    layer: str
    # File name as it would sit on disk.
    file: str
    # Region id of the tool that owns it. Only the owner ever writes it.
    owner: str
    # First twelve hex digits of the SHA-256 of the file's content.
    digest: str
    # True when this step changed the file's content.
    changed: bool
    # Listed in the root layer stack, or reached by a reference from it.
    on_stage: bool
    # Muted on the stage: on disk, listed, and ignored.
    muted: bool


class ComposeState(CamelModel):
    """One step in the life of a composed value; pure data.

    ``source_layers_modified_by_others`` and ``file_conversions`` exist to
    be zero, and both are counted from the ledger: the first from content
    digests taken before and after every edit, the second from the format
    of every layer a tool reads. Neither is a constant.
    """

    step: int
    phase: ComposePhase
    label: str
    description: str
    # Region ids in the map lit up at this step.
    active_regions: list[str]
    # Layer files written so far; region ids, strongest first.
    layers_on_disk: list[str]
    # Layers the stage actually composes: the root layer stack plus
    # anything a reference reaches. Region ids, strongest first.
    layers_on_stage: list[str]
    # Layers muted on the stage. Muting is stage state, not file content.
    layers_muted: list[str]
    # The ledger: one row per file on disk.
    files: list[LayerFile]
    # What a tool reads for the robot's speed limit, metres per second.
    # None while no stage, or no robot on it, exists.
    composed_max_speed: float | None = None
    # Region id of the layer whose opinion won. None with the value.
    winning_layer: str | None = None
    # Every opinion on the watched attribute, strongest first.
    opinions: list[Opinion] = Field(default_factory=list)
    # The robot's mass as composed, kilograms: the attribute nobody
    # overrides, so a change beneath flows straight through.
    composed_mass_kg: float | None = None
    # Attribute opinions authored in every file on disk.
    opinions_authored: int = Field(ge=0)
    # Attributes on the composed stage; each is one winning opinion.
    values_resolved: int = Field(ge=0)
    # Opinions that lost to a stronger one. Still on disk, untouched.
    opinions_shadowed: int = Field(ge=0)
    # Opinions the stage ignores: in a muted layer, or a file not yet on
    # the stage. authored == resolved + shadowed + ignored, exactly.
    opinions_ignored: int = Field(ge=0)
    # Opinions the resolver had to consider to compose the whole stage at
    # this step. The cost of the idea: the answer is in no single file.
    opinions_considered: int = Field(ge=0)
    # Files whose content changed at the hands of a tool that does not own
    # them, cumulative. Counted from digests. Exists to be zero.
    source_layers_modified_by_others: int = Field(ge=0)
    # Files changed by their own owner, cumulative. Not zero, and shown so
    # the zero above is not mistaken for nothing having happened.
    edits_by_owner: int = Field(ge=0)
    # Layers a tool read in a format other than USD, cumulative. Exists to
    # be zero.
    file_conversions: int = Field(ge=0)
    # One-way exports from a tool's native format into USD. Not zero: the
    # CAD tool converts once, on the way in, and that is said plainly.
    exports_to_usd: int = Field(ge=0)
    # Illustrative minutes since the first tool started.
    elapsed_minutes: int
    # UI dwell ticks, equal to ``opinions_considered`` (minimum 1).
    cycle_cost: int = 1


class ComposeResponse(CamelModel):
    trace: list[ComposeState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared HeroCounter, LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None


class BrokenReferenceState(ComposeState):
    """A step of the broken-reference failure trace: the same ledger, plus
    what the stage could not reach."""

    # References on the stage whose target file is not on disk right now.
    # Counted by walking every reference in every staged layer.
    unresolved_references: int = Field(ge=0)
    # Region ids of the files those references name.
    missing_files: list[str] = Field(default_factory=list)
    # Prims on the composed stage. Falls when a referenced file's prims go.
    prims_on_stage: int = Field(ge=0)


class VariantSetState(CamelModel):
    """One variant set on the composed robot, and who chose."""

    name: str
    options: list[str]
    # None when no layer on the stage states a selection.
    selection: str | None = None
    # Region id of the layer whose selection won.
    selected_by: str | None = None


class VariantsState(ComposeState):
    """A step of the variants-and-payloads trace. The ledger closes with two
    more terms: authored == resolved + shadowed + ignored + unselected +
    unloaded."""

    variant_sets: list[VariantSetState] = Field(default_factory=list)
    # The payload on /Cell/Robot: loaded or not, and the prims it brings.
    payload_file: str
    payload_loaded: bool
    payload_prims: list[str]
    prims_on_stage: int = Field(ge=0)
    opinions_unselected: int = Field(ge=0)
    opinions_unloaded: int = Field(ge=0)


class SitedOpinion(Opinion):
    """An opinion with the prim path it is authored at in its own file. For
    an inherited or specialized opinion that path is the class, not the
    robot."""

    path: str


class RobotReading(CamelModel):
    """What the stage reads on one robot, and where each value came from."""

    # The robot's path on the stage (``/Cell/Robot``) and its last element.
    prim: str
    name: str
    # The composed speed limit, the layer that supplied it, and the arc the
    # resolver reached that layer by.
    max_speed: float | None = None
    speed_layer: str | None = None
    speed_arc: ArcKind | None = None
    speed_opinions: list[SitedOpinion] = Field(default_factory=list)
    # The same for ``factory:gripForce`` on the robot's gripper.
    grip_force: float | None = None
    grip_layer: str | None = None
    grip_arc: ArcKind | None = None
    grip_opinions: list[SitedOpinion] = Field(default_factory=list)


class ClassesState(ComposeState):
    """A step of the inherits-and-specializes trace. The inherited fields
    read ``/Cell/Robot``; ``robots`` reads every robot in the cell.

    With two prims referencing one asset an opinion can win on more than one
    prim, so the ledger closes on opinions, not on values: authored ==
    winning + shadowed + ignored, where ``opinions_winning`` counts the
    opinions that are the composed value of at least one prim and
    ``opinions_shadowed`` the ones the stage reaches that win nowhere.
    ``values_resolved`` is the number of values on the stage."""

    robots: list[RobotReading] = Field(default_factory=list)
    # Robots whose composed speed limit or grip force differs from the step
    # before (a robot that was not there before counts).
    robots_changed: int = Field(ge=0)
    # The class the asset's robot inherits, in the cell's namespace.
    class_path: str
    # True once robot.usd lists the class on its robot.
    class_inherited: bool
    # The one opinion on the class: its value and file, once written.
    class_rule: float | None = None
    class_rule_layer: str | None = None
    class_rule_muted: bool = False
    # Robots whose opinions on the speed limit include the class rule, and
    # robots on which it is the strongest. Counted from the resolver.
    class_rule_reaches: int = Field(ge=0)
    class_rule_wins_on: int = Field(ge=0)
    # The base prim the asset's gripper specializes, and its default.
    default_path: str
    default_specialized: bool
    default_value: float | None = None
    default_reaches: int = Field(ge=0)
    default_wins_on: int = Field(ge=0)
    prims_on_stage: int = Field(ge=0)
    opinions_winning: int = Field(ge=0)


class ScenarioInfo(CamelModel):
    """One trace this twin can play: the composition, or its failure."""

    id: str
    name: str
    summary: str
    # The one number the scenario is about, in the UI's words.
    hero_metric: str
    # What is documented and what is this twin's reading.
    basis: str
    sources: list[SourceLink] = Field(default_factory=list)


class BrokenReferenceResponse(CamelModel):
    """``GET /api/compose?scenario=broken-reference``."""

    scenario: ScenarioInfo
    trace: list[BrokenReferenceState]
    viz: Viz | None = None


class VariantsResponse(CamelModel):
    """``GET /api/compose?scenario=variants-and-payloads``."""

    scenario: ScenarioInfo
    trace: list[VariantsState]
    viz: Viz | None = None


class ClassesResponse(CamelModel):
    """``GET /api/compose?scenario=inherits-and-specializes``."""

    scenario: ScenarioInfo
    trace: list[ClassesState]
    viz: Viz | None = None


class FlattenState(ComposeState):
    """A state of the flattened-handoff scenario: the layered stage is in the
    inherited fields, the flat file's readings in these."""

    #: The flat file's name, or ``None`` before it is written.
    flat_file: str | None = None
    flat_max_speed: float | None = None
    flat_mass_kg: float | None = None
    flat_values_kept: int = Field(ge=0)
    #: Opinions about the composed prims that the flat file does not hold.
    opinions_discarded: int = Field(ge=0)


class FlattenResponse(CamelModel):
    """The flattened-handoff scenario on ``GET /api/compose?scenario=``."""

    scenario: ScenarioInfo
    trace: list[FlattenState]
    viz: Viz | None = None


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to OpenUSD and
    # Omniverse; spell out jargon (layer, opinion, stage, sublayer,
    # reference, composition arc, Kit, Nucleus) on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Map regions this category slots into (ids from anatomy.py).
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
