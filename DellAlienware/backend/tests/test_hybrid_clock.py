"""The hybrid-power clock (TI-006): the rate and countdown follow from batteryW
and the pack, and no served string carries its own fixed percentage."""

from __future__ import annotations

import itertools
import re

import pytest
from fastapi.testclient import TestClient

from app.catalog import PROFILES
from app.engine import (
    HYBRID_FLOOR_PCT,
    SESSION_MIN,
    analyze,
    hybrid_clock,
    hybrid_table,
    simulate,
    whole,
)
from app.main import app
from app.models import Scenario
from app.usecases import USE_CASES

client = TestClient(app)

SWEEP = [
    (p, a, Scenario(profile_id=p.id, adapter_id=a.id, start_battery_pct=start,
                    thermal_mode=mode, workload=load))
    for p in PROFILES.values()
    for a in p.adapters
    for mode, load, start in itertools.product(
        ["quiet", "balanced", "performance", "fullSpeed"],
        ["idle", "gaming", "fullLoad"],
        [0, 15, 21, 30, 80, 100],
    )
]


def _m18(adapter_id: str, start: float, load: str):
    p = PROFILES["m18-r2"]
    a = next(x for x in p.adapters if x.id == adapter_id)
    return p, a, Scenario(profile_id=p.id, adapter_id=a.id, start_battery_pct=start,
                          thermal_mode="fullSpeed", workload=load)


def test_every_hybrid_state_in_the_sweep_states_its_own_rate():
    seen = 0
    for p, a, sc in SWEEP:
        for s in simulate(p, a, sc, session_min=SESSION_MIN):
            if not s.hybrid:
                assert s.drain_pct_per_hour is None and s.minutes_to_floor is None
                continue
            seen += 1
            rate = s.battery_w / p.battery.wh * 100
            assert s.drain_pct_per_hour == pytest.approx(rate, abs=0.1)
            if s.battery_pct <= HYBRID_FLOOR_PCT:
                assert s.minutes_to_floor == 0
            else:
                assert s.minutes_to_floor == pytest.approx(
                    (s.battery_pct - HYBRID_FLOOR_PCT) / rate * 60, abs=0.2
                )
    assert seen > 100


def test_clock_edges():
    p = PROFILES["m18-r2"]
    assert hybrid_clock(p, 0.0, 80) == (None, None)
    assert hybrid_clock(p, 77.0, 20)[1] == 0
    assert hybrid_clock(p, 77.0, 5)[1] == 0
    rate, minutes = hybrid_clock(p, 77.0, 80)
    assert rate == pytest.approx(79.4, abs=0.1)
    assert minutes == pytest.approx(45.4, abs=0.2)


def test_area51_on_usbc_at_full_load_has_about_13_minutes_from_80():
    p = PROFILES["area51-18"]
    sc = Scenario(profile_id=p.id, adapter_id="usbc-100", start_battery_pct=80,
                  thermal_mode="fullSpeed", workload="fullLoad")
    row = next(r for r in hybrid_table(p, sc) if r.adapter_id == "usbc-100")
    assert row.battery_w == 263.0
    assert row.drain_pct_per_hour == pytest.approx(274.0, abs=0.1)
    assert row.minutes_to_floor == pytest.approx(13.1, abs=0.2)


def test_table_agrees_with_the_trace_watts():
    for p, a, sc in SWEEP:
        row = next(r for r in hybrid_table(p, sc) if r.adapter_id == a.id)
        for s in simulate(p, a, sc):
            if s.stage_id == "s9-hybrid":
                assert s.battery_w == row.battery_w


def test_floor_state_appears_only_inside_the_session_and_only_appends():
    appended = 0
    for p, a, sc in SWEEP:
        base = simulate(p, a, sc)
        served = simulate(p, a, sc, session_min=SESSION_MIN)
        assert served[: len(base)] == base
        due = base[-1].hybrid and base[-1].minutes_to_floor <= SESSION_MIN
        assert len(served) == len(base) + (1 if due else 0)
        if due:
            appended += 1
            last = served[-1]
            assert last.stage_id == "s11-hybrid-floor"
            assert not last.hybrid and last.battery_w == 0 and last.charge_w == 0
            assert last.battery_pct <= HYBRID_FLOOR_PCT
            assert last.ac_w == pytest.approx(a.watts, abs=0.2)
            assert last.system_w < base[-1].system_w
    assert appended
    # 14 W from a three-quarters-full pack outlasts the two-hour session.
    p, a, sc = _m18("barrel-280", 30, "gaming")
    assert len(simulate(p, a, sc, session_min=SESSION_MIN)) == len(simulate(p, a, sc))


def _percent_rates(text: str) -> list[float]:
    """Numbers a string states as a drain per hour."""
    return [float(n) for n in re.findall(
        r"(\d+(?:\.\d+)?)%(?:/h\b| an hour| per hour| of (?:its|the) (?:charge|battery|pack)"
        r" (?:an|every) hour| of the pack an hour)", text)]


@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
def test_served_trace_strings_quote_only_the_state_rate_or_dells(level):
    for adapter_id, load in [("barrel-280", "gaming"), ("barrel-280", "fullLoad")]:
        p, a, sc = _m18(adapter_id, 80, load)
        body = client.post(f"/api/simulate?level={level}",
                           json={"scenario": sc.model_dump(by_alias=True)}).json()
        for s in body["trace"]:
            for n in _percent_rates(s["description"]):
                allowed = {5.0}  # Dell's own figure, attributed
                if s["drainPctPerHour"] is not None:
                    allowed.add(whole(s['drainPctPerHour']))
                assert n in allowed, (s["stageId"], n)
            if 5.0 in _percent_rates(s["description"]):
                assert "Dell" in s["description"]
        for note in body["summary"]["notes"]:
            for n in _percent_rates(note):
                assert n == whole(body['summary']['drainPctPerHour'])


def test_use_case_rates_come_from_the_engine():
    step = next(s for u in USE_CASES for s in u.steps
                if s.title == "Understand the plugged-in battery drain")
    expected = {5.0}
    for load in ("gaming", "fullLoad"):
        p, a, sc = _m18("barrel-280", 80, load)
        summary = analyze(p, a, sc, simulate(p, a, sc))
        expected.add(whole(summary.drain_pct_per_hour))
    # Dell's own 5% is written in Dell's words at level 3, beside the computed two.
    assert set(_percent_rates(step.body)) == expected - {5.0}
    assert "5% of battery discharge/hr" in step.body and "Dell" in step.body


def test_diagnostics_walk_stays_as_it_was_on_the_wire():
    _, _, sc = _m18("barrel-280", 62, "gaming")
    body = client.post("/api/simulate?scenario=charge-taper-diagnostics",
                       json={"scenario": sc.model_dump(by_alias=True)}).json()
    assert body["hybridTable"] == []
    assert all("drainPctPerHour" not in s and "minutesToFloor" not in s
               for s in body["trace"])
