"""DCI-020: the default trace's headline figures are the ones recorded in
``trace_decision.json``, and the decision is carried by the trace itself.

The decision for this twin is a rebuild: click-to-photon latency is an
interval on one clock, because NVIDIA says its pipeline stages overlap and
that adding their times does not give a correct total. These tests read the
decision file and hold the served trace to it.
"""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app as api

DECISION = json.loads(
    (Path(__file__).resolve().parents[2] / "trace_decision.json").read_text()
)
client = TestClient(api)


def _headline(prefix: str) -> float:
    return next(h["value"] for h in DECISION["headline"] if h["what"].startswith(prefix))


def test_the_decision_file_is_complete():
    assert DECISION["twin"] == "NvidiaReflex" and DECISION["spec"] == "DCI-020"
    assert DECISION["verdict"] == "rebuild"
    assert DECISION["source"]["url"].startswith("https://www.nvidia.com/")
    assert DECISION["source"]["dateRead"] and DECISION["decided"]
    # Nobody has confirmed the verdict yet, and the file must not say so.
    assert "awaiting" in DECISION["decidedBy"]


def test_the_default_trace_serves_the_decided_figures():
    body = client.get("/api/click").json()
    last = body["trace"][9]
    assert last["phase"] == "photons"
    assert body["endToEndMs"] == last["clickAgeMs"] == _headline("Click to photons, Reflex on")
    assert body["stageSumMs"] == last["stageSumMs"] == _headline("Sum of the stage times")
    assert body["cfEndToEndMs"] == _headline("Click to photons, Reflex off")
    assert body["savedMs"] == _headline("Saved by Reflex")
    assert all(
        s["msWaitingInRenderQueue"] == _headline("Time in the render queue")
        for s in body["trace"]
    )


def test_the_headline_is_an_interval_and_not_the_former_sum():
    """The figure the trace reported before the rebuild is still computed,
    as the sum of the stage times, and is strictly more than the latency."""
    body = client.get("/api/click").json()
    stages = [s for s in body["trace"] if s["phase"] not in ("idle", "warp")]
    assert body["endToEndMs"] == stages[-1]["stageEndMs"] - stages[0]["stageStartMs"]
    was = next(w["value"] for w in DECISION["was"] if "Reflex on" in w["what"])
    assert sum(s["stageMs"] for s in stages) == was == body["stageSumMs"]
    assert body["endToEndMs"] < body["stageSumMs"]
    assert any(s["overlapMs"] > 0 for s in stages)


def test_the_screen_says_so_at_every_level():
    """Above the fold: the landing prose tells the reader that the stage
    times are not to be added, and names NVIDIA for the overlap."""
    for level in (1, 2, 3, 4, 5):
        body = client.get(f"/api/click?level={level}").json()
        assert "23.5" in body["intro"], level
        assert "25" in body["intro"], level
    for level in (1, 2, 3):
        intro = client.get(f"/api/click?level={level}").json()["intro"]
        assert "NVIDIA" in intro and "overlap" in intro, level
    tour = client.get("/api/tour").json()["tour"]
    assert "overlap" in tour["steps"][0]["script"]


def test_the_signature_claim_still_holds():
    assert DECISION["signatureClaimHolds"] is True
    body = client.get("/api/click").json()
    queue = next(s for s in body["trace"] if s["phase"] == "queue")
    assert queue["msWaitingInRenderQueue"] == 0
    assert queue["cfMsWaitingInRenderQueue"] == 10.0
    assert all(s["framesPerSecond"] == s["cfFramesPerSecond"] for s in body["trace"])
