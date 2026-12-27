"""Data models for the Dell Pro 5 Wireless Speakerphone (SL525) twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, criticalDistanceM, ...), so the
React frontend can consume responses directly.

Alias gotcha (see CLAUDE.md): the hero counter and every field whose
camelCase could be guessed two ways carries an explicit ``camel(...)`` alias,
so a change to the alias generator cannot silently rename it. Checked by hand
against ``frontend/src/types.ts``.

The subject is one meeting on a battery speakerphone. Every figure carries a
``basis``: ``dell`` (read from Dell's page), ``derived`` (Dell's figures
divided or converted, nothing assumed) or ``assumed`` (the twin's estimate).
The hero counter ``seatsInsideCriticalDistance`` is computed from the seats
and the room on every step, beside ``seatsInsidePickupRange``.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "charger",  # the USB-C cable: charge in, and the wired link
    "battery",  # the pack
    "soc",      # the radio and controller
    "driver",   # the 60 mm speaker
    "mode",     # echo cancellation and noise processing
    "model",    # the four microphones
    "usb",      # the USB-C wireless audio receiver
    "host",     # the laptop and the phone
    "room",     # the talkers and the walls
    "remote",   # the far end of the call
]

# The meeting, in order. Phases never regress.
MeetingPhase = Literal[
    "charged",      # out of the box and full
    "paired",       # a laptop through the receiver, a phone over Bluetooth
    "seated",       # four people at 0.6 to 2.5 m
    "far-end",      # the far end talks and the room answers
    "double-talk",  # both ends talk; suppression engages
    "moved",        # the puck goes to the middle of the table
    "day-end",      # six hours of calls later
]

#: Whose number it is.
Basis = Literal["dell", "derived", "assumed"]


class Photo(CamelModel):
    """An image; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class PuckRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    # Which part of the picture the region belongs to: "puck", "desk",
    # "room" or "far". The renderer outlines the puck and the room from this.
    zone: str = "puck"
    photo: Photo | None = None


class MapLink(CamelModel):
    """One drawn connection between two regions, by region id."""

    a: str
    b: str
    kind: Literal["charge", "supply", "radio", "sound", "echo", "signal", "call"]


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class PuckAnatomy(CamelModel):
    """The map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[PuckRegion]
    links: list[MapLink] = Field(default_factory=list)
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class SeatReading(CamelModel):
    """One talker, measured from where the puck is at this step."""

    id: str
    label: str
    x: float
    y: float
    distance_m: float = camel("distanceM", ge=0)
    # Direct-to-reverberant ratio at the microphones (estimate), dB.
    drr_db: float = camel("drrDb")
    # Peutz's articulation loss of consonants (estimate), percent.
    alcons_pct: float = camel("alconsPct", ge=0)
    in_pickup_range: bool = camel("inPickupRange")
    inside_critical_distance: bool = camel("insideCriticalDistance")


class MeetingState(CamelModel):
    """One moment of the meeting; pure data the renderer consumes."""

    step: int
    phase: MeetingPhase
    label: str
    description: str
    # Region ids on the map lit at this step.
    active_regions: list[str]
    # The regions sound or charge is moving between at this step. A subset
    # of active_regions; the renderer draws these links heavy.
    flow_regions: list[str] = camel("flowRegions", default_factory=list)

    # The room the meeting is in, and where the puck is on its floor (m).
    room_id: str = camel("roomId")
    puck_x: float = camel("puckX")
    puck_y: float = camel("puckY")
    seats: list[SeatReading] = Field(default_factory=list)

    # Dell's pickup range and the room's critical distance (estimate).
    pickup_range_m: float = camel("pickupRangeM", gt=0)
    critical_distance_m: float = camel("criticalDistanceM", gt=0)

    # The two counts whose gap is the lesson. Both are computed from the
    # seats on every step; neither is typed.
    seats_total: int = camel("seatsTotal", ge=0)
    seats_inside_pickup_range: int = camel("seatsInsidePickupRange", ge=0)
    seats_inside_critical_distance: int = camel("seatsInsideCriticalDistance", ge=0)
    worst_seat_m: float = camel("worstSeatM", ge=0)
    worst_drr_db: float = camel("worstDrrDb")

    # Dell: up to 8 paired, 2 connected at once.
    paired_devices: int = camel("pairedDevices", ge=0, le=8)
    connected_devices: int = camel("connectedDevices", ge=0, le=2)

    # The echo path (estimates): the far end's voice left over after a
    # canceller with a 128 ms filter, and with a 256 ms one.
    far_end_talking: bool = camel("farEndTalking", default=False)
    aec_tail_ms: float = camel("aecTailMs", gt=0)
    residual_echo_db: float = camel("residualEchoDb", le=0)
    residual_echo_long_db: float = camel("residualEchoLongDb", le=0)
    # Near-end speech held down by echo suppression so far (estimate).
    double_talk_clipped_ms: float = camel("doubleTalkClippedMs", ge=0)

    # The battery ledger, closed on every step:
    #   rated_wh == battery_wh + used_wh
    # The watt-hours assume 3,200 mAh at 3.7 V; the percentage does not.
    call_hours: float = camel("callHours", ge=0)
    rated_wh: float = camel("ratedWh", gt=0)
    battery_wh: float = camel("batteryWh", ge=0)
    used_wh: float = camel("usedWh", ge=0)
    battery_pct: float = camel("batteryPct", ge=0, le=100)
    charging: bool = False

    # Minutes since the first step. Spacing for the clock, not a claim.
    elapsed_min: float = camel("elapsedMin", ge=0)
    # UI dwell ticks; the beat that carries the idea gets the most.
    cycle_cost: int = 1


class Figure(CamelModel):
    """One number the page shows, with whose it is."""

    id: str
    label: str
    value: str
    basis: Basis
    note: str = ""


class RoomSeat(CamelModel):
    id: str
    label: str
    x: float
    y: float
    distance_m: float = camel("distanceM")
    drr_db: float = camel("drrDb")
    alcons_pct: float = camel("alconsPct")
    in_pickup_range: bool = camel("inPickupRange")
    inside_critical_distance: bool = camel("insideCriticalDistance")


class RoomRow(CamelModel):
    """One of the three rooms, with everything the room view draws."""

    id: str
    name: str
    length_m: float = camel("lengthM")
    width_m: float = camel("widthM")
    height_m: float = camel("heightM")
    t60_s: float = camel("t60S")
    volume_m3: float = camel("volumeM3")
    surface_m2: float = camel("surfaceM2")
    absorption_m2: float = camel("absorptionM2")
    mean_alpha: float = camel("meanAlpha")
    room_constant_m2: float = camel("roomConstantM2")
    # Where direct and reverberant sound are equal: sqrt(R / 16 pi).
    critical_distance_m: float = camel("criticalDistanceM")
    # The handbook shortcut 0.057 sqrt(V / T60), for comparison.
    critical_distance_sabine_m: float = camel("criticalDistanceSabineM")
    drr_at_pickup_range_db: float = camel("drrAtPickupRangeDb")
    alcons_at_pickup_range_pct: float = camel("alconsAtPickupRangePct")
    residual_echo_db: float = camel("residualEchoDb")
    residual_echo_long_db: float = camel("residualEchoLongDb")
    suppression_hold_ms: float = camel("suppressionHoldMs")
    suppression_hold_long_ms: float = camel("suppressionHoldLongMs")
    # The drawing: table (x, y, w, h), the puck, and the four talkers.
    table: list[float]
    puck_x: float = camel("puckX")
    puck_y: float = camel("puckY")
    seats: list[RoomSeat]
    seats_inside_pickup_range: int = camel("seatsInsidePickupRange")
    seats_inside_critical_distance: int = camel("seatsInsideCriticalDistance")


class Estimate(CamelModel):
    id: str
    label: str
    value: str
    note: str


class RoomsResponse(CamelModel):
    rooms: list[RoomRow]
    default_room: str = camel("defaultRoom")
    pickup_range_m: float = camel("pickupRangeM")
    pickup_range_in: float = camel("pickupRangeIn")
    aec_tail_ms: float = camel("aecTailMs")
    aec_tail_long_ms: float = camel("aecTailLongMs")
    suppression_target_db: float = camel("suppressionTargetDb")
    estimates: list[Estimate]
    title: str
    intro: str
    note: str


class MeetingResponse(CamelModel):
    trace: list[MeetingState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; carries no numbers.
    viz: Viz | None = None
    # Every figure of the trace, with whose it is.
    figures: list[Figure]
    figures_note: str = camel("figuresNote", default="")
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
