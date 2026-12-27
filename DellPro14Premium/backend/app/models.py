"""Data models for the Dell Pro 14 Premium (PA14260) digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, osRunning, devicesShipped, ...), so
the React frontend can consume responses directly.

Alias gotcha (see CLAUDE.md): ``on_ac`` camelizes to ``onAc`` and
``os_hops_on_path`` to ``osHopsOnPath``; both are pinned with explicit
aliases so the alias generator cannot rename them, and ``kvm_session_open``
is pinned as ``kvmSessionOpen``. ``frontend/src/types.ts`` matches by hand.

The subject is a *repair*, not a power-on: a remote worker's laptop whose
Windows will not boot, reached by IT through Intel vPro's Active Management
Technology (AMT), which runs on the management engine inside the chipset
and needs only power and a network path. The hero counter
``devicesShipped`` exists to be zero, and it is computed from which
management channel can reach the machine at each step.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_serializer

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "console",  # the IT technician's console, somewhere else
    "server",   # the management server the laptop's firmware dials out to
    "network",  # the home router and the internet behind it
    "radio",    # the Intel Wi-Fi 7 card: shared by Windows and the firmware
    "wwan",     # the optional 5G modem: driven by Windows only
    "cpu",      # the Core Ultra Series 3 processor cores
    "memory",   # LPDDR5X
    "os",       # Windows 11 and the in-band management agent inside it
    "storage",  # the SSD Windows lives on
    "panel",    # the screen and keyboard: the user's, borrowable by KVM
    "me",       # the management engine (CSME) that runs AMT
    "flash",    # the firmware flash holding AMT's settings and event log
    "power",    # the embedded controller: power button, rails, charging
    "supply",   # the USB-C AC adapter
    "battery",  # the 60 Wh pack
]

# Which part of the picture a region belongs to. The renderer outlines each
# zone from this field, so the two bands of the laptop are data.
Zone = Literal["outside", "shared", "host", "standby"]

# The repair, in order. Phases never regress.
RepairPhase = Literal[
    "working",   # an ordinary day: Windows up, managed in-band
    "failure",   # an update reboots the machine into a boot loop
    "off",       # the user powers it off; the firmware keeps the radio
    "connect",   # IT reaches the firmware through its outbound tunnel
    "poweron",   # remote power-on, steered into the recovery environment
    "consent",   # the user reads a six-digit code off the screen
    "unlock",    # encrypted-drive scenarios: WinRE asks for the recovery key
    "repair",    # remote screen and keyboard, below the operating system
    "reboot",    # remote reset; Windows boots
    "handback",  # session closed and logged; in-band management resumes
]

HostState = Literal["running", "boot-failed", "off", "recovery", "booting"]
Channel = Literal["none", "in-band", "out-of-band"]
RecoveryKeySource = Literal["directory", "user-printout", "none"]


class Photo(CamelModel):
    """An image; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class BoardRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    zone: Zone = "host"
    photo: Photo | None = None


class ManagementPath(CamelModel):
    """A route a management action takes, as an ordered list of region ids.

    The renderer draws the active one as a line through the regions' centres,
    and the engine counts how many of its hops are the operating system or
    the disk it lives on — so "out-of-band" is a property of the drawing's
    data, not a label."""

    id: str
    kind: Literal["in-band", "out-of-band"]
    label: str
    hops: list[str]


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class LaptopAnatomy(CamelModel):
    """The management map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[BoardRegion]
    paths: list[ManagementPath] = Field(default_factory=list)
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class RepairState(CamelModel):
    """One stretch of the repair; pure data the renderer consumes."""

    step: int
    phase: RepairPhase
    label: str
    description: str
    # Region ids on the map lit at this step.
    active_regions: list[str]
    host_state: HostState
    os_running: bool
    on_ac: bool = camel("onAc")
    # What could carry a management action right now (both computed).
    in_band_reachable: bool
    out_of_band_reachable: bool
    # The channel IT is actually using at this step, and its path.
    channel: Channel
    active_path: str | None = None
    # Hops of the active path that are Windows or its disk. Zero on every
    # out-of-band step, computed from the path data.
    os_hops_on_path: int = camel("osHopsOnPath", ge=0)
    kvm_session_open: bool = camel("kvmSessionOpen")
    # Cumulative things the person at the laptop had to do.
    user_actions: int = Field(ge=0)
    # The hero counter: laptops put in a box. Exists to be 0. Computed.
    devices_shipped: int = Field(ge=0)
    # The same steps on a laptop with no out-of-band channel. Computed.
    shipped_without_oob: int = Field(ge=0)
    # When the stretch ends, and how long it lasts (illustrative).
    elapsed_minutes: float
    duration_minutes: float = Field(gt=0)
    # UI dwell ticks; the repair itself gets most.
    cycle_cost: int = 1
    # Set only by the encrypted-drive scenarios, and left off the wire
    # otherwise: the plain repair does not model the drive's encryption.
    drive_locked: bool | None = None
    recovery_key_source: RecoveryKeySource | None = None

    @model_serializer(mode="wrap")
    def _omit_unmodelled(self, handler):
        data = handler(self)
        if self.drive_locked is None:
            for name in ("drive_locked", "driveLocked",
                         "recovery_key_source", "recoveryKeySource"):
                data.pop(name, None)
        return data


class ScenarioInfo(CamelModel):
    id: str
    title: str
    summary: str


class RepairResponse(CamelModel):
    trace: list[RepairState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; carries no numbers.
    viz: Viz | None = None
    # The illustrative length of the alternative: box, courier, bench, back.
    ship_round_trip_days: float
    intro_title: str = ""
    intro: str = ""


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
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
    narrative: list[str]
    config: list[UseCaseItem]
    outcomes: list[Stat] = Field(default_factory=list)


# -- which builds can be reached (DCI-222) ----------------------------------

class LaptopConfig(CamelModel):
    """One configuration card from Dell's listing, transcribed. Every string
    is as the page shows it, on ``read_date``."""

    id: str
    family: Literal["200U", "200V"]
    processor: str
    memory: str
    storage: str
    display: str
    price: str
    # The vPro label on the card, verbatim; None when the card carries none.
    vpro_label: str | None = None
    vpro: bool = camel("vpro")
    # Whether the optional RJ45 port can be had with this processor family
    # (laptop chassis only; the card does not name the chassis).
    rj45: bool = camel("rj45")
    out_of_stock: bool = False


class LaptopConfigRow(LaptopConfig):
    """A card with what the engine says about it."""

    devices_shipped: int = Field(ge=0)
    badge: str


class LaptopModel(CamelModel):
    id: str
    name: str
    configs: list[LaptopConfigRow] = Field(default_factory=list)


class ModelsResponse(CamelModel):
    models: list[LaptopModel]
    read_date: str
    source: str
    count_line: str
    # What the label does not settle, the manual's facts, and the caveats.
    notes: list[str]


# -- a whole fleet (DCI-194) ------------------------------------------------

class FleetRequest(CamelModel):
    """The help desk's inputs. Every share is the reader's own fleet's
    number; the defaults are illustrative."""

    n: int = Field(2000, ge=1, le=1_000_000)
    technicians: int = Field(20, ge=1, le=10_000)
    provisioned: float = Field(0.90, ge=0, le=1)
    wifi: float = Field(0.85, ge=0, le=1)
    on: float = Field(0.0, ge=0, le=1)
    ac: float = Field(0.60, ge=0, le=1)
    # The share on AC when the help desk says "plug it in before you call".
    script_ac: float = Field(0.95, ge=0, le=1)
    # Technician working hours available; None means no deadline.
    deadline_h: float | None = Field(None, gt=0, le=400)
    # Technician minutes spent in the repair step; None keeps the trace's.
    repair_minutes: float | None = Field(None, ge=0, le=240)
    # The share of encrypted laptops whose BitLocker recovery key IT holds.
    # 1.0 reproduces the plan that does not ask.
    key_escrowed: float = Field(1.0, ge=0, le=1)


class FleetRow(CamelModel):
    id: Literal["today", "script"]
    label: str
    ac: float
    reachable_share: float
    reachable: int
    # Reachable, but encrypted with a key nobody holds.
    reachable_no_key: int
    rescued: int
    shipped: int
    rounds: int
    wall_minutes: float


class FleetResponse(CamelModel):
    request: FleetRequest
    rows: list[FleetRow]
    # Technician minutes per rescue, summed from the trace's steps.
    rescue_minutes: float
    # The part of it that the trace carries out-of-band.
    out_of_band_minutes: float
    # Rescues one technician finishes before the deadline; None without one.
    per_technician: int | None = None
    intro_title: str
    intro: str
    takeaway: str
    caveats: list[str]
