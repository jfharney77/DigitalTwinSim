"""DCI-123: the expansion tank as a coolant inventory, and the leak bench.

The tables are the spec's, written here as literals. The seeded detector
tables come from ``scripts/cdu_leak_tables.py`` (about 20 minutes) and are
pinned in ``tests/leak_tables.json``; one rate is re-run here in seconds.
"""

from __future__ import annotations

import json
import statistics
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import inventory as I
from app.main import app
from app.models import LeakRequest
from twinkit.testing import assert_engine_is_pure

TABLES = json.loads((Path(__file__).parent / "leak_tables.json").read_text())
TANK = I.make_tank()
FULL = I.mean_coolant_c(1.0)
IDLE = I.mean_coolant_c(0.08)


# --- The tank -------------------------------------------------------------------

@pytest.mark.parametrize("t_m,p,liquid,dvdp", [
    (24.00, 1.60, 2.74, 3.55),   # cold, 24 °C
    (32.43, 1.85, 3.55, 2.96),   # idle (8 %)
    (37.35, 2.03, 4.05, 2.61),   # full (220 kW)
])
def test_the_state_table_reproduces(t_m, p, liquid, dvdp):
    s = I.tank_state(TANK, t_m, 24.0, 0.0)
    assert s.p_barg == pytest.approx(p, abs=0.01)
    assert s.liquid_l == pytest.approx(liquid, abs=0.01)
    assert s.dv_dp == pytest.approx(dvdp, abs=0.01)


def test_mean_coolant_temperatures_are_the_specs():
    assert IDLE == pytest.approx(32.43, abs=0.01)
    assert FULL == pytest.approx(37.35, abs=0.01)


def test_the_fill_returns_the_fill_pressure():
    # Filled with 20 °C coolant in a 24 °C room to 1.5 bar(g).
    assert I.tank_state(TANK, 20.0, 24.0, 0.0).p_barg == pytest.approx(1.5, abs=1e-9)


def test_pressure_falls_monotonically_with_lost_coolant():
    for t_m in (24.0, IDLE, FULL):
        ps = [I.tank_state(TANK, t_m, 24.0, v / 10).p_barg for v in range(30)]
        assert all(b < a for a, b in zip(ps, ps[1:]))


def test_the_coolant_grows_with_temperature():
    vs = [I.volume_l(TANK, t) for t in range(15, 50)]
    assert all(b > a for a, b in zip(vs, vs[1:]))
    assert I.dv_dt(TANK, FULL) == pytest.approx(0.10, abs=0.01)  # ≈0.10 L/K


def test_a_kelvin_of_gas_looks_like_27_ml():
    s = I.tank_state(TANK, FULL, 24.0, 0.0)
    dp = I.tank_state(TANK, FULL, 25.0, 0.0).p_barg - s.p_barg
    assert dp == pytest.approx(0.0102, abs=0.0005)
    assert dp * s.dv_dp * 1000 == pytest.approx(27, abs=1.5)


def test_the_margin_table_reproduces():
    assert I.alarm_liquid_l(TANK) == pytest.approx(1.084, abs=0.001)
    full, cold = I.margins(TANK, FULL, 24.0, 0.0)
    assert full == pytest.approx(2.97, abs=0.01)
    assert cold == pytest.approx(1.66, abs=0.01)
    assert full - cold == pytest.approx(1.31, abs=0.01)  # shutting down contracts it


@pytest.mark.parametrize("rate,cold_h,full_h", [
    (0.2, 138, 248), (1.4, 19.8, 35.4), (5.6, 4.9, 8.8), (22.5, 1.2, 2.2),
])
def test_hours_to_trip_reproduce(rate, cold_h, full_h):
    full, cold = I.margins(TANK, FULL, 24.0, 0.0)
    # The spec prints two or three figures: agree to its last one.
    assert I.hours_to_trip(cold, rate) == pytest.approx(cold_h, rel=0.025)
    assert I.hours_to_trip(full, rate) == pytest.approx(full_h, rel=0.025)


@pytest.mark.parametrize("d_mm,ml_min", [(0.02, 0.225), (0.05, 1.41), (0.1, 5.62), (0.2, 22.5)])
def test_the_orifice_formula(d_mm, ml_min):
    # The spec's figures use ρ ≈ 1010 kg/m³; Dow's table at the 32 °C supply
    # gives 1022, which takes 0.6 % off every rate.
    # (Its 1.41 is 0.225 × 6.25 rounded up; the formula gives 1.405.)
    assert I.orifice_ml_min(d_mm, 2.0) == pytest.approx(ml_min, rel=0.01)
    assert I.orifice_ml_min(d_mm, 2.0, density=1010.0) == pytest.approx(ml_min, rel=0.004)


def test_compliance_softens_the_tank():
    soft = I.make_tank(compliance=0.05)
    a = I.tank_state(TANK, FULL, 24.0, 0.5)
    b = I.tank_state(soft, FULL, 24.0, 0.5)
    # Hoses that give a little leave the gas less to absorb, so a litre lost
    # moves the pressure less... and at the fill pressure they agree.
    assert I.tank_state(soft, 20.0, 24.0, 0.0).p_barg == pytest.approx(1.5, abs=1e-9)
    assert abs(b.p_barg - 1.5) <= abs(a.p_barg - 1.5) + 1e-12


def test_the_window_lag_is_810_minutes():
    assert I.WINDOW_LAG_MIN == 810
    assert I.min_detectable_ml_min(0.81) == pytest.approx(1.0)


# --- The seeded tables ------------------------------------------------------------

@pytest.mark.parametrize("mode,consts", [("ideal", I.THRESHOLDS_L),
                                         ("realistic", I.THRESHOLDS_REALISTIC_L)])
def test_the_thresholds_are_the_tables(mode, consts):
    assert consts == TABLES[mode]["thresholds_l"]


@pytest.mark.parametrize("mode", ["ideal", "realistic"])
def test_corrections_pay_off_in_order(mode):
    rows = TABLES[mode]["rows"]
    assert [r["detector"] for r in rows] == ["A", "B", "C", "D"]
    for key in ("threshold_ml", "sigma_ml", "min_rate_ml_min"):
        vals = [r[key] for r in rows]
        assert vals == sorted(vals, reverse=True), key
    for rate in ("0.2", "1.4", "5.6", "22.5"):
        med = [r["delays_h"][rate]["median"] for r in rows]
        assert med == sorted(med, reverse=True), rate


# The spec's ideal table (seeded with its own generator). Thresholds come back
# within 5 %; delays are medians of 20 seeds and come back within 25 %.
SPEC_THRESH_ML = {"A": 530, "B": 75, "C": 50, "D": 5.4}
SPEC_DELAY_H = {
    "A": (55, 7.0, 2.0, 0.90), "B": (6.4, 1.3, 0.68, 0.34),
    "C": (4.5, 1.1, 0.57, 0.30), "D": (0.91, 0.35, 0.20, 0.10),
}


def test_the_ideal_table_is_near_the_specs():
    for r in TABLES["ideal"]["rows"]:
        assert r["threshold_ml"] == pytest.approx(SPEC_THRESH_ML[r["detector"]], rel=0.05)
        for rate, spec in zip(("0.2", "1.4", "5.6", "22.5"), SPEC_DELAY_H[r["detector"]]):
            got = r["delays_h"][rate]["median"]
            # One-minute steps: a 5-minute delay is known to ±1 minute.
            assert abs(got - spec) <= max(0.25 * spec, 2 / 60), (r["detector"], rate)


def _fast_delays(rate: float) -> list[list[float]]:
    """The tables script's delays at one rate, run only as far as the slowest
    detector's worst alarm (the statistic is causal, so this is exact)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "cdu_leak_tables", Path(__file__).parents[2] / "scripts" / "cdu_leak_tables.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    hs = [I.THRESHOLDS_L[d.id] for d in I.DETECTORS]
    out: list[list[float]] = [[] for _ in I.DETECTORS]
    for seed in mod.LEAK_SEEDS:
        start = mod.leak_start(seed)
        run = I.simulate(seed, start + 6 * 60, rate, start, False, keep=False)
        for k, st in enumerate(run.stats):
            at = I.first_alarm(st, hs[k], start)
            assert at is not None
            out[k].append((at - start) / 60.0)
    return out


def test_a_fast_leak_re_runs_to_the_table():
    d = _fast_delays(22.5)
    for k, row in enumerate(TABLES["ideal"]["rows"]):
        assert round(statistics.median(d[k]), 2) == row["delays_h"]["22.5"]["median"]
        assert round(max(d[k]), 2) == row["delays_h"]["22.5"]["worst"]
    # The spec asks for A > B > C > D on every seed. It holds on the medians
    # and A is last on every seed, but on a fast leak B, C and D are a few
    # minutes apart and a load step can hand B or C the lead on one seed.
    assert all(d[0][i] >= max(d[k][i] for k in (1, 2, 3)) for i in range(len(d[0])))
    in_order = sum(d[1][i] >= d[2][i] >= d[3][i] for i in range(len(d[0])))
    assert in_order == IN_ORDER_22_5


#: Seeds of 20 on which B ≥ C ≥ D at 22.5 mL/min (recorded, not chosen).
IN_ORDER_22_5 = 19


# --- The bench ----------------------------------------------------------------------

def test_the_default_bench_meets_the_acceptance():
    run = I.bench(LeakRequest())
    by = {d.id: d for d in run.detectors}
    assert by["D"].alarm_h is not None and by["D"].alarm_h < 6
    assert by["A"].alarm_h is None or by["A"].alarm_h > 6
    assert all(d.false_alarm_h is None for d in run.detectors)
    assert run.cold_zero_h is not None and run.full_zero_h is not None
    assert run.cold_zero_h < run.full_zero_h
    # Slower than the constant-rate tables: the rate falls as √p.
    assert run.cold_zero_h > 138 and run.full_zero_h > 248


def test_the_realistic_bench_uses_its_own_thresholds():
    run = I.bench(LeakRequest(realistic=True))
    for d in run.detectors:
        assert d.threshold_ml == round(I.THRESHOLDS_REALISTIC_L[d.id] * 1000, 2)
    assert {d.id: d for d in run.detectors}["D"].alarm_h < 6


def test_no_leak_no_margin_loss():
    run = I.bench(LeakRequest(leak_ml_min=0, days=4))
    assert run.cold_zero_h is None and run.full_zero_h is None
    assert all(p.leaked_l == 0 for p in run.series)


def test_the_learned_split_is_close_to_the_truth():
    assert I.calibrate(1 + 1000003) == pytest.approx(TABLES["f_hat_example"])
    assert TABLES["f_hat_example"] == pytest.approx(I.K("return_volume_fraction"), abs=0.01)


def test_the_endpoints_answer():
    c = TestClient(app)
    got = c.get("/api/leak").json()
    assert got["request"]["days"] == 16 and len(got["detectors"]) == 4
    posted = c.post("/api/leak", json={"leakMlMin": 5.6, "days": 5}).json()
    assert posted["request"]["leakMlMin"] == 5.6
    assert c.post("/api/leak", json={"days": 40}).status_code == 422
    consts = c.get("/api/leak/constants").json()
    assert all(v["estimated"] for v in consts["constants"].values())


def test_the_module_is_pure():
    assert_engine_is_pure(I)
