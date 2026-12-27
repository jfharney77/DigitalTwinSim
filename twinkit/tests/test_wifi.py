"""twinkit.wifi (DCI-338): the rate table against the published one, the MAC
arithmetic, Bianchi's fixed point against an event-driven simulator of the
backoff process, the exact cell mean against enumeration and against seeded
layouts, and the uplink tail."""

from __future__ import annotations

import itertools
import math
from dataclasses import replace

import pytest

from twinkit import wifi as w

R5, R6, MAC = w.RADIO_5, w.RADIO_6, w.DEFAULT_MAC


# --- PHY --------------------------------------------------------------------

#: Mb/s per stream at 0.8 us guard interval as the Wi-Fi 6 and Wi-Fi 7
#: Wikipedia tables print them (read 2026-12-19), 160 MHz, MCS 0 to 13.
PUBLISHED_160 = [72, 144, 216, 288, 432, 576, 649, 721, 865, 961, 1081, 1201, 1297, 1441]
PUBLISHED_320 = {12: 2594, 13: 2882}


def test_the_rate_table_is_the_published_one():
    one = replace(R5, streams=1)
    for mcs, published in enumerate(PUBLISHED_160):
        assert round(w.phy_rate_mbps(mcs, one)) == published
    for mcs, published in PUBLISHED_320.items():
        assert round(w.phy_rate_mbps(mcs, replace(R6, streams=1))) == published
    # 320 MHz carries exactly twice the data subcarriers of 160 MHz.
    assert w.phy_rate_mbps(7, R6) == 2 * w.phy_rate_mbps(7, R5)
    assert w.phy_rate_mbps(13, R5) == pytest.approx(2882.35, abs=0.01)


@pytest.mark.parametrize("d,mcs5,mcs6", [
    (2, 13, 12), (5, 9, 7), (8, 7, 6), (12, 5, 4), (15, 4, 3), (25, 1, 0),
])
def test_mcs_by_distance(d, mcs5, mcs6):
    assert (w.mcs_for(d, R5), w.mcs_for(d, R6)) == (mcs5, mcs6)


def test_snr_at_two_metres():
    assert w.snr_db(2, R5) == pytest.approx(47.2, abs=0.05)
    assert w.snr_db(2, R6) == pytest.approx(42.7, abs=0.05)
    assert w.snr_db(0.3, R5) == w.snr_db(1, R5)  # held inside 1 m
    assert w.mcs_for(40, R6) is None


def test_the_ring_edges_are_where_the_mcs_changes():
    for radio in (R5, R6):
        for mcs in range(14):
            edge = w.mcs_edge_m(mcs, radio)
            if edge <= 1:
                continue
            assert w.mcs_for(edge * 0.999, radio) >= mcs
            assert (w.mcs_for(edge * 1.001, radio) or -1) < mcs
        cut = w.rings(60, radio)
        assert sum(r.share for r in cut) == pytest.approx(1)
        assert cut[-1].mcs is None and cut[0].inner_m == 0
        assert all(a.outer_m == b.inner_m for a, b in zip(cut, cut[1:]))


# --- MAC --------------------------------------------------------------------

def test_one_transmission():
    fast = w.link(w.phy_rate_mbps(13, R5))
    assert fast.mpdus == 256
    assert w.tx_time_us(w.phy_rate_mbps(13, R5)) == pytest.approx(1240.1, abs=0.05)
    assert fast.goodput_mbps == pytest.approx(2349.4, abs=0.05)
    assert fast.efficiency == pytest.approx(0.815, abs=0.0005)
    assert w.link(w.phy_rate_mbps(7, R5)).efficiency == pytest.approx(0.886, abs=0.0005)
    slow = w.link(w.phy_rate_mbps(0, R5))
    # The catalog spec says 64 frames; 5.484 ms at 144.1 Mb/s holds 63.98, so 63.
    assert slow.mpdus == 63 and 5.484e3 * w.phy_rate_mbps(0, R5) / (1544 * 8) == pytest.approx(63.98, abs=0.005)
    assert slow.efficiency == pytest.approx(0.935, abs=0.0005)
    assert MAC.aifs_us == 43 and MAC.mean_backoff_us == 67.5


def test_the_window_is_the_main_sensitivity():
    rate = w.phy_rate_mbps(13, R6)
    eff = [w.link(rate, replace(MAC, ba_window=k), backoff=False).efficiency for k in (64, 256, 1024)]
    assert eff == pytest.approx([0.476, 0.771, 0.912], abs=0.0005)
    for radio in (R5, R6):
        for mcs in range(14):
            r = w.phy_rate_mbps(mcs, radio)
            by_window = [w.link(r, replace(MAC, ba_window=k)).efficiency for k in (1, 16, 64, 256, 1024)]
            assert by_window == sorted(by_window)


# --- contention -------------------------------------------------------------

@pytest.mark.parametrize("n,p,goodput,share", [
    (1, 0.0, 2349, 0.82), (5, 0.27, 2070, 0.72), (10, 0.38, 1901, 0.66),
    (20, 0.48, 1737, 0.60), (40, 0.57, 1570, 0.54),
])
def test_the_saturation_table(n, p, goodput, share):
    s = w.saturation_goodput(n, w.phy_rate_mbps(13, R5))
    assert s.collision_p == pytest.approx(p, abs=0.005)
    assert s.goodput_mbps == pytest.approx(goodput, abs=0.5)
    # The spec rounds 0.5448 to 0.54 where it rounds 0.815 to 0.82.
    assert s.share_of_phy == pytest.approx(share, abs=0.0051)


def test_the_fixed_point_is_one():
    for n in range(2, 61):
        tau, p = w.bianchi(n)
        assert p == pytest.approx(1 - (1 - tau) ** (n - 1), abs=1e-10)
        assert 0 < tau < 1 and 0 < p < 1
    assert w.bianchi(1) == (2 / 17, 0.0)
    goodputs = [w.saturation_goodput(n, 2000.0).goodput_mbps for n in range(1, 61)]
    assert goodputs == sorted(goodputs, reverse=True)
    ps = [w.bianchi(n)[1] for n in range(1, 61)]
    assert ps == sorted(ps)


def simulate_backoff(n: int, t_us: float, bits: float, mac, busy_events: int, seed: int,
                     freeze: bool = False) -> tuple[float, float]:
    """An event-driven simulation of ``n`` saturated stations' backoff: every
    station holds a counter and a window; idle slots count the counters down;
    a counter at zero transmits; one transmitter is a success (window back to
    the minimum), several are a collision (each window doubles, to the cap).

    Returns (goodput Mb/s, observed collision probability per attempt).

    ``freeze=False`` counts a busy period as one slot for the stations that
    were listening, which is the chain Bianchi analyses. ``freeze=True`` holds
    their counters through it, as 802.11 does."""
    gen = w.Lehmer(seed)
    cap = mac.cw_min * 2 ** mac.doublings
    window = [mac.cw_min] * n
    counter = [int(gen.unit() * mac.cw_min) for _ in range(n)]
    time = delivered = 0.0
    attempts = collided = 0
    for _ in range(busy_events):
        idle = min(counter)
        if idle:
            time += idle * mac.slot_us
            counter = [c - idle for c in counter]
        senders = [i for i, c in enumerate(counter) if c == 0]
        time += t_us
        attempts += len(senders)
        if len(senders) == 1:
            delivered += bits
        else:
            collided += len(senders)
        if not freeze:
            counter = [c - 1 for c in counter]
        for i in senders:
            window[i] = mac.cw_min if len(senders) == 1 else min(cap, window[i] * 2)
            counter[i] = int(gen.unit() * window[i])
    return delivered / time, collided / attempts


RATE = w.phy_rate_mbps(13, R5)


@pytest.mark.parametrize("n", range(1, 41))
def test_bianchi_matches_the_event_simulator(n):
    model = w.saturation_goodput(n, RATE)
    good, p = simulate_backoff(n, w.tx_time_us(RATE), w.tx_bits(RATE), MAC, 12_000, seed=1000 + n)
    assert good == pytest.approx(model.goodput_mbps, rel=0.03)
    assert p == pytest.approx(model.collision_p, abs=0.02)


def test_real_freezing_is_close_to_the_chain_bianchi_analyses():
    """802.11 holds a listener's counter through a busy period; Bianchi's
    chain counts the period as a slot. With a 16-slot minimum window the two
    differ by a few percent, the frozen one higher: recorded, not hidden."""
    for n in (5, 20, 40):
        model = w.saturation_goodput(n, RATE).goodput_mbps
        frozen, _ = simulate_backoff(n, w.tx_time_us(RATE), w.tx_bits(RATE), MAC, 40_000, seed=77 + n, freeze=True)
        assert model < frozen < model * 1.08


# --- scheduling -------------------------------------------------------------

def test_the_slow_client():
    rates = [w.phy_rate_mbps(13, R5)] * 9 + [w.phy_rate_mbps(0, R5)]
    f = w.fairness(rates)
    assert f.frame_mbps == pytest.approx(1634.5, abs=0.05)
    assert f.airtime_mbps == pytest.approx(2127.9, abs=0.05)
    assert 1 - f.frame_mbps / f.airtime_mbps == pytest.approx(0.232, abs=0.0005)
    # A tenth of the clients, a third of the air, under 3% of the bits.
    assert f.slowest_air_share == pytest.approx(0.323, abs=0.0005)
    assert f.slowest_bit_share == pytest.approx(0.0266, abs=0.00005)
    # The catalog spec's 1,693 and 2,243 leave the backoff out and take 64
    # frames for the slow client; without the backoff and with the right 63:
    bare = w.fairness(rates, backoff=False)
    assert bare.frame_mbps == pytest.approx(1700.5, abs=0.05)
    assert bare.airtime_mbps == pytest.approx(2243.2, abs=0.05)


def test_without_aggregation_the_classic_anomaly_returns():
    mac = replace(MAC, ba_window=1)
    rates = [w.phy_rate_mbps(13, R5)] * 9 + [w.phy_rate_mbps(0, R5)]
    f = w.fairness(rates, mac)
    # One frame each a round: everyone gets the same bits, and the round is
    # barely longer for the slow client because overhead dominates a frame.
    assert f.slowest_bit_share == pytest.approx(0.1)
    assert f.frame_mbps < 0.06 * rates[0]
    assert f.airtime_mbps >= f.frame_mbps


def test_airtime_fairness_wins_unless_the_faster_client_talks_longer():
    """The catalog spec's property is "airtime-fair >= per-frame". It holds
    whenever no faster client's transmission is longer than a slower one's
    (Chebyshev's sum inequality), which covers every window-limited client.
    Two time-limited clients can break it, because whole frames do not fill
    5.484 ms equally: never by more than 1% here."""
    gen = w.Lehmer(5)
    broke = 0
    for _ in range(400):
        radio = R5 if gen.unit() < 0.5 else R6
        rates = [w.phy_rate_mbps(int(gen.unit() * 14), radio) for _ in range(1 + int(gen.unit() * 20))]
        mac = replace(MAC, ba_window=(1, 64, 256, 1024)[int(gen.unit() * 4)])
        f = w.fairness(rates, mac)
        by_rate = sorted(set(rates))
        times = [w.tx_time_us(r, mac) for r in by_rate]
        if times == sorted(times, reverse=True):
            assert f.airtime_mbps >= f.frame_mbps * (1 - 1e-12)
        else:
            broke += f.frame_mbps > f.airtime_mbps
            assert f.frame_mbps < f.airtime_mbps * 1.01
    assert broke > 0
    # The worst pair: MCS 0 and MCS 9 at 160 MHz with a 1,024-frame window.
    wide = replace(MAC, ba_window=1024)
    slow, fast = w.phy_rate_mbps(0, R5), w.phy_rate_mbps(9, R5)
    assert (w.mpdus(slow, wide), w.mpdus(fast, wide)) == (63, 853)
    assert w.tx_time_us(fast, wide) > w.tx_time_us(slow, wide)
    f = w.fairness([slow, fast], wide)
    assert f.frame_mbps / f.airtime_mbps - 1 == pytest.approx(0.0064, abs=0.00005)


# --- one cell ---------------------------------------------------------------

def brute_force_frame(cell, radio, mac):
    """Per-frame mean by enumerating every assignment of clients to rings."""
    cut = w.rings(cell.radius_m, radio)
    total = 0.0
    for combo in itertools.product(cut, repeat=cell.clients):
        prob = math.prod(r.share for r in combo)
        live = [r for r in combo if r.mcs is not None]
        if live:
            bits = sum(w.tx_bits(r.rate_mbps, mac) for r in live)
            time = sum(w.tx_time_us(r.rate_mbps, mac) + mac.mean_backoff_us for r in live)
            total += prob * bits / time
    return total


@pytest.mark.parametrize("radius,clients,radio", [(8, 3, R5), (15, 3, R6), (25, 2, R6), (35, 3, R6), (12, 4, R5)])
def test_the_exact_cell_mean_against_enumeration(radius, clients, radio):
    cell = w.Cell(radius, clients)
    exact = w.cell_goodput(cell, radio)
    assert exact.frame_mbps == pytest.approx(brute_force_frame(cell, radio, MAC), rel=1e-7)
    assert exact.airtime_mbps >= exact.frame_mbps


def test_one_client_makes_the_two_schedulers_the_same():
    for radius in (5, 12, 30):
        g = w.cell_goodput(w.Cell(radius, 1), R6)
        assert g.frame_mbps == pytest.approx(g.airtime_mbps, rel=1e-7)


@pytest.mark.parametrize("radius,frame,airtime,airtime_1024", [
    # Mb/s, both radios, 15 clients a radio.
    (8, 4120.1, 4284.3, 4873.4), (12, 3340.7, 3533.3, 3921.6), (15, 2684.4, 2986.4, 3261.4),
])
def test_the_access_point_table(radius, frame, airtime, airtime_1024):
    cell = w.Cell(radius, 15)
    got = [w.cell_goodput(cell, r) for r in w.DUAL_RADIO]
    assert sum(g.frame_mbps for g in got) == pytest.approx(frame, abs=0.06)
    assert sum(g.airtime_mbps for g in got) == pytest.approx(airtime, abs=0.06)
    wide = replace(MAC, ba_window=1024)
    assert sum(w.cell_goodput(cell, r, wide).airtime_mbps for r in w.DUAL_RADIO) == pytest.approx(airtime_1024, abs=0.06)


def test_seeded_layouts_estimate_the_exact_mean():
    for radius in (8, 15, 25):
        cell = w.Cell(radius, 15)
        for radio in w.DUAL_RADIO:
            exact = w.cell_goodput(cell, radio)
            sample = w.cell_sample(cell, radio)
            assert len(sample.frame_mbps) == len(sample.airtime_mbps) == 400 and len(sample.first) == 15
            for values, mean in ((sample.frame_mbps, exact.frame_mbps), (sample.airtime_mbps, exact.airtime_mbps)):
                m = sum(values) / 400
                se = math.sqrt(sum((v - m) ** 2 for v in values) / 399 / 400)
                assert abs(m - mean) < 4 * se
            assert sample == w.cell_sample(cell, radio)  # the seed decides it
            assert sample.first != w.cell_sample(replace(cell, seed=2), radio).first
            assert all(0 <= p.distance_m <= radius for p in sample.first)


def test_a_cell_too_big_to_hold_loses_clients_not_the_model():
    far = w.cell_goodput(w.Cell(60, 2), R6)
    assert 0 < far.p_empty < 1 and far.airtime_mbps > 0
    assert w.cell_goodput(w.Cell(8, 0), R5) == w.CellGoodput(0.0, 0.0, 1.0)


# --- the port and the uplinks ----------------------------------------------

def test_ethernet_goodput():
    assert [round(w.ethernet_ip_goodput_gbps(g), 2) for g in (2.5, 5, 10)] == [2.44, 4.88, 9.75]
    v = w.port_verdict(4284.3, 5)
    assert v.fits and v.headroom_pct == pytest.approx(12.1, abs=0.05)
    assert not w.port_verdict(4284.3, 2.5).fits


@pytest.mark.parametrize("peak,k,tails", [
    (3.1, 32, [3.7e-13, 3.5e-8, 5.3e-5, 6.6e-3]),
    (3.7, 27, [6.2e-9, 4.3e-5, 7.8e-3, 0.16]),
    (4.6, 21, [4.8e-5, 1.5e-2, 0.25, 0.77]),
])
def test_the_uplink_table(peak, k, tails):
    for q, tail in zip((0.2, 0.3, 0.4, 0.5), tails):
        u = w.uplink_overflow(48, peak, q, 100)
        assert u.k_max == k
        assert u.p_overflow == pytest.approx(tail, rel=0.03)
        # The definition, summed directly.
        direct = sum(math.comb(48, j) * q ** j * (1 - q) ** (48 - j) for j in range(k + 1, 49))
        assert u.p_overflow == pytest.approx(direct, rel=1e-9)


def test_the_rear_ports_remove_the_overflow():
    """Four 25 GbE and two 100 GbE are 300 Gb/s. The catalog spec writes
    200 Gb/s for the same ports; at either figure a 3.1 or 3.7 Gb/s peak
    cannot overflow, and at 300 nor can 4.6."""
    for peak in (3.1, 3.7):
        for q in (0.2, 0.5, 1.0):
            assert w.uplink_overflow(48, peak, q, 200).p_overflow == 0.0
    assert 48 * 3.7 < 200 < 48 * 4.6 < 300
    assert w.uplink_overflow(48, 4.6, 1.0, 200).p_overflow == 1.0
    assert w.uplink_overflow(48, 4.6, 1.0, 300).p_overflow == 0.0


def test_peaks_that_move_together_overflow_sooner():
    for q in (0.2, 0.3, 0.4):
        tails = [w.uplink_overflow(48, 3.7, q, 100, rho).p_overflow for rho in (0, 0.05, 0.1, 0.2, 0.4, 0.8)]
        assert tails == sorted(tails) and tails[-1] < q
    for rho in (0, 0.2):
        tails = [w.uplink_overflow(48, 3.7, q / 20, 100, rho).p_overflow for q in range(1, 20)]
        assert tails == sorted(tails)


def test_the_peak_distribution():
    for q in (0.001, 0.2, 0.5, 0.97):
        for rho in (0, 0.01, 0.3, 0.9):
            pmf = w.peak_pmf(48, q, rho)
            assert sum(pmf) == pytest.approx(1, abs=1e-9)
            mean = sum(j * p for j, p in enumerate(pmf))
            var = sum((j - mean) ** 2 * p for j, p in enumerate(pmf))
            assert mean == pytest.approx(48 * q, rel=1e-8)
            # Var = n q (1 - q) (1 + (n - 1) rho): rho is the pairwise correlation.
            assert var == pytest.approx(48 * q * (1 - q) * (1 + 47 * rho), rel=1e-7)
    assert w.peak_pmf(4, 0.0) == [1, 0, 0, 0, 0] and w.peak_pmf(4, 1.0) == [0, 0, 0, 0, 1]
    assert sum(w.peak_pmf(4000, 0.5)) == pytest.approx(1, abs=1e-6)
    with pytest.raises(ValueError):
        w.peak_pmf(48, 0.3, 1.0)
