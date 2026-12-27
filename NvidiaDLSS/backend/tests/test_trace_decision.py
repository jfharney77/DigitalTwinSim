"""The trace decision of 5 December 2026 (DCI-020) holds against the trace.

``trace_decision.json`` records the verdict for this twin (rebuild), the
primary source it was rebuilt on and the headline figures that follow. This
test reads the file and holds the default trace to it, so the trace cannot
drift back to a figure its own source contradicts without the row changing.
"""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.engine import NVIDIA_FG_US_4K_RTX_5090, UPSCALE_US_PER_FRAME, simulate
from app.main import app as api

DECISION = json.loads((Path(__file__).resolve().parents[2] / "trace_decision.json").read_text())
HEADLINE = {h["what"]: h for h in DECISION["headline"]}
GENERATE = next(s for s in simulate() if s.phase == "generate")


def _value(prefix: str):
    return next(h["value"] for what, h in HEADLINE.items() if what.startswith(prefix))


def test_the_row_is_a_rebuild_and_does_not_claim_the_owner_chose_it():
    assert DECISION["twin"] == "NvidiaDLSS" and DECISION["spec"] == "DCI-020"
    assert DECISION["verdict"] == "rebuild"
    assert "awaiting the owner's confirmation" in DECISION["decidedBy"]
    assert DECISION["source"]["dateRead"] == DECISION["decided"] == "2026-12-05"


def test_the_decided_source_is_one_the_twin_cites():
    cited = {s.url for s in ANATOMY.sources}
    assert DECISION["source"]["url"] in cited
    for other in DECISION["alsoRead"]:
        assert other["url"] in cited


def test_the_default_trace_plays_the_decided_figures():
    assert _value("4X frame generation time") == NVIDIA_FG_US_4K_RTX_5090[4] == 3_320
    assert _value("Super Resolution time") == UPSCALE_US_PER_FRAME == 1_050
    assert GENERATE.generate_us == GENERATE.rendered_frames * _value("4X frame generation time")
    assert GENERATE.upscale_us == GENERATE.rendered_frames * _value("Super Resolution time")
    assert GENERATE.rendered_frames == _value("rendered frames a second at 4X")
    assert GENERATE.frames_out == _value("displayed frames a second at 4X")


def test_the_default_api_response_plays_them_too():
    step = TestClient(api).get("/api/pixels").json()["trace"][GENERATE.step]
    assert step["generateUs"] == step["renderedFrames"] * _value("4X frame generation time")
    assert step["framesOut"] == _value("displayed frames a second at 4X")


def test_no_step_of_the_default_trace_uses_the_contradicted_figure():
    """The figure NVIDIA's guide contradicted was 2,400 us per rendered frame
    at 4X; the old Super Resolution figure was 1,600 us."""
    was = {w["what"]: w["value"] for w in DECISION["was"]}
    assert 2_400 in was.values() and 1_600 in was.values()
    for s in simulate():
        if s.generating and s.frame_multiplier == 4:
            assert s.generate_us != s.rendered_frames * 2_400, s.step
        if s.upscaling:
            assert s.upscale_us != s.rendered_frames * 1_600, s.step
        assert "optimistic" not in s.description, s.step


def test_the_signature_claim_is_recorded_as_holding_and_does():
    assert DECISION["signatureClaimHolds"] is True
    assert (GENERATE.rendered_share_num, GENERATE.rendered_share_den) == (
        1, _value("rendered share denominator"))
    assert GENERATE.rendered_pixels * 16 == GENERATE.displayed_pixels
