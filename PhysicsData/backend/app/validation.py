"""Validation rules for the data & observability simulator. Pure."""

from __future__ import annotations

from . import detect
from .constants import value as C
from .engine import stage_rates
from .models import STAGES, Scenario, Validation


def servable_tbh(scenario: Scenario) -> float:
    """Steady-state TB/h the serve stage can hand the GPUs at the starting
    configuration — the engine's own expression, before any backlog drains."""
    rates = stage_rates(scenario.config)
    throughput = min(scenario.workload.raw_arrival_tbh, min(rates[s] for s in STAGES))
    return min(rates["serve"], throughput + C("serve_store_headroom_tbh"))


def validate(scenario: Scenario) -> list[Validation]:
    cfg = scenario.config
    wl = scenario.workload
    out: list[Validation] = []

    rates = stage_rates(cfg)
    bottleneck = min(STAGES, key=lambda s: rates[s])
    slowest = rates[bottleneck]

    # Rule 1 — the constraint, named before the run.
    if wl.raw_arrival_tbh < slowest:
        rule1 = (
            f"The slowest stage is '{bottleneck}' at {slowest:.0f} TB/h, "
            f"but only {wl.raw_arrival_tbh:.0f} TB/h arrives: the sources "
            "set the pace, and no stage fills up."
        )
    else:
        rule1 = (
            f"The constraint is '{bottleneck}' at {slowest:.0f} TB/h — "
            "the pipeline will move exactly that fast, whatever the "
            "other stages cost."
        )
    out.append(Validation(
        rule_id="bottleneck", level="ok", message=rule1,
        source="spec 06 — throughput = min(arrival, stage rates)",
    ))

    # Rule 2 — arrival above the constraint = unbounded backlog.
    if wl.raw_arrival_tbh > slowest:
        out.append(Validation(
            rule_id="arrival", level="warning",
            message=(
                f"Raw arrival {wl.raw_arrival_tbh:.0f} TB/h exceeds the "
                f"constraint ({slowest:.0f}): the backlog and the "
                "freshness lag grow without bound. 'Stale data, "
                "confident model' is this warning, ignored."
            ),
            source="spec 06 — under-provisioned ingest",
        ))

    # Rule 3 — GPU demand above what the serve stage can hand over. Same
    # expression as the engine's gauge, at the starting configuration.
    servable = servable_tbh(scenario)
    if wl.gpu_read_demand_tbh > servable:
        idle = 100.0 * (1.0 - servable / wl.gpu_read_demand_tbh)
        out.append(Validation(
            rule_id="starvation", level="warning",
            message=(
                f"GPU read demand {wl.gpu_read_demand_tbh:.0f} TB/h "
                f"exceeds the {servable:.0f} TB/h this build can serve "
                "at the start of the run (fresh throughput plus about "
                f"{C('serve_store_headroom_tbh'):.0f} TB/h of re-reads, "
                "capped by the serve rate). The idle gauge opens near "
                f"{idle:.0f}%, and PhysicsCompute's wasted-GPU-hours "
                "ledger is the bill."
            ),
            source="spec 06 — GPU idle due to data",
        ))

    # Rule 4 — long-context sessions vs KV capacity.
    long_context = wl.inference_sessions_demand * wl.long_context_pct / 100.0
    base = 40 * (4 if cfg.kv_offload else 1)
    if long_context > base:
        out.append(Validation(
            rule_id="kv", level="warning",
            message=(
                f"≈ {long_context:.0f} long-context sessions against "
                f"capacity {base}: "
                + ("even offloaded KV is full — sessions queue."
                   if cfg.kv_offload else
                   "GPU memory alone can't hold them — the KV-offload "
                   "toggle is the ×4 answer, at a ~12% token tax.")
            ),
            source="estimate — KV-cache session capacity math",
        ))

    # Rule 5 — a detector tuned to either extreme.
    if cfg.anomaly_k <= 1.5:
        out.append(Validation(
            rule_id="detector", level="warning",
            message=(
                f"k = {cfg.anomaly_k:g}: everything is an anomaly. "
                "Recall will look great and precision will make the "
                "feed unreadable — alert fatigue by configuration."
            ),
            source="spec 06 — the sensitivity trade, again on purpose",
        ))
    elif cfg.anomaly_k >= 5.5:
        out.append(Validation(
            rule_id="detector", level="warning",
            message=(
                f"k = {cfg.anomaly_k:g}: nearly nothing is an anomaly. "
                "The quiet feed is hiding the slow issues, not solving "
                "them."
            ),
            source="spec 06",
        ))

    # Rule 6 (DCI-099) — what the noise costs, from the Gaussian tail.
    if cfg.noise_mode == "timetable" and cfg.detector != "threshold":
        out.append(Validation(
            rule_id="detector-noise", level="warning",
            message=(
                f"The {cfg.detector} detector runs only on Gaussian noise; "
                "with the timetable noise the console uses the threshold "
                "rule. Switch the noise to Gaussian to compare detectors."
            ),
            source="DCI-099",
        ))
    if cfg.noise_mode == "gaussian":
        per_metric_h = detect.arl0_for_k(cfg.anomaly_k)
        console_h = per_metric_h / 3.0
        drift_h = cfg.anomaly_k / C("issue_signal_sigma") * 24.0
        if console_h < drift_h:
            out.append(Validation(
                rule_id="detector-noise", level="warning",
                message=(
                    f"k = {cfg.anomaly_k:g} on Gaussian noise: one metric "
                    f"false-alarms every {per_metric_h:,.0f} h (1/p, "
                    f"p = 2(1 − Φ(k))), three metrics every {console_h:,.0f} h, "
                    f"sooner than a drift takes to reach k ({drift_h:,.0f} h). "
                    "Detections at this setting are mostly luck."
                ),
                source="DCI-099 — the Gaussian tail, exact",
            ))

    return out
