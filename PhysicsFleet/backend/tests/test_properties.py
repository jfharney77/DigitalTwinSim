"""Property-based tests (future_enhancements/38): the fleet engine's ledgers
are asserted in ``test_engine.py`` on a few authored fleets; here Hypothesis
writes the fleets and the same ledgers are checked on every sim-day of each.

The strategies come from the ``Scenario`` model's own bounds
(``twinkit.proptest``). Every configuration field is bounded in the model, so
``DOMAIN`` is empty; an event's ``value`` has no bounds at all, so ``ACTIONS``
gives each action a range that means something (a positive number of sites, a
positive number of days, a demand multiplier).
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
from app.models import ReleaseRisk, RolloutPolicy, Scenario, SimEvent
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
    property_settings,
    regression_params,
    scenarios,
)

# Long enough for eight monthly update waves, a 30-day demand spike and a
# 90-day seasonal period; short enough that 200 fleets run twice in seconds.
MAX_TICKS = 270

# Every configuration field carries bounds in the model.
DOMAIN: dict = {}

# What each event's value means, and so what range it has.
ACTIONS = {
    "deploy-sites": {"value": st.integers(1, 50).map(float)},
    "node-fault": {},
    "cluster-update": {},
    "bad-change": {},
    "wan-outage": {"value": st.integers(1, 30).map(float)},
    "demand-spike": {"value": st.floats(1.0, 3.0)},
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

# Fields that may legitimately be negative. Headroom is negative by design
# when demand is above capacity. Availability is on this list only because
# the engine can report it below zero (a finding: see
# test_availability_is_never_negative); its upper bound and its arithmetic
# are still checked on every tick.
SIGNED = ("headroom_pct", "availability_pct")

# The two findings below live at single-node edge sites, which a draw over
# every product reaches rarely. These draws stay there, so the properties
# that carry the xfail marks fail on the first few examples instead of
# passing by luck.
EDGE_SINGLE_NODE = scenarios(
    Scenario, duration="duration_d", max_ticks=60,
    event_model=SimEvent, at="at_d", actions=ACTIONS,
    overrides={
        "FleetConfig.product": st.just("nativeedge"),
        "FleetConfig.two_node_ha": st.just(False),
        "FleetConfig.sites": st.integers(1, 4),
        # These two findings are about faults, not rollouts (DCI-083):
        # keep the search where they live.
        "FleetConfig.rollout": st.just(RolloutPolicy()),
        "Scenario.release": st.just(ReleaseRisk()),
    },
)

MONOTONE = (
    "admin_hours_cum", "exposure_days_cum", "workloads_deployed",
    "deploy_hours_cum", "outage_minutes_cum", "truck_rolls", "faults_cum",
    "sites_deployed",
)


# For the properties that carry a finding: the shrunk example is already
# saved as a fixture, so do not spend the budget shrinking it again each run.
FIND_ONLY = settings(property_settings(), phases=(Phase.explicit, Phase.generate))


def check_every_tick(scenario: Scenario) -> None:
    """Everything this engine promises, on every sim-day of one scenario."""
    trace, log, summary = assert_replays_identically(simulate, scenario)
    cfg, wl = scenario.config, scenario.workload
    edge = cfg.product == "nativeedge"
    private = cfg.product == "privatecloud"

    assert_tick_clock(trace, clock="t_d", duration=scenario.duration_d)
    assert_no_negatives(trace, clock="t_d", signed=SIGNED)
    assert_monotone(trace, MONOTONE, clock="t_d")

    events = sorted(scenario.events, key=lambda e: e.at_d)
    repair_d = 1 if (edge and not cfg.two_node_ha) else int(C("repair_days"))
    base = cfg.committed_vms
    buffer_cap = base * (1.0 + cfg.buffer_pct / 100.0)
    peak_factor = {
        "steady": 1.0,
        "seasonal": 1.0 + C("seasonal_amplitude"),
        "spiky": C("spiky_amplitude"),
    }[cfg.demand_curve]
    deploy_rate = C("catalog_deploy_h") if cfg.catalog else C("artisanal_deploy_h")

    node_days = 0
    hours_sum = 0.0
    exposure_days = 0
    bill_sum = capex_sum = vm_hours_lo = vm_hours_hi = 0.0
    new_faults: list[int] = []
    prev_faults = 0
    for n, s in enumerate(trace):
        t = s.t_d
        applied = [e for e in events if e.at_d <= t]

        # --- The fleet: sites, nodes, faults, repairs ----------------------
        sites = cfg.sites + sum(
            int(e.value) for e in applied if e.action == "deploy-sites"
        )
        assert s.sites_deployed == sites, f"t_d={t}: {s.sites_deployed} sites, {sites} deployed"
        assert s.nodes_total == s.sites_deployed * cfg.nodes_per_site, f"t_d={t}: node count"
        # Faults: every injected one, plus one per 3,000 node-days of wear.
        node_days += s.nodes_total
        injected = sum(1 for e in applied if e.action == "node-fault")
        wear = node_days // int(C("fault_node_days"))
        assert s.faults_cum == injected + wear, (
            f"t_d={t}: {s.faults_cum} faults, expected {injected} injected + {wear} wear"
        )
        # A faulted node is out for the repair window, then back.
        new_faults.append(s.faults_cum - prev_faults)
        prev_faults = s.faults_cum
        down = min(sum(new_faults[-repair_d:]), s.nodes_total)
        assert s.nodes_healthy == s.nodes_total - down, (
            f"t_d={t}: {s.nodes_healthy} healthy of {s.nodes_total} with {down} in repair"
        )
        # A truck rolls only to an edge site, and only for a fault.
        if not edge:
            assert s.truck_rolls == 0, f"t_d={t}: a truck rolled to a data-centre product"

        # --- Capacity and service ------------------------------------------
        assert s.capacity_vms == s.nodes_healthy * wl.vm_size_capacity, f"t_d={t}: capacity"
        # One site pools its own nodes; across sites a short site's VMs are
        # not picked up by another site's spare slots.
        pooled = min(s.vms_demand, s.capacity_vms)
        if s.sites_deployed == 1:
            assert s.vms_running == pooled, (
                f"t_d={t}: {s.vms_running} running, demand {s.vms_demand}, capacity {s.capacity_vms}"
            )
        else:
            assert s.vms_running <= pooled, (
                f"t_d={t}: {s.vms_running} running above demand or capacity ({pooled})"
            )
        if s.capacity_vms:
            # vms_demand is truncated to a whole VM; headroom used the fraction.
            exact = 100.0 * (s.capacity_vms - s.vms_demand) / s.capacity_vms
            assert_close(
                s.headroom_pct, exact - 50.0 / s.capacity_vms,
                0.051 + 50.0 / s.capacity_vms, "headroom vs capacity and demand", at=t,
            )
        else:
            assert s.headroom_pct == 0

        # --- The admin-hours ledger ----------------------------------------
        assert s.admin_hours_today <= C("admin_capacity_h_day") + 0.005, (
            f"t_d={t}: {s.admin_hours_today} h worked in a {C('admin_capacity_h_day')} h day"
        )
        hours_sum += s.admin_hours_today
        assert_close(
            s.admin_hours_cum, hours_sum, 0.051 + 0.005 * (n + 1),
            "cumulative admin hours vs the days summed", at=t,
        )
        window = [x.admin_hours_today for x in trace[max(0, n - 29): n + 1]]
        assert_close(
            s.admin_hours_per_month, sum(window) / len(window) * 30.0, 0.051 + 0.15,
            "trailing-30-day admin rate", at=t,
        )
        # Workload deployments are charged to Private Cloud only, at one rate.
        if private:
            assert_close(
                s.deploy_hours_cum, s.workloads_deployed * deploy_rate, 0.0051,
                "deploy hours vs deployments at the table rate", at=t,
            )
        else:
            assert s.workloads_deployed == 0 and s.deploy_hours_cum == 0, (
                f"t_d={t}: deployments charged to {cfg.product}"
            )

        # --- Exposure and availability -------------------------------------
        if s.sites_deployed == 1:
            assert s.exposed_sites is None
            exposure_days += s.exposure
        else:
            assert s.exposure == (s.exposed_sites > 0)
            assert s.exposed_sites <= s.nodes_total - s.nodes_healthy
            exposure_days += s.exposed_sites / s.sites_deployed
        assert_close(s.exposure_days_cum, exposure_days, 0.0006, "exposure-day count", at=t)
        if s.exposure:
            assert s.nodes_healthy < s.nodes_total, f"t_d={t}: exposed with every node healthy"
        total_min = (t + 1) * 24 * 60    # outage minutes are per average site
        assert_close(
            s.availability_pct, 100.0 * (1.0 - s.outage_minutes_cum / total_min),
            0.00006 + 100.0 * 0.05 / total_min,
            "availability vs outage minutes", at=t,
        )
        assert s.availability_pct <= 100.0, f"t_d={t}: availability {s.availability_pct}%"
        assert 0 <= s.version_current_pct <= 100, f"t_d={t}: version currency"
        assert all(0 <= v <= 100 for v in s.region_load.values()), f"t_d={t}: region load"

        # --- APEX economics -------------------------------------------------
        # The bill is the committed base plus overage on what was served
        # above it; utilisation is the same served figure over the base.
        assert s.commitment_utilization_pct <= 100.0 + cfg.buffer_pct + 0.05, (
            f"t_d={t}: served above base + buffer"
        )
        served = s.commitment_utilization_pct / 100.0 * base
        bill = base * C("asvc_base_per_vm_month") + max(0.0, served - base) * C(
            "asvc_overage_per_vm_month"
        )
        assert_close(
            s.monthly_bill, bill,
            0.51 + C("asvc_overage_per_vm_month") * 0.0005 * base,
            "monthly bill vs base + overage", at=t,
        )
        lo = 100.0 * min(s.vms_demand, buffer_cap) / base
        hi = 100.0 * min(s.vms_demand + 1, buffer_cap) / base
        assert lo - 0.051 <= s.commitment_utilization_pct <= hi + 0.051, (
            f"t_d={t}: utilisation {s.commitment_utilization_pct}% outside [{lo}, {hi}]"
        )
        bill_sum += s.monthly_bill / 30.0
        capex_sum += base * peak_factor * C("capex_per_vm_month") / 30.0
        # Served VM-hours are known only through the rounded utilisation
        # (0.05 points of the base), and each day's bill to the nearest
        # unit, so the two cost figures are checked against the interval
        # those roundings leave.
        vm_hours_lo += max(0.0, served - 0.0005 * base) * 24.0
        vm_hours_hi += (served + 0.0005 * base) * 24.0
        slack = (n + 1) * 0.5 / 30.0
        if vm_hours_lo > 0:
            for what, got, money, err in (
                ("as-a-service", s.cost_per_vm_hour_asvc, bill_sum, slack),
                ("ownership", s.cost_per_vm_hour_capex, capex_sum, 0.0),
            ):
                assert (
                    (money - err) / vm_hours_hi - 0.00006
                    <= got
                    <= (money + err) / vm_hours_lo + 0.00006
                ), (
                    f"t_d={t}: {what} cost per VM-hour {got} outside "
                    f"[{(money - err) / vm_hours_hi}, {(money + err) / vm_hours_lo}]"
                )

    # The summary is the trace, summarised.
    last = trace[-1]
    assert summary.admin_hours_total == last.admin_hours_cum
    assert summary.availability_pct == last.availability_pct
    assert summary.outage_minutes == last.outage_minutes_cum
    assert summary.truck_rolls == last.truck_rolls
    assert summary.faults == last.faults_cum
    assert summary.exposure_days == last.exposure_days_cum
    assert summary.workloads_deployed == last.workloads_deployed
    assert summary.deploy_hours == last.deploy_hours_cum
    assert summary.final_version_current_pct == last.version_current_pct
    assert summary.mean_cost_per_vm_hour_asvc == last.cost_per_vm_hour_asvc
    assert summary.mean_cost_per_vm_hour_capex == last.cost_per_vm_hour_capex
    assert_close(
        summary.total_bill, bill_sum, 0.51 + len(trace) * 0.5 / 30.0, "total bill"
    )
    assert all(0 <= e.t_d <= scenario.duration_d for e in log)


def check_availability_floor(scenario: Scenario) -> None:
    trace, _, _ = simulate(scenario)
    for s in trace:
        assert s.availability_pct >= 0, (
            f"t_d={s.t_d}: availability {s.availability_pct}% "
            f"({s.outage_minutes_cum} outage minutes in "
            f"{(s.t_d + 1) * 1440} minutes)"
        )


def check_one_truck_per_fault(scenario: Scenario) -> None:
    trace, _, _ = simulate(scenario)
    for s in trace:
        assert s.truck_rolls <= s.faults_cum, (
            f"t_d={s.t_d}: {s.truck_rolls} truck rolls for {s.faults_cum} faults"
        )


@property_settings()
@given(SCENARIOS)
def test_identities_hold_on_every_tick_of_every_generated_scenario(scenario):
    describe(scenario)
    check_every_tick(scenario)


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason=(
        "finding 2026-12-05: a single-node edge site charges a full day of "
        "outage (1,440 min / sites) per fault on the day it lands, so one "
        "fault at a one-site fleet on day 0 gives availability -8.3%. Saved as "
        "regressions/edge-fault-day-zero.json. The engine is not this "
        "test's to change."
    ),
)
@FIND_ONLY
@given(EDGE_SINGLE_NODE)
def test_availability_is_never_negative(scenario):
    describe(scenario)
    check_availability_floor(scenario)


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason=(
        "finding 2026-12-05: at a single-node edge site run by hand, one "
        "fault adds to truck_rolls twice (engine.py, the outage branch and "
        "the remediation branch), so truck rolls exceed faults. Saved as "
        "regressions/edge-manual-truck-counted-twice.json. The engine is "
        "not this test's to change."
    ),
)
@FIND_ONLY
@given(EDGE_SINGLE_NODE)
def test_a_fault_rolls_at_most_one_truck(scenario):
    describe(scenario)
    check_one_truck_per_fault(scenario)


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


@pytest.mark.parametrize("payload", regression_params(__file__, "availability-floor"))
def test_saved_availability_floor_regressions(payload):
    check_availability_floor(Scenario.model_validate(payload))


@pytest.mark.parametrize("payload", regression_params(__file__, "one-truck-per-fault"))
def test_saved_one_truck_per_fault_regressions(payload):
    check_one_truck_per_fault(Scenario.model_validate(payload))


@pytest.mark.parametrize("payload", regression_params(__file__, "accepted-runs"))
def test_saved_accepted_runs_regressions(payload):
    simulate(Scenario.model_validate(payload))
