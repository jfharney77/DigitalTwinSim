"""The battery planner: one charge, two drain rates (TI-019)."""

from __future__ import annotations

import json
from itertools import permutations
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import battery
from app.battery import Block, charge_used, day_plan, trace_day_hours
from app.engine import simulate
from app.leveling import LEVELS
from app.main import app
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)

#: The cases the frontend's mirror of the sum is held to.
CASES = [(3, 3), (2, 5), (8, 0), (0, 5), (3, 4), (0, 0), (8, 8), (1.25, 2.5), (6, 1.25)]
FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "battery_fixture.json"


def test_module_is_pure():
    assert_engine_is_pure(battery)


def test_the_two_ratings_drain_one_battery():
    assert charge_used(8, 0) == 1
    assert charge_used(0, 5) == 1
    assert charge_used(3, 3) == 0.975
    assert charge_used(2, 5) == 1.25


def test_an_hour_of_calls_costs_1_6_hours_of_music():
    assert charge_used(0, 1) == pytest.approx(charge_used(1.6, 0))


def test_a_fourth_hour_of_calls_does_not_fit():
    assert day_plan([Block("media", 3), Block("call", 3)]).stop is None
    stop = day_plan([Block("media", 3), Block("call", 4)]).stop
    assert stop is not None and stop.kind == "call"


def test_the_plan_names_the_block_in_which_the_charge_runs_out():
    plan = day_plan([Block("media", 2), Block("call", 5)])
    assert (plan.stop.index, plan.stop.kind) == (1, "call")
    assert plan.stop.hours_into_block == pytest.approx(3.75)
    assert plan.charge_after == (0.75, 0.0)


def test_using_exactly_one_charge_does_not_stop():
    assert day_plan([Block("media", 4), Block("call", 2.5)]).stop is None


def test_order_of_media_and_call_blocks_does_not_change_the_final_charge():
    for total in ([1, 2, 0.5], [6, 4, 3]):
        blocks = [Block("media", total[0]), Block("call", total[1]), Block("media", total[2])]
        ends = {day_plan(list(p)).charge_after[-1] for p in permutations(blocks)}
        assert max(ends) - min(ends) < 1e-8, ends


def test_a_case_spell_gives_back_no_more_than_one_quick_charge():
    def after(case_h: float) -> float:
        return day_plan([Block("media", 4), Block("case", case_h)]).charge_after[-1]

    assert after(5 / 60) == 0.625
    assert after(2.5 / 60) == 0.5625
    assert after(3) == 0.625  # longer is capped
    assert day_plan([Block("case", 1)]).charge_after == (1.0,)  # never above full


def test_idle_costs_nothing_and_a_case_block_can_restart_a_stopped_day():
    plan = day_plan([Block("call", 6), Block("idle", 2), Block("case", 0.5), Block("media", 0.5)])
    assert plan.stop.index == 0
    assert plan.charge_after == (0.0, 0.0, 0.125, 0.0625)


def test_bad_input_is_refused():
    with pytest.raises(ValueError):
        charge_used(-1, 0)
    with pytest.raises(ValueError):
        day_plan([Block("gaming", 1)])
    assert client.get("/api/battery?media_h=-1").status_code == 422
    assert client.get("/api/battery?call_h=25").status_code == 422


def test_the_traces_own_day_is_about_25_minutes_of_music_and_10_of_call():
    media_h, call_h = trace_day_hours(simulate())
    assert media_h * 60 == pytest.approx(25, abs=0.2)
    assert call_h * 60 == pytest.approx(10, abs=0.2)
    assert charge_used(media_h, call_h) < 0.1


def test_the_endpoint_counts_quick_charges_and_presets():
    r = client.get("/api/battery?media_h=2&call_h=5").json()
    assert (r["chargeUsed"], r["overflow"], r["fits"], r["quickChargesNeeded"]) == (1.25, 0.25, False, 2)
    assert r["stop"]["kind"] == "call"
    assert {p["id"]: p["chargeUsed"] for p in r["presets"]}["meetings"] == 1.25
    even = client.get("/api/battery").json()
    assert (even["mediaH"], even["callH"], even["chargeUsed"], even["stop"]) == (3, 3, 0.975, None)


def test_every_level_says_linear_drain_is_the_twins():
    for level in LEVELS:
        text = client.get(f"/api/battery?level={level}").json()["assumption"].lower()
        assert "twin" in text, level
        assert any(w in text for w in ("linear", "steady")), level


def _fixture() -> list[dict]:
    rows = []
    for media_h, call_h in CASES:
        r = client.get(f"/api/battery?media_h={media_h}&call_h={call_h}").json()
        rows.append({k: r[k] for k in (
            "mediaH", "callH", "mediaShare", "callShare", "chargeUsed",
            "chargeLeft", "overflow", "fits", "stop", "quickChargesNeeded")})
    return rows


def test_the_frontend_fixture_matches_the_module():
    """The static build cannot answer arbitrary hours, so the panel does the
    sum in ``frontend/src/batteryPlan.ts``; this fixture holds it to Python."""
    assert json.loads(FIXTURE.read_text()) == _fixture(), (
        "regenerate with: python -c 'import json, tests.test_battery as t; "
        "t.FIXTURE.write_text(json.dumps(t._fixture(), indent=1) + chr(10))'")
