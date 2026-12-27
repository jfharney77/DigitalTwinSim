#!/usr/bin/env python3
"""The Wi-Fi 7 access-point tables, worked independently (DCI-338).

    python3 tools/wifi_tables.py

Imports nothing from ``twinkit`` or from any twin: every constant is typed
here a second time on purpose, so ``DellPowerSwitchE3200/backend/tests/
test_wifi_edge.py`` can compare the two. The methods differ as well:

- the contention fixed point is found by bisection on the collision
  probability (``twinkit.wifi`` iterates with damping);
- a cell's mean goodput is a Monte Carlo over client positions with this
  file's own generator (``twinkit.wifi`` integrates it exactly, ring by ring);
- the uplink overflow is summed from log-gamma terms (``twinkit.wifi`` walks
  the ratio of neighbouring terms).

Every figure printed is an estimate from the model in
``DellPowerSwitchE3200/spec_wifi.md``. No access-point maker is named and no
figure here is Dell's.
"""

from __future__ import annotations

import math
import sys

C_M_S = 299_792_458.0

# --- PHY --------------------------------------------------------------------
# (modulation bits per subcarrier, coding rate) for MCS 0..13, 802.11ax + be.
MOD = [(1, 1 / 2), (2, 1 / 2), (2, 3 / 4), (4, 1 / 2), (4, 3 / 4), (6, 2 / 3), (6, 3 / 4),
       (6, 5 / 6), (8, 3 / 4), (8, 5 / 6), (10, 3 / 4), (10, 5 / 6), (12, 3 / 4), (12, 5 / 6)]
DATA_TONES = {160: 1960, 320: 3920}
SYMBOL_US = 12.8 + 0.8
# Estimated minimum SNR per MCS (dB), the catalog spec's table.
SNR_MIN = [2, 5, 9, 11, 15, 18, 20, 25, 29, 31, 34, 37, 40, 43]
RADIOS = {5: (5.5e9, 160), 6: (6.5e9, 320)}  # band -> (centre Hz, width MHz)
PTX_DBM, NF_DB, PATH_EXP, STREAMS = 20.0, 7.0, 3.5, 2

# --- MAC --------------------------------------------------------------------
MPDU_AIR_BYTES, IP_BYTES = 1544, 1500
T_MAX_US = 5484.0
T_PRE, SIFS, T_BA, SLOT = 52.0, 16.0, 32.0, 9.0
AIFS = SIFS + 3 * SLOT
CW_MIN, DOUBLINGS = 16, 6

ETH_OVERHEAD = 1538  # 1500 + header 14 + FCS 4 + preamble 8 + gap 12


def snr_db(d_m, band, exponent=PATH_EXP):
    f, width = RADIOS[band]
    loss = 20 * math.log10(4 * math.pi * f / C_M_S) + 10 * exponent * math.log10(max(d_m, 1.0))
    noise = -174 + 10 * math.log10(width * 1e6) + NF_DB
    return PTX_DBM - loss - noise


def mcs_at(d_m, band, exponent=PATH_EXP, snr_shift=0.0):
    s = snr_db(d_m, band, exponent)
    best = None
    for i, need in enumerate(SNR_MIN):
        if s >= need + snr_shift:
            best = i
    return best


def phy_mbps(mcs, width):
    bits, rate = MOD[mcs]
    return DATA_TONES[width] * bits * rate * STREAMS / SYMBOL_US


def frames(rate_mbps, window):
    return min(window, int(T_MAX_US * rate_mbps // (MPDU_AIR_BYTES * 8)))


def tx_us(rate_mbps, window, t_pre=T_PRE):
    k = frames(rate_mbps, window)
    return t_pre + k * MPDU_AIR_BYTES * 8 / rate_mbps + SIFS + T_BA + AIFS


def backoff_us():
    return (CW_MIN - 1) / 2 * SLOT


def single_link(rate_mbps, window, with_backoff):
    """(k, goodput Mb/s, efficiency) for one transmitter and one receiver."""
    k = frames(rate_mbps, window)
    t = tx_us(rate_mbps, window) + (backoff_us() if with_backoff else 0.0)
    good = k * IP_BYTES * 8 / t
    return k, good, good / rate_mbps


# --- Bianchi by bisection ---------------------------------------------------

def tau_of(p):
    w, m = CW_MIN, DOUBLINGS
    return 2 * (1 - 2 * p) / ((1 - 2 * p) * (w + 1) + p * w * (1 - (2 * p) ** m))


def bianchi(n):
    if n == 1:
        return tau_of(0.0), 0.0
    lo, hi = 0.0, 0.4999999  # p = 1/2 is a removable 0/0; every n here sits below or is bracketed
    def gap(p):
        return 1 - (1 - tau_of(p)) ** (n - 1) - p
    if gap(hi) > 0:  # root above one half
        lo, hi = 0.5000001, 0.9999999
    for _ in range(200):
        mid = (lo + hi) / 2
        if gap(mid) > 0:
            lo = mid
        else:
            hi = mid
    p = (lo + hi) / 2
    return tau_of(p), p


def saturation(n, rate_mbps, window):
    tau, p = bianchi(n)
    p_tr = 1 - (1 - tau) ** n
    p_s = n * tau * (1 - tau) ** (n - 1) / p_tr
    t = tx_us(rate_mbps, window)
    k = frames(rate_mbps, window)
    good = p_s * p_tr * k * IP_BYTES * 8 / ((1 - p_tr) * SLOT + p_tr * t)  # T_c = T_s
    return p, good


# --- fairness ---------------------------------------------------------------

def fairness(rates, window, with_backoff=True):
    """(per-frame aggregate, airtime-fair aggregate) in Mb/s, downlink."""
    extra = backoff_us() if with_backoff else 0.0
    bits = [frames(r, window) * IP_BYTES * 8 for r in rates]
    times = [tx_us(r, window) + extra for r in rates]
    per_frame = sum(bits) / sum(times)
    airtime = sum(b / t for b, t in zip(bits, times)) / len(rates)
    return per_frame, airtime


# --- a cell, by Monte Carlo -------------------------------------------------

class SplitMix:
    """splitmix64: this file's own generator, so it shares no stream with
    Python's ``random`` (which ``twinkit.wifi`` uses for its sample layout)."""

    def __init__(self, seed):
        self.s = seed & 0xFFFFFFFFFFFFFFFF

    def unit(self):
        self.s = (self.s + 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF
        z = self.s
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
        z ^= z >> 31
        return (z >> 11) / 9007199254740992.0


def cell_mc(radius_m, clients, band, window, draws=20_000, seed=338,
            exponent=PATH_EXP, t_pre=T_PRE, with_backoff=True, snr_shift=0.0):
    """Mean (per-frame, airtime-fair) downlink goodput of one radio, clients
    uniform over a disc. A client below MCS 0 gets nothing and takes no air."""
    width = RADIOS[band][1]
    gen = SplitMix(seed * 1000 + band)
    extra = backoff_us() if with_backoff else 0.0
    table = {}
    for m in range(len(MOD)):
        r = phy_mbps(m, width)
        k = frames(r, window)
        table[m] = (k * IP_BYTES * 8, t_pre + k * MPDU_AIR_BYTES * 8 / r + SIFS + T_BA + AIFS + extra)
    sum_frame = sum_air = 0.0
    for _ in range(draws):
        bits = time = own = 0.0
        linked = 0
        for _ in range(clients):
            d = radius_m * math.sqrt(gen.unit())
            m = mcs_at(d, band, exponent, snr_shift)
            if m is None:
                continue
            b, t = table[m]
            bits += b
            time += t
            own += b / t
            linked += 1
        if linked:
            sum_frame += bits / time
            sum_air += own / linked
    return sum_frame / draws, sum_air / draws


def ap_mc(radius_m, clients, window, **kw):
    f5, a5 = cell_mc(radius_m, clients, 5, window, **kw)
    f6, a6 = cell_mc(radius_m, clients, 6, window, **kw)
    return f5 + f6, a5 + a6


# --- the port and the uplinks ----------------------------------------------

def ethernet_ip_gbps(port_gbe):
    return port_gbe * IP_BYTES / ETH_OVERHEAD


def overflow(n, peak_gbps, q, capacity_gbps=100.0, rho=0.0):
    """P(more than floor(capacity / peak) of n access points peak together).
    rho = 0 is the binomial; otherwise a beta-binomial with that pairwise
    correlation."""
    k = int(capacity_gbps // peak_gbps)
    if k >= n:
        return k, 0.0
    total = 0.0
    if rho == 0:
        for j in range(k + 1, n + 1):
            total += math.comb(n, j) * q ** j * (1 - q) ** (n - j)
        return k, total
    a = q * (1 - rho) / rho
    b = (1 - q) * (1 - rho) / rho
    lbeta = lambda x, y: math.lgamma(x) + math.lgamma(y) - math.lgamma(x + y)
    for j in range(k + 1, n + 1):
        total += math.exp(math.log(math.comb(n, j)) + lbeta(j + a, n - j + b) - lbeta(a, b))
    return k, total


# --- printing ---------------------------------------------------------------

def main():
    print("PHY: MCS (SNR dB) by distance")
    for d in (2, 5, 8, 12, 15, 25):
        print(f"  {d:>2} m   5 GHz/160: MCS {mcs_at(d, 5)} ({snr_db(d, 5):.1f})"
              f"   6 GHz/320: MCS {mcs_at(d, 6)} ({snr_db(d, 6):.1f})")
    print("MAC: one link at 160 MHz, window 256, one backoff")
    for m in (0, 7, 13):
        r = phy_mbps(m, 160)
        k, good, eff = single_link(r, 256, True)
        print(f"  MCS {m:>2}  {r:7.1f} Mb/s  k={k:<4} goodput {good:7.1f}  efficiency {eff:.3f}")
    print("MAC: MCS 13 at 320 MHz, before backoff, by window")
    for w in (64, 256, 1024):
        print(f"  window {w:<5} efficiency {single_link(phy_mbps(13, 320), w, False)[2]:.3f}")
    print("Contention: MCS 13 at 160 MHz, window 256")
    for n in (1, 5, 10, 20, 40):
        p, good = saturation(n, phy_mbps(13, 160), 256)
        print(f"  n={n:<3} p={p:.3f}  goodput {good:7.1f} Mb/s  share {good / phy_mbps(13, 160):.3f}")
    rates = [phy_mbps(13, 160)] * 9 + [phy_mbps(0, 160)]
    for label, wb in (("with backoff", True), ("no backoff (the spec's working)", False)):
        f, a = fairness(rates, 256, wb)
        print(f"Slow client, {label}: per-frame {f:.1f}, airtime-fair {a:.1f}, penalty {1 - f / a:.3f}")
    print("One AP, 15 clients a radio (per-frame / airtime-fair, Mb/s)")
    for radius in (8, 12, 15):
        f, a = ap_mc(radius, 15, 256)
        _, a1024 = ap_mc(radius, 15, 1024)
        print(f"  {radius:>2} m  window 256: {f:7.1f} / {a:7.1f}   window 1024 airtime-fair: {a1024:7.1f}")
    print("Ethernet IP goodput:", ", ".join(f"{g} GbE {ethernet_ip_gbps(g):.3f}" for g in (2.5, 5, 10)))
    print("48 APs on 100 Gb/s of uplink: P(overflow)")
    for peak in (3.1, 3.7, 4.6):
        row = "  ".join(f"q={q}: {overflow(48, peak, q)[1]:.2e}" for q in (0.2, 0.3, 0.4, 0.5))
        print(f"  peak {peak} Gb/s  K={overflow(48, peak, 0.2)[0]}  {row}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
