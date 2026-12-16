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

MODULES = ("engine", "fanbill")

_EVENT_VALUE = {
    "set-inlet": "°C",
    # ``reassign-storage`` carries a slot number.
    "reassign-storage": None,
    # ``pull-sled`` carries a yes/no: is a blank fitted.
    "pull-sled": None,
}

SPEC = TwinUnits(
    scenario_units={
        "SimEvent.value": lambda ev: _EVENT_VALUE.get(ev.action),
    },
    # ``storage_rise_c`` is written in °C but is a drive-body rise above the
    # slot's air.
    delta_constants={"storage_rise_c"},
    module_units={"engine": {"DT": "s"}},
    literal_units={"engine": [
        # An empty chassis has no hottest sled; ``err = -100.0`` is a large
        # negative temperature error that drives the fans to their floor.
        ('rpm + C("fan_kp") * err', -100.0, "K"),
        ('C("sled_throttle_c") - 4', 4, "K"),
        # Illustrative region temperatures for the chassis map.
        ("fan_air = env.inlet_c + 1.0", 1.0, "K"),
        ("round(env.inlet_c + 6 if powered_on", 6, "K"),
        ("round(env.inlet_c + 14 if powered_on", 14, "K"),
    ]},
    field_units={
        "t": "s",
        "region_temps": "°C",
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
