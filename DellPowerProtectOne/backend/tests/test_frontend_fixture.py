"""Keeps the data the frontend's unit tests read equal to the backend's answers
(DCI-371 stitches, DCI-373 week bars).

Rewrite both with ``WRITE_FIXTURES=1 pytest DellPowerProtectOne``.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.anatomy import ANATOMY
from app.counterfactual import COUNTERFACTUAL
from app.engine import SEAMS, simulate
from app.week import answer

FIXTURES = Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures"
BOX = {"id", "kind", "x", "y", "w", "h"}


def _check(name: str, want: object) -> None:
    path = FIXTURES / name
    want = json.loads(json.dumps(want))
    if os.environ.get("WRITE_FIXTURES"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(want, indent=1) + "\n")
    assert json.loads(path.read_text()) == want


def test_the_stitch_fixture_is_the_engines_trace_seams_and_maps():
    _check("seams.json", {
        "trace": [s.model_dump(by_alias=True, include={"step", "phase", "cf_handoffs"})
                  for s in simulate()],
        "seams": [s.model_dump(by_alias=True) for s in SEAMS],
        "regions": [r.model_dump(by_alias=True, include=BOX) for r in ANATOMY.regions],
        "otherRegions": [r.model_dump(by_alias=True, include=BOX)
                         for r in COUNTERFACTUAL.anatomy.regions],
    })


def test_the_week_fixture_is_the_week_answer():
    body = answer().model_dump(by_alias=True, exclude={"assets"})
    for plan in body["plans"]:
        del plan["assignment"]
    _check("week.json", body)
