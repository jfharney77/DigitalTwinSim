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
from twinkit.units import DimensionError, TwinUnits, UnitError, check_engine, shortened

MODULES = ("engine",)

_EVENT_VALUE = {
    "deploy-sites": "1",
    "wan-outage": "day",
    "demand-spike": "1",
}

# FINDING (strict xfail below): growth is a per-day rate added to a count
# with no ``* DT_D``. Declared here as "ticks per month" so the rest of the
# demand path is still checked.
_GROWTH_FINDING = ("wl.growth_pct_month / 100.0 / 30.0", 30.0, "1/month")

# FINDING (strict xfail below): the team's daily hour budget (h/day) is
# spent against a backlog in hours with no ``* DT_D``. Declared here as the
# hours of one tick so the ledger is still checked.
_BUDGET_FINDING = {"admin_capacity_h_day": "h"}

SPEC = TwinUnits(
    scenario_units={
        "SimEvent.value": lambda ev: _EVENT_VALUE.get(ev.action),
        # The suffix reads "month"; the field is a rate per month.
        "Workload.growth_pct_month": "%/month",
    },
    module_units={"engine": {"DT_D": "day", "DAY_MIN": "min"}},
    literal_units={"engine": [
        _GROWTH_FINDING,
        ("updating_until = t + (2 if automated else 7)", 2, "day"),
        ("updating_until = t + (2 if automated else 7)", 7, "day"),
        ("demand_spike_until = t + 30", 30, "day"),
        ("t + (2 if automated else 14)", 2, "day"),
        ("t + (2 if automated else 14)", 14, "day"),
        # ``repair_d = 1`` (one day) meets the clock on the next line.
        ("repairs_due += [(site, t + repair_d)]", 1, "day"),
        ("total_min = (t + 1)", 1, "day"),
        ("outage_owed += 120.0", 120.0, "min"),
        ("outage_owed += 60.0", 60.0, "min"),
        ("backlog_h += 2.0", 2.0, "h"),
        ("backlog_h += 8.0", 8.0, "h"),
        # The ops gauge: 5 h of trailing-window work is one percent.
        ('"ops": round(min(100.0, month_rate / 5.0)', 5.0, "h/%"),
        # Thirty ticks to the month, as in the growth line above.
        ("bill_day = (", 30.0, "1/month"),
        ("capex_day = capex_capacity", 30.0, "1/month"),
        ("monthly_bill=round(bill_day * 30.0", 30.0, "1/month"),
        # One day's VM-hours: each served VM runs 24 h a tick.
        ("vm_hours_acc += served_asvc * 24.0", 24.0, "h"),
    ]},
    constant_units=dict(_BUDGET_FINDING),
    field_units={
        "outage_minutes_cum": "min",
        "admin_hours_today": "h",
        "admin_hours_cum": "h",
        # Hours in the trailing 30-tick window. The ``* 30.0`` cannot be
        # typed as ticks per month: on the 30th tick ``len(hours_window)``
        # is also 30 and would be typed with it.
        "admin_hours_per_month": "h",
        "admin_hours_total": "h",
        "deploy_hours_cum": "h",
        "deploy_hours": "h",
        "monthly_bill": "USD/month",
        "total_bill": "USD",
        "cost_per_vm_hour_asvc": "USD/h",
        "cost_per_vm_hour_capex": "USD/h",
        "mean_cost_per_vm_hour_asvc": "USD/h",
        "mean_cost_per_vm_hour_capex": "USD/h",
        "region_load": "%",
        # DCI-083: exposure is node-days; a node count is a pure number.
        "rollout_exposure_node_days": "day",
    },
    unitless_fields={"nodes_total", "nodes_healthy",
                     # DCI-083: node counts.
                     "rollout_nodes_on_release", "blast_radius_nodes", "blast_radius_expected"},
)


def scenarios() -> list[tuple[str, Scenario]]:
    return [(label, shortened(s)) for label, s in
            [("default", Scenario())] + [(g.id, g.scenario) for g in GUIDED_SCENARIOS]]


def _params() -> list:
    return [pytest.param(label, s, id=label) for label, s in scenarios()]


@pytest.mark.parametrize("label,scenario", _params())
def test_every_scenario_runs_clean_in_quantity_mode(label: str, scenario: Scenario) -> None:
    report = check_engine(app=app, scenario=scenario, spec=SPEC, modules=MODULES,
                          label=label)
    assert report.checked > 0


def _default() -> Scenario:
    return dict(scenarios())["default"]


@pytest.mark.xfail(strict=True, raises=DimensionError, reason=(
    "FINDING: engine.py:161 adds vms_demand * growth_pct_month / 100 / 30, "
    "a growth rate per day, to a VM count with no * DT_D. Right only "
    "because one tick is one day (and a month is taken as 30 days)."))
def test_finding_growth_is_a_rate_added_without_the_timestep() -> None:
    honest = ("wl.growth_pct_month / 100.0 / 30.0", 30.0, "day/month")
    spec = dataclasses.replace(SPEC, literal_units={"engine": [
        honest if e is _GROWTH_FINDING else e for e in SPEC.literal_units["engine"]]})
    check_engine(app=app, scenario=_default(), spec=spec, modules=MODULES)


@pytest.mark.xfail(strict=True, raises=DimensionError, reason=(
    "FINDING: engine.py:303-305 spends admin_capacity_h_day (h/day) against "
    "backlog_h (h) with no * DT_D: spend = min(backlog_h, available). Right "
    "only because one tick is one day."))
def test_finding_the_daily_hour_budget_is_spent_without_the_timestep() -> None:
    spec = dataclasses.replace(SPEC, constant_units={
        k: v for k, v in SPEC.constant_units.items() if k not in _BUDGET_FINDING})
    check_engine(app=app, scenario=_default(), spec=spec, modules=MODULES)


def test_the_finding_declarations_are_what_keep_the_default_clean() -> None:
    # Guard against the xfails above passing for the wrong reason.
    with pytest.raises(UnitError):
        test_finding_growth_is_a_rate_added_without_the_timestep()
    with pytest.raises(UnitError):
        test_finding_the_daily_hour_budget_is_spent_without_the_timestep()
