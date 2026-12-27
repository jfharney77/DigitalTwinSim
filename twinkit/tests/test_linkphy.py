"""DCI-033: ``twinkit.linkphy``, the chain from SNR margin to goodput,
checked against the spec's worked table, limiting cases, an independent hand calculation, and a seeded
Monte Carlo draw of codewords (the randomness lives here, never in the app).
Moved from PhysicsFabric/backend/tests with the module in December 2026."""

from __future__ import annotations

import math
import random

import pytest

import twinkit.linkphy as linkphy
from twinkit.linkphy import (
    KP4,
    burst_check,
    codeword_failure_probability,
    correction_pmf,
    days_to_drain,
    detect_step,
    estimate_margin,
    lane_state,
    link_health,
    margin_for_flr,
    pam_ber,
    snr_threshold_db,
    symbol_error_probability,
    theil_sen,
)
from twinkit.testing import assert_engine_is_pure


def sig(x: float, digits: int) -> float:
    return float(f"{x:.{digits}g}")


def test_module_is_pure():
    assert_engine_is_pure(linkphy)


def test_threshold_snr():
    """BER 2.4e-4 for Gray-coded PAM4 is at 17.66 dB, and the formula gives
    the threshold back."""
    thr = snr_threshold_db()
    assert round(thr, 2) == 17.66
    assert pam_ber(thr) == pytest.approx(2.4e-4, rel=1e-9)


def test_hand_calculation_at_threshold():
    """Independent of the module's helpers: p_s = 1 - (1 - 2.4e-4)^10, the
    mean of Binomial(544, p_s), and the tail from exact integer binomials."""
    p_s = 1 - (1 - 2.4e-4) ** 10
    assert symbol_error_probability(2.4e-4) == pytest.approx(p_s, rel=1e-12)
    assert round(544 * p_s, 3) == 1.304
    tail = sum(math.comb(544, i) * p_s ** i * (1 - p_s) ** (544 - i) for i in range(16, 80))
    assert codeword_failure_probability(p_s) == pytest.approx(tail, rel=1e-9)
    assert link_health(0.0).flr == pytest.approx(1 - (1 - tail) ** 7, rel=1e-6)


# Margin, BER, mean corrected, P_cw, FLR, goodput go-back-N, selective: the
# table in DCI-033, to the digits it prints.
SPEC_TABLE = [
    (2.0, 6.5e-6, 0.035, 2e-37, 1e-36, 1.0000, 1.0000),
    (1.0, 4.8e-5, 0.261, 1e-23, 1e-22, 1.0000, 1.0000),
    (0.5, 1.1e-4, 0.609, 8e-18, 6e-17, 1.0000, 1.0000),
    (0.0, 2.4e-4, 1.304, 8e-13, 6e-12, 1.0000, 1.0000),
    (-0.5, 4.8e-4, 2.582, 1e-8, 1e-7, 1.0000, 1.0000),
    (-1.0, 8.8e-4, 4.763, 4e-5, 2.5e-4, 0.9705, 0.9998),
    (-1.25, 1.2e-3, 6.315, 8e-4, 5.6e-3, 0.5925, 0.9944),
    (-1.5, 1.5e-3, 8.249, 1e-2, 6.9e-2, 0.0988, 0.9310),
]


@pytest.mark.parametrize("row", SPEC_TABLE, ids=lambda r: f"{r[0]:+.2f}dB")
def test_spec_table(row):
    margin, ber, mean, p_cw, flr, gbn, sr = row
    h = link_health(margin, window_frames=122.0)
    assert sig(h.pre_fec_ber, 2) == ber
    assert round(h.mean_corrected_per_cw, 3) == mean
    assert sig(h.p_cw_fail, 1) == p_cw
    assert sig(h.flr, 2 if flr in (2.5e-4, 5.6e-3, 6.9e-2) else 1) == flr
    assert round(h.goodput_gbn, 4) == gbn
    assert round(h.goodput_sr, 4) == sr
    assert h.codewords_per_frame == 7


def test_crossing_margins():
    crossings = {1e-12: 0.08, 1e-9: -0.25, 1e-6: -0.64, 1e-3: -1.11}
    for flr, margin in crossings.items():
        assert round(margin_for_flr(flr), 2) == margin
    width = margin_for_flr(1e-12) - margin_for_flr(1e-3)
    assert 1.15 < width < 1.25, "the cliff: nine decades in about 1.2 dB"


def test_histogram_at_plus_one_db():
    """Codewords per second per lane in each correction bin, as the spec
    lists them."""
    h = link_health(1.0)
    assert sig(h.codewords_per_s, 3) == 1.95e7
    want = {0: 1.5e7, 1: 3.9e6, 2: 5.1e5, 3: 4.4e4, 4: 2.9e3, 5: 149, 6: 6.4,
            8: 7.6e-3, 10: 5.6e-6, 15: 1.7e-14, 16: 2.7e-16}
    for k, v in want.items():
        assert sig(h.hist_per_s[k], 2 if k != 5 else 3) == v, k
    assert sum(h.hist_per_s) == pytest.approx(h.codewords_per_s, rel=1e-12)
    # A healthy lane corrects about five million symbols a second.
    assert sig(h.corrected_symbols_per_s, 2) == 5.1e6


def test_monotone_and_limits():
    margins = [m / 20 for m in range(-60, 61)]
    hs = [link_health(m) for m in margins]
    for a, b in zip(hs, hs[1:]):
        assert b.pre_fec_ber < a.pre_fec_ber
        assert b.p_cw_fail <= a.p_cw_fail
        assert b.flr <= a.flr
        assert b.goodput_gbn >= a.goodput_gbn and b.goodput_sr >= a.goodput_sr
    assert hs[0].flr > 0.999 and hs[0].goodput_gbn < 1e-3     # -3 dB: dead
    assert hs[-1].flr < 1e-40 and hs[-1].goodput_gbn == 1.0    # +3 dB: perfect
    assert codeword_failure_probability(0.0) == 0.0
    assert codeword_failure_probability(1.0) == 1.0
    for p in (1e-4, 1e-3, 1e-2, 0.2):
        assert sum(correction_pmf(p)) == pytest.approx(1.0, abs=1e-12)
    # No window: go-back-N is selective repeat.
    assert link_health(-1.25, window_frames=0).goodput_gbn == link_health(-1.25).goodput_sr


def _draw_histogram(rng: random.Random, p_s: float, codewords: int) -> list[int]:
    """Codewords with independent symbol errors, by inverse-CDF sampling of
    the per-codeword count (exact binomial pmf, built here from math.comb)."""
    pmf = [math.comb(544, i) * p_s ** i * (1 - p_s) ** (544 - i) for i in range(60)]
    cdf, acc = [], 0.0
    for v in pmf:
        acc += v
        cdf.append(acc)
    hist = [0] * 17
    for _ in range(codewords):
        u = rng.random()
        k = next((i for i, c in enumerate(cdf) if u <= c), 59)
        hist[min(k, 16)] += 1
    return hist


@pytest.mark.parametrize("margin", [1.5, 1.0, 0.3, -0.4])
def test_estimate_margin_recovers_the_truth(margin):
    rng = random.Random(33)
    truth = link_health(margin)
    hist = _draw_histogram(rng, truth.p_symbol, 400_000)
    est, ratio = estimate_margin(hist)
    assert abs(est - margin) < 0.01
    _, flagged = burst_check(hist)
    assert not flagged, f"independent errors flagged as bursty (ratio {ratio})"


def test_monte_carlo_agrees_with_the_closed_form_tail():
    """Where failures are common enough to count: at -1.5 dB about 1% of
    codewords fail."""
    rng = random.Random(7)
    truth = link_health(-1.5)
    hist = _draw_histogram(rng, truth.p_symbol, 300_000)
    assert hist[16] / 300_000 == pytest.approx(truth.p_cw_fail, rel=0.06)


def test_bursty_histogram_is_flagged():
    """Same mean, fatter tail: one codeword in two thousand takes a burst of
    ten symbol errors, and the other errors are thinned to keep the mean. The
    mean-based margin barely moves; the burst check does."""
    rng = random.Random(33)
    truth = link_health(1.0)
    n = 400_000
    burst_rate, burst_len = 1 / 2000, 10
    base = (truth.p_symbol * 544 - burst_rate * burst_len) / 544
    hist = _draw_histogram(rng, base, n)
    moved = 0
    for _ in range(int(n * burst_rate)):
        hist[0] -= 1
        hist[burst_len] += 1
        moved += 1
    est, ratio = estimate_margin(hist)
    assert abs(est - 1.0) < 0.05, "the mean still says +1 dB"
    ratio, flagged = burst_check(hist)
    assert flagged and ratio > 100
    assert lane_state(est, bursty=flagged) == "drain"


def test_empty_tail_never_flags():
    assert burst_check([1000] + [0] * 16) == (1.0, False)
    assert estimate_margin([1000] + [0] * 16)[0] == math.inf
    with pytest.raises(ValueError):
        estimate_margin([0] * 17)


def test_theil_sen_ignores_outliers():
    rng = random.Random(5)
    ts = [float(i) for i in range(60)]
    ys = [2.0 - 0.05 * t + rng.gauss(0, 0.01) for t in ts]
    for i in (7, 23, 41, 55):
        ys[i] += 3.0
    assert theil_sen(ts, ys) == pytest.approx(-0.05, abs=0.002)
    assert theil_sen([0, 1, 2], [1, 1, 1]) == 0.0
    with pytest.raises(ValueError):
        theil_sen([1.0], [1.0])


def test_days_to_drain_on_the_thirty_day_example():
    """A connector contaminating at 0.05 dB per day from +1.5 dB reaches the
    0 dB drain line in 30 days, and the 0.1% gray band about 22 days later.
    Hourly samples with a daily temperature swing, read on day 10."""
    samples = [
        (h / 24, 1.5 - 0.05 * h / 24 + 0.03 * math.sin(2 * math.pi * h / 24))
        for h in range(240)
    ]
    days = days_to_drain(samples)
    assert days == pytest.approx(30 - 239 / 24, abs=0.3)
    assert detect_step(samples) is None
    gray = days_to_drain(samples, mu_drain=margin_for_flr(1e-3))
    assert gray - days == pytest.approx(22.1, abs=0.3)
    assert lane_state(samples[-1][1], days=days) == "watch"
    # A rising margin has no drain date; one already below the line has zero.
    assert days_to_drain([(0, 1.0), (1, 1.1), (2, 1.2)]) is None
    assert days_to_drain([(0, -0.2), (1, -0.3), (2, -0.4)]) == 0.0


def test_a_step_is_reported_as_a_step():
    samples = [
        (h / 24, 1.5 + 0.03 * math.sin(2 * math.pi * h / 24) - (0.6 if h > 100 else 0.0))
        for h in range(240)
    ]
    step = detect_step(samples)
    assert step is not None
    index, size = step
    assert index == 101 and size == pytest.approx(-0.6, abs=0.05)
    # One wild reading is not a step.
    spike = [(float(i), 1.0 + (2.0 if i == 30 else 0.0)) for i in range(60)]
    assert detect_step(spike) is None


def test_policy_states():
    assert lane_state(1.0) == "healthy"
    assert lane_state(0.5) == "watch" and lane_state(0.2) == "watch"
    assert lane_state(0.0) == "drain" and lane_state(-1.0) == "drain"
    assert lane_state(1.0, days=12.0) == "watch"
    assert lane_state(1.0, days=45.0) == "healthy"
    assert lane_state(1.5, bursty=True) == "drain"
    assert KP4.t == 15 and KP4.payload_bits == 5140


# --- 200 Gb/s lanes (IEEE P802.3dj), added 2026-12-26 ------------------------

from twinkit.linkphy import (  # noqa: E402
    LANE_100G,
    LANE_200G,
    LANE_200G_INNER,
    LANE_CLASSES,
    P8023DJ_SOURCES,
    lanes_per_port,
    margin_from_symbol_error_probability,
)


def test_the_100g_lane_is_still_the_default():
    """Opt-in only: every new field defaults to the 100 Gb/s lane as it was,
    and a call that names no lane gets exactly that lane's answer."""
    assert LANE_100G == linkphy.LanePhy()
    assert LANE_100G.rs_rate_gbps == LANE_100G.line_rate_gbps == 106.25
    assert LANE_100G.rs_ber_thr == LANE_100G.ber_thr == 2.4e-4
    assert link_health(0.3) == link_health(0.3, LANE_100G)
    h = link_health(-0.4)
    assert h.line_ber == h.pre_fec_ber


def test_200g_lane_rates_from_the_task_force():
    """106.25 GBd PAM4 RS-only (Mode_FECo, copper, backplane) and 113.4375 GBd
    with the Hamming(128,120) inner code (Mode_FECi): 2 bits a symbol."""
    assert LANE_200G.line_rate_gbps == 106.25 * 2
    assert LANE_200G_INNER.line_rate_gbps == 113.4375 * 2
    # Inner code rate 120/128 and the pad (384 bits per 3,264 inner codewords
    # in the March 2023 baseline) take 226.875 back to the RS stream's 212.5.
    inner = 212.5 * 128 / 120 * (3264 * 128 + 384) / (3264 * 128)
    assert inner == pytest.approx(LANE_200G_INNER.line_rate_gbps, rel=1e-12)
    assert LANE_200G_INNER.rs_rate_gbps == 212.5
    assert set(LANE_CLASSES) == {"100g", "200g", "200g-inner"}
    assert all(u.startswith("https://www.ieee802.org/3/dj/") for u in P8023DJ_SOURCES)


def test_200g_rs_only_lane_has_the_same_cliff_at_twice_the_codewords():
    """The cliff lives in margin, not in lane rate: per-codeword odds, frame
    loss and goodput match the 100 Gb/s lane; every per-second count doubles."""
    for m in (2.0, 1.0, 0.0, -1.0, -1.25, -1.5):
        a, b = link_health(m, LANE_100G), link_health(m, LANE_200G)
        assert b.p_cw_fail == a.p_cw_fail and b.flr == a.flr
        assert b.goodput_gbn == a.goodput_gbn
        assert b.codewords_per_s == pytest.approx(2 * a.codewords_per_s, rel=1e-15)
        assert b.corrected_symbols_per_s == pytest.approx(2 * a.corrected_symbols_per_s, rel=1e-12)
    assert sig(link_health(1.0, LANE_200G).codewords_per_s, 3) == 3.91e7
    assert [round(margin_for_flr(f, LANE_200G), 2) for f in (1e-12, 1e-9, 1e-6, 1e-3)] == [
        0.08, -0.25, -0.64, -1.11]


def test_inner_code_lane_threshold_and_handover():
    """At zero margin the line runs at the concatenated threshold 4.85e-3 and
    the RS decoder sees its own 2.4e-4. On this model the inner code buys
    about 2.76 dB of SNR (17.66 -> 14.90 dB)."""
    thr = snr_threshold_db(LANE_200G_INNER)
    assert pam_ber(thr) == pytest.approx(4.85e-3, rel=1e-9)
    assert round(thr, 2) == 14.90
    assert round(snr_threshold_db(LANE_200G) - thr, 2) == 2.76
    h = link_health(0.0, LANE_200G_INNER)
    assert h.line_ber == pytest.approx(4.85e-3, rel=1e-9)
    assert h.pre_fec_ber == pytest.approx(2.4e-4, rel=1e-9)
    # Threshold-only model: past the inner decoder the lane is an RS-only
    # 200G lane at the same margin.
    for m in (1.0, -0.5, -1.25):
        assert link_health(m, LANE_200G_INNER).flr == link_health(m, LANE_200G).flr
        assert link_health(m, LANE_200G_INNER).line_ber > link_health(m, LANE_200G).line_ber


@pytest.mark.parametrize("lane", [LANE_200G, LANE_200G_INNER], ids=["200g", "200g-inner"])
@pytest.mark.parametrize("margin", [1.2, 0.4, -0.3])
def test_estimate_margin_on_200g_lanes(lane, margin):
    """The histogram the switch's RS decoder reports gives the margin back on
    either 200 Gb/s class (on the inner-code lane, against the RS decoder's
    own threshold)."""
    h = link_health(margin, lane)
    est, ratio = estimate_margin([c * 60 for c in h.hist_per_s], lane)
    assert est == pytest.approx(margin, abs=1e-6)
    assert margin_from_symbol_error_probability(h.p_symbol, lane) == pytest.approx(margin, abs=1e-9)


def test_lanes_per_port():
    assert lanes_per_port(800, LANE_100G) == 8
    assert lanes_per_port(800, LANE_200G) == 4
    assert lanes_per_port(1600, LANE_200G_INNER) == 8
    assert lanes_per_port(200, LANE_200G) == 1


def test_second_implementation_agrees_on_every_lane_class():
    """``tools/linkphy_lanes_check.py`` imports nothing from twinkit: Newton
    instead of bisection, exact Decimal binomials instead of lgamma, and a
    seeded PAM4 simulation of the threshold BER itself."""
    import importlib.util
    from pathlib import Path

    script = Path(__file__).resolve().parents[2] / "tools" / "linkphy_lanes_check.py"
    spec = importlib.util.spec_from_file_location("linkphy_lanes_check", script)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    other = mod.table()
    for key, lane in LANE_CLASSES.items():
        o = other[key]
        assert o["snr_threshold_db"] == pytest.approx(snr_threshold_db(lane), abs=1e-9)
        h = link_health(1.5, lane)
        n = lanes_per_port(800, lane)
        assert o["lanes_800g"] == n
        assert o["codewords_per_s"] == pytest.approx(h.codewords_per_s, rel=1e-12)
        assert o["port_corrected_at_1p5"] == pytest.approx(n * h.corrected_symbols_per_s, rel=1e-9)
        assert o["flr_at_minus_1p25"] == pytest.approx(link_health(-1.25, lane).flr, rel=1e-6)
        for m in (0.5, 0.0, -0.5, -1.0, -1.5):
            assert mod.flr(key, m) == pytest.approx(link_health(m, lane).flr, rel=1e-6)
        assert o["crossing_1e-12"] == pytest.approx(margin_for_flr(1e-12, lane), abs=1e-6)
        assert o["crossing_1e-3"] == pytest.approx(margin_for_flr(1e-3, lane), abs=1e-6)
        # 400,000 simulated symbols: within 15% of the formula's threshold.
        assert o["simulated_ber_at_threshold"] == pytest.approx(lane.ber_thr, rel=0.15)
