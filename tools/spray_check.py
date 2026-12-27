#!/usr/bin/env python3
"""DCI-293, second implementation: the reorder-wait tables, from scratch.

Imports nothing from ``twinkit`` or from any backend. Where the shared module
``twinkit/spray.py`` uses closed-form exponential tails, this file computes
the same quantities another way:

* the M/D/1 waiting-time distribution from Crommelin's exact series, in
  ``decimal`` arithmetic (the series alternates and cannot be summed in
  floats), continued past 40 frame times by a tail fitted to the series'
  own last points;
* the skew between two paths by numeric convolution of two such
  distributions on a grid;
* three seeded simulations: two FIFO queues of fixed frames with Poisson
  arrivals (Lindley's recursion) probed by a sprayed flow, a go-back-N
  sender, and a selective-repeat sender with a window cap, both slot by slot.

    python3 tools/spray_check.py            # every table (about a minute)
    python3 tools/spray_check.py --quick    # the exact tables only

Every load is the SN6000 twin's own illustrative figure. No number here
describes a named NIC.
"""

from __future__ import annotations

import math
import random
import sys
from decimal import Decimal, getcontext

getcontext().prec = 120

# The twin's port and frame (DellPowerSwitchSN6000/backend/app/scenarios.py).
RATE_BPS = 800e9
FRAME_BYTES = 4158
TAU_S = FRAME_BYTES * 8 / RATE_BPS          # 41.58 ns
WINDOW = 122                                # frames in flight
RTT_S = WINDOW * TAU_S
LOSS = 5.6e-3                               # the spec's rounded frame loss

LOAD_PAIRS = {
    "congestion": (0.98, 0.44),
    "reroute": (0.71, 0.71),
    "steady": (0.68, 0.64),
    "gray blind": (0.41, 0.41),
}

GRID = 10          # points per frame time
SERIES_FRAMES = 40  # Crommelin's series is used up to here


# --- The exact M/D/1 waiting-time distribution --------------------------------

def crommelin_sf(rho: float, t_frames: float) -> float:
    """P(W > t), t in frame times, as one minus Crommelin's series
    (1 - rho) sum_{k=0}^{floor(t)} [-rho (t - k)]^k / k! exp(rho (t - k)).
    The subtraction is done in decimal: the tail is far below float epsilon."""
    if t_frames < 0:
        return 1.0
    r = Decimal(repr(rho))
    t = Decimal(repr(t_frames))
    total = Decimal(0)
    fact = Decimal(1)
    for k in range(int(math.floor(t_frames)) + 1):
        if k:
            fact *= k
        u = r * (t - k)
        total += ((-u) ** k / fact if k else Decimal(1)) * u.exp()
    return float(1 - (1 - r) * total)


class WaitTable:
    """P(W > t) on a grid of 1/GRID frame times: the series up to
    SERIES_FRAMES, then an exponential through the series' last two whole
    frame times (the distribution is exponential there to many digits; the
    constructor checks it)."""

    def __init__(self, rho: float):
        self.rho = rho
        n = SERIES_FRAMES * GRID
        self.tail = [crommelin_sf(rho, i / GRID) for i in range(n + 1)]
        a = self.tail[n - 2 * GRID]
        b = self.tail[n - GRID]
        c = self.tail[n]
        self.decay = math.log(b / c)          # per frame time
        self.asymptote_error = abs(math.log(a / b) / self.decay - 1.0)
        if self.asymptote_error > 1e-6:
            raise AssertionError(f"tail not yet exponential at rho={rho}")

    def sf(self, t_frames: float) -> float:
        if t_frames < 0:
            return 1.0
        n = SERIES_FRAMES * GRID
        x = t_frames * GRID
        if x >= n:
            return self.tail[n] * math.exp(-self.decay * (t_frames - SERIES_FRAMES))
        i = int(x)
        f = x - i
        return self.tail[i] * (1 - f) + self.tail[i + 1] * f


def skew_sf(slow: WaitTable, fast: WaitTable, t_frames: float) -> float:
    """P(W_slow - W_fast > t) for independent queues: the slow tail averaged
    over the fast wait (its atom at zero, then its density by differences)."""
    total = (1.0 - fast.rho) * slow.sf(t_frames)
    prev = fast.sf(0.0)
    i = 1
    while True:
        w = i / GRID
        cur = fast.sf(w)
        mass = prev - cur
        total += mass * slow.sf(t_frames + w - 0.5 / GRID)
        prev = cur
        if cur < 1e-18:
            break
        i += 1
    return total


def skew_quantile_frames(slow: WaitTable, fast: WaitTable, p: float) -> float:
    lo, hi = 0.0, 1.0
    while skew_sf(slow, fast, hi) > p:
        hi *= 2.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if skew_sf(slow, fast, mid) > p:
            lo = mid
        else:
            hi = mid
    return hi


_TABLES: dict[float, WaitTable] = {}


def table(rho: float) -> WaitTable:
    if rho not in _TABLES:
        _TABLES[rho] = WaitTable(rho)
    return _TABLES[rho]


def skew_quantile_s(rho_slow: float, rho_fast: float, p: float) -> float:
    return skew_quantile_frames(table(rho_slow), table(rho_fast), p) * TAU_S


def wait_sf(rho: float, t_s: float) -> float:
    return table(rho).sf(t_s / TAU_S)


def skew_with_pause_quantile_s(
    rho_slow: float, rho_fast: float, p: float, pause_rate_hz: float, pause_s: float
) -> float:
    """Bisection on the queue's skew tail plus the pause term."""
    slow, fast = table(rho_slow), table(rho_fast)
    tail = lambda t: skew_sf(slow, fast, t / TAU_S) + pause_rate_hz * max(0.0, pause_s - t)
    lo, hi = 0.0, 1e-6
    while tail(hi) > p:
        hi *= 2.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if tail(mid) > p:
            lo = mid
        else:
            hi = mid
    return hi


# --- Simulation 1: two queues and a sprayed probe ------------------------------

def simulate_skew(
    rho_slow: float, rho_fast: float, frames: int, seed: int, split: str = "random"
) -> list[float]:
    """Skews (frame times, sorted) seen by a thin probe flow whose frames
    alternate between two FIFO queues of unit-service frames.

    ``split="random"``: each queue has its own Poisson arrivals (what random
    per-packet spraying of Poisson traffic gives). ``split="alternate"``: one
    Poisson stream is dealt to the two queues in turn, so both loads are the
    mean of the two and the queues share their arrivals (the correlated case).
    Lindley: the wait before an arrival is max(0, previous wait + 1 - gap).
    A probe samples both queues' unfinished work at the same instant, which
    for Poisson arrivals is the wait a frame would see.
    """
    rng = random.Random(seed)
    out: list[float] = []
    if split == "random":
        t = [0.0, 0.0]
        work = [0.0, 0.0]       # unfinished work just after the last arrival
        rates = [rho_slow, rho_fast]
        nxt = [rng.expovariate(rates[0]), rng.expovariate(rates[1])]
        probe_gap = 7.3         # frame times between probes
        probe_at = 50.0
        horizon = frames / max(rates)
        while probe_at < horizon:
            seen = []
            for q in (0, 1):
                while nxt[q] <= probe_at:
                    work[q] = max(0.0, work[q] - (nxt[q] - t[q])) + 1.0
                    t[q] = nxt[q]
                    nxt[q] += rng.expovariate(rates[q])
                seen.append(max(0.0, work[q] - (probe_at - t[q])))
            out.append(seen[0] - seen[1])
            probe_at += probe_gap
    else:
        rate = rho_slow + rho_fast
        t = 0.0
        last = [0.0, 0.0]
        work = [0.0, 0.0]
        waits = [0.0, 0.0]
        for i in range(frames):
            t += rng.expovariate(rate)
            q = i & 1
            waits[q] = max(0.0, work[q] - (t - last[q]))
            work[q] = waits[q] + 1.0
            last[q] = t
            if q == 1:
                # frame i-1 went to queue 0 and frame i to queue 1
                out.append(waits[0] - waits[1])
    out.sort()
    return out


def empirical_quantile(sorted_values: list[float], p: float) -> float:
    """The value exceeded by a share p of the samples."""
    idx = min(len(sorted_values) - 1, int(math.ceil(len(sorted_values) * (1.0 - p))))
    return sorted_values[idx]


# --- Simulations 2 and 3: the senders, slot by slot ----------------------------

def simulate_gbn(p: float, window: int, wait_frames: int, slots: int, seed: int) -> float:
    """Each slot sends one frame. A lost frame is noticed a window and the
    reorder wait later; everything sent in between is discarded."""
    rng = random.Random(seed)
    delivered = 0
    t = 0
    while t < slots:
        if rng.random() < p:
            t += 1 + window + wait_frames
        else:
            delivered += 1
            t += 1
    return delivered / t


def simulate_sr(
    p: float, window: int, window_max: int, wait_frames: int, slots: int, seed: int
) -> float:
    """A selective-repeat sender. A frame sent at slot s is acknowledged at
    s + window if it arrived; if it was lost the sender learns at
    s + window + wait and resends it ahead of new frames. A new frame may be
    sent only while it is fewer than window_max ahead of the oldest
    unacknowledged one."""
    rng = random.Random(seed)
    import heapq

    events: list[tuple[int, int, int]] = []   # (slot, kind 0 ack / 1 resend, psn)
    unacked: list[int] = []                   # heap of outstanding psns
    acked: set[int] = set()
    resend: list[int] = []
    next_psn = 0
    delivered = 0
    for t in range(slots):
        while events and events[0][0] <= t:
            _, kind, psn = heapq.heappop(events)
            if kind == 0:
                acked.add(psn)
                delivered += 1
            else:
                heapq.heappush(resend, psn)
        while unacked and unacked[0] in acked:
            acked.discard(heapq.heappop(unacked))
        if resend:
            psn = heapq.heappop(resend)
        elif not unacked or next_psn - unacked[0] < window_max:
            psn = next_psn
            next_psn += 1
            heapq.heappush(unacked, psn)
        else:
            continue                            # stalled: the window is shut
        if rng.random() < p:
            heapq.heappush(events, (t + window + wait_frames, 1, psn))
        else:
            heapq.heappush(events, (t + window, 0, psn))
    return delivered / slots


# --- Closed forms, typed out again ---------------------------------------------

def gbn(p: float, t_s: float) -> float:
    return (1 - p) / (1 + p * (WINDOW + t_s / TAU_S))


def sr_sparse(p: float, t_s: float, window_max: int) -> float:
    need = WINDOW + (t_s + RTT_S) / TAU_S
    return (1 - p) / (1 + p * max(0.0, need - window_max))


def sr_renewal(p: float, t_s: float, window_max: int) -> float:
    need = WINDOW + (t_s + RTT_S) / TAU_S
    stall = max(0.0, need - window_max)
    return 1 / (1 / (1 - p) + p * stall / (1 + p * window_max))


def numeric_best_timeout(cost, lo: float = 0.0, hi: float = 1e-3) -> float:
    """Golden-section search for the minimum of a one-dip cost."""
    g = (math.sqrt(5) - 1) / 2
    a, b = lo, hi
    c, d = b - g * (b - a), a + g * (b - a)
    for _ in range(200):
        if cost(c) < cost(d):
            b = d
        else:
            a = c
        c, d = b - g * (b - a), a + g * (b - a)
    return 0.5 * (a + b)


# --- Printing ------------------------------------------------------------------

TIMEOUTS_US = (0.25, 1.0, 7.2, 12.0, 42.0)


def main(argv: list[str]) -> int:
    quick = "--quick" in argv
    print(f"frame time {TAU_S * 1e9:.2f} ns, RTT {RTT_S * 1e6:.2f} us, "
          f"longest pause {65535 * 512 / RATE_BPS * 1e6:.1f} us")
    print("\nSkew quantiles, exact M/D/1 (us)")
    print(f"{'step':12} {'loads':>9} {'1e-3':>8} {'1e-4':>8} {'1e-5':>8} {'1e-6':>8}")
    for name, (s, f) in LOAD_PAIRS.items():
        q = [skew_quantile_s(s, f, p) * 1e6 for p in (1e-3, 1e-4, 1e-5, 1e-6)]
        print(f"{name:12} {s:.2f}/{f:.2f} " + " ".join(f"{v:8.3f}" for v in q))
    print("\nWith 40 pauses a second on the slow path at 98/44 (1e-5 timeout, us)")
    for d_us in (2.0, 5.0, 20.0, 41.9):
        t = skew_with_pause_quantile_s(0.98, 0.44, 1e-5, 40.0, d_us * 1e-6)
        print(f"  pause {d_us:5.1f} us -> {t * 1e6:6.2f} us")
    print("\nGoodput at p = 5.6e-3, 122 frames in flight")
    print(f"{'T us':>6} {'need':>5} {'GBN':>6} | sparse 244/512/1024 | renewal 244/512/1024")
    for t_us in TIMEOUTS_US:
        t = t_us * 1e-6
        need = WINDOW + (t + RTT_S) / TAU_S
        print(f"{t_us:6.2f} {math.ceil(need):5d} {gbn(LOSS, t):6.3f} | "
              + " ".join(f"{sr_sparse(LOSS, t, w):.3f}" for w in (244, 512, 1024)) + " | "
              + " ".join(f"{sr_renewal(LOSS, t, w):.3f}" for w in (244, 512, 1024)))
    if quick:
        return 0
    print("\nSimulated senders (2,000,000 slots, seed 293)")
    for t_us in TIMEOUTS_US:
        wait = round(t_us * 1e-6 / TAU_S)
        row = [simulate_gbn(LOSS, WINDOW, wait, 2_000_000, 293)]
        row += [simulate_sr(LOSS, WINDOW, w, wait, 2_000_000, 293) for w in (244, 512, 1024)]
        print(f"{t_us:6.2f} GBN {row[0]:.3f}  SR " + " ".join(f"{v:.3f}" for v in row[1:]))
    print("\nSimulated skew quantiles (us), random split, seed 293")
    for name, (s, f) in LOAD_PAIRS.items():
        frames = 40_000_000 if s > 0.9 else 6_000_000
        xs = simulate_skew(s, f, frames, 293)
        print(f"{name:12} n={len(xs):8d} "
              + " ".join(f"{empirical_quantile(xs, p) * TAU_S * 1e6:8.3f}" for p in (1e-2, 1e-3, 1e-4)))
    print("\nOne stream dealt in turn to both queues (correlated; equal loads only), seed 293")
    for name, (s, f) in LOAD_PAIRS.items():
        if s != f:
            continue
        xs = simulate_skew(s, f, 6_000_000, 293, split="alternate")
        print(f"{name:12} n={len(xs):8d} "
              + " ".join(f"{empirical_quantile(xs, p) * TAU_S * 1e6:8.3f}" for p in (1e-2, 1e-3, 1e-4)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
