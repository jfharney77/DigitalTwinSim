"""TI-046: two PDUs. The spec's acceptance criteria, and the failover planner."""

from __future__ import annotations

from itertools import product

import pytest

from app.constants import value as C
from app.engine import simulate
from app.labs import GRADABLE_BY_ID, REFERENCE_SOLUTIONS, grade_scenario
from app.models import LOAD_SLOTS, RackConfig, RackLoad, Scenario, SimEvent
from app.planner import plan_response
from app.presets import BALANCED, GUIDED_SCENARIOS, HEAVY_PHASE, SECOND_FEED
from app.validation import validate

GUIDED = {g.id: g for g in GUIDED_SCENARIOS}
WORKED = GUIDED["the-second-feed-is-not-spare"].scenario
PER_AMP = C("phase_voltage_v") * C("power_factor")


def _mixed() -> RackConfig:
    """Dual- and single-corded loads on every phase."""
    specs = [(900, "A", 2, "A"), (700, "B", 2, "A"), (500, "C", 2, "A"),
             (400, "A", 1, "A"), (300, "B", 1, "B"), (250, "C", 1, "B"),
             (0, "C", 2, "A"), (0, "C", 2, "A")]
    return RackConfig(second_feed=True, loads=[
        RackLoad(label=f"S{i}", power_w=w, phase=p, cords=c, feed=f)
        for i, (w, p, c, f) in enumerate(specs)
    ])


def test_feed_a_plus_feed_b_is_the_live_load_on_every_tick():
    events = [SimEvent(at_s=20, action="fail-feed", feed="B"),
              SimEvent(at_s=40, action="restore-feed", feed="B"),
              SimEvent(at_s=60, action="fail-feed", feed="A"),
              SimEvent(at_s=80, action="restore-feed", feed="A"),
              SimEvent(at_s=100, action="utility-fail"),
              SimEvent(at_s=200, action="utility-restore")]
    for sc in (WORKED, Scenario(config=_mixed(), duration_s=300, events=events)):
        for s in simulate(sc)[0]:
            a, b = s.feeds["A"], s.feeds["B"]
            live = sum(w for r, w in s.region_watts.items() if r.startswith("load-"))
            assert a.input_w + b.input_w == pytest.approx(live, abs=0.5), s.t
            assert live == pytest.approx(s.pdu_input_w, abs=0.5), s.t
            if not s.utility_on:
                assert b.input_w == 0 and not b.energised
                assert s.battery_output_w * C("inverter_efficiency") \
                    == pytest.approx(a.input_w, abs=0.2), s.t
            else:
                assert s.ac_input_w == pytest.approx(
                    a.input_w / C("ups_pass_efficiency") + b.input_w
                    + s.charge_draw_w, abs=0.3), s.t


@pytest.mark.parametrize("dead, survivor", [("B", "A"), ("A", "B")])
def test_failover_pct_before_is_the_measured_percentage_after(dead, survivor):
    cfg = _mixed().model_copy(update={"breaker_amps": 32})
    trace = simulate(Scenario(config=cfg, duration_s=30, events=[
        SimEvent(at_s=10, action="fail-feed", feed=dead)]))[0]
    assert trace[10].feeds[survivor].phase_pct == trace[9].feeds[survivor].failover_pct
    assert trace[10].feeds[dead].input_w == 0


def test_a_utility_failure_takes_the_feed_the_ups_does_not_back():
    trace = simulate(Scenario(config=_mixed(), duration_s=30, events=[
        SimEvent(at_s=10, action="utility-fail")]))[0]
    assert trace[10].feeds["A"].phase_pct == trace[9].feeds["A"].failover_pct
    assert trace[10].feeds["B"].input_w == 0
    # The battery is asked for more than PDU A carried a second earlier.
    assert trace[10].battery_output_w > trace[9].feeds["A"].input_w
    # Single-corded servers on PDU B are dark; those on A are not.
    assert trace[10].region_watts["load-5"] == 0
    assert trace[10].region_watts["load-4"] == 400


def test_the_worked_case_trips_between_106_and_108_seconds_then_both_are_gone():
    before = simulate(WORKED)[0][59]
    for f in "AB":
        assert before.feeds[f].phase_pct["A"] == 62.5
        assert before.feeds[f].failover_pct["A"] == 125.0
    trace, log, summary = simulate(WORKED)
    trip = next(e for e in log if "breaker tripped" in e.message)
    assert trip.message.startswith("PDU A phase A")
    assert 106 <= trip.t - 60 <= 108
    last = trace[-1]
    assert last.pdu_input_w == 0
    assert last.feeds["A"].tripped_phases == ["A"] and not last.feeds["B"].energised
    assert summary.tripped_phases == ["A"] and summary.worst_failover_pct == 125.0


def test_the_specs_2300_watts_trips_sooner_under_this_twins_power_factor():
    """2,300 W a feed is 63.8% at PF 0.98, not the 62.5% of a unity-power-factor
    sum, so the survivor is at 127.5% and trips in 96 s."""
    cfg = SECOND_FEED.model_copy(update={"loads": [
        ld.model_copy(update={"power_w": 1150}) if ld.power_w else ld
        for ld in SECOND_FEED.loads]})
    trace, log, _ = simulate(WORKED.model_copy(update={"config": cfg}))
    assert trace[0].feeds["A"].phase_pct["A"] == 63.8
    trip = next(e for e in log if "breaker tripped" in e.message)
    assert trip.t - 60 == 95


def test_the_thermal_breaker_runs_per_pdu():
    cfg = SECOND_FEED.model_copy(update={"breaker_model": "thermal"})
    trace = simulate(WORKED.model_copy(update={"config": cfg, "duration_s": 3600}))[0]
    assert not trace[59].tripped_phases
    assert trace[-1].feeds["A"].tripped_phases == []  # 125% holds under 1.3 x
    assert trace[-1].breaker_theta["A"] > trace[59].breaker_theta["A"]


def test_a_rack_at_40_percent_a_feed_never_warns_and_survives_either_loss():
    watts = int(0.40 * 16 * PER_AMP)  # per PDU per phase
    cfg = RackConfig(second_feed=True, loads=[
        RackLoad(label=f"S{i}", power_w=watts, phase=p) for i, p in enumerate("ABCABC")
    ] + [RackLoad(power_w=0)] * 2)
    # Two dual-corded loads a phase: each PDU carries one load's watts.
    for dead in "AB":
        sc = Scenario(config=cfg, duration_s=3600, events=[
            SimEvent(at_s=10, action="fail-feed", feed=dead)])
        rules = {v.rule_id: v.level for v in validate(sc)}
        assert rules["breaker"] == rules["failover"] == "ok"
        trace = simulate(sc)[0]
        assert not trace[-1].tripped_phases
        assert trace[-1].pdu_input_w == 6 * watts
        assert max(trace[9].feeds["A"].phase_pct.values()) <= 40.0
        assert max(trace[10].feeds[{"A": "B", "B": "A"}[dead]].phase_pct.values()) <= 80.0


def test_the_validation_fires_above_80_percent_failover():
    rules = {v.rule_id: v for v in validate(WORKED)}
    assert rules["breaker"].level == "ok"  # 62.5% looks healthy
    assert rules["failover"].level == "warning"
    assert "125%" in rules["failover"].message
    assert not any(v.rule_id == "failover" for v in validate(Scenario(config=BALANCED)))


def test_without_the_second_feed_the_new_fields_are_nowhere():
    sc = Scenario(config=HEAVY_PHASE, duration_s=30, events=[
        SimEvent(at_s=5, action="fail-feed", feed="B")])
    trace, _, summary = simulate(sc)
    wire = trace[-1].model_dump(by_alias=True)
    assert "feeds" not in wire and "worstFailoverPct" not in summary.model_dump(by_alias=True)
    assert "secondFeed" not in sc.config.model_dump(by_alias=True)
    assert set(sc.config.loads[0].model_dump(by_alias=True)) == {"label", "powerW", "phase"}
    assert trace[-1].pdu_input_w == 3200  # fail-feed means nothing with one PDU


def test_planner_answers_the_worked_case():
    plan = plan_response(SECOND_FEED, [])
    assert plan.rungs == []
    f = plan.failover
    assert f.worst_failover_pct == 125.0
    # Staying on phase A, two 1,127 W servers fit under 80% (2,885 W), not three.
    assert f.keeping_phases.removed == [0, 1] and f.keeping_phases.moves == []
    assert f.keeping_phases.worst_failover_pct == 62.5
    # Re-plugging across phases, none has to leave.
    assert f.replugging.removed == [] and len(f.replugging.moves) == 2
    assert f.replugging.worst_failover_pct <= 80
    assert plan_response(BALANCED, []).failover is None


def test_planner_removal_count_matches_brute_force():
    cfg = _mixed().model_copy(update={"loads": [
        ld.model_copy(update={"power_w": 1800 if ld.power_w else 0})
        for ld in _mixed().loads]})
    plan = plan_response(cfg, []).failover.replugging
    live = [i for i, ld in enumerate(cfg.loads) if ld.power_w > 0]
    fewest = len(live)
    for choice in product((None, "A", "B", "C"), repeat=len(live)):
        worst = max(
            sum(cfg.loads[i].power_w for i, c in zip(live, choice)
                if c == p and (cfg.loads[i].cords == 2 or cfg.loads[i].feed == f))
            for f in "AB" for p in "ABC")
        if worst <= 0.8 * 16 * PER_AMP:
            fewest = min(fewest, choice.count(None))
    assert len(plan.removed) == fewest > 0
    assert len(cfg.loads) == LOAD_SLOTS


def test_a_second_feed_does_not_pass_a_lab():
    for lab_id in REFERENCE_SOLUTIONS:
        start = Scenario.model_validate(GRADABLE_BY_ID[lab_id].start)
        cheat = start.model_copy(update={
            "config": start.config.model_copy(update={"second_feed": True})})
        assert grade_scenario(lab_id, cheat) == grade_scenario(lab_id, start)
