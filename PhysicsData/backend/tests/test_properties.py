"""Property-based tests (future_enhancements/38): the identities in
``test_engine.py`` hold on a few authored scenarios; here Hypothesis writes
the scenarios and the same identities are asserted on every tick of each.

The strategies come from the ``Scenario`` model's own bounds
(``twinkit.proptest``). Every configuration and workload field is bounded in
the model, so nothing needs a stated domain; an event's ``value`` has no
bounds, so ``ACTIONS`` gives the one action that reads it (``fix-stage``) the
four stage indexes. ``test_anything_the_model_accepts_runs`` drops that and
draws whatever the model lets through.

Reproducible by construction: the profile is derandomised and keeps no
example database. A failure worth keeping goes in ``tests/regressions/``.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from hypothesis import given
from hypothesis import strategies as st

from app import detect
from app.constants import value as C
from app.engine import simulate
from app.main import app
from app.models import STAGES, Scenario, SimEvent, Workload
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

# Hours. Long enough for backlogs to build and drain, for a planted issue to
# be detected (k / 1.2 days) and for several false-positive cadences (48k h).
MAX_TICKS = 300

# Every configuration field is bounded in the model.
DOMAIN: dict = {}

# What each event sets. fix-stage reads a stage index; set-workload a workload.
ACTIONS = {
    "set-workload": {"workload": model_strategy(Workload)},
    "fix-stage": {"value": st.sampled_from([float(i) for i in range(len(STAGES))])},
    "toggle-kv": {},
    "toggle-gpu-process": {},
    "inject-capacity": {},
    "inject-gray": {},
    "inject-fan-drift": {},
    "demand-change": {},
    "expand-capacity": {},
}

SCENARIOS = scenarios(
    Scenario, duration="duration_h", max_ticks=MAX_TICKS,
    event_model=SimEvent, at="at_h", actions=ACTIONS, overrides=DOMAIN,
)
ANYTHING = scenarios(
    Scenario, duration="duration_h", max_ticks=MAX_TICKS,
    event_model=SimEvent, at="at_h", wild=True,
)
INVALID = invalid_payloads(Scenario, SCENARIOS)

# Rounding of the reported figures: stage rates and backlogs to 0.1 TB,
# throughput to 0.01 TB/h, percentages and hours to 0.1.
RATE = 0.05
THRU = 0.005
PCT = 0.05


def workload_by_tick(scenario: Scenario) -> list[Workload]:
    """The workload in force on each tick, read off the scenario's own
    schedule: the dials at the start, then each set-workload when due."""
    events = sorted(scenario.events, key=lambda e: e.at_h)
    out, wl, i = [], scenario.workload, 0
    for t in range(scenario.duration_h + 1):
        while i < len(events) and events[i].at_h <= t:
            if events[i].action == "set-workload" and events[i].workload is not None:
                wl = events[i].workload
            i += 1
        out.append(wl)
    return out


def check_every_tick(scenario: Scenario) -> None:
    """Everything this engine promises, on every tick of one scenario."""
    trace, log, summary = assert_replays_identically(simulate, scenario)
    cfg = scenario.config
    workloads = workload_by_tick(scenario)
    base_sessions = int(C("base_sessions"))
    fp_every = int(48 * cfg.anomaly_k)

    assert_tick_clock(trace, clock="t_h", duration=scenario.duration_h)
    # Rates, backlogs, shares, scores and counts: nothing here is signed,
    # except a gaussian-mode metric, which is noise around zero (DCI-099).
    assert_no_negatives(trace, clock="t_h",
                        signed=["metric_value"] if cfg.noise_mode == "gaussian" else [])
    # The detector's ledger only grows, and a planted issue stays planted.
    assert_monotone(
        trace,
        ["anomalies_flagged_cum", "true_positives_cum", "false_positives_cum", "issues_active"],
        clock="t_h",
    )

    prev_flags = 0
    arrived = 0.0
    passed = 0.0
    backlog_before = 0.0
    for n, (s, wl) in enumerate(zip(trace, workloads), start=1):
        t = s.t_h
        rates = s.stage_rates_tbh
        assert list(rates) == STAGES and list(s.stage_backlogs_tb) == STAGES, f"t={t}"
        backlog = sum(s.stage_backlogs_tb.values())

        # THE identity, mass balance on the pipeline: what arrived this hour
        # plus what was queued either came out the far end or is still queued.
        assert_close(
            wl.raw_arrival_tbh + backlog_before, s.throughput_tbh + backlog,
            2 * len(STAGES) * RATE + THRU + 1e-9,
            "arrival + backlog before vs throughput + backlog after", at=f"t={t}",
        )
        # The same ledger from hour zero, which does not forgive a small leak.
        arrived += wl.raw_arrival_tbh
        passed += s.throughput_tbh
        assert_close(
            arrived, passed + backlog, len(STAGES) * RATE + n * THRU + 1e-9,
            "cumulative arrivals vs cumulative throughput + backlog", at=f"t={t}",
        )
        backlog_before = backlog

        # Theory of constraints. Nothing leaves faster than the last stage can
        # pass it (a queue draining behind a repaired stage can briefly beat
        # the slowest stage's rate, so that is not the bound), and the limiter
        # names what set the pace.
        assert s.throughput_tbh <= rates["serve"] + RATE + THRU, (
            f"t={t}: throughput {s.throughput_tbh} above the serve stage's rate"
        )
        assert rates[s.bottleneck] <= min(rates.values()) + 2 * RATE, (
            f"t={t}: {s.bottleneck} is not the slowest stage"
        )
        if s.limiter == "arrival":
            # No stage ran flat out, so everything offered (this hour's
            # arrival and any queue still draining) went straight through.
            assert backlog == 0, f"t={t}: a backlog with no stage limiting"
        else:
            assert_close(s.throughput_tbh, rates[s.limiter], RATE + THRU + 1e-9,
                         "throughput vs the limiting stage's rate", at=f"t={t}")
        after = STAGES[STAGES.index(s.limiter) + 1:] if s.limiter in STAGES else STAGES
        assert all(s.stage_backlogs_tb[x] == 0 for x in after), (
            f"t={t}: a backlog downstream of the limiter"
        )
        if s.throughput_tbh > 0.5:
            lag = backlog / s.throughput_tbh
            assert_close(
                s.freshness_lag_h, lag,
                PCT + (len(STAGES) * RATE + lag * THRU) / (s.throughput_tbh - THRU) + 1e-9,
                "freshness lag vs backlog / throughput", at=f"t={t}",
            )

        # The GPU-idle gauge is the serving shortfall.
        assert 0 <= s.gpu_idle_due_to_data_pct <= 100, f"t={t}"
        demand = wl.gpu_read_demand_tbh
        if demand > 0:
            served = min(demand, rates["serve"], s.throughput_tbh + C("serve_store_headroom_tbh"))
            assert_close(
                s.gpu_idle_due_to_data_pct, 100.0 * (1.0 - served / demand),
                PCT + 100.0 * RATE / demand + 1e-9,
                "GPU idle vs 1 - served / demanded", at=f"t={t}",
            )
        else:
            assert s.gpu_idle_due_to_data_pct == 0, f"t={t}: idle with nothing demanded"

        # Sessions: KV offload multiplies the ceiling and charges a token tax
        # only once it is carrying more than fits in GPU memory.
        assert s.sessions_capacity in (
            base_sessions, int(base_sessions * C("kv_offload_multiplier"))
        ), f"t={t}: session capacity {s.sessions_capacity}"
        long_context = int(wl.inference_sessions_demand * wl.long_context_pct / 100.0)
        assert s.sessions_active == min(long_context, s.sessions_capacity), f"t={t}"
        assert s.token_latency_tax_pct in (0.0, C("kv_latency_tax_pct")), f"t={t}"
        if s.token_latency_tax_pct > 0:
            assert s.sessions_active > base_sessions, f"t={t}: a tax with nothing offloaded"
        scan = wl.analytics_scan_tbh / (1.0 if cfg.gpu_analytics else C("gpu_analytics_speedup"))
        assert_close(s.analytics_scan_rate_tbh, scan, PCT + 1e-9, "analytics scan rate", at=f"t={t}")

        # The detector's ledger closes: every flag is a true or a false positive.
        assert s.anomalies_flagged_cum == s.true_positives_cum + s.false_positives_cum, f"t={t}"
        if cfg.noise_mode == "timetable":
            # False positives are a fixed cadence of the k knob, nothing else.
            assert s.false_positives_cum == t // fp_every, f"t={t}: {s.false_positives_cum} false positives"
            assert s.metric_value is None and s.detector_stat is None and s.detector_limit is None
        else:
            # DCI-099: one metric and one statistic per watched channel, the
            # limit the knob calibrates, and no flag without the statistic past it.
            assert set(s.metric_value) == set(s.detector_stat) == {"capacity", "gray", "fan"}
            assert_close(s.detector_limit, detect.limit_for(cfg.detector, cfg.anomaly_k),
                         1e-4, "detector limit vs calibration", at=f"t={t}")
            assert all(v >= 0 for v in s.detector_stat.values()), f"t={t}"
            if cfg.detector == "threshold":
                for ch in s.metric_value:
                    assert abs(abs(s.metric_value[ch]) - s.detector_stat[ch]) <= 1e-3, f"t={t}"
            if s.anomalies_flagged_cum > prev_flags:
                assert any(v > s.detector_limit - 1e-3 for v in s.detector_stat.values()), (
                    f"t={t}: a flag with every statistic inside the limit"
                )
        prev_flags = s.anomalies_flagged_cum
        assert s.issues_detected <= s.issues_active <= 3, f"t={t}"
        assert_close(
            s.precision_pct,
            100.0 * s.true_positives_cum / s.anomalies_flagged_cum if s.anomalies_flagged_cum else 100.0,
            PCT + 1e-9, "precision vs true positives / flags", at=f"t={t}",
        )
        assert_close(
            s.recall_pct,
            100.0 * s.issues_detected / s.issues_active if s.issues_active else 100.0,
            PCT + 1e-9, "recall vs detected / planted", at=f"t={t}",
        )
        if s.issues_detected == 0:
            assert s.mttd_h == 0, f"t={t}: a time-to-detect with nothing detected"
        assert s.mttd_h <= t, f"t={t}: time-to-detect {s.mttd_h} h"

        # Capacity, forecast and health stay in their ranges.
        assert 0 < s.array_fill_pct <= 100, f"t={t}: array fill {s.array_fill_pct}%"
        assert s.days_to_full_forecast <= 999 and s.forecast_error_days <= 999, f"t={t}"
        assert 0 <= s.health_score_worst <= 100, f"t={t}: health {s.health_score_worst}"
        assert s.health_score_worst == min(s.health_components.values()), f"t={t}"
        assert s.health_score_worst <= s.health_score_mean <= 100, f"t={t}"
        # The only fault the device lights admit is a full array: the fill is
        # reported to 0.01, so a red light means it reads 100.
        if s.array_fill_pct < 99.99:
            assert s.device_status_all_green, f"t={t}"
        if not s.device_status_all_green:
            assert s.array_fill_pct == 100, f"t={t}"
        assert all(0 <= v <= 200 for v in s.region_load.values()), f"t={t}"

    # The summary is the trace, summarised.
    last = trace[-1]
    assert_close(summary.mean_throughput_tbh, passed / len(trace), 2 * THRU + 1e-9, "mean throughput")
    assert summary.final_bottleneck == last.bottleneck
    assert summary.peak_freshness_lag_h == max(s.freshness_lag_h for s in trace)
    assert_close(
        summary.mean_gpu_idle_pct,
        sum(s.gpu_idle_due_to_data_pct for s in trace) / len(trace), 2 * PCT + 1e-9,
        "mean GPU idle",
    )
    assert summary.precision_pct == last.precision_pct
    assert summary.recall_pct == last.recall_pct
    assert summary.mttd_h == last.mttd_h
    if summary.capacity_outage:
        assert any(s.array_fill_pct == 100 for s in trace), "an outage with the array never full"
    if all(s.array_fill_pct < 100 for s in trace):
        assert not summary.capacity_outage
    assert all(0 <= e.t_h <= scenario.duration_h for e in log)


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
