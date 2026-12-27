#!/usr/bin/env python3
"""DCI-033, second implementation: the three lane classes, from scratch.

Imports nothing from ``twinkit`` or any backend. Where ``twinkit/linkphy.py``
sums binomial terms in log space with ``lgamma`` and inverts the PAM4 formula
by bisection, this file

* inverts the PAM4 bit error formula by Newton's method on log BER;
* sums the RS(544,514) codeword-failure tail with exact integer binomials in
  50-digit ``decimal`` arithmetic;
* finds the frame-loss crossings by its own bisection on that tail;
* checks the PAM4 formula itself with a seeded simulation: Gray-coded PAM4
  symbols in Gaussian noise at the threshold SNR of each lane class, bit
  errors counted (the randomness lives here, never in a twin).

    python3 tools/linkphy_lanes_check.py

The lane classes (line rate, RS stream rate, line threshold, RS threshold)
are restated here from the IEEE P802.3dj task force documents read
2026-12-26 (see ``twinkit.linkphy.P8023DJ_SOURCES``); the inner code is
modelled by its threshold only, as there.
"""

from __future__ import annotations

import json
import math
import random
from decimal import Decimal, getcontext

getcontext().prec = 50

N, K, T, BITS = 544, 514, 15, 10
FRAME_BYTES = 4158

# id: (line Gb/s, RS stream Gb/s, line BER threshold, RS BER threshold, data Gb/s)
LANES = {
    "100g": (106.25, 106.25, 2.4e-4, 2.4e-4, 100),
    "200g": (212.5, 212.5, 2.4e-4, 2.4e-4, 200),
    "200g-inner": (226.875, 212.5, 4.85e-3, 2.4e-4, 200),
}


def ber_of_snr_db(snr_db: float) -> float:
    """Gray PAM4, average-power SNR: BER = (3/4) Q(sqrt(SNR/5))."""
    snr = 10.0 ** (snr_db / 10.0)
    x = math.sqrt(snr / 5.0)
    return 0.75 * 0.5 * math.erfc(x / math.sqrt(2.0))


def snr_db_of_ber(ber: float) -> float:
    """Newton on f(s) = ln BER(s) - ln ber, derivative by central difference."""
    s = 15.0
    for _ in range(60):
        f = math.log(ber_of_snr_db(s)) - math.log(ber)
        h = 1e-5
        d = (math.log(ber_of_snr_db(s + h)) - math.log(ber_of_snr_db(s - h))) / (2 * h)
        step = f / d
        s -= step
        if abs(step) < 1e-13:
            break
    return s


def tail(p_s: float) -> Decimal:
    """P(more than 15 of 544 symbols wrong), exact binomials in Decimal. The
    terms past i = 200 are below 1e-200 for every p_s used here."""
    p = Decimal(repr(p_s))
    q = 1 - p
    total = Decimal(0)
    for i in range(T + 1, 201):
        total += Decimal(math.comb(N, i)) * p ** i * q ** (N - i)
    return total


def rs_ber(lane: str, margin_db: float) -> float:
    _, _, _, rs_thr, _ = LANES[lane]
    return ber_of_snr_db(snr_db_of_ber(rs_thr) + margin_db)


def p_symbol(ber: float) -> float:
    return 1.0 - (1.0 - ber) ** BITS


def flr(lane: str, margin_db: float) -> float:
    m = math.ceil(FRAME_BYTES * 8 / (K * BITS))
    pcw = tail(p_symbol(rs_ber(lane, margin_db)))
    return float(1 - (1 - pcw) ** m)


def crossing(lane: str, target: float) -> float:
    lo, hi = -4.0, 4.0
    for _ in range(36):
        mid = (lo + hi) / 2
        if flr(lane, mid) > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def mean_corrected_port(lane: str, margin_db: float, port_gbps: float = 800) -> float:
    """Corrected symbols a second on the port: codewords/s x E[i; i <= 15].
    E[i; i <= t] = n p - E[i; i > t]; the second term is negligible here, so
    the check uses the full mean and a tolerance."""
    _, rs_rate, _, _, data = LANES[lane]
    lanes = math.ceil(port_gbps / data)
    cw_s = rs_rate * 1e9 / (N * BITS)
    return lanes * cw_s * N * p_symbol(rs_ber(lane, margin_db))


def simulate_pam4_ber(snr_db: float, symbols: int, seed: int) -> float:
    """Gray-coded PAM4 at levels -3, -1, 1, 3 (average power 5), Gaussian
    noise of variance 5 / SNR, nearest-level decisions, bit errors counted."""
    rng = random.Random(seed)
    gray = {0: (0, 0), 1: (0, 1), 2: (1, 1), 3: (1, 0)}
    levels = (-3.0, -1.0, 1.0, 3.0)
    sigma = math.sqrt(5.0 / 10.0 ** (snr_db / 10.0))
    errors = 0
    for _ in range(symbols):
        k = rng.randrange(4)
        r = levels[k] + rng.gauss(0.0, sigma)
        j = 0 if r < -2 else 1 if r < 0 else 2 if r < 2 else 3
        if j != k:
            a, b = gray[k], gray[j]
            errors += (a[0] != b[0]) + (a[1] != b[1])
    return errors / (2 * symbols)


def table(symbols: int = 400_000) -> dict:
    out = {}
    for i, (lane, (line, rs_rate, thr, rs_thr, data)) in enumerate(LANES.items()):
        snr_thr = snr_db_of_ber(thr)
        out[lane] = {
            "snr_threshold_db": snr_thr,
            "codewords_per_s": rs_rate * 1e9 / (N * BITS),
            "lanes_800g": math.ceil(800 / data),
            "port_corrected_at_1p5": mean_corrected_port(lane, 1.5),
            "flr_at_minus_1p25": flr(lane, -1.25),
            "crossing_1e-12": crossing(lane, 1e-12),
            "crossing_1e-3": crossing(lane, 1e-3),
            "simulated_ber_at_threshold": simulate_pam4_ber(snr_thr, symbols, 33 + i),
            "threshold_ber": thr,
        }
    return out


if __name__ == "__main__":
    print(json.dumps(table(), indent=2))
