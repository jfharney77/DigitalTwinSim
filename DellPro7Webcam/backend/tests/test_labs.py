"""The graded lab: shared invariants, and the facts its lesson depends on."""

from __future__ import annotations

from fastapi.testclient import TestClient

import app.labs as labs_module
from app.engine import lux_for_snr, simulate
from app.labs import GAMING_ATTEMPTS, LABS, REFERENCE_SOLUTIONS, grade_scenario
from app.leveling import registry
from app.main import app as api
from app.models import Scenario
from app.presets import EXPLAINS
from twinkit.testing import assert_lab_invariants

CLIENT = TestClient(api)


def test_lab_invariants():
    assert_lab_invariants(
        LABS, grade_scenario, REFERENCE_SOLUTIONS,
        explain_ids=[e.id for e in EXPLAINS], registry=registry(),
        parse_start=Scenario.model_validate, gaming_attempts=GAMING_ATTEMPTS,
        module=labs_module,
    )


def test_the_specs_answer_falls_short_and_hd_is_needed():
    """DCI-092 proposed 1080p30; the engine says it ends at SNR 12.4."""
    assert lux_for_snr(15, "1080p30") > 15 > lux_for_snr(15, "720p30")
    r = grade_scenario(LABS[0].id, Scenario(mode="1080p30"))
    assert not r.passed and 12 < r.metrics["minSnr"] < 13


def test_the_lab_grades_the_trace_only():
    lab = LABS[0].id
    for sc in [REFERENCE_SOLUTIONS[lab], *GAMING_ATTEMPTS[lab].values()]:
        r = grade_scenario(lab, sc)
        assert r.metrics["minSnr"] == min(s.snr for s in __import__("app.engine", fromlist=["x"]).simulate_scenario(sc))


def test_grade_endpoint():
    lab = LABS[0].id
    ok = CLIENT.post(f"/api/labs/{lab}/grade", json=REFERENCE_SOLUTIONS[lab].model_dump(by_alias=True)).json()
    assert ok["passed"] is True
    assert CLIENT.post("/api/labs/nope/grade", json={}).status_code == 404
    assert [l["id"] for l in CLIENT.get("/api/labs").json()] == [lab]
    assert simulate()[-1].snr < 15
