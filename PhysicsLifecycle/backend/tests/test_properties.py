"""Property-based tests (future_enhancements/38): the lifecycle engine's two
ledgers (telecom integration effort, and a laptop's carbon) are asserted in
``test_engine.py`` on a few authored scenarios; here Hypothesis writes the
scenarios and the ledgers are checked on every sim-day of each.

The strategies come from the ``Scenario`` model's own bounds
(``twinkit.proptest``). Every configuration field is bounded in the model, so
``DOMAIN`` is empty; an event's ``value`` has no bounds at all, so ``ACTIONS``
gives each action a range that means something.
``test_anything_the_model_accepts_runs`` drops that and draws whatever the
model lets through.

Reproducible by construction: the profile is derandomised and keeps no
example database. A failure worth keeping goes in ``tests/regressions/``.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from hypothesis import Phase, given, settings
from hypothesis import strategies as st

from app.constants import value as C
from app.engine import simulate
from app.main import app
from app.models import LifecycleConfig, Scenario, SimEvent
from twinkit.proptest import (
    assert_close,
    assert_http_rejects,
    assert_monotone,
    assert_no_negatives,
    assert_rejected,
    assert_replays_identically,
    assert_tick_clock,
    describe,
    invalid_payloads,
    model_strategy,
    property_settings,
    regression_params,
    scenarios,
)

# The laptop's story takes years: the port breaks on day 912, the battery
# wears out on day 1,278, the RAM runs short on day 1,642 and the longest
# first ownership ends on day 1,825. The cap sits just past that, so the
# whole story is in reach of a generated run.
MAX_TICKS = 2000

# Every configuration field carries bounds in the model.
DOMAIN: dict = {}

# What each event's value means, and so what range it has. A heatwave peak
# runs from a warm day to the extended-temperature ceiling, so both sides of
# the 40 °C standard-temperature line are drawn.
ACTIONS = {
    "deploy-sites": {"value": st.integers(1, 100).map(float)},
    "heatwave": {"value": st.floats(25.0, C("extended_temp_limit_c"))},
    "bundle-update": {},
}

SCENARIOS = scenarios(
    Scenario, duration="duration_d", max_ticks=MAX_TICKS,
    event_model=SimEvent, at="at_d", actions=ACTIONS, overrides=DOMAIN,
)
ANYTHING = scenarios(
    Scenario, duration="duration_d", max_ticks=MAX_TICKS,
    event_model=SimEvent, at="at_d", wild=True,
)
INVALID = invalid_payloads(Scenario, SCENARIOS)

# Nothing in this trace is a signed quantity by design: counts, hours,
# kilograms, dollars, percentages, and an ambient temperature that is 22 °C
# or a heatwave peak. The four fields listed are here only because the engine
# can report them below zero when heatwaves overlap (findings: see
# test_sites_up_stay_between_zero_and_the_fleet and
# test_availability_is_never_negative); their arithmetic is still checked on
# every tick.
SIGNED = ("sites_up", "coverage_pct", "subscribers_served_k", "availability_pct")

# Both findings need heatwaves that overlap on a standard-temperature fleet,
# which a draw over every event and both products reaches rarely. This draw
# stays there, so the properties that carry the xfail marks fail on the first
# few examples instead of passing by luck.
OVERLAPPING_HEATWAVES = st.builds(
    lambda config, days, peaks: Scenario(
        config=config.model_copy(update={
            "product": "telecomblocks", "extended_temp": False,
        }),
        duration_d=30,
        events=[
            SimEvent(at_d=day, action="heatwave", value=peak)
            for day, peak in zip(days, peaks)
        ],
    ),
    model_strategy(LifecycleConfig),
    st.lists(st.integers(0, 3), min_size=2, max_size=5),
    st.lists(st.floats(41.0, C("extended_temp_limit_c")), min_size=5, max_size=5),
)

# For the properties that carry a finding: the shrunk example is already
# saved as a fixture, so do not spend the budget shrinking it again each run.
FIND_ONLY = settings(property_settings(), phases=(Phase.explicit, Phase.generate))

MONOTONE = (
    "sites_total", "integration_hours_cum", "mismatch_events_cum",
    "embodied_kg_cum", "use_kg_cum", "total_carbon_kg", "devices_consumed",
    "ewaste_kg", "tco_usd",
)

GRID = {
    "clean": "grid_clean_kg_kwh",
    "average": "grid_average_kg_kwh",
    "coal": "grid_coal_kg_kwh",
}


def check_telecom(scenario: Scenario, trace, summary) -> None:
    """The build-out ledgers, rebuilt from the scenario's events."""
    cfg = scenario.config
    events = sorted(scenario.events, key=lambda e: e.at_d)
    ei = 0
    sites = cfg.sites
    hours = 0.0
    mismatches = 0
    outage_h = 0.0
    site_hours = 0.0
    heat_until, heat_peak = -1, 22.0
    for s in trace:
        t = s.t_d
        while ei < len(events) and events[ei].at_d <= t:
            ev = events[ei]
            ei += 1
            if ev.action == "deploy-sites":
                n = int(ev.value)
                sites += n
                if cfg.deploy_mode == "blocks":
                    hours += n * C("blocks_deploy_h_site")
                else:
                    failed = n // int(C("diy_mismatch_every_n"))
                    mismatches += failed
                    hours += n * C("diy_validate_h_site") + failed * C("mismatch_penalty_h")
                    outage_h += failed * C("mismatch_outage_h")
            elif ev.action == "heatwave":
                heat_until, heat_peak = t + 3, ev.value
                if not cfg.extended_temp and ev.value > C("standard_temp_limit_c"):
                    mttr = (
                        C("site_mttr_remote_h") if cfg.remote_remediation
                        else C("site_mttr_truck_h")
                    )
                    outage_h += int(sites * C("heatwave_site_fraction")) * (72.0 + mttr)
            elif ev.action == "bundle-update":
                if cfg.deploy_mode == "blocks" and cfg.spare_capacity:
                    hours += sites * 0.1
                else:
                    hours += sites * (0.5 if cfg.deploy_mode == "blocks" else 1.5)
                    outage_h += sites * 0.5
        site_hours += sites * 24.0

        # The integration-effort ledger: hours and mismatches, to the event.
        assert s.sites_total == sites, f"t_d={t}: {s.sites_total} sites, {sites} deployed"
        assert_close(s.integration_hours_cum, hours, 0.051, "integration hours vs events", at=t)
        assert s.mismatch_events_cum == mismatches, f"t_d={t}: mismatch count"
        if cfg.deploy_mode == "blocks":
            assert s.mismatch_events_cum == 0, f"t_d={t}: a validated bundle mismatched"

        # Coverage counts subscribers, not servers.
        assert_close(
            s.coverage_pct, 100.0 * s.sites_up / s.sites_total, 0.0051,
            "coverage vs sites up", at=t,
        )
        assert_close(
            s.subscribers_served_k, s.sites_up * cfg.subscribers_per_site_k, 0.051,
            "subscribers vs sites up", at=t,
        )
        if cfg.extended_temp:
            assert s.sites_up == s.sites_total, f"t_d={t}: an extended-temp site went dark"

        # Availability is site-hours lost over site-hours elapsed.
        assert_close(
            s.availability_pct, 100.0 * (1.0 - outage_h / site_hours), 0.00006,
            "availability vs outage site-hours", at=t,
        )
        assert s.availability_pct <= 100.0, f"t_d={t}: availability {s.availability_pct}%"
        assert_close(
            s.ambient_c, heat_peak if t <= heat_until else 22.0, 0.051,
            "ambient vs heatwave", at=t,
        )

        # The laptop ledger stays shut for a telecom run.
        assert (
            s.embodied_kg_cum == s.use_kg_cum == s.total_carbon_kg == 0
            and s.devices_consumed == 0 and s.ewaste_kg == 0 and s.tco_usd == 0
            and s.carbon_per_useful_year == 0
        ), f"t_d={t}: carbon charged to a telecom run"

    assert_close(
        summary.min_coverage_pct, min(100.0, min(s.coverage_pct for s in trace)),
        0.0051, "minimum coverage",
    )


def check_site_counts(scenario: Scenario) -> None:
    """No more sites can be dark than exist, and outage cannot exceed time."""
    trace, _, _ = simulate(scenario)
    for s in trace:
        assert 0 <= s.sites_up <= s.sites_total, (
            f"t_d={s.t_d}: {s.sites_up} sites up of {s.sites_total}"
        )
        assert 0 <= s.coverage_pct <= 100, f"t_d={s.t_d}: coverage {s.coverage_pct}%"
        assert all(0 <= v <= 100 for v in s.region_load.values()), (
            f"t_d={s.t_d}: region load {s.region_load}"
        )


def check_availability_floor(scenario: Scenario) -> None:
    trace, _, _ = simulate(scenario)
    for s in trace:
        assert s.availability_pct >= 0, f"t_d={s.t_d}: availability {s.availability_pct}%"


def check_circular(scenario: Scenario, trace, summary) -> None:
    """The carbon ledger, rebuilt from the design decisions and the calendar."""
    cfg = scenario.config
    embodied = C("embodied_kg") * (
        1.0 - (C("recycled_chassis_saving") if cfg.chassis_recycled else 0.0)
    )
    modular = sum([cfg.battery_replaceable, cfg.ram_socketed, cfg.ports_modular])
    refurbished = {"yes": True, "no": False}.get(
        cfg.second_life_outcome,
        C("refurb_base_success") + modular * C("refurb_modular_bonus") >= 0.5,
    )
    handoff = cfg.first_owner_years * 365
    # A design that cannot be refurbished is recycled at the handoff; nothing
    # wears out on a recycled laptop.
    death = None if refurbished else handoff
    life_events = (
        (C("repair_day"), cfg.ports_modular, C("repair_part_kg")),
        (C("battery_wear_day"), cfg.battery_replaceable, C("battery_part_kg")),
        (C("ram_short_day"), cfg.ram_socketed, C("ram_part_kg")),
    )
    daily_use = cfg.annual_kwh / 365.0 * C(GRID[cfg.grid])
    minutes = 45.0 - 12 * cfg.battery_replaceable - 8 * cfg.ram_socketed - 10 * cfg.ports_modular

    for s in trace:
        t = s.t_d
        happened = [
            (fixable, kg) for day, fixable, kg in life_events
            if t >= day and (death is None or day <= death)
        ]
        devices = 1 + sum(1 for fixable, _ in happened if not fixable)
        parts = [kg for fixable, kg in happened if fixable]
        dead = death is not None and t >= death
        alive_days = (min(t, death) if death is not None else t) + 1

        # Embodied carbon: one device's worth per device, plus the parts.
        assert s.devices_consumed == devices, f"t_d={t}: {s.devices_consumed} devices, expected {devices}"
        assert_close(
            s.embodied_kg_cum, embodied * devices + sum(parts), 0.051,
            "embodied carbon vs devices and parts", at=t,
        )
        # Use carbon: the grid's intensity times the energy, while it lives.
        assert_close(s.use_kg_cum, daily_use * alive_days, 0.051, "use carbon vs days alive", at=t)
        # THE identity: the ledger closes. Total = embodied + use.
        assert_close(
            s.total_carbon_kg, s.embodied_kg_cum + s.use_kg_cum, 0.151,
            "total carbon vs embodied + use", at=t,
        )
        # Carbon per useful year is that total over the years of service.
        useful = max(cfg.first_owner_years, 0.01) if dead else max(t / 365.0, 0.01)
        assert_close(s.useful_years, useful, 0.0051, "useful years", at=t)
        assert_close(
            s.carbon_per_useful_year, s.total_carbon_kg / useful,
            0.051 + 0.05 / useful, "carbon per useful year vs total / years", at=t,
        )
        # Mass and money follow the same events.
        assert_close(
            s.ewaste_kg, C("laptop_mass_kg") * (devices - 1 + dead), 0.051,
            "e-waste vs devices retired", at=t,
        )
        assert_close(
            s.tco_usd, C("device_cost_usd") * devices + C("part_cost_usd") * len(parts),
            0.51, "cost of ownership vs devices and parts", at=t,
        )
        assert s.device_alive == (not dead), f"t_d={t}: device_alive"
        assert s.on_second_life == (refurbished and t >= handoff), f"t_d={t}: second life"
        assert s.disassembly_minutes == minutes, f"t_d={t}: disassembly minutes"

        # The telecom ledger stays shut for a laptop run.
        assert (
            s.sites_total == s.sites_up == 0 and s.integration_hours_cum == 0
            and s.mismatch_events_cum == 0 and s.coverage_pct == 0
            and s.subscribers_served_k == 0 and s.availability_pct == 100
        ), f"t_d={t}: telecom figures on a laptop run"

    assert summary.got_second_life == trace[-1].on_second_life


def check_every_tick(scenario: Scenario) -> None:
    """Everything this engine promises, on every sim-day of one scenario."""
    trace, log, summary = assert_replays_identically(simulate, scenario)

    assert_tick_clock(trace, clock="t_d", duration=scenario.duration_d)
    assert_no_negatives(trace, clock="t_d", signed=SIGNED)
    assert_monotone(trace, MONOTONE, clock="t_d")
    if scenario.config.product == "telecomblocks":
        check_telecom(scenario, trace, summary)
    else:
        check_circular(scenario, trace, summary)

    # The summary is the trace, summarised.
    last = trace[-1]
    assert summary.integration_hours == last.integration_hours_cum
    assert summary.mismatch_events == last.mismatch_events_cum
    assert summary.availability_pct == last.availability_pct
    assert summary.total_carbon_kg == last.total_carbon_kg
    assert summary.carbon_per_useful_year == last.carbon_per_useful_year
    assert summary.devices_consumed == last.devices_consumed
    assert summary.ewaste_kg == last.ewaste_kg
    assert summary.tco_usd == last.tco_usd
    assert all(0 <= e.t_d <= scenario.duration_d for e in log)


@property_settings()
@given(SCENARIOS)
def test_identities_hold_on_every_tick_of_every_generated_scenario(scenario):
    describe(scenario)
    check_every_tick(scenario)


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason=(
        "finding 2026-12-05: each heatwave takes 30% of the whole fleet dark "
        "without asking how many sites are still up, so overlapping "
        "heatwaves on a standard-temperature fleet push sites_up, coverage "
        "and subscribers below zero (four at once: -20 of 100 sites, region "
        "load 120). Saved as regressions/four-heatwaves-at-once.json. The "
        "engine is not this test's to change."
    ),
)
@FIND_ONLY
@given(OVERLAPPING_HEATWAVES)
def test_sites_up_stay_between_zero_and_the_fleet(scenario):
    describe(scenario)
    check_site_counts(scenario)


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason=(
        "finding 2026-12-05: a heatwave charges its whole outage (dark sites "
        "x (72 h + repair)) on the day it starts, so two heatwaves on day 0 "
        "report availability -90% against 24 elapsed hours. Saved as "
        "regressions/two-heatwaves-day-zero.json. The engine is not this "
        "test's to change."
    ),
)
@FIND_ONLY
@given(OVERLAPPING_HEATWAVES)
def test_availability_is_never_negative(scenario):
    describe(scenario)
    check_availability_floor(scenario)


@property_settings()
@given(INVALID)
def test_an_invalid_scenario_is_a_validation_error(case):
    payload, label = case
    assert_rejected(Scenario, payload, label)


CLIENT = TestClient(app)


@property_settings(25)
@given(INVALID)
def test_the_http_edge_answers_an_invalid_scenario_with_422(case):
    payload, label = case
    assert_http_rejects(CLIENT, "/api/simulate", payload, label)


@property_settings()
@given(ANYTHING)
def test_anything_the_model_accepts_runs(scenario):
    """Whatever passes validation must not crash the engine: the HTTP edge
    hands the engine every scenario the model accepts."""
    describe(scenario)
    simulate(scenario)


@pytest.mark.parametrize("payload", regression_params(__file__, "every-tick"))
def test_saved_every_tick_regressions(payload):
    check_every_tick(Scenario.model_validate(payload))


@pytest.mark.parametrize("payload", regression_params(__file__, "site-counts"))
def test_saved_site_count_regressions(payload):
    check_site_counts(Scenario.model_validate(payload))


@pytest.mark.parametrize("payload", regression_params(__file__, "availability-floor"))
def test_saved_availability_floor_regressions(payload):
    check_availability_floor(Scenario.model_validate(payload))


@pytest.mark.parametrize("payload", regression_params(__file__, "accepted-runs"))
def test_saved_accepted_runs_regressions(payload):
    simulate(Scenario.model_validate(payload))
