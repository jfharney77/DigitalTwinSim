"""DCI-020: the decision about this twin's trace, and a test that keeps it.

The verdict is *relabel*: the memory fault and the whole-module swap are the
twin's what-if against NVIDIA's datasheet, so the numbers stay as they were
and the page must say what they are above the fold, under the hero counter
in the first tour beat and in the first trace step's description."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.engine import simulate
from app.main import app as api

DECISION = json.loads(
    (Path(__file__).resolve().parents[2] / "trace_decision.json").read_text()
)
CLIENT = TestClient(api)
LEVELS = (1, 2, 3, 4, 5)


def _mentions(text: str) -> bool:
    return all(word in text for word in DECISION["caveat"]["mustContain"])


def test_the_decision_row_is_complete():
    assert DECISION["twin"] == "NvidiaGraceCPU"
    assert DECISION["spec"] == "DCI-020"
    assert DECISION["verdict"] == "relabel"
    assert "awaiting the owner's confirmation" in DECISION["decidedBy"]
    assert DECISION["source"]["url"] in {s.url for s in ANATOMY.sources}


def test_the_default_trace_shows_the_decided_figures():
    by_phase = {s.phase: s.model_dump(by_alias=True) for s in simulate()}
    assert DECISION["headline"]
    for row in DECISION["headline"]:
        assert by_phase[row["phase"]][row["field"]] == row["value"], row["what"]


def test_a_relabel_moves_no_number():
    assert DECISION["was"] == []


def test_the_premise_is_served_with_the_trace_at_every_level():
    for level in LEVELS:
        body = CLIENT.get(f"/api/watts?level={level}").json()
        assert body["premiseTitle"], level
        assert _mentions(body["premise"]), level
        assert _mentions(body["heroCaption"]), level
        assert body["premiseSource"]["url"] == DECISION["source"]["url"]


def test_the_standard_premise_quotes_nvidia_verbatim():
    body = CLIENT.get("/api/watts").json()
    quoted = DECISION["source"]["quote"].removeprefix("The co-packaged memory ").rstrip(".")
    assert quoted in body["premise"]


def test_the_premise_rides_with_the_failure_scenario_too():
    body = CLIENT.get("/api/watts?scenario=memory-fault-on-module").json()
    assert _mentions(body["premise"])


def test_the_first_tour_beat_says_it_at_every_level():
    for level in LEVELS:
        first = CLIENT.get(f"/api/tour?level={level}").json()["tour"]["steps"][0]
        assert _mentions(first["script"]), level


def test_the_happy_path_scenario_names_the_what_if():
    happy = CLIENT.get("/api/scenarios").json()[0]
    assert _mentions(happy["summary"])
    assert _mentions(happy["basis"])


def test_the_swap_and_fault_steps_carry_nvidias_claim_at_every_level():
    for level in LEVELS:
        trace = CLIENT.get(f"/api/watts?level={level}").json()["trace"]
        for phase in ("fault", "swap"):
            step = next(s for s in trace if s["phase"] == phase)
            assert "NVIDIA" in step["description"], (level, phase)
            assert "datasheet" in step["description"], (level, phase)


def test_the_first_trace_step_served_says_it_at_every_level():
    for level in LEVELS:
        first = CLIENT.get(f"/api/watts?level={level}").json()["trace"][0]
        assert first["step"] == 0
        assert _mentions(first["description"]), level
