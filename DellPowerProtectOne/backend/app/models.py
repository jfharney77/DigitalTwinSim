"""Data models for the PowerProtect One digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, controlPlanes, manualHandoffs,
cfHandoffs, regionIds, ...), so the React frontend can consume responses
directly.

The subject is Dell PowerProtect One (Dell Technologies World, May 2026): a
platform that puts PowerProtect Data Manager (the software that discovers
assets, holds protection policies and schedules jobs) and PowerProtect Data
Domain (the deduplicating protection storage those jobs write to) under a
single control plane. The ``DellPowerProtect/`` twin follows the *data*
across an air gap and ``PhysicsDataDomain/`` does the dedupe arithmetic. This
twin follows neither. Its trace is the life of one protection *policy*: an
asset is added, a policy is written once, and both halves of the platform act
on it without a second console and without a value carried by hand from one
product to the other.

Every step carries two sets of counters: the platform's (``control_planes``,
``consoles_touched``, ``manual_handoffs``) and a counterfactual's
(``cf_consoles``, ``cf_handoffs``) for the same job done on a separately
deployed Data Manager and Data Domain. The counterfactual is this twin's
reading, computed from the ``Seam`` list the engine serves, not a count Dell
has published.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "ghost",          # the second console a separate deployment has — drawn, never built
    "control",        # the one control plane: the only shape spanning both engines
    "access",         # identity: single sign-on, MFA, roles, audit log
    "insight",        # the unified dashboard and anomaly detection
    "lifecycle",      # licensing and one-click updates
    "orchestration",  # the Data Manager half: inventory, policy, scheduler
    "storageunit",    # a storage unit: a quota'd, lockable namespace on the store
    "storage",        # the Data Domain half: the deduplicating protection store
    "lock",           # retention lock on the stored copies
    "boost",          # DD Boost: the protocol backup clients write through
    "asset",          # the workloads being protected
    "thirdparty",     # a non-Dell backup application writing to the same storage
    "platform",       # the appliance hardware and its iDRAC
]

# Phases, in order: the lifecycle of one protection policy, from an appliance
# in a crate to a policy that has been written, acted on, opened to another
# tool, watched, changed and carried through a software update.
PolicyPhase = Literal[
    "racked",     # appliance racked and cabled, dark
    "setup",      # day one: networking, time, iDRAC, licence — one console exists
    "identity",   # sign-on, MFA and roles set once, for both halves
    "assets",     # workloads added to the inventory; none protected yet
    "policy",     # one policy: which assets, how often, how long, locked or not
    "provision",  # the policy makes its own storage unit — nobody carries it over
    "protect",    # the first full backup — the long stage; the data still moves
    "open",       # a third-party backup tool writes to the same storage via DD Boost
    "watch",      # one dashboard: jobs, capacity, health, and a flagged anomaly
    "change",     # the policy is edited once; the storage side follows
    "update",     # one update covers both halves
    "steady",     # nightly jobs; one control plane, zero hand-offs
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class PlatformRegion(CamelModel):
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


class PlatformAnatomy(CamelModel):
    """The platform map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[PlatformRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class PolicyState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: PolicyPhase
    label: str
    description: str
    # Region ids on the map lit up at this step.
    active_regions: list[str]
    # The platform's own counters. ``control_planes`` exists to be 1 and
    # ``manual_handoffs`` exists to be 0: the model refuses any other value.
    control_planes: int = Field(ge=0, le=1)
    consoles_touched: int = Field(ge=0, le=1)
    manual_handoffs: int = Field(ge=0, le=0)
    # The counterfactual: the same job on a separately deployed Data Manager
    # and Data Domain. Computed from the engine's seam list.
    cf_consoles: int = Field(ge=0, le=2)
    cf_handoffs: int = Field(ge=0)
    # What the policy has done so far (asset counts are illustrative).
    assets_discovered: int = Field(ge=0)
    assets_protected: int = Field(ge=0)
    policies_defined: int = Field(ge=0)
    policy_revision: int = Field(ge=0)
    storage_units: int = Field(ge=0)
    third_party_writers: int = Field(ge=0)
    anomalies_flagged: int = Field(ge=0)
    # Illustrative minutes since the appliance was powered.
    elapsed_minutes: int
    # UI dwell ticks; the long stage (the first full backup) gets the most.
    cycle_cost: int = 1


class Seam(CamelModel):
    """One place where two separately deployed products meet: a value set in
    one console that has to be entered, matched or repeated in the other."""

    id: str
    # The phase of the trace at which the separate deployment crosses it.
    phase: PolicyPhase
    title: str
    # What the job takes with two products, and what it takes here.
    separately: str
    here: str
    # The two map regions the seam joins (ids from ``anatomy.py``), so the map
    # can draw it as a stitch between them (DCI-371). The pairs are this twin's
    # reading of each seam, like the seam list itself.
    regions: tuple[str, str]


class PolicyResponse(CamelModel):
    trace: list[PolicyState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    # The counterfactual's hand-offs as data, so the UI lists them rather than
    # asserting a number.
    seams: list[Seam]
    # The trace page's landing prose, leveled like every other block of text
    # in the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to data protection;
    # spell out jargon (DD Boost, storage unit, retention lock ...) on first use.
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
