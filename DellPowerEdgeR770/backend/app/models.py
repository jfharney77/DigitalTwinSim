"""Data models for the PowerEdge R770 digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, scmWatts, hostWatts,
unverifiedHostWatts, modulesIdentified, ...), so the React frontend can
consume responses directly. None of the fields here camelize ambiguously, so
no explicit aliases are needed. If you add one that does, pin it with
``Field(alias=...)`` and check frontend/src/types.ts by hand (see CLAUDE.md).

The subject is the Dell PowerEdge R770: a 2U, two-socket Intel Xeon 6 rack
server and the R760's successor. What separates it from the R760 twin is not
the silicon but the construction. It is Dell's first mainstream server built
to the Open Compute Project's DC-MHS (Data Center Modular Hardware System)
family of specifications: the board that carries the processors is a host
processor module (HPM), and the management controller, iDRAC10, lives on a
separate card, the DC-SCM, that joins the HPM through one standard connector.
The anatomy draws those as separate parts, and the trace tracks power by
module so the tests can check which module is awake when.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "storage",    # the front drive bay and its backplane
    "cooling",    # six hot-swap fans
    "cpu",        # two Intel Xeon 6 sockets, on the HPM
    "memory",     # four banks of eight DDR5 slots, on the HPM
    "hpm",        # the rest of the host processor module: its rear stem
    "connector",  # the DC-SCI edge connector: the joint the twin is about
    "scm",        # the DC-SCM card carrying iDRAC10
    "network",    # an OCP NIC 3.0 card
    "boot",       # the BOSS-N1 DC-MHS boot module
    "riser",      # PCIe risers cabled to the HPM's M-XIO connectors
    "power",      # two hot-swap power supplies at the rear corners
]

#: The kinds that are physically part of the HPM, the board that used to be
#: called the motherboard. Everything else plugs into it.
HPM_KINDS = frozenset({"cpu", "memory", "hpm"})

# Power-on phases, in order. The management module comes first and alone:
# standby power wakes the DC-SCM, iDRAC10 boots there and checks the firmware
# it is about to hand the host, and only then do the HPM's main rails come up.
PowerOnPhase = Literal[
    "off",        # racked, no AC
    "standby",    # AC applied: standby power reaches the DC-SCM and nothing else
    "scm",        # iDRAC10 boots on the DC-SCM from its hardware root of trust
    "verify",     # host firmware is verified before the host gets power
    "inventory",  # iDRAC10 identifies every module on the standby sidebands
    "poweron",    # main rails up: the HPM is energized, fans spin
    "post",       # DDR5 training (the long stage), then PCIe enumeration
    "boot",       # UEFI hands over to the bootloader on the BOSS-N1 mirror
    "os",         # operating system running; iDRAC10 keeps watching
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class NodeRegion(CamelModel):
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


class NodeAnatomy(CamelModel):
    """The server floorplan, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[NodeRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class PowerOnState(CamelModel):
    """One step of the power-on sequence; pure data the renderer consumes."""

    step: int
    phase: PowerOnPhase
    label: str
    description: str
    # Region ids in the anatomy lit up at this step.
    active_regions: list[str]
    # The power ledger, by module (illustrative watts). The three terms sum
    # to power_watts on every step; the test asserts it.
    scm_watts: int = Field(ge=0)         # the DC-SCM, on the standby rail
    host_watts: int = Field(ge=0)        # the HPM's main rails: CPUs, DIMMs, VRs
    peripheral_watts: int = Field(ge=0)  # fans, drives, NIC, BOSS, risers
    power_watts: int = Field(ge=0)       # DC total out of the supplies
    # True once iDRAC10's root of trust has verified the host firmware.
    firmware_verified: bool
    # Watts the host draws while its firmware is still unverified. Exists to
    # be zero: the HPM is not energized until the DC-SCM has said yes.
    unverified_host_watts: int = Field(ge=0)
    # Replaceable modules iDRAC10 has identified, 0 then all of them.
    modules_identified: int = Field(ge=0)
    # Fan duty, 0-100 (illustrative).
    fan_percent: int = Field(ge=0, le=100)
    # Illustrative wall-clock seconds since AC was applied.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (DDR5 memory training) gets more.
    cycle_cost: int = 1


class PowerOnResponse(CamelModel):
    trace: list[PowerOnState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; carries no numbers.
    viz: Viz | None = None
    # The Power-on page's landing prose, leveled like every other block of
    # text in the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


# Repair traces (app/scenarios.py): a failed board is swapped. A separate
# phase list and state, so the power-on trace carries no new field.
RepairPhase = Literal[
    "fault",         # a board has failed
    "standby-only",  # AC present, main rails off, the server cannot run
    "pull",          # AC removed, the failed board comes out
    "fit",           # the replacement goes in, still unpowered
    "scm",           # AC back: iDRAC10 boots on the DC-SCM
    "verify",        # host firmware is verified before the host gets power
    "inventory",     # iDRAC10 identifies the modules
    "restore",       # Easy Restore prompts (DC-SCM replacement only)
    "os",            # operating system back
]

# Where an item is after the repair.
StaysWith = Literal[
    "server",     # still there, nothing to do
    "restored",   # comes back from the backup flash when Easy Restore is run
    "old-board",  # goes out with the board that was removed
    "unknown",    # nothing this twin read says
]


class Carried(CamelModel):
    """One thing an operator cares about, and where it is after the repair."""

    item: str
    stays_with: StaysWith
    basis: Literal["sourced", "unknown"]
    note: str
    source: str | None = None  # the URL, for every sourced row
    source_label: str | None = None


class RepairState(PowerOnState):
    """A step of a repair: the power-on fields plus the parts in motion."""

    phase: RepairPhase
    ac_present: bool
    failed_regions: list[str] = Field(default_factory=list)
    removed_regions: list[str] = Field(default_factory=list)
    fitted_regions: list[str] = Field(default_factory=list)
    carried: list[Carried]


class ScenarioInfo(CamelModel):
    id: str
    name: str
    summary: str


class TrainingCase(CamelModel):
    """Memory training time for one build (``app/training.py``, DCI-260)."""

    dimms: int
    ranks_per_dimm: int
    ranks_per_channel: int
    full_seconds: int
    saved_seconds: int  # saved results reused; needs unchanged memory


class TrainingResponse(CamelModel):
    basis: Literal["estimate"] = "estimate"
    note: str
    default_dimms: int
    default_ranks: int
    reboots_per_year: int
    cases: list[TrainingCase]


class RepairResponse(CamelModel):
    scenario: str
    trace: list[RepairState]
    viz: Viz | None = None
    intro_title: str = ""
    intro: str = ""


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to the product;
    # spell out Dell and OCP jargon (HPM, DC-SCM, M-XIO, BOSS, ...) on
    # first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Regions this category slots into (ids from anatomy.py).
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
