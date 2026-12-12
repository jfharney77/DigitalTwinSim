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

MODULES = ("engine", "restore")

_EVENT_VALUE = {
    "incident": "GB/h",
    "slow-incident": "GB/h",
}

# FINDING (strict xfail below): the alert queue adds alerts-per-hour rates
# to a count of alerts with no ``* DT_H``. Declared here as "ticks per day"
# (24 a day; 10 business-hour ticks a day) so the queue is still checked.
_QUEUE_FINDING = [
    ("noise_rate = cfg.noise_alerts_day / 24.0", 24.0, "1/day"),
    ("worked = cfg.inhouse_capacity_day / 10.0", 10.0, "1/day"),
]

# FINDING (strict xfail below): stale grants accrue as a per-month rate
# divided by 720 and added each hour with no ``* DT_H``. Declared here as
# "ticks per month" so the access graph is still checked.
_GRANTS_FINDING = ("stale_grants += cfg.assets * C(\"grant_decay_per_user_month\") / 720.0",
                   720.0, "1/month")

# FINDING (strict xfail below): every 720 h the engine adds one month's
# false alarms, alarms/month x sensitivity, to a count with no period
# multiplied in. Declared here as alarms per sensitivity point per review so
# the investigation hours are still checked.
_ALARMS_FINDING = {"false_alarms_per_month_per_sensitivity": "1"}

SPEC = TwinUnits(
    scenario_units={
        "SimEvent.value": lambda ev: _EVENT_VALUE.get(ev.action),
        # The engine reads this as gigabytes a second ("GB/s" in its log),
        # not the gigabits the ``_gbps`` suffix means.
        "ResilienceConfig.restore_gbps": "GB/s",
        # Rates a day; the ``_day`` suffix alone would read as a duration.
        "ResilienceConfig.change_gb_day": "GB/day",
        "ResilienceConfig.noise_alerts_day": "1/day",
        "ResilienceConfig.inhouse_capacity_day": "1/day",
        # Restore order (DCI-090): a system's size, and the reader's
        # relative cost for an hour of it being down ("units per hour").
        "System.tb": "TB",
        "System.cost_per_h": "1/h",
    },
    module_units={"engine": {"DT_H": "h"}},
    literal_units={"engine": [
        *_QUEUE_FINDING,
        _GRANTS_FINDING,
        # The queue gauge: two percent per waiting alert.
        ('"queue": round(min(100.0, alerts_backlog * 2)', 2, "%"),
        # Default spread rates when the incident event carries none.
        ("delta = min(spread_gbh / 1000.0 * DT_H, clean_tb)", 20.0, "GB/h"),
        ("delta = min(spread_gbh / 1000.0 * DT_H, clean_tb)", 500.0, "GB/h"),
    ]},
    constant_units=dict(_ALARMS_FINDING),
    field_units={
        "investigation_hours_cum": "h",
        "corruption_score": "%",
        "region_load": "%",
    },
    unitless_fields={"alerts_backlog", "false_alarms_cum", "false_alarms", "stale_grants"},
)


def scenarios() -> list[tuple[str, Scenario]]:
    return [(label, shortened(s)) for label, s in
            [("default", Scenario())] + [(g.id, g.scenario) for g in GUIDED_SCENARIOS]]


@pytest.mark.parametrize("label,scenario", scenarios(), ids=[s[0] for s in scenarios()])
def test_every_scenario_runs_clean_in_quantity_mode(label: str, scenario: Scenario) -> None:
    report = check_engine(app=app, scenario=scenario, spec=SPEC, modules=MODULES,
                          label=label)
    assert report.checked > 0


def _guided(label: str) -> Scenario:
    return {g.id: g.scenario for g in GUIDED_SCENARIOS}[label]


def test_the_monthly_false_alarm_review_runs_clean_at_full_length() -> None:
    """``shortened`` stops every shipped scenario before t = 720 h, where
    the first monthly false-alarm review fires; slow-burn runs 1080 h with
    detection on, so run it whole (about a second)."""
    report = check_engine(app=app, scenario=_guided("slow-burn"), spec=SPEC,
                          modules=MODULES, label="slow-burn-full")
    assert "investigation_hours_cum" in report.fields


def _without_literals(drop: list, honest: list) -> TwinUnits:
    kept = [e for e in SPEC.literal_units["engine"] if not any(e is d for d in drop)]
    return dataclasses.replace(SPEC, literal_units={"engine": kept + honest})


@pytest.mark.xfail(strict=True, raises=DimensionError, reason=(
    "FINDING: engine.py:260-274 adds noise_alerts_day / 24 and "
    "inhouse_capacity_day / 10 (alerts per hour) to alerts_backlog, a count, "
    "with no * DT_H. Right only because one tick is one hour."))
def test_finding_the_alert_queue_adds_rates_without_the_timestep() -> None:
    spec = _without_literals(_QUEUE_FINDING, [
        ("noise_rate = cfg.noise_alerts_day / 24.0", 24.0, "h/day"),
        ("worked = cfg.inhouse_capacity_day / 10.0", 10.0, "h/day"),
    ])
    check_engine(app=app, scenario=dict(scenarios())["default"], spec=spec,
                 modules=MODULES)


@pytest.mark.xfail(strict=True, raises=DimensionError, reason=(
    "FINDING: engine.py:356 adds assets * grant_decay_per_user_month / 720 "
    "(stale grants per hour, with a 30-day month) to stale_grants, a count, "
    "with no * DT_H."))
def test_finding_stale_grants_accrue_without_the_timestep() -> None:
    spec = _without_literals([_GRANTS_FINDING], [
        (_GRANTS_FINDING[0], 720.0, "h/month")])
    check_engine(app=app, scenario=dict(scenarios())["stolen-laptop"], spec=spec,
                 modules=MODULES)


@pytest.mark.xfail(strict=True, raises=DimensionError, reason=(
    "FINDING: engine.py:246-251 adds false_alarms_per_month_per_sensitivity "
    "x sensitivity (alarms per month) to a count every 720 h with no period "
    "multiplied in; the 720 h is a 30-day month."))
def test_finding_monthly_false_alarms_carry_no_period() -> None:
    spec = dataclasses.replace(SPEC, constant_units={
        k: v for k, v in SPEC.constant_units.items() if k not in _ALARMS_FINDING})
    check_engine(app=app, scenario=_guided("slow-burn"), spec=spec, modules=MODULES)


def test_the_finding_declarations_are_what_keep_the_scenarios_clean() -> None:
    # Guard against the xfails above passing for the wrong reason.
    for finding in (test_finding_the_alert_queue_adds_rates_without_the_timestep,
                    test_finding_stale_grants_accrue_without_the_timestep,
                    test_finding_monthly_false_alarms_carry_no_period):
        with pytest.raises(UnitError):
            finding()
