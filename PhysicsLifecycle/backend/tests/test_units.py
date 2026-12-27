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
import app.engine
from app.models import Scenario
from app.presets import GUIDED_SCENARIOS
from twinkit.units import (
    Q, DimensionError, TwinUnits, UnitError, check_engine, q, shortened,
)

MODULES = ("engine", "breakeven")

_EVENT_VALUE = {
    "deploy-sites": "1",
    "heatwave": "°C",
}

# FINDING (strict xfail below): a year's use carbon is spread per tick as
# annual_kwh / 365 with no ``* DT_D``. Declared here as "ticks per year" so
# the rest of the carbon ledger is still checked.
_USE_FINDING = ("use_cum += cfg.annual_kwh / 365.0", 365.0, "1/year")

SPEC = TwinUnits(
    scenario_units={
        "SimEvent.value": lambda ev: _EVENT_VALUE.get(ev.action),
        # Energy a year: the suffix says kWh.
        "LifecycleConfig.annual_kwh": "kWh/year",
        # Thousands of subscribers per site; the ``_k`` is not kelvin.
        "LifecycleConfig.subscribers_per_site_k": "1",
        # A count, carried as a quantity so ``sites * 24.0`` is typed.
        "LifecycleConfig.sites": "1",
    },
    module_units={"engine": {"DT_D": "day"}},
    literal_units={"engine": [
        _USE_FINDING,
        ("heat_until = t + 3", 3, "day"),
        ("down_until.append(t + 3 + mttr / 24.0)", 3, "day"),
        ("updating_until = t + 2", 2, "day"),
        ("updating_until = t + 7", 7, "day"),
        ("outage_site_hours += lost * (72.0 + mttr)", 72.0, "h"),
        ("hours_cum += sites * 0.1", 0.1, "h"),
        ("hours_cum += sites * (0.5 if", 0.5, "h"),
        ("hours_cum += sites * (0.5 if", 1.5, "h"),
        ("outage_site_hours += sites * 0.5", 0.5, "h"),
        # Site-hours: each site is on the air 24 h a tick.
        ("site_hours += sites * 24.0", 24.0, "h"),
        # The integration gauge: 50 h of work is one percent.
        ('"integration": round(min(100.0, hours_cum / 50.0)', 50.0, "h/%"),
        # Whole years in the run: a count of years, used as a loop bound.
        # The environment gauge: degrees above a 22 °C day, 3 % per kelvin.
        ("(ambient - 22.0) * 3.0", 22.0, "°C"),
        ("(ambient - 22.0) * 3.0", 3.0, "%/K"),
        ("horizon = max(1, scenario.duration_d // 365)", 365, "day"),
    ]},
    # ``(1 - gamma) ** bought`` compounds once per whole year: gamma is the
    # fraction per one-year step, a pure number, as breakeven.py uses it.
    constant_units={"device_efficiency_gain_per_year": "1"},
    field_units={
        "Replacement.efficiency_gain_per_year": "1",
        "subscribers_served_k": "1",
        # Named ``_kg`` but carbon, its own base dimension, not mass.
        "embodied_kg_cum": "kgCO2e",
        "use_kg_cum": "kgCO2e",
        "total_carbon_kg": "kgCO2e",
        "carbon_per_useful_year": "kgCO2e/year",
        "expected_carbon_per_useful_year": "kgCO2e/year",
        "SecondLife.expected_total_carbon_kg": "kgCO2e",
        "Replacement.embodied_kg": "kgCO2e",
        "Replacement.embodied_low_kg": "kgCO2e",
        "Replacement.embodied_high_kg": "kgCO2e",
        "Replacement.max_saving_kg": "kgCO2e",
        "Replacement.displaced_kg": "kgCO2e",
        "Replacement.best_refresh_kg": "kgCO2e",
        "Replacement.use_kg_per_year": "kgCO2e/year",
        # Whole years in the run, a count (see the ``// 365`` above).
        "Replacement.horizon_years": "1",
        "integration_hours_cum": "h",
        "integration_hours": "h",
        "region_load": "%",
    },
    unitless_fields={
        "sites_total", "sites_up", "breakeven_saving", "breakeven_saving_low",
        "breakeven_saving_high", "breakeven_saving_displaced",
    },
)


def scenarios() -> list[tuple[str, Scenario]]:
    return [(label, shortened(s)) for label, s in
            [("default", Scenario())] + [(g.id, g.scenario) for g in GUIDED_SCENARIOS]]


_REAL_BEST_REFRESH = app.engine.best_refresh


def _best_refresh_in_years(e, u, gamma, horizon_years):
    """HARNESS workaround: breakeven.py counts years with ``range`` (plain
    ints), so ``use_kg_per_year * ... * years`` at breakeven.py:72 cannot
    come out in kgCO2e. Multiplying ``u`` by one year (exactly 1.0, so the
    numbers are unchanged) gives those counts their unit."""
    if isinstance(u, Q):
        u = u * q(1.0, "year")
    return _REAL_BEST_REFRESH(e, u, gamma, horizon_years)


@pytest.fixture
def year_counts(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(app.engine, "best_refresh", _best_refresh_in_years)


# The circular-economy scenarios (a laptop, not a telecom fleet).
_CIRCULAR = {"sealed-vs-serviceable", "grid-matters", "battery-year", "keep-or-replace"}

# FINDING: the ledger gauge is min(100, carbon per useful year).
_LEDGER_FINDING = (
    "FINDING: engine.py:356 region_load['ledger'] = min(100.0, cpy) reads "
    "kgCO2e per useful year directly as a percentage (1 % per kgCO2e/year, "
    "pinned at 100 above 100 kgCO2e/year)")


def _params() -> list:
    return [pytest.param(label, s, id=label, marks=(
        [pytest.mark.xfail(strict=True, raises=UnitError, reason=_LEDGER_FINDING)]
        if label in _CIRCULAR else []))
        for label, s in scenarios()]


@pytest.mark.parametrize("label,scenario", _params())
def test_every_scenario_runs_clean_in_quantity_mode(
        label: str, scenario: Scenario, year_counts: None) -> None:
    report = check_engine(app=app, scenario=scenario, spec=SPEC, modules=MODULES,
                          label=label)
    assert report.checked > 0


@pytest.mark.parametrize("label", sorted(_CIRCULAR))
def test_circular_scenarios_have_only_the_known_problems(label: str, year_counts: None) -> None:
    """Every arithmetic check still raises; only the ledger gauge (the
    finding above) is collected instead of raised. Run at
    full length (about 2 s each), because the device's life events, the
    hand-off and the second life all fall after ``shortened``'s 60 ticks."""
    full = {g.id: g.scenario for g in GUIDED_SCENARIOS}[label]
    report = check_engine(app=app, scenario=full, spec=SPEC,
                          modules=MODULES, label=label, collect=True)
    assert report.checked > 0
    assert set(report.problems) == {"region_load"}
    assert "region_load['ledger']" in report.problems["region_load"]


def _circular() -> Scenario:
    return dict(scenarios())["battery-year"]


@pytest.mark.xfail(strict=True, raises=DimensionError, reason=(
    "FINDING: engine.py:267 adds annual_kwh / 365 * grid, a use-carbon rate "
    "per day, to use_cum (kgCO2e) with no * DT_D. Right only because one "
    "tick is one day."))
def test_finding_use_carbon_is_a_rate_added_without_the_timestep(year_counts: None) -> None:
    honest = ("use_cum += cfg.annual_kwh / 365.0", 365.0, "day/year")
    spec = dataclasses.replace(SPEC, literal_units={"engine": [
        honest if e is _USE_FINDING else e for e in SPEC.literal_units["engine"]]})
    check_engine(app=app, scenario=_circular(), spec=spec, modules=MODULES)


@pytest.mark.xfail(strict=True, raises=DimensionError, reason=_LEDGER_FINDING)
def test_finding_the_ledger_gauge_reads_carbon_as_percent(year_counts: None) -> None:
    report = check_engine(app=app, scenario=_circular(), spec=SPEC,
                          modules=MODULES, collect=True)
    if "region_load" in report.problems:
        raise DimensionError(report.problems["region_load"])


def test_the_finding_declaration_is_what_keeps_the_use_ledger_clean(year_counts: None) -> None:
    # Guard against the use-carbon xfail passing for the wrong reason.
    with pytest.raises(UnitError):
        test_finding_use_carbon_is_a_rate_added_without_the_timestep(None)
    report = check_engine(app=app, scenario=_circular(), spec=SPEC,
                          modules=MODULES, collect=True)
    assert "total_carbon_kg" not in report.problems


@pytest.mark.xfail(strict=True, raises=DimensionError, reason=(
    "HARNESS: breakeven.py counts years with range(), so use_kg_per_year * "
    "years at breakeven.py:72 is kgCO2e/year added to kgCO2e"))
def test_harness_year_counts_need_the_workaround() -> None:
    check_engine(app=app, scenario=_circular(), spec=SPEC, modules=MODULES,
                 collect=True)
