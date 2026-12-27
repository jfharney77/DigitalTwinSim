"""How much echo the room leaves after the canceller's filter ends (DCI-255).

The speakers and the microphones share one bezel, so the microphones hear the
far end of the call until the room has gone quiet. A linear echo canceller
models that path as a filter of fixed length, its tail. Sabine's equation says
how long the room rings, ``T60 = 0.161 * V / A``, and the decay is a straight
line in decibels, so the level at the end of the tail follows.

Pure: closed-form arithmetic on three preset rooms, no I/O and no state.

Nothing here describes Dell's firmware. Dell does not publish the canceller's
tail, so the tail lengths, the 30 dB target and the 16 kHz rate are
illustrative inputs, and the rooms and their absorption are estimates. The
decay at the tail is the most an ideal filter could have dealt with, not a
measured cancellation.
"""

from __future__ import annotations

from math import log

from twinkit.models import CamelModel, camel

from .leveling import L

#: Where the formula and its known limit were read (``sources.json``).
SOURCE_URLS = (
    "https://www.montana.edu/rmaher/eele217_fl19/lectures/lecture_12a.html",
    "https://hyperphysics.gsu.edu/hbase/Acoustic/revmod.html",
)

#: Sabine's constant in metric units, s/m.
SABINE = 0.161
#: How far down the echo should be before it stops mattering. Illustrative.
TARGET_DB = 30.0
#: A wideband speech rate, used only to turn a tail into filter taps.
SAMPLE_RATE_HZ = 16_000
#: Illustrative filter lengths, not Dell's.
TAIL_OPTIONS_MS = (128, 256)
DEFAULT_TAIL_MS = 256


def sabine_t60(volume_m3: float, area_m2: float, alpha: float) -> float:
    """Seconds for the sound to fall 60 dB; ``alpha`` is the mean absorption."""
    if volume_m3 <= 0 or area_m2 <= 0 or not 0 < alpha <= 1:
        raise ValueError("volume and area must be positive and alpha in (0, 1]")
    return SABINE * volume_m3 / (area_m2 * alpha)


def eyring_t60(volume_m3: float, area_m2: float, alpha: float) -> float:
    """Eyring's version, the check on Sabine: always the shorter of the two."""
    if volume_m3 <= 0 or area_m2 <= 0 or not 0 < alpha < 1:
        raise ValueError("volume and area must be positive and alpha in (0, 1)")
    return SABINE * volume_m3 / (-area_m2 * log(1 - alpha))


def decay_db(t_s: float, t60_s: float) -> float:
    """How far the echo has fallen ``t_s`` seconds after the sound stops."""
    return 60.0 * t_s / t60_s


def tail_for(db: float, t60_s: float) -> float:
    """Seconds of filter needed to reach the point where the echo is ``db`` down."""
    return db * t60_s / 60.0


def taps(tail_s: float, rate_hz: float) -> int:
    """Filter coefficients in a tail of ``tail_s`` at ``rate_hz``."""
    return round(tail_s * rate_hz)


class TailResult(CamelModel):
    tail_ms: int
    taps: int
    #: The echo's level at the end of the tail, dB below where it started.
    decay_db: float
    #: What is missing from the target there: the suppressor's share.
    residual_echo_db: float = camel("residualEchoDb")


class RoomResult(CamelModel):
    id: str
    label: str
    length_m: float
    width_m: float
    height_m: float
    volume: float = camel("volumeM3")
    surface: float = camel("surfaceM2")
    alpha: float
    absorption: float = camel("absorptionM2")
    sabine_seconds: float
    eyring_seconds: float
    tail_for_target_ms: float
    taps_for_target: int
    tails: list[TailResult]


class RoomResponse(CamelModel):
    target_db: float
    sample_rate_hz: int
    default_tail_ms: int
    rooms: list[RoomResult]
    intro: str
    caveat: str


#: id, label, length, width, height, mean absorption (all estimates).
ROOMS = (
    ("bare", "Bare office", 4.0, 3.0, 2.7, 0.10),
    ("furnished", "Furnished office", 4.0, 3.0, 2.7, 0.25),
    ("meeting", "Small meeting room", 6.0, 4.0, 2.7, 0.20),
)

INTRO = L(
    novice=(
        "Your caller's voice comes out of the monitor's speakers, bounces "
        "around the room and comes back into its microphones. Software has to "
        "take it out again, or the caller hears an echo. The main tool is a "
        "filter that remembers a fixed stretch of echo. A room with bare walls "
        "rings for longer than the filter remembers. A second, rougher tool "
        "then turns down whatever is left, and it can clip your voice when you "
        "both talk at once."
    ),
    standard=(
        "The speakers and microphones share one bezel, so the call's own sound "
        "returns for as long as the room rings. A linear canceller covers a "
        "fixed length of that echo, its tail. What arrives later is left to "
        "suppression, which can also clip the near talker when both speak."
    ),
    expert=(
        "Linear AEC covers a fixed tail. Late reverberation past it falls to "
        "nonlinear suppression, at a cost in double-talk."
    ),
)

CAVEAT = L(
    novice=(
        "Dell does not say how long this monitor's filter is. The filter "
        "lengths, the 30 dB goal and the rooms here are examples we chose to "
        "show why the room matters. The result is the best a perfect filter "
        "could do."
    ),
    standard=(
        "Dell does not publish the canceller's tail; the room changes how much "
        "the tail has to cover. Tails and the 30 dB target are illustrative, "
        "rooms and absorption are estimates, and the filter is ideal."
    ),
    expert=(
        "Tail unpublished by Dell. Tails and target illustrative, absorption "
        "estimated, ideal filter, diffuse field."
    ),
)


def _room(
    id_: str, label: str, length: float, width: float, height: float, alpha: float
) -> RoomResult:
    volume = length * width * height
    surface = 2 * (length * width + length * height + width * height)
    t60 = sabine_t60(volume, surface, alpha)
    target_tail = tail_for(TARGET_DB, t60)
    tails = []
    for ms in TAIL_OPTIONS_MS:
        down = decay_db(ms / 1000, t60)
        tails.append(
            TailResult(
                tail_ms=ms,
                taps=taps(ms / 1000, SAMPLE_RATE_HZ),
                decay_db=round(down, 2),
                residual_echo_db=round(max(0.0, TARGET_DB - down), 2),
            )
        )
    return RoomResult(
        id=id_,
        label=label,
        length_m=length,
        width_m=width,
        height_m=height,
        volume=round(volume, 2),
        surface=round(surface, 2),
        alpha=alpha,
        absorption=round(surface * alpha, 2),
        sabine_seconds=round(t60, 4),
        eyring_seconds=round(eyring_t60(volume, surface, alpha), 4),
        tail_for_target_ms=round(target_tail * 1000, 1),
        taps_for_target=taps(target_tail, SAMPLE_RATE_HZ),
        tails=tails,
    )


def room_response() -> RoomResponse:
    """Every preset room against every tail, so the page needs no parameters."""
    return RoomResponse(
        target_db=TARGET_DB,
        sample_rate_hz=SAMPLE_RATE_HZ,
        default_tail_ms=DEFAULT_TAIL_MS,
        rooms=[_room(*r) for r in ROOMS],
        intro=INTRO,
        caveat=CAVEAT,
    )
