"""Data models for the PowerStore Elite digital twin.

Same conventions as the other twins: snake_case in Python, camelCase over
the wire (activeRegions, iopsThousands, generationsInCluster, ...), so the
React frontend can consume responses directly. None of the fields here
camelize ambiguously (no embedded numbers/acronyms), so no explicit aliases
are needed — if you add one that does, pin it with ``Field(alias=...)`` and
check frontend/src/types.ts by hand (see CLAUDE.md).

The model shapes deliberately mirror the DellPowerStore twin's — the map is
still a ``ChassisAnatomy`` of ``ChassisRegion``s, because the subject is
still hardware in racks. What changes is the trace: this twin's story is not
a power-on but a *cluster join* — an existing PowerStore adopting a
PowerStore Elite appliance live, with the workloads never noticing — so the
per-step telemetry is ``JoinState``: served IOPS, effective capacity, how
many hardware generations share the cluster, and a downtime counter whose
entire purpose is to stay at zero.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "storage",     # NVMe drive bays + backplanes (prior 2.5″, Elite E3)
    "nvram",       # persistent write cache (SDPM on Elite, NVRAM drives before)
    "cpu",         # per-node Xeon socket + heatsink
    "memory",      # per-node DIMM banks (DDR5 on Elite)
    "io",          # front-end ports and hot-swap I/O modules
    "power",       # per-node PSUs
    "cooling",     # per-node fan packs
    "battery",     # battery backup units (cache vaulting)
    "management",  # management / service ports
    "board",       # node system boards and the cluster network strip
]

# The lifecycle of a modernization, not a boot: an old array serving,
# an Elite appliance waking beside it, the two fusing into one
# mixed-generation cluster, and the workloads rebalancing live.
JoinPhase = Literal[
    "steady",     # the prior-generation array serving I/O, alone
    "power",      # the Elite appliance racked, cabled, waking (dual-node)
    "join",       # Elite joins the existing cluster — generations become 2
    "mesh",       # the Ethernet cluster network links the appliances
    "rebalance",  # volumes migrate live across the mesh (the longest stage)
    "cutover",    # everything has moved: the workload limit lifts, performance triples
    "repurpose",  # the prior array takes a second role instead of a skip
    "elite",      # steady state on Elite, mixed-generation cluster intact
]


class Photo(CamelModel):
    """A photograph of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class ChassisRegion(CamelModel):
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


class ChassisAnatomy(CamelModel):
    """The cluster map: two appliances of different generations joined by
    the cluster network. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[ChassisRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class JoinState(CamelModel):
    """One step of the cluster-join sequence; pure data the renderer consumes."""

    step: int
    phase: JoinPhase
    label: str
    description: str
    # Region ids in the cluster anatomy lit up at this step.
    active_regions: list[str]
    # Thousands of IOPS the cluster is serving hosts right now. Never zero:
    # service continuing through the whole modernization is the product claim.
    iops_thousands: int
    # Host-visible downtime, in seconds, accumulated so far. This field
    # exists to be zero — the twin's whole reason for existing.
    downtime_seconds: int
    # Hardware generations sharing the one cluster (1 → 2 at the join).
    generations_in_cluster: int = Field(ge=1, le=2)
    # Effective capacity (TB) the cluster presents, after data reduction.
    effective_tb: int
    # Illustrative wall-clock seconds since the Elite was racked (not
    # measured timing; the rebalance runs hours in real life).
    elapsed_seconds: int
    # Share of the estate's volumes resident on the Elite's pool, 0 to 100.
    # Illustrative: it assumes the copy runs at a constant rate across the
    # rebalance window, so it is the trace's clock, not a measured migration.
    data_on_elite_pct: int = Field(
        ge=0,
        le=100,
        description=(
            "Percent of the estate's volumes resident on the Elite. An "
            "assumption of the drawing: a constant copy rate on the trace's "
            "illustrative clock, not a measured migration."
        ),
    )
    # Share of the estate's volumes served through the Elite's front-end
    # ports, 0 to 100. A volume is served by the appliance that holds it and
    # its host paths switch when its own migration ends, so this equals
    # data_on_elite_pct on every step.
    served_by_elite_pct: int = Field(
        ge=0,
        le=100,
        description=(
            "Percent of the estate's volumes served by the Elite. Equals "
            "dataOnElitePct: host paths move volume by volume."
        ),
    )
    # UI dwell ticks; long stages (the live rebalance) get more.
    cycle_cost: int = 1


class JoinResponse(CamelModel):
    trace: list[JoinState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Additive; the trace is unchanged.
    viz: Viz | None = None


class PaceRow(CamelModel):
    """One copy share on the pace table (DCI-314). Every figure is the
    shared-server estimate in ``pace.py``, not a measurement."""

    copy_share_pct: int
    # Hosts on the prior array, thousands of IOPS and percent of baseline.
    host_iops_thousands: float
    host_share_pct: float
    copy_rate_mb_per_s: float
    # Hours to move the estate if the copy sends reduced data, and if not.
    reduced_hours: float
    unreduced_hours: float


class PaceWindow(CamelModel):
    """What the trace's own copy window would ask of the prior array."""

    moved_tb: float
    needs_rate_mb_per_s: float
    needs_share_pct: float
    fits: bool


class PaceConstant(CamelModel):
    name: str
    value: str
    estimated: bool
    source: str
    url: str | None = None


class PaceResponse(CamelModel):
    """``GET /api/pace``: how fast the rebalance may copy under the service
    floor. An estimate beside the trace; the trace does not read it."""

    title: str
    intro: str
    verdict: str
    trace_note: str
    model_note: str
    floor_pct: int
    cap_pct: int
    base_iops_thousands: int
    estate_tb: int
    reduction: float
    reduced_tb: float
    window_seconds: int
    window_hours: float
    window_reduced: PaceWindow
    window_unreduced: PaceWindow
    rows: list[PaceRow]
    constants: list[PaceConstant]


class ScenarioInfo(CamelModel):
    """One trace ``GET /api/join`` can serve (``?scenario=<id>``)."""

    id: str
    name: str
    summary: str
    # The one number the scenario is about, in the UI's words.
    hero_metric: str
    # What is sourced and what is not.
    basis: str
    sources: list[SourceLink] = Field(default_factory=list)


class PacedPlan(CamelModel):
    """The pace the ``paced-copy`` scenario runs at (DCI-314): the pace
    model's estimates, not measurements."""

    copy_share_pct: int
    # The largest share the floor allows.
    cap_pct: int
    floor_pct: int
    # What hosts still on the prior array are served, thousands of IOPS.
    prior_hosts_iops_thousands: float
    copy_rate_mb_per_s: float
    moved_tb: int
    reduction: float
    copy_seconds: int
    copy_hours: float
    copy_end_seconds: int
    # The default trace's copy window, for comparison.
    default_copy_hours: float
    # How far every step after the copy moves against the default trace.
    shift_seconds: int


class PacedJoinResponse(CamelModel):
    """``GET /api/join?scenario=paced-copy``: the join with the copy paced
    from the service floor. The default answer is ``JoinResponse``."""

    scenario: ScenarioInfo
    pace: PacedPlan
    trace: list[JoinState]
    viz: Viz | None = None


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to storage arrays;
    # spell out Dell jargon (E3 NVMe, RDMA, data reduction ratio, ...) on
    # first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str  # e.g. "40 drive slots per appliance"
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
