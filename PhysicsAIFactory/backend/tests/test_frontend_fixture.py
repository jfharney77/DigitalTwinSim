"""The frontend's coupling-gauge tests (frontend/test/factoryCouplings.test.ts,
DCI-031) run against traces saved from this engine. This test keeps the saved
file equal to what the engine emits today, so the node tests can never pass on
a stale trace, and it doubles as a pin on the default trace: any change to a
number in it fails here first.

Regenerate after a deliberate engine change:
    REGEN_FIXTURES=1 python3 -m pytest -q -p no:cacheprovider \\
        PhysicsAIFactory/backend/tests/test_frontend_fixture.py
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

from app.engine import simulate
from app.models import Scenario, SimEvent
from app.presets import FACTORY, FRONTIER_LLM, GUIDED_SCENARIOS

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "frontend" / "test" / "fixtures" / "traces.json"
)

# sha256 of the default trace (GET /api/simulate: the balanced factory, the
# frontier-LLM job, 480 h), camelCase, compact separators, sorted keys.
DEFAULT_TRACE_SHA256 = "9522deebdd290afe938f7c7db6fcc614c662c2a5d7fa94cc8d5ca06e8808d565"
# The same trace without ``clockFraction``: the digest this pin held before
# DCI-084 added that field. The default run is never capped, so nothing else
# in it may move.
DEFAULT_TRACE_SHA256_BEFORE_CLOCK = (
    "97c038485da8b59a55fa96195195236c7e8692c0b83691f3204c42e801015fba"
)


def _dump(trace) -> list[dict]:
    return [s.model_dump(by_alias=True) for s in trace]


def build() -> dict:
    guided = {g.id: g.scenario for g in GUIDED_SCENARIOS}
    default, _, _ = simulate(Scenario(config=FACTORY, job=FRONTIER_LLM, duration_h=480))
    starved, _, _ = simulate(guided["starved-cluster"])
    warm, _, _ = simulate(guided["warm-day"])
    stand_up = guided["stand-up"]
    failed, _, _ = simulate(stand_up.model_copy(update={
        "events": [SimEvent(at_h=300, action="fail-gpus", value=144)],
    }))
    return {
        "racks": FACTORY.compute.racks,
        "gpusPerRack": FACTORY.compute.gpus_per_rack,
        "default": _dump(default),
        # One fed hour, one starved hour, one capped hour, one failure hour.
        "fedHour": _dump(default)[300],
        "starvedHour": _dump(starved)[300],
        "cappedHour": _dump(warm)[300],
        "failedHour": _dump(failed)[300],
        "failedRacks": stand_up.config.compute.racks,
        "failedGpusPerRack": stand_up.config.compute.gpus_per_rack,
    }


def _text(data: dict) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n"


def test_the_saved_traces_are_what_the_engine_emits():
    data = build()
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(_text(data), encoding="utf-8")
    assert FIXTURE.read_text(encoding="utf-8") == _text(data), (
        "frontend/test/fixtures/traces.json is stale; see this file's docstring"
    )


def test_the_default_trace_is_pinned():
    default = build()["default"]
    digest = hashlib.sha256(
        json.dumps(default, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    assert digest == DEFAULT_TRACE_SHA256
    assert all(row["clockFraction"] == 1.0 for row in default)
    stripped = [{k: v for k, v in row.items() if k != "clockFraction"} for row in default]
    assert hashlib.sha256(
        json.dumps(stripped, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest() == DEFAULT_TRACE_SHA256_BEFORE_CLOCK


def test_the_fixture_hours_show_what_their_names_say():
    data = build()
    assert data["fedHour"]["storageSupplyGbps"] >= data["fedHour"]["storageDemandGbps"] > 0
    assert data["starvedHour"]["storageSupplyGbps"] < data["starvedHour"]["storageDemandGbps"]
    assert data["cappedHour"]["powerCapped"] is True
    assert data["failedHour"]["gpusOnline"] < data["failedHour"]["gpusInstalled"]
