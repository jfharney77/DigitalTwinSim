"""DCI-030: the engine's units check themselves.

Every scenario the app ships runs twice: once with floats, once with each
constant, each declared scenario input and ``DT`` carried as a
``twinkit.units.Q``. The quantity run must reproduce the float run exactly,
raise on no dimensionally invalid ``+``, ``-`` or comparison, and leave every
``SimState`` and ``Summary`` field in the unit its name promises. See
``twinkit/units.py``.
"""

from __future__ import annotations

import pytest

import app
from app.models import Scenario
from app.presets import GUIDED_SCENARIOS
from twinkit.units import ScaleError, TwinUnits, UnitError, check_engine, shortened

MODULES = ("engine", "battery")

_EVENT_VALUE = {"set-load": "W"}

SPEC = TwinUnits(
    scenario_units={
        # An event's value is watts for set-load and unused otherwise.
        "SimEvent.value": lambda ev: _EVENT_VALUE.get(ev.action),
        # DCI-389: the fault loop is closed-form in coordination.py, on plain
        # numbers (volts over ohms, checked by its own tests), so its inputs
        # stay plain here.
        "RackConfig.whip_length_m": None,
        "RackConfig.whip_mm2": None,
        "RackConfig.source_ohm": None,
        # DCI-300: the inrush is amperes against the breaker's instant trip;
        # the delays and the boot length are whole engine steps (restart.py
        # counts steps, not seconds), so they stay plain.
        "PowerOnProfile.inrush_peak_a": "A",
        "PowerOnProfile.inrush_ms": None,
        "PowerOnProfile.boot_s": None,
        "RackLoad.on_delay_s": None,
    },
    module_units={"engine": {"DT": "s", "RUNTIME_CAP_MIN": "min"}},
    field_units={
        "t": "s",
        "battery_wh_remaining": "Wh",
        "predicted_runtime_min_at_failure": "min",
        "actual_runtime_min_survived": "min",
        "cell_voltage": "V",
        "battery_current_a": "A",
        "mean_amps_60s": "A",
        "rms_amps_60s": "A",
    },
    unitless_fields={
        "battery_capacity_fraction",
        # DCI-088: ratios and indices of the harmonic profile.
        "neutral_vs_phase", "displacement_pf", "true_pf", "k_factor",
        # DCI-113: the breaker's rise as a fraction of its trip line.
        "breaker_theta", "worst_breaker_theta",
    },
)


def scenarios() -> list[tuple[str, Scenario]]:
    return [(label, shortened(s)) for label, s in
            [("default", Scenario())] + [(g.id, g.scenario) for g in GUIDED_SCENARIOS]]


@pytest.mark.parametrize("label,scenario", scenarios(), ids=[s[0] for s in scenarios()])
def test_every_scenario_runs_clean_in_quantity_mode(label: str, scenario: Scenario) -> None:
    report = check_engine(app=app, scenario=scenario, spec=SPEC, modules=MODULES,
                          label=label)
    assert report.checked > 0


def test_a_power_factor_entered_as_a_percent_is_caught_by_name() -> None:
    """DCI-030 §4: a power factor stored as 98 with unit ``%`` while the
    engine divides by it as a fraction. The float run quietly draws a
    hundredth of the current; the quantity run sees amperes off by 100 and
    names the constant."""
    with pytest.raises(UnitError) as err:
        check_engine(app=app, scenario=Scenario(), spec=SPEC, modules=MODULES,
                     overrides={"power_factor": (98.0, "%")})
    assert isinstance(err.value, ScaleError)
    assert "power_factor" in str(err.value)
