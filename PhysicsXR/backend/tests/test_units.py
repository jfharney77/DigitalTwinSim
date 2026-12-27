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

MODULES = ("engine",)

_EVENT_VALUE = {
    "set-inlet": "°C",
    "set-filter-months": "month",
    "voltage-sag": "%",
}

SPEC = TwinUnits(
    scenario_units={
        "SimEvent.value": lambda ev: _EVENT_VALUE.get(ev.action),
        "SimEvent.seconds": "s",
        "ServerConfig.cable_ohm": "Ω",
        "ServerConfig.battery_ah": "A*h",
    },
    module_units={"engine": {
        "DT": "s", "SECONDS_PER_HOUR": "s/h", "ONE_VOLT": "V", "ONE_PCT": "%",
    }},
    literal_units={"engine": [
        # The feed at full voltage is 100% of nominal (``v_pct = 100.0``, a
        # plain default); the same line's literal ``/ 100.0`` is percent to
        # fraction and stays a conversion.
        ("input_v = nominal_v * v_pct / 100.0", 100.0, "%", "value"),
        # Illustrative drive-bay temperature: fixed rises above inlet air.
        *[("t_drive_ss = inlet_eff + 8.0 + 10.0 *", v, "K") for v in (8.0, 10.0)],
        ('C("cpu_throttle_c") - 4', 4, "K"),
        ('C("accel_throttle_c") - 4', 4, "K"),
        # Illustrative region temperatures for the chassis map.
        ("fan_air = inlet_eff + 1.0", 1.0, "K"),
        ("round(t_cpu - 25 if powered_on", 25, "K"),
        ("round(front_out + 6 if powered_on", 6, "K"),
    ]},
    field_units={
        "t": "s",
        "region_temps": "°C",
        "input_current_a": "A",
        # Named ``_c`` but the exhaust's rise over inlet.
        "delta_t_c": "K",
    },
    unitless_fields={"psu_efficiency"},
)


def scenarios() -> list[tuple[str, Scenario]]:
    return [(label, shortened(s)) for label, s in
            [("default", Scenario())] + [(g.id, g.scenario) for g in GUIDED_SCENARIOS]]


@pytest.mark.parametrize("label,scenario", scenarios(), ids=[s[0] for s in scenarios()])
def test_every_scenario_runs_clean_in_quantity_mode(label: str, scenario: Scenario) -> None:
    report = check_engine(app=app, scenario=scenario, spec=SPEC, modules=MODULES,
                          label=label)
    assert report.checked > 0
