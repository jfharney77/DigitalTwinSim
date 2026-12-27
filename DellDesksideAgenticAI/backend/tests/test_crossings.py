"""DCI-301: what would have crossed, and the fixture the map's layout is tested on."""

from __future__ import annotations

import json
import os
from pathlib import Path

from fastapi.testclient import TestClient

from twinkit.testing import assert_engine_is_pure

import app.crossings as cx
from app.engine import DESK_POLICY, HOSTED_INFERENCE_POLICY, OPEN_EGRESS_POLICY, run, simulate
from app.leveling import LEVELS
from app.main import app

client = TestClient(app)
FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "calls.json"


def test_the_module_is_pure():
    assert_engine_is_pure(cx)


def test_the_two_counterfactuals_are_the_engine_s_own_runs():
    """Spec: 19,800 with outbound posts allowed, 29,400 with hosted inference."""
    sends = {s.policy_id: s for s in cx.CROSSINGS.counterfactual_sent}
    assert list(sends) == ["open-egress", "hosted-inference"]
    assert sends["open-egress"].tokens_sent == 19_800 == run(OPEN_EGRESS_POLICY)[0][-1].tokens_sent_to_cloud
    assert sends["hosted-inference"].tokens_sent == 29_400 == run(HOSTED_INFERENCE_POLICY)[0][-1].tokens_sent_to_cloud


def test_the_desk_sends_nothing_and_the_tally_is_the_trace_s():
    """Spec: 29,400 read and 3,300 generated at the result."""
    trace = simulate()
    c = cx.CROSSINGS
    assert c.desk_tokens_sent == 0 == max(s.tokens_sent_to_cloud for s in trace)
    assert (c.desk_prompt_tokens_read, c.desk_tokens_generated) == (29_400, 3_300)
    by_phase = {s.phase: (s.prompt_tokens_read, s.tokens_generated) for s in trace}
    assert by_phase["plan"] == (2_400, 600)
    assert by_phase["draft"] == (25_200, 2_400)
    assert by_phase["result"] == (29_400, 3_300)


def test_the_scale_is_the_largest_count_drawn():
    c = cx.CROSSINGS
    assert c.scale_tokens == 29_400
    assert c.scale_tokens >= max(s.tokens_sent for s in c.counterfactual_sent)
    # Hosted inference sends exactly what the local model read.
    assert c.counterfactual_sent[1].tokens_sent == c.desk_prompt_tokens_read


def test_when_each_counterfactual_first_crosses():
    trace = simulate()
    sends = {s.policy_id: s for s in cx.CROSSINGS.counterfactual_sent}
    assert trace[sends["open-egress"].first_step].phase == "refused"
    assert trace[sends["hosted-inference"].first_step].phase == "plan"


def test_enforcement_off_is_the_audit_s_counterexample():
    c = cx.CROSSINGS
    assert (c.unenforced_tokens_sent, c.unenforced_actions_outside_policy) == (19_800, 1)
    assert run(DESK_POLICY)[0][-1].actions_outside_policy == 0


def test_the_calls_the_map_keeps():
    """Three requests, two allowed, one refused, in this order."""
    calls = [(s.step, s.action_tool, s.decision) for s in simulate() if s.action_tool]
    assert calls == [(4, "fs.read", "allow"), (5, "net.post", "deny"), (7, "fs.write", "allow")]
    for s in simulate():
        assert s.actions_requested == sum(1 for c in calls if c[0] <= s.step)
        assert s.actions_refused == sum(1 for c in calls if c[0] <= s.step and c[2] == "deny")


def test_the_agent_route_is_unchanged_and_the_new_route_is_levelled():
    agent = client.get("/api/agent").json()
    assert set(agent) == {"trace", "viz", "economics", "introTitle", "intro"}
    seen = set()
    for level in LEVELS:
        body = client.get(f"/api/crossings?level={level}").json()
        assert [s["tokensSent"] for s in body["counterfactualSent"]] == [19_800, 29_400]
        assert body["explainTitle"] == "Why two dashed bands and no solid one"
        seen.add(body["explain"])
    assert len(seen) == 5


def test_the_labels_say_if():
    for s in cx.CROSSINGS.counterfactual_sent:
        assert s.label.startswith("if ")
        assert " ".join(s.lines).rstrip(":") == s.label


def test_the_frontend_fixture_is_the_engine_s():
    """Rewrite it with ``WRITE_FIXTURES=1 pytest DellDesksideAgenticAI``."""
    keep = {"step", "phase", "action_tool", "decision", "actions_requested", "actions_allowed",
            "actions_refused", "prompt_tokens_read", "tokens_generated", "tokens_sent_to_cloud"}
    want = {
        "trace": [s.model_dump(by_alias=True, include=keep) for s in simulate()],
        "crossings": cx.CROSSINGS.model_dump(by_alias=True, exclude={"explain"}),
    }
    if os.environ.get("WRITE_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(json.dumps(want, indent=1) + "\n")
    assert json.loads(FIXTURE.read_text()) == want
