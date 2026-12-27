"""Keeps the trace the frontend's glyph tests read equal to the engine (DCI-196).

Rewrite it with ``WRITE_FIXTURES=1 pytest DellPowerEdgeC6600``.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.engine import simulate

FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "poweron.json"


def test_the_glyph_fixture_is_the_engines_trace():
    fields = {"step", "phase", "sled_phases", "sled_watts", "power_watts", "fan_percent",
              "fan_requests", "fan_winner", "fan_watts", "fan_watts_without_winner",
              "supply_load_percent", "supply_watts", "neighbours_disturbed"}
    want = [s.model_dump(by_alias=True, include=fields) for s in simulate()]
    if os.environ.get("WRITE_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(json.dumps(want, indent=1) + "\n")
    assert json.loads(FIXTURE.read_text()) == want
