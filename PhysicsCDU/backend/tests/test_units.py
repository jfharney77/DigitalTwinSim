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

MODULES = ("engine", "hx", "ridethrough")

_EVENT_VALUE = {
    "set-util": "%",
    "set-facility-supply": "°C",
    "set-dew-point": "°C",
    "set-min-supply": "°C",
    "set-facility-flow-cap": "%",
    "set-fouling": "%",
    # Ride-through: the restart estimate.
    "chiller-trip": "s",
    "utility-loss": "s",
    # The manifold: a branch-resistance multiplier, a pure number.
    "set-branch-fouling": None,
    # The strainer (TI-045): a resistance multiplier too.
    "set-strainer": None,
}

SPEC = TwinUnits(
    scenario_units={
        "SimEvent.value": lambda ev: _EVENT_VALUE.get(ev.action),
        "Manifold.branch_dp_kpa": "kPa",
    },
    module_units={"engine": {
        "DT": "s",
        "AMBIENT_C": "°C",
        "SUPPLY_RUNAWAY_C": "°C",
        "ZERO_C": "°C",
        "MIN_FACILITY_L": "L",
        # The coolant table is indexed by a plain number of degrees.
        "KELVIN": "K",
        "COOLANT_LO_C": "°C",
        "COOLANT_HI_C": "°C",
        # The manifold's boundary (DCI-068): plain numbers cross it.
        "LPM": "L/min",
        "KPA": "kPa",
        "MM": "mm",
        "METRE": "m",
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
        # The manifold (DCI-068).
        "manifold_dp_kpa": "kPa",
        "bank_flow_lpm": "L/min",
        "bank_outlet_c": "°C",
        "bank_chip_c": "°C",
        "manifold_hydraulic_w": "W",
        "flow_spread_pct": "%",
        # The strainer's gauges (TI-045).
        "strainer_dp_kpa": "kPa",
        "hx_dp_kpa": "kPa",
        "pump_head_kpa": "kPa",
    },
    unitless_fields={"hx_ntu", "hx_effectiveness", "manifold_epsilon",
                     "worst_bank", "hottest_bank"},
)


def _ride_through(tank: str, policy: str) -> Scenario:
    """A small volume, so the valve runs out of travel, the facility water
    passes its limit and (layered) the first pass ends inside the short run."""
    return Scenario.model_validate({
        "config": {"outagePolicy": policy},
        "environment": {"facilityVolumeL": 150, "tank": tank},
        "durationS": 420,
        "events": [{"atS": 30, "action": "chiller-trip", "value": 300},
                   {"atS": 360, "action": "chiller-restore"}],
    })


EXTRA = [
    ("ride-through-mixed", _ride_through("mixed", "hold-target")),
    ("ride-through-stratified", _ride_through("stratified", "hold-target")),
    ("ride-through-mixed-flat-cap", _ride_through("mixed", "flat-cap")),
    # The strainer with the manifold, and without it. (Not the pump-curve
    # closure: its calibration does not run in quantity mode.)
    ("strainer-manifold", Scenario.model_validate({
        "strainer": {"multiplier": 12}, "manifold": {},
        "durationS": 60,
        "events": [{"atS": 30, "action": "set-strainer", "value": 20}]})),
    ("strainer-flow", Scenario.model_validate({
        "durationS": 60,
        "events": [{"atS": 30, "action": "set-strainer", "value": 14}]})),
]


def scenarios() -> list[tuple[str, Scenario]]:
    return [(label, shortened(s)) for label, s in
            [("default", Scenario())] + [(g.id, g.scenario) for g in GUIDED_SCENARIOS]
            + EXTRA]


@pytest.mark.parametrize("label,scenario", scenarios(), ids=[s[0] for s in scenarios()])
def test_every_scenario_runs_clean_in_quantity_mode(label: str, scenario: Scenario) -> None:
    report = check_engine(app=app, scenario=scenario, spec=SPEC, modules=MODULES,
                          label=label)
    assert report.checked > 0
