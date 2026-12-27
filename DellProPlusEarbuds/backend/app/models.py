"""Data models for the Dell Pro Plus Earbuds (EB525) twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, hostsHeard, hostsPaired, ...), so the
React frontend can consume responses directly.

Alias gotcha (see CLAUDE.md): the hero counter and every field whose
camelCase could be guessed two ways carries an explicit ``camel(...)`` alias,
so a change to the alias generator cannot silently rename it. Checked by hand
against ``frontend/src/types.ts``.

The subject is one working day of one pair of earbuds that several computers
and a phone all want. Three counts run through every state and are never
allowed to be confused: hosts in the pairing list, hosts with a live link,
and hosts whose audio is actually rendered. The hero counter ``hostsHeard``
exists to be 1 whenever anything plays, and is never 2.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "host",        # a laptop, a phone, a desk PC: something that wants the ears
    "usb",         # the Dell Wireless USB-C Audio Receiver, plugged into a host
    "radio",       # a radio path between a host and the earbuds
    "soc",         # the earbuds' own controller: where one host is chosen
    "driver",      # the speakers: the downlink ends here
    "mode",        # the listening mode: noise cancellation or transparency
    "model",       # microphones and the AI noise model: uplink only
    "charger",     # the charging case, which also stores the receiver
    "management",  # Dell Display and Peripheral Manager
]

# The day, in order. Phases never regress. The spec's "active, switch, active"
# is spelled media / switch / call / resume here, because a phase name may not
# be visited twice.
DayPhase = Literal[
    "case-closed",  # earbuds and receiver in the closed case
    "paired",       # case open: the pairing list exists, no link yet
    "connected",    # links come up, nothing is playing
    "media",        # one host's media is heard
    "switch",       # a call arrives on a host that is not the one heard
    "call",         # the call host is heard, both directions
    "resume",       # the call ends and media comes back
    "docked",       # earbuds and receiver back in the case
]

RadioPath = Literal["receiver", "bluetooth"]

#: What a host is doing with the earbuds at one moment.
HostStatus = Literal[
    "paired",     # in the pairing list, no live link
    "connected",  # live link, sending nothing
    "playing",    # sending media, and it is the host heard
    "paused",     # its media was paused because another host took the audio
    "ringing",    # a call is arriving on it
    "in-call",    # its call is the audio heard
]

Stream = Literal["none", "media", "call"]

ListeningMode = Literal["anc", "transparency"]


class Photo(CamelModel):
    """An image; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class EarbudRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    # Which part of the picture the region belongs to: "hosts", "air",
    # "earbuds" or "case". The renderer outlines the earbuds from this field.
    zone: str = "earbuds"
    photo: Photo | None = None


class MapLink(CamelModel):
    """One drawn connection between two regions, by region id."""

    a: str
    b: str
    kind: Literal["usb", "receiver", "bluetooth", "downlink", "uplink"]


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class EarbudAnatomy(CamelModel):
    """The map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[EarbudRegion]
    links: list[MapLink] = Field(default_factory=list)
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class HostLink(CamelModel):
    """One host, as the earbuds see it at one moment."""

    id: str
    label: str
    # The radio path this host uses to reach the earbuds.
    path: RadioPath
    status: HostStatus
    paired: bool
    connected: bool
    heard: bool


class EarbudState(CamelModel):
    """One moment of the day; pure data the renderer consumes."""

    step: int
    phase: DayPhase
    label: str
    description: str
    # Region ids on the map lit at this step.
    active_regions: list[str]
    # The regions on the path of the one host that is heard: a subset of
    # active_regions, empty when nothing is heard.
    heard_regions: list[str] = camel("heardRegions", default_factory=list)

    hosts: list[HostLink]

    # The chain the twin exists to show: heard <= connected <= paired <= limit.
    hosts_paired: int = camel("hostsPaired", ge=0)
    hosts_connected: int = camel("hostsConnected", ge=0)
    # The hero counter: hosts whose audio is rendered. 1 while anything plays,
    # 0 otherwise, never 2.
    hosts_heard: int = camel("hostsHeard", ge=0, le=1)
    # The same chain as a ledger of the pairing list, closed on every step:
    #   hosts_paired == hosts_heard + hosts_waiting + hosts_not_linked
    hosts_waiting: int = camel("hostsWaiting", ge=0)
    hosts_not_linked: int = camel("hostsNotLinked", ge=0)
    # Hosts that are sending or offering audio (playing, paused media, a
    # ringing or live call). This can exceed one; hosts_heard cannot.
    hosts_wanting: int = camel("hostsWanting", ge=0)
    # hosts_heard beyond one: the count that exists to be 0.
    hosts_heard_beyond_one: int = camel("hostsHeardBeyondOne", ge=0)

    # Who is heard, over which path, and what kind of audio it is.
    active_host: str | None = camel("activeHost", default=None)
    active_path: RadioPath | None = camel("activePath", default=None)
    stream: Stream = "none"
    # The host whose media was paused when another host took the audio.
    paused_host: str | None = camel("pausedHost", default=None)

    # A mode of the active state: None when nothing is in the ears.
    listening_mode: ListeningMode | None = camel("listeningMode", default=None)
    # The uplink exists only during a call: microphones and the noise model.
    mic_open: bool = camel("micOpen", default=False)

    case_open: bool = camel("caseOpen", default=False)
    earbuds_in_case: bool = camel("earbudsInCase", default=True)
    receiver_in_case: bool = camel("receiverInCase", default=True)

    # Illustrative clock, milliseconds since the case was closed on the desk.
    elapsed_ms: int = camel("elapsedMs", ge=0)
    # UI dwell ticks; the beat that carries the idea gets the most.
    cycle_cost: int = 1


class ArbitrationRow(CamelModel):
    """One case of the twin's arbitration rule: who is heard afterwards."""

    id: str
    incumbent: str
    challenger: str
    winner: Literal["incumbent", "challenger"]
    outcome: str
    # What happens to the host that is not heard.
    loser: str
    basis: str


class DayResponse(CamelModel):
    trace: list[EarbudState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; carries no numbers.
    viz: Viz | None = None
    # Dell's stated limit on the pairing list.
    pairing_limit: int
    # The twin's own arbitration rule, case by case.
    arbitration: list[ArbitrationRow]
    arbitration_note: str = ""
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


# The battery planner (``app/battery.py``). Separate from the trace: no field
# above carries a charge.

BlockKind = Literal["media", "call", "idle", "case"]


class BatteryBlockResult(CamelModel):
    kind: BlockKind
    hours: float
    charge_after: float = camel("chargeAfter", ge=0, le=1)


class BatteryStop(CamelModel):
    """The first block in which the earbuds stop."""

    index: int
    kind: BlockKind
    hours_into_block: float = camel("hoursIntoBlock", ge=0)


class BatteryPreset(CamelModel):
    id: str
    label: str
    media_h: float = camel("mediaH", ge=0)
    call_h: float = camel("callH", ge=0)
    charge_used: float = camel("chargeUsed", ge=0)


class BatteryResponse(CamelModel):
    media_h: float = camel("mediaH", ge=0)
    call_h: float = camel("callH", ge=0)
    media_rated_h: float = camel("mediaRatedH")
    call_rated_h: float = camel("callRatedH")
    music_hours_per_call_hour: float = camel("musicHoursPerCallHour")
    quick_charge_minutes: float = camel("quickChargeMinutes")
    quick_charge_media_h: float = camel("quickChargeMediaH")
    # Shares of one full earbud charge.
    media_share: float = camel("mediaShare", ge=0)
    call_share: float = camel("callShare", ge=0)
    charge_used: float = camel("chargeUsed", ge=0)
    charge_left: float = camel("chargeLeft", ge=0, le=1)
    overflow: float = Field(ge=0)
    fits: bool
    blocks: list[BatteryBlockResult]
    stop: BatteryStop | None = None
    quick_charges_needed: int = camel("quickChargesNeeded", ge=0)
    presets: list[BatteryPreset]
    title: str
    intro: str
    assumption: str
    anc_note: str = camel("ancNote")
    case_note: str = camel("caseNote")
    fits_text: str = camel("fitsText")
    does_not_fit_text: str = camel("doesNotFitText")


# Why the audio cuts out (``app/radio.py``). Separate from the trace: no field
# above carries a distance or a signal level.

MotionId = Literal["walking", "turning", "sitting"]


class RadioFigure(CamelModel):
    """One input to the link budget, with its source beside it."""

    id: str
    label: str
    value: float
    unit: str
    source: str
    basis: str
    url: str | None = None


class RadioMotion(CamelModel):
    id: MotionId
    label: str
    speed: float  # m/s
    doppler_hz: float = camel("dopplerHz", gt=0)
    coherence_ms: float = camel("coherenceMs", gt=0)
    source: str


class RadioBuffer(CamelModel):
    ms: int
    label: str
    basis: str
    source: str
    url: str | None = None


class RadioCase(CamelModel):
    """One motion, buffer and number of channels, over every margin."""

    motion: MotionId
    buffer_ms: int = camel("bufferMs")
    looks: int
    #: Dropouts per minute at each of ``marginsDb``.
    per_min: list[float] = camel("perMin")
    #: How many of those columns were counted; the rest are carried on.
    counted: int
    needed_db: float = camel("neededDb", ge=0)
    #: True when dropouts are rare at every margin down to 0 dB.
    at_floor: bool = camel("atFloor")
    range_m: float = camel("rangeM", gt=0)


class RadioNow(CamelModel):
    """The link at the asked-for distance."""

    motion: MotionId
    buffer_ms: float = camel("bufferMs")
    distance_m: float = camel("distanceM")
    body_db: float = camel("bodyDb")
    looks: int
    margin_db: float = camel("marginDb")
    share_faded: float = camel("shareFaded", ge=0, le=1)
    fades_per_min: float = camel("fadesPerMin", ge=0)
    mean_fade_ms: float = camel("meanFadeMs", ge=0)
    #: None below 0 dB, where the mean signal itself is too weak.
    dropouts_per_min: float | None = camel("dropoutsPerMin", default=None)
    counted: bool
    #: The same rate if fade lengths were exponential, for comparison only.
    approx_per_min: float = camel("approxPerMin", ge=0)
    needed_db: float = camel("neededDb", ge=0)
    range_m: float = camel("rangeM", gt=0)


class RadioResponse(CamelModel):
    title: str
    intro: str
    how: list[str]
    now: RadioNow
    #: Margin at 1 m with no body loss; margin falls by 10n per tenfold distance.
    margin_at_one_metre_db: float = camel("marginAtOneMetreDb")
    frequency_hz: float = camel("frequencyHz")
    target_per_min: float = camel("targetPerMin")
    budget: list[RadioFigure]
    motions: list[RadioMotion]
    buffers: list[RadioBuffer]
    looks: list[int]
    margins_db: list[float] = camel("marginsDb")
    cases: list[RadioCase]
    strip_steps_per_cycle: int = camel("stripStepsPerCycle")
    strip_one_look: list[float] = camel("stripOneLook")
    strip_best_of_four: list[float] = camel("stripBestOfFour")
    strip_note: str = camel("stripNote")
    hopping_note: str = camel("hoppingNote")
    multipoint_note: str = camel("multipointNote")
    clear_view_note: str = camel("clearViewNote")
    estimate_note: str = camel("estimateNote")
