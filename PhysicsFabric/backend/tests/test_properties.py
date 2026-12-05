"""Property-based tests (future_enhancements/38): the identities in
``test_engine.py`` hold on a few authored scenarios; here Hypothesis writes
the scenarios and the same identities are asserted on every tick of each.

The strategies come from the ``Scenario`` model's own bounds
(``twinkit.proptest``). Every configuration and workload field is bounded in
the model, so nothing needs a stated domain. The only event that carries a
payload is ``set-workload``; the rest are switches.
``test_anything_the_model_accepts_runs`` draws whatever the model lets
through, including payloads on events that ignore them.

Reproducible by construction: the profile is derandomised and keeps no
example database. A failure worth keeping goes in ``tests/regressions/``.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from hypothesis import given

from app.constants import value as C
from app.engine import oversub_ratio, simulate
from app.main import app
from app.models import Scenario, SimEvent, Workload
from twinkit.proptest import (
    assert_close,
    assert_http_rejects,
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

# The engine is memoryless apart from the 2 s spanning-tree outage, so a run
# only needs room for several events and their aftermath.
MAX_TICKS = 240

# Every configuration field is bounded in the model.
DOMAIN: dict = {}

# What each event sets. Only set-workload reads a payload.
ACTIONS = {
    "set-workload": {"workload": model_strategy(Workload)},
    "kill-spine": {},
    "restore-spine": {},
    "kill-uplink": {},
    "gray-failure": {},
    "clear-gray": {},
    "toggle-adaptive": {},
    "toggle-sharp": {},
    "kill-psu": {},
}

SCENARIOS = scenarios(
    Scenario, duration="duration_s", max_ticks=MAX_TICKS,
    event_model=SimEvent, at="at_s", actions=ACTIONS, overrides=DOMAIN,
)
ANYTHING = scenarios(
    Scenario, duration="duration_s", max_ticks=MAX_TICKS,
    event_model=SimEvent, at="at_s", wild=True,
)
INVALID = invalid_payloads(Scenario, SCENARIOS)

# Rounding of the reported figures: Gb/s and percentages to 0.1, lost Gb/s to
# 0.01, watts to 1.
GBPS = 0.05
LOST = 0.005


def check_every_tick(scenario: Scenario) -> None:
    """Everything this engine promises, on every tick of one scenario."""
    trace, log, summary = assert_replays_identically(simulate, scenario)
    cfg = scenario.config
    campus = cfg.product == "e3200"
    ib = cfg.product == "x800"
    lossless = ib or (cfg.product == "sn6000" and cfg.lossless_roce)
    hops = 3 if campus else 2
    devices = cfg.poe_aps + cfg.poe_cameras + cfg.poe_phones
    poe_w = (
        cfg.poe_aps * C("poe_ap_w") + cfg.poe_cameras * C("poe_camera_w")
        + cfg.poe_phones * C("poe_phone_w")
    )

    assert_tick_clock(trace, clock="t", duration=scenario.duration_s)
    # Rates, shares, watts and counts: nothing here is signed. The state has
    # no cumulative counter; the running totals live in the summary and are
    # rebuilt from the trace below.
    assert_no_negatives(trace, clock="t")

    drops_total = 0.0
    drop_ticks = 0
    min_ratio = 1.0
    for s in trace:
        demand = s.demanded_gbps
        # The gray link takes its penalty from the affected flows' goodput
        # and touches no counter: 35% on one leaf's share of the traffic.
        gray = s.affected_flow_penalty_pct > 0
        if gray:
            assert s.affected_flow_penalty_pct == C("gray_goodput_penalty"), f"t={s.t}"
        keep = 1.0 - (C("gray_goodput_penalty") / cfg.leaves / 100.0 if gray else 0.0)
        assert_close(
            s.goodput_penalty_pct,
            C("gray_goodput_penalty") / cfg.leaves if gray else 0.0, 0.051,
            "fabric goodput penalty vs one leaf's share", at=s.t,
        )
        # A spanning-tree outage on the campus tree: nothing is delivered.
        outage = campus and demand > 0 and s.delivered_gbps == 0 and s.lost_gbps == demand

        # THE identity, flow conservation: nothing is created, and what is
        # not delivered is either counted lost (Ethernet drops) or is waiting
        # at the sender (lossless modes, where lost is zero by construction).
        assert s.delivered_gbps <= demand + GBPS, f"t={s.t}: delivered more than demanded"
        if lossless:
            assert s.lost_gbps == 0 and s.dropped_pps == 0, f"t={s.t}: a lossless fabric dropped"
            if ib:
                # Credit ledger: the share of a second senders spend stalled
                # is exactly the share of demand that did not move.
                assert s.pause_events_s == 0, f"t={s.t}: InfiniBand has no PFC"
                assert_close(
                    s.delivered_gbps, demand * (1 - s.stall_us_per_s / 1e6) * keep,
                    GBPS + demand * 0.5e-6 + 1e-9,
                    "delivered vs demand x (1 - stalled share)", at=s.t,
                )
            else:
                assert s.stall_us_per_s == 0, f"t={s.t}: Ethernet has no credits"
                held = s.pause_events_s / (1000.0 * C("pause_spread_factor"))
                assert_close(
                    s.delivered_gbps, demand * (1 - held) * keep,
                    GBPS + demand * 0.05 / (1000.0 * C("pause_spread_factor")) + 1e-9,
                    "delivered vs demand x (1 - paused share)", at=s.t,
                )
        else:
            assert s.pause_events_s == 0 and s.stall_us_per_s == 0, f"t={s.t}"
            assert_close(
                s.delivered_gbps, (demand - s.lost_gbps) * keep, GBPS + LOST + 1e-9,
                "delivered vs (demanded - lost) x goodput", at=s.t,
            )
            if not outage:
                # The drop counter is the lost traffic, in packets.
                assert_close(
                    s.dropped_pps, s.lost_gbps * C("pps_per_gbps"),
                    0.5 + LOST * C("pps_per_gbps") + 1e-6,
                    "dropped packets vs lost Gb/s", at=s.t,
                )
                drops_total += s.lost_gbps
                drop_ticks += 1
        if demand > 0:
            min_ratio = min(min_ratio, s.delivered_gbps / demand)

        # Nothing is lost below 100% on the worst link.
        if s.worst_link_pct < 99.9 and not outage:
            assert s.lost_gbps == 0 and s.stall_us_per_s == 0 and s.pause_events_s == 0, (
                f"t={s.t}: loss or back-pressure at {s.worst_link_pct}% utilisation"
            )

        # Links: the worst is at least the mean, and no drawn link beats it.
        assert s.worst_link_pct <= 200 and s.mean_link_pct <= 100, f"t={s.t}"
        assert s.worst_link_pct >= s.mean_link_pct - 0.1, f"t={s.t}: mean above worst"
        assert len(s.link_load) == cfg.leaves * (2 if campus else cfg.spines), f"t={s.t}"
        assert max(s.link_load.values()) <= s.worst_link_pct + 0.05, (
            f"t={s.t}: a link above the worst link"
        )
        if not campus:
            assert s.link_load["l0-s0"] == s.worst_link_pct, f"t={s.t}"
            dead = [v for k, v in s.link_load.items() if int(k.split("-s")[1]) >= s.spines_alive]
            assert all(v == 0 for v in dead), f"t={s.t}: a dead spine carries traffic"
        assert_close(s.oversub_ratio, oversub_ratio(cfg), 0.005 + 1e-9, "oversubscription", at=s.t)
        assert 1 <= s.spines_alive <= cfg.spines, f"t={s.t}: {s.spines_alive} spines"
        if s.spines_alive < cfg.spines:
            assert not s.status_all_green, f"t={s.t}: green with a spine down"

        # Latency never beats the unloaded path, and stays finite under the clamp.
        assert s.latency_us >= hops * C("base_hop_us") - 0.005, f"t={s.t}: latency {s.latency_us}"
        assert s.latency_us <= hops * C("base_hop_us") / (1 - C("rho_clamp")) * C(
            "pause_spread_factor"
        ) + 0.005, f"t={s.t}: latency {s.latency_us}"
        assert s.fct_ms > 0, f"t={s.t}: flow completion time {s.fct_ms}"

        # Collectives: the all-reduce rate is the collective share of what was
        # delivered, times the SHARP speedup where SHARP is on.
        factor = C("sharp_speedup") if ib and s.region_load["sharp"] > 0 else 1.0
        # The collective share is the workload's, which events can change, so
        # it is bounded rather than recomputed.
        assert s.allreduce_gbps <= s.delivered_gbps * factor + GBPS * (1 + factor), (
            f"t={s.t}: all-reduce {s.allreduce_gbps} above delivered x speedup"
        )

        # Power balance.
        if campus:
            assert s.optics_power_w == 0, f"t={s.t}"
            assert_close(
                s.fabric_power_w, s.asic_power_w + min(s.poe_demand_w, s.poe_budget_w), 1.5,
                "campus power vs switches + PoE delivered", at=s.t,
            )
        else:
            assert_close(s.fabric_power_w, s.optics_power_w + s.asic_power_w, 1.5,
                         "fabric power vs optics + ASICs", at=s.t)

        # PoE: the budget never grows, and the devices left powered fit it.
        assert s.devices_total == devices, f"t={s.t}"
        assert 0 <= s.devices_powered <= devices, f"t={s.t}: {s.devices_powered} powered"
        assert_close(s.poe_demand_w, poe_w, 0.5, "PoE demand vs device count", at=s.t)
        assert s.poe_budget_w <= cfg.poe_budget_w, f"t={s.t}: PoE budget grew"
        if campus:
            if s.poe_demand_w <= s.poe_budget_w - 1:
                assert s.devices_powered == devices, f"t={s.t}: shed inside the budget"
            # Shedding is by priority: phones, then cameras, then APs.
            shed = devices - s.devices_powered
            phones = min(cfg.poe_phones, shed)
            cams = min(cfg.poe_cameras, shed - phones)
            aps = shed - phones - cams
            drawn = poe_w - (
                phones * C("poe_phone_w") + cams * C("poe_camera_w") + aps * C("poe_ap_w")
            )
            assert drawn <= s.poe_budget_w + 0.5, (
                f"t={s.t}: powered devices draw {drawn} W of a {s.poe_budget_w} W budget"
            )
        else:
            assert s.devices_powered == devices, f"t={s.t}: PoE shedding outside the campus tree"

    # The summary is the trace, summarised.
    assert summary.peak_worst_link_pct == max(s.worst_link_pct for s in trace)
    assert_close(summary.total_drops, drops_total, 0.005 + drop_ticks * LOST + 1e-9,
                 "total drops vs summed lost traffic")
    lowest = min(s.demanded_gbps for s in trace if s.demanded_gbps > 0) if any(
        s.demanded_gbps > 0 for s in trace
    ) else 1.0
    assert_close(summary.min_delivered_ratio, min_ratio, 0.0005 + GBPS / lowest + 1e-9,
                 "minimum delivered ratio")
    onset = 100.0 * C("queue_onset")
    surely = sum(1 for s in trace if s.worst_link_pct > onset + 0.05)
    maybe = sum(1 for s in trace if s.worst_link_pct >= onset - 0.05)
    assert surely <= summary.seconds_congested <= maybe, (
        f"{summary.seconds_congested} congested seconds; the trace shows {surely} to {maybe}"
    )
    assert_close(summary.peak_latency_us, max(s.latency_us for s in trace), 0.051, "peak latency")
    assert summary.fabric_power_w == trace[-1].fabric_power_w
    assert all(0 <= e.t <= scenario.duration_s for e in log)


@property_settings()
@given(SCENARIOS)
def test_identities_hold_on_every_tick_of_every_generated_scenario(scenario):
    describe(scenario)
    check_every_tick(scenario)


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


@pytest.mark.parametrize("payload", regression_params(__file__, "accepted-runs"))
def test_saved_accepted_runs_regressions(payload):
    simulate(Scenario.model_validate(payload))
