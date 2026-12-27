"""The frontend's ribbon tests (frontend/test/ribbons.test.ts, DCI-076) run
against ticks saved from this engine and geometry saved from the anatomy.
This test keeps the saved file equal to what the backend says today, so the
node tests can never pass on stale numbers.

Regenerate after a deliberate change:
    REGEN_FIXTURES=1 .venv/bin/python -m pytest -q tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.anatomy import ANATOMY
from app.constants import PSU_EFFICIENCY_CURVE
from app.engine import simulate
from app.models import SimEvent
from app.presets import GUIDED_SCENARIOS

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "frontend" / "test" / "fixtures" / "fan_bill.json"
)

FIELDS = (
    "t", "fanPowerW", "fanRpmPct", "aliveFans", "psuLoadPct", "psuEfficiency",
    "sledFanNeedPct", "sledFanBillW", "sledFanBillByPowerW", "sledPowerW",
)


def _tick(state) -> dict:
    d = state.model_dump(by_alias=True)
    return {k: d[k] for k in FIELDS}


def build() -> dict:
    fan_bill = next(g.scenario for g in GUIDED_SCENARIOS if g.id == "fan-bill")
    trace = simulate(fan_bill)[0]
    # The same run with fan 5 (index 4) killed at t = 700 s.
    killed = simulate(fan_bill.model_copy(update={
        "events": [*fan_bill.events, SimEvent(at_s=700, action="kill-fan", index=4)],
    }))[0]
    return {
        "bays": [{"x": r.x, "w": r.w} for r in ANATOMY.regions if r.kind == "bay"],
        "fans": [{"x": r.x, "w": r.w} for r in ANATOMY.regions if r.kind == "cooling"],
        "psuEfficiencyCurve": [list(p) for p in PSU_EFFICIENCY_CURVE],
        # One loud sled, then two (sled 2 joins at t = 600 s), then a dead fan.
        "oneLoud": _tick(trace[599]),
        "lastTick": _tick(trace[-1]),
        "fanKilled": _tick(killed[-1]),
        "killedFan": 4,
    }


def _text(data: dict) -> str:
    return json.dumps(data, indent=1, sort_keys=True) + "\n"


def test_the_saved_ticks_are_what_the_backend_says_today():
    data = build()
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(_text(data))
    assert FIXTURE.exists(), f"missing {FIXTURE}; run with REGEN_FIXTURES=1"
    assert json.loads(FIXTURE.read_text()) == json.loads(_text(data))


def test_the_last_tick_is_the_case_the_drawing_is_checked_on():
    """DCI-076's worked case: two loud sleds split the wall's 315.7 W."""
    last = build()["lastTick"]
    assert last["fanPowerW"] == 315.7 and last["fanRpmPct"] == 92.0
    assert [round(w, 2) for w in last["sledFanBillW"][:2]] == [156.65, 156.65]
    assert [round(w, 2) for w in last["sledFanBillByPowerW"][:2]] == [70.14, 70.14]
    assert last["psuLoadPct"] == 18.1 and last["psuEfficiency"] == 0.8962
