"""Data models for the SmartFabric Manager for SONiC digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, switchesConfiguredByHand,
miscabledLinksCarryingTraffic, regionIds, ...), so the React frontend can
consume responses directly.

The subject is Dell SmartFabric Manager for SONiC (SFM): a virtual appliance
that designs, deploys and looks after fabrics of Dell PowerSwitch switches
running Enterprise SONiC Distribution by Dell Technologies. It is software,
so the "anatomy" is an architecture map (the manager on the left, the fabric
it builds on the right, the out-of-band management network between them) and
the trace is the life of one fabric intent: a blueprint chosen, a handful of
values stated, every switch's configuration derived from them, the cabling
checked against the blueprint, a crossed pair of cables caught and moved, and
only then anything pushed.

Every step carries the whole fabric as data: one row per switch (lines
derived, lines pushed, lines typed by hand) and one row per leaf-to-spine
link (where the blueprint says it goes, where the cable really goes, and
what the manager last read). Every counter on the state is computed from
those two tables by the engine; none is typed in.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "blueprint",    # a fabric design: built in by Dell, or a user's copy of one
    "intent",       # the declared fabric: a blueprint plus the few values an operator states
    "derive",       # the derivation: every switch's configuration computed from the intent
    "validate",     # discovery and cabling validation against the blueprint
    "deploy",       # the push: derived configuration sent to the switches
    "monitor",      # lifecycle and telemetry once the fabric runs
    "integration",  # the REST API and the OpenManage Enterprise link
    "mgmtnet",      # the out-of-band management network: the manager's only road to a switch
    "spine",        # a spine switch
    "leaf",         # a leaf switch
    "endpoint",     # a rack of GPU servers; its traffic never passes through the manager
]

# Phases, in order: the life of one fabric intent.
IntentPhase = Literal[
    "racked",      # six switches racked, cabled and powered; nothing declared
    "blueprint",   # a built-in blueprint is chosen and copied
    "intent",      # the operator states the values the blueprint leaves open
    "derive",      # the manager computes every switch's configuration
    "discover",    # the switches are found over the management network
    "validate",    # the cabling is read and compared with the blueprint
    "recable",     # a person moves the two crossed cables
    "revalidate",  # the comparison is run again on a fresh reading
    "deploy",      # the derived configuration is pushed
    "fabric",      # routing sessions come up and traffic flows
    "operate",     # the manager watches; the intent stays on record
]

SwitchRole = Literal["spine", "leaf"]
LinkStatus = Literal["unread", "match", "mismatch"]
ValidationStatus = Literal["not-run", "failed", "stale", "passed"]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class FabricRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    photo: Photo | None = None


class BlueprintLink(CamelModel):
    """One leaf-to-spine cable as the blueprint draws it."""

    id: str
    leaf: str        # region id of the leaf switch
    leaf_port: str
    spine: str       # region id of the spine switch
    spine_port: str


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class FabricAnatomy(CamelModel):
    """The map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[FabricRegion]
    # The blueprint's wiring plan, as data: the renderer draws the mesh from
    # it and the engine validates the cabling against it.
    links: list[BlueprintLink]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class SwitchState(CamelModel):
    """One switch at one step."""

    id: str          # also its region id on the map
    name: str        # the hostname the intent derives for it
    role: SwitchRole
    discovered: bool = False
    # Configuration lines the manager has computed for this switch.
    lines_derived: int = Field(ge=0)
    # Lines actually on the switch that came from the manager.
    lines_pushed: int = Field(ge=0)
    # Lines on the switch that are not in the derived set: typed by a person.
    lines_typed: int = Field(ge=0)
    configured: bool = False


class LinkState(CamelModel):
    """One leaf-to-spine link at one step, seen three ways."""

    id: str
    leaf: str
    leaf_port: str
    # Where the blueprint says the far end is.
    blueprint_spine: str
    blueprint_port: str
    # Where the cable really is. The twin can see this; the manager cannot,
    # except by reading the switches' neighbour tables.
    cabled_spine: str
    cabled_port: str
    # What the manager read at its last validation; None before the first.
    observed_spine: str | None = None
    observed_port: str | None = None
    # The manager's verdict from that reading. Computed by the engine.
    status: LinkStatus = "unread"
    # Both ends carry derived configuration.
    configured: bool = False
    # A routing session is up on it and packets cross it.
    carrying: bool = False


class IntentState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: IntentPhase
    label: str
    description: str
    # Region ids on the map lit up at this step.
    active_regions: list[str]
    # The fabric, as data. Every counter below is computed from these.
    switches: list[SwitchState]
    links: list[LinkState]
    blueprint_chosen: bool = False
    intent_declared: bool = False
    # Values a person has stated so far (the intent's fields).
    operator_inputs: int = Field(ge=0)
    config_lines_derived: int = Field(ge=0)
    config_lines_pushed: int = Field(ge=0)
    switches_discovered: int = Field(ge=0)
    switches_configured: int = Field(ge=0)
    # Exists to be 0: switches holding any line the manager did not derive.
    switches_configured_by_hand: int = Field(ge=0, le=0)
    validation_status: ValidationStatus = "not-run"
    # The manager's view, from its last reading. None until a validation runs.
    links_matching: int | None = None
    links_mismatched: int | None = None
    # The twin's view: cables that are not where the blueprint puts them.
    # The manager has no such number until it reads the switches again.
    links_actually_miscabled: int = Field(ge=0)
    # Whether the gate is open: every link read, every link matching, and the
    # reading still current.
    deploy_allowed: bool = False
    links_carrying_traffic: int = Field(ge=0)
    # Exists to be 0: links that carry traffic while not cabled as declared.
    miscabled_links_carrying_traffic: int = Field(ge=0, le=0)
    # The one thing software cannot do: cables a person has moved so far.
    cables_moved_by_hand: int = Field(ge=0)
    # Leaves that a single spine failure would cut off, given the cabling.
    # Zero for the blueprint; the crossed pair makes it two.
    leaves_one_failure_from_isolation: int = Field(ge=0)
    # Illustrative minutes since the switches were powered.
    elapsed_minutes: int
    # UI dwell ticks; the first cabling validation gets the most.
    cycle_cost: int = 1
    # DCI-159: the recabling plan, computed from the last reading. Only on the
    # recable step; None everywhere else.
    recabling_plan: RecablingPlan | None = None


class IntentInfo(CamelModel):
    """The intent itself, served beside the trace so the UI lists what the
    operator stated and what the manager derived from it."""

    name: str
    blueprint: str
    # The values the operator states. Its length is ``operatorInputs``.
    values: list[Stat]
    # switch id -> the configuration lines derived for it (illustrative
    # pseudo-configuration, not SONiC syntax).
    configs: dict[str, list[str]]


class IntentResponse(CamelModel):
    trace: list[IntentState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Additive; the trace is unchanged.
    viz: Viz | None = None
    intent: IntentInfo
    # The trace page's landing prose, leveled like every other block of text
    # in the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to fabric management;
    # spell out jargon (SONiC, ZTP, LLDP, EVPN ...) on first use.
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


# --- recabling plan (DCI-159; app/recable.py) ----------------------------------

RecableAction = Literal["unplug", "plug", "remove"]


class RecableMove(CamelModel):
    """One action a technician takes at a leaf port, and what the fabric
    looks like straight after it."""

    action: RecableAction
    port: str               # leaf port id, as the blueprint names it (l3-s2)
    leaf: str
    cable: str              # the cable, named by the spine port it runs to
    note: str | None = None  # "needs a cable" where a leaf-end move cannot fix it
    ends_out: int = Field(ge=0, le=2)
    leaves_with_no_uplink: list[str]
    leaves_one_spine_from_isolation: list[str]


class RecableStart(CamelModel):
    """Why a cycle starts where it does."""

    cycle: list[str]
    start: str
    worst_dark_leaves: int
    one_spine_actions: int
    avoids_dark_leaf: bool
    starts_that_darken_a_leaf: list[str]


class RecablingPlan(CamelModel):
    """Every misplaced leaf end moved once, in cycles and chains."""

    misplaced_ends: int
    cycles: list[list[str]]
    chains: list[list[str]]
    cable_moves: int
    swaps: int
    starts: list[RecableStart]
    moves: list[RecableMove]
    procedure: str

IntentState.model_rebuild()


# --- after the build: a line typed by hand (TI-053; app/drift.py) -------------
#
# Separate models on purpose. ``IntentState`` refuses any switch configured by
# hand, and stays that strict; this scenario is about the moment one is.

DriftPolicy = Literal["overwrite", "adopt", "flag"]

DriftPhase = Literal[
    "operating",  # the finished fabric of the default trace
    "flap",       # one leaf uplink goes up and down
    "typed",      # an engineer disables the port from the switch's own command line
    "read",       # the manager is asked to compare the switch's configuration
    "decide",     # what is done with the typed line (the policy)
    "change",     # a later change to the intent: a new time server
    "push",       # the changed configuration is sent
    "after",      # what is left
]

PortState = Literal["up", "flapping", "shut"]


class DriftSwitchState(CamelModel):
    id: str
    name: str
    role: SwitchRole
    # Lines the intent on record gives this switch.
    lines_intent: int = Field(ge=0)
    # Lines on the switch, and the two places they can have come from.
    lines_on_switch: int = Field(ge=0)
    lines_pushed: int = Field(ge=0)   # sent by the manager
    lines_typed: int = Field(ge=0)    # on the switch and never sent by it
    # Which revision of the intent the last push to this switch carried.
    intent_revision: int = Field(ge=1)
    push_held: bool = False


class DriftLine(CamelModel):
    """One row of the difference table: a line that is not the same in the
    intent, on the switch and in the manager's last reading."""

    switch: str
    line: str
    in_intent: bool
    on_switch: bool
    in_last_reading: bool
    # typed | adopted | waiting | held | removed
    origin: str
    owner: str | None = None
    reason: str | None = None


class DriftState(CamelModel):
    step: int
    phase: DriftPhase
    label: str
    description: str
    when: str   # illustrative clock
    active_regions: list[str]
    switches: list[DriftSwitchState]
    links: list[LinkState]
    lines: list[DriftLine]
    # The link whose leaf port the story is about, and that port's state.
    port_link: str
    port_state: PortState
    # Truth, and the manager's last reading of it.
    lines_drifted: int = Field(ge=0)
    lines_drift_known: int = Field(ge=0)
    switches_configured_by_hand: int = Field(ge=0)
    intent_revision: int = Field(ge=1)
    intent_revisions_live: int = Field(ge=1)
    held_switches: list[str]
    links_carrying_traffic: int = Field(ge=0)
    leaves_one_failure_from_isolation: int = Field(ge=0)
    cycle_cost: int = 1


class PolicyInfo(CamelModel):
    id: DriftPolicy
    name: str
    summary: str
    # "dell": Dell documents the behaviour. "design": a choice of this twin.
    basis: Literal["dell", "design"]


class ScenarioInfo(CamelModel):
    """One selectable trace."""

    id: str
    name: str
    summary: str
    note: str = ""
    policies: list[PolicyInfo] = Field(default_factory=list)
    sources: list[SourceLink] = Field(default_factory=list)


class DriftResponse(CamelModel):
    scenario: str
    policy: DriftPolicy
    trace: list[DriftState]


# --- the map's reading marks (DCI-351; app/mapnotes.py) ------------------------


class MapNotes(CamelModel):
    """What the fabric map's reading marks say, as leveled prose. Braces are
    placeholders the frontend fills per cable or switch."""
    stale_tag: str      # drawn inside the validation block while stale
    stale_detail: str
    ghost: str          # a stale reading, drawn where it was read
    unverified: str     # the real cable, not read at its present port
    notch: str          # a blueprint tick on a spine port
    halo_known: str     # a leaf with both uplinks on one spine, read
    halo_unknown: str   # the same, before any reading
    halo_port_down: str  # hand-fix scenario: one uplink shut, one spine left
    hint: str           # the sentence under the map
