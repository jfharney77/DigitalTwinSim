"""What per-packet spraying costs a receiver: the reorder wait (DCI-293).
Pure module: ``math`` only, and nothing here is random.

A fabric that sprays one flow's frames across several equal-cost paths
delivers them out of order whenever one path's queue is longer than
another's. A gap in the packet sequence numbers (PSNs) is then usually a
frame still in flight, so the receiving NIC waits a reorder timeout T before
it treats the gap as a loss. The chain, one function per arrow:

    path load          -> waiting-time tail at its bottleneck queue
    two paths' tails   -> tail of the skew between them
    skew tail, target  -> the timeout that keeps spurious resends below it
    timeout, loss rate -> goodput under go-back-N and under selective repeat
    timeout, window    -> the window (and PSN bitmap) the wait needs

Two queue models are offered. ``"heavy"`` is the catalog spec's: Kingman's
heavy-traffic exponential, P(W > t) = rho exp(-t/m), m = tau / (2 (1 - rho)).
``"exact"`` is the exact exponential asymptote of the M/D/1 queue
(Cramer-Lundberg): P(W > t) ~ C exp(-theta t), where x = theta tau is the
positive root of rho (e^x - 1) = x and C = (1 - rho) / (rho e^x - 1). They
agree at 98 % load and part below about 70 %, where the heavy-traffic form
puts the timeout 10 to 50 % too long. The twins use ``"exact"``.

The independent second implementation is ``tools/spray_check.py`` (Crommelin's
exact series, a numeric convolution and three seeded simulations);
``twinkit/tests/test_spray.py`` compares the two. The derivations and what
stays an estimate are in ``DellPowerSwitchSN6000/spec_spray_reorder.md``.
Nothing here describes a named NIC: the timeout, the window cap and the
recovery policy are inputs.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

MODELS = ("exact", "heavy")

#: IEEE 802.1Qbb: a priority pause carries a 16-bit time in quanta of 512 bit
#: times, so the longest single pause is 65,535 quanta.
PAUSE_QUANTA_MAX = 65535
PAUSE_QUANTUM_BITS = 512


@dataclass(frozen=True)
class PathLoad:
    """One path's bottleneck queue: its load, and the pauses that hold it."""

    rho: float                  # bottleneck load, 0..1 (exclusive of 1)
    pause_rate_hz: float = 0.0  # PFC pauses a second on this path
    pause_s: float = 0.0        # how long each one holds the queue


def max_pause_s(rate_bps: float) -> float:
    """The longest one pause frame can ask for at this line rate."""
    return PAUSE_QUANTA_MAX * PAUSE_QUANTUM_BITS / rate_bps


def _check(rho: float, model: str) -> None:
    if not 0.0 <= rho < 1.0:
        raise ValueError(f"load must be in [0, 1), got {rho}")
    if model not in MODELS:
        raise ValueError(f"model must be one of {MODELS}, got {model!r}")


def mean_wait(rho: float, frame_s: float) -> float:
    """Pollaczek-Khinchine for fixed-size frames: rho tau / (2 (1 - rho))."""
    _check(rho, "exact")
    return rho * frame_s / (2.0 * (1.0 - rho))


def decay_root(rho: float) -> float:
    """x = theta tau, the positive root of rho (e^x - 1) = x. Bisection: the
    left side is below x just above zero (rho < 1) and above it at the top."""
    _check(rho, "exact")
    if rho == 0.0:
        return math.inf
    f = lambda x: rho * math.expm1(x) - x
    # f(0) = 0, f falls to its minimum at x = -ln(rho), then rises for good:
    # the root is the one sign change above that minimum.
    lo = -math.log(rho)
    hi = lo + 1.0
    while f(hi) <= 0.0:
        hi += 1.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if f(mid) <= 0.0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def tail_params(rho: float, frame_s: float, model: str = "exact") -> tuple[float, float]:
    """(c, m) with P(W > t) ~ c exp(-t / m) at this load."""
    _check(rho, model)
    if rho == 0.0:
        return 0.0, frame_s
    if model == "heavy":
        return rho, frame_s / (2.0 * (1.0 - rho))
    x = decay_root(rho)
    return (1.0 - rho) / (rho * math.exp(x) - 1.0), frame_s / x


def _pause_tail(t_s: float, path: PathLoad) -> float:
    """A frame sent at a random time lands in a pause with probability
    rate x duration and then waits a uniform share of it."""
    return path.pause_rate_hz * max(0.0, path.pause_s - t_s)


def wait_tail(t_s: float, path: PathLoad, frame_s: float, model: str = "exact") -> float:
    """P(wait on this path > t)."""
    c, m = tail_params(path.rho, frame_s, model)
    return min(1.0, c * math.exp(-max(t_s, 0.0) / m) + _pause_tail(t_s, path))


def wait_transform(s: float, rho: float, frame_s: float) -> float:
    """E[exp(-s W)] for the M/D/1 wait, exactly (Pollaczek-Khinchine):
    (1 - rho) s tau / (s tau - rho (1 - e^{-s tau}))."""
    _check(rho, "exact")
    x = s * frame_s
    if x == 0.0:
        return 1.0
    return (1.0 - rho) * x / (x + rho * math.expm1(-x))


def skew_params(
    slow: PathLoad, fast: PathLoad, frame_s: float, model: str = "exact"
) -> tuple[float, float]:
    """(c, m) with P(W_slow - W_fast > t) ~ c exp(-t / m), pauses aside.

    The skew exceeds t when the slow wait exceeds t plus the fast wait, so
    the slow tail is averaged over the fast wait's whole distribution. In the
    heavy-traffic model that distribution is an atom at zero and an
    exponential; in the exact model the average is the fast queue's
    Laplace transform at the slow queue's decay rate, which is closed form.
    """
    cs, ms = tail_params(slow.rho, frame_s, model)
    if cs == 0.0:
        return 0.0, ms
    if model == "heavy":
        mf = frame_s / (2.0 * (1.0 - fast.rho))
        return cs * ((1.0 - fast.rho) + fast.rho / (1.0 + mf / ms)), ms
    return cs * wait_transform(1.0 / ms, fast.rho, frame_s), ms


def skew_tail(
    t_s: float, slow: PathLoad, fast: PathLoad, frame_s: float, model: str = "exact"
) -> float:
    """P(the slow path's frame arrives more than t behind the fast path's).
    The slow path's pauses add their whole term; the frame time between two
    sends is ignored (both conservative)."""
    c, m = skew_params(slow, fast, frame_s, model)
    return min(1.0, c * math.exp(-max(t_s, 0.0) / m) + _pause_tail(t_s, slow))


def skew_quantile(
    p: float, slow: PathLoad, fast: PathLoad, frame_s: float, model: str = "exact"
) -> float:
    """The smallest timeout with P(skew > T) <= p."""
    if not 0.0 < p < 1.0:
        raise ValueError("p must be in (0, 1)")
    c, m = skew_params(slow, fast, frame_s, model)
    queue_only = m * math.log(c / p) if c > p else 0.0
    if slow.pause_rate_hz <= 0.0 or slow.pause_s <= 0.0:
        return queue_only
    if skew_tail(0.0, slow, fast, frame_s, model) <= p:
        return 0.0
    lo, hi = 0.0, max(queue_only, slow.pause_s)
    while skew_tail(hi, slow, fast, frame_s, model) > p:
        hi *= 2.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if skew_tail(mid, slow, fast, frame_s, model) > p:
            lo = mid
        else:
            hi = mid
    return hi


def timeout_cost(
    timeout_s: float,
    n_fps: float,
    loss_fps: float,
    slow: PathLoad,
    fast: PathLoad,
    frame_s: float,
    spurious_cost_s: float,
    rtt_s: float = 0.0,
    model: str = "exact",
) -> float:
    """Seconds lost per second at this timeout: half the flow's frames take
    the slow path and each one later than T is resent for nothing, and every
    real loss stays outstanding for T plus a round trip."""
    c, m = skew_params(slow, fast, frame_s, model)
    spurious = 0.5 * n_fps * c * math.exp(-timeout_s / m) * spurious_cost_s
    return spurious + loss_fps * (timeout_s + rtt_s)


def best_timeout(
    n_fps: float,
    loss_fps: float,
    slow: PathLoad,
    fast: PathLoad,
    frame_s: float,
    spurious_cost_s: float,
    model: str = "exact",
) -> float:
    """The timeout that minimises ``timeout_cost`` (queue tail only, no
    pauses): T* = m ln(n c c_s / (2 m L)), or zero where that is negative.
    With no true loss there is nothing to weigh against waiting: infinity."""
    c, m = skew_params(slow, fast, frame_s, model)
    if c == 0.0 or n_fps <= 0.0:
        return 0.0
    if loss_fps <= 0.0:
        return math.inf
    arg = n_fps * c * spurious_cost_s / (2.0 * m * loss_fps)
    return m * math.log(arg) if arg > 1.0 else 0.0


# --- What a loss then costs ---------------------------------------------------

def goodput_gbn(p: float, window: float, timeout_s: float, frame_s: float) -> float:
    """Go-back-N behind a reorder wait: the receiver discards what follows a
    gap and holds its NAK for T, so each loss wastes the window and the wait.
    (1 - p) / (1 + p (W + T/tau)); T = 0 is ``linkphy.goodput_go_back_n``."""
    return (1.0 - p) / (1.0 + p * (max(window, 0.0) + max(timeout_s, 0.0) / frame_s))


def window_needed(window: float, timeout_s: float, rtt_s: float, frame_s: float) -> float:
    """Frames a selective-repeat sender must be allowed to have outstanding
    to keep sending while one lost frame waits T and is resent:
    W + (T + RTT) / tau."""
    return window + (max(timeout_s, 0.0) + rtt_s) / frame_s


def sr_stall_frames(
    window: float, window_max: float, timeout_s: float, rtt_s: float, frame_s: float
) -> float:
    """Frame times the sender stands still for one isolated loss."""
    return max(0.0, window_needed(window, timeout_s, rtt_s, frame_s) - window_max)


def goodput_sr_sparse(
    p: float, window: float, window_max: float, timeout_s: float, rtt_s: float,
    frame_s: float,
) -> float:
    """The catalog spec's form: every loss stalls the sender by the full
    shortfall, (1 - p) / (1 + p E). Right only when losses are further apart
    than a window; kept so its figures can be pinned beside the real ones."""
    e = sr_stall_frames(window, window_max, timeout_s, rtt_s, frame_s)
    return (1.0 - p) / (1.0 + p * e)


def goodput_sr(
    p: float, window: float, window_max: float, timeout_s: float, rtt_s: float,
    frame_s: float,
) -> float:
    """Selective repeat with a window cap, losses allowed to overlap.

    A lost frame holds the cumulative acknowledgement for R = 2W + T/tau
    frame times, so frame j + W_max may not leave before frame j's send time
    plus R. One stall of E = R - W_max satisfies that for every loss in the
    W_max frames behind the one that caused it; the next stall belongs to the
    first loss after those. Stalls are therefore a renewal process with a
    cycle of W_max + 1/p frames:

        goodput = 1 / (1/(1 - p) + p E / (1 + p W_max))

    With E = 0 this is 1 - p. ``tools/spray_check.py`` simulates the sender
    frame by frame and agrees to about a percent.
    """
    e = sr_stall_frames(window, window_max, timeout_s, rtt_s, frame_s)
    if p <= 0.0:
        return 1.0
    return 1.0 / (1.0 / (1.0 - p) + p * e / (1.0 + p * window_max))


def bitmap_bytes(window_frames: float) -> int:
    """One bit per PSN the receiver may see out of order."""
    return math.ceil(math.ceil(window_frames) / 8)


def buffer_bytes(wait_s: float, rate_bps: float) -> float:
    """What the same wait would take if the frames had to be held, not placed."""
    return wait_s * rate_bps / 8.0


def loss_in_message(p: float, frames: int) -> float:
    """P(at least one of a message's frames is lost): 1 - (1 - p)^k."""
    if p <= 0.0 or frames <= 0:
        return 0.0
    return -math.expm1(frames * math.log1p(-min(p, 1.0 - 1e-16)))
