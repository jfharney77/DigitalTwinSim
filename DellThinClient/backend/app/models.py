"""Data models for the Dell thin-client digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, userDataOnDeviceMb,
pixelsDownMbps, ...), so the React frontend can consume responses directly.

Alias gotcha (see CLAUDE.md): the hero counter ``user_data_on_device_mb``
camelizes to ``userDataOnDeviceMb``, which matches ``frontend/src/types.ts``,
but it is pinned with an explicit alias anyway so a change to the alias
generator cannot silently rename it. The other unit-suffixed fields
(``session_data_mb``, ``device_config_kb``, ``frames_in_ram_mb``,
``pixels_down_mbps``, ``input_up_kbps``, ``round_trip_ms``) were checked by
hand against the TypeScript types.

The subject is a *session*, not a power-on: a Dell Pro Micro Thin Client
running Dell ThinOS 10, managed by Wyse Management Suite, showing a desktop
that runs somewhere else. The hero counter ``userDataOnDeviceMb`` exists to
be zero on every step while the session demonstrably does work, which is
counted on the far side of the network link.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    # On the desk
    "display",   # the monitor: where the pixels land
    "input",     # keyboard and mouse: where the keystrokes start
    "os",        # Dell ThinOS 10 and its broker / protocol clients
    "soc",       # Intel N150 + DDR5: decodes the pixel stream, holds frames in RAM
    "flash",     # UFS / M.2 storage: the OS image, policy and certificates
    "trust",     # UEFI Secure Boot + TPM: checks the image before it runs
    # Between
    "link",      # the network: the only thing joining the two sides
    # Control plane
    "wms",       # Wyse Management Suite: policy, packages, firmware
    "identity",  # the identity provider: password + second factor
    "broker",    # the connection broker: which desktop is yours
    # Where the desktop runs
    "gateway",   # the display-protocol gateway: pixels out, input in
    "desktop",   # the virtual desktop itself
    "host",      # the servers the desktops run on
    "userdata",  # profile and file storage: where the work is kept
    # Outside both
    "cloud",     # the meeting service a video call is exchanged with
]

# Which side of the link a region is on. The renderer outlines each zone from
# this field, so the boundary the twin is about is data.
Zone = Literal["endpoint", "network", "control", "datacentre", "service"]

# A session's life, in order. Phases never regress.
SessionPhase = Literal[
    "off",        # powered off: an OS image and a policy, nothing of the user's
    "boot",       # Secure Boot checks the ThinOS image, then runs it
    "checkin",    # the device checks in to WMS and confirms its policy
    "signin",     # the user authenticates; the broker names their desktop
    "connect",    # the display protocol starts; the first frame arrives
    "work",       # keystrokes up, pixels down; a file is saved, far away
    "drop",       # the link drops: the work pauses, nothing is lost
    "resume",     # the link returns: the same session, as it was left
    "powerloss",  # the plug is pulled mid-sentence
    "empty",      # afterwards: the device holds what it held at the start
    # The call scenarios only (app/calls.py), after "connect".
    "invite",     # a meeting is joined; the plugin answers, or does not
    "call",       # camera and microphone live
    "end",        # the call is over
]

# Which of the broker's timers a link drop outlasts (drops.py).
DropBand = Literal["hold", "auto", "signin", "lost"]

# The desktop session as the datacentre sees it.
SessionStatus = Literal["none", "active", "disconnected"]


def _unset() -> Any:
    """An optional field that is left off the wire when it has no value, so the
    recorded session serialises exactly as it did before calls existed."""
    return Field(default=None, exclude_if=lambda v: v is None)


class Photo(CamelModel):
    """An image; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class StackRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    # Which side of the link the region sits on.
    zone: Zone
    photo: Photo | None = None


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class StackAnatomy(CamelModel):
    """The endpoint, the link and the datacentre, annotated.
    ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[StackRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class SessionState(CamelModel):
    """One moment of the session's life; pure data the renderer consumes."""

    step: int
    phase: SessionPhase
    label: str
    description: str
    # Region ids on the map lit at this step.
    active_regions: list[str]
    device_powered: bool
    link_up: bool
    session_status: SessionStatus
    # The hero counter: megabytes of the user's data persisted on the thin
    # client. Computed by the engine's data ledger, and zero on every step.
    user_data_on_device_mb: float = camel("userDataOnDeviceMb", ge=0)
    # The same ledger's other column: user data written in the datacentre
    # since the session began. This is the proof that work happened.
    session_data_mb: float = Field(ge=0)
    # Files the user has saved (they land in the datacentre).
    files_saved: int = Field(ge=0)
    # Keystrokes typed since the last save, held in the open document inside
    # the desktop session, which is on the far side of the link.
    unsaved_keystrokes_held: int = Field(ge=0)
    # What the device *does* persist: the policy and certificates WMS gave
    # it. Configuration, not user data. Illustrative size.
    device_config_kb: float = Field(ge=0)
    # The picture on screen, held in volatile memory while it is shown.
    frames_in_ram_mb: float = Field(ge=0)
    # The display protocol's two directions. Illustrative.
    pixels_down_mbps: float = Field(ge=0)
    input_up_kbps: float = Field(ge=0)
    # Round trip from key press to changed pixel; 0 with no live session.
    round_trip_ms: float = Field(ge=0)
    # The honest cost: seconds the user could not work because the link was
    # down. Cumulative. Illustrative.
    work_paused_seconds: int = Field(ge=0)
    # UI dwell ticks; the link drop gets the most.
    cycle_cost: int = 1
    # On the drop step only: which of the broker's timers this outage falls
    # within (drops.classify under the worked policy). None elsewhere.
    drop_band: DropBand | None = None
    # Call steps only. The camera's compressed stream up the link.
    camera_uplink_mbps: float | None = _unset()
    # Call media arriving straight from the meeting service (0 when the call
    # comes back inside the display stream instead).
    media_down_mbps: float | None = _unset()
    # Everything on the user's link: camera, direct media, pixels and input.
    link_mbps: float | None = _unset()
    # Region ids the call's media passes through, in order.
    media_path: list[str] | None = _unset()
    endpoint_cpu_pct: float | None = _unset()
    desktop_cpu_cores: float | None = _unset()


class ScenarioInfo(CamelModel):
    """One selectable trace."""

    id: str
    name: str
    summary: str


class CallRow(CamelModel):
    id: str
    name: str
    link_mbps: float
    desktop_cpu_cores: float
    endpoint_cpu_pct: float


class CallTable(CamelModel):
    """The two ways a call can run, side by side (call_panel.py)."""

    camera_raw_mbps: float
    display_video_mbps: float
    base_power_w: float
    sustained_budget_w: float
    budget_box: str
    rows: list[CallRow]
    note: str


class SessionResponse(CamelModel):
    trace: list[SessionState]
    # The on-disk config the device holds before and after (illustrative).
    device_config_kb: float
    intro_title: str = ""
    intro: str = ""
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; holds no numbers.
    viz: Viz | None = None
    # Set on the call scenarios only.
    scenario: str | None = _unset()
    call_table: CallTable | None = _unset()


# --- link drops against the broker's timers (DCI-184) --------------------------

TimerStatus = Literal["read", "to-confirm", "estimate"]


class DropTimer(CamelModel):
    """One timer and how well it is known. ``value_s`` None means never."""

    value_s: float | None
    status: TimerStatus
    source: str
    url: str | None = None


class DropBroker(CamelModel):
    id: str
    name: str
    hold: DropTimer
    auto_reconnect: DropTimer
    logoff: DropTimer
    # What the user sees in each band, in the vendor's terms as far as read.
    band_labels: dict[str, str]
    note: str


class DropCase(CamelModel):
    """The shares for one broker at one hold timer and one median outage."""

    broker: str
    hold_s: float
    median_s: float
    hold_share: float
    auto_share: float
    signin_share: float
    lost_share: float
    mean_outage_s: float
    mean_pause_s: float


class DensityPoint(CamelModel):
    s: float
    d: float


class DropDensity(CamelModel):
    median_s: float
    points: list[DensityPoint]


class DropsResponse(CamelModel):
    brokers: list[DropBroker]
    cases: list[DropCase]
    hold_stops_s: list[float]
    median_stops_s: list[float]
    densities: list[DropDensity]
    sigma_ln: float
    reconnect_s: float
    signin_s: float
    trace_outage_s: float
    default_median_s: float
    condition: str
    illustration: str


# --- how far away the desktop can be (DCI-289) --------------------------------


class LatencyPart(CamelModel):
    """One piece of the distance-free work. Every one is an estimate."""

    id: str
    label: str
    ms: float
    why: str


class LatencyBudget(CamelModel):
    id: str
    ms: float
    jitter_ms: float
    label: str
    basis: str
    url: str | None = None


class ReachRow(CamelModel):
    budget: str
    fps: int
    fixed_ms: float
    network_ms: float
    fibre_km: float
    reach_km: float


class VendorFrameRate(CamelModel):
    vendor: str
    fps: int | None
    says: str
    url: str | None = None


class LatencyWorked(CamelModel):
    """The 1,200 km question: move the desktop, or raise the frame rate?"""

    distance_km: float
    slow_fps: int
    fast_fps: int
    rtt_slow_ms: float
    rtt_fast_ms: float
    saved_ms: float
    same_as_km: float
    answer: str


class LatencyResponse(CamelModel):
    parts: list[LatencyPart]
    frame_rates: list[int]
    default_fps: int
    fibre_ms_per_km: float
    route_factor: float
    jitter_ms: float
    trace_rtt_ms: float
    default_distance_km: float
    budgets: list[LatencyBudget]
    reach: list[ReachRow]
    frame_rate_cost_km: float
    vendor_frame_rates: list[VendorFrameRate]
    microsoft_network_rtt_ms: float
    microsoft_reach_km: float
    microsoft_url: str
    worked: LatencyWorked
    finding: str
    defaults_note: str
    caveat: str


class Explain(CamelModel):
    """One equation the lab tests, with the prose that explains it."""

    id: str
    title: str
    equation: str
    explanation: str


class LatencyLabInputs(CamelModel):
    """The lab's inputs: the reach panel's sliders as one body (DCI-289).

    The defaults are the lab's start: users 1,200 km from the region, a host
    at Citrix's and RDP's default 30 frames a second, and the twin's own
    labelled estimates for every part. ``fps`` 0 is a host that sends nothing.
    """

    distance_km: float = Field(1200.0, ge=0, le=20000)
    fps: float = Field(30.0, ge=0, le=240)
    input_ms: float = Field(1.0, ge=0, le=100)
    render_ms: float = Field(3.0, ge=0, le=100)
    encode_ms: float = Field(5.0, ge=0, le=100)
    decode_ms: float = Field(3.0, ge=0, le=100)
    jitter_ms: float = Field(5.0, ge=0, le=100)
    route_factor: float = Field(1.5, ge=1.0, le=4.0)


# --- the fanless box (DCI-213) -------------------------------------------------

Mount = Literal["flat", "vertical", "behind-monitor"]


class SweepPoint(CamelModel):
    power_w: float
    hotspot_c: float
    junction_c: float


class ThermalProfile(CamelModel):
    id: str
    label: str
    vented: bool
    sweep: list[SweepPoint]
    max_power_touch_w: float
    max_power_junction_w: float
    binding: Literal["touch", "junction"]
    # Seconds from cold to the touch limit at the burst power; None if never.
    burst_to_touch_s: float | None


class ProfilePoint(CamelModel):
    r_mm: float
    ratio: float


class ShellSpread(CamelModel):
    id: str
    label: str
    length_mm: float
    efficiency_pct: float
    # Pad rise if base power left through this one face, K.
    rise_at_base_k: float
    points: list[ProfilePoint]


class ThermalInput(CamelModel):
    name: str
    value: str
    status: Literal["intel", "dell", "notebookcheck", "retailer", "estimate"]
    url: str | None = None


class ThermalResponse(CamelModel):
    room_c: float
    mount: Mount
    effective_room_c: float
    touch_limit_c: float
    junction_limit_c: float
    base_power_w: float
    burst_power_w: float
    profiles: list[ThermalProfile]
    spreading: list[ShellSpread]
    spreading_h: float
    inputs: list[ThermalInput]
    finding: str
    unknown: str
    conservative: str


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
