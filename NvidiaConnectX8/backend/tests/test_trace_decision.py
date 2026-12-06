"""The trace decision of 5 December 2026 (DCI-020), kept by a test.

``trace_decision.json`` at the twin's root records the verdict on the
registration time: rebuild, on NVIDIA's "up to milliseconds". This test
reads that file and holds the default trace, as the API serves it, to the
decided figures, and to the bound itself.
"""

from __future__ import annotations

import json
import pathlib

from fastapi.testclient import TestClient

from app.main import app as api

DECISION = json.loads(
    (pathlib.Path(__file__).resolve().parents[2] / "trace_decision.json").read_text()
)
client = TestClient(api)


def _body(level: int = 3) -> dict:
    return client.get(f"/api/transfer?level={level}").json()


def _first(trace: list[dict], phase: str) -> dict:
    return next(s for s in trace if s["phase"] == phase)


def _headline(what: str) -> int:
    return next(h["value"] for h in DECISION["headline"] if h["what"].startswith(what))


def test_the_decision_is_recorded_honestly():
    assert DECISION["twin"] == "NvidiaConnectX8" and DECISION["spec"] == "DCI-020"
    assert DECISION["verdict"] == "rebuild"
    assert DECISION["source"]["url"] == "https://docs.nvidia.com/cuda/gpudirect-rdma/index.html"
    # The owner has not confirmed the verdict, and the record must not say so.
    assert "awaiting" in DECISION["decidedBy"]


def test_the_default_trace_carries_the_decided_figures():
    body = _body()
    trace = body["trace"]
    registration = _first(trace, "register")["elapsedMs"] - _first(trace, "open")["elapsedMs"]
    assert registration == _headline("registration")
    assert body["arithmetic"]["setupMs"] == _headline("setup time")
    delivered = [s for s in trace if s["phase"] == "transfer"][-1]
    assert delivered["elapsedMs"] == _headline("first tensor")


def test_registration_is_inside_the_bound_nvidia_states():
    trace = _body()["trace"]
    registration = _first(trace, "register")["elapsedMs"] - _first(trace, "open")["elapsedMs"]
    assert 1 <= registration < DECISION["bound"]["exclusiveMaxMs"]
    # ...and the figure the decision replaced is gone from the trace.
    old = next(w["value"] for w in DECISION["was"] if w["what"] == "registration time")
    assert registration < old / 100


def test_the_screen_says_it_is_a_bound_and_the_figure_is_the_twins():
    """Levels 2 to 4 of the register step name NVIDIA's bound and say the
    8 ms is the twin's; every level carries the 8 ms."""
    for level in (1, 2, 3, 4, 5):
        text = _first(_body(level)["trace"], "register")["description"]
        assert "8 m" in text, level
        assert "1.5 seconds" not in text and "1,500" not in text, level
    for level in (2, 3, 4):
        text = _first(_body(level)["trace"], "register")["description"]
        assert "up to milliseconds" in text and "twin's" in text, level


def test_the_signature_claim_does_not_depend_on_the_figure():
    assert DECISION["signatureClaimHolds"] is True
    for s in _body()["trace"]:
        assert s["hostMemoryCopies"] == 0 and s["kernelCrossingsPerMessage"] == 0
