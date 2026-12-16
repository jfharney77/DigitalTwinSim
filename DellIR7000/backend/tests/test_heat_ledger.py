"""DCI-246: the computed loop rise, and the fixture the ribbon geometry's own
tests read (frontend/test/heatRibbons.test.ts).

Regenerate the fixture after an intended engine change:
    REGEN_FIXTURES=1 .venv/bin/python -m pytest -q tests/test_heat_ledger.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from app.engine import simulate
from app.looprise import COOLANT_W_PER_LPM_K_EXACT, loop_rise_k
from app.pagecopy import COOLANT_W_PER_LPM_K
from app.scenarios import branch_leak

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "frontend" / "test" / "fixtures" / "steps.json"
)
FIELDS = ("phase", "itLoadWatts", "liquidWatts", "airWatts", "flowLpm", "riseK")


def test_the_rise_holds_near_ten_kelvin_on_every_loaded_step():
    loaded = [s for s in simulate() if s.it_load_watts]
    assert [s.phase for s in loaded] == ["load", "balance", "steady"]
    for s in loaded:
        assert 9.5 <= s.rise_k <= 10.5, (s.phase, s.rise_k)
    assert [round(s.rise_k, 2) for s in loaded] == [10.05, 10.05, 10.08]


def test_there_is_no_rise_before_there_is_heat():
    for s in simulate():
        assert (s.rise_k == 0) == (s.it_load_watts == 0), s.phase
    assert loop_rise_k(0, 80) == loop_rise_k(60_000, 0) == 0


def test_rise_times_flow_gives_the_heat_back():
    for s in simulate():
        back = s.rise_k * s.flow_lpm * COOLANT_W_PER_LPM_K_EXACT
        assert back == pytest.approx(s.it_load_watts, abs=1e-6)


def test_the_page_copy_quotes_the_same_coolant_figure_rounded():
    assert COOLANT_W_PER_LPM_K == round(COOLANT_W_PER_LPM_K_EXACT)


def test_on_the_leak_trace_the_rise_counts_only_heat_the_coolant_got():
    for order in ("power-first", "valve-first"):
        for s in branch_leak(order):
            assert s.rise_k == loop_rise_k(s.liquid_watts + s.air_watts, s.flow_lpm)


def test_the_frontend_fixture_matches_the_engine():
    steps = [
        {k: s.model_dump(by_alias=True)[k] for k in FIELDS} for s in simulate()
    ]
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(json.dumps(steps, indent=1) + "\n")
    assert json.loads(FIXTURE.read_text()) == steps, "stale; see the docstring"
