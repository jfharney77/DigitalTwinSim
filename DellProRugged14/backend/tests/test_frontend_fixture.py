"""The trace the frontend's unit tests read is the engine's (DCI-206).

To refresh it after an intended change, run this test with
``UPDATE_FIXTURE=1``.
"""

from __future__ import annotations

import json
import os
import pathlib

from app.engine import simulate

FIXTURE = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "trace.json"


def test_the_fixture_is_the_engines_trace():
    keys = (
        "computeWatts", "displayWatts", "radioWatts", "systemWatts", "supplyingHours",
        "deliveredWhTotal", "leftBayPack", "rightBayPack", "leftBayDrawnWh", "rightBayDrawnWh",
    )
    want = [{k: s.model_dump(by_alias=True)[k] for k in keys} for s in simulate()]
    if os.environ.get("UPDATE_FIXTURE"):
        FIXTURE.write_text(json.dumps(want, indent=1) + "\n")
    assert json.loads(FIXTURE.read_text()) == want
