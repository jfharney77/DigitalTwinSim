"""How many remote seats one link carries (DCI-225). Pure.

The session trace follows one seat. Its per-step pixel rates, weighted by an
ESTIMATED share of a working day, are one seat's rate distribution. ``n``
seats that act independently have the n-fold convolution of it, on a 1 Mbit/s
grid, and ``overflow`` is the exact probability at a random instant that
their combined rate is above the usable link.

The rates are read from ``engine.simulate()`` by phase, never retyped. The
time shares are this module's own and are estimates.
"""

from __future__ import annotations

import math
from functools import lru_cache

from .engine import simulate
from .leveling import L
from .models import SeatChoice, SeatLink, SeatMixRow, SeatSensitivity, SeatsResponse

#: Phase of the trace -> (what the seat is doing, estimated share of a day, %).
#: ``racked`` stands for the hours the seat is off. ``connect`` is the first
#: full frame, which is what a full repaint of the screen costs.
SHARES: dict[str, tuple[str, int]] = {
    "interact": ("interacting", 40),
    "render": ("watching a long render", 35),
    "load": ("loading a project", 10),
    "finish": ("writing output", 8),
    "connect": ("repainting the whole screen", 2),
    "racked": ("off", 5),
}

USABLE = 0.90
LINKS: tuple[tuple[int, str], ...] = (
    (500, "500 Mbit/s WAN"),
    (1000, "1 GbE"),
    (10000, "10 GbE"),
)
RISKS: tuple[float, ...] = (0.01, 0.001, 0.0001)
#: The range of the "interacting" share the sweep covers; render takes the rest.
SWEEP = (25, 55)
BINS = 30


def seat_mix(interact_share: int | None = None) -> tuple[tuple[int, int], ...]:
    """``((rate in Mbit/s, share in %), ...)`` for one seat. ``interact_share``
    moves time between interacting and rendering, keeping the total at 100."""
    rates = {s.phase: s.pixels_down_mbps for s in simulate()}
    shares = {phase: share for phase, (_, share) in SHARES.items()}
    if interact_share is not None:
        shares["render"] += shares["interact"] - interact_share
        shares["interact"] = interact_share
    out: dict[int, int] = {}
    for phase, share in shares.items():
        rate = int(rates[phase])
        out[rate] = out.get(rate, 0) + share
    return tuple(sorted(out.items()))


def mean_rate(mix: tuple[tuple[int, int], ...]) -> float:
    return sum(r * w for r, w in mix) / 100


def rate_sd(mix: tuple[tuple[int, int], ...]) -> float:
    mean = mean_rate(mix)
    return math.sqrt(sum(w * r * r for r, w in mix) / 100 - mean * mean)


def _add_seat(dist: list[float], mix: tuple[tuple[int, int], ...]) -> list[float]:
    """Convolve one more seat into ``dist``. The last slot holds everything
    above the link: rates are never negative, so it never comes back."""
    top = len(dist) - 1
    peak = mix[-1][0]
    off = mix[0][1] / 100 if mix[0][0] == 0 else 0.0
    padded = [0.0] * peak + dist
    out = [off * d for d in dist]
    for rate, share in mix:
        if rate == 0:
            continue
        w = share / 100
        start = peak - rate
        out[:top] = [o + w * d for o, d in zip(out[:top], padded[start:start + top])]
        # Whatever this shift carries past the link joins the last slot.
        out[top] += w * sum(dist[max(0, top - rate):top]) + w * dist[top]
    return out


def usable_mbps(link_mbps: int) -> int:
    return int(link_mbps * USABLE + 1e-9)


@lru_cache(maxsize=64)
def size_link(cap: int, mix: tuple[tuple[int, int], ...],
              risks: tuple[float, ...]) -> tuple[dict[float, tuple[int, float, tuple[float, ...]]], float]:
    """One pass over n for a link of ``cap`` usable Mbit/s.

    Returns, for each risk, ``(seats, overflow at that count, histogram of the
    combined rate)``; and the overflow probability when the link is sized to
    the average rate instead. The histogram has ``BINS`` equal bins from 0 to
    ``cap`` and one more for "above the link"."""
    average_seats = int(cap / mean_rate(mix))
    dist = [0.0] * (cap + 2)
    dist[0] = 1.0
    # Each pass makes a new list, so keeping a reference keeps that count's.
    kept: dict[float, tuple[int, float, list[float]]] = {eps: (0, 0.0, dist) for eps in risks}
    average_overflow = 0.0
    n = 0
    while True:
        n += 1
        dist = _add_seat(dist, mix)
        over = dist[-1]
        for eps in risks:
            if over <= eps:
                kept[eps] = (n, over, dist)
        if n == average_seats:
            average_overflow = over
        if n >= average_seats and over > max(risks):
            break
    best = {eps: (count, over, _histogram(d)) for eps, (count, over, d) in kept.items()}
    return best, average_overflow


def _histogram(dist: list[float]) -> tuple[float, ...]:
    cap = len(dist) - 2
    bins = [0.0] * BINS
    for rate in range(cap + 1):
        bins[min(BINS - 1, rate * BINS // max(1, cap))] += dist[rate]
    return tuple(bins) + (dist[-1],)


def overflow(n: int, cap: int, mix: tuple[tuple[int, int], ...] | None = None) -> float:
    """The exact probability that ``n`` seats ask for more than ``cap``."""
    mix = mix or seat_mix()
    dist = [0.0] * (cap + 2)
    dist[0] = 1.0
    for _ in range(n):
        dist = _add_seat(dist, mix)
    return dist[-1]


def seats(cap: int, eps: float, mix: tuple[tuple[int, int], ...] | None = None) -> int:
    """The most seats whose overflow probability is at most ``eps``."""
    return size_link(cap, mix or seat_mix(), (eps,))[0][eps][0]


def _choice(link: int, name: str, cap: int, eps: float,
            got: tuple[int, float, tuple[float, ...]], input_up_kbps: float) -> SeatChoice:
    n, over, hist = got
    return SeatChoice(
        link_mbps=link, link_name=name, usable_mbps=cap, risk=eps, seats=n,
        overflow_probability=over,
        histogram=[round(x, 6) for x in hist],
        uplink_mbps=round(n * input_up_kbps / 1000, 2),
    )


def seats_response(cap: int | None = None, eps: float | None = None) -> SeatsResponse:
    """Every cell of the table, plus one extra choice for ``?cap=&eps=``.
    ``cap`` is the link's size in Mbit/s; 90 % of it counts as usable."""
    mix = seat_mix()
    peak = max(rate for rate, _ in mix)
    input_up = max(s.input_up_kbps for s in simulate())
    links, choices = [], []
    for link, name in LINKS:
        usable = usable_mbps(link)
        best, average_overflow = size_link(usable, mix, RISKS)
        links.append(SeatLink(
            link_mbps=link, name=name, usable_mbps=usable,
            peak_sized=usable // peak,
            average_sized=int(usable / mean_rate(mix)),
            average_sized_overflow=round(average_overflow, 4),
        ))
        choices += [_choice(link, name, usable, e, best[e], input_up) for e in RISKS]
    chosen = None
    if cap is not None or eps is not None:
        link = cap if cap is not None else 1000
        risk = eps if eps is not None else 0.001
        usable = usable_mbps(link)
        chosen = _choice(link, f"{link} Mbit/s link", usable, risk,
                         size_link(usable, mix, (risk,))[0][risk], input_up)

    # The sweep on the time shares, at the middle risk.
    sweep = []
    for link, name in LINKS:
        usable = usable_mbps(link)
        counts = [size_link(usable, seat_mix(share), (0.001,))[0][0.001][0] for share in SWEEP]
        sweep.append(SeatSensitivity(link_mbps=link, name=name, risk=0.001,
                                     seats_low=min(counts), seats_high=max(counts)))

    mean, sd = mean_rate(mix), rate_sd(mix)
    most = max(c.seats for c in choices)
    rates = {s.phase: int(s.pixels_down_mbps) for s in simulate()}
    return SeatsResponse(
        title=L(
            standard="How many seats one link carries",
            novice="How many people can share one network connection",
        ),
        intro=L(
            standard=(
                f"One seat's picture stream runs from {min(r for r, _ in mix if r)} to {peak} Mbit/s across "
                f"the session above, {mean:.1f} Mbit/s on average under the estimated working day below. "
                "Sizing every seat for its peak wastes most of a link; sizing for the average runs short "
                "often. The table gives the count for a risk you choose."
            ),
            novice=(
                "Each person working remotely receives a stream of pictures, and the stream is much bigger "
                "at some moments than others. If the connection is sized so everyone can have the biggest "
                "stream at once, most of it sits idle. If it is sized for the typical stream, it is often "
                "too small. In between, you choose how often you are willing to run short."
            ),
            expert=(
                f"Per-seat rate: mean {mean:.1f}, sd {sd:.1f}, peak {peak} Mbit/s. Exact convolution, "
                "independent seats, 90% usable."
            ),
        ),
        mix=[
            SeatMixRow(activity=label, rate_mbps=rates[phase], share_percent=share, phase=phase)
            for phase, (label, share) in SHARES.items()
        ],
        mean_mbps=round(mean, 2),
        sd_mbps=round(sd, 2),
        peak_mbps=peak,
        links=links,
        risks=list(RISKS),
        choices=choices,
        chosen=chosen,
        sweep=sweep,
        sweep_note=L(
            standard=(
                f"Moving the interacting share between {SWEEP[0]}% and {SWEEP[1]}%, with rendering taking "
                "up the difference, gives the ranges below at a 0.1% risk."
            ),
            novice=(
                f"The share of the day spent moving things on screen is a guess. These ranges show the "
                f"answer if it is anywhere from {SWEEP[0]} to {SWEEP[1]} percent."
            ),
        ),
        notes=[
            L(
                standard=(
                    "The time shares are estimates, and the bit rates are the trace's illustrative ones. "
                    "Seats are assumed to act independently. A whole team reconnecting after an outage "
                    "repaints together, and for that moment the peak-sized count is the honest one."
                ),
                novice=(
                    "How long people spend on each activity is a guess, and so are the stream sizes. The "
                    "sums also assume people work independently. When everyone reconnects at once after "
                    "a fault, they all need the biggest stream together, and only the cautious first "
                    "number holds."
                ),
                expert="Shares estimated; independence assumed. Correlated repaint: use peak sizing.",
            ),
            L(
                standard=(
                    f"Short means the picture loses quality, not that a session drops: remote-display "
                    f"protocols lower their bit rate to fit. The {int(next(s.round_trip_ms for s in simulate() if s.round_trip_ms))} ms "
                    "round trip does not change with the seat count until the link saturates."
                ),
                novice=(
                    "Running short makes the picture blurrier or jerkier for a moment; nobody is thrown "
                    "off. The delay between moving the mouse and seeing the result stays the same until "
                    "the connection is full."
                ),
            ),
            L(
                standard=(
                    f"The upstream direction is never the limit: a seat sends at most {input_up:.0f} "
                    f"kbit/s of input, so even {most} seats send {most * input_up / 1000:.1f} Mbit/s."
                ),
                novice=(
                    f"What people send back, mouse and keyboard movements, is tiny: even {most} people "
                    f"together send about {most * input_up / 1000:.0f} Mbit/s."
                ),
            ),
        ],
    )
