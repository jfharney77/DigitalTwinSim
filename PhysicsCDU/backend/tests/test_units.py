"""DCI-030: the engine's units check themselves.

Every scenario the app ships runs twice: once with floats, once with each
constant, each declared scenario input and the engine's declared module
numbers carried as a ``twinkit.units.Q``. The quantity run must reproduce
the float run exactly, raise on no dimensionally invalid ``+``, ``-`` or
comparison, and leave every ``SimState`` and ``Summary`` field in the unit
its name promises. See ``twinkit/units.py``.
"""

from __future__ import annotations

import pytest

import app
from app.models import Scenario
from app.presets import GUIDED_SCENARIOS
from twinkit.units import TwinUnits, check_engine, shortened

MODULES = ("engine", "hx")

_EVENT_VALUE = {
    "set-util": "%",
    "set-facility-supply": "°C",
    "set-dew-point": "°C",
    "set-min-supply": "°C",
    "set-facility-flow-cap": "%",
    "set-fouling": "%",
}

SPEC = TwinUnits(
    scenario_units={
        "SimEvent.value": lambda ev: _EVENT_VALUE.get(ev.action),
    },
    module_units={"engine": {
        "DT": "s",
        "AMBIENT_C": "°C",
        "SUPPLY_RUNAWAY_C": "°C",
    }},
    literal_units={"engine": [
        # The pump body runs a fixed 1 K above the coolant it moves.
        ("else sec_ret + 1.0", 1.0, "K"),
        ("supply_ss > target_c + 0.01", 0.01, "K"),
    ]},
    field_units={
        "t": "s",
        # Named ``_c`` but each is a temperature difference.
        "approach_c": "K",
        "hot_end_gap_c": "K",
        "fac_dt_c": "K",
        "dew_margin_c": "K",
        "region_temps": "°C",
    },
    unitless_fields={"hx_ntu", "hx_effectiveness"},
)


def scenarios() -> list[tuple[str, Scenario]]:
    return [(label, shortened(s)) for label, s in
            [("default", Scenario())] + [(g.id, g.scenario) for g in GUIDED_SCENARIOS]]


@pytest.mark.parametrize("label,scenario", scenarios(), ids=[s[0] for s in scenarios()])
def test_every_scenario_runs_clean_in_quantity_mode(label: str, scenario: Scenario) -> None:
    report = check_engine(app=app, scenario=scenario, spec=SPEC, modules=MODULES,
                          label=label)
    assert report.checked > 0
