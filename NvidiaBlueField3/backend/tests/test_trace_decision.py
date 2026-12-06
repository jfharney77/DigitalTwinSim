"""DCI-020: the trace decision for this twin, read from ``trace_decision.json``.

The verdict was rebuild: NVIDIA says the Zero Trust restriction takes effect
only after a reset and recommends a power cycle, and the trace now draws that
as a step. This file reads the decision record and holds the default trace to
it, so the beat cannot be dropped again without the record changing too.
"""

import json
import pathlib

from fastapi.testclient import TestClient

from app.engine import POWER_CYCLE_LABEL, policy_changes, attempts_under, simulate
from app.main import app
from app.scenarios import simulate_left_in_dpu_mode

ROOT = pathlib.Path(__file__).resolve().parents[2]
DECISION = json.loads((ROOT / "trace_decision.json").read_text())
HEADLINE = {h["what"].split(" (")[0]: h["value"] for h in DECISION["headline"]}


def test_the_record_is_a_rebuild_that_nobody_claims_the_owner_chose():
    assert DECISION["twin"] == "NvidiaBlueField3" and DECISION["spec"] == "DCI-020"
    assert DECISION["verdict"] == "rebuild"
    assert "awaiting the owner's confirmation" in DECISION["decidedBy"]
    assert DECISION["source"]["dateRead"] == "2026-12-05"


def test_the_default_trace_matches_the_decided_figures():
    trace = simulate()
    cycle = next(s for s in trace if s.label == POWER_CYCLE_LABEL)
    restricted = next(s for s in trace if s.dpu_mode == "zero-trust")
    assert len(trace) == HEADLINE["steps in the default trace"]
    assert cycle.step == HEADLINE["index of the power-cycle step"]
    assert (cycle.elapsed_ms - trace[cycle.step - 1].elapsed_ms
            == HEADLINE["duration of the power-cycle step"])
    assert restricted.step == HEADLINE["step at which dpuMode becomes zero-trust"]
    assert trace[-1].policy_changes_from_host == HEADLINE["policy changes from the host at the end"]
    assert trace[-1].host_attempts_total == HEADLINE["attempts from the host at the end"]
    assert trace[-1].elapsed_ms == HEADLINE["elapsed time at the end"]


def test_the_served_trace_carries_nvidias_sentence_on_the_power_cycle_step():
    """The decided source's own words are on screen at the default level."""
    body = TestClient(app).get("/api/tenant").json()
    step = body["trace"][HEADLINE["index of the power-cycle step"]]
    assert step["label"] == POWER_CYCLE_LABEL and step["phase"] == "lockdown"
    assert DECISION["source"]["quote"] in step["description"]
    assert step["dpuMode"] == "zero-trust" and not step["hostPowered"]
    before = body["trace"][step["step"] - 1]
    assert before["phase"] == "lockdown" and before["dpuMode"] == "dpu"


def test_the_restriction_is_in_force_before_the_host_has_power():
    """Command, then power cycle, then policy, then host power: in that order."""
    trace = simulate()
    order = [s.phase for s in trace]
    cycle = HEADLINE["index of the power-cycle step"]
    assert order[cycle - 1] == order[cycle] == "lockdown"
    assert order[cycle + 1] == "program"
    assert next(s for s in trace if s.host_powered).step > cycle


def test_the_signature_claim_still_holds():
    assert DECISION["signatureClaimHolds"] is True
    assert policy_changes(attempts_under("zero-trust")) == 0
    assert policy_changes(attempts_under("dpu")) == 3
    failing = simulate_left_in_dpu_mode()
    assert len(failing) == len(simulate())
    assert failing[-1].policy_changes_from_host == 3
    # with nothing set there is no power cycle, and no step says there was
    assert all(s.label != POWER_CYCLE_LABEL for s in failing)
    assert all(s.dpu_mode != "zero-trust" for s in failing)
