"""DCI-020: the trace decision recorded in ``trace_decision.json`` is kept.

The verdict for this twin is *relabel*: no number in the default trace moves,
and the screen says, above the fold, whose panel the 48 Hz minimum belongs to.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app

DECISION = json.loads(
    (Path(__file__).resolve().parents[2] / "trace_decision.json").read_text(encoding="utf-8")
)
CLIENT = TestClient(app)

_KEPT_STRINGS = ("phase", "id", "mode", "kind")


def _numbers_only(x):
    """The trace with its prose removed: what a relabel must not change."""
    if isinstance(x, dict):
        return {
            k: _numbers_only(v)
            for k, v in x.items()
            # blurPx and heldBlurPx arrived later (DCI-224) and are new
            # numbers, not moved ones.
            if k not in ("blurPx", "heldBlurPx")
            and (not isinstance(v, str) or k in _KEPT_STRINGS)
        }
    if isinstance(x, list):
        return [_numbers_only(i) for i in x]
    return x


def _frames(level: int = 3) -> dict:
    return CLIENT.get(f"/api/frames?level={level}").json()


def test_the_decision_row_is_complete():
    assert DECISION["twin"] == "NvidiaGSync"
    assert DECISION["verdict"] == "relabel"
    assert DECISION["source"]["url"].startswith("https://www.nvidia.com/")
    assert DECISION["source"]["dateRead"] == "2026-12-05"
    assert "awaiting the owner's confirmation" in DECISION["decidedBy"]


def test_the_headline_figures_match_the_decision():
    body = _frames()
    low = next(s for s in body["trace"] if s["phase"] == "low")
    got = [body["minRefreshHz"], body["maxRefreshHz"], low["repeatedScans"], body["trace"][-1]["tornFrames"]]
    assert got == [h["value"] for h in DECISION["headline"]]


def test_a_relabel_moved_no_number_at_any_level():
    for level in (1, 2, 3, 4, 5):
        blob = json.dumps(_numbers_only(_frames(level)["trace"]), sort_keys=True, separators=(",", ":"))
        assert hashlib.sha256(blob.encode()).hexdigest() == DECISION["traceNumbersSha256"], level


def test_the_caveat_is_above_the_fold_at_every_level():
    must = DECISION["caveat"]["mustMention"]
    for level in (1, 2, 3, 4, 5):
        body = _frames(level)
        tour = CLIENT.get(f"/api/tour?level={level}").json()["tour"]
        for name, text in (
            ("intro", body["intro"]),
            ("first trace step", body["trace"][0]["description"]),
            ("first tour beat", tour["steps"][0]["script"]),
        ):
            assert "48" in text, (level, name)
            assert "Pulsar" in text, (level, name)
            # the novice register says "redraws a second", not Hz
            assert "1 to 360 Hz" in text or "down to 1" in text, (level, name)
        if 2 <= level <= 4:  # level 5 is terse by design
            assert all(m in body["intro"] for m in must), level


def test_the_hero_counter_captions_name_the_twins_panel():
    for spec in _frames()["viz"]["heroCounters"]:
        assert "illustrative 48 to 360 Hz" in spec["meaning"]


def test_every_lab_names_the_panel_it_starts_from():
    labs = CLIENT.get("/api/labs").json()
    labs = labs["labs"] if isinstance(labs, dict) else labs
    assert len(labs) == 3
    for lab in labs:
        assert "48" in json.dumps(lab["goal"]), lab["id"]
