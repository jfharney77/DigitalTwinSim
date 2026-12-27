"""Data models for the Dell Pro P 27 USB-C Hub Conferencing Monitor (P2726DEB) twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, usbHost, devicesOn, cameraImage,
wallWatts, ...), so the React frontend can consume responses directly.

Alias gotcha (see CLAUDE.md): every state field carries an explicit
``camel(...)`` alias, so a change to the alias generator cannot silently rename
one. Checked by hand against ``frontend/src/types.ts``.

The subject is one video call on a shared desk. The camera, the microphones,
the speakers and the network port are USB devices behind the monitor's hub, so
they belong to whichever computer the monitor's USB upstream is switched to.
The hero counter ``devicesSplit`` exists to be 0: the conferencing devices
never divide between two computers. The power ledger is
``wallWatts == monitorWatts + pdWattsToLaptop + downstreamWatts``.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

# Kind names are the shared palette's (packages/twin-ui legend): ``capture``
# is the microphone array and ``driver`` the pair of speaker drivers.
RegionKind = Literal[
    "host",       # a computer on the desk
    "cable",      # the one USB-C cable: power, video and USB together
    "videolink",  # a video-only cable (HDMI)
    "usblink",    # a USB upstream cable (USB-B at the monitor)
    "usbup",      # a USB upstream port on the monitor (USB-C or USB-B)
    "videoin",    # a video-only input (HDMI)
    "scaler",     # input selection: which computer's picture is on the panel
    "panel",      # the LCD panel
    "kvm",        # the switch that points the hub at one upstream port
    "hub",        # the USB hub every built-in device hangs from
    "camera",     # the webcam, with its manual shutter
    "capture",    # the microphone array
    "driver",     # the two speakers
    "nic",        # the RJ45 Ethernet port, a USB network adapter
    "ports",      # downstream USB ports for the desk's own devices
    "pd",         # USB Power Delivery to the USB-C upstream port
    "power",      # the monitor's internal power supply
]

# One call, in order. Phases never regress.
DeskPhase = Literal[
    "off",        # monitor in standby, laptop not plugged in
    "plug",       # laptop on USB-C: power contract, picture
    "enumerate",  # hub, camera, microphones, speakers, network appear on the laptop
    "join",       # the call starts: camera in use, image flowing
    "shutter",    # shutter closed, then opened: enumerated throughout
    "kvm",        # switch to the desktop: every device moves at once
    "return",     # switch back: devices return, the call must reselect them
    "end",        # the call ends, the camera is released
]

HostId = Literal["laptop", "desktop", "none"]


class Photo(CamelModel):
    """An image; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class DeskRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    # Which part of the picture the region belongs to: "desk", "cable" or
    # "monitor". The renderer outlines the monitor from this field.
    zone: str = "monitor"
    photo: Photo | None = None


class Wire(CamelModel):
    """A connection between two regions, as data. ``path`` is what it carries:
    "power", "video", "usb" or "all" (the USB-C cable)."""

    a: str
    b: str
    path: str


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class DeskAnatomy(CamelModel):
    """The desk map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[DeskRegion]
    wires: list[Wire] = Field(default_factory=list)
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class HostState(CamelModel):
    """One computer's share of the monitor at one moment."""

    id: str
    label: str
    # How it reaches the monitor: "usb-c" (one cable) or "hdmi+usb-b" (two).
    link: str
    connected: bool
    cables: int = camel("cables", ge=0, le=2)
    has_video: bool = camel("hasVideo")
    has_usb: bool = camel("hasUsb")
    # Monitor devices enumerated on this computer right now.
    devices: list[str] = Field(default_factory=list)
    in_call: bool = camel("inCall")
    # Watts this computer takes from the monitor. Only the USB-C upstream
    # port delivers power.
    charge_watts: float = camel("chargeWatts", ge=0)


class DeskState(CamelModel):
    """One moment of the call; pure data the renderer consumes."""

    step: int
    phase: DeskPhase
    label: str
    description: str
    # Region ids on the map lit at this step.
    active_regions: list[str] = camel("activeRegions")

    laptop_plugged: bool = camel("laptopPlugged")
    # Whose picture is on the panel, and which upstream port the hub faces.
    video_host: HostId = camel("videoHost")
    usb_host: HostId = camel("usbHost")
    # Device id -> host id, for every device that is enumerated. Empty until
    # a host has enumerated the hub.
    devices_on: dict[str, str] = camel("devicesOn", default_factory=dict)
    # The hero counter: devices whose host is not ``usb_host``. Exists to be 0.
    devices_split: int = camel("devicesSplit", ge=0, le=0)

    camera_in_use: bool = camel("cameraInUse")
    shutter_closed: bool = camel("shutterClosed")
    # True only when an application is using the camera and the shutter is
    # open. False with the shutter closed, whatever the host.
    camera_image: bool = camel("cameraImage")

    # The call runs on the laptop from ``join`` to ``end``.
    call_active: bool = camel("callActive")
    call_camera: bool = camel("callCamera")
    call_microphones: bool = camel("callMicrophones")
    call_speakers: bool = camel("callSpeakers")
    # How many of the monitor's three conferencing devices the call is using.
    call_devices: int = camel("callDevices", ge=0, le=3)
    # The same call with a webcam and a headset plugged into the laptop
    # itself: 3 for as long as the call is up.
    cf_call_devices: int = camel("cfCallDevices", ge=0, le=3)
    # Devices present on the laptop that the call is not using yet.
    reselect_pending: int = camel("reselectPending", ge=0, le=3)
    # Running count of device detachments the call has suffered.
    call_devices_lost: int = camel("callDevicesLost", ge=0)

    # Power. The contract is a ceiling on the USB-C upstream port; the ledger
    #   wall_watts == monitor_watts + pd_watts_to_laptop + downstream_watts
    pd_contract_watts: float = camel("pdContractWatts", ge=0)
    pd_watts_to_laptop: float = camel("pdWattsToLaptop", ge=0)
    downstream_watts: float = camel("downstreamWatts", ge=0)
    monitor_watts: float = camel("monitorWatts", ge=0)
    wall_watts: float = camel("wallWatts", ge=0)

    # Which computer each tinted map region belongs to (region id -> host id).
    region_owners: dict[str, str] = camel("regionOwners", default_factory=dict)
    hosts: list[HostState]

    # Illustrative clock, milliseconds since the monitor was in standby.
    elapsed_ms: int = camel("elapsedMs", ge=0)
    # UI dwell ticks; the stage you actually wait for gets the most.
    cycle_cost: int = camel("cycleCost", default=1)


class DeskResponse(CamelModel):
    trace: list[DeskState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    pd_watts: float
    max_wall_watts: float
    operating_watts: float
    standby_watts: float
    # The conferencing devices, in the order the UI lists them.
    devices: list[str] = Field(default_factory=list)
    intro_title: str = ""
    intro: str = ""


# The ``?scenario=`` view of the same call: how the laptop reaches the network.
# The default trace assumes ``wifi-fallback`` and carries none of these fields.
LaptopNetwork = Literal["wifi-fallback", "wired-only"]
# "monitor-ethernet": through the monitor's USB network adapter. "none": no
# network, including an adapter that is back but has no address yet.
NetworkPath = Literal["monitor-ethernet", "wifi", "none"]
# "none": no call has started, or it has ended.
CallState = Literal["active", "reconnecting", "dropped", "none"]


class NetworkState(DeskState):
    """A desk step that also says how the call reaches the network."""

    laptop_network: LaptopNetwork = camel("laptopNetwork")
    network_path: NetworkPath = camel("networkPath")
    call_state: CallState = camel("callState")
    # Why the call is not up, while it is dropped or reconnecting; else empty.
    call_drop_reason: str = camel("callDropReason", default="")


class NetworkRow(CamelModel):
    """What one setting loses at the switch. Every value but the two sentences
    is read from that setting's own run."""

    laptop_network: LaptopNetwork = camel("laptopNetwork")
    label: str
    network_path_after_switch: NetworkPath = camel("networkPathAfterSwitch")
    call_state_after_switch: CallState = camel("callStateAfterSwitch")
    devices_lost: int = camel("devicesLost", ge=0, le=3)
    call_lost: bool = camel("callLost")
    what_happens: str = camel("whatHappens")


class ScenarioInfo(CamelModel):
    """One scenario of ``/api/desk``; the two facts come from its own run."""

    id: str
    title: str
    summary: str
    call_survives_switch: bool = camel("callSurvivesSwitch")
    devices_lost: int = camel("devicesLost", ge=0, le=3)


class NetworkDeskResponse(DeskResponse):
    scenario: str
    trace: list[NetworkState]
    comparison: list[NetworkRow]
    # What a reader can do about it.
    fix: str = ""


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str
    details: str
    # Where the option's facts were read: one of catalog.SOURCES' labels.
    source: str = ""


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
