"""Wi-Fi airtime capacity: what one access point can send, and what that asks
of the switch port and the uplinks behind it (DCI-338). Pure: no IO, no clock,
and the one seeded generator is written out below.

Four layers, derived in ``DellPowerSwitchE3200/spec_wifi.md``:

* PHY. Signal-to-noise ratio from distance (log-distance path loss), the
  highest MCS whose minimum SNR is met, and the rate that MCS carries.
* MAC. One transmission carries ``k`` aggregated frames behind a preamble and
  is followed by a Block Ack; Bianchi's fixed point gives what ``n`` saturated
  stations lose to collisions.
* Scheduler. Per-frame fairness (every client one transmission a round)
  against airtime fairness (every client equal air).
* Switch. The access point's goodput against an Ethernet port's, and the
  chance that simultaneous peaks overflow the uplinks.

What is sourced and what is not: the rate table is arithmetic on the 802.11ax
and 802.11be numerology (it reproduces the published tables), and the slot,
SIFS, contention window and AIFSN are the published OFDM defaults. The
minimum-SNR table, transmit power, noise figure, path-loss exponent, preamble
and Block Ack durations, and the 5.484 ms transmission limit are estimates.
Every result is therefore an estimate.

Left out on purpose: hidden nodes, MU-MIMO, OFDMA, multi-link operation,
rate-adaptation error, retries from noise, and any traffic that is not a
saturated queue. A collided transmission is taken to occupy its full length.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

C_M_S = 299_792_458.0

# --- PHY --------------------------------------------------------------------

#: (bits per subcarrier, coding rate) for MCS 0 to 13. MCS 0 to 11 are
#: 802.11ax; 12 and 13 (4096-QAM) are 802.11be.
MCS_TABLE: tuple[tuple[int, float], ...] = (
    (1, 1 / 2), (2, 1 / 2), (2, 3 / 4), (4, 1 / 2), (4, 3 / 4), (6, 2 / 3), (6, 3 / 4),
    (6, 5 / 6), (8, 3 / 4), (8, 5 / 6), (10, 3 / 4), (10, 5 / 6), (12, 3 / 4), (12, 5 / 6),
)
#: Data subcarriers by channel width (MHz): a 160 MHz channel is two 996-tone
#: units of 980 data tones each, a 320 MHz channel four.
DATA_SUBCARRIERS = {20: 234, 40: 468, 80: 980, 160: 1960, 320: 3920}
#: OFDM symbol (12.8 us) plus the default 0.8 us guard interval.
SYMBOL_US = 13.6
#: Minimum SNR (dB) for each MCS. An estimate: the catalog spec's table, not
#: read from a published receiver specification.
MIN_SNR_DB: tuple[float, ...] = (2, 5, 9, 11, 15, 18, 20, 25, 29, 31, 34, 37, 40, 43)
THERMAL_DBM_HZ = -174.0


@dataclass(frozen=True)
class Radio:
    band_ghz: int
    centre_hz: float
    width_mhz: int
    streams: int = 2
    ptx_dbm: float = 20.0
    nf_db: float = 7.0
    path_exp: float = 3.5
    #: Added to every minimum SNR; the sensitivity sweep's handle.
    snr_shift_db: float = 0.0


RADIO_5 = Radio(band_ghz=5, centre_hz=5.5e9, width_mhz=160)
RADIO_6 = Radio(band_ghz=6, centre_hz=6.5e9, width_mhz=320)
DUAL_RADIO = (RADIO_5, RADIO_6)


def path_loss_db(d_m: float, radio: Radio) -> float:
    """Free space to 1 m, then ``10 n log10(d)``. Inside 1 m it is held."""
    return (20 * math.log10(4 * math.pi * radio.centre_hz / C_M_S)
            + 10 * radio.path_exp * math.log10(max(d_m, 1.0)))


def noise_dbm(radio: Radio) -> float:
    return THERMAL_DBM_HZ + 10 * math.log10(radio.width_mhz * 1e6) + radio.nf_db


def snr_db(d_m: float, radio: Radio) -> float:
    return radio.ptx_dbm - path_loss_db(d_m, radio) - noise_dbm(radio)


def mcs_for_snr(snr: float, shift_db: float = 0.0) -> int | None:
    best = None
    for index, need in enumerate(MIN_SNR_DB):
        if snr >= need + shift_db:
            best = index
    return best


def mcs_for(d_m: float, radio: Radio) -> int | None:
    """The highest MCS the link holds at ``d_m``; None below MCS 0."""
    return mcs_for_snr(snr_db(d_m, radio), radio.snr_shift_db)


def phy_rate_mbps(mcs: int, radio: Radio) -> float:
    bits, coding = MCS_TABLE[mcs]
    return DATA_SUBCARRIERS[radio.width_mhz] * bits * coding * radio.streams / SYMBOL_US


def mcs_edge_m(mcs: int, radio: Radio) -> float:
    """The distance at which ``mcs`` is just held (at least 1 m)."""
    at_1m = radio.ptx_dbm - 20 * math.log10(4 * math.pi * radio.centre_hz / C_M_S) - noise_dbm(radio)
    spare = at_1m - (MIN_SNR_DB[mcs] + radio.snr_shift_db)
    if spare < 0:
        return 0.0
    return 10 ** (spare / (10 * radio.path_exp))


# --- MAC --------------------------------------------------------------------

@dataclass(frozen=True)
class MacParams:
    slot_us: float = 9.0
    sifs_us: float = 16.0
    aifsn: int = 3
    #: A single-user HE/EHT preamble (estimate).
    t_pre_us: float = 52.0
    #: A Block Ack at 24 Mb/s (estimate).
    t_ba_us: float = 32.0
    #: Contention window: ``cw_min`` values to draw from, doubled ``doublings``
    #: times (16 -> 1,024, the published CWmin 15 and CWmax 1023).
    cw_min: int = 16
    doublings: int = 6
    ba_window: int = 256
    t_max_us: float = 5484.0
    mpdu_air_bytes: int = 1544
    ip_bytes: int = 1500

    @property
    def aifs_us(self) -> float:
        return self.sifs_us + self.aifsn * self.slot_us

    @property
    def mean_backoff_us(self) -> float:
        """One uncontended draw: uniform over 0 .. cw_min - 1 slots."""
        return (self.cw_min - 1) / 2 * self.slot_us


DEFAULT_MAC = MacParams()


def mpdus(rate_mbps: float, mac: MacParams = DEFAULT_MAC) -> int:
    """Frames in one transmission: the Block Ack window or the time limit."""
    return min(mac.ba_window, int(mac.t_max_us * rate_mbps // (mac.mpdu_air_bytes * 8)))


def tx_time_us(rate_mbps: float, mac: MacParams = DEFAULT_MAC) -> float:
    """Preamble, the aggregate, SIFS, the Block Ack and the AIFS after it."""
    payload = mpdus(rate_mbps, mac) * mac.mpdu_air_bytes * 8 / rate_mbps
    return mac.t_pre_us + payload + mac.sifs_us + mac.t_ba_us + mac.aifs_us


def tx_bits(rate_mbps: float, mac: MacParams = DEFAULT_MAC) -> float:
    return mpdus(rate_mbps, mac) * mac.ip_bytes * 8


@dataclass(frozen=True)
class Link:
    rate_mbps: float
    mpdus: int
    tx_us: float
    goodput_mbps: float
    efficiency: float


def link(rate_mbps: float, mac: MacParams = DEFAULT_MAC, backoff: bool = True) -> Link:
    """One transmitter to one receiver. ``backoff`` adds the mean uncontended
    backoff before each transmission, which a lone access point still pays."""
    t = tx_time_us(rate_mbps, mac) + (mac.mean_backoff_us if backoff else 0.0)
    good = tx_bits(rate_mbps, mac) / t
    return Link(rate_mbps, mpdus(rate_mbps, mac), t, good, good / rate_mbps)


# --- contention -------------------------------------------------------------

def _tau(p: float, mac: MacParams) -> float:
    w, m = mac.cw_min, mac.doublings
    return 2 * (1 - 2 * p) / ((1 - 2 * p) * (w + 1) + p * w * (1 - (2 * p) ** m))


def bianchi(n: int, mac: MacParams = DEFAULT_MAC) -> tuple[float, float]:
    """``(tau, p)``: a station's transmit probability in a slot and its
    conditional collision probability, for ``n`` saturated stations.

    Damped fixed-point iteration. ``p = 1/2`` makes the closed form 0/0 (the
    limit is finite), so an iterate landing on it is nudged off."""
    if n < 1:
        raise ValueError("at least one station")
    if n == 1:
        return _tau(0.0, mac), 0.0
    p = 0.1
    for _ in range(100_000):
        if abs(p - 0.5) < 1e-12:
            p += 1e-9
        tau = _tau(p, mac)
        nxt = 1 - (1 - tau) ** (n - 1)
        if abs(nxt - p) < 1e-14:
            p = nxt
            break
        p = 0.5 * p + 0.5 * nxt
    if abs(p - 0.5) < 1e-12:
        p += 1e-9
    return _tau(p, mac), p


@dataclass(frozen=True)
class Saturation:
    stations: int
    tau: float
    collision_p: float
    p_transmit: float
    p_success: float
    goodput_mbps: float
    share_of_phy: float


def saturation_goodput(n: int, rate_mbps: float, mac: MacParams = DEFAULT_MAC) -> Saturation:
    """Total goodput of ``n`` saturated stations at one rate. A collision
    occupies a full transmission (no RTS/CTS)."""
    tau, p = bianchi(n, mac)
    p_tr = 1 - (1 - tau) ** n
    p_s = n * tau * (1 - tau) ** (n - 1) / p_tr
    t_s = t_c = tx_time_us(rate_mbps, mac)
    slot = (1 - p_tr) * mac.slot_us + p_tr * p_s * t_s + p_tr * (1 - p_s) * t_c
    good = p_s * p_tr * tx_bits(rate_mbps, mac) / slot
    return Saturation(n, tau, p, p_tr, p_s, good, good / rate_mbps)


# --- scheduling -------------------------------------------------------------

@dataclass(frozen=True)
class Fairness:
    frame_mbps: float
    airtime_mbps: float
    #: Share of the air the slowest client holds under per-frame fairness.
    slowest_air_share: float
    #: Share of the delivered bits that client receives for it.
    slowest_bit_share: float


def fairness(rates_mbps: list[float], mac: MacParams = DEFAULT_MAC, backoff: bool = True) -> Fairness:
    """Downlink from one access point to clients at these rates.

    Per-frame: one transmission each a round, so ``sum(bits) / sum(time)``.
    Airtime: equal air each, so the mean of what each would get alone."""
    if not rates_mbps:
        raise ValueError("no clients")
    extra = mac.mean_backoff_us if backoff else 0.0
    bits = [tx_bits(r, mac) for r in rates_mbps]
    times = [tx_time_us(r, mac) + extra for r in rates_mbps]
    slow = min(range(len(rates_mbps)), key=lambda i: rates_mbps[i])
    return Fairness(
        frame_mbps=sum(bits) / sum(times),
        airtime_mbps=sum(b / t for b, t in zip(bits, times)) / len(bits),
        slowest_air_share=times[slow] / sum(times),
        slowest_bit_share=bits[slow] / sum(bits),
    )


# --- one cell ---------------------------------------------------------------

@dataclass(frozen=True)
class Cell:
    radius_m: float
    clients: int
    seed: int = 338


@dataclass(frozen=True)
class Ring:
    """Where one MCS is the best a client gets: an annulus of the cell."""
    mcs: int | None
    inner_m: float
    outer_m: float
    #: Chance a client placed uniformly over the disc lands here.
    share: float
    rate_mbps: float


def rings(radius_m: float, radio: Radio) -> list[Ring]:
    """The cell cut by MCS, innermost first. A last ring with ``mcs=None`` is
    the part of the disc where not even MCS 0 holds."""
    out: list[Ring] = []
    inner = 0.0
    for mcs in range(len(MCS_TABLE) - 1, -1, -1):
        outer = min(radius_m, mcs_edge_m(mcs, radio))
        if outer > inner:
            out.append(Ring(mcs, inner, outer, (outer * outer - inner * inner) / radius_m ** 2,
                            phy_rate_mbps(mcs, radio)))
            inner = outer
    if inner < radius_m:
        out.append(Ring(None, inner, radius_m, 1 - inner * inner / radius_m ** 2, 0.0))
    return out


@dataclass(frozen=True)
class CellGoodput:
    frame_mbps: float
    airtime_mbps: float
    #: Chance that no client at all holds a link.
    p_empty: float


def _classes(radius_m: float, radio: Radio, mac: MacParams) -> list[tuple[float, float, float]]:
    """(share, bits, microseconds) for each ring that holds a link."""
    return [
        (r.share, tx_bits(r.rate_mbps, mac), tx_time_us(r.rate_mbps, mac) + mac.mean_backoff_us)
        for r in rings(radius_m, radio) if r.mcs is not None
    ]


def cell_goodput(cell: Cell, radio: Radio, mac: MacParams = DEFAULT_MAC) -> CellGoodput:
    """Mean downlink goodput over every placement of ``cell.clients`` clients
    uniform on the disc. Exact, with no sampling.

    Airtime fairness is linear in the clients, so its mean is the ring-weighted
    mean of each ring's own goodput (given at least one client is linked).

    Per-frame fairness is a ratio of sums, ``sum(b) / sum(t)``. With
    ``1/x = integral of exp(-s x) ds`` its mean over independent clients is
    ``n * integral of E[b exp(-s t)] * E[exp(-s t)]^(n-1) ds``, a one-dimensional
    integral done here by the trapezoid rule in ``log s``."""
    n = cell.clients
    classes = _classes(cell.radius_m, radio, mac)
    linked = sum(share for share, _, _ in classes)
    if n < 1 or not classes:
        return CellGoodput(0.0, 0.0, 1.0)
    unlinked = max(0.0, 1.0 - linked)
    p_empty = unlinked ** n
    own = sum(share * bits / t for share, bits, t in classes) / linked
    airtime = own * (1 - p_empty)

    t_min = min(t for _, _, t in classes)
    t_max = max(t for _, _, t in classes)
    lo = math.log(1e-13 / (n * t_max))
    hi = math.log(50.0 / t_min)
    steps = 1200
    h = (hi - lo) / steps
    total = 0.0
    for i in range(steps + 1):
        s = math.exp(lo + i * h)
        weights = [share * math.exp(-s * t) for share, _, t in classes]
        mgf = unlinked + sum(weights)
        numer = sum(w * bits for w, (_, bits, _) in zip(weights, classes))
        value = n * numer * mgf ** (n - 1) * s
        total += value if 0 < i < steps else value / 2
    return CellGoodput(total * h, airtime, p_empty)


class Lehmer:
    """The seeded generator for sample layouts: ``x <- 48271 x mod (2^31 - 1)``
    (the minimal-standard Lehmer generator). Written out so the module stays
    free of ``random`` and a layout is the same on every platform."""

    M = 2_147_483_647

    def __init__(self, seed: int):
        self.x = seed % self.M or 1
        for _ in range(8):
            self.unit()

    def unit(self) -> float:
        self.x = 48271 * self.x % self.M
        return self.x / self.M


@dataclass(frozen=True)
class Placed:
    distance_m: float
    angle_rad: float
    mcs: int | None


@dataclass(frozen=True)
class CellSample:
    #: One aggregate per drawn layout.
    frame_mbps: list[float]
    airtime_mbps: list[float]
    #: The first layout, for drawing.
    first: list[Placed]


def cell_sample(cell: Cell, radio: Radio, mac: MacParams = DEFAULT_MAC, draws: int = 400) -> CellSample:
    """``draws`` seeded layouts of the cell. The mean of these estimates what
    ``cell_goodput`` computes exactly; their spread is what the mean hides."""
    gen = Lehmer(cell.seed * 7919 + radio.band_ghz)
    frame: list[float] = []
    air: list[float] = []
    first: list[Placed] = []
    for draw in range(draws):
        bits = time = own = 0.0
        linked = 0
        for _ in range(cell.clients):
            d = cell.radius_m * math.sqrt(gen.unit())
            angle = 2 * math.pi * gen.unit()
            mcs = mcs_for(d, radio)
            if draw == 0:
                first.append(Placed(d, angle, mcs))
            if mcs is None:
                continue
            rate = phy_rate_mbps(mcs, radio)
            b, t = tx_bits(rate, mac), tx_time_us(rate, mac) + mac.mean_backoff_us
            bits, time, own, linked = bits + b, time + t, own + b / t, linked + 1
        frame.append(bits / time if linked else 0.0)
        air.append(own / linked if linked else 0.0)
    return CellSample(frame, air, first)


# --- the port and the uplinks -----------------------------------------------

#: A 1,500-byte IP packet on Ethernet: 14 header, 4 FCS, 8 preamble, 12 gap.
ETHERNET_WIRE_BYTES = 1538


def ethernet_ip_goodput_gbps(port_gbe: float, ip_bytes: int = 1500) -> float:
    return port_gbe * ip_bytes / (ip_bytes + ETHERNET_WIRE_BYTES - 1500)


@dataclass(frozen=True)
class PortVerdict:
    port_gbe: float
    ip_goodput_gbps: float
    #: True when the port carries everything the access point can send.
    fits: bool
    #: Spare port capacity as a share of the port (negative: the port caps).
    headroom_pct: float


def port_verdict(ap_mbps: float, port_gbe: float) -> PortVerdict:
    cap = ethernet_ip_goodput_gbps(port_gbe)
    return PortVerdict(port_gbe, cap, ap_mbps / 1000 <= cap, 100 * (cap - ap_mbps / 1000) / cap)


@dataclass(frozen=True)
class Uplink:
    #: Most access points that can peak together inside the capacity.
    k_max: int
    p_overflow: float
    correlation: float
    #: Mean number peaking, and the capacity as a count of peaks (not floored).
    mean_peaking: float


def peak_pmf(n: int, q: float, rho: float = 0.0) -> list[float]:
    """P(j of n peak). Independent at ``rho = 0`` (binomial); otherwise a
    beta-binomial whose pairwise correlation is ``rho``: every access point
    shares one busy-hour probability drawn from Beta(a, b), mean ``q``."""
    if not 0 <= q <= 1 or not 0 <= rho < 1:
        raise ValueError("q in [0, 1], rho in [0, 1)")
    if q in (0.0, 1.0):
        return [1.0 if j == (n if q else 0) else 0.0 for j in range(n + 1)]
    if rho == 0:
        log_first = n * math.log1p(-q)
        step = lambda j: (n - j) / (j + 1) * q / (1 - q)
    else:
        a = q * (1 - rho) / rho
        b = (1 - q) * (1 - rho) / rho
        log_first = sum(math.log((b + i) / (a + b + i)) for i in range(n))
        step = lambda j: (n - j) * (a + j) / ((j + 1) * (b + n - j - 1))
    # In logs, so a long row whose first term underflows still comes out.
    logs = [log_first]
    for j in range(n):
        logs.append(logs[-1] + math.log(step(j)))
    return [math.exp(v) for v in logs]


def uplink_overflow(n: int, peak_gbps: float, q: float, capacity_gbps: float, rho: float = 0.0) -> Uplink:
    """Each of ``n`` access points is at ``peak_gbps`` with probability ``q``
    and near idle otherwise. The uplinks overflow when more than
    ``floor(capacity / peak)`` peak together."""
    if peak_gbps <= 0:
        return Uplink(n, 0.0, rho, n * q)
    # A hair of slack, so a capacity that is a whole number of peaks (forty
    # 2.5 GbE ports on 100 GbE) is not floored one short by rounding.
    k = int(capacity_gbps / peak_gbps + 1e-9)
    if k >= n:
        return Uplink(k, 0.0, rho, n * q)
    pmf = peak_pmf(n, q, rho)
    return Uplink(k, min(1.0, sum(pmf[k + 1:])), rho, n * q)

