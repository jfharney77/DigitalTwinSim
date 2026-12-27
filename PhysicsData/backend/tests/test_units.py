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

# FINDING (strict xfail below): the pipeline's backlog is carried in TB/h.
# Each tick adds a stage's inflow rate to its backlog and keeps the excess
# rate as the new backlog, with no ``* DT_H``; it is a volume only because
# the tick is exactly one hour. The freshness lag (backlog / throughput) then
# comes out a pure number. Declared here so the rest of the engine is still
# checked.
_BACKLOG_FINDING = {
    "stage_backlogs_tb": "TB/h",
    "freshness_lag_h": "1",
    "peak_freshness_lag_h": "1",
}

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
        **_BACKLOG_FINDING,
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


@pytest.mark.xfail(strict=True, raises=DimensionError, reason=(
    "FINDING: engine.py:149-153 adds a stage's inflow (TB/h) to its backlog "
    "and stores the excess rate as the backlog, with no * DT_H, so "
    "stage_backlogs_tb is TB/h and freshness_lag_h (engine.py:158) is a pure "
    "number. Exact only because DT_H is 1 h; fixing it changes no number."))
def test_finding_the_backlog_is_a_rate_not_a_volume() -> None:
    spec = dataclasses.replace(SPEC, field_units={
        k: v for k, v in SPEC.field_units.items() if k not in _BACKLOG_FINDING})
    check_engine(app=app, scenario=shortened(Scenario()), spec=spec, modules=MODULES)


def test_the_finding_declaration_is_what_keeps_the_backlog_clean() -> None:
    # Guard against the xfail above passing for the wrong reason.
    with pytest.raises(UnitError):
        test_finding_the_backlog_is_a_rate_not_a_volume()
