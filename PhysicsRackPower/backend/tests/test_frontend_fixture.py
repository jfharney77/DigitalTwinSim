"""The frontend's drawing-helper tests (frontend/test/*.test.ts, DCI-095 and
DCI-069) run against frames and plans saved from this backend. This test keeps
the saved file equal to what the engine and the planner emit today, so the
node tests can never pass on a stale trace, and it pins the rows of DCI-095's
table the drawing was specified against.

Regenerate after a deliberate engine change:
    REGEN_FIXTURES=1 backend/.venv/bin/python -m pytest -q -p no:cacheprovider \\
        PhysicsRackPower/backend/tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.engine import RUNTIME_CAP_MIN, simulate
from app.models import UPS_WH_TIERS, Scenario
from app.planner import plan_response
from app.presets import BALANCED, GUIDED_SCENARIOS

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "frontend" / "test" / "fixtures" / "ups-and-plan.json"
)

# The fields upsGlyph.ts reads, and no others: the file stays small.
FIELDS = (
    "t", "utilityOn", "rackPowered", "chargePct", "batteryWhRemaining",
    "predictedRuntimeMin", "actualRuntimeMin", "selfTested",
)
TRACES = ("old-batteries", "self-test-truth", "chemistry-choice")
EVERY_S = 10  # the helper thins its path to one point per 10 s anyway


def _frames(scenario: Scenario) -> tuple[list[dict], float]:
    trace, log, summary = simulate(scenario)
    marks = {e.t for e in log} | {e.t - 1 for e in log} | {e.t + 1 for e in log}
    rows = [
        {k: v for k, v in s.model_dump(by_alias=True).items() if k in FIELDS}
        for s in trace
        if s.t % EVERY_S == 0 or s.t in marks or s.t == trace[-1].t
    ]
    return rows, summary.battery_capacity_fraction


def build() -> dict:
    guided = {g.id: g for g in GUIDED_SCENARIOS}
    out: dict = {
        "runtimeCapMin": RUNTIME_CAP_MIN,
        "largestWh": max(UPS_WH_TIERS),
        "traces": {},
        "plans": {},
    }
    for gid in TRACES:
        sc = guided[gid].scenario
        frames, fraction = _frames(sc)
        out["traces"][gid] = {
            "nameplateWh": sc.config.ups_nameplate_wh,
            "capacityFraction": fraction,
            "frames": frames,
        }
    # A run with the utility on throughout: no outage to draw.
    quiet = Scenario(config=BALANCED, duration_s=60)
    frames, fraction = _frames(quiet)
    out["traces"]["no-outage"] = {
        "nameplateWh": quiet.config.ups_nameplate_wh,
        "capacityFraction": fraction,
        "frames": frames,
    }
    for gid in ("plan-the-moves", "breaker-math"):
        sc = guided[gid].scenario
        out["plans"][gid] = {
            "scenario": sc.model_dump(by_alias=True),
            "plan": plan_response(sc.config, sc.events).model_dump(by_alias=True),
        }
    return out


def _text(data: dict) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n"


def test_the_saved_frames_are_what_the_engine_emits():
    data = build()
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(_text(data), encoding="utf-8")
    assert FIXTURE.read_text(encoding="utf-8") == _text(data), (
        "frontend/test/fixtures/ups-and-plan.json is stale; "
        "see this file's docstring"
    )
    assert FIXTURE.stat().st_size < 100_000


def _at(frames: list[dict], t: int) -> dict:
    return next(f for f in frames if f["t"] == t)


def test_the_old_batteries_rows_the_drawing_was_specified_against():
    """DCI-095's table: the outage starts at t = 60 s and the rack is dark at
    t = 696 s, 10.6 minutes later."""
    old = build()["traces"]["old-batteries"]
    assert (old["nameplateWh"], old["capacityFraction"]) == (500, 0.76)
    f = old["frames"]
    assert _at(f, 59)["utilityOn"] and not _at(f, 60)["utilityOn"]
    rows = {
        t: (_at(f, t)["predictedRuntimeMin"], _at(f, t)["actualRuntimeMin"],
            _at(f, t)["batteryWhRemaining"], _at(f, t)["chargePct"])
        for t in (60, 180, 360)
    }
    assert rows == {
        60: (13.9, 10.6, 379.4, 99.8),
        180: (11.3, 8.6, 307.7, 81.0),
        360: (7.3, 5.6, 200.2, 52.7),
    }
    assert _at(f, 695)["rackPowered"] and not _at(f, 696)["rackPowered"]
    assert round((696 - 60) / 60, 1) == 10.6


def test_the_other_two_scenarios_the_drawing_quotes():
    data = build()["traces"]
    tested = data["self-test-truth"]["frames"]
    start = next(f for f in tested if not f["utilityOn"])
    assert start["selfTested"]
    assert start["predictedRuntimeMin"] == start["actualRuntimeMin"] == 10.5
    lithium = data["chemistry-choice"]
    assert lithium["capacityFraction"] == 0.92
    start = next(f for f in lithium["frames"] if not f["utilityOn"])
    assert (start["predictedRuntimeMin"], start["actualRuntimeMin"]) == (13.9, 12.8)
    assert round(13.9 / 12.8, 2) == 1.09
