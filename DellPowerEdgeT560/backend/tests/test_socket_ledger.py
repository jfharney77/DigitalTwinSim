"""DCI-251: the map's socket ledger (frontend/src/socketLedger.ts) reads the
trace, and repeats four limits the payload does not carry. This keeps those
limits, and the saved trace its node tests run on, equal to the engine's.

Regenerate the saved trace after a deliberate engine change with
REGEN_FIXTURES=1.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

import pytest

from app import engine

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "frontend" / "test" / "fixtures" / "ledger.json"
SOURCE = (ROOT / "frontend" / "src" / "socketLedger.ts").read_text()
KEEP = ("phase", "supplyAWatts", "supplyBWatts", "wallWatts", "wallAmps", "circuitHeadroomAmps")


def test_the_saved_trace_is_what_the_engine_says_today():
    built = [
        {k: s.model_dump(by_alias=True)[k] for k in KEEP} for s in engine.simulate()
    ]
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.write_text(json.dumps(built, indent=1) + "\n")
    assert json.loads(FIXTURE.read_text()) == built


@pytest.mark.parametrize(
    "name, value",
    [
        ("OFFICE_VOLTS", engine.OFFICE_VOLTS),
        ("CONTINUOUS_AMPS", engine.CONTINUOUS_AMPS),
        ("BREAKER_AMPS", engine.CIRCUIT_AMPS),
        ("SUPPLY_RATING_W", float(engine.TRACE_SUPPLY.split()[0])),
    ],
)
def test_the_drawn_limits_are_the_engines(name, value):
    found = re.search(rf"export const {name} = ([\d.]+);", SOURCE)
    assert found and float(found.group(1)) == value
