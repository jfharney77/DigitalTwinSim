"""DCI-236: the chain of temperatures the staircase draws, and the fixture its
frontend tests read. Refresh the fixture after an intended engine change with
``STAIRCASE_WRITE=1 .venv/bin/python -m pytest tests/test_staircase.py``."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from app.engine import (
    ORIENTATIONS, PAINTS, SILICON_LIMIT_C, WINDS_MS, simulate, weather_replay,
)

FIXTURE = Path(__file__).resolve().parents[2] / "frontend/src/fixtures/staircase.json"
KEYS = ("phase", "ambientC", "sinkC", "coolantC", "siliconC", "limitC",
        "headroomC", "pumpPercent")


def _check(s):
    assert s.limit_c == SILICON_LIMIT_C
    assert s.headroom_c == pytest.approx(s.limit_c - s.silicon_c, abs=0.05)
    if s.pump_percent == 0:
        assert s.sink_c == s.coolant_c == s.silicon_c
        return
    assert s.ambient_c <= s.sink_c < s.coolant_c < s.silicon_c
    assert (s.sink_c > s.ambient_c) == s.sun_on_shell


def test_the_chain_is_ordered_and_ends_at_the_limit():
    for s in simulate():
        _check(s)
    for paint in PAINTS:
        for orientation in ORIENTATIONS:
            for wind in WINDS_MS:
                _check(weather_replay(paint, orientation, wind).state)


def test_the_loop_step_recomputed_from_its_resistance():
    """At full pump in the reference breeze the loop's step is load x 0.05 K/W
    (the constant the shell is calibrated to), so the rest is the sun's."""
    by_phase = {s.phase: s for s in simulate()}
    for phase in ("hotday", "evening"):
        s = by_phase[phase]
        assert s.coolant_c - s.sink_c == pytest.approx(s.shell_watts * 0.05, abs=0.1)
    hot = by_phase["hotday"]
    assert hot.sink_c - hot.ambient_c == pytest.approx(3.2, abs=0.05)


def test_a_darker_box_takes_more_from_the_sun():
    rises = []
    for p in ("white", "gray", "dark"):
        s = weather_replay(p).state
        rises.append(s.sink_c - s.ambient_c)
    assert rises == sorted(rises) and rises[0] < rises[-1]


def test_the_frontend_fixture_is_what_the_engine_emits():
    rows = [{k: s.model_dump(by_alias=True)[k] for k in KEYS} for s in simulate()]
    if os.environ.get("STAIRCASE_WRITE"):
        FIXTURE.parent.mkdir(exist_ok=True)
        FIXTURE.write_text(json.dumps(rows, indent=1) + "\n")
    assert json.loads(FIXTURE.read_text()) == rows, "stale; see this file's docstring"
