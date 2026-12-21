"""Keeps the trace the coolant-paint tests read equal to the engine (DCI-381).

Rewrite it with ``WRITE_FIXTURES=1 pytest DellPowerSwitchSN6600``.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.engine import (
    COOLANT_CP_J_PER_KG_K,
    COOLANT_DENSITY_KG_PER_L,
    SWITCH_FLOW_LPM,
    SWITCHES_PER_RACK,
    simulate,
)

FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "rise.json"

FIELDS = {
    "step", "phase", "switches_flooded", "flow_lpm", "liquid_watts",
    "coolant_rise_c", "cycle_cost",
}


def test_the_paint_fixture_is_the_engines_trace():
    want = {"trace": [s.model_dump(by_alias=True, include=FIELDS) for s in simulate()]}
    if os.environ.get("WRITE_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(json.dumps(want, indent=1) + "\n")
    assert json.loads(FIXTURE.read_text()) == want


def test_the_rises_the_map_draws():
    """The four rises the map colours by, as the engine serves them.

    DCI-381's own table (0.3, 2.1, 7.9, 9.0 K) was worked by hand with
    1.02 kg/L and 3.80 kJ/(kg K). The engine reads twinkit.fluids at 40 C
    (3.903 kJ/(kg K)), which gives a smaller rise for the same watts.
    """
    by_phase = {s.phase: s for s in simulate()}
    assert {p: by_phase[p].coolant_rise_c for p in ("power", "nos", "linktrain", "traffic", "steady")} == {
        "power": 0.3, "nos": 2.0, "linktrain": 7.7, "traffic": 8.7, "steady": 8.7,
    }
    assert {p: by_phase[p].liquid_watts for p in ("power", "nos", "linktrain", "steady")} == {
        "power": 960, "nos": 6_080, "linktrain": 23_392, "steady": 26_400,
    }


def test_the_rises_recomputed_without_the_engines_function():
    """Q = m_dot cp dT from the constants, not from coolant_rise_c."""
    flow = SWITCHES_PER_RACK * SWITCH_FLOW_LPM
    watts_per_kelvin = flow / 60.0 * COOLANT_DENSITY_KG_PER_L * COOLANT_CP_J_PER_KG_K
    assert 3_020 < watts_per_kelvin < 3_030
    for s in simulate():
        if s.flow_lpm == flow:
            assert abs(s.liquid_watts / watts_per_kelvin - s.coolant_rise_c) <= 0.05, s.phase


def test_the_fill_is_the_longest_dwell_and_floods_all_eight():
    """What the fill front is drawn from."""
    trace = simulate()
    fill = next(s for s in trace if s.phase == "fill")
    assert fill.cycle_cost == max(s.cycle_cost for s in trace) == 6
    assert fill.switches_flooded == SWITCHES_PER_RACK
    assert trace[fill.step - 1].switches_flooded == 0
