"""Data models for the VxRail digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, powerWatts, progressPercent,
regionIds, ...), so the React frontend can consume responses directly. None
of the fields here camelize ambiguously (no embedded numbers/acronyms), so
no explicit aliases are needed — if you add one that does, pin it with
``Field(alias=...)`` and check frontend/src/types.ts by hand (see CLAUDE.md).

The twist versus the single-chassis twins (R760, PowerStore, PowerMax): the
subject is a *cluster*, not one box. The shared "anatomy" is a stack of
identical hyperconverged (HCI) nodes plus the top-of-rack fabric that joins
them, and the "power-on" trace is the cluster's **first run** — several
PowerEdge nodes booting in lockstep, electing a primary that runs VxRail
Manager, then fusing their local NVMe into one vSAN datastore.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "compute",     # per-node CPU socket(s)
    "memory",      # per-node DDR5 DIMM banks
    "storage",     # per-node NVMe drives (the raw material of the vSAN datastore)
    "boot",        # per-node BOSS-N1 / M.2 boot device that ESXi loads from
    "network",     # per-node NIC — OCP/NDC ports carrying vSAN, vMotion, VM traffic
    "management",  # per-node iDRAC service processor
    "power",       # per-node PSUs
    "fabric",      # shared top-of-rack switch pair (the cluster network)
]

# Cluster first-run phases, in order. The host nodes power on together, boot
# ESXi, discover one another, elect a primary (VxRail Manager), build the
# vSphere cluster, assemble the vSAN datastore, then serve VMs.
BringUpPhase = Literal[
    "off",         # nodes racked, AC connected, everything dark
    "power",       # PSUs energize, iDRAC standby → full power, POST
    "esxi",        # ESXi hypervisor boots from BOSS on every node
    "discovery",   # nodes find each other on the private management VLAN
    "primary",     # primary-node election; VxRail Manager VM powers up on the winner
    "cluster",     # VxRail Manager validates config and builds the vSphere cluster
    "vsan",        # vSAN datastore assembles across every node's NVMe
    "online",      # cluster online, serving virtual machines
]


# Day-2 node-add phases (the ``node-add-mismatch`` scenario, app/nodeadd.py).
# A separate vocabulary on purpose: the cluster is already online when this
# trace starts, so none of the first-run phases describe it.
NodeAddPhase = Literal[
    "serving",     # the four-node cluster is online and running workloads
    "racked",      # a fifth node is racked, cabled, powered, booted from its factory image
    "found",       # VxRail Manager discovers the new node on the internal management network
    "check",       # the add-hosts wizard compares the node's version with the cluster's
    "refused",     # version mismatch: the add is refused before the node touches vSAN
    "reimage",     # the admin re-images the node to the cluster's version
    "recheck",     # the node is rediscovered and the compatibility check passes
    "join",        # validation, host added to the vSphere cluster, vSAN claims its drives
    "rebalance",   # vSAN spreads existing data across five nodes
    "expanded",    # five nodes, one larger datastore
]


# Day-2 maintenance phases (the ``maintenance``, ``too-full`` and
# ``maintenance-six-hosts`` scenarios, app/maintenance.py).
MaintenancePhase = Literal[
    "request",     # a host asks to enter maintenance mode with full data migration
    "check",       # the pre-check compares the datastore's fill with the drain line
    "refuse",      # too full: the data does not fit on the hosts that stay
    "evacuate",    # vSAN moves every component off the leaving host
    "service",     # the host is out; the datastore is one host smaller
    "relayout",    # six hosts only: past 24 hours RAID-5 is re-laid from 4+1 to 2+1
    "return",      # the host exits maintenance mode and rejoins, empty
    "rebalance",   # the data spreads back over every host
    "restored",    # the cluster is as it was before the request
]


# Two-node phases (the ``two-node`` and ``two-node-node-first`` scenarios,
# app/twonode.py).
TwoNodePhase = Literal[
    "healthy",       # both nodes and the witness reachable
    "witness-lost",  # the link to the witness fails
    "node-lost",     # node A fails
    "recount",       # node-first order only: vSAN moves the majority to node B
    "witness-back",  # the link to the witness returns
    "restart",       # witness-first order only: HA restarts the VMs on node B
    "node-back",     # node A returns and resynchronizes
    "restored",      # two current copies again
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class ClusterRegion(CamelModel):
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


class ClusterAnatomy(CamelModel):
    """The cluster floorplan, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[ClusterRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class FirstRunState(CamelModel):
    """One step of the cluster first-run sequence; pure data the renderer consumes."""

    step: int
    phase: BringUpPhase | NodeAddPhase | MaintenancePhase | TwoNodePhase
    label: str
    description: str
    # Region ids in the cluster anatomy lit up at this step.
    active_regions: list[str]
    # Whole-cluster draw in watts (all nodes plus the fabric).
    power_watts: int
    # VxRail Manager's build progress, 0→100 — replaces the chassis twins'
    # fanPercent; the real first-run UI shows exactly this bar.
    progress_percent: int = Field(ge=0, le=100)
    # Illustrative wall-clock seconds since the nodes were powered on.
    elapsed_seconds: int
    # UI dwell ticks; long stages (ESXi boot, cluster build) get more.
    cycle_cost: int = 1
    # --- Scenario-only fields, added for the day-2 node-add trace. All are
    # None on the first-run trace, and the trace route serializes with
    # exclude_none, so the first-run response is byte-identical to what it
    # was before these existed (pinned in tests/test_nodeadd.py).
    # Regions the step draws as failed/refused (ids from the scenario's map).
    failed_regions: list[str] | None = None
    # Hosts contributing drives to the vSAN datastore.
    vsan_nodes: int | None = None
    # Hosts in vSAN whose VxRail version differs from the cluster's. Exists
    # to be zero.
    mismatched_nodes_in_vsan: int | None = None
    # Illustrative raw datastore capacity, TB.
    datastore_tb: int | None = None
    # Illustrative count of running virtual machines on the cluster.
    vms_running: int | None = None
    # VxRail software versions (illustrative numbers, see nodeadd.SOURCES).
    cluster_version: str | None = None
    node_version: str | None = None
    # --- Maintenance-scenario fields (app/maintenance.py, DCI-129). None on
    # the first-run and node-add traces, so both stay byte-identical.
    # The RAID-5 layout the data has at this step, "2+1" or "4+1".
    raid_layout: str | None = None
    # Datastore fill at the request, every host in: raw used / raw total, %.
    fill_pct: float | None = None
    # The drain line for an absence inside the 24-hour window, % (sourced
    # arithmetic: (N-1)/N for an unchanged layout).
    drain_line_pct: float | None = None
    # The line that applies at this step: the same, or the lower long-absence
    # line once the away clock has passed 24 hours on a six-host cluster.
    applied_line_pct: float | None = None
    # max(0, fill - applied line), percentage points. Exists to be zero.
    fill_above_drain_line_pct: float | None = None
    # Each host's own fill at this step, %, in node order (illustrative).
    node_fill_pct: list[float] | None = None
    # Raw TB consumed at this step (grows when 4+1 is re-laid as 2+1).
    used_tb: float | None = None
    # Raw TB moved off the leaving host so far. Zero on a refused request.
    evacuated_tb: float | None = None
    # Hours the host has been out of vSAN.
    away_hours: float | None = None
    # --- Two-node-scenario fields (app/twonode.py, TI-072), for one object:
    # copy on node A, copy on node B, witness component. None elsewhere.
    votes_reachable: int | None = None
    votes_needed: int | None = None
    votes_total: int | None = None
    # Current, complete data copies on nodes that are up.
    data_copies_healthy: int | None = None


class FirstRunResponse(CamelModel):
    trace: list[FirstRunState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None


class Scenario(CamelModel):
    """One selectable trace. ``first-run`` is the happy path."""

    id: str
    title: str
    kind: Literal["happy", "failure"]
    summary: str
    # The number the counters panel leads with, and why it matters.
    hero: str
    phases: list[str]
    sources: list[SourceLink] = Field(default_factory=list)


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to HCI; spell out Dell
    # and VMware jargon (vSAN, ESA, BOSS, VCF, RoCE, ...) on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str  # e.g. "2–64 nodes per cluster"
    # Cluster regions this category slots into (ids from anatomy.py).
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


# --- Rolling upgrade (DCI-285) -----------------------------------------------
# Where a rolling upgrade's hours go. Beside the first-run trace, not part of
# it: no FirstRunState carries any of this.


class UpgradeRequest(CamelModel):
    hosts: int = Field(4, ge=3, le=64)
    ram: int = Field(512, ge=64, le=4096)  # GB fitted in a host
    link: int = Field(25, ge=1, le=400)  # the vMotion network, Gb/s
    dirty: float = Field(0.5, ge=0.0, le=20.0)  # GB/s the guests rewrite while copied
    reboot: int = Field(15, ge=1, le=240)  # minutes to update and reboot a host


class UpgradeStage(CamelModel):
    id: str  # evacuate | reboot | rejoin | resync | checks
    name: str
    seconds: float
    share: float  # of the host's turn


class UpgradeTurn(CamelModel):
    """One host's turn."""

    used_gb: float  # memory in use on the host
    rate_gb_s: float  # what the vMotion link carries
    rho: float  # dirty rate over that
    converges: bool
    moved_gb: float | None  # memory sent, with the pages sent again
    away_s: float  # how long the host's vSAN components are absent
    missed_gb: float  # written while it was away
    inside_repair_timer: bool
    stages: list[UpgradeStage]  # empty when the copy never converges
    total_s: float | None


class UpgradeCluster(CamelModel):
    hosts: int
    total_s: float | None
    starts_s: list[float]  # when each host's turn begins
    reboot_share: float | None
    network_share: float | None  # the evacuation: the one network-bound stage
    rest_memory_share: float  # how full the other hosts' memory is meanwhile
    rest_memory_fits: bool


class UpgradeRow(CamelModel):
    link: int
    ram: int
    used_gb: float
    rho: float
    evacuate_s: float
    per_host_s: float
    cluster_s: float
    reboot_share: float


class UpgradeQuestion(CamelModel):
    prompt: str
    choices: list[str]
    answer: int  # index into choices
    from_s: float
    to_s: float
    saved_s: float
    saved_share: float
    explanation: str


class UpgradeInput(CamelModel):
    id: str
    label: str
    value: float
    unit: str
    basis: str  # estimate | read from VMware
    note: str


class UpgradeVerdict(CamelModel):
    id: str  # converges | never-converges | past-repair-timer | memory-does-not-fit
    text: str


class UpgradeResponse(CamelModel):
    request: UpgradeRequest
    turn: UpgradeTurn
    cluster: UpgradeCluster
    rows: list[UpgradeRow]
    question: UpgradeQuestion
    inputs: list[UpgradeInput]
    links: list[int]
    rams: list[int]
    dirty_rates: list[float]
    reboots: list[int]
    repair_timer_s: int
    # Prose, at the reading level asked for.
    intro: str
    verdicts: list[UpgradeVerdict]
    floor_note: str
    precopy_note: str
    basis: str
    sources: list[SourceLink]
