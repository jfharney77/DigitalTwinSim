"""Room acoustics for the SL525 twin: pure arithmetic, no IO.

The twin's one idea is that the room sets the reach of a speakerphone, not
the device. This module holds the textbook, diffuse-field formulas that say
so, the three rooms they are run on, and the echo-canceller estimate.

Whose numbers. One figure here is Dell's: the pickup range, which Dell's
page gives twice, as ``Microphone Pickup Range 98.40"`` in the tech specs
and as "up to 2.5 meters" in the feature copy (``DELL_PAGE``, read
2026-12-19). Everything else in ``ESTIMATES`` is the twin's: the room
sizes, the reverberation times, the speech power, the two canceller filter
lengths, the suppression target and the count of interruptions. Dell lists
echo cancellation and full-duplex audio as features and publishes no filter
length, so both tails are assumptions.

The formulas (Sabine, the room constant, Peutz) assume a diffuse sound
field. A small furnished room is not one, so read the results as a mental
model, to about a decibel or two, not as a measurement.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import hypot, log10, pi, sqrt

DELL_PAGE = "https://www.dell.com/en-us/shop/clientaudiovideo/apd/dell-pro-5-wireless-speakerphone-sl525/mt5d2/-"
READ_ON = "2026-12-19"

#: Dell: "Microphone Pickup Range 98.40"" and "up to 2.5 meters between you
#: and the device". 98.40 in is 2.4994 m; the twin uses Dell's own 2.5 m.
PICKUP_RANGE_IN = 98.40
PICKUP_RANGE_M = 2.5

# --- the twin's estimates (every one is labelled where it is shown) --------

#: Sound power of one person talking in a normal voice: about 60 dB SPL at
#: 1 m in the open. An estimate; it cancels out of every ratio below.
SPEECH_LW_DB = 71.0
#: A talker is treated as radiating equally in all directions.
DIRECTIVITY_Q = 1.0
#: Two assumed lengths for the echo canceller's filter. Dell publishes none.
AEC_TAIL_S = 0.128
AEC_TAIL_LONG_S = 0.256
#: How far below the far end's own voice its echo must fall before the
#: device can leave the near talker alone. An estimate.
SUPPRESSION_TARGET_DB = 30.0
#: Times the two ends talk over each other in the double-talk step.
INTERRUPTIONS = 6
#: Sabine's constant, s/m.
SABINE = 0.161


@dataclass(frozen=True)
class Room:
    """A box-shaped room and its reverberation time (T60, seconds)."""

    id: str
    name: str
    l: float
    w: float
    h: float
    t60: float

    @property
    def volume(self) -> float:
        return self.l * self.w * self.h

    @property
    def surface(self) -> float:
        return 2 * (self.l * self.w + self.l * self.h + self.w * self.h)

    @property
    def absorption(self) -> float:
        """Sabine: A = 0.161 V / T60, in square metres of open window."""
        return SABINE * self.volume / self.t60

    @property
    def mean_alpha(self) -> float:
        return self.absorption / self.surface

    @property
    def room_constant(self) -> float:
        """R = A / (1 - alpha), square metres."""
        return self.absorption / (1 - self.mean_alpha)


HUDDLE = Room("huddle", "Huddle room, 3 x 3.5 x 2.7 m", 3.0, 3.5, 2.7, 0.5)
UNTREATED = Room("meeting-untreated", "Meeting room, 6 x 4 x 2.7 m, untreated", 6.0, 4.0, 2.7, 0.7)
TREATED = Room("meeting-treated", "Meeting room, 6 x 4 x 2.7 m, treated ceiling", 6.0, 4.0, 2.7, 0.4)
ROOMS: tuple[Room, ...] = (HUDDLE, UNTREATED, TREATED)
BY_ID = {r.id: r for r in ROOMS}
#: The room the meeting trace is held in.
DEFAULT_ROOM = UNTREATED.id


def critical_distance(room: Room, q: float = DIRECTIVITY_Q) -> float:
    """The distance at which the talker's direct sound and the room's
    reverberant sound are equally loud: sqrt(Q R / 16 pi). ``drr`` is zero
    here by construction."""
    return sqrt(q * room.room_constant / (16 * pi))


def critical_distance_sabine(room: Room, q: float = DIRECTIVITY_Q) -> float:
    """The handbook shortcut 0.057 sqrt(Q V / T60). It replaces the room
    constant R with the absorption A, so it reads 7 to 13 % short of
    ``critical_distance`` in these rooms. Peutz's rule is stated on it."""
    return 0.057 * sqrt(q * room.volume / room.t60)


def direct_level(lw: float, r: float, q: float = DIRECTIVITY_Q) -> float:
    """Direct sound level at ``r`` metres: Lw + 10 log10(Q / 4 pi r^2)."""
    return lw + 10 * log10(q / (4 * pi * r * r))


def reverb_level(lw: float, room: Room) -> float:
    """Reverberant level, the same everywhere in a diffuse room:
    Lw + 10 log10(4 / R)."""
    return lw + 10 * log10(4 / room.room_constant)


def drr(room: Room, r: float, q: float = DIRECTIVITY_Q) -> float:
    """Direct-to-reverberant ratio at ``r`` metres, dB. Negative means the
    microphone hears more room than talker."""
    return direct_level(SPEECH_LW_DB, r, q) - reverb_level(SPEECH_LW_DB, room)


def alcons(room: Room, r: float, q: float = DIRECTIVITY_Q) -> float:
    """Peutz's articulation loss of consonants, percent:
    200 r^2 T60^2 / (Q V) out to 3.16 critical distances (the shortcut's),
    and 9 T60 beyond."""
    if r <= 3.16 * critical_distance_sabine(room, q):
        return 200 * r * r * room.t60 * room.t60 / (q * room.volume)
    return 9 * room.t60


def aec_residual_db(room: Room, tail_s: float) -> float:
    """The room's echo energy that arrives after the canceller's filter has
    ended, relative to the whole echo, for an exponential decay of 60 dB per
    T60: -60 tail / T60."""
    return -60 * tail_s / room.t60


def suppression_hold_ms(room: Room, tail_s: float, target_db: float = SUPPRESSION_TARGET_DB) -> float:
    """After the far end stops, the echo outside the filter is still above
    the target until the room has decayed by ``target_db``; the device
    holds the near talker down for that long. Zero when the filter already
    covers it."""
    return max(0.0, (target_db / 60 * room.t60 - tail_s) * 1000)


def double_talk_clipped_ms(room: Room, tail_s: float, interruptions: int = INTERRUPTIONS) -> float:
    return interruptions * suppression_hold_ms(room, tail_s)


def decay_db(room: Room, t_s: float) -> float:
    """Level of the room's echo ``t_s`` seconds after the sound stops."""
    return -60 * t_s / room.t60


# --- seats ------------------------------------------------------------------


@dataclass(frozen=True)
class Seat:
    id: str
    label: str
    x: float
    y: float


@dataclass(frozen=True)
class Layout:
    """Where the table, the puck and four talkers are in one room, in metres
    from the room's corner. All of it is the twin's drawing."""

    table: tuple[float, float, float, float]  # x, y, w, h
    puck_start: tuple[float, float]
    puck_middle: tuple[float, float]
    seats: tuple[Seat, ...]


# In the 6 x 4 m room the puck starts near one end of the table, beside the
# laptop, with talkers 0.6, 1.0, 1.5 and 2.5 m away; moved to the middle of
# the table the farthest is 1.5 m away.
_MEETING = Layout(
    table=(1.4, 1.5, 3.2, 1.0),
    puck_start=(1.8, 2.2),
    puck_middle=(3.0, 2.0),
    seats=(
        Seat("a", "A", 1.8, 2.8),
        Seat("b", "B", 2.4, 1.4),
        Seat("c", "C", 3.0, 1.3),
        Seat("d", "D", 4.2, 2.9),
    ),
)
# The huddle room has the same four distances; the fourth talker stands by
# the back wall.
_HUDDLE = Layout(
    table=(1.0, 0.6, 1.0, 2.0),
    puck_start=(1.5, 1.0),
    puck_middle=(1.5, 1.6),
    seats=(
        Seat("a", "A", 1.5, 0.4),
        Seat("b", "B", 2.1, 1.8),
        Seat("c", "C", 0.6, 2.2),
        Seat("d", "D", 2.2, 3.4),
    ),
)
LAYOUTS: dict[str, Layout] = {HUDDLE.id: _HUDDLE, UNTREATED.id: _MEETING, TREATED.id: _MEETING}


def distance(puck: tuple[float, float], seat: Seat) -> float:
    return hypot(seat.x - puck[0], seat.y - puck[1])


def in_pickup_range(r: float) -> bool:
    return r <= PICKUP_RANGE_M + 1e-9


def inside_critical_distance(room: Room, r: float) -> bool:
    return r < critical_distance(room)


def seats_inside_critical_distance(room: Room, puck: tuple[float, float], seats: tuple[Seat, ...]) -> int:
    return sum(1 for s in seats if inside_critical_distance(room, distance(puck, s)))


def seats_inside_pickup_range(puck: tuple[float, float], seats: tuple[Seat, ...]) -> int:
    return sum(1 for s in seats if in_pickup_range(distance(puck, s)))


#: Every constant above that is not Dell's, in one table (the spec's
#: acceptance criterion; served by ``GET /api/rooms`` and shown on the page).
ESTIMATES: tuple[tuple[str, str, str, str], ...] = (
    ("huddle-room", "Huddle room", "3 x 3.5 x 2.7 m, T60 0.5 s", "a small room with a carpet and a glass wall"),
    ("meeting-untreated", "Meeting room, untreated", "6 x 4 x 2.7 m, T60 0.7 s", "hard ceiling, plasterboard, a glass wall"),
    ("meeting-treated", "Meeting room, treated ceiling", "6 x 4 x 2.7 m, T60 0.4 s", "the same room with an absorbent ceiling"),
    ("speech-power", "Speech sound power", "71 dB", "a normal voice, about 60 dB at 1 m; cancels out of every ratio"),
    ("directivity", "Talker directivity", "Q = 1", "the talker radiates equally in all directions"),
    ("aec-tail", "Echo canceller filter length", "128 ms, and 256 ms as a second case", "Dell publishes none"),
    ("echo-decay", "Shape of the room's echo", "exponential, 60 dB per T60", "the diffuse-field assumption"),
    ("suppression-target", "Echo level at which suppression lets go", "30 dB down", "the twin's threshold"),
    ("interruptions", "Times the two ends talk over each other", "6", "in the double-talk step"),
    ("seats", "Where the talkers sit", "0.6, 1.0, 1.5 and 2.5 m from the puck", "the twin's drawing of a table"),
)
