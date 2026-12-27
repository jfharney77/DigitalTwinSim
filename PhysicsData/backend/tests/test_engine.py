"""Full-trace invariants for the data & observability engine — spec
06's mechanics as pytest: min(stages) and the moving bottleneck, the
freshness lag, GPU idle, KV offload, and the scored console."""

from __future__ import annotations

from app.anatomy import MAPS
from app.engine import simulate, stage_rates
from app.models import Scenario, SimEvent, Workload
from app.presets import (
    CONSOLE,
    CONSOLE_DEAF,
    CONSOLE_TOUCHY,
    DEFAULT_WL,
    GUIDED_SCENARIOS,
    HUNGRY_WL,
    PIPELINE_CPU,
    PIPELINE_GPU,
    PIPELINE_KV,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

ISSUES = [
    SimEvent(at_h=48, action="inject-capacity"),
    SimEvent(at_h=120, action="inject-gray"),
    SimEvent(at_h=240, action="inject-fan-drift"),
]


def run(s: Scenario):
    return simulate(s)


# Scenario-driven: one state per tick and no narrative phases, which the
# profile says out loud. What it does check on every tick: the named clock
# advances, and the map-colouring field paints exactly the map's regions — no
# id the map does not draw, no region left grey.
# One profile per product, because each product has its own map.
def profile_for(config) -> TraceProfile:
    return TraceProfile(
        no_phases="per-tick physics trace: one state per timestep, no narrative phases",
        anatomy=MAPS[config.product],
        painted=("region_load",),
        clock="t_h",
    )


PROFILED_SCENARIOS = [
    Scenario(config=CONSOLE, duration_h=200, events=ISSUES[:2]),
    Scenario(config=PIPELINE_CPU, workload=DEFAULT_WL, duration_h=48),
]


def test_trace_invariants():
    for s in PROFILED_SCENARIOS:
        assert_trace_invariants(run(s)[0], profile_for(s.config))
    assert_deterministic(lambda: run(PROFILED_SCENARIOS[0]))


def test_every_product_map_is_profiled():
    """The profile is per product: a product no scenario above reaches would
    have its engine-to-map contract unchecked."""
    assert {s.config.product for s in PROFILED_SCENARIOS} == set(MAPS)


def test_throughput_is_min_of_stage_rates():
    trace, _, _ = run(Scenario(config=PIPELINE_CPU, workload=DEFAULT_WL, duration_h=48))
    rates = stage_rates(PIPELINE_CPU)
    slowest = min(rates.values())
    s = trace[-1]
    assert s.bottleneck == "process"
    assert s.throughput_tbh <= slowest + 0.01
    # Arrival (8) exceeds the constraint (6): throughput pins at min().
    assert abs(s.throughput_tbh - slowest) < 0.1


def test_fixing_the_bottleneck_moves_it():
    trace, log, _ = run(
        Scenario(
            config=PIPELINE_CPU, workload=DEFAULT_WL, duration_h=360,
            events=[SimEvent(at_h=120, action="toggle-gpu-process")],
        )
    )
    before = trace[100]
    after = trace[200]
    assert before.bottleneck == "process"
    assert after.bottleneck != "process", "the constraint must relocate"
    assert after.throughput_tbh >= before.throughput_tbh
    assert any("GPU processing ON" in e.message for e in log)


def test_backlog_and_freshness_grow_when_arrival_exceeds_the_constraint():
    wl = DEFAULT_WL.model_copy(update={"raw_arrival_tbh": 12})
    trace, _, summary = run(Scenario(config=PIPELINE_CPU, workload=wl, duration_h=360))
    mid = trace[150]
    end = trace[-1]
    assert end.stage_backlogs_tb["process"] > mid.stage_backlogs_tb["process"]
    assert end.freshness_lag_h > mid.freshness_lag_h
    assert summary.peak_freshness_lag_h > 24, "days-old data, no error message"


def test_gpu_idle_reflects_serving_shortfall():
    hungry = DEFAULT_WL.model_copy(update={"gpu_read_demand_tbh": 30})
    starved, _, _ = run(Scenario(config=PIPELINE_CPU, workload=hungry, duration_h=48))
    assert starved[-1].gpu_idle_due_to_data_pct > 20
    fed, _, _ = run(
        Scenario(config=PIPELINE_GPU,
                 workload=DEFAULT_WL.model_copy(update={"gpu_read_demand_tbh": 8}),
                 duration_h=48)
    )
    assert fed[-1].gpu_idle_due_to_data_pct < 5


def test_the_starvation_warning_and_the_idle_gauge_agree():
    """The validation rule and the gauge use one expression: a warning
    means the gauge opens above zero, and no warning means it opens at zero."""
    from app.presets import GUIDED_SCENARIOS
    from app.validation import validate

    for demand in (8, 10, 11, 12, 16, 30, 40):
        sc = Scenario(
            config=PIPELINE_CPU,
            workload=DEFAULT_WL.model_copy(update={"gpu_read_demand_tbh": demand}),
            duration_h=48,
        )
        warned = any(v.rule_id == "starvation" for v in validate(sc))
        first = run(sc)[0][1].gpu_idle_due_to_data_pct
        assert warned == (first > 0), (demand, warned, first)

    guided = next(g for g in GUIDED_SCENARIOS if g.id == "find-the-bottleneck")
    assert any(v.rule_id == "starvation" for v in validate(guided.scenario))
    trace = run(guided.scenario)[0]
    assert trace[1].gpu_idle_due_to_data_pct > 20, "the shortfall must be visible"


def test_the_limiter_names_what_sets_the_pace():
    """process binds, then index while the backlog drains, then the
    sources: once nothing is full the limiter is 'arrival', even though
    the slowest stage is still index."""
    from app.presets import GUIDED_SCENARIOS

    guided = next(g for g in GUIDED_SCENARIOS if g.id == "find-the-bottleneck")
    trace = run(guided.scenario)[0]
    assert trace[60].limiter == "process" and trace[60].throughput_tbh == 6
    assert trace[130].limiter == "index" and trace[130].throughput_tbh == 15
    end = trace[-1]
    assert end.bottleneck == "index" and end.limiter == "arrival"
    assert end.throughput_tbh == guided.scenario.workload.raw_arrival_tbh
    assert sum(end.stage_backlogs_tb.values()) == 0
    assert 0 < end.gpu_idle_due_to_data_pct < trace[60].gpu_idle_due_to_data_pct


def test_kv_offload_quadruples_sessions_for_a_token_tax():
    trace, log, _ = run(
        Scenario(
            config=PIPELINE_GPU, workload=HUNGRY_WL, duration_h=240,
            events=[SimEvent(at_h=120, action="toggle-kv")],
        )
    )
    before = trace[100]
    after = trace[200]
    assert before.sessions_capacity == 40
    assert after.sessions_capacity == 160
    assert after.sessions_active > before.sessions_active * 2
    assert before.token_latency_tax_pct == 0
    assert after.token_latency_tax_pct > 5, "the tax must be visible"
    assert any("KV-cache offload ON" in e.message for e in log)


def test_gpu_analytics_toggle():
    slow, _, _ = run(Scenario(config=PIPELINE_CPU, workload=DEFAULT_WL, duration_h=24))
    cfg = PIPELINE_CPU.model_copy(update={"gpu_analytics": True})
    fast, _, _ = run(Scenario(config=cfg, workload=DEFAULT_WL, duration_h=24))
    assert fast[-1].analytics_scan_rate_tbh > slow[-1].analytics_scan_rate_tbh * 4


def test_detector_is_scored_and_k_trades_the_scores():
    _, _, balanced = run(Scenario(config=CONSOLE, duration_h=480, events=ISSUES))
    _, _, touchy = run(Scenario(config=CONSOLE_TOUCHY, duration_h=480, events=ISSUES))
    _, _, deaf = run(Scenario(config=CONSOLE_DEAF, duration_h=480, events=ISSUES))
    # Touchier: found things sooner, at worse precision.
    assert touchy.mttd_h < balanced.mttd_h
    assert touchy.precision_pct < balanced.precision_pct
    # Deafer: cleaner feed, slower/less finding.
    assert deaf.precision_pct >= balanced.precision_pct
    assert deaf.mttd_h > balanced.mttd_h or deaf.recall_pct < balanced.recall_pct


def test_recall_reaches_all_planted_issues_at_reasonable_k():
    _, _, summary = run(Scenario(config=CONSOLE, duration_h=720, events=ISSUES))
    assert summary.recall_pct == 100.0, "k=3 must eventually find all three plants"
    assert summary.precision_pct < 100.0, "and pay something in false alarms"


def test_green_but_sick():
    """The gray failure's payoff: status stays green for the whole run
    while the anomaly feed flags the trend — both halves asserted."""
    trace, log, _ = run(
        Scenario(config=CONSOLE, duration_h=360,
                 events=[SimEvent(at_h=72, action="inject-gray")])
    )
    assert all(s.device_status_all_green for s in trace)
    assert trace[-1].issues_detected >= 1, "the trend must catch it"
    assert any("gray" in e.message for e in log)


def test_forecast_converges_then_lags_on_demand_change():
    trace, _, _ = run(
        Scenario(
            config=CONSOLE, duration_h=720,
            events=[SimEvent(at_h=200, action="demand-change")],
        )
    )
    settled = next(s for s in trace if s.t_h == 190)
    assert settled.forecast_error_days < 10, "a steady slope converges"
    just_after = next(s for s in trace if s.t_h == 240)
    assert just_after.forecast_error_days > settled.forecast_error_days + 10, (
        "a slope change makes the windowed fit confidently wrong"
    )
    later = trace[-1]
    assert later.forecast_error_days < just_after.forecast_error_days / 2, (
        "and the window relearns"
    )


def test_acting_on_the_forecast_averts_the_outage():
    acted = Scenario(
        config=CONSOLE, duration_h=720,
        events=[
            SimEvent(at_h=48, action="inject-capacity"),
            SimEvent(at_h=240, action="expand-capacity"),
        ],
    )
    ignored = Scenario(
        config=CONSOLE, duration_h=720,
        events=[SimEvent(at_h=48, action="inject-capacity")],
    )
    _, _, a = run(acted)
    _, _, i = run(ignored)
    assert not a.capacity_outage
    assert i.capacity_outage, "inaction fills the array"


def test_health_score_weights_are_opinions():
    ev = [SimEvent(at_h=48, action="inject-capacity")]
    cap_weighted = CONSOLE.model_copy(update={
        "weight_capacity": 90, "weight_performance": 5, "weight_config": 5,
    })
    perf_weighted = CONSOLE.model_copy(update={
        "weight_capacity": 5, "weight_performance": 90, "weight_config": 5,
    })
    a, _, _ = run(Scenario(config=cap_weighted, duration_h=480, events=ev))
    b, _, _ = run(Scenario(config=perf_weighted, duration_h=480, events=ev))
    assert a[-1].health_score_mean < b[-1].health_score_mean, (
        "re-weighting the same facts changes the mean — it is an opinion"
    )
    assert [s.health_score_worst for s in a] == [s.health_score_worst for s in b], (
        "no weight enters the worst component"
    )


def test_health_worst_is_the_minimum_component_on_every_tick():
    for g in GUIDED_SCENARIOS:
        trace, _, _ = run(g.scenario)
        for s in trace:
            assert set(s.health_components) == {"capacity", "performance", "config"}
            assert s.health_score_worst == min(s.health_components.values())
            assert s.health_score_worst <= s.health_score_mean


def test_no_weight_setting_moves_the_worst_score():
    base, _, _ = run(Scenario(config=CONSOLE, duration_h=480, events=ISSUES))
    for weights in ((0, 0, 0), (100, 0, 0), (0, 100, 0), (0, 0, 100), (7, 13, 91)):
        cfg = CONSOLE.model_copy(update=dict(zip(
            ("weight_capacity", "weight_performance", "weight_config"), weights)))
        other, _, _ = run(Scenario(config=cfg, duration_h=480, events=ISSUES))
        assert [s.health_score_worst for s in other] == [s.health_score_worst for s in base]


def test_an_undetected_gray_link_reads_worst_60_mean_84_and_stays_green():
    trace, _, _ = run(Scenario(
        config=CONSOLE, duration_h=360,
        events=[SimEvent(at_h=72, action="inject-gray")],
    ))
    hidden = [s for s in trace if s.issues_active > s.issues_detected]
    assert hidden
    for s in hidden:
        assert s.health_components == {
            "capacity": 100.0, "performance": 60.0, "config": 100.0}
        assert (s.health_score_worst, s.health_score_mean) == (60.0, 84.0)
    assert all(s.device_status_all_green for s in trace)


def test_a_full_array_turns_the_status_light_red():
    trace, _, summary = run(Scenario(
        config=CONSOLE, duration_h=720,
        events=[SimEvent(at_h=48, action="inject-capacity")],
    ))
    assert summary.capacity_outage
    full = next(s.t_h for s in trace if s.array_fill_pct >= 100.0)
    assert all(s.device_status_all_green == (s.t_h < full) for s in trace)


def test_region_load_matches_map():
    region_ids = {r.id for r in MAPS["aidataplatform"].regions}
    trace, _, _ = run(Scenario(config=PIPELINE_CPU, workload=DEFAULT_WL, duration_h=48))
    for s in trace:
        assert set(s.region_load.keys()) == region_ids


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


# --- DCI-085: a forecast that knows when it is wrong -------------------------

DAYS_TO_FULL = Scenario(
    config=CONSOLE, duration_h=720,
    events=[
        SimEvent(at_h=48, action="inject-capacity"),
        SimEvent(at_h=240, action="expand-capacity"),
    ],
)
DOUBLING = Scenario(
    config=CONSOLE, duration_h=600,
    events=[
        SimEvent(at_h=48, action="inject-capacity"),
        SimEvent(at_h=240, action="demand-change"),
    ],
)


def _old_forecast(scenario: Scenario) -> list[float]:
    """The days-to-full column as the engine computed it before DCI-085,
    rebuilt here from the fill arithmetic alone: a first-and-last slope over
    the last 168 h, 999 when there is no rise. Valid for scenarios whose only
    fill events are rate changes."""
    rate = {e.at_h: e.action for e in scenario.events}
    fill, per_day, hist, out = 55.0, 0.3, [], []
    for t in range(scenario.duration_h + 1):
        if rate.get(t) == "inject-capacity":
            per_day = 2.5
        elif rate.get(t) == "demand-change":
            per_day *= 2.0
        fill = min(100.0, fill + per_day / 24.0)
        hist.append((t, fill))
        win = [p for p in hist if p[0] > t - 168]
        days = 999.0
        if len(win) >= 2:
            slope = (win[-1][1] - win[0][1]) / max(win[-1][0] - win[0][0], 1) * 24.0
            if slope > 0.01:
                days = (100.0 - fill) / slope
        out.append(round(min(days, 999.0), 1))
    return out


def test_the_long_forecast_is_unchanged_where_capacity_never_changes():
    """Acceptance: every scenario without a capacity event reports the same
    daysToFullForecast as before, at every tick."""
    from app.presets import GUIDED_SCENARIOS

    plain = [
        Scenario(config=CONSOLE, duration_h=720),
        Scenario(config=CONSOLE, duration_h=720,
                 events=[SimEvent(at_h=200, action="demand-change")]),
        Scenario(config=CONSOLE, duration_h=720,
                 events=[SimEvent(at_h=48, action="inject-capacity")]),
        DOUBLING,
    ] + [
        g.scenario for g in GUIDED_SCENARIOS
        if not any(e.action == "expand-capacity" for e in g.scenario.events)
    ]
    assert len(plain) >= 9
    for scenario in plain:
        trace, _, _ = run(scenario)
        assert [s.days_to_full_forecast for s in trace] == _old_forecast(scenario)


def test_the_spec_tables_long_column_is_unchanged_before_the_expansion():
    trace, _, _ = run(DAYS_TO_FULL)
    assert {t: trace[t].days_to_full_forecast for t in (36, 72, 120, 168, 216)} == {
        36: 148.5, 72: 39.3, 120: 22.5, 168: 16.8, 216: 10.7,
    }


def test_the_two_fits_disagree_a_day_after_the_rate_change():
    """Acceptance: at t = 72 h the console reports rate-changed, a range and
    the unchanged 39.3 headline. The low end is 16.7, not the spec's 16.8:
    the spec fitted its 24 h column from the rounded trace."""
    trace, log, _ = run(DAYS_TO_FULL)
    s = trace[72]
    assert s.forecast_status == "rate-changed"
    assert s.days_to_full_forecast == 39.3
    assert (s.days_to_full_low, s.days_to_full_high) == (16.7, 39.3)
    assert s.days_to_full_check == 16.7
    true_days = (100.0 - s.array_fill_pct) / 2.5
    assert abs(s.days_to_full_check - true_days) < 0.1, "the short fit is the right one"
    assert sum("the fill rate changed" in e.message for e in log) == 1, (
        "one log line per episode, not one per tick"
    )


def test_an_expansion_never_reads_as_never_full():
    """Acceptance: no tick after the expansion reports 999 days and the
    forecast error stays under 2 days. Before DCI-085 the 168 h fit straddled
    the drop and read 999 for 156 hours."""
    trace, _, _ = run(DAYS_TO_FULL)
    for s in trace[240:]:
        assert s.days_to_full_forecast < 999.0, s.t_h
        true_days = (100.0 - s.array_fill_pct) / 2.5
        assert abs(s.days_to_full_forecast - true_days) < 2.0, s.t_h
        assert s.forecast_error_days < 2.0, s.t_h
    # The hour of the event has one point after the drop: the slope before it
    # (2.5 %/day) applied to the new headroom.
    at = trace[240]
    assert at.array_fill_pct == 40.7
    assert at.days_to_full_forecast == round((100.0 - 40.7) / 2.5, 1) == 23.7
    assert trace[252].days_to_full_forecast == 23.2


def test_rebaselined_lasts_one_check_window_and_reports_no_range():
    trace, log, _ = run(DAYS_TO_FULL)
    rebased = [s.t_h for s in trace if s.forecast_status == "rebaselined"]
    assert rebased == list(range(240, 264)), "24 h: until the check fit has its own day"
    assert all(trace[t].days_to_full_low == trace[t].days_to_full_high for t in rebased)
    assert any("fit restarted" in e.message and e.t_h == 240 for e in log)


def test_the_rate_change_is_noticed_within_a_day_and_scored():
    """rateChangeDetectH is graded against the planted change, like MTTD."""
    trace, _, summary = run(DAYS_TO_FULL)
    first = next(s.t_h for s in trace if s.forecast_status == "rate-changed")
    assert first == 52 and summary.rate_change_detect_h == 4.0
    assert all(s.rate_change_detect_h == 0.0 for s in trace[:52]), "no score before the flag"
    assert trace[109].t_h == 109 and trace[108].issues_detected == 0, (
        "the forecast's own check speaks 57 h before the anomaly detector does"
    )
    # A doubling is a smaller step and takes longer: 4 h and 14 h, mean 9.
    trace2, _, summary2 = run(DOUBLING)
    flags = [s.t_h for s in trace2 if s.forecast_status == "rate-changed"]
    assert next(t for t in flags if t >= 240) == 254
    assert summary2.rate_change_detect_h <= 24
    assert summary2.rate_change_detect_h == 9.0


def test_the_console_never_reports_a_rate_change_that_was_not_planted():
    """Ground truth cuts both ways: with no rate change, and with a capacity
    event alone, the status is never rate-changed and the score stays 0."""
    for events in (
        [],
        [SimEvent(at_h=100, action="expand-capacity")],
        [SimEvent(at_h=100, action="expand-capacity"),
         SimEvent(at_h=101, action="expand-capacity")],
        [SimEvent(at_h=72, action="inject-gray"),
         SimEvent(at_h=90, action="inject-fan-drift")],
    ):
        trace, _, summary = run(Scenario(config=CONSOLE, duration_h=480, events=events))
        assert {s.forecast_status for s in trace} <= {"steady", "rebaselined"}
        assert summary.rate_change_detect_h == 0.0


def test_the_demand_bend_survives():
    """The lag after a demand change is the lesson and is kept: the headline
    is still confidently wrong, and now says so with a range."""
    trace, _, _ = run(DOUBLING)
    s = trace[264]
    assert s.forecast_status == "rate-changed"
    assert s.forecast_error_days > 1.0
    assert s.days_to_full_high == s.days_to_full_forecast > s.days_to_full_low


def test_the_range_is_consistent_on_every_shipped_scenario():
    from app.constants import value as C
    from app.labs import GAMING_ATTEMPTS, REFERENCE_SOLUTIONS
    from app.presets import GUIDED_SCENARIOS

    scenarios = [g.scenario for g in GUIDED_SCENARIOS] + list(REFERENCE_SOLUTIONS.values())
    for attempts in GAMING_ATTEMPTS.values():
        scenarios += list(attempts.values())
    seen = set()
    for scenario in scenarios:
        trace, _, summary = run(scenario)
        assert summary.rate_change_detect_h == trace[-1].rate_change_detect_h
        for s in trace:
            seen.add(s.forecast_status)
            assert s.days_to_full_low <= s.days_to_full_forecast <= s.days_to_full_high
            if s.forecast_status == "rate-changed":
                assert {s.days_to_full_low, s.days_to_full_high} == {
                    s.days_to_full_forecast, s.days_to_full_check}
                # Rounded to 0.1 day, so allow the rounding either side.
                assert (s.days_to_full_high + 0.05) / max(s.days_to_full_low - 0.05, 1e-9) \
                    > C("forecast_disagree_ratio")
            else:
                assert s.days_to_full_low == s.days_to_full_high == s.days_to_full_forecast
    assert seen == {"steady", "rate-changed", "rebaselined"}


def test_the_new_forecast_constants_are_labelled_estimates():
    from app.constants import CONSTANTS

    for name, value, unit in (
        ("forecast_check_window_h", 24, "h"),
        ("forecast_disagree_ratio", 1.5, "×"),
    ):
        c = CONSTANTS[name]
        assert (c.value, c.unit, c.estimated) == (value, unit, True)
        assert c.source.startswith("estimate")
