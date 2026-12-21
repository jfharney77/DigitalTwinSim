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
    "set-brightness": "%",
    "set-dimming": "1",
    "hub-plug": "W",
    "set-auto-brightness": "1",
    "set-seat": "cm",
}

SPEC = TwinUnits(
    scenario_units={
        "SimEvent.value": lambda ev: _EVENT_VALUE.get(ev.action),
        # ``kgco2`` carries no suffix the table knows: carbon per kWh.
        "Lifecycle.grid_kgco2_per_kwh": "kgCO2e/kWh",
        # DCI-312: the seat is a length; ``_cm`` is not a suffix the table knows.
        "DisplayConfig.seat_cm": "cm",
    },
    # DCI-397: the room's light stays a plain number (lux), as the sensor law
    # reads it; the Lambertian 1/π carries the luminance it turns into.
    # DCI-312: the seat in cm meets a width and a radius in mm through
    # MM_PER_CM, so only pure ratios reach the trigonometry in viewing.py.
    module_units={"engine": {"DT": "s", "NITS_PER_LUX": "cd/m^2",
                             "MM_PER_CM": "mm/cm", "SEAT_MIN_CM": "cm",
                             "SEAT_MAX_CM": "cm"}},
    # DCI-132: the sensor's range shift is in points of the brightness
    # slider, which this engine carries as a plain number (brightness_pct
    # is never a quantity here), so the shift is a plain number too.
    constant_units={"als_range_shift_pct": "1"},
    field_units={
        "t": "s",
        # Named ``_kg`` but carbon, its own base dimension, not mass.
        "embodied_kg": "kgCO2e",
        "use_kg": "kgCO2e",
        "lifetime_kg": "kgCO2e",
        # Energy a year: on-hours and standby hours are per year.
        "annual_kwh": "kWh/year",
        # TI-032: luminance.
        "peak_nits": "cd/m^2",
        # DCI-397: what the viewer sees.
        "white_nits": "cd/m^2",
        "reflected_nits": "cd/m^2",
        "black_nits": "cd/m^2",
        # DCI-312: where the viewer sits.
        "seat_cm": "cm",
    },
    unitless_fields={"lit_fraction", "zones_lit", "contrast_seen",
                     "contrast_seen_low", "contrast_seen_high",
                     "contrast_ordinary_ips",
                     # DCI-312: angles in degrees and contrasts are pure
                     # numbers; the shares are fractions of the width.
                     "edge_angle_deg", "flat_edge_angle_deg", "edge_contrast",
                     "flat_edge_contrast", "share_above_1500",
                     "flat_share_above_1500"},
)


def scenarios() -> list[tuple[str, Scenario]]:
    return [(label, shortened(s)) for label, s in
            [("default", Scenario())] + [(g.id, g.scenario) for g in GUIDED_SCENARIOS]]


@pytest.mark.parametrize("label,scenario", scenarios(), ids=[s[0] for s in scenarios()])
def test_every_scenario_runs_clean_in_quantity_mode(label: str, scenario: Scenario) -> None:
    report = check_engine(app=app, scenario=scenario, spec=SPEC, modules=MODULES,
                          label=label)
    assert report.checked > 0
