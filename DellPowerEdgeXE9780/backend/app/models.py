"""Data models for the PowerEdge XE9780 digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, powerWatts, fanWatts, hbmGbOnline,
gpusInDomain, gpuFabricPortsUp, pcieSlotsUsedForGpuNetworking, ...), so the
React frontend can consume responses directly. None of the fields here
camelize ambiguously (``pcie``, ``gpu`` and ``gb`` are whole snake_case
words, so they come out ``Pcie``, ``Gpu`` and ``Gb``); the wire keys are
pinned in ``tests/test_engine.py``. If you add a field that does camelize
ambiguously, pin it with ``Field(alias=...)`` and check
frontend/src/types.ts by hand (see CLAUDE.md).

The subject is the Dell PowerEdge XE9780: a 10U-class air-cooled server with
two Intel Xeon 6 processors and an NVIDIA HGX B300 baseboard carrying eight
Blackwell Ultra GPUs. The XE9680 twin's lesson was that NVLink stops at the
chassis wall and every GPU gets a separate NIC card in a PCIe slot. This
twin's lesson is what changed one generation later: on HGX B300 the eight
ConnectX-8 SuperNICs are part of the GPU baseboard, so the scale-out ports
come out of the GPU tray and no PCIe slot is spent on GPU networking. The
anatomy carries the GPU-to-switch and GPU-to-port wiring as data
(``BoardLink``) so the frontend draws it and the tests can compute where
each fabric port lives.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "gpu",         # the eight Blackwell Ultra SXM modules on the HGX B300 baseboard
    "nvswitch",    # the NVLink switch chips that join the eight GPUs in the tray
    "supernic",    # the eight ConnectX-8 SuperNICs, on the same baseboard
    "fabricport",  # the eight OSFP cages those SuperNICs drive, on the GPU tray
    "compute",     # the x86 host: two Intel Xeon 6 and 32 DDR5 RDIMMs
    "slot",        # the host's PCIe card slots: four on a B300 build
    "storage",     # front NVMe drives and the BOSS-N1 boot module
    "airflow",     # the fan sets: 15 GPU fans and 5 CPU fans
    "power",       # twelve 3,200 W power supplies, drawn as two banks of six
    "management",  # iDRAC10, the BMC that sequences all of this
]

# Power-on phases, in order. The host boots first, the GPU fans are proven
# before the GPU tray gets power, then the tray wakes as one board (GPUs and
# SuperNICs together), NVLink joins the GPUs, and the on-board ports reach
# the scale-out fabric.
PowerOnPhase = Literal[
    "off",       # racked and cabled, AC applied to nothing yet
    "standby",   # AC reaches the supplies; iDRAC10 wakes on standby power
    "post",      # the two Xeon 6 boot: BIOS, DDR5 training, PCIe enumeration
    "airflow",   # the 15 GPU fans spin up and are verified before GPU power
    "gpuinit",   # the HGX tray wakes as one board; HBM3E trains: the long stage
    "nvlink",    # the NVLink switches join the eight GPUs into one domain
    "ports",     # eight on-board ConnectX-8 OSFP ports train to the fabric
    "ready",     # burn-in passed; the server joins the scheduler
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


LinkKind = Literal[
    "nvlink",  # a GPU to the NVLink switch complex: scale-up, inside the tray
    "fabric",  # a GPU to its SuperNIC, or a SuperNIC to its OSFP port: scale-out
]


class BoardLink(CamelModel):
    """One connection on the HGX baseboard, between two regions.

    The frontend draws a line between the two regions' centres. The tests
    walk the ``fabric`` links from each GPU to find the region its scale-out
    port lives in, which is how the hero counter is computed, not assumed."""

    id: str
    kind: LinkKind
    a: str
    b: str


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class NodeAnatomy(CamelModel):
    """The server map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[NodeRegion]
    # The baseboard wiring, as data: the lines the drawing derives.
    links: list[BoardLink] = Field(default_factory=list)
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
    # Whole-server draw in watts (illustrative); eight 1,100 W GPUs dominate.
    power_watts: int
    # The part of power_watts spent turning fans (illustrative; Dell
    # publishes fan counts, not fan power).
    fan_watts: int
    # Fan duty, percent of full speed (illustrative).
    fan_percent: int = Field(ge=0, le=100)
    # HBM3E online across the eight GPUs, GB: 0, then 8 x 270 = 2,160
    # (270 GB per GPU is Dell's product-page figure).
    hbm_gb_online: int = Field(ge=0, le=2160)
    # GPUs joined by NVLink into one domain: 0 or 8, never between.
    gpus_in_domain: int = Field(ge=0, le=8)
    # On-board ConnectX-8 OSFP ports trained onto the scale-out fabric.
    gpu_fabric_ports_up: int = Field(ge=0, le=8)
    # PCIe card slots carrying a GPU's scale-out port. Exists to be zero.
    pcie_slots_used_for_gpu_networking: int = Field(ge=0)
    # Illustrative wall-clock seconds since AC was applied.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (the GPU tray's bring-up) gets more.
    cycle_cost: int = 1


class PowerOnResponse(CamelModel):
    trace: list[PowerOnState]
    # The Power-on page's landing prose, leveled like every other block of
    # text in the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; holds no numbers.
    viz: Viz | None = None


# The phases of the ``port-down`` failure scenario. ``ready`` is the default
# trace's last phase; the rest exist only in the scenario.
ScenarioPhase = Literal[
    "ready",      # eight ports up, the job exchanging data between servers
    "link-lost",  # GPU 5's port goes down
    "aborted",    # the running job's communicator fails and is torn down
    "rerouted",   # restarted: GPU 5's share rides NVLink to GPU 6's NIC
    "resplit",    # the other case: the payload re-cut evenly over seven ports
    "repaired",   # eight ports again
]


class ScenarioState(PowerOnState):
    """A step of a failure scenario. The default trace carries none of the
    extra fields."""

    phase: ScenarioPhase
    # The port that is down and the SuperNIC behind it, to be drawn grey.
    dead_regions: list[str] = Field(default_factory=list)
    # Region ids, in order, along each road a dead port's traffic now takes.
    detour_paths: list[list[str]] = Field(default_factory=list)
    # Load on the busiest live port, in healthy shares. None while the job's
    # cross-server phase is not running.
    shares_on_busiest_port: float | None = None
    # Time of the cross-server phase over its healthy time: a bandwidth bound.
    cross_time_factor: float | None = None


class ScenarioInfo(CamelModel):
    """One failure scenario of ``/api/poweron``."""

    id: str
    title: str
    summary: str


class RepairRow(CamelModel):
    """What one kind of fault takes to repair."""

    id: str
    part: str
    where: str
    work: str


class ScenarioPowerOnResponse(PowerOnResponse):
    """A scenario's answer. Its own type so that leveling, which rebuilds a
    model from its dump, keeps the scenario steps' extra fields."""

    trace: list[ScenarioState]
    repairs: list[RepairRow] = Field(default_factory=list)
    sources: list[SourceLink] = Field(default_factory=list)


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to GPU servers;
    # spell out Dell and NVIDIA jargon (HGX, SXM, NVLink, SuperNIC, OSFP,
    # ...) on first use.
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


# --- one dead SuperNIC: the decision read-out (DCI-344, app/nicfault.py) -------

class NicFaultRequest(CamelModel):
    """The panel's settings. Every one is the reader's estimate."""

    phi: float = Field(0.25, ge=0, le=0.9)
    overlap: bool = False
    split: Literal["fixed", "even"] = "fixed"
    window_h: float = Field(12.0, ge=0, le=720)
    restart_h: float = Field(0.5, ge=0, le=48)
    tray_h: float = Field(4.0, ge=0, le=168)
    abort_h: float = Field(0.0, ge=0, le=48)
    spare: bool = True


class NicFaultChoice(CamelModel):
    id: Literal["degrade", "spare", "tray"]
    cost_h: float
    available: bool


class NicFaultAnswer(CamelModel):
    """The three choices for one setting."""

    phi: float
    overlap: bool
    split: str
    shares_on_busiest_port: float
    slowdown: float
    loss_rate: float
    # With overlap: the largest share that still loses nothing. Else None.
    no_loss_ceiling: float | None = None
    choices: list[NicFaultChoice]
    best: str
    # None: running degraded never costs as much. 0: it costs more at once.
    break_even_spare_h: float | None = None
    break_even_tray_h: float | None = None


class NicFaultWorkedRow(CamelModel):
    phi: float
    loss_rate: float
    break_even_spare_h: float | None = None
    break_even_tray_h: float | None = None


class NicFaultReroute(CamelModel):
    dead_gpu: str
    neighbour: str
    path: list[str]
    port: str


class NicFaultTable(CamelModel):
    """GET /api/nic-fault: the defaults, the worked table, each GPU's
    reroute, and what was read."""

    defaults: NicFaultRequest
    rows: list[NicFaultWorkedRow]
    reroutes: list[NicFaultReroute]
    notes: list[str]
    sources: list[SourceLink]
