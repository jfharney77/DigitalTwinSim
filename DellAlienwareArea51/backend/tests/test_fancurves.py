"""DCI-309: fan curves and filling filters, beside the fixed-flow trace.

The catalog item's table is pinned within 2 % where it gives a figure, and
the nested bisection is checked against the quadratic it solves."""

from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient

from twinkit.testing import assert_engine_is_pure

from app import fancurves as fc
from app.engine import AIR_W_PER_CFM_K, FANS, FULL_SPEED_CFM, LAYOUTS, PEAK_HEAT_W, VENT_K, simulate
from app.leveling import LEVELS, leveled
from app.main import app

api = TestClient(app)
CASES = [(s, n, l.id) for s in fc.SPEEDS for n in fc.LOADINGS for l in LAYOUTS]


def test_module_is_pure():
    assert_engine_is_pure(fc)


def test_the_acceptance_figures():
    full = fc.solve_case(1.0, 0)
    assert (full.pressure_pa, full.fan_in_cfm) == (pytest.approx(6.8, rel=0.02), pytest.approx(313, rel=0.02))
    loaded = fc.solve_case(1.0, 6)
    assert (loaded.pressure_pa, loaded.fan_in_cfm) == (pytest.approx(2.5, rel=0.02), pytest.approx(191, rel=0.02))
    quiet = fc.solve_case(0.3, 0)
    assert (quiet.pressure_pa, quiet.fan_in_cfm) == (pytest.approx(0.61, rel=0.02), pytest.approx(94, rel=0.02))


def test_the_rest_of_the_catalog_table():
    def banks(b):
        return [x.cfm for x in b.banks]

    assert banks(fc.solve_case(1.0, 0)) == [pytest.approx(v, rel=0.02) for v in (145, 102, 66)]
    assert banks(fc.solve_case(1.0, 6)) == [pytest.approx(v, rel=0.02) for v in (88, 61, 42)]
    assert fc.solve_case(1.0, 0).exhaust_rise_k == 4.3
    assert fc.solve_case(1.0, 6).exhaust_rise_k == 7.1
    quiet = fc.solve_case(0.3, 6)
    assert (quiet.pressure_pa, quiet.fan_in_cfm) == (pytest.approx(0.23, rel=0.02), pytest.approx(57, rel=0.02))
    # With a 55 CFM rear exhaust fan: 5.5, 1.4 and 0.85 Pa in the catalog.
    # The item does not give that fan a shut-off pressure; at 25 Pa the first
    # comes out at 5.43.
    rear = [fc.solve_case(1.0, n, "add-rear-fan").pressure_pa for n in (0, 6, 10)]
    assert rear == [pytest.approx(5.43, abs=0.01), pytest.approx(1.38, abs=0.01), pytest.approx(0.85, abs=0.01)]
    assert rear == [pytest.approx(v, rel=0.02) for v in (5.5, 1.4, 0.85)]


def test_what_the_trace_says_at_the_same_speeds():
    today = {t.speed_percent: t for t in (fc.today_row(s) for s in fc.SPEEDS)}
    assert (today[100].pressure_pa, today[100].intake_cfm, today[100].exhaust_rise_k) == (16.0, 480, 2.8)
    assert (today[30].pressure_pa, today[30].intake_cfm) == (1.4, 144)
    peak = next(s for s in simulate() if s.phase == "peak")
    assert (today[60].pressure_pa, today[60].intake_cfm, today[60].exhaust_rise_k) == (
        peak.pressure_pa, peak.intake_cfm, peak.exhaust_rise_c)
    assert today[100].intake_cfm == FULL_SPEED_CFM


@pytest.mark.parametrize("speed,loading,layout", CASES)
def test_the_balance_closes(speed, loading, layout):
    b = fc.solve_case(speed, loading, layout)
    assert abs(b.fan_in_cfm + b.unfiltered_in_cfm - b.fan_out_cfm - b.passive_out_cfm) <= 0.5
    assert b.fan_in_cfm == pytest.approx(sum(x.cfm for x in b.banks if x.direction == "in"), abs=0.2)
    assert b.fan_out_cfm == pytest.approx(sum(x.cfm for x in b.banks if x.direction == "out"), abs=0.2)
    assert b.through_cfm == pytest.approx(b.fan_in_cfm + b.unfiltered_in_cfm, abs=0.11)
    assert b.exhaust_rise_k == pytest.approx(PEAK_HEAT_W / (AIR_W_PER_CFM_K * b.through_cfm), rel=0.005, abs=0.06)
    # The rear openings pass what the pressure pushes through them.
    # (Skipped under 0.05 Pa, where the served pressure's three decimals are
    # too coarse to rebuild a flow from.)
    if abs(b.pressure_pa) >= 0.05:
        assert b.passive_out_cfm - b.unfiltered_in_cfm == pytest.approx(
            math.copysign(VENT_K * math.sqrt(abs(b.pressure_pa)), b.pressure_pa), abs=1.5)
    assert all(x.cfm >= 0 and x.filter_drop_pa >= 0 for x in b.banks)


@pytest.mark.parametrize("speed,loading,layout", CASES)
def test_the_sign_of_the_pressure(speed, loading, layout):
    b = fc.solve_case(speed, loading, layout)
    if layout == "flipped":
        assert b.pressure_pa < 0 and not b.positive
        assert b.unfiltered_in_cfm > 0 and b.passive_out_cfm == 0
    else:
        assert b.pressure_pa > 0 and b.positive
        assert b.unfiltered_in_cfm == 0 and b.passive_out_cfm > 0
    if layout == "as-built":
        assert b.fan_out_cfm == 0 and all(x.direction == "in" for x in b.banks)


def test_fan_flow_against_the_quadratic_it_solves():
    """Q = F (1 - (p + R Q^2) / H) is a quadratic in Q; the bisection must
    land on its positive root."""
    for fan in fc.fans_for("as-built"):
        for speed in (1.0, 0.6, 0.3):
            for loading in (1, 3, 10):
                for p in (0.0, 0.2, 2.0):
                    free, head, r = fan.q_free * speed, fan.p_max * speed ** 2, fc.filter_r(fan, loading)
                    a, b, c = free * r / head, 1.0, -free * (1.0 - p / head)
                    root = (-b + math.sqrt(b * b - 4 * a * c)) / (2 * a) if c < 0 else 0.0
                    assert fc.fan_flow(fan, speed, loading, p) == pytest.approx(root, abs=1e-6)
    front = fc.fans_for("as-built")[0]
    assert fc.fan_flow(front, 1.0, 0, 0.0) == pytest.approx(front.q_free)
    assert fc.fan_flow(front, 1.0, 0, front.p_max) == 0.0          # stalled
    assert fc.fan_flow(front, 0.0, 0, 0.0) == 0.0
    # A clean filter drops the stated 10 Pa at the bank's free flow.
    assert fc.filter_r(front, 1) * front.q_free ** 2 == pytest.approx(fc.CLEAN_FILTER_PA)


def test_fan_affinity():
    """With no filter, flow scales with speed and pressure with its square."""
    full, half = fc.solve_case(1.0, 0), fc.solve_case(0.5, 0)
    assert half.fan_in_cfm == pytest.approx(full.fan_in_cfm / 2, abs=0.1)
    assert half.pressure_pa == pytest.approx(full.pressure_pa / 4, abs=0.01)
    assert fc.solve_case(0.0, 3).fan_in_cfm == 0.0


def test_a_filling_filter_costs_cooling_before_it_costs_pressure():
    rows = [fc.solve_case(1.0, n) for n in fc.LOADINGS]
    flows = [r.fan_in_cfm for r in rows]
    rises = [r.exhaust_rise_k for r in rows]
    pressures = [r.pressure_pa for r in rows]
    assert flows == sorted(flows, reverse=True)
    assert rises == sorted(rises)
    assert pressures == sorted(pressures, reverse=True) and pressures[-1] > 0
    # Clean to heavily loaded: the exhaust rise goes up by 3.5 K while the
    # case is still 1.8 Pa above the room.
    assert (rows[1].exhaust_rise_k, rows[-1].exhaust_rise_k, rows[-1].pressure_pa) == (4.9, 8.4, pytest.approx(1.82, abs=0.01))
    # The rear fan lowers the pressure and adds a little through-flow.
    for n in fc.LOADINGS:
        built, rear = fc.solve_case(1.0, n), fc.solve_case(1.0, n, "add-rear-fan")
        assert 0 < rear.pressure_pa < built.pressure_pa
        assert rear.through_cfm > built.through_cfm


def test_the_intro_quotes_the_clean_filter_figures():
    clean = fc.solve_case(1.0, 1)
    assert (round(clean.pressure_pa, 1), round(clean.fan_in_cfm)) == (5.2, 274)
    for level in LEVELS:
        text = leveled(fc.fan_curve_response(), level).intro
        assert "274" in text and "480" in text
        assert "estimate" in text or "guess" in text


def test_the_served_answer():
    r = api.get("/api/fancurves")
    assert r.status_code == 200
    body = r.json()
    assert len(body["asBuilt"]) == len(fc.SPEEDS) * len(fc.LOADINGS)
    assert len(body["layouts"]) == len(LAYOUTS) * len(fc.LOADINGS)
    assert [c["loading"] for c in body["curves"]] == list(fc.LOADINGS)
    assert {a["label"].split(":")[0] for a in body["assumptions"]} >= {f.name for f in FANS}
    # Each drawn curve falls as pressure rises and passes through its
    # operating point, which lies on the vent's curve.
    for curve in body["curves"]:
        flows = [p["cfm"] for p in curve["points"]]
        assert flows == sorted(flows, reverse=True)
        op = curve["operating"]
        assert op["cfm"] == pytest.approx(VENT_K * math.sqrt(op["pressurePa"]), abs=0.5)
    texts = {api.get(f"/api/fancurves?level={n}").json()["intro"] for n in LEVELS}
    assert len(texts) == len(LEVELS)
    assert api.get("/api/fancurves?level=9").status_code == 422


def test_the_trace_is_untouched():
    """The new answer sits beside the trace: its figures are still the
    fixed-flow ones."""
    peak = next(s for s in api.get("/api/airflow").json()["trace"] if s["phase"] == "peak")
    assert (peak["intakeCfm"], peak["pressurePa"], peak["exhaustRiseC"]) == (288, 5.8, 4.7)
