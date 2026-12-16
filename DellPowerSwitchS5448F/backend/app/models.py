"""Data models for the PowerSwitch S5448F-ON digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, bondsDown, leavesForwarding,
regionIds, ...), so the React frontend can consume responses directly. Field
names were chosen to camelize unambiguously (see CLAUDE.md's alias gotcha):
nothing here carries a digit or an acronym in the middle of its name.

The subject is a switch, but the story is a pair. Two Dell PowerSwitch
S5448F-ON leaves at the top of a rack form one VLT domain (Virtual Link
Trunking in SmartFabric OS10; MC-LAG in Enterprise SONiC). Each server runs
two cables, one to each leaf, and bonds them with LACP. The pair answers LACP
with one shared system MAC, so the server believes both cables end on a
single switch. Either leaf can then be reloaded for an upgrade: the server's
bond loses a member and half its capacity, and never goes down.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "spine",         # the spine switches the pair's uplinks reach
    "uplink",        # the routed 400 GbE uplinks, leaf to spine
    "leaf",          # one S5448F-ON; there are exactly two, drawn as equals
    "interconnect",  # the VLTi: the links between the two leaves
    "backup",        # the heartbeat path over out-of-band management
    "logical",       # the single LACP partner the servers believe they see
    "bond",          # a server's LACP bond: two cables, one to each leaf
    "server",        # a dual-homed server in the rack
]

# Phases, in order. The first half forms the pair and the bonds; the second
# half takes one leaf out for an upgrade and brings it back.
PairPhase = Literal[
    "off",      # racked and cabled, dark
    "boot",     # both leaves boot the network OS
    "pair",     # VLTi and heartbeat up, roles elected, one system MAC shared
    "bond",     # each server's LACP bond forms across both leaves
    "traffic",  # both members of every bond carry traffic
    "stage",    # the new image is staged on the secondary leaf
    "reload",   # the secondary reloads: bonds run on one member
    "rejoin",   # it rejoins the domain; delay-restore holds its ports down
    "restore",  # its ports come up and the bonds are whole again
    "steady",   # one leaf upgraded, no bond ever down
]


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


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class FabricAnatomy(CamelModel):
    """The rack map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[FabricRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class FabricState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: PairPhase
    label: str
    description: str
    # Region ids on the map lit up at this step.
    active_regions: list[str]
    # Leaves that have booted and are running a network OS.
    leaves_up: list[str]
    # Leaves whose server-facing (VLT) ports are forwarding. A leaf can be up
    # and still not forwarding: that is what delay-restore is.
    leaves_forwarding: list[str]
    # The leaf holding the primary role in the domain, or "" before election.
    primary_leaf: str = ""
    # True while the two leaves answer LACP with one shared system MAC.
    pair_formed: bool = False
    # Distinct network-OS versions running in the domain: 0, 1, or 2 while
    # the upgrade is half done.
    versions_in_domain: int = Field(ge=0, le=2)
    # The network-OS image installed on each leaf, by leaf id: 1 before the
    # upgrade, 2 after it. The running leaves' versions are what
    # ``versions_in_domain`` counts.
    leaf_versions: dict[str, int]
    # Member links up in each server's bond: 0, 1 or 2. Computed from
    # ``leaves_forwarding``; the same for every server, because every server
    # is cabled the same way.
    bond_members_up: int = Field(ge=0, le=2)
    # Servers (of the rack's 48) whose bond is up.
    bonds_up: int = Field(ge=0)
    # The hero counter: bonds that were up and now have no member left. It
    # exists to be 0, and it is computed, not typed in.
    bonds_down: int = Field(ge=0)
    # The counterfactual: servers that would be offline right now if the rack
    # had one top-of-rack switch and that switch were the one being upgraded.
    single_switch_servers_down: int = Field(ge=0)
    # The honest cost. Server-facing and uplink capacity through the leaves
    # that are forwarding, and the share of the full pair that is.
    server_facing_gbps: int = Field(ge=0)
    uplink_gbps: int = Field(ge=0)
    capacity_percent: int = Field(ge=0, le=100)
    # Illustrative seconds since the leaves were powered.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (the reload) gets the most.
    cycle_cost: int = 1


class Arithmetic(CamelModel):
    """The constants the trace is computed from, served so the UI can show
    the formula rather than assert it."""

    server_ports: int
    server_port_gbps: int
    uplink_ports: int
    uplink_port_gbps: int
    interconnect_ports: int
    spine_uplink_ports: int
    servers: int
    bond_gbps: int
    switch_fabric_gbps: int
    oversubscription: float
    delay_restore_seconds: int
    heartbeat_seconds: int


class FabricResponse(CamelModel):
    trace: list[FabricState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; carries no numbers.
    viz: Viz | None = None
    arithmetic: Arithmetic
    # The trace page's landing prose, leveled like every other block of text
    # in the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


# --- the failure scenarios (app/scenarios.py, TI-060) ------------------------
# Subclasses, so the default upgrade trace carries none of these fields.

FailurePhase = Literal[
    "traffic",   # the healthy pair, before anything fails
    "fault",     # the link or links fail; neither leaf has reacted yet
    "detect",    # the heartbeat answers: the peer is alive
    "holddown",  # the secondary shuts its server-facing ports
    "split",     # no answer on either path: both leaves claim primary
    "drift",     # both forward, and their tables are no longer shared
    "recover",   # the interconnect is back; delay-restore holds ports down
    "restore",   # ports up, heartbeat answering
    "steady",    # the same counters as before the fault
]


class FailureState(FabricState):
    """One step of a failure trace: the upgrade trace's counters, plus the
    two links between the leaves and what each leaf believes."""

    phase: FailurePhase  # type: ignore[assignment]
    # The VLT interconnect, and the heartbeat over the backup path.
    vlti_up: bool = True
    heartbeat_up: bool = True
    # False while two leaves forward server traffic without sharing tables.
    pair_consistent: bool = True
    # Leaves acting as primary: 1 in a working domain, 2 in a split brain.
    leaves_claiming_primary: int = Field(default=1, ge=0, le=2)


class ScenarioInfo(CamelModel):
    id: str
    name: str
    summary: str
    # What is sourced and what is not.
    basis: str
    sources: list[SourceLink] = Field(default_factory=list)


class BuildChoice(CamelModel):
    """One answer to "where does the heartbeat run?", with what the trace
    computes when the interconnect then fails."""

    scenario_id: str
    label: str
    outcome: str
    # Read from that scenario's trace, at the step where the fault has played out.
    leaves_claiming_primary: int
    capacity_percent: int
    bonds_down: int
    pair_consistent: bool


class PairScenarioResponse(CamelModel):
    scenario: ScenarioInfo
    trace: list[FailureState]
    viz: Viz | None = None
    arithmetic: Arithmetic
    intro_title: str = ""
    intro: str = ""
    builds: list[BuildChoice] = Field(default_factory=list)


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to data-centre
    # switching; spell out jargon (LACP, VLT, MC-LAG, ONIE ...) on first use.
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
