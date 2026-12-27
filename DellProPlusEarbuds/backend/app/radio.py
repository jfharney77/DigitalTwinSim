"""Why the audio cuts out: a link budget, fades, and a buffer (DCI-233).

The mean signal has some margin above the weakest signal the earbuds can use.
Reflections make the signal rise and fall about that mean as the wearer moves,
and a dropout is a fade that lasts longer than the audio held in the buffer.
The module answers how often that happens and how far from the host it stays
rare. It is pure (no FastAPI, IO, clock or randomness) and separate from the
engine: nothing here reaches the trace.

Dell publishes none of the inputs except a 30 m range. Every figure in
``BUDGET``, ``MOTIONS`` and ``BUFFERS`` is an estimate and says so. The fade
counts are simulated (``tools/earbud_fade_tables.py``) and live in
``radio_tables.py``; the derivation is in ``spec_radio.md``.
"""

from __future__ import annotations

import math
from typing import NamedTuple

from .radio_tables import COUNTS, CYCLES, MARGINS_DB, U_GRID

ESTIMATE = "estimate"

FREQUENCY_HZ = 2.44e9
WAVELENGTH_M = 299_792_458 / FREQUENCY_HZ

#: "Rarely" on the page: at most one dropout in ten minutes (the twin's choice).
TARGET_PER_MIN = 0.1

#: A simulated cell with fewer fades than this is not trusted on its own.
MIN_COUNT = 50

#: Independent channels: 1 is no help from hopping, 4 is a wide room's worth.
LOOKS = (1, 4)

#: Two slots, the exchange that keeps the idle second link alive.
SLOT_PAIR_MS = 1.25

JANSSEN_URL = "https://repository.tudelft.nl/file/File_a677d79f-bf4b-442a-8888-5856932f527f?preview=1"
BODY_LOSS_URL = "https://vbn.aau.dk/ws/files/412743629/earbud_vbn.pdf"
LE_AUDIO_BOOK_URL = "https://www.bluetooth.com/wp-content/uploads/2022/01/Introducing-Bluetooth-LE-Audio-book.pdf"


class Figure(NamedTuple):
    """One input, where it comes from, and what it can be compared with."""

    label: str
    value: float
    unit: str
    source: str
    basis: str
    url: str | None = None


class Budget(NamedTuple):
    pt_dbm: Figure
    pth_dbm: Figure
    exponent: Figure
    body_db: Figure


BUDGET = Budget(
    pt_dbm=Figure(
        "Transmit power", 4.0, "dBm", ESTIMATE,
        "A common setting for a small Bluetooth radio. Dell gives no figure.",
    ),
    pth_dbm=Figure(
        "Weakest usable signal", -88.0, "dBm", ESTIMATE,
        "A typical receiver's limit at audio data rates. Dell gives no figure.",
    ),
    exponent=Figure(
        "Path-loss exponent", 2.5, "", ESTIMATE,
        "Between the 1.8 to 2.0 measured in an office at 2.4 GHz with a clear "
        "view and the 3.3 measured with the path blocked.",
        JANSSEN_URL,
    ),
    body_db=Figure(
        "Loss through the head and body", 10.0, "dB", ESTIMATE,
        "Five other makers' earbuds lost 3 to 6 dB in the ear on average, and "
        "12 dB at most. The EB525 was not among them.",
        BODY_LOSS_URL,
    ),
)


class Motion(NamedTuple):
    id: str
    label: str
    speed_m_s: float


class Buffer(NamedTuple):
    ms: int
    label: str
    basis: str
    url: str | None = None


MOTIONS = (
    Motion("walking", "Walking", 1.2),
    Motion("turning", "Turning the head", 0.3),
    Motion("sitting", "Sitting still", 0.05),
)

CALL_MS = 40
MUSIC_MS = 200

BUFFERS = (
    Buffer(20, "20 ms", "A shorter call buffer, for comparison."),
    Buffer(CALL_MS, "40 ms, a call",
           "A call cannot wait long without the two people talking over each other."),
    Buffer(100, "100 ms", "The short end of music's range."),
    Buffer(MUSIC_MS, "200 ms, music",
           "Wireless music typically runs 100 to 200 ms behind, says the Bluetooth "
           "LE Audio guide.", LE_AUDIO_BOOK_URL),
    Buffer(300, "300 ms", "A longer music buffer, for comparison."),
)


def path_loss_1m_db() -> float:
    """Free-space loss over the first metre."""
    return 20 * math.log10(4 * math.pi / WAVELENGTH_M)


def margin_db(budget: Budget, distance_m: float) -> float:
    """Mean signal above the weakest usable signal, in dB."""
    if not distance_m > 0:
        raise ValueError(f"distance must be above 0 m, got {distance_m!r}")
    return (budget.pt_dbm.value - budget.pth_dbm.value - path_loss_1m_db()
            - budget.body_db.value
            - 10 * budget.exponent.value * math.log10(distance_m))


def distance_at_margin_m(budget: Budget, margin: float) -> float:
    """The distance at which the mean margin has fallen to ``margin``."""
    return 10 ** ((margin_db(budget, 1.0) - margin) / (10 * budget.exponent.value))


def doppler_hz(speed_m_s: float) -> float:
    return speed_m_s / WAVELENGTH_M


def coherence_time_s(speed_m_s: float) -> float:
    """How long the signal stays much the same: 0.423 / f (rule of thumb)."""
    return 0.423 / doppler_hz(speed_m_s)


def share_faded(margin: float, looks: int = 1) -> float:
    """Share of the time every channel is below the threshold."""
    return (1 - math.exp(-10 ** (-margin / 10))) ** looks


def lcr_afd(margin: float, fd_hz: float, looks: int = 1) -> tuple[float, float]:
    """Rice's closed forms: fades per second, and their mean length in seconds."""
    rho2 = 10 ** (-margin / 10)
    one = math.sqrt(2 * math.pi * rho2) * fd_hz * math.exp(-rho2)
    lcr = looks * one * share_faded(margin) ** (looks - 1)
    return lcr, share_faded(margin, looks) / lcr


def exponential_tail_per_min(margin: float, fd_hz: float, buffer_s: float,
                             looks: int = 1) -> float:
    """Dropouts per minute if fade lengths were exponential. They are not."""
    lcr, afd = lcr_afd(margin, fd_hz, looks)
    return 60 * lcr * math.exp(-buffer_s / afd)


class Point(NamedTuple):
    per_cycle: float
    counted: bool  # False: carried on from the two counted points before it


def _row(looks: int, i: int) -> list[Point]:
    """Fades longer than ``U_GRID[i]`` per cycle at each margin.

    Deep fades lasting past a fixed time thin out as a straight line on a log
    scale (spec_radio.md), so cells with too few fades to trust are carried on
    along the line through the last two that have enough.
    """
    cycles = CYCLES[looks]
    out: list[Point] = []
    for k, n in enumerate(COUNTS[looks][i]):
        if n >= MIN_COUNT or k == 0:
            # A first cell that saw nothing is worth "fewer than one".
            out.append(Point(max(n, 1) / cycles, n >= MIN_COUNT))
        elif k == 1:
            out.append(Point(max(min(n / cycles, out[0].per_cycle), 1e-3 / cycles), False))
        else:
            a, b = (math.log10(p.per_cycle) for p in out[k - 2:k])
            slope = min(0.0, (b - a) / (MARGINS_DB[k - 1] - MARGINS_DB[k - 2]))
            out.append(Point(10 ** (b + slope * (MARGINS_DB[k] - MARGINS_DB[k - 1])), False))
    return out


_ROWS = {m: [_row(m, i) for i in range(len(U_GRID))] for m in CYCLES}


def curve(u: float, looks: int = 1) -> list[Point]:
    """Dropouts per Doppler cycle at every margin, for a buffer of ``u`` cycles."""
    if not 0 <= u <= U_GRID[-1]:
        raise ValueError(f"the buffer must be 0 to {U_GRID[-1]} cycles, got {u!r}")
    j = next(i for i, g in enumerate(U_GRID) if g >= u)
    rows = _ROWS[looks]
    if U_GRID[j] == u or j == 0:
        return rows[j]
    t = (u - U_GRID[j - 1]) / (U_GRID[j] - U_GRID[j - 1])
    return [
        Point(a.per_cycle ** (1 - t) * b.per_cycle ** t, a.counted and b.counted)
        for a, b in zip(rows[j - 1], rows[j])
    ]


def buffer_cycles(fd_hz: float, buffer_s: float) -> float:
    return round(buffer_s * fd_hz, 4)


def dropouts_per_min(margin: float, fd_hz: float, buffer_s: float,
                     looks: int = 1) -> Point | None:
    """Fades longer than the buffer, per minute, from the simulated counts.

    ``None`` below 0 dB: the mean signal itself is too weak, and counting
    separate dropouts means nothing.
    """
    if margin < 0:
        return None
    points = curve(buffer_cycles(fd_hz, buffer_s), looks)
    per_min = 60 * fd_hz
    if margin >= MARGINS_DB[-1]:
        k = len(MARGINS_DB) - 2
    else:
        k = next(i for i in range(len(MARGINS_DB) - 1) if MARGINS_DB[i + 1] > margin)
    a, b = points[k], points[k + 1]
    t = (margin - MARGINS_DB[k]) / (MARGINS_DB[k + 1] - MARGINS_DB[k])
    rate = 10 ** (math.log10(a.per_cycle) * (1 - t) + math.log10(b.per_cycle) * t)
    return Point(rate * per_min, t <= 1 and a.counted and b.counted)


class Needed(NamedTuple):
    margin_db: float
    floor: bool    # True: rare enough at every margin down to 0 dB
    counted: bool


def needed_margin(fd_hz: float, buffer_s: float, looks: int = 1,
                  target_per_min: float = TARGET_PER_MIN) -> Needed:
    """The smallest margin above which dropouts stay at or under the target.

    Found from the strong-signal end. Near 0 dB the count can fall again as
    separate fades run together, and that is not a better link.
    """
    points = curve(buffer_cycles(fd_hz, buffer_s), looks)
    goal = math.log10(target_per_min / (60 * fd_hz))
    logs = [math.log10(p.per_cycle) for p in points]
    for k in range(len(logs) - 2, -1, -1):
        if logs[k] > goal >= logs[k + 1]:
            t = (logs[k] - goal) / (logs[k] - logs[k + 1])
            m = MARGINS_DB[k] + t * (MARGINS_DB[k + 1] - MARGINS_DB[k])
            return Needed(m, False, points[k].counted and points[k + 1].counted)
    if logs[-1] > goal:  # past the last column, along the last segment
        slope = (logs[-2] - logs[-1]) / (MARGINS_DB[-1] - MARGINS_DB[-2])
        return Needed(MARGINS_DB[-1] + (logs[-1] - goal) / slope, False, False)
    return Needed(0.0, True, points[0].counted)


def range_m(budget: Budget, fd_hz: float, buffer_s: float, looks: int = 1,
            target_per_min: float = TARGET_PER_MIN) -> float:
    """How far dropouts stay at or under the target."""
    need = needed_margin(fd_hz, buffer_s, looks, target_per_min)
    return distance_at_margin_m(budget, need.margin_db)


def with_values(budget: Budget, **values: float) -> Budget:
    """The same budget with some figures moved; their labels stay."""
    return budget._replace(**{
        name: getattr(budget, name)._replace(value=v) for name, v in values.items()
    })


#: A clear view of the receiver: free space and nothing in the way.
CLEAR_VIEW = with_values(BUDGET, exponent=2.0, body_db=0.0)
