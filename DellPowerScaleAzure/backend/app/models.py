"""Data models for the Dell PowerScale for Microsoft Azure twin (launched in
April 2024 as Dell APEX File Storage for Microsoft Azure).

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, cloudNodes, linkGbps,
formatConversions, regionIds, ...), so the React frontend consumes responses
directly. None of the fields here camelize ambiguously (no embedded numbers
or acronyms), so no explicit aliases are needed — if you add one that does,
pin it with ``Field(alias=...)`` and check frontend/src/types.ts by hand (see
CLAUDE.md).

The one idea: **the same file system with the hardware deleted.**

The product is PowerScale OneFS — the operating system of Dell's scale-out
NAS — running as software on Azure virtual machines with Azure managed disks
attached, inside a customer's virtual network. OneFS does not know it is in a
cloud. The nodes are virtual, the drives are rented block devices, and
everything above them — the single namespace rooted at /ifs, the NFS, SMB and
S3 protocol stack, the permissions model, the SyncIQ replication engine — is
the same code an on-premises cluster runs. So a dataset replicated from a
data centre arrives in Azure as the same tree, with the same paths and the
same access controls, readable over the same protocols by compute that never
left the cloud.

Three counters in ``ExtendState`` carry the argument, and each exists to be
zero: ``format_conversions`` (the data is never re-encoded into an object
format or a different file service's layout), ``application_changes`` (the
workload mounts the same path over the same protocol) and
``dell_hardware_in_azure`` (nothing was shipped). Their partner is
``namespaces``, which is 1 from the moment the cloud cluster forms — the
DellPowerScale twin's counter, carried over unchanged, because the cloud
cluster is the same file system and inherits the same refusal to carve
volumes.

The honest costs are modelled too, not just stated: ``link_gbps`` is bounded
by the WAN circuit and the first sync is the trace's longest stage;
``target_writable`` is false throughout the extension trace, because a SyncIQ
target is read-only while its policy is in force (the failover traces in
``failback.py`` are where it changes); and the cloud cluster's size limits (4 to 18
nodes, 5,760 TiB raw for the customer-managed edition) are a small fraction of
an on-premises cluster's 252 nodes.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.flow import FlowPath
from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    # The same on both sides — nothing above the machines changes.
    "client",       # whatever mounts the file system: applications, GPUs
    "protocol",     # NFS / SMB / S3, served by every node
    "namespace",    # one OneFS file system rooted at /ifs
    # On-premises: things you own.
    "node",         # a PowerScale appliance node
    "media",        # the drives inside one appliance node
    "facility",     # the data centre under the appliances
    # In Azure: the things that replace them.
    "vm",           # an Azure virtual machine running OneFS — a cloud node
    "manageddisk",  # the Azure managed disks attached to one virtual machine
    "platform",     # the Azure virtual network and placement constructs
    # Between the two.
    "replication",  # the SyncIQ policy joining a source path to a target path
    "link",         # the WAN circuit every replicated byte crosses
]

# Extending a file system into Azure, in order.
ExtendPhase = Literal[
    "onprem",       # an on-premises cluster serving; nothing in Azure yet
    "deploy",       # virtual machines and managed disks created in the VNet
    "form",         # OneFS boots on the VMs and forms one cluster
    "serve",        # the same protocols come up, over an empty /ifs
    "pair",         # a SyncIQ policy joins source path to target path
    "replicate",    # the first full sync, at the speed of the link
    "incremental",  # later syncs send only what changed
    "attach",       # cloud compute mounts the same path, unchanged
    "steady",       # two clusters, one-way scheduled replication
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
    """The map: an on-premises cluster on the left, the Azure cluster on the
    right, the SyncIQ policy and the WAN link in the narrow column between.

    The geometry is the argument. Every left-hand region has a right-hand
    twin of identical size at the mirrored position; above the machine row
    the twins have the *same* kind (client, protocol, namespace), and from
    the machine row down they have *different* kinds (node/vm,
    media/manageddisk, facility/platform). ``tests/test_anatomy.py`` pins
    both halves.
    """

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
    # Where replicated data travels on the map (twinkit.flow); the rate is a trace field.
    flow_paths: list[FlowPath] = Field(default_factory=list)


class ExtendState(CamelModel):
    """One step of extending an on-premises file system into Azure; pure data
    the renderer consumes.

    The three zero counters are the claim. ``namespaces`` is the cloud
    cluster's file-system count: 0 until OneFS forms the cluster, then 1 on
    every later step. The transfer fields are the cost: every replicated byte
    crosses ``link_gbps`` for ``transfer_minutes``, and
    ``tests/test_engine.py`` recomputes ``transferred_tb`` from those two
    numbers so the ledger cannot drift from the arithmetic.
    """

    step: int
    phase: ExtendPhase
    label: str
    description: str
    # Region ids in the map lit up at this step.
    active_regions: list[str]
    # Illustrative wall-clock minutes since the trace began.
    elapsed_minutes: int = Field(ge=0)
    # UI dwell ticks; the long stage is the first full sync.
    cycle_cost: int = 1
    # Azure virtual machines running OneFS: 0, then 4 (the product minimum).
    cloud_nodes: int = Field(ge=0)
    # File systems the cloud cluster presents. Exists to be 1 once formed.
    namespaces: int = Field(ge=0, le=1)
    # Raw capacity of the attached managed disks, in tebibytes.
    raw_capacity_tib: int = Field(ge=0)
    # Share of the dataset present at the target.
    replicated_percent: int = Field(ge=0, le=100)
    # Cumulative terabytes that have crossed the link.
    transferred_tb: float = Field(ge=0)
    # Replication rate during this step; 0 whenever no sync is running.
    link_gbps: float = Field(ge=0)
    # Minutes the link spent carrying replication to reach this step.
    transfer_minutes: int = Field(ge=0)
    # The SyncIQ target directory is read-only while the policy is in force.
    target_writable: bool = False
    # The three counters that exist to be zero.
    format_conversions: int = Field(ge=0, le=0)
    application_changes: int = Field(ge=0, le=0)
    dell_hardware_in_azure: int = Field(ge=0, le=0)


# Failing over to Azure and getting home again (app/failback.py, TI-135).
FailoverPhase = Literal[
    "fail", "allow_writes", "azure_work", "return", "reverse_sync", "quiesce", "home",
]


class FailoverState(ExtendState):
    """One step of a failover and failback. The extra fields exist only on
    these traces, so the default ``/api/extend`` answer is unchanged.

    ``target_writable`` is the Azure copy. ``writable_sides`` can be 0 (nobody
    can write) but never 2 (two copies taking different writes)."""

    phase: FailoverPhase
    source_writable: bool
    writable_sides: int = Field(ge=0, le=1)
    # Terabytes that have to travel from Azure to the home cluster.
    returned_tb: float = Field(ge=0)
    # Charge for that data leaving Azure, at an editable list price.
    egress_usd: float = Field(ge=0)
    # Regions that are unreachable or destroyed, drawn dimmed.
    down_regions: list[str] = Field(default_factory=list)


class FailbackRow(CamelModel):
    scenario: str
    title: str
    to_read_write: str
    return_minutes: int
    returned_tb: float
    egress_usd: float


class ScenarioInfo(CamelModel):
    id: str
    title: str
    blurb: str


class ScheduleRow(CamelModel):
    """One SyncIQ schedule (``app/schedule.py``): job time and worst-case loss."""

    interval_minutes: float
    label: str
    job_minutes: float
    worst_loss_minutes: float


class Arithmetic(CamelModel):
    """The numbers the trace is computed from, served beside it so the UI and
    the tests read the same constants. All illustrative unless a ``sources``
    entry on the anatomy says otherwise."""

    dataset_tb: float
    daily_change_percent: float
    link_gbps: float
    effective_gbps: float
    full_sync_hours: float
    incremental_minutes: int
    source_path: str
    target_path: str
    protocols: list[str]
    cloud_nodes: int
    disks_per_node: int
    disk_tib: int
    raw_capacity_tib: int
    min_cloud_nodes: int
    max_cloud_nodes: int
    max_raw_tib: int
    on_prem_max_nodes: int
    #: How current the copy is at each schedule, attached by ``main.py``.
    schedule_rows: list[ScheduleRow] = Field(default_factory=list)


class ExtendResponse(CamelModel):
    trace: list[ExtendState]
    arithmetic: Arithmetic | None = None
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; holds no numbers.
    viz: Viz | None = None


class FailoverResponse(CamelModel):
    scenario: str
    days: int
    egress_usd_per_gb: float
    intro: str
    trace: list[FailoverState]
    arithmetic: Arithmetic | None = None
    viz: Viz | None = None


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to the product;
    # spell out jargon (OneFS, SyncIQ, managed disk, virtual network) on
    # first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str  # e.g. "4 to 18 nodes in one cluster"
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
    # The recovery use case only: what each kind of failure costs to undo.
    failback: list[FailbackRow] = Field(default_factory=list)
    failback_note: str = ""
