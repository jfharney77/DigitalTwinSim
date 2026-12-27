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
from twinkit.units import Q, TwinUnits, check_engine, shortened

MODULES = ("engine", "airfield", "twinkit.fancontrol")

_EVENT_VALUE = {
    "set-inlet": "°C",
    "set-recirculation": "%",
    "set-blocked-intake": "%",
    "set-supply-ratio": "1",
    "set-power-cap": "W",
    "set-leak-area": "m^2",
}

SPEC = TwinUnits(
    scenario_units={
        "SimEvent.value": lambda ev: _EVENT_VALUE.get(ev.action),
        "Environment.leak_area_m2": "m^2",
    },
    module_units={"engine": {"DT": "s"}},
    # DCI-078: unit strings twinkit/unit_vocab.py does not list.
    constant_units={"aisle_fan_shutoff_pa": "Pa", "aisle_leak_area_m2": "m^2"},
    literal_units={"engine": [
        # Illustrative drive-bay temperature: fixed rises above inlet air.
        *[("t_drive_ss = inlet_eff + 8.0 + 10.0 *", v, "K") for v in (8.0, 10.0)],
        ('C("cpu_throttle_c") - 4', 4, "K"),
        ('C("gpu_throttle_c") - 4', 4, "K"),
        # Illustrative region temperatures for the chassis map.
        ("fan_air = inlet_eff + 1.0", 1.0, "K"),
        ("max(front_out, t_cpu - 25)", 25, "K"),
        ("round(front_out + 6 if powered_on", 6, "K"),
    ]},
    field_units={
        "t": "s",
        "region_temps": "°C",
        # Named ``_c`` but the exhaust's rise over inlet.
        "delta_t_c": "K",
        "mass_flow_kgps": "kg/s",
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


@pytest.mark.parametrize("label,scenario", scenarios(), ids=[s[0] for s in scenarios()])
def test_the_air_field_inputs_run_clean_in_quantity_mode(label: str, scenario: Scenario) -> None:
    report = check_engine(app=app, scenario=scenario, spec=SPEC, modules=MODULES,
                          simulate="simulate_air", label=label)
    assert report.checked > 0


def _air_field_ticks(scenario: Scenario):
    """simulate_air, then airfield.air_field on a few ticks. Every cell must
    come out an absolute temperature. ``AirInputs`` is a NamedTuple, which
    ``check_engine`` walks as a plain tuple, so its cells are checked here."""
    from app import airfield, engine
    from app.main import AIR_GEOMETRY

    trace, inputs = engine.simulate_air(scenario)
    picks = sorted({0, len(inputs) // 2, len(inputs) - 1})
    grids = []
    for i in picks:
        grid = airfield.air_field(
            inputs[i], AIR_GEOMETRY, cp=engine.C("air_cp"),
            dead_share=engine.C("air_dead_lane_flow_fraction"),
            mix=engine.C("air_lateral_mix_fraction"),
            ntu=engine.C("air_heatsink_ntu"),
            flow_exponent=engine.C("heatsink_flow_exponent"))
        for r, row in enumerate(grid):
            for c, cell in enumerate(row):
                if isinstance(cell, Q):
                    cell.check_unit("°C", f"air_field[{i}][{r}][{c}]", absolute=True)
        grids.append(grid)
    return trace, grids


def test_the_air_field_is_dimensionally_sound(monkeypatch: pytest.MonkeyPatch) -> None:
    from app import engine

    monkeypatch.setattr(engine, "_units_air_field_ticks", _air_field_ticks, raising=False)
    scenario = dict(scenarios())["kill-a-fan"]
    check_engine(app=app, scenario=scenario, spec=SPEC, modules=MODULES,
                 simulate="_units_air_field_ticks", label="kill-a-fan")
