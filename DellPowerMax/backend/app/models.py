"""Data models for the PowerMax digital twin.

Same conventions as the GPU, R760, PowerStore, and Alienware apps:
snake_case in Python, camelCase over the wire (activeRegions, powerWatts,
regionIds, ...), so the React frontend can consume responses directly. None
of the fields here camelize ambiguously (no embedded numbers/acronyms), so
no explicit aliases are needed — if you add one that does, pin it with
``Field(alias=...)`` and check frontend/src/types.ts by hand (see CLAUDE.md).

The PowerMax-specific vocabulary in the enums:

- ``vault`` — the NVMe SED flash modules PowerMax vaults cache to on power
  loss ("Vault to Flash"), distinct from the standby-power ``battery``.
- ``cache`` — the per-node-pair DRAM PowerMax calls "cache" (mirrored global
  memory), the equivalent of the other apps' ``memory`` kind.
- ``fabric`` — the InfiniBand "Dynamic Fabric" that connects the two nodes of
  a pair (and, on the 8500, connects node pairs). This is the scale-out
  interconnect and gets its own phase in the bring-up.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_serializer

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "storage",     # Dynamic Media Enclosure (DME) NVMe drive bay
    "vault",       # NVMe SED vault-to-flash modules
    "cache",       # per-node DRAM (PowerMax "cache" / global memory)
    "cpu",         # per-node Intel Xeon director sockets
    "fabric",      # InfiniBand Dynamic Fabric adapters + interconnect
    "io",          # front-end I/O modules (FC, iSCSI, NVMe/TCP, FICON, ...)
    "power",       # per-node power supplies
    "cooling",     # per-node fan packs
    "battery",     # standby power supply (SPS) that powers the vault
    "management",  # management module / control station ports
    "board",       # director system board / midplane
]

PowerPhase = Literal[
    "off",       # AC present at the PDUs, nothing drawing
    "power",     # PSUs energize, SPS self-test, fans spin up
    "vault",     # validate the vault; restore cache on a dirty return
    "boot",      # each director boots PowerMaxOS 10 (longest stage)
    "fabric",    # InfiniBand Dynamic Fabric comes up, nodes connect
    "drives",    # DME NVMe discovery — both nodes see every drive
    "pool",      # Flexible RAID / storage resource pool assembles
    "services",  # data reduction, SRDF, front-end ports, Unisphere
    "online",    # serving block / file / mainframe I/O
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
    """One node-pair engine + its drive enclosure, annotated.
    ``width``/``height`` set the viewBox."""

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


class PowerOnState(CamelModel):
    """One step of the power-on sequence; pure data the renderer consumes."""

    step: int
    phase: PowerPhase
    label: str
    description: str
    # Region ids in the chassis anatomy lit up at this step.
    active_regions: list[str]
    power_watts: int
    fan_percent: int = Field(ge=0, le=100)
    # Illustrative wall-clock seconds since AC plug-in (not measured timing).
    elapsed_seconds: int
    # UI dwell ticks; long stages (PowerMaxOS boot, pool assembly) get more.
    cycle_cost: int = 1
    # Set only on the SPS self-test step, and only when a battery is asked for
    # (?scenario=battery-aging). Modelled from illustrative constants (sps.py).
    sps_runtime_s: float | None = None
    sps_stranded_soc: float | None = None
    write_pending_limit_gb: float | None = None

    @model_serializer(mode="wrap")
    def _omit_absent_battery(self, handler):
        """A state with no battery figures serialises without the three keys,
        so the default trace is the same bytes it was before they existed."""
        data = handler(self)
        for name, alias in (("sps_runtime_s", "spsRuntimeS"),
                            ("sps_stranded_soc", "spsStrandedSoc"),
                            ("write_pending_limit_gb", "writePendingLimitGb")):
            if getattr(self, name) is None:
                data.pop(name, None)
                data.pop(alias, None)
        return data


class PowerOnResponse(CamelModel):
    trace: list[PowerOnState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; holds no numbers.
    viz: Viz | None = None


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to enterprise storage;
    # spell out Dell jargon (SRDF, SnapVX, DME, FICON, ...) on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str  # e.g. "1 to 8 node pairs (PowerMax 8500)"
    # Chassis regions this category slots into (ids from anatomy.py).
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


MetroArrayState = Literal["serving", "stopped", "destroyed"]


class MetroStep(CamelModel):
    """One moment of an SRDF/Metro failure (metro.py). ``preferred`` is the
    R1 side. Write counts are illustrative."""

    step: int
    label: str
    description: str
    # On the decision step, what the arbiter does about it; else empty.
    ruling: str
    preferred: MetroArrayState
    other: MetroArrayState
    preferred_serving: bool
    other_serving: bool
    # "lost" means the link went with a destroyed site.
    link: Literal["up", "cut", "lost"]
    writes_acked: int
    writes_only_on_preferred: int
    writes_only_on_other: int
    acked_writes_divergent: int
    rpo_writes_lost: int
    service: Literal["up", "stopped"]


class MetroChoice(CamelModel):
    id: str
    name: str


class MetroOutcome(CamelModel):
    failure: str
    arbiter: str
    preferred: MetroArrayState
    other: MetroArrayState
    service: Literal["up", "stopped"]


class MetroStudy(CamelModel):
    """Everything the SRDF/Metro failure panel draws."""

    failure: str
    arbiter: str
    failures: list[MetroChoice]
    arbiters: list[MetroChoice]
    intro: str
    steps: list[MetroStep]
    counterfactual: list[MetroStep]
    counterfactual_note: str
    outcomes: list[MetroOutcome]
    counters_note: str
    witness_note: str
    left_out: list[str]
    sources: list[SourceLink]


class ScenarioInfo(CamelModel):
    id: str
    name: str
    summary: str


class SweepRow(CamelModel):
    """One battery: its age and cabinet air, what the model gives and what
    "energy divided by power" would have said."""

    age_years: int
    cabinet_c: int
    runtime_s: float
    stranded_soc: float
    limit_gb: float
    stop_reason: str
    naive_runtime_s: float
    naive_limit_gb: float


class ReplaceRow(CamelModel):
    limit_gb: int
    cabinet_c: int
    # Age at which the battery, not the fixed limit, binds; None if it never
    # does within the model's 60-year search.
    years: float | None


class PairRow(CamelModel):
    rho: float
    probability: float


class SpsStudy(CamelModel):
    """Everything the battery panel draws. All of it is modelled from
    illustrative constants."""

    intro: str
    caveat: str
    limit_note: str
    mirror_note: str
    replace_note: str
    assumptions: list[Stat]
    dell_states: list[str]
    sweep: list[SweepRow]
    replace_by: list[ReplaceRow]
    single_flush_probability: float
    # The same single flush with the error defined against the true runtime.
    single_flush_probability_other_convention: float
    pair_loss: list[PairRow]
    dump_all_runtime_s: float
    sources: list[SourceLink]
