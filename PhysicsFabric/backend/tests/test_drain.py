"""DCI-106 and DCI-109: where the gray link runs, what a queue costs on every
link, and whether to drain the gray link or keep it.

The smooth-queue table is the spec's own (Q = 1/(1 - rho), S = 4, goodput from
the unchanged link model on the ``sn6000-static`` preset). The engine uses its
own discontinuous queue rule, and the two are kept apart: ``linkphy`` takes
the queue as an argument, and the engine passes ``queue_factor``.
"""

from __future__ import annotations

import math

import pytest

from twinkit import linkphy
from app.constants import GRAY_LINK_KEY, GRAY_LINK_KEY_CAMPUS
from app.constants import value as C
from app.engine import (
    gray_link_health,
    gray_link_key,
    queue_factor,
    simulate,
)
from app.models import Scenario, SimEvent
from app.presets import (
    ALLREDUCE,
    CAMPUS,
    CAMPUS_DAY,
    ELEPHANTS,
    GUIDED_SCENARIOS,
    SN6000_ADAPTIVE,
    SN6000_STATIC,
    STEADY,
    X800_FABRIC,
)

GRAY = SimEvent(at_s=10, action="gray-failure")
DRAIN = SimEvent(at_s=30, action="drain-gray")
UNDRAIN = SimEvent(at_s=50, action="undrain-gray")


def run(config, workload, events=(), duration_s=60):
    return simulate(Scenario(
        config=config, workload=workload, duration_s=duration_s, events=list(events),
    ))


def goodput(margin_db: float) -> float:
    """Go-back-N goodput on an 800 Gb/s uplink: the spec table's g."""
    return gray_link_health(SN6000_STATIC, margin_db).goodput_gbn


# --- DCI-106: the gray link's key and the queue on every link ---------------


def test_the_gray_link_is_named_only_while_a_gray_failure_is_active():
    trace, _, _ = run(SN6000_STATIC, STEADY, [
        GRAY, SimEvent(at_s=40, action="clear-gray"),
    ])
    assert all(s.gray_link is None for s in trace[:10])
    assert all(s.gray_link == GRAY_LINK_KEY == "l0-s2" for s in trace[10:40])
    assert all(s.gray_link is None for s in trace[40:])
    assert all(s.drain_advice is None for s in trace[:10] + trace[40:])


def test_the_gray_link_is_not_the_worst_link():
    """Load and health are independent, and the drawing must show it."""
    for wl in (STEADY, ALLREDUCE, ELEPHANTS):
        s = run(SN6000_STATIC, wl, [GRAY])[0][-1]
        worst = max(s.link_load, key=s.link_load.get)
        assert worst == "l0-s0" and s.gray_link != worst
        assert s.gray_link in s.link_load


def test_a_two_spine_fabric_puts_the_gray_link_on_its_last_spine():
    cfg = SN6000_STATIC.model_copy(update={"spines": 2})
    assert gray_link_key(cfg) == "l0-s1"
    s = run(cfg, STEADY, [GRAY])[0][-1]
    assert s.gray_link == "l0-s1" and s.gray_link in s.link_load


def test_the_campus_tree_never_names_a_gray_link():
    trace, _, _ = run(CAMPUS, CAMPUS_DAY, [GRAY, DRAIN], duration_s=40)
    assert all(s.gray_link is None and s.drain_advice is None for s in trace)
    assert GRAY_LINK_KEY_CAMPUS in trace[-1].link_load
    assert set(trace[-1].link_queue_mult) == set(trace[-1].link_load)


def test_below_the_onset_every_bead_is_the_engines_linear_rule():
    s = run(SN6000_STATIC, STEADY)[0][-1]
    assert set(s.link_queue_mult) == set(s.link_load)
    for key, pct in s.link_load.items():
        assert pct / 100.0 < C("queue_onset")
        assert s.link_queue_mult[key] == round(1.0 + 0.2 * pct / 100.0, 3), key
    assert max(s.link_queue_mult.values()) < 1.1, "steady: every bead near its minimum"


def test_the_worst_links_bead_is_the_largest_on_elephants():
    s = run(SN6000_STATIC, ELEPHANTS)[0][-1]
    assert max(s.link_queue_mult, key=s.link_queue_mult.get) == "l0-s0"
    assert s.link_queue_mult["l0-s0"] == round(queue_factor(s.worst_link_pct / 100.0), 3)


def test_the_gray_links_queue_is_at_least_its_neighbours_at_equal_load():
    """Retransmitted frames ride the same wire: rho / g, not rho."""
    s = run(SN6000_ADAPTIVE, ALLREDUCE, [GRAY])[0][-1]
    assert s.link_load["l0-s2"] == s.link_load["l0-s1"]
    assert s.link_queue_mult["l0-s2"] > s.link_queue_mult["l0-s1"]
    g = s.link_health.goodput_factor
    assert s.link_queue_mult["l0-s2"] == round(
        queue_factor(s.link_load["l0-s2"] / 100.0 / g), 3)
    for rho in (0.1, 0.5, 0.89, 0.95):
        for factor in (1.0, 0.9, 0.5):
            assert queue_factor(rho / factor) >= queue_factor(rho)


def test_the_bead_jumps_at_the_onset_and_is_clamped():
    assert queue_factor(0.9) == pytest.approx(1.18)
    assert queue_factor(0.9001) == pytest.approx(1.0 / (1.0 - 0.9001))
    assert queue_factor(5.0) == pytest.approx(1.0 / (1.0 - C("rho_clamp")))
    assert queue_factor(0.0) == 1.0


def test_the_per_link_fields_leave_latency_alone():
    """``latency_us`` is still the fabric-wide worst link through the same
    rule, with or without a gray link on the map."""
    plain = run(SN6000_STATIC, ALLREDUCE)[0]
    gray = run(SN6000_STATIC, ALLREDUCE, [GRAY])[0]
    assert [s.latency_us for s in plain] == [s.latency_us for s in gray]
    for s in plain:
        assert s.latency_us == round(
            2 * C("base_hop_us") * queue_factor(s.worst_link_pct / 100.0), 2)


# --- DCI-109: linkphy.drain_margin ------------------------------------------

# rho, drain cost, mu* mean flow, g there, mu* slowest flow, g there
TABLE = [
    (0.30, 1.67, -1.201, 0.720, -1.099, 0.900),
    (0.40, 2.14, -1.217, 0.680, -1.124, 0.867),
    (0.50, 3.00, -1.222, 0.667, -1.146, 0.833),
    (0.60, 5.00, -1.217, 0.680, -1.164, 0.800),
    (0.70, 15.0, -1.201, 0.720, -1.180, 0.767),
    (0.74, 75.0, -1.191, 0.743, -1.186, 0.753),
]


@pytest.mark.parametrize("row", TABLE, ids=[f"rho={r[0]}" for r in TABLE])
def test_drain_margin_reproduces_the_spec_table(row):
    rho, cost, mu_mean, g_mean, mu_slow, g_slow = row
    assert linkphy.drain_cost(rho, 4) == pytest.approx(cost, rel=5e-3)
    mean = linkphy.drain_margin(rho, 4, "mean-flow", goodput)
    slow = linkphy.drain_margin(rho, 4, "slowest-flow", goodput)
    assert mean == pytest.approx(mu_mean, abs=0.005)
    assert slow == pytest.approx(mu_slow, abs=0.005)
    assert goodput(mean) == pytest.approx(g_mean, abs=0.002)
    assert goodput(slow) == pytest.approx(g_slow, abs=0.002)
    # At the line the two costs are equal.
    exact = linkphy.drain_cost(rho, 4)
    assert linkphy.keep_cost_mean(rho, 4, goodput(mean)) == pytest.approx(exact, rel=1e-6)
    assert linkphy.keep_cost_slowest(rho, goodput(slow)) == pytest.approx(exact, rel=1e-6)


def test_the_slowest_flow_line_is_never_below_the_mean_flow_line():
    """Collectives drain earlier: they wait for the sick link's own flows."""
    for spines in (2, 4, 8):
        for i in range(1, 20):
            rho = 0.04 * i
            mean = linkphy.drain_margin(rho, spines, "mean-flow", goodput)
            slow = linkphy.drain_margin(rho, spines, "slowest-flow", goodput)
            if mean is None or slow is None:
                assert linkphy.survivor_load(rho, spines) >= 1.0 or mean is None
                continue
            assert slow >= mean - 1e-9, (spines, rho)


def test_the_drain_line_sits_in_a_narrow_band():
    lines = [linkphy.drain_margin(r[0], 4, rule, goodput)
             for r in TABLE for rule in linkphy.DRAIN_RULES]
    assert max(lines) - min(lines) < 0.13


def test_no_drain_line_when_the_survivors_cannot_carry_the_leaf():
    assert linkphy.drain_margin(0.75, 4, "mean-flow", goodput) is None
    assert linkphy.drain_margin(0.8, 4, "slowest-flow", goodput) is None
    assert linkphy.drain_margin(0.3, 1, "mean-flow", goodput) is None
    assert linkphy.drain_cost(0.3, 1) == math.inf
    with pytest.raises(ValueError):
        linkphy.drain_margin(0.3, 4, "fastest-flow", goodput)


def test_what_draining_costs_the_survivors():
    """The ratio Q(4 rho / 3) / Q(rho) the spec quotes."""
    for rho, ratio in ((0.3, 1.17), (0.5, 1.5), (0.6, 2.0), (0.7, 4.5), (0.74, 19.5)):
        got = linkphy.drain_cost(rho, 4) / linkphy.queue_mm1(rho)
        assert got == pytest.approx(ratio, rel=5e-3)


# --- DCI-109: the engine's advice and the drain events ----------------------


def test_steady_at_the_default_margin_says_drain():
    s = run(SN6000_STATIC, STEADY, [GRAY])[0][-1]
    a = s.drain_advice
    assert s.link_health.margin_db == -1.11
    assert (a.advice, a.rule, a.drained) == ("drain", "mean-flow", False)
    assert (a.leaf_load_pct, a.survivor_load_pct, a.spines) == (42.8, 57.1, 4)
    assert a.drain_cost < a.keep_cost == a.keep_cost_mean < a.keep_cost_max
    assert a.drain_margin_db > -1.11, "the margin is already below the line"


def test_allreduce_at_the_default_margin_says_drain_later():
    s = run(SN6000_STATIC, ALLREDUCE, [GRAY])[0][-1]
    a = s.drain_advice
    assert (a.advice, a.rule) == ("drain-later", "slowest-flow")
    assert a.leaf_load_pct == 68.6
    assert a.survivor_load_pct == pytest.approx(91.5, abs=0.15)
    assert a.survivor_load_pct / 100.0 > C("queue_onset")
    assert a.keep_cost == a.keep_cost_max < a.drain_cost
    assert a.drain_cost > 10.0
    assert not a.survivors_overloaded


def test_draining_under_allreduce_pushes_the_worst_link_past_the_knee():
    trace, log, _ = run(SN6000_STATIC, ALLREDUCE, [GRAY, DRAIN])
    before, after = trace[20], trace[40]
    assert before.worst_link_pct == 68.6
    assert before.link_queue_mult["l0-s0"] == 1.137
    assert after.worst_link_pct == pytest.approx(91.5, abs=0.15)
    assert after.link_queue_mult["l0-s0"] == pytest.approx(11.72, abs=0.15)
    assert after.worst_link_pct / 100.0 > C("queue_onset")
    assert after.latency_us > 10 * before.latency_us
    assert after.drain_advice.drained and after.drain_advice.advice == "drain-later"
    assert any("l0-s2 drained" in e.message and "3 surviving" in e.message for e in log)


def test_adaptive_routing_turns_drain_later_into_drain():
    s = run(SN6000_ADAPTIVE, ALLREDUCE, [GRAY])[0][-1]
    assert s.drain_advice.advice == "drain"
    assert s.drain_advice.survivor_load_pct / 100.0 < C("queue_onset")


def test_a_healthy_margin_says_keep():
    for wl in (STEADY, ALLREDUCE):
        s = run(SN6000_STATIC, wl, [SimEvent(at_s=10, action="gray-failure", value=1.0)])[0][-1]
        assert s.drain_advice.advice == "keep", wl.pattern
        assert s.drain_advice.keep_cost <= s.drain_advice.drain_cost


def test_a_link_far_down_the_cliff_is_drained_even_past_the_knee():
    """At -1.25 dB the all-reduce's own flows cost more than the queue."""
    s = run(SN6000_STATIC, ALLREDUCE,
            [SimEvent(at_s=10, action="gray-failure", value=-1.25)])[0][-1]
    assert s.drain_advice.advice == "drain"
    assert s.drain_advice.drain_margin_db > -1.25


def test_survivors_that_cannot_carry_the_leaf_are_never_a_drain():
    s = run(SN6000_STATIC, ELEPHANTS, [GRAY])[0][-1]
    a = s.drain_advice
    assert a.survivors_overloaded and a.survivor_load_pct > 100.0
    assert a.advice == "drain-later" and a.drain_margin_db is None


def test_the_advice_agrees_with_the_drain_line():
    """Below the line drain, above it not, at the same load."""
    for wl in (STEADY, ALLREDUCE):
        at = run(SN6000_STATIC, wl, [GRAY])[0][-1].drain_advice
        line = at.drain_margin_db
        for offset, expect_drain in ((-0.02, True), (0.02, False)):
            s = run(SN6000_STATIC, wl, [SimEvent(
                at_s=10, action="gray-failure", value=round(line + offset, 2))])[0][-1]
            assert (s.drain_advice.advice == "drain") is expect_drain, (wl.pattern, offset)


def test_a_drain_moves_one_leafs_traffic_and_conserves_it():
    """The gray link carries nothing, each survivor on its leaf carries
    S/(S - 1) of what it did, no other leaf moves, and the leaf's fair-share
    traffic is the same before and after: S x rho == (S - 1) x S rho/(S - 1)."""
    trace, _, _ = run(SN6000_STATIC, STEADY, [GRAY, DRAIN])
    before, after = trace[20], trace[40]
    spines = SN6000_STATIC.spines
    scale = spines / (spines - 1)
    assert after.link_load["l0-s2"] == 0.0 and after.link_queue_mult["l0-s2"] == 1.0
    for key, pct in before.link_load.items():
        if key == "l0-s2":
            continue
        if key.startswith("l0-"):
            assert after.link_load[key] == pytest.approx(pct * scale, abs=0.1), key
        else:
            assert after.link_load[key] == pct, key
    a = after.drain_advice
    assert (spines - 1) * a.survivor_load_pct == pytest.approx(spines * a.leaf_load_pct, abs=0.3)
    assert (before.worst_link_pct, after.worst_link_pct) == (42.8, 57.1)
    # The survivors have room, so nothing is lost and nothing is taxed.
    assert after.delivered_gbps == after.demanded_gbps
    assert after.lost_gbps == 0 and after.goodput_penalty_pct == 0
    assert after.affected_flow_penalty_pct == 0
    assert after.mean_link_pct == before.mean_link_pct
    assert after.gray_link == "l0-s2" and after.link_health is not None
    assert after.status_all_green


def test_a_drained_link_taxes_no_flow():
    trace, _, _ = run(SN6000_STATIC, STEADY, [GRAY, DRAIN])
    healthy, gray, drained = trace[5], trace[20], trace[40]
    assert gray.fct_ms > healthy.fct_ms and gray.delivered_gbps < healthy.delivered_gbps
    assert drained.delivered_gbps == healthy.delivered_gbps
    assert healthy.fct_ms < drained.fct_ms < gray.fct_ms


def test_undrain_and_clear_both_end_the_drain():
    trace, log, _ = run(SN6000_STATIC, STEADY, [GRAY, DRAIN, UNDRAIN])
    assert trace[55] == trace[20].model_copy(update={"t": 55})
    assert any("back in service" in e.message for e in log)
    cleared, _, _ = run(SN6000_STATIC, STEADY, [
        GRAY, DRAIN, SimEvent(at_s=40, action="clear-gray"),
        SimEvent(at_s=50, action="gray-failure"),
    ])
    assert cleared[45] == cleared[5].model_copy(update={"t": 45})
    assert cleared[55] == cleared[20].model_copy(update={"t": 55}), "a new gray link is not drained"


def test_a_drain_with_no_gray_link_changes_nothing():
    for cfg, wl in ((SN6000_STATIC, ALLREDUCE), (X800_FABRIC, STEADY), (CAMPUS, CAMPUS_DAY)):
        plain, _, plain_summary = run(cfg, wl)
        drained, log, summary = run(cfg, wl, [DRAIN, UNDRAIN])
        assert plain == drained and plain_summary == summary
        assert any("Drain not applied" in e.message for e in log)


def test_a_drain_survives_a_spine_loss_on_the_remaining_uplinks():
    trace, _, _ = run(SN6000_STATIC, STEADY, [
        GRAY, DRAIN, SimEvent(at_s=40, action="kill-spine"),
    ])
    s = trace[-1]
    assert s.spines_alive == 3 and s.drain_advice.spines == 3
    assert s.link_load["l0-s2"] == 0.0 and s.link_load["l0-s3"] == 0.0
    assert s.link_load["l0-s0"] == s.worst_link_pct
    one = SN6000_STATIC.model_copy(update={"spines": 1})
    lone, log, _ = run(one, STEADY, [GRAY, DRAIN])
    assert lone[-1].drain_advice.advice == "keep"
    assert lone[-1].drain_advice.drain_cost is None and not lone[-1].drain_advice.drained
    assert any("no other live uplink" in e.message for e in log)


def test_the_drain_scenario_narration_matches_the_screen():
    """The guided scenario quotes numbers; they must be the ones on screen."""
    guided = next(g for g in GUIDED_SCENARIOS if g.id == "drain-or-keep")
    trace, _, _ = simulate(guided.scenario)
    assert guided.scenario.config.spines == 4
    gray, drained = trace[100], trace[200]
    assert gray.gray_link == "l0-s2" and gray.link_health.margin_db == -1.11
    a = gray.drain_advice
    assert (a.advice, a.keep_cost, a.drain_cost) == ("drain", 1.124, 1.114)
    assert (gray.worst_link_pct, drained.worst_link_pct) == (42.8, 57.1)
    assert (gray.fct_ms, drained.fct_ms) == (0.8, 0.71)
    later, hurt = trace[300], trace[400]
    a = later.drain_advice
    assert (a.advice, a.rule, a.keep_cost, a.drain_cost) == (
        "drain-later", "slowest-flow", 1.303, 11.664)
    assert (later.worst_link_pct, hurt.worst_link_pct) == (68.6, 91.4)
    assert (later.latency_us, hurt.latency_us) == (2.27, 23.33)
    assert (later.fct_ms, hurt.fct_ms) == (0.83, 7.47)
    adaptive, held = trace[500], trace[580]
    a = adaptive.drain_advice
    assert (a.advice, a.keep_cost, a.drain_cost) == ("drain", 1.288, 1.167)
    assert (adaptive.worst_link_pct, held.worst_link_pct) == (62.5, 83.4)
    assert held.latency_us == 2.33
    assert round(a.goodput_factor, 3) == 0.886
    assert all(s.status_all_green for s in trace)
