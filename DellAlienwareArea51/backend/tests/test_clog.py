"""The clogged-bottom-filter scenario (TI-007): a dirty filter costs air, the
case stays positive, and the two zero counters never notice."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from twinkit.testing import TraceProfile, assert_deterministic, assert_trace_invariants
from twinkit.viz import assert_viz

from app.anatomy import ANATOMY
from app.engine import (
    CLOGGED,
    CLOGGED_FILTER,
    FANS,
    RECOVERY_PERCENT,
    SESSION,
    bank_cfm,
    clog_symptoms,
    pressure,
    simulate,
    simulate_clog,
)
from app.leveling import LEVELS, leveled
from app.main import app

PHASES = ["clean", "quarter", "half", "compensate", "cleaned"]
api = TestClient(app)


def _at(phase):
    return next(s for s in simulate_clog() if s.phase == phase)


def test_trace_invariants():
    assert_trace_invariants(simulate_clog(), TraceProfile(phases=PHASES, anatomy=ANATOMY))
    assert_deterministic(simulate_clog)


def test_the_ledger_closes_and_both_zeros_hold_on_every_step():
    for s in simulate_clog():
        assert s.intake_cfm == s.front_cfm + s.bottom_cfm + s.top_cfm == s.exhaust_cfm, s.label
        assert s.unfiltered_intake_cfm == 0 and s.exhaust_fans == 0, s.label
        assert s.pressure_pa == pressure(s.intake_cfm) > 0, s.label


def test_the_half_clogged_step():
    s = _at("half")
    assert (s.bottom_cfm, s.intake_cfm, s.pressure_pa, s.exhaust_rise_c) == (42, 246, 4.2, 5.5)
    assert s.filter_lost_percent == {CLOGGED_FILTER: 50}


def test_the_raised_speed_recovers_the_total_and_not_the_floor():
    clean, raised = _at("clean"), _at("compensate")
    assert raised.fan_percent == RECOVERY_PERCENT == 70
    assert abs(raised.intake_cfm - clean.intake_cfm) <= 1
    assert raised.bottom_cfm == 49 < clean.bottom_cfm == 84


def test_only_the_clogged_bank_loses_flow():
    for s in simulate_clog():
        for f, got in zip(FANS, (s.front_cfm, s.bottom_cfm, s.top_cfm)):
            lost = s.filter_lost_percent.get(f.filter_id, 0) / 100
            assert got == bank_cfm(f, s.fan_percent, lost)


def test_clean_and_cleaned_equal_the_sessions_peak_step():
    peak = next(s for s in simulate() if s.phase == "peak").model_dump()
    story = {"step", "phase", "label", "description", "elapsed_seconds", "cycle_cost"}
    for phase in ("clean", "cleaned"):
        got = _at(phase).model_dump()
        assert got.pop("filter_lost_percent") == {}
        assert {k: v for k, v in got.items() if k not in story} == {
            k: v for k, v in peak.items() if k not in story
        }


def test_the_symptoms_are_copied_from_the_trace():
    rows = {r.id: r for r in clog_symptoms()}
    assert (rows["floor-air"].clean, rows["floor-air"].clogged, rows["floor-air"].recovered) == (84, 42, 49)
    assert (rows["pressure"].clean, rows["pressure"].clogged) == (5.8, 4.2)
    for zero in ("unfiltered", "exhaust-fans"):
        assert rows[zero].clean == rows[zero].clogged == rows[zero].recovered == 0


def test_the_default_answer_is_the_session_and_carries_no_scenario_fields():
    bare = api.get("/api/airflow").json()
    assert bare == api.get(f"/api/airflow?scenario={SESSION}").json()
    assert "symptoms" not in bare and "filterLostPercent" not in bare["trace"][0]


def test_the_scenario_endpoints():
    assert [s["id"] for s in api.get("/api/scenarios").json()] == [SESSION, CLOGGED]
    body = api.get(f"/api/airflow?scenario={CLOGGED}").json()
    assert [s["phase"] for s in body["trace"]] == PHASES
    assert body["trace"][2]["filterLostPercent"] == {CLOGGED_FILTER: 50}
    assert len(body["symptoms"]) == 7
    assert_viz(body, tolerance=0)
    assert api.get("/api/airflow?scenario=nope").status_code == 404


@pytest.mark.parametrize("level", [n for n in LEVELS if n != 3])
def test_the_scenario_prose_is_authored_at_every_level(level):
    for standard, other in zip(simulate_clog(), (leveled(s, level) for s in simulate_clog())):
        assert other.description != standard.description
        assert other.model_dump(exclude={"description", "label"}) == standard.model_dump(
            exclude={"description", "label"}
        )
