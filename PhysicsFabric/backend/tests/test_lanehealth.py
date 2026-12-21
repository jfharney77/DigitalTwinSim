"""DCI-348: which optic will take a link down, read from its laser.

``app/lanehealth.py`` reads seven synthetic lanes with ``twinkit.laserlife``.
The simulations behind its catch rates live in
``tools/fabric_laser_tables.py``, which imports nothing from this app or from
twinkit; the figures the report serves are compared with a fresh run of the
tool here, and the two implementations are compared window by window in
``twinkit/tests/test_laserlife.py``.
"""

from __future__ import annotations

import importlib.util
import itertools
import math
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import lanehealth as lh
from app.constants import CONSTANTS
from app.engine import simulate
from app.linkreport import REPORT as LINK_REPORT
from app.main import app
from app.models import Scenario
from twinkit import laserlife
from twinkit.testing import assert_engine_is_pure

SCRIPT = Path(__file__).resolve().parents[3] / "tools" / "fabric_laser_tables.py"
_spec = importlib.util.spec_from_file_location("fabric_laser_tables", SCRIPT)
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)

LASER_CONSTANTS = (
    "ea_laser_ev", "t_ref_c", "apc_headroom", "m_gradual", "t0_laser_k", "rapid_window_days",
    "rapid_z", "rapid_k", "rapid_fail_rise", "margin_db_per_optical_db",
    "sudden_failure_per_year", "maintenance_window_days", "wear_watch_rise", "lane_trend_z",
    "p_swap_threshold",
)

BY_ID = {lane.id: lane for lane in lh.REPORT.lanes}


def test_the_module_is_pure():
    assert_engine_is_pure(lh, also_ban=("random",))


def test_every_laser_constant_is_sourced_or_an_estimate_with_a_reason():
    for name in LASER_CONSTANTS:
        c = CONSTANTS[name]
        assert c.source.strip() and c.blurb.strip(), name
        if not c.estimated:
            assert "http" in c.source or "modeling choice" in c.source, name
        else:
            assert "estimate" in c.source.lower(), name
    # The nine the catalog spec names are all there.
    for name in ("ea_laser_ev", "t_ref_c", "apc_headroom", "m_gradual", "t0_laser_k",
                 "rapid_window_days", "rapid_z", "rapid_k", "p_swap_threshold"):
        assert name in CONSTANTS
    assert CONSTANTS["p_swap_threshold"].value == pytest.approx(lh.REPORT.swap.p_threshold)
    assert lh.REPORT.swap.job_cost_usd == pytest.approx(1066.67)


# --- The localization table, every combination -------------------------------------

BIAS = ("flat", "up", "curving", "pinned")
TREND = ("flat", "down", "up")


def test_no_verdict_contradicts_the_physics_on_any_of_the_108_patterns():
    seen = set()
    for bias, tx, rx, mu in itertools.product(BIAS, TREND, TREND, TREND):
        cause = lh.classify(bias, tx, rx, mu)
        seen.add(cause)
        # A bias that is rising, bending or pinned is never path loss and
        # never the receiver, whatever the light does.
        if bias != "flat":
            assert cause not in ("path_loss", "receiver", "healthy")
        # A flat bias is never a reason to swap this optic.
        if bias == "flat":
            assert cause not in lh.SWAP_CAUSES and cause != "wearing"
        # Transmit power cannot fall while the far end sees the same light.
        if tx == "down" and rx != "down":
            assert cause == "unexplained"
        # Under power control the light falls only once the bias is pinned
        # (or a rapid failure is in its last days).
        if tx == "down" and bias in ("flat", "up"):
            assert cause == "unexplained"
        # Nothing here explains light or margin going up.
        if "up" in (tx, rx, mu):
            assert cause == "unexplained"
        if cause == "healthy":
            assert (bias, tx, rx, mu) == ("flat", "flat", "flat", "flat")
        if cause == "path_loss":
            assert (bias, tx, rx) == ("flat", "flat", "down")
        if cause == "receiver":
            assert (bias, tx, rx, mu) == ("flat", "flat", "flat", "down")
        if cause == "past_headroom":
            assert bias == "pinned" and tx == "down" and rx == "down"
        # Whatever the probabilities, only two causes can lead to a swap.
        for p_w, p_f in itertools.product((None, 0.0, 0.5, 1.0), repeat=2):
            action = lh.decide(cause, p_w, p_f, 0.1726)
            if action == "swap_next_window":
                assert cause in lh.SWAP_CAUSES
            if cause == "path_loss":
                assert action == "clean"
            if cause == "healthy":
                assert action == "none"
    assert seen == {"healthy", "wearing", "rapid", "past_headroom", "path_loss", "receiver", "unexplained"}


def test_the_two_acceptance_sentences():
    # Rising bias and flat light is never path loss.
    for bias, mu in itertools.product(("up", "curving", "pinned"), TREND):
        for rx in TREND:
            assert lh.classify(bias, "flat", rx, mu) != "path_loss"
    # Flat bias and falling far-end power is never told to swap its optic.
    for tx, mu in itertools.product(TREND, TREND):
        cause = lh.classify("flat", tx, "down", mu)
        for p in (None, 0.0, 1.0):
            assert lh.decide(cause, p, p, 0.1726) not in ("swap_next_window",)
            assert lh.decide(cause, p, p, 0.1726) in ("clean", "watch")


def test_the_served_table_is_the_table_the_classifier_reads():
    assert [(r.bias, r.tx, r.rx, r.margin, r.cause) for r in lh.REPORT.rules] == list(lh.RULES)


# --- The seven lanes -------------------------------------------------------------------

EXPECTED = {
    "healthy": ("healthy", "none"),
    "wearing": ("wearing", "watch"),
    "rapid": ("rapid", "swap_next_window"),
    "past-headroom": ("past_headroom", "watch"),
    "path-loss": ("path_loss", "clean"),
    "receiver": ("receiver", "watch"),
    "two-things": ("unexplained", "watch"),
}


def test_each_lane_gets_the_verdict_its_readings_were_made_for():
    assert {k: (v.verdict.cause, v.verdict.action) for k, v in BY_ID.items()} == EXPECTED
    for lane in lh.REPORT.lanes:
        assert len(lane.bias_trace_pct) == lh.RECORD_DAYS
        assert 2 <= len(lane.verdict.evidence) <= 3
        t = lane.trends
        assert lh.classify(t.bias, t.tx, t.rx, t.margin) == lane.verdict.cause


def test_the_reading_recovers_what_the_generator_put_in():
    k = {name: c.value for name, c in CONSTANTS.items()}
    for spec in lh.LANES:
        got = BY_ID[spec.id]
        # The thermal coefficient, from the lane's own first 14 days.
        assert got.fit.t0_eff_k == pytest.approx(k["t0_laser_k"], rel=0.05)
        # The corrected daily reading is steadier than the 0.5 % the detector
        # table assumes.
        assert 0.001 < got.fit.sigma_corr < 0.005
        truth = k["apc_headroom"] * math.sqrt((spec.age0_days + lh.RECORD_DAYS) / spec.ceiling_days)
        if spec.rapid_onset_day is None:
            assert got.fit.headroom_used * k["apc_headroom"] == pytest.approx(truth, abs=0.012)
    # Wear: the exponent comes back near the square root it was made with.
    assert BY_ID["wearing"].fit.m_fitted and BY_ID["wearing"].fit.m_exp == pytest.approx(0.5, abs=0.05)
    assert BY_ID["wearing"].fit.p_ceiling_30d < 0.001
    # Rapid: the laser was made to fail 80 days after an onset on day 118.
    rapid = BY_ID["rapid"]
    true_left = 118.0 + 80.0 - (lh.RECORD_DAYS - 1)
    assert rapid.verdict.days_to_fail == pytest.approx(true_left, abs=4.0)
    assert rapid.fit.curvature_z > CONSTANTS["rapid_z"].value
    assert rapid.trends.tx == rapid.trends.rx == rapid.trends.margin == "flat"
    assert rapid.verdict.p_fail_before_window < CONSTANTS["p_swap_threshold"].value \
        < rapid.verdict.p_fail_before_following
    # Past headroom: the light lost matches the wear law, at both ends.
    spec = next(s for s in lh.LANES if s.id == "past-headroom")
    past = BY_ID["past-headroom"]
    d0 = 0.5 * math.sqrt(spec.age0_days / spec.ceiling_days)
    d1 = 0.5 * math.sqrt((spec.age0_days + lh.RECORD_DAYS) / spec.ceiling_days)
    lost = laserlife.optical_loss_db(d1) - laserlife.optical_loss_db(d0)
    assert -past.trends.tx_change_db == pytest.approx(lost, abs=0.01)
    assert -past.trends.rx_change_db == pytest.approx(lost, abs=0.015)
    assert -past.trends.margin_change_db == pytest.approx(2.0 * lost, abs=0.02)
    assert past.fit.headroom_used > 1.0 and past.fit.p_ceiling_30d == 1.0 and not past.fit.m_fitted
    # It is slow: over a year to the drain line, so nothing forces the swap.
    assert past.verdict.days_to_fail > 365
    # Path loss falls at DCI-033's worked rate, 0.05 dB of margin a day.
    path = BY_ID["path-loss"]
    assert -path.trends.margin_change_db / -path.trends.rx_change_db == pytest.approx(2.0, abs=0.15)
    assert path.trends.bias == "flat" and path.trends.tx == "flat"


def test_the_past_headroom_slope_comes_out_of_the_wear_law_not_the_forecast():
    laws = {row.exponent: row for row in lh.REPORT.wear_laws}
    assert laws[0.5].ceiling_multiple_for_1db == 3.16 and laws[1.0].ceiling_multiple_for_1db == 1.78
    assert laws[0.5].margin_slope_db_per_day == pytest.approx(-0.000793, abs=5e-7)
    assert laws[0.5].margin_slope_db_per_day == pytest.approx(
        tool.slope_after_ceiling(5 * 365.25), abs=5e-7)
    assert laws[1.0].margin_slope_db_per_day == pytest.approx(
        tool.slope_after_ceiling(5 * 365.25, m=1.0), abs=5e-7)
    # DCI-033's worked forecast is 63 times faster (the spec says 60).
    assert LINK_REPORT.forecast.slope_db_per_day == -0.05
    assert laws[0.5].forecast_times_faster == 63 and laws[1.0].forecast_times_faster == 32
    assert [(p.temp_c, p.factor) for p in lh.REPORT.acceleration] == [
        (40.0, 0.63), (50.0, 1.0), (55.0, 1.24), (60.0, 1.54), (65.0, 1.89), (70.0, 2.31)]


# --- The pinned simulation figures against a fresh run of the tool ---------------------------

def test_the_detector_and_fleet_figures_served_are_the_tool_s():
    rows = {(r["window"], r["z"], r["k"], round(100 * r["sigma"], 1)): r for r in tool.rapid_table()}
    assert len(rows) == len(lh.DETECTOR_TABLE)
    for w, z, k, sigma, caught, missed, p10, p50, p90, alarms in lh.DETECTOR_TABLE:
        r = rows[(w, z, k, sigma)]
        assert (r["caught"], r["missed"], round(r["p10"]), round(r["p50"]), round(r["p90"]),
                r["false_alarms"]) == (caught, missed, p10, p50, p90, alarms)
    default = [r for r in lh.REPORT.detector if r.is_default and r.sigma_pct == 0.5]
    assert len(default) == 1
    print(f"\ndefault rule at sigma 0.5 %: caught {default[0].caught}/{default[0].lanes}, median warning "
          f"{default[0].warning_p50_days:.0f} d, {default[0].false_per_1000_lane_years} false alarms "
          "per 1,000 lane-years")
    assert default[0].caught / default[0].lanes >= 0.65
    assert default[0].warning_p50_days >= 20 and default[0].false_per_1000_lane_years <= 2.5
    fleet = tool.fleet()
    assert len(fleet) == lh.FLEET_LANES
    for age, past, soon, hot in lh.FLEET_TABLE:
        c = tool.fleet_counts(fleet, age)
        assert (c["past"], c["soon"], c["past_hot"]) == (past, soon, hot)
    assert lh.REPORT.fleet[0].sudden_next_30d == pytest.approx(3.36, abs=0.005)


# --- Prose ------------------------------------------------------------------------------------

client = TestClient(app)


def test_every_level_says_sudden_failures_are_not_predicted_and_at_what_rate():
    seen = set()
    for level in (1, 2, 3, 4, 5):
        body = client.get(f"/api/lanehealth?level={level}").json()
        note = body["suddenNote"]
        assert "0.5%" in note and "not predicted" in note.replace("can see those coming", "not predicted")
        assert "estimate" in note.lower() or "guess" in note
        seen.add(note)
        assert "63" in body["forecastNote"]
        assert "265" in body["detectorNote"]
        assert "assumed" in body["detectorNote"] or "made-up" in body["detectorNote"]
        for lane in body["lanes"]:
            assert lane["verdict"]["explanation"].strip()
    assert len(seen) == 5
    one = client.get("/api/lanehealth?level=1").json()
    five = client.get("/api/lanehealth?level=5").json()
    for a, b in zip(one["lanes"], five["lanes"]):
        assert len(a["verdict"]["explanation"]) > len(b["verdict"]["explanation"])
        assert a["fit"] == b["fit"] and a["trends"] == b["trends"]      # numbers do not move with the level


def test_the_route_is_deterministic_and_leaves_the_trace_alone():
    assert client.get("/api/lanehealth").json() == client.get("/api/lanehealth?level=3").json()
    assert lh.build().model_dump() == lh.REPORT.model_dump()
    assert client.get("/api/lanehealth?level=9").status_code == 422
    # The engine does not read the laser constants: a run is the same with
    # every one of them doubled.
    before = simulate(Scenario())
    saved = {name: CONSTANTS[name] for name in LASER_CONSTANTS}
    try:
        for name in LASER_CONSTANTS:
            CONSTANTS[name] = saved[name].model_copy(update={"value": saved[name].value * 2})
        after = simulate(Scenario())
    finally:
        CONSTANTS.update(saved)
    assert [s.model_dump() for s in before[0]] == [s.model_dump() for s in after[0]]


def test_the_hash_noise_is_standard_normal_enough():
    xs = [lh._gauss(3480, i) for i in range(20000)]
    mean = sum(xs) / len(xs)
    var = sum((x - mean) ** 2 for x in xs) / len(xs)
    assert abs(mean) < 0.03 and var == pytest.approx(1.0, abs=0.03)
    assert lh._gauss(3480, 7) == lh._gauss(3480, 7) != lh._gauss(3481, 7)


# --- Sensitivity (the catalog spec's step 6) -----------------------------------------------------

INTEGER = ("rapid_window_days", "rapid_k", "maintenance_window_days")

# Every estimated laser constant moved by -50 %, -20 %, +20 % and +50 %, one
# at a time: the lanes whose verdict changes. Nothing else flips.
FLIPS = {
    ("rapid_window_days", 0.5): {"rapid": ("wearing", "watch")},
    ("rapid_window_days", 0.8): {"rapid": ("wearing", "watch")},
    ("rapid_z", 0.5): {"healthy": ("rapid", "watch")},
    ("rapid_z", 1.5): {"rapid": ("wearing", "watch")},
    ("rapid_fail_rise", 0.5): {"rapid": ("wearing", "watch")},
    ("maintenance_window_days", 0.5): {"rapid": ("rapid", "watch")},
    ("maintenance_window_days", 1.5): {"rapid": ("rapid", "drain_now")},
}


def test_which_verdicts_flip_when_an_estimate_moves():
    found = {}
    for name in LASER_CONSTANTS:
        for factor in (0.5, 0.8, 1.2, 1.5):
            value = CONSTANTS[name].value * factor
            if name in INTEGER:
                value = round(value)
            report = lh.build({name: value})
            flips = {lane.id: (lane.verdict.cause, lane.verdict.action) for lane in report.lanes
                     if (lane.verdict.cause, lane.verdict.action) != EXPECTED[lane.id]}
            if flips:
                found[(name, factor)] = flips
    print()
    for key, flips in found.items():
        print(f"{key[0]} x {key[1]}: {flips}")
    assert found == FLIPS
    # The sweep registered no prose and left the served report as it was.
    assert lh.build().model_dump() == lh.REPORT.model_dump()
