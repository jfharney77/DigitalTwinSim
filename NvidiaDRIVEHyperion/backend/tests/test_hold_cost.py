"""What the command hold costs (DCI-354): three formulas, each checked against
a calculation that does not use it, and the trace left alone."""

from __future__ import annotations

from math import cos, pi, sin

import pytest
from fastapi.testclient import TestClient

import app.holdcost as module
from app.engine import (
    CRUISE_KPH,
    HANDOVER_BUDGET_MS,
    HANDOVER_GAP_MS,
    counterfactuals,
    gap_millimetres,
    simulate,
)
from app.holdcost import (
    CLOTHOID_A_M,
    HEADWAY_S,
    LANE_CHANGE_S,
    NOTE,
    SUMMARY,
    clothoid_jerk,
    headway_lost_mm,
    hold_cost_response,
    hold_cost_table,
    lane_change_peak_jerk,
    lateral_offset_clothoid_mm,
    lateral_offset_jerk_mm,
    speed_mps,
)
from app.leveling import LEVELS, resolve, variant_for
from app.main import app as api
from app.wrongoutput import LANE_MARGIN_MM
from twinkit.testing import assert_engine_is_pure

CLIENT = TestClient(api)
V = 25.0


def _rows(**kw):
    return {r.id: r for r in hold_cost_table(**kw)}


def test_the_module_is_pure():
    assert_engine_is_pure(module)


def test_the_trace_speed_is_25_metres_a_second():
    assert speed_mps(CRUISE_KPH) == V


def test_the_table_at_the_hold_and_at_the_budget():
    """The spec's eight figures, to the precision it gave them."""
    rows = _rows()
    assert list(rows) == ["straight", "curve-entry", "lane-change", "lead-brakes"]
    assert (rows["straight"].error_mm, rows["straight"].at_budget_mm) == (0, 0)
    assert rows["curve-entry"].error_mm == 0.072
    assert rows["curve-entry"].at_budget_mm == 0.333
    assert round(rows["lane-change"].error_mm, 2) == 0.62
    assert round(rows["lane-change"].at_budget_mm, 2) == 2.88
    assert (rows["lead-brakes"].error_mm, rows["lead-brakes"].at_budget_mm) == (3000, 5000)
    assert [r.error_kind for r in rows.values()] == ["lateral"] * 3 + ["headway"]


def test_the_shares_are_of_the_lane_margin_and_of_the_gap():
    rows = _rows()
    assert rows["lane-change"].of_mm == LANE_MARGIN_MM == 800
    assert rows["lead-brakes"].of_mm == 50_000 == round(V * HEADWAY_S * 1000)
    assert rows["lead-brakes"].share == 0.06
    assert rows["lead-brakes"].share_at_budget == 0.1
    # The worst steering case at the full budget is under half a percent of
    # the room beside the car.
    assert rows["lane-change"].share_at_budget < 0.005


@pytest.mark.parametrize("hold_ms", [1, 60, 120, 200, 333, 1000])
@pytest.mark.parametrize("speed_kph", [36, 90, 130])
def test_the_headway_row_is_the_twins_own_gap_on_every_hold(speed_kph, hold_ms):
    lost = headway_lost_mm(speed_mps(speed_kph), hold_ms)
    assert abs(lost - gap_millimetres(speed_kph, hold_ms)) <= 1
    row = _rows(speed_kph=speed_kph, hold_ms=hold_ms)["lead-brakes"]
    assert row.error_mm == lost


def test_the_headway_row_is_exactly_the_trace_s_three_metres():
    assert headway_lost_mm(V, HANDOVER_GAP_MS) == gap_millimetres(CRUISE_KPH, HANDOVER_GAP_MS) == 3000
    fault = next(s for s in simulate() if s.phase == "fault")
    assert fault.handover_gap_metres * 1000 == _rows()["lead-brakes"].error_mm


@pytest.mark.parametrize("decel", [2.0, 4.0, 8.0])
@pytest.mark.parametrize("hold_ms", [HANDOVER_GAP_MS, HANDOVER_BUDGET_MS])
def test_equal_braking_after_a_delay_loses_v_t_whatever_the_braking(decel, hold_ms):
    """Stepped in time, not from the formula: the lead brakes at t = 0, the
    car holds its speed for the hold and then brakes as hard. The gap never
    grows back, and what it has lost at the end is v t."""
    dt = 0.0005
    tau = hold_ms / 1000
    lead_x = ego_x = 0.0
    lead_v = ego_v = V
    t = 0.0
    least = 0.0
    while lead_v > 0 or ego_v > 0:
        lead_new = max(0.0, lead_v - decel * dt)
        ego_new = ego_v if t < tau - 1e-12 else max(0.0, ego_v - decel * dt)
        lead_x += (lead_v + lead_new) / 2 * dt
        ego_x += (ego_v + ego_new) / 2 * dt
        lead_v, ego_v = lead_new, ego_new
        t += dt
        least = min(least, lead_x - ego_x)
    lost_mm = (ego_x - lead_x) * 1000
    assert lost_mm == pytest.approx(headway_lost_mm(V, hold_ms), rel=2e-3)
    assert -least * 1000 == pytest.approx(lost_mm, rel=1e-9)  # worst at the stop


@pytest.mark.parametrize("hold_ms", [HANDOVER_GAP_MS, HANDOVER_BUDGET_MS])
def test_the_clothoid_formula_against_the_curve_itself(hold_ms):
    """Walk the clothoid by its definition (heading = s^2 / 2A^2) and measure
    how far it has left the straight line the held car is on."""
    steps = 20_000
    length = V * hold_ms / 1000
    ds = length / steps
    y = 0.0
    for i in range(steps):
        s = (i + 0.5) * ds
        y += sin(s * s / (2 * CLOTHOID_A_M**2)) * ds
    assert y * 1000 == pytest.approx(
        lateral_offset_clothoid_mm(V, hold_ms, CLOTHOID_A_M), rel=1e-6
    )


@pytest.mark.parametrize("hold_ms", [HANDOVER_GAP_MS, HANDOVER_BUDGET_MS])
def test_the_lane_change_formula_against_the_planned_path(hold_ms):
    """The plan is y = W (t/T - sin(2 pi t/T) / 2 pi). At T/2 its sideways
    acceleration is zero, so a held car goes on at the sideways speed it has.
    The cubic is the leading term of the difference: within 1%, and above it."""
    w, big_t = 3.5, float(LANE_CHANGE_S)
    plan = lambda t: w * (t / big_t - sin(2 * pi * t / big_t) / (2 * pi))  # noqa: E731
    rate = lambda t: w / big_t * (1 - cos(2 * pi * t / big_t))  # noqa: E731
    tau = hold_ms / 1000
    held = plan(big_t / 2) + rate(big_t / 2) * tau
    exact_mm = (held - plan(big_t / 2 + tau)) * 1000
    cubic_mm = lateral_offset_jerk_mm(lane_change_peak_jerk(w, big_t), hold_ms)
    assert exact_mm > 0
    assert cubic_mm == pytest.approx(exact_mm, rel=0.01)
    assert cubic_mm >= exact_mm


def test_peak_jerk_and_the_curve_s_jerk():
    assert lane_change_peak_jerk(3.5, 4) == pytest.approx(2.159, abs=5e-4)
    assert clothoid_jerk(V, CLOTHOID_A_M) == 0.25


def test_sideways_error_grows_with_the_cube_and_headway_with_the_hold():
    one, two = _rows(hold_ms=100), _rows(hold_ms=200)
    assert two["lane-change"].error_mm == pytest.approx(8 * one["lane-change"].error_mm, rel=2e-3)
    assert two["lead-brakes"].error_mm == 2 * one["lead-brakes"].error_mm


def test_the_prose_quotes_the_table():
    rows = _rows()
    standard = SUMMARY
    assert f"{rows['curve-entry'].error_mm:.2f} mm" in standard
    assert f"{rows['lane-change'].error_mm:.2f} mm" in standard
    assert "3.0 m of a 50 m gap" in standard and "0.12 s of headway" in standard
    assert f"{HANDOVER_GAP_MS} ms" in standard
    for level in (1, 2, 4, 5):
        text = resolve(SUMMARY, level)
        assert text != standard and "stimate" in text
    assert "3 metres" in variant_for(SUMMARY, 1)
    assert len(variant_for(SUMMARY, 1)) > len(variant_for(SUMMARY, 5))
    assert "NVIDIA" in NOTE


def test_every_other_row_says_it_is_an_estimate():
    for row in hold_cost_table()[1:]:
        assert row.assumption.startswith("Estimate"), row.id


def test_the_route_serves_it_at_every_level_and_the_trace_is_untouched():
    before = CLIENT.get("/api/drive").content
    for level in LEVELS:
        r = CLIENT.get(f"/api/holdcost?level={level}")
        assert r.status_code == 200
        body = r.json()
        assert [row["id"] for row in body["rows"]] == [
            "straight", "curve-entry", "lane-change", "lead-brakes",
        ]
        assert body["holdMs"] == 120 and body["budgetMs"] == 200
        assert body["rows"][3]["errorMm"] == 3000
        assert body["summary"] == resolve(SUMMARY, level)
    assert CLIENT.get("/api/drive").content == before
    assert "holdCost" not in CLIENT.get("/api/drive").json()


def test_the_contrast_is_the_trace_s_cold_standby():
    body = hold_cost_response()
    assert body.contrast.value == "500 m of road"
    assert any("20 s, about 500 m" in s.value for s in counterfactuals())
