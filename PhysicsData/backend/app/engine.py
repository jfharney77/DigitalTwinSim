"""Pure engine for the data & observability simulator (physics_specs/06).
Tick = one sim-hour, deterministic throughout.

The pipeline half is theory-of-constraints made visible: throughput =
min(stage rates), the backlog piles up in front of the bottleneck, and
fixing a stage moves the bottleneck instead of removing it. The
GPU-idle gauge closes the loop with PhysicsCompute's data-feed slider.

The CloudIQ half is the meta-instrument: the simulator *knows* the
ground truth of its injected issues, so the anomaly detector's k-knob
is scored — precision, recall, time-to-detect — and the capacity
forecast can be measurably wrong while it relearns a changed slope.
Metric noise is a fixed sinusoid mix; nothing here is random.

Under ``noise_mode = "gaussian"`` (DCI-099) the detector stops working
from a timetable. Each planted-issue channel is one hourly metric of
seeded unit Gaussian noise (``detect.gauss``, a counter-based hash, so the
trace is still a pure function of the scenario) plus the issue's drift
once it starts, and the chosen detector (threshold, CUSUM or EWMA, the
latter two held to the threshold's false-alarm rate) runs on it.

The forecast also checks itself (DCI-085). A second fit over a short
window runs beside the week-long one; when the two disagree by more than
a ratio the console reports a range and the status "rate-changed", and
the hours it took to say so are scored against the planted change. A
capacity event is a level shift, not a slope: it restarts both fit
windows, so an expansion never reads as negative growth.
"""

from __future__ import annotations

import math

from . import detect
from .constants import value as C
from .models import (
    DataConfig,
    LogEntry,
    Scenario,
    SimState,
    STAGES,
    Summary,
    Workload,
)

DT_H = 1.0

# Events that change the array's size, not its consumption. Each restarts
# the forecast's fit windows. A future "delete data" event belongs here.
LEVEL_SHIFT_ACTIONS = ("expand-capacity",)
# Events that change the fill rate: the ground truth rateChangeDetectH is
# scored against.
RATE_CHANGE_ACTIONS = ("inject-capacity", "demand-change")
# The metrics the gaussian-mode detector watches: one per planted issue.
CHANNELS = ("capacity", "gray", "fan")



def stage_rates(cfg: DataConfig) -> dict[str, float]:
    rates = {
        "ingest": cfg.ingest_tbh,
        "process": cfg.process_tbh * (
            C("gpu_process_speedup") if cfg.gpu_processing else 1.0
        ),
        "index": cfg.index_tbh,
        "serve": cfg.serve_tbh,
    }
    return rates


def noise(t: int, channel: int) -> float:
    """Deterministic 'noise': a fixed mix of sinusoids per channel."""
    return (
        math.sin(t / 7.3 + channel) * 0.6
        + math.sin(t / 23.1 + channel * 2.7) * 0.4
    ) * C("noise_sigma")


def simulate(scenario: Scenario) -> tuple[list[SimState], list[LogEntry], Summary]:
    cfg = scenario.config.model_copy()
    wl: Workload = scenario.workload.model_copy()
    events = sorted(scenario.events, key=lambda e: e.at_h)

    backlogs = {s: 0.0 for s in STAGES}
    # CloudIQ state.
    array_fill = 55.0
    fill_rate_day = C("baseline_fill_pct_day")
    issues: dict[str, dict] = {}      # name -> {start, detected_at}
    anomalies = 0
    true_pos = 0
    false_pos = 0
    fill_history: list[tuple[int, float]] = []
    # Forecast self-check (DCI-085).
    rebase_i = 0                      # fill_history index the fits start from
    rebase_t = None                   # hour of the last capacity event
    last_slope_day = None             # the long fit's slope on the last tick
    carried_slope_day = None          # that slope, carried across a capacity event
    rate_changes: list[dict] = []     # ground truth: {start, detected}
    was_rate_changed = False
    expanded = False
    capacity_outage = False

    gaussian = cfg.noise_mode == "gaussian"
    det_limit = detect.limit_for(cfg.detector, cfg.anomaly_k) if gaussian else 0.0
    det_state = {ch: detect.initial_state(cfg.detector) for ch in CHANNELS}

    trace: list[SimState] = []
    log: list[LogEntry] = []
    ei = 0
    throughput_acc = 0.0
    idle_acc = 0.0
    peak_lag = 0.0

    steps = int(scenario.duration_h / DT_H)
    for step in range(steps + 1):
        t = int(step * DT_H)

        while ei < len(events) and events[ei].at_h <= t:
            ev = events[ei]
            ei += 1
            if ev.action == "set-workload" and ev.workload is not None:
                wl = ev.workload.model_copy()
                log.append(LogEntry(t_h=t, severity="info", message="Workload changed"))
            elif ev.action == "fix-stage" and ev.value is not None:
                stage = STAGES[int(ev.value) % len(STAGES)]
                field = f"{stage}_tbh"
                setattr(cfg, field, getattr(cfg, field) * 2.0)
                log.append(LogEntry(
                    t_h=t, severity="info",
                    message=f"Stage '{stage}' doubled — watch where the bottleneck goes",
                ))
            elif ev.action == "toggle-kv":
                cfg.kv_offload = not cfg.kv_offload
                log.append(LogEntry(
                    t_h=t, severity="info",
                    message=f"KV-cache offload {'ON' if cfg.kv_offload else 'OFF'}",
                ))
            elif ev.action == "toggle-gpu-process":
                cfg.gpu_processing = not cfg.gpu_processing
                log.append(LogEntry(
                    t_h=t, severity="info",
                    message=f"GPU processing {'ON' if cfg.gpu_processing else 'OFF'}",
                ))
            elif ev.action == "inject-capacity":
                fill_rate_day = C("issue_fill_pct_day")
                issues["capacity"] = {"start": t, "detected": -1}
                rate_changes.append({"start": t, "detected": -1})
                log.append(LogEntry(
                    t_h=t, severity="info",
                    message="(ground truth: an array began filling fast)",
                ))
            elif ev.action == "inject-gray":
                issues["gray"] = {"start": t, "detected": -1}
                log.append(LogEntry(
                    t_h=t, severity="info",
                    message="(ground truth: a switch link began losing 0.1% — status stays green)",
                ))
            elif ev.action == "inject-fan-drift":
                issues["fan"] = {"start": t, "detected": -1}
                log.append(LogEntry(
                    t_h=t, severity="info",
                    message="(ground truth: a fan began a slow drift — green but sick)",
                ))
            elif ev.action == "demand-change":
                fill_rate_day *= 2.0
                rate_changes.append({"start": t, "detected": -1})
                log.append(LogEntry(
                    t_h=t, severity="info",
                    message="Demand doubled — watch the forecast take time to catch up",
                ))
            elif ev.action == "expand-capacity":
                array_fill = max(20.0, array_fill - 35.0)
                expanded = True
                log.append(LogEntry(
                    t_h=t, severity="info",
                    message="Capacity expanded — the forecast bought the time to do this",
                ))
            if ev.action in LEVEL_SHIFT_ACTIONS:
                # A level shift is not a slope: both fits restart here and
                # the last slope is carried until two new points exist.
                rebase_i = len(fill_history)
                rebase_t = t
                carried_slope_day = last_slope_day
                log.append(LogEntry(
                    t_h=t, severity="info",
                    message="Forecast: capacity changed, fit restarted",
                ))

        # --- Pipeline half --------------------------------------------------
        rates = stage_rates(cfg)
        flow = wl.raw_arrival_tbh
        # The limiter is what actually sets this tick's throughput: the
        # last stage running flat out, or the sources when no stage is.
        limiter = "arrival"
        for s in STAGES:
            capacity = rates[s]
            # A backlog is a volume (TB); over one tick it asks for a rate.
            demand_in = flow + backlogs[s] / DT_H
            passed = min(demand_in, capacity)
            if demand_in >= capacity:
                limiter = s
            backlogs[s] = max(0.0, demand_in - capacity) * DT_H
            flow = passed
        throughput = flow
        bottleneck = min(STAGES, key=lambda s: rates[s])
        total_backlog = sum(backlogs.values())
        freshness = total_backlog / throughput if throughput > 0 else 0.0
        # The serve stage hands the GPUs fresh throughput plus a fixed
        # allowance of re-reads from data it already holds, capped by
        # its own rate. validation.servable_tbh() is the same expression.
        served = min(
            wl.gpu_read_demand_tbh,
            rates["serve"],
            throughput + C("serve_store_headroom_tbh"),
        )
        gpu_idle = (
            100.0 * (1.0 - served / wl.gpu_read_demand_tbh)
            if wl.gpu_read_demand_tbh > 0 else 0.0
        )
        base_sessions = int(C("base_sessions"))
        capacity_sessions = int(
            base_sessions * (C("kv_offload_multiplier") if cfg.kv_offload else 1.0)
        )
        long_context = int(wl.inference_sessions_demand * wl.long_context_pct / 100.0)
        active = min(long_context, capacity_sessions)
        tax = C("kv_latency_tax_pct") if (cfg.kv_offload and active > base_sessions) else 0.0
        scan_rate = min(
            wl.analytics_scan_tbh,
            wl.analytics_scan_tbh if cfg.gpu_analytics else wl.analytics_scan_tbh / C("gpu_analytics_speedup"),
        )

        # --- CloudIQ half ---------------------------------------------------
        array_fill = min(100.0, array_fill + fill_rate_day / 24.0 * DT_H)
        if array_fill >= 100.0 and not expanded:
            capacity_outage = True
        fill_history.append((t, array_fill))
        headroom = 100.0 - array_fill
        history = fill_history[rebase_i:]
        window = [p for p in history if p[0] > t - C("forecast_window_h")]
        # Both fits keep the first-and-last slope rule; 999 days means no rise.
        if len(window) >= 2:
            (t0, f0), (t1, f1) = window[0], window[-1]
            slope_day = (f1 - f0) / max(t1 - t0, 1) * 24.0
            days_to_full = headroom / slope_day if slope_day > 0.01 else 999.0
        elif rebase_t is not None and carried_slope_day is not None:
            # One point since the capacity event: the last slope before it,
            # applied to the new headroom.
            slope_day = carried_slope_day
            days_to_full = headroom / slope_day if slope_day > 0.01 else 999.0
        else:
            slope_day = None
            days_to_full = 999.0
        long_rises = slope_day is not None and slope_day > 0.01
        check_window = [p for p in history if p[0] > t - C("forecast_check_window_h")]
        if len(check_window) >= 2:
            (t0, f0), (t1, f1) = check_window[0], check_window[-1]
            check_slope_day = (f1 - f0) / max(t1 - t0, 1) * 24.0
            days_check = headroom / check_slope_day if check_slope_day > 0.01 else 999.0
            check_rises = check_slope_day > 0.01
        else:
            days_check = days_to_full
            check_rises = long_rises
        last_slope_day = slope_day

        # The console's opinion of its own forecast. While less than one
        # check window has passed since a capacity event the two fits read
        # the same points and cannot disagree: that is "rebaselined".
        d_long = min(days_to_full, 999.0)
        d_short = min(days_check, 999.0)
        days_low = days_high = d_long
        if rebase_t is not None and rebase_t > t - C("forecast_check_window_h"):
            forecast_status = "rebaselined"
        elif (
            long_rises and check_rises and headroom > 0.0
            and max(d_long, d_short) / min(d_long, d_short)
            > C("forecast_disagree_ratio")
        ):
            forecast_status = "rate-changed"
            days_low, days_high = min(d_long, d_short), max(d_long, d_short)
        else:
            forecast_status = "steady"
        if forecast_status == "rate-changed":
            for rec in rate_changes:
                if rec["detected"] < 0:
                    rec["detected"] = t
            if not was_rate_changed:
                log.append(LogEntry(
                    t_h=t, severity="info",
                    message=(
                        "Forecast: the fill rate changed — the 24 h fit and "
                        "the 168 h fit disagree, reporting a range"
                    ),
                ))
        was_rate_changed = forecast_status == "rate-changed"
        rate_delays = [
            r["detected"] - r["start"] for r in rate_changes if r["detected"] >= 0
        ]
        rate_change_detect = sum(rate_delays) / len(rate_delays) if rate_delays else 0.0
        true_days = (100.0 - array_fill) / fill_rate_day if fill_rate_day > 0.01 else 999.0
        forecast_error = abs(min(days_to_full, 999.0) - min(true_days, 999.0))

        metric_value: dict[str, float] | None = None
        detector_stat: dict[str, float] | None = None
        if gaussian:
            metric_value, detector_stat = {}, {}
            for ch, name in enumerate(CHANNELS):
                rec = issues.get(name)
                drift = (
                    (t - rec["start"]) / 24.0 * C("issue_signal_sigma")
                    if rec is not None else 0.0
                )
                # The hash is keyed by the tick index (an integer, = t at DT_H 1 h).
                x = detect.gauss(step, ch, cfg.noise_seed) * C("noise_sigma") + drift
                det_state[name], stat, fired = detect.step(
                    cfg.detector, det_state[name], x, det_limit,
                )
                metric_value[name] = round(x, 3)
                detector_stat[name] = round(stat, 3)
                if not fired or (rec is not None and rec["detected"] >= 0):
                    # A flagged issue is being worked; its channel's
                    # further alarms are not scored.
                    continue
                anomalies += 1
                if rec is not None:
                    rec["detected"] = t
                    true_pos += 1
                    log.append(LogEntry(
                        t_h=t, severity="warning",
                        message=(
                            f"Anomaly flagged: '{name}' — "
                            f"{t - rec['start']} h after onset ({cfg.detector} on noise)"
                        ),
                    ))
                else:
                    false_pos += 1
                    log.append(LogEntry(
                        t_h=t, severity="info",
                        message=(
                            f"Anomaly flagged: '{name}' (noise — investigated, benign)"
                        ),
                    ))
        else:
            # Anomaly detection, scored against ground truth. Each active
            # issue's metric departs from baseline at a known rate; the
            # detector fires when |signal| > k·σ. Deterministic noise crosses
            # low thresholds on a fixed schedule (the false-positive price).
            for name, rec in issues.items():
                if rec["detected"] < 0:
                    days_active = (t - rec["start"]) / 24.0
                    signal = days_active * C("issue_signal_sigma")
                    if signal > cfg.anomaly_k:
                        rec["detected"] = t
                        anomalies += 1
                        true_pos += 1
                        log.append(LogEntry(
                            t_h=t, severity="warning",
                            message=(
                                f"Anomaly flagged: '{name}' — "
                                f"{t - rec['start']} h after onset (trend, not status)"
                            ),
                        ))
            # False positives: deterministic noise excursions beat low k on a
            # fixed cadence — the lower the k, the more often.
            fp_every_h = int(48 * cfg.anomaly_k)
            if t > 0 and t % fp_every_h == 0:
                anomalies += 1
                false_pos += 1
                log.append(LogEntry(
                    t_h=t, severity="info",
                    message="Anomaly flagged: (noise excursion — investigated, benign)",
                ))

        detected_n = sum(1 for r in issues.values() if r["detected"] >= 0)
        active_issues = len(issues)
        precision = 100.0 * true_pos / anomalies if anomalies else 100.0
        recall = 100.0 * detected_n / active_issues if active_issues else 100.0
        detect_delays = [
            r["detected"] - r["start"] for r in issues.values() if r["detected"] >= 0
        ]
        mttd = sum(detect_delays) / len(detect_delays) if detect_delays else 0.0

        # Health: three component scores, then two ways to compose them.
        # "worst" is the lowest component and ignores the weights; "mean"
        # is the weighted one. The risk sizes are estimates.
        cap_risk = max(0.0, array_fill - 70.0) / 30.0 * 100.0
        perf_risk = 40.0 if ("gray" in issues and issues["gray"]["detected"] < 0) else (
            20.0 if "gray" in issues else 0.0
        )
        conf_risk = 30.0 if "fan" in issues else 0.0
        health_components = {
            "capacity": round(100.0 - cap_risk, 1),
            "performance": round(100.0 - perf_risk, 1),
            "config": round(100.0 - conf_risk, 1),
        }
        worst = min(health_components.values())
        wsum = max(cfg.weight_capacity + cfg.weight_performance + cfg.weight_config, 1)
        weighted_risk = (
            cap_risk * cfg.weight_capacity
            + perf_risk * cfg.weight_performance
            + conf_risk * cfg.weight_config
        ) / wsum
        mean_score = 100.0 - weighted_risk
        # A full array is a fault a device reports. The injected gray link
        # and fan drift are not: the lights never admit them.
        status_green = array_fill < 100.0

        region_load = {
            "sources": round(min(100.0, wl.raw_arrival_tbh / max(rates["ingest"], 0.1) * 100.0), 1),
            "ingest": round(min(200.0, (wl.raw_arrival_tbh + backlogs["ingest"] / DT_H) / max(rates["ingest"], 0.1) * 100.0), 1),
            "process": round(min(200.0, (wl.raw_arrival_tbh + backlogs["process"] / DT_H) / max(rates["process"], 0.1) * 100.0), 1),
            "index": round(min(200.0, (wl.raw_arrival_tbh + backlogs["index"] / DT_H) / max(rates["index"], 0.1) * 100.0), 1),
            "serve": round(min(200.0, wl.gpu_read_demand_tbh / max(rates["serve"], 0.1) * 100.0), 1),
            "gpus": round(gpu_idle, 1),
            "kvcache": round(100.0 * active / max(capacity_sessions, 1), 1),
            "analytics": round(min(100.0, scan_rate / max(wl.analytics_scan_tbh, 0.1) * 100.0), 1),
            "fleet": round(weighted_risk, 1),
            "detector": round(min(100.0, recall), 1),
            "forecast": round(min(100.0, forecast_error * 10.0), 1),
            "console": round(weighted_risk / 2.0, 1),
        }

        trace.append(SimState(
            t_h=t,
            stage_rates_tbh={k: round(v, 1) for k, v in rates.items()},
            stage_backlogs_tb={k: round(v, 1) for k, v in backlogs.items()},
            bottleneck=bottleneck,
            limiter=limiter,
            throughput_tbh=round(throughput, 2),
            freshness_lag_h=round(freshness, 1),
            gpu_idle_due_to_data_pct=round(gpu_idle, 1),
            sessions_capacity=capacity_sessions,
            sessions_active=active,
            token_latency_tax_pct=round(tax, 1),
            analytics_scan_rate_tbh=round(scan_rate, 1),
            health_score_worst=round(worst, 1),
            health_score_mean=round(mean_score, 1),
            health_components=health_components,
            anomalies_flagged_cum=anomalies,
            true_positives_cum=true_pos,
            false_positives_cum=false_pos,
            precision_pct=round(precision, 1),
            recall_pct=round(recall, 1),
            issues_active=active_issues,
            issues_detected=detected_n,
            mttd_h=round(mttd, 1),
            array_fill_pct=round(array_fill, 2),
            days_to_full_forecast=round(min(days_to_full, 999.0), 1),
            days_to_full_check=round(d_short, 1),
            days_to_full_low=round(days_low, 1),
            days_to_full_high=round(days_high, 1),
            forecast_status=forecast_status,
            rate_change_detect_h=round(rate_change_detect, 1),
            forecast_error_days=round(min(forecast_error, 999.0), 1),
            device_status_all_green=status_green,
            region_load=region_load,
            metric_value=metric_value,
            detector_stat=detector_stat,
            detector_limit=round(det_limit, 4) if gaussian else None,
        ))

        throughput_acc += throughput
        idle_acc += gpu_idle
        peak_lag = max(peak_lag, freshness)

    n = len(trace)
    last = trace[-1]
    summary = Summary(
        mean_throughput_tbh=round(throughput_acc / n, 2),
        final_bottleneck=last.bottleneck,
        peak_freshness_lag_h=round(peak_lag, 1),
        mean_gpu_idle_pct=round(idle_acc / n, 1),
        precision_pct=last.precision_pct,
        recall_pct=last.recall_pct,
        mttd_h=last.mttd_h,
        rate_change_detect_h=last.rate_change_detect_h,
        capacity_outage=capacity_outage,
    )
    return trace, log, summary
