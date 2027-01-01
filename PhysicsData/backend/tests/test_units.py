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
    OUTPUT_SUFFIXES, DimensionError, TwinUnits, UnitError, check_engine, shortened,
)

MODULES = ("engine",)

SPEC = TwinUnits(
    # ``_tbh`` is this twin's throughput suffix: terabytes per hour.
    suffixes={**OUTPUT_SUFFIXES, "_tbh": "TB/h"},
    scenario_units={
        # The detector's threshold in standard deviations, not kelvin.
        "anomaly_k": None,
        # DCI-099: a seed is a key, not a quantity.
        "noise_seed": None,
    },
    literal_units={"engine": [
        # The "no forecast" sentinel is a number of days.
        ("999.0", 999.0, "day"),
        # Capacity risk: fill above 70% scaled over the last 30 points.
        ("max(0.0, array_fill - 70.0) / 30.0", 70.0, "%"),
        ("max(0.0, array_fill - 70.0) / 30.0", 30.0, "%"),
        # The map shades the forecast region 10% per day of forecast error.
        ("forecast_error * 10.0", 10.0, "%/day"),
    ]},
    module_units={"engine": {"DT_H": "h"}},
    field_units={
        "region_load": "%",
        "health_score_worst": "%",
        "health_score_mean": "%",
        "health_components": "%",
        "days_to_full_forecast": "day",
        # DCI-085: the check fit and the reported range are days too.
        "days_to_full_check": "day",
        "days_to_full_low": "day",
        "days_to_full_high": "day",
    },
    # DCI-099: the metric, its detector statistic and the limit are in
    # standard deviations of the noise: pure numbers.
    unitless_fields={"metric_value", "detector_stat", "detector_limit"},
)


def scenarios() -> list[tuple[str, Scenario]]:
    return [(label, shortened(s)) for label, s in
            [("default", Scenario())] + [(g.id, g.scenario) for g in GUIDED_SCENARIOS]]


def _params() -> list:
    out = []
    for label, scenario in scenarios():
        out.append(pytest.param(label, scenario, id=label))
    return out


@pytest.mark.parametrize("label,scenario", _params())
def test_every_scenario_runs_clean_in_quantity_mode(label: str, scenario: Scenario) -> None:
    report = check_engine(app=app, scenario=scenario, spec=SPEC, modules=MODULES,
                          label=label)
    assert report.checked > 0
