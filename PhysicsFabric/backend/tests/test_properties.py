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

import functools
import math

import pytest
from fastapi.testclient import TestClient
from hypothesis import given
from hypothesis import strategies as st

from twinkit import linkphy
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
    # The value is the sick link's margin in dB; the engine clamps it to +-3.
    "gray-failure": {"value": st.one_of(st.none(), st.floats(-4.0, 4.0))},
    "clear-gray": {},
    "drain-gray": {},
    "undrain-gray": {},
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


@functools.lru_cache(maxsize=None)
def _reference_health(margin_db: float, window: float) -> linkphy.LinkHealth:
    return linkphy.link_health(margin_db, frame_bytes=4158, window_frames=window)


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
        # The gray link (DCI-033): its margin sets the frame loss, the frame
        # loss sets the goodput the flows crossing it keep, and those flows
        # are one leaf's share. It touches no drop or status counter.
        h = s.link_health
        gray = h is not None
        factor = 1.0
        if gray:
            assert not campus, f"t={s.t}: a gray-link model on the campus tree"
            assert -3.0 <= h.margin_db <= 3.0, f"t={s.t}: margin {h.margin_db}"
            ref = _reference_health(h.margin_db, h.window_frames)
            assert_close(h.frame_loss_ratio, ref.flr, 2e-3 * ref.flr + 1e-300,
                         "frame loss ratio vs the chain from margin", at=s.t)
            assert 0.0 <= h.goodput_go_back_n <= h.goodput_selective <= 1.0, f"t={s.t}"
            assert_close(h.goodput_selective, 1.0 - h.frame_loss_ratio, 2e-6,
                         "selective repeat keeps 1 - FLR", at=s.t)
            assert_close(
                h.goodput_go_back_n,
                (1.0 - h.frame_loss_ratio) / (1.0 + h.frame_loss_ratio * h.window_frames),
                2e-3, "go-back-N keeps (1 - FLR) / (1 + FLR W)", at=s.t,
            )
            factor = h.goodput_selective if cfg.selective_retransmit else h.goodput_go_back_n
            assert h.goodput_factor == factor, f"t={s.t}"
            assert len(h.codeword_histogram_per_s) == 17, f"t={s.t}"
            assert h.lanes == max(1, round(cfg.uplink_gbps / C("lane_gbps"))), f"t={s.t}"
            assert h.state == ("drain" if h.margin_db <= 0 else "watch" if h.margin_db <= 0.5 else "healthy")
        hit = gray and s.delivered_gbps > 0
        uncrossed = s.job is not None and s.job.crossing_gbps == 0
        if demand > 0 and s.delivered_gbps > 0 and not uncrossed:
            assert_close(s.affected_flow_penalty_pct, 100.0 * (1.0 - factor), 0.051,
                         "affected-flow penalty vs 1 - goodput factor", at=s.t)
        # TI-068: a placed job puts only its crossing traffic on the uplinks,
        # so the gray link's share is its leaf's part of that, and none at all
        # when the whole job sits on one leaf.
        share = 1.0 / cfg.leaves
        if s.job is not None:
            assert s.demanded_gbps == s.job.endpoints * cfg.downlink_gbps, f"t={s.t}"
            assert sum(s.job.leaf_endpoints) == s.job.endpoints, f"t={s.t}"
            assert_close(sum(s.job.leaf_uplink_gbps), s.job.crossing_gbps,
                         0.05 * cfg.leaves + GBPS, "leaf uplink sum", at=s.t)
            share = s.job.leaf_uplink_gbps[0] / demand
            if share == 0:
                factor = 1.0
                if demand > 0 and s.delivered_gbps > 0:
                    assert s.affected_flow_penalty_pct == 0, f"t={s.t}"
        keep = 1.0 - (1.0 - factor) * share
        if s.delivered_gbps > 0:
            assert_close(
                s.goodput_penalty_pct, 100.0 * (1.0 - factor) * share,
                0.051 + (0.0 if s.job is None else 0.05 * 100.0 / demand),
                "fabric goodput penalty vs one leaf's share", at=s.t,
            )
        if not hit:
            assert s.goodput_penalty_pct == 0 or gray, f"t={s.t}: a penalty with no gray link"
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
                # DCI-038: DCQCN holds the excess at the senders; PFC fires
                # iff a burst's share per ingress port passes XOFF, and the
                # paused ports' time is not delivered.
                e = s.episode
                assert s.pfc is not None, f"t={s.t}: lossless Ethernet without a PFC readout"
                if e is None:
                    assert s.pause_events_s == 0, f"t={s.t}: pauses with no episode"
                    assert_close(s.delivered_gbps, demand * keep, GBPS + 1e-9,
                                 "delivered vs demand below 100%", at=s.t)
                else:
                    if e.per_port_kb > e.xoff_kb + 0.1:
                        assert e.pfc_fired, f"t={s.t}: past XOFF and no PFC"
                    if e.per_port_kb < e.xoff_kb - 0.1:
                        assert not e.pfc_fired, f"t={s.t}: PFC below XOFF"
                    if not e.pfc_fired:
                        assert e.pause_us == 0 and e.ports_paused == 0, f"t={s.t}"
                    assert s.pause_events_s == e.ports_paused * C("incast_bursts_per_s")
                    assert e.peak_queue_kb <= e.peak_queue_fluid_kb + 0.1, (
                        f"t={s.t}: per-CNP halving is the sharper reaction"
                    )
                    assert_close(
                        s.delivered_gbps,
                        max(0.0, demand * (1 - e.throttled_share)
                            - e.paused_capacity_gbps * C("incast_bursts_per_s")) * keep,
                        GBPS + demand * 1e-6 + 0.01,
                        "delivered vs demand x (1 - throttled) - paused", at=s.t,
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

        # DCI-048: the hash model behind the worst link.
        if campus:
            assert s.ecmp is None, f"t={s.t}: an ECMP group on the campus tree"
        elif s.job is not None and s.job.crossing_gbps == 0:
            assert s.ecmp is None and s.worst_link_pct == 0, f"t={s.t}: a local job loads a link"
        else:
            e = s.ecmp
            assert e is not None and e.groups == 2 * cfg.leaves, f"t={s.t}"
            wires = s.spines_alive * cfg.lag_members
            assert e.links_per_group == wires, f"t={s.t}"
            assert 0.0 <= e.imbalance <= e.imbalance_static + 1e-9, f"t={s.t}: adaptive made it worse"
            assert e.worst_link_flows >= e.fair_flows - 1e-6, f"t={s.t}: max below the mean"
            assert e.worst_link_flows <= e.flows_per_group + 1e-6, f"t={s.t}: more flows than exist"
            assert 0.0 <= e.p_no_collision <= 1.0, f"t={s.t}"
            if wires == 1:
                assert e.imbalance_static == 0, f"t={s.t}: one path cannot collide"
            # DCI-393: ECMP over LAGs. The fields exist only with a LAG, the
            # reachable wires are S m / d with d a divisor of gcd(S, m), no
            # hash can beat an even spread over the wires it reaches, and the
            # lit members are those wires, counted.
            if cfg.lag_members == 1:
                assert e.lag_members is None and e.polarization_gcd is None, f"t={s.t}"
                assert "lagMembers" not in e.model_dump(by_alias=True), f"t={s.t}"
            else:
                m = cfg.lag_members
                g = math.gcd(s.spines_alive, m)
                for d, n, lit, used in (
                    (e.polarization_gcd, e.effective_links_per_group,
                     e.lit_members, e.wires_used_fraction),
                    (e.downlink_polarization_gcd, e.downlink_effective_links_per_group,
                     e.downlink_lit_members, e.downlink_wires_used_fraction),
                ):
                    assert d >= 1 and g % d == 0 and n * d == wires, f"t={s.t}: d={d}"
                    assert len(lit) == s.spines_alive, f"t={s.t}"
                    assert all(0 <= b < m for row in lit for b in row), f"t={s.t}"
                    if e.adaptive:
                        assert used == 1.0 and sum(map(len, lit)) == wires, f"t={s.t}"
                    else:
                        assert sum(map(len, lit)) == n, f"t={s.t}: lit wires vs n_eff"
                        assert_close(used, 1.0 / d, 1e-6, "wires used vs 1/d", at=s.t)
                n_min = min(e.effective_links_per_group, e.downlink_effective_links_per_group)
                assert e.worst_link_flows >= e.flows_per_group / n_min - 1e-3, (
                    f"t={s.t}: worst wire below an even spread over the reachable wires"
                )
                assert_close(e.fair_flows, e.flows_per_group / wires, 1e-3,
                             "fair share over all wires", at=s.t)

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
        burst_us = s.episode.queue_delay_us if s.episode is not None else 0.0
        assert s.latency_us <= hops * C("base_hop_us") / (1 - C("rho_clamp")) \
            + burst_us + 0.005, f"t={s.t}: latency {s.latency_us}"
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
