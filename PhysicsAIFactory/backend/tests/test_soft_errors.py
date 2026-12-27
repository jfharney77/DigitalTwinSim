"""DCI-073: soft errors by site altitude and ECC coverage (app/ser.py).

The spec's tables recomputed, the limiting cases, the Los Alamos cross-check
kept out of the altitude constant, the engine behind its switch, and the
guided scenario's narration pinned to the report. With the switch off every
trace is unchanged (the golden digests and test_clock_cap pin that).
"""

from __future__ import annotations

import math

import pytest

from app import ser
from app.engine import simulate, soft_error_report
from app.main import _run
from app.models import FactoryConfig, Scenario, SiteEnv, SoftErrorBlock, VerifyPolicy
from app.presets import FACTORY, FRONTIER_LLM, GUIDED_SCENARIOS
from twinkit.testing import assert_engine_is_pure

N = 576
P_SPEC_H = 29.08 / 60.0       # the spec's checkpoint period: 29 min + 4.8 s
C_H = 30.0 / 3600.0


def test_ser_is_pure():
    assert_engine_is_pure(ser)


@pytest.mark.parametrize("alt,d,falt", [
    (0, 1033, 1.00), (320, 994, 1.34), (1609, 851, 4.01), (2125, 798, 5.99), (3094, 706, 12.04),
])
def test_altitude_table(alt, d, falt):
    assert round(ser.depth_g_cm2(alt)) == d
    assert round(ser.f_alt(alt), 2) == falt


def test_flux_is_monotone_and_one_at_sea_level():
    assert ser.f_alt(0) == 1.0
    xs = [ser.f_alt(h) for h in range(0, 4501, 250)]
    assert xs == sorted(xs)
    assert ser.flux(0) == 13.0


def test_los_alamos_gap_is_latitude_not_altitude():
    """arXiv:2212.07770: 26.4 n/cm2/h (> 50 MeV) at Los Alamos, 2,125 m,
    against 3.7 at sea-level Guangzhou: a ratio of 7.1. Altitude alone gives
    5.99; the rest is Guangzhou's lower geomagnetic latitude, which F_geo
    carries. Fitting L to this pair would give about 120 g/cm2 and wrongly
    fold latitude into altitude; the model keeps 131.3."""
    measured = 26.4 / 3.7
    assert round(measured, 1) == 7.1
    assert round(ser.f_alt(2125), 2) == 5.99
    fitted_L = (1033 - ser.depth_g_cm2(2125)) / math.log(measured)
    assert 119 < fitted_L < 121
    assert ser.ATTENUATION_G_CM2 == 131.3
    geo = measured / ser.f_alt(2125)
    assert ser.flux(2125, geomag=geo) / ser.flux(0) == pytest.approx(measured)


@pytest.mark.parametrize("alt,raw,due,sdc,due_every,sdc_every", [
    (0, 56360, 121.8, 113.5, 14251, 15291),
    (320, 75618, 163.5, 152.3, 10622, 11397),
    (1609, 226139, 488.8, 455.6, 3552, 3811),
    (2125, 337631, 729.8, 680.2, 2379, 2553),
    (3094, 678817, 1467.3, 1367.5, 1183, 1270),
])
def test_rates_table(alt, raw, due, sdc, due_every, sdc_every):
    r = ser.structure_rates(ser.ILLUSTRATIVE_GPU, alt)
    assert round(r.raw_fit) == raw
    assert round(r.due_fit, 1) == due
    assert round(r.sdc_fit, 1) == sdc
    d, s = ser.cluster_rates(r, N, 0.0)
    assert round(1 / d) == due_every and round(1 / s) == sdc_every


def test_silent_tail_is_the_unprotected_logic():
    r = ser.structure_rates(ser.ILLUSTRATIVE_GPU[2:], 0)
    total = ser.structure_rates(ser.ILLUSTRATIVE_GPU, 0)
    assert r.sdc_fit / total.sdc_fit > 0.85
    assert sum(s.mbit for s in ser.ILLUSTRATIVE_GPU[2:]) / sum(s.mbit for s in ser.ILLUSTRATIVE_GPU) < 1e-4


def test_due_barely_moves_the_checkpoint_interval():
    m_hw = 50000 / N
    t = 4.8 / 3600
    assert round(ser.interval_min(t, m_hw), 2) == 28.79
    for alt, m, i in ((0, 86.3, 28.70), (2125, 83.7, 28.27)):
        d, _ = ser.cluster_rates(ser.structure_rates(ser.ILLUSTRATIVE_GPU, alt), N, 0.0)
        mt = ser.m_total(m_hw, d)
        assert round(mt, 1) == m and round(ser.interval_min(t, mt), 2) == i


@pytest.mark.parametrize("alt,q,v,k,kw,waste,keep", [
    (0, 0.60, 12.4, 26, 12.6, 0.135, 8),
    (0, 0.95, 15.6, 32, 15.5, 0.107, 3),
    (1609, 0.60, 6.2, 13, 6.3, 0.270, 8),
    (1609, 0.95, 7.8, 16, 7.8, 0.215, 3),
    (2125, 0.60, 5.1, 10, 4.8, 0.330, 8),
    (3094, 0.60, 3.6, 7, 3.4, 0.468, 8),
])
def test_verification_table(alt, q, v, k, kw, waste, keep):
    _, lam = ser.cluster_rates(ser.structure_rates(ser.ILLUSTRATIVE_GPU, alt), N, 0.5)
    opt = ser.verify_optimum(P_SPEC_H, C_H, lam, q)
    assert round(opt["v_star_h"], 1) == v
    assert opt["k_star"] == k and round(k * P_SPEC_H, 1) == kw
    assert round(100 * opt["waste"], 3) == waste
    assert ser.retention(q) == keep


def test_k_star_is_the_brute_force_minimum_and_waste_is_convex():
    _, lam = ser.cluster_rates(ser.structure_rates(ser.ILLUSTRATIVE_GPU, 1609), N, 0.5)
    ws = [ser.sdc_waste(kk * P_SPEC_H, C_H, lam, 0.6) for kk in range(1, 200)]
    assert ws.index(min(ws)) + 1 == ser.verify_optimum(P_SPEC_H, C_H, lam, 0.6)["k_star"]
    diffs = [b - a for a, b in zip(ws, ws[1:])]
    assert all(b >= a - 1e-15 for a, b in zip(diffs, diffs[1:]))


def test_limiting_cases():
    _, lam = ser.cluster_rates(ser.structure_rates(ser.ILLUSTRATIVE_GPU, 0), N, 0.5)
    # No silent corruption: verify as rarely as the range allows.
    assert ser.verify_optimum(P_SPEC_H, C_H, 0.0, 0.6)["k_star"] == 10000
    # Free checks: verify at every checkpoint.
    assert ser.verify_optimum(P_SPEC_H, 0.0, lam, 0.6)["k_star"] == 1
    # A blind check: unbounded waste.
    assert ser.sdc_waste(10.0, C_H, lam, 0.0) == math.inf
    # Doubling the flux divides V* by sqrt 2.
    v1 = ser.verify_optimum(P_SPEC_H, C_H, lam, 0.6)["v_star_h"]
    v2 = ser.verify_optimum(P_SPEC_H, C_H, 2 * lam, 0.6)["v_star_h"]
    assert v1 / v2 == pytest.approx(math.sqrt(2))


def test_detection_table():
    assert ser.q_from_table("replica-hash", 0.0, 0.3) == 0.0
    assert ser.q_from_table("replica-hash", 0.6, 0.1) == 0.6
    assert ser.q_from_table("loss-spike", 0.6, 0.1) == 0.1
    assert ser.q_from_table("both", 0.6, 0.1) == pytest.approx(1 - 0.4 * 0.9)
    assert ser.q_from_table("replay", 0.0, 0.0) == 1.0
    assert ser.retention(0.6) == 8 and ser.retention(0.95) == 3


def _cfg(**kw) -> FactoryConfig:
    return FACTORY.model_copy(update={"soft_errors": SoftErrorBlock(enabled=True, **kw)})


def test_switch_off_is_absent_and_on_shows_the_panel():
    off = _run(Scenario(config=FACTORY, job=FRONTIER_LLM, duration_h=200))
    dumped = off.model_dump(by_alias=True)
    assert "softErrors" not in dumped and "sdcEvents" not in dumped["summary"]
    assert "softErrors" not in FACTORY.model_dump(by_alias=True)
    sc = Scenario(config=_cfg(site=SiteEnv(altitude_m=1609)), job=FRONTIER_LLM, duration_h=200)
    assert FactoryConfig.model_validate(sc.config.model_dump(by_alias=True)) == sc.config
    on = _run(sc)
    assert on.soft_errors is not None and on.soft_errors.f_alt == pytest.approx(4.01, abs=0.005)


def test_denver_halves_the_verification_window():
    sea = soft_error_report(Scenario(config=_cfg(), job=FRONTIER_LLM))
    den = soft_error_report(Scenario(config=_cfg(site=SiteEnv(altitude_m=1609)), job=FRONTIER_LLM))
    assert round(sea.f_alt, 2) == 1.00 and round(den.f_alt, 2) == 4.01
    assert sea.v_star_h / den.v_star_h == pytest.approx(2.0, rel=0.03)
    assert abs(sea.interval_with_due_min - den.interval_with_due_min) < 0.5


def test_replica_hash_is_blind_to_pre_reduction_corruption():
    r = soft_error_report(Scenario(config=_cfg(post_reduction_share=0.0), job=FRONTIER_LLM))
    assert r.q == 0 and r.detector_blind and "cannot find" in r.note
    assert r.v_star_h is None and r.escape_prob == 1.0


def _busy(**kw) -> Scenario:
    """A factory and site where silent corruption lands inside a run."""
    cfg = FACTORY.model_copy(update={
        "compute": FACTORY.compute.model_copy(update={"racks": 40}),
        "facility": FACTORY.facility.model_copy(update={"mw_budget": 20.0}),
        "soft_errors": SoftErrorBlock(enabled=True, site=SiteEnv(altitude_m=3094),
                                      benign_fraction=0.0, **kw),
    })
    return Scenario(config=cfg, job=FRONTIER_LLM, duration_h=2000)


def test_engine_finds_and_rolls_back_silent_corruption():
    sc = _busy(verify=VerifyPolicy(every_k_checkpoints=4))
    _, log, sm = simulate(sc)
    assert sm.sdc_events >= 1
    assert sm.sdc_detected + sm.sdc_escaped == sm.sdc_events
    assert any("Verification found silent corruption" in e.message for e in log)
    plain = sc.model_copy(update={"config": sc.config.model_copy(update={
        "soft_errors": sc.config.soft_errors.model_copy(update={"benign_fraction": 1.0})})})
    assert simulate(plain)[2].tokens_total_b > sm.tokens_total_b


def test_engine_reports_a_blind_check():
    _, log, sm = simulate(_busy(post_reduction_share=0.0))
    assert sm.sdc_events >= 1 and sm.sdc_escaped == sm.sdc_events and sm.sdc_detected == 0
    assert any("cannot find it" in e.message for e in log)


def test_denver_narration_is_the_report():
    g = {x.id: x for x in GUIDED_SCENARIOS}["soft-errors-denver"]
    r = soft_error_report(g.scenario)
    sea = soft_error_report(g.scenario.model_copy(update={"config": g.scenario.config.model_copy(
        update={"soft_errors": g.scenario.config.soft_errors.model_copy(update={"site": SiteEnv()})})}))
    assert (round(r.f_alt, 2), round(r.m_total_h, 1), r.interval_with_due_min) == (4.01, 84.7, 28.44)
    assert (round(sea.m_total_h, 1), sea.interval_with_due_min) == (86.3, 28.7)
    assert (r.v_star_h, r.k_star, sea.v_star_h, sea.k_star, r.keep_needed, r.q) == (6.17, 6, 12.37, 12, 8, 0.6)
    text = g.narration[0]
    for quote in ("4.01", "86.3", "84.7", "28.70", "28.44", "6.17", "12.37", "k* = 6"):
        assert quote in text, quote
    assert g.scenario.config.soft_errors.verify.every_k_checkpoints == r.k_star
    assert r.keep_ok
