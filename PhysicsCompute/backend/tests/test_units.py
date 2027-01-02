"""DCI-030: the engine's units check themselves.

Every scenario the app ships runs twice: once with floats, once with each
constant, each declared scenario input and the engine's declared module
numbers carried as a ``twinkit.units.Q``. The quantity run must reproduce
the float run exactly, raise on no dimensionally invalid ``+``, ``-`` or
comparison, and leave every ``SimState`` and ``Summary`` field in the unit
its name promises. See ``twinkit/units.py``.
"""

from __future__ import annotations

import dataclasses

import pytest

import app
from app.models import Scenario
from app.presets import GUIDED_SCENARIOS
from twinkit.units import (
    DimensionError, ScaleError, TwinUnits, UnitError, check_engine, shortened,
)

MODULES = ("engine", "pace", "fatigue")

_EVENT_VALUE = {
    "set-inlet": "°C",
    "set-data-feed": "%",
    "set-coolant-supply": "°C",
    "degrade-pump": "1",
}

SPEC = TwinUnits(
    scenario_units={
        "SimEvent.value": lambda ev: _EVENT_VALUE.get(ev.action),
    },
    # ``hgx_preheat_c`` is written in °C but is a rise above inlet air.
    delta_constants={"hgx_preheat_c"},
    literal_units={"engine": [
        ("C(\"pump_w_max\") * (flow_lpm / 240.0)", 240.0, "L/min"),
        ("coolant_return + 5.0", 5.0, "K"),
        # Illustrative region temperatures: fixed rises above inlet air.
        *[("round(amb", v, "K") for v in (2, 8, 10, 12, 15, 18)],
        ("t_cpu - 20", 20, "K"),
        ("t_gpu[0] - 8", 8, "K"),
        ('C("gpu_throttle_c") - 4', 4, "K"),
        # Minutes to seconds, in the loop's mass flow.
        ("m_dot = max(flow_lpm, 1.0) / 60.0", 60.0, "s/min"),
    ]},
    module_units={"engine": {
        "DT": "s", "ZERO_C": "°C", "KELVIN": "K"}},
    field_units={
        "t": "s",
        # Named ``_c`` but a rise, not a temperature.
        "coolant_delta_t_c": "K",
        # Named ``_c`` but degrees left below the throttle line (DCI-096).
        "seat_headroom_c": "K",
        "region_temps": "°C",
        "gpu_hours_wasted": "h",
        "joules_per_token": "J",
        "best_tokens_per_joule": "1/J",
        "throughput_free_tokens_per_joule": "1/J",
    },
    unitless_fields={
        "psu_efficiency", "tokens_total", "best_pace", "best_clamp",
        "pace_sync", "pace_independent", "clock_by_position", "pace_by_position",
        "fatigue_open_ref", "fatigue_closed_ref",
    },
)


def scenarios() -> list[tuple[str, Scenario]]:
    return [(label, shortened(s)) for label, s in
            [("default", Scenario())] + [(g.id, g.scenario) for g in GUIDED_SCENARIOS]]


def _liquid() -> Scenario:
    return dict(scenarios())["populate"]


@pytest.mark.parametrize("label,scenario", scenarios(), ids=[s[0] for s in scenarios()])
def test_every_scenario_runs_clean_in_quantity_mode(label: str, scenario: Scenario) -> None:
    report = check_engine(app=app, scenario=scenario, spec=SPEC, modules=MODULES,
                          label=label)
    assert report.checked > 0


def test_a_heat_capacity_copied_in_kilojoules_is_caught_by_name() -> None:
    """DCI-030 §4: PhysicsCDU's ``cp_water`` (4.186 kJ/(kg·K)) copied into
    this engine, which works in watts. The float run's coolant rise comes out
    1000 times too large; the quantity run refuses to add a millikelvin-scale
    rise to a supply temperature and names the constant."""
    assert _liquid().config.product == "xe9712"
    with pytest.raises(ScaleError) as err:
        check_engine(app=app, scenario=_liquid(), spec=SPEC, modules=MODULES,
                     overrides={"water_cp": (4.186, "kJ/(kg·K)")})
    assert "water_cp" in str(err.value)
