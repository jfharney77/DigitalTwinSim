"""DCI-030: the engine's units check themselves.

Every scenario the app ships runs twice: once with floats, once with each
constant, each declared scenario input and the engine's declared module
numbers carried as a ``twinkit.units.Q``. The quantity run must reproduce
the float run exactly, raise on no dimensionally invalid ``+``, ``-`` or
comparison, and leave every ``SimState`` and ``Summary`` field in the unit
its name promises. See ``twinkit/units.py``.

Only ``engine`` is checked: ``balance.py`` (and ``balance_copy.py``) call
``simulate``; ``simulate`` never calls them, so they are not on its path.
"""

from __future__ import annotations

import builtins

import pytest

import app
import app.engine
from app.models import FactoryConfig, ResilienceBlock, Scenario
from app.presets import GUIDED_SCENARIOS
from twinkit.units import Q, TwinUnits, UnitError, check_engine, q

MODULES = ("engine",)

_EVENT_VALUE = {
    "degrade-storage": "%",
    "warm-day": "1",       # a PUE increment
    "fail-gpus": "1",
    "curtail": "1",        # DCI-295: a fraction of facility MW
}

SPEC = TwinUnits(
    scenario_units={
        "SimEvent.value": lambda ev: _EVENT_VALUE.get(ev.action),
        # The engine and the model read these as gigabytes a second
        # ("aggregate GB/s"), not the gigabits the ``_gbps`` suffix means.
        "DataBlock.storage_gbps": "GB/s",
        "TrainingJob.data_gbps_per_gpu": "GB/s",
        # Millions of dollars per rack; ``musd`` matches no suffix.
        "CostBlock.capex_musd_per_rack": "1000000 USD",
        "FacilityBlock.mw_budget": "MW",
        # DCI-073: ser.py's soft-error arithmetic is in plain numbers (FIT,
        # metres, seconds); the engine gives its rates and cost the hour of
        # the tick where they meet the clock.
        "SiteEnv.altitude_m": None,
    },
    # DT_H and REPAIR_H are hours; the clock comes from ``range`` (see the
    # fixture below).
    module_units={"engine": {"DT_H": "h", "REPAIR_H": "h"}},
    literal_units={"engine": [
        ("range(0, scenario.duration_h + 1, DT_H)", 1, "h"),
        # The ops gauge: percent of the way to steady training.
        ("progress = 10.0 * t / max(procure_end, 1)", 10.0, "%"),
        ("progress = 10.0 + 55.0 *", 10.0, "%"),
        ("progress = 10.0 + 55.0 *", 55.0, "%"),
        ("progress = 65.0 + 25.0 *", 65.0, "%"),
        ("progress = 65.0 + 25.0 *", 25.0, "%"),
        ("progress = min(100.0, 90.0 + 10.0 *", 90.0, "%"),
        ("progress = min(100.0, 90.0 + 10.0 *", 10.0, "%"),
        # The cooling gauge: 200 % per unit of PUE above 1.
        ('"cooling": round(min(100.0, (pue - 1.0) * 200.0)', 200.0, "%"),
    ]},
    field_units={
        "storage_demand_gbps": "GB/s",
        "storage_supply_gbps": "GB/s",
        "mw_budget": "MW",
        # Billions of tokens, not bytes.
        "tokens_total_b": "1e9",
        # DCI-295: billions of tokens again.
        "tokens_lost_b": "1e9",
        "rewind_b": "1e9",
        # Dollars per million tokens; millions of dollars.
        "usd_per_mtok": "USD/1000000",
        "cost_usd_m": "1000000 USD",
        "region_status": "%",
    },
    unitless_fields={
        "pue", "avg_pue", "gpus_installed", "gpus_online", "failures_cum",
        "spares_free", "gpus_in_repair",   # counts of GPUs (TI-083)
        # A ratio to full clock (DCI-084).
        "clock_fraction",
    },
)


def _hour_range(*args):
    """HARNESS workaround: ``range`` cannot yield quantities, so the clock
    ``t`` (engine.py:120) would be a plain tick index while every boundary
    it meets (procure_h, bringup_h, ...) is in hours. Given hour-valued
    quantities, yield the same whole numbers as hours; otherwise defer to
    the builtin."""
    if not any(isinstance(a, Q) for a in args):
        return builtins.range(*args)
    nums = [a.v if isinstance(a, Q) else a for a in args]
    assert all(n == int(n) for n in nums)
    nums = [int(n) for n in nums]
    return [q(i, "h", "engine.t") for i in builtins.range(*nums)]


@pytest.fixture(autouse=True)
def hour_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(app.engine, "range", _hour_range, raising=False)


def scenarios() -> list[tuple[str, Scenario]]:
    """Full length, not ``shortened``: training starts only after
    procurement, installation and bring-up (112 h on the default build), so
    60 ticks would never reach the training path. All five run in about
    3 s."""
    # TI-083: a counted spare pool, short of spares and not, so its path is
    # walked in quantity mode too.
    spares = [(f"spares-{k}", Scenario(config=FactoryConfig(
        resilience=ResilienceBlock(spare_gpus=k, repair_h=100, gpu_mtbf_h=5000))))
        for k in (0, 3)]
    return ([("default", Scenario())] + spares
            + [(g.id, g.scenario) for g in GUIDED_SCENARIOS])


@pytest.mark.parametrize("label,scenario", scenarios(), ids=[s[0] for s in scenarios()])
def test_every_scenario_runs_clean_in_quantity_mode(label: str, scenario: Scenario) -> None:
    report = check_engine(app=app, scenario=scenario, spec=SPEC, modules=MODULES,
                          label=label)
    assert report.checked > 0


def test_the_runs_reach_training() -> None:
    # Guard: the scenarios above exercise the training path, not only the
    # build-out phases.
    trace, _log, _summary = app.engine.simulate(Scenario())
    assert any(s.phase == "train" for s in trace)
    assert any(s.failures_cum > 0 for s in trace)


@pytest.mark.xfail(strict=True, raises=UnitError, reason=(
    "HARNESS: range() at engine.py:120 can neither take the hour-valued "
    "DT_H/duration_h nor yield an hour-valued clock; the hour_clock fixture "
    "stands in until twinkit handles range"))
def test_harness_the_clock_needs_the_workaround(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(app.engine, "range", builtins.range, raising=False)
    check_engine(app=app, scenario=Scenario(), spec=SPEC, modules=MODULES)
