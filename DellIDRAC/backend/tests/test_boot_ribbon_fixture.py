"""DCI-361: the boot ribbon is drawn from the served trace, and its unit tests
(frontend/test/bootRibbon.test.ts) run against a fixture. This keeps the
fixture equal to the engine, and pins the figures the ribbon shows to the
engine's own stamps."""

from __future__ import annotations

import json
from pathlib import Path

from app import engine
from app.anatomy import ANATOMY

FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "traces.json"
KEYS = (
    "step", "phase", "label", "activeRegions", "powerWatts", "elapsedSeconds",
    "managementReachable", "day", "week",
)


def _rows(trace):
    out = []
    for state in trace:
        dumped = state.model_dump(by_alias=True, exclude_none=True)
        out.append({k: dumped[k] for k in KEYS if k in dumped})
    return out


def test_fixture_matches_the_engine():
    fixture = json.loads(FIXTURE.read_text())
    assert fixture["kinds"] == {r.id: r.kind for r in ANATOMY.regions}
    assert fixture["bringUp"] == _rows(engine.simulate())
    assert fixture["rollback"] == _rows(engine.simulate_firmware_rollback())
    assert fixture["predictive"] == _rows(engine.simulate_predictive_failure())[:3]


def test_the_figures_the_ribbon_shows():
    """Recomputed here from the engine, independently of the TypeScript."""
    trace = engine.simulate()
    durations = [b.elapsed_seconds - a.elapsed_seconds for a, b in zip(trace, trace[1:])]
    assert durations == [1, 2, 3, 4, 8, 6, 6, 25, 7, 6, 6, 6, 6]
    ready = next(i for i, s in enumerate(trace) if s.phase == "ready")
    joules = sum(d * s.power_watts for d, s in zip(durations[:ready], trace[1 : ready + 1]))
    assert (trace[ready].elapsed_seconds, joules) == (80, 568)
    assert round(joules / 80, 1) == 7.1
    nic = next(i for i, s in enumerate(trace) if "nic" in s.active_regions)
    assert (nic, trace[nic].elapsed_seconds) == (9, 62)
    assert 62 / 80 == 0.775
    longest = max(range(len(durations)), key=durations.__getitem__)
    assert "Lifecycle Controller" in trace[longest + 1].label
    assert durations[longest] / 80 == 0.3125
    assert durations[longest] * trace[longest + 1].power_watts == 200


def test_the_update_trace_outage_the_ribbon_marks():
    trace = engine.simulate_firmware_rollback()
    dark = next(i for i, s in enumerate(trace) if s.management_reachable is False)
    back = next(i for i, s in enumerate(trace) if i > dark and s.management_reachable)
    assert (trace[dark].elapsed_seconds, trace[back].elapsed_seconds) == (210, 330)
    assert trace[back].management_outage_seconds == 330 - 210
