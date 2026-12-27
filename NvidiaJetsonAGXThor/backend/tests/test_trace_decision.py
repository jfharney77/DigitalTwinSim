"""DCI-020: the default trace matches the decision recorded for this twin.

``trace_decision.json`` at the twin's root is this twin's row of the NVIDIA
trace decisions table. This test reads it and asserts that every headline
figure it names is what the served default trace carries, that the
configuration the figure depends on is on screen without opening anything,
and that both counterfactual traces the row names are served.
"""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.main import app

DECISION = json.loads(
    (Path(__file__).resolve().parents[2] / "trace_decision.json").read_text()
)
CLIENT = TestClient(app)


def _lookup(body: dict, where: str):
    if where.startswith("arithmetic."):
        return body["arithmetic"][where.split(".", 1)[1]]
    if where.startswith("trace[-1]."):
        return body["trace"][-1][where.split(".", 1)[1]]
    assert where.startswith("trace[phase="), where
    phase, field = where[len("trace[phase="):].split("].")
    return next(s for s in body["trace"] if s["phase"] == phase)[field]


def test_the_row_is_complete_and_does_not_claim_the_owner_chose_it():
    assert DECISION["twin"] == "NvidiaJetsonAGXThor" and DECISION["spec"] == "DCI-020"
    assert DECISION["verdict"] in ("rebuild", "relabel", "both")
    assert "awaiting the owner's confirmation" in DECISION["decidedBy"]
    assert DECISION["source"]["url"].startswith("https://")
    assert DECISION["headline"] and DECISION["was"]


def test_the_default_trace_carries_the_decided_figures():
    body = CLIENT.get("/api/loop").json()
    for row in DECISION["headline"]:
        assert _lookup(body, row["where"]) == row["value"], row["what"]


def test_the_decided_source_is_one_the_twin_cites():
    urls = {s.url for s in ANATOMY.sources}
    assert DECISION["source"]["url"] in urls
    for extra in DECISION["alsoRead"]:
        assert extra["url"] in urls, extra["url"]


def test_the_configuration_is_on_screen_at_every_level():
    """The figure holds for one configuration, and the reader is told which
    in the default scenario's basis (drawn under the scenario picker), the
    loop intro and the signature trace step."""
    words = ("N1.7", "NVFP4", "MAXN")
    default = CLIENT.get("/api/scenarios").json()[0]
    assert all(w in default["basis"] for w in words)
    assert all(w in DECISION["configurationOnScreen"] for w in words)
    for level in (3, 4):
        body = CLIENT.get(f"/api/loop?level={level}").json()
        assert all(w in body["intro"] for w in ("NVFP4", "MAXN")), level
        actuate = next(s for s in body["trace"] if s["phase"] == "actuate")
        assert "NVFP4" in actuate["description"] and "MAXN" in actuate["description"]
    novice = CLIENT.get("/api/loop?level=1").json()
    assert "fastest setup" in novice["intro"]


def test_both_counterfactuals_are_served_and_behave_as_the_row_says():
    for cf in DECISION["counterfactuals"]:
        body = CLIENT.get(f"/api/loop?scenario={cf['scenario']}").json()
        assert body["scenario"]["id"] == cf["scenario"]
        missed = max(s["deadlinesMissed"] for s in body["trace"])
        assert (missed == 0) == cf["closes"], cf["scenario"]


def test_the_signature_claim_is_reported_as_the_trace_has_it():
    body = CLIENT.get("/api/loop").json()
    holds = all(
        s["deadlinesMissed"] == 0 and s["networkHopsInLoop"] == 0
        for s in body["trace"]
    )
    assert holds == DECISION["signatureClaimHolds"]
