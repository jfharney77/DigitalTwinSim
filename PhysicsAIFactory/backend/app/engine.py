"""Pure roll-up engine for the AI Factory capstone.

``simulate(scenario)`` returns the deterministic hour-by-hour trace of
standing up and running a training factory: procurement → install →
bring-up → training ramp → steady, with checkpoints, deterministic
failures, and timed events. Same purity rule as every twin: no FastAPI,
no IO, no timers, no randomness — failures arrive from MTBF arithmetic,
not dice, so every run is reproducible.

Identities asserted in the tests, house style:

* **Power balance, every tick**: gpu + fabric + storage + other == IT MW,
  and facility MW == IT × PUE. The power cap keeps facility ≤ budget —
  load shedding as arithmetic, not adjectives.
* **The cap acts through the clock** (``cap_mode = "clock"``, the default,
  DCI-084): GPU dynamic power goes as clock**alpha (``dvfs_exponent``), so
  the engine solves the clock fraction phi that puts the facility on the
  budget and keeps the offered work; tokens slow by ``1 / ((1 − m)/phi +
  m)`` with m the job's memory-bound share. Only under the clock floor
  (``clock_floor_fraction``) does it shed utilization as well.
  ``cap_mode = "utilization"`` is the older linear model: utilization is
  clamped and tokens fall one for one with the dynamic watts removed.
* **Throughput coupling**: tokens/s = GPUs × per-GPU rate × utilization ×
  clock speed, where utilization = data availability × fabric efficiency ×
  (1 − checkpoint tax) × ramp. Undersized storage therefore *emerges* as
  GPU-idle-due-to-data %, the dashboard's hero number.
* **A stalled GPU is not a dark GPU**: a GPU waiting for data busy-waits in
  its dataloader and collectives, so most of the utilization it demanded
  and did not get still burns power (``stall_power_fraction``, the same
  estimate PhysicsCompute uses). Starvation therefore cuts tokens far more
  than it cuts megawatts — the asymmetry that prices the idle gauge.
* **Spares are counted when asked** (``resilience.spare_gpus``, TI-083):
  left at None the pool is unlimited and free, the model as it was. Given a
  number, each hardware failure pulls one swap unit for ``repair_h`` hours;
  a free spare unit takes its place at once, otherwise the job runs short
  until the repair lands (an assumption: a synchronous job may not be able
  to run at any GPU count). Every tick, online + in repair + free spares ==
  installed + spares. Spares cost capex and draw idle power.
* **Checkpoint economics**: the tax of writing checkpoints is continuous;
  the cost of *not* writing them arrives as rollbacks when a failure
  rewinds the token counter to the last checkpoint. The interior optimum
  between the two is a tested fact.

Every subsystem is a first-order aggregate on purpose: this app is the
integrated dashboard, and the per-product physics lives (or will live)
in the sibling Physics* apps.
"""

from __future__ import annotations

import math

from . import ser
from .constants import value as C
from .dvfs import clock_fraction, speed
from .models import (
    CurtailState,
    CurtailSummary,
    LogEntry,
    Scenario,
    SimState,
    SoftErrorReport,
    Summary,
)

DT_H = 1  # sim timestep, hours — fixed; playback pacing is the frontend's

REGION_IDS = (
    "ops", "compute", "fabric", "data", "power", "cooling", "resilience",
)

REPAIR_H = 24  # hours a failed-GPU batch stays offline (estimate)


def fabric_efficiency(fabric_type: str, oversubscription: float) -> float:
    base = C("fabric_eff_ib") if fabric_type == "quantum-ib" else C("fabric_eff_ethernet")
    eff = base - C("oversub_penalty") * (oversubscription - 1.0)
    return max(0.5, eff)


def rollback_phrase(rolled_b: float) -> str:
    """How much a failure rewound, in words that agree with the trace.

    With a checkpoint interval at or under the 1 h tick, the last checkpoint
    was written this hour and the counter does not move at this resolution;
    saying "rolled back 0.00 B tokens" would read as a bug.
    """
    if rolled_b < 0.005:
        return "rolled back to this hour's checkpoint (loss below the 1 h tick)"
    return f"rolled back {rolled_b:.2f} B tokens"


def soft_error_report(scenario: Scenario) -> SoftErrorReport | None:
    """The soft-error arithmetic for this build (DCI-073), or None when the
    switch is off. Pure: the panel's numbers come from ``ser.py``."""
    se = scenario.config.soft_errors
    if not se.enabled:
        return None
    cfg, job = scenario.config, scenario.job
    n = cfg.compute.racks * cfg.compute.gpus_per_rack
    site = se.site
    rates = ser.structure_rates(ser.ILLUSTRATIVE_GPU, site.altitude_m,
                                site.geomag_factor, site.solar_factor)
    due_h, sdc_h = ser.cluster_rates(rates, n, se.benign_fraction)
    m_hw = cfg.resilience.gpu_mtbf_h / max(n, 1)
    m_tot = ser.m_total(m_hw, due_h)
    t_ckpt = (job.state_gb_per_gpu * n / max(cfg.data.storage_gbps, 1e-9)) / 3600.0
    period = cfg.resilience.checkpoint_interval_min / 60.0 + t_ckpt
    pol = se.verify
    q = ser.q_from_table(pol.detector, se.post_reduction_share, se.large_magnitude_share)
    # Replay re-runs one checkpoint period to compare: it costs that period.
    cost_h = period if pol.detector == "replay" else pol.cost_s / 3600.0
    window = pol.every_k_checkpoints * period
    blind = q <= 0.0
    opt = None if blind else ser.verify_optimum(period, cost_h, sdc_h, q)
    keep = None if blind else ser.retention(q)
    train_h = max(scenario.duration_h - _train_start(scenario), 0)
    windows = int(train_h // window) if window > 0 else 0
    note = (
        "This check cannot find this fault: every silent corruption it could "
        "see lands before the all-reduce, where all replicas agree."
        if blind else
        "DUE joins the crash arithmetic; SDC is bounded by verification, "
        "not by checkpoints. Per-structure rates are illustrative."
    )
    return SoftErrorReport(
        altitude_m=site.altitude_m,
        flux_n_cm2_h=round(ser.flux(site.altitude_m, site.geomag_factor, site.solar_factor), 3),
        f_alt=round(ser.f_alt(site.altitude_m), 3),
        raw_fit_gpu=round(rates.raw_fit, 1),
        due_fit_gpu=round(rates.due_fit, 2),
        sdc_fit_gpu=round(rates.sdc_fit, 2),
        cluster_due_every_h=round(1.0 / due_h, 1) if due_h > 0 else 0.0,
        cluster_sdc_every_h=round(1.0 / sdc_h, 1) if sdc_h > 0 else 0.0,
        m_hw_h=round(m_hw, 3),
        m_total_h=round(m_tot, 3),
        interval_min=round(ser.interval_min(t_ckpt, m_hw), 2),
        interval_with_due_min=round(ser.interval_min(t_ckpt, m_tot), 2),
        q=round(q, 4),
        detector_blind=blind,
        v_star_h=None if opt is None or opt["v_star_h"] == float("inf") else round(opt["v_star_h"], 2),
        k_star=None if opt is None else int(opt["k_star"]),
        window_h=round(window, 3),
        sdc_waste_pct=None if blind else round(100.0 * ser.sdc_waste(window, cost_h, sdc_h, q), 4),
        sdc_waste_best_pct=None if opt is None else round(100.0 * opt["waste"], 4),
        keep_needed=keep,
        keep_ok=keep is not None and pol.keep_verified >= keep,
        escape_prob=round(ser.escape_prob(q, windows), 4),
        note=note,
    )


def float_mw(mw: float) -> str:
    """Megawatts for a log line."""
    return f"{mw:.3f}"


def _curtail_summary(tally: dict | None) -> CurtailSummary | None:
    """DCI-295: the curtailment ledger as the summary reports it."""
    if tally is None:
        return None
    hour_tokens = tally["base_tps"] * 3600.0
    return CurtailSummary(
        method=tally["method"],
        requested_fraction=tally["frac"],
        notice_min=tally["notice"],
        baseline_mw=round(tally["base_mw"], 4),
        target_mw=round(tally["target"], 4),
        peak_delivered_mw=round(tally["peak"], 4),
        met=tally["met"],
        hours=tally["hours"],
        facility_cut_fraction=round(1.0 - tally["peak"] / tally["base_mw"], 4),
        gpu_cut_fraction=round(1.0 - tally["min_gpu"] / tally["base_gpu"], 4),
        baseline_tokens_per_s=round(tally["base_tps"], 1),
        tokens_lost_b=round(tally["lost"] / 1e9, 3),
        lost_factory_hours=round(tally["lost"] / hour_tokens, 3),
        restarts=tally["restarts"],
        rewind_b=round(tally["rewind"] / 1e9, 3),
        checkpointed_on_notice=tally["checkpointed"],
        min_clock_fraction=round(tally["min_phi"], 4),
        clock_floor_hit=tally["floor"],
        max_gpus_idled=tally["idled"],
    )


def _train_start(scenario: Scenario) -> int:
    racks = scenario.config.compute.racks
    return int(C("procure_h")) + int(round(racks * C("install_h_per_rack"))) + int(C("bringup_h"))


def simulate(scenario: Scenario) -> tuple[list[SimState], list[LogEntry], Summary]:
    cfg = scenario.config
    job = scenario.job
    events = sorted(scenario.events, key=lambda e: e.at_h)

    n_gpus = cfg.compute.racks * cfg.compute.gpus_per_rack
    peak_w = float(cfg.compute.gpu_peak_w)
    idle_w = C("gpu_idle_fraction") * peak_w
    alpha = C("dvfs_exponent")
    phi_floor = C("clock_floor_fraction")
    clock_cap = cfg.facility.cap_mode == "clock"

    # Timeline boundaries (hours).
    procure_end = int(C("procure_h"))
    install_end = procure_end + int(round(cfg.compute.racks * C("install_h_per_rack")))
    train_start = install_end + int(C("bringup_h"))

    fab_eff = fabric_efficiency(cfg.fabric.type, cfg.fabric.oversubscription)
    base_pue = C("pue_liquid") if cfg.facility.cooling == "liquid" else C("pue_air")

    interval_h = cfg.resilience.checkpoint_interval_min / 60.0
    restart_h = cfg.resilience.restart_min / 60.0
    mtbf_cluster_h = cfg.resilience.gpu_mtbf_h / max(n_gpus, 1)
    # DCI-073, behind the switch: detected-uncorrectable soft errors crash
    # the job like hardware does (1/M = 1/M_hw + N lambda_DUE); silent ones
    # arrive on their own cadence and are found only by verification.
    se = cfg.soft_errors
    sdc_on = se.enabled
    if sdc_on:
        rates = ser.structure_rates(ser.ILLUSTRATIVE_GPU, se.site.altitude_m,
                                    se.site.geomag_factor, se.site.solar_factor)
        due_n, sdc_n = ser.cluster_rates(rates, n_gpus, se.benign_fraction)
        # ser.py works in plain numbers; per hour of the tick from here on.
        due_per_h = due_n / DT_H
        sdc_per_h = sdc_n / DT_H
        mtbf_cluster_h = ser.m_total(mtbf_cluster_h, due_per_h)
        q_check = ser.q_from_table(se.verify.detector, se.post_reduction_share,
                                   se.large_magnitude_share)
        verify_k = se.verify.every_k_checkpoints
        # Deterministic stand-in for the geometric number of checks: ceil(1/q).
        checks_to_find = math.ceil(1.0 / q_check - 1e-9) if q_check > 0 else 0
        # Seconds over 3600, the same expression the checkpoint write uses.
        sdc_cost_h = se.verify.cost_s / 3600.0
    else:
        sdc_per_h = 0.0
        q_check = 0.0
        verify_k = 1
        checks_to_find = 0
        sdc_cost_h = 0.0
    next_sdc_h = float("inf")
    sdc_events = sdc_detected = sdc_escaped = 0
    sdc_pending: list[tuple[float, int]] = []   # (detection hour, landing window)
    window_tokens: dict[int, float] = {}         # tokens at each verification window's start

    # TI-083: the spare pool. None keeps it unlimited, free and unpowered.
    spare_on = cfg.resilience.spare_gpus is not None
    spare_gpus = cfg.resilience.spare_gpus if spare_on else 0
    swap_unit = cfg.resilience.spare_unit_gpus
    repair_h = cfg.resilience.repair_h if spare_on else REPAIR_H
    spare_shortfall_h = 0

    capex_usd_per_h = (
        (cfg.compute.racks + spare_gpus / cfg.compute.gpus_per_rack)
        * cfg.costs.capex_musd_per_rack * 1e6
        / (cfg.costs.amortization_years * 8760.0)
    )

    # Mutable run state.
    storage_frac = 1.0
    warm_pue_delta = 0.0
    gpus_offline = 0
    repairs: list[tuple[int, int]] = []   # (return_h, count)
    tokens_total = 0.0                    # tokens
    tokens_at_ckpt = 0.0
    last_ckpt_index = -1
    next_failure_h = train_start + mtbf_cluster_h
    window_h = verify_k * interval_h
    if sdc_on and sdc_per_h > 0:
        next_sdc_h = train_start + 1.0 / sdc_per_h
    failures = 0
    cost_usd = 0.0
    power_capped_hours = 0
    was_capped = False
    ttft_h = -1

    def timeline(t: int) -> tuple[str, int]:
        """The phase and the installed GPU count at hour ``t``."""
        if t < procure_end:
            return "procure", 0
        if t < install_end:
            frac = (t - procure_end) / max(install_end - procure_end, 1)
            return "install", int(n_gpus * frac)
        if t < train_start:
            return "bringup", n_gpus
        return "train", n_gpus

    def free_spares() -> int:
        # ``repairs`` holds every pulled unit, ``gpus_offline`` the holes no
        # spare has filled; the difference is the spares standing in.
        return spare_gpus - sum(count for _, count in repairs) + gpus_offline

    def pull(t: int, wanted: int, installed: int) -> tuple[int, int]:
        """Pull whole swap units holding ``wanted`` failed GPUs for repair and
        put free spare units in their places. Returns (pulled, swapped)."""
        nonlocal gpus_offline
        units = (wanted + swap_unit - 1) // swap_unit
        pulled = min(units * swap_unit, max(0, installed - gpus_offline))
        swapped = min(pulled, max(0, free_spares()) // swap_unit * swap_unit)
        if pulled > 0:
            gpus_offline += pulled - swapped
            repairs.append((t + repair_h, pulled))
        return pulled, swapped

    # Only hardware failures pull a unit; a soft-error crash (DCI-073) is a
    # restart on the same silicon. This accumulator splits the merged cadence
    # deterministically, starting so the first failure is a hardware one.
    hw_share = mtbf_cluster_h / (cfg.resilience.gpu_mtbf_h / max(n_gpus, 1))
    hw_due = 1.0 - hw_share

    # DCI-295: a utility curtailment. ``curt`` is None unless one is in
    # force, and every line that reads it is skipped, so a run without the
    # event is the run this engine always produced.
    curt: dict | None = None
    curt_restart = False          # a restart charge is due this hour
    curt_tally: dict | None = None
    prev_facility_mw = 0.0
    prev_gpu_mw = 0.0
    prev_tps = 0.0
    prev_online = 0

    trace: list[SimState] = []
    log: list[LogEntry] = []
    ei = 0
    peak_facility = 0.0
    idle_sum = 0.0
    pue_sum = 0.0
    train_ticks = 0

    for t in range(0, scenario.duration_h + 1, DT_H):
        # Apply due events.
        while ei < len(events) and events[ei].at_h <= t:
            ev = events[ei]
            ei += 1
            if ev.action == "degrade-storage" and ev.value is not None:
                storage_frac = max(0.0, min(1.0, ev.value / 100.0))
                log.append(LogEntry(
                    t_h=t, severity="warning",
                    message=f"Data platform degraded to {ev.value:g}% of nominal throughput",
                ))
            elif ev.action == "restore-storage":
                storage_frac = 1.0
                log.append(LogEntry(t_h=t, severity="info",
                                    message="Data platform restored to nominal"))
            elif ev.action == "warm-day" and ev.value is not None:
                warm_pue_delta = ev.value
                log.append(LogEntry(
                    t_h=t, severity="warning",
                    message=f"Warm day — cooling working harder, PUE +{ev.value:g}",
                ))
            elif ev.action == "end-warm-day":
                warm_pue_delta = 0.0
                log.append(LogEntry(t_h=t, severity="info",
                                    message="Weather broke — PUE back to baseline"))
            elif ev.action == "fail-gpus" and ev.value is not None:
                lost = int(ev.value)
                covered = ""
                if spare_on:
                    lost, swapped = pull(t, lost, timeline(t)[1])
                    covered = f", {swapped} covered by spares"
                else:
                    gpus_offline += lost
                    repairs.append((t + REPAIR_H, lost))
                failures += 1
                rolled = (tokens_total - tokens_at_ckpt) / 1e9
                tokens_total = tokens_at_ckpt
                log.append(LogEntry(
                    t_h=t, severity="critical",
                    message=(f"{lost} GPUs failed — {rollback_phrase(rolled)}; "
                             f"repair ~{repair_h} h{covered}"),
                ))
            elif ev.action == "curtail" and ev.value is not None and prev_tps > 0:
                frac = max(0.0, min(1.0, ev.value))
                target_mw = min(cfg.facility.mw_budget, (1.0 - frac) * prev_facility_mw)
                curt = {"method": ev.method, "target": target_mw, "floor_logged": False}
                if curt_tally is None:
                    curt_tally = {
                        "hours": 0, "lost": 0.0 * prev_tps, "rewind": 0.0 * prev_tps,
                        "restarts": 0, "met": True, "peak": 0.0 * prev_facility_mw,
                        "min_gpu": prev_gpu_mw, "min_phi": 1.0, "floor": False,
                        "idled": 0, "checkpointed": False,
                    }
                curt_tally.update(
                    method=ev.method, frac=frac, notice=ev.notice_min,
                    base_mw=prev_facility_mw, base_gpu=prev_gpu_mw,
                    base_tps=prev_tps, target=target_mw)
                log.append(LogEntry(
                    t_h=t, severity="warning",
                    message=(
                        f"Utility asks for {100 * frac:g}% less load"
                        + (f", {ev.notice_min} min notice" if ev.notice_min else ", no notice")
                        + f": hold {float_mw(target_mw)} MW (was {float_mw(prev_facility_mw)} MW), "
                        + {"clock": "met by slowing every GPU's clock",
                           "shrink": "met by idling part of the job's GPUs",
                           "stop": "met by stopping the job"}[ev.method]
                    ),
                ))
                if ev.method != "clock":
                    # The job is interrupted. With enough notice to write a
                    # checkpoint it loses nothing; without, it goes back to
                    # the last one.
                    write_h = (job.state_gb_per_gpu * prev_online
                               / max(cfg.data.storage_gbps * storage_frac, 1e-9)) / 3600.0
                    if ev.notice_min > 0 and ev.notice_min / 60.0 >= write_h:
                        tokens_at_ckpt = tokens_total
                        curt_tally["checkpointed"] = True
                        log.append(LogEntry(
                            t_h=t, severity="info",
                            message="Checkpoint written in the notice window — nothing to rewind",
                        ))
                    else:
                        rolled_t = tokens_total - tokens_at_ckpt
                        tokens_total = tokens_at_ckpt
                        curt_tally["rewind"] += rolled_t
                        curt_tally["lost"] += rolled_t
                        log.append(LogEntry(
                            t_h=t, severity="warning",
                            message=("No time to checkpoint — "
                                     f"{rollback_phrase(rolled_t / 1e9)}"),
                        ))
                    if ev.method == "shrink":
                        curt_restart = True
            elif ev.action == "end-curtail" and curt is not None:
                if curt["method"] != "clock":
                    curt_restart = True      # back to full size from a checkpoint
                curt = None
                log.append(LogEntry(t_h=t, severity="info",
                                    message="Curtailment over — the utility releases the site"))

        # Repairs coming back.
        still = []
        for return_h, count in repairs:
            if t >= return_h:
                gpus_offline = max(0, gpus_offline - count)
                back_to = "to the cluster or the spare pool" if spare_on else "online"
                log.append(LogEntry(t_h=t, severity="info",
                                    message=f"{count} GPUs repaired and back {back_to}"))
            else:
                still.append((return_h, count))
        repairs = still

        # Phase and installed count.
        phase, installed = timeline(t)
        online = max(0, installed - gpus_offline)

        pue = base_pue + warm_pue_delta
        supply_gbps = cfg.data.storage_gbps * storage_frac

        stall_frac = 0.0
        if phase == "train":
            # Deterministic single-GPU failures from the MTBF arithmetic:
            # rollback to the last checkpoint plus a restart stall. With no
            # spare count (the default) the unit is swapped from an unlimited
            # pool and the count recovers at once; with one (TI-083) it
            # recovers at once only while a spare unit is free.
            if t >= next_failure_h:
                failures += 1
                rolled = (tokens_total - tokens_at_ckpt) / 1e9
                tokens_total = tokens_at_ckpt
                stall_frac = min(1.0, restart_h / DT_H)
                next_failure_h += mtbf_cluster_h
                swap_note = ""
                if spare_on:
                    hw_due += hw_share
                    if hw_due >= 1.0 - 1e-9:
                        hw_due -= 1.0
                        pulled, swapped = pull(t, 1, installed)
                        online = max(0, installed - gpus_offline)
                        swap_note = (
                            f"; spare swapped in, {free_spares()} GPUs of spares free"
                            if swapped == pulled else
                            f"; no free spare, {gpus_offline} GPUs short "
                            f"until a repair lands ({repair_h} h)"
                        )
                log.append(LogEntry(
                    t_h=t, severity="warning",
                    message=(f"GPU failure (MTBF arithmetic) — {rollback_phrase(rolled)}, "
                             f"{cfg.resilience.restart_min} min restart{swap_note}"),
                ))

            # Silent corruption (DCI-073): it lands unannounced; the check at
            # the end of a later window finds it after ceil(1/q) checks and the
            # job rolls back to the start of the window it landed in.
            if sdc_on and t >= next_sdc_h:
                sdc_events += 1
                w = int((next_sdc_h - train_start) / window_h)
                next_sdc_h += 1.0 / sdc_per_h
                if checks_to_find > 0:
                    sdc_pending.append((train_start + (w + checks_to_find) * window_h, w))
                    log.append(LogEntry(
                        t_h=t, severity="info",
                        message="(ground truth: a silent data corruption landed — nothing announced it)",
                    ))
                else:
                    sdc_escaped += 1
                    log.append(LogEntry(
                        t_h=t, severity="warning",
                        message=("Silent data corruption landed — this check "
                                 f"({se.verify.detector}) cannot find it"),
                    ))
            for due_t, w in [p for p in sdc_pending if t >= p[0]]:
                sdc_pending.remove((due_t, w))
                sdc_detected += 1
                back = window_tokens.get(w, tokens_at_ckpt)
                rolled = (tokens_total - back) / 1e9
                tokens_total = back
                tokens_at_ckpt = back
                log.append(LogEntry(
                    t_h=t, severity="warning",
                    message=(f"Verification found silent corruption — rolled back to the "
                             f"last clean verified checkpoint ({rolled:.1f} B tokens)"),
                ))

            restarted = False
            if curt_restart:
                # DCI-295: restarting the job at its new size costs the same
                # stall a failure restart does.
                curt_restart = False
                restarted = True
                stall_frac = max(stall_frac, min(1.0, restart_h / DT_H))
                curt_tally["restarts"] += 1
                log.append(LogEntry(
                    t_h=t, severity="info",
                    message=(f"Job restarted from its checkpoint at its new size — "
                             f"{cfg.resilience.restart_min} min restart"),
                ))

            demand_gbps = online * job.data_gbps_per_gpu
            data_util = 1.0 if demand_gbps <= 0 else min(1.0, supply_gbps / demand_gbps)

            # Checkpoint tax: writing the cluster state at the platform's
            # current throughput, once per interval.
            state_gb = job.state_gb_per_gpu * online
            t_ckpt_h = (state_gb / max(supply_gbps, 1e-9)) / 3600.0
            ckpt_frac = t_ckpt_h / (interval_h + t_ckpt_h)
            if sdc_on and window_h > 0:
                # The verification tax: c seconds per window.
                ckpt_frac = min(1.0, ckpt_frac + sdc_cost_h / window_h)

            ramp_t = (t - train_start) / max(job.ramp_h, 1)
            ramp = min(1.0, C("ramp_floor") + (1.0 - C("ramp_floor")) * ramp_t)

            u0 = data_util * fab_eff * (1.0 - ckpt_frac) * ramp * (1.0 - stall_frac)
            # Power follows the work the GPUs *tried* to do. The share of it
            # that data starvation withheld still burns stall_power_fraction
            # of its power (busy-waiting), so power utilization = k × token
            # utilization with k ≥ 1, and k == 1 whenever data keeps up.
            power_k = 1.0 + (1.0 / max(data_util, 1e-9) - 1.0) * C("stall_power_fraction")
        else:
            demand_gbps = 0.0
            data_util = 1.0
            ckpt_frac = 0.0
            u0 = 0.0
            power_k = 1.0
            restarted = False

        # --- Power, with the facility cap as load shedding ----------------
        fabric_mw = online * C("fabric_kw_per_gpu") / 1000.0
        storage_mw = supply_gbps * C("storage_w_per_gbps") / 1e6
        fixed_mw = fabric_mw + storage_mw
        of = C("other_it_fraction")
        # Free spares sit powered and idle once the racks are in (TI-083).
        idle_spares = max(0, free_spares()) if spare_on and t >= install_end else 0
        spare_mw = idle_spares * idle_w / 1e6

        # DCI-295: the budget this hour, and how many of the online GPUs the
        # job runs on. Outside a curtailment these are the facility's budget
        # and every online GPU.
        budget_mw = cfg.facility.mw_budget
        active = online
        use_clock = clock_cap
        if curt is not None and phase == "train":
            if curt["method"] == "clock":
                budget_mw = curt["target"]
                use_clock = True
            elif curt["method"] == "stop":
                active = 0
            else:
                # Shrink: the most GPUs that fit under the target while the
                # rest sit at idle draw (an idle GPU still draws its idle
                # share, so more must be parked than the cut suggests).
                # Sized for the job running, not for the part of this hour
                # a restart leaves it stalled.
                u_run = u0 / (1.0 - stall_frac) if stall_frac < 1.0 else u0
                pu_s = min(1.0, u_run * power_k)
                gpu_room = (curt["target"] / pue) / (1.0 + of) - fixed_mw - spare_mw
                dyn_room_w = gpu_room * 1e6 - online * idle_w
                per_gpu_w = (peak_w - idle_w) * pu_s
                if per_gpu_w > 0:
                    active = max(0, min(online, int(dyn_room_w / per_gpu_w)))
            if active == 0:
                u0 = u0 * 0.0        # a stopped job offers no work

        def it_of(u: float, phi: float = 1.0) -> tuple[float, float, float]:
            # u is token utilization; min() only guards float noise. The
            # clock scales the dynamic part only, and only when phi < 1, so
            # an uncapped hour is the same arithmetic as before the clock.
            pu = min(1.0, u * power_k)
            if phi < 1.0:
                pu *= phi ** alpha
            if active == online:
                gpu_mw = online * (idle_w + (peak_w - idle_w) * pu) / 1e6 + spare_mw
            else:
                gpu_mw = (online * idle_w + active * (peak_w - idle_w) * pu) / 1e6 + spare_mw
            other_mw = of * (gpu_mw + fixed_mw)
            return gpu_mw, other_mw, (gpu_mw + fixed_mw + other_mw)

        gpu_mw, other_mw, it_mw = it_of(u0)
        facility_mw = it_mw * pue
        capped = False
        u = u0
        phi = 1.0
        if facility_mw > budget_mw and online > 0:
            # Shed load so facility == budget. The budget solve is the same
            # in both modes; they differ in what gives.
            it_allowed = budget_mw / pue
            gpu_allowed = it_allowed / (1.0 + of) - fixed_mw - spare_mw
            dyn_allowed_w = gpu_allowed * 1e6 / online - idle_w
            if use_clock:
                # Clock first, holding the offered work u0.
                pu0 = min(1.0, u0 * power_k)
                clamp = dyn_allowed_w / ((peak_w - idle_w) * pu0) if pu0 > 0 else 1.0
                if clamp < 1.0:
                    capped = True
                    phi_star = clock_fraction(clamp, alpha) if clamp > 0 else 0.0
                    if phi_star >= phi_floor:
                        phi = phi_star
                    else:
                        # At the clock floor; shed the rest by utilization.
                        phi = phi_floor
                        u_max = (dyn_allowed_w / (peak_w - idle_w) / power_k
                                 / (phi_floor ** alpha))
                        u = max(0.0, min(u0, u_max))
                        if curt is not None and not curt["floor_logged"]:
                            curt["floor_logged"] = True
                            log.append(LogEntry(
                                t_h=t, severity="warning",
                                message=(
                                    "The clock alone could not carry this cut: "
                                    f"at its floor ({phi_floor:g} of full) the GPUs "
                                    "still draw too much, so the rest is shed by "
                                    "holding work back"
                                ),
                            ))
            else:
                u_max = dyn_allowed_w / (peak_w - idle_w) / power_k
                u_capped = max(0.0, min(u0, u_max))
                if u_capped < u0:
                    capped = True
                    u = u_capped
            if capped:
                gpu_mw, other_mw, it_mw = it_of(u, phi)
                facility_mw = it_mw * pue
                if phase == "train":
                    power_capped_hours += 1
                    if not was_capped and curt is not None:
                        log.append(LogEntry(
                            t_h=t, severity="warning",
                            message=(f"Curtailment in force — GPU clocks at "
                                     f"{phi:.3f} of full"),
                        ))
                    elif not was_capped:
                        log.append(LogEntry(
                            t_h=t, severity="warning",
                            message=(f"Facility at budget ({cfg.facility.mw_budget:g} MW) "
                                     "— GPU clocks capped to shed load"),
                        ))
        if was_capped and not capped and phase == "train" and stall_frac > 0:
            # A failure restart idles the cluster for part of this hour, so
            # draw dips under the ceiling on its own. Nothing was released;
            # stay in the capped episode rather than log a release and a
            # fresh cap one hour apart.
            pass
        else:
            if was_capped and not capped and phase == "train":
                log.append(LogEntry(t_h=t, severity="info",
                                    message="Power cap released — full clocks restored"))
            was_capped = capped

        # --- Tokens ---------------------------------------------------------
        tokens_per_s = active * job.tokens_per_gpu_s * u if phase == "train" else 0.0
        if phi < 1.0:
            tokens_per_s *= speed(phi, job.mem_bound_fraction)
        tokens_total += tokens_per_s * 3600.0 * DT_H
        if ttft_h < 0 and tokens_per_s > 0:
            ttft_h = t
            log.append(LogEntry(t_h=t, severity="info",
                                message="First training token — the factory is producing"))

        # Checkpoint bookkeeping (completes once per interval).
        if phase == "train" and interval_h > 0:
            ckpt_index = int((t - train_start) / interval_h)
            if ckpt_index > last_ckpt_index:
                last_ckpt_index = ckpt_index
                tokens_at_ckpt = tokens_total
            if sdc_on and window_h > 0:
                w = int((t - train_start) / window_h)
                if w not in window_tokens:
                    window_tokens[w] = tokens_total

        # DCI-295: the curtailment's ledger for this hour.
        curt_state = None
        if curt_tally is not None and (curt is not None or restarted):
            curt_tally["lost"] += max(0.0 * prev_tps, curt_tally["base_tps"] - tokens_per_s) \
                * 3600.0 * DT_H
        if curt is not None and phase == "train":
            met_now = facility_mw <= curt["target"] * (1.0 + 1e-9)
            curt_tally["hours"] += 1
            curt_tally["met"] = curt_tally["met"] and met_now
            curt_tally["peak"] = max(curt_tally["peak"], facility_mw)
            curt_tally["min_gpu"] = min(curt_tally["min_gpu"], gpu_mw)
            curt_tally["min_phi"] = min(curt_tally["min_phi"], phi)
            curt_tally["floor"] = curt_tally["floor"] or curt["floor_logged"]
            curt_tally["idled"] = max(curt_tally["idled"], online - active)
            curt_state = CurtailState(
                method=curt["method"],
                target_mw=round(curt["target"], 4),
                delivered_mw=round(facility_mw, 4),
                met=met_now,
                gpus_idled=online - active,
                tokens_lost_b=round(curt_tally["lost"] / 1e9, 3),
            )
        prev_facility_mw = facility_mw
        prev_gpu_mw = gpu_mw
        prev_tps = tokens_per_s
        prev_online = online

        # --- Cost -------------------------------------------------------------
        cost_usd += (facility_mw * 1000.0 * cfg.costs.usd_per_kwh + capex_usd_per_h) * DT_H
        usd_per_mtok = (cost_usd / (tokens_total / 1e6)) if tokens_total > 0 else 0.0

        idle_data_pct = (1.0 - data_util) * 100.0
        overhead_pct = (ckpt_frac + stall_frac) * 100.0
        gpu_util_pct = u * 100.0

        if phase == "train":
            idle_sum += idle_data_pct
            pue_sum += pue
            train_ticks += 1
            if spare_on and gpus_offline > 0:
                spare_shortfall_h += DT_H
        peak_facility = max(peak_facility, facility_mw)

        # Progress for the ops block: fraction of the arc to steady state.
        if phase == "procure":
            progress = 10.0 * t / max(procure_end, 1)
        elif phase == "install":
            progress = 10.0 + 55.0 * (t - procure_end) / max(install_end - procure_end, 1)
        elif phase == "bringup":
            progress = 65.0 + 25.0 * (t - install_end) / max(train_start - install_end, 1)
        else:
            progress = min(100.0, 90.0 + 10.0 * min(1.0, (t - train_start) / max(job.ramp_h, 1)))

        region_status = {
            "ops": round(progress, 1),
            "compute": round(gpu_util_pct, 1),
            "fabric": round(gpu_util_pct if phase == "train" else 0.0, 1),
            "data": round(
                min(100.0, 100.0 * demand_gbps / supply_gbps) if supply_gbps > 0 else 0.0, 1,
            ),
            "power": round(100.0 * facility_mw / cfg.facility.mw_budget, 1),
            "cooling": round(min(100.0, (pue - 1.0) * 200.0), 1),
            # Load, like every other block: the share of this hour spent
            # saving or restarting, scaled so a 25% hour reads full.
            "resilience": round(min(100.0, overhead_pct * 4.0), 1),
        }

        # Which blocks are holding the factory back right now — the map
        # reserves its alarm colour for these.
        limiting: list[str] = []
        if phase == "train":
            if data_util < 0.99:
                limiting.append("data")
            if capped:
                limiting.append("power")
                if warm_pue_delta > 0:
                    limiting.append("cooling")
            if stall_frac > 0:
                limiting.append("resilience")
            if online < installed:
                limiting.append("compute")

        trace.append(SimState(
            t_h=t,
            phase=phase,
            gpus_installed=installed,
            gpus_online=online,
            tokens_per_s=round(tokens_per_s, 1),
            tokens_total_b=round(tokens_total / 1e9, 3),
            gpu_idle_data_pct=round(idle_data_pct, 1),
            usd_per_mtok=round(usd_per_mtok, 2),
            pue=round(pue, 3),
            facility_mw=round(facility_mw, 4),
            gpu_util_pct=round(gpu_util_pct, 1),
            data_util_pct=round(data_util * 100.0, 1),
            fabric_eff_pct=round(fab_eff * 100.0, 1),
            overhead_pct=round(overhead_pct, 2),
            storage_demand_gbps=round(demand_gbps, 1),
            storage_supply_gbps=round(supply_gbps, 1),
            gpu_mw=round(gpu_mw, 4),
            fabric_mw=round(fabric_mw, 4),
            storage_mw=round(storage_mw, 4),
            other_mw=round(other_mw, 4),
            it_mw=round(it_mw, 4),
            mw_budget=cfg.facility.mw_budget,
            power_capped=capped,
            clock_fraction=round(phi, 4),
            failures_cum=failures,
            cost_usd_m=round(cost_usd / 1e6, 3),
            region_status=region_status,
            limiting_regions=limiting,
            spares_free=free_spares() if spare_on else None,
            gpus_in_repair=sum(count for _, count in repairs) if spare_on else None,
            curtailment=curt_state,
        ))

    summary = Summary(
        time_to_first_token_h=ttft_h,
        tokens_total_b=round(tokens_total / 1e9, 3),
        avg_idle_data_pct=round(idle_sum / train_ticks, 1) if train_ticks else 0.0,
        avg_pue=round(pue_sum / train_ticks, 3) if train_ticks else 0.0,
        usd_per_mtok=round(
            (cost_usd / (tokens_total / 1e6)) if tokens_total > 0 else 0.0, 2,
        ),
        peak_facility_mw=round(peak_facility, 3),
        failures=failures,
        power_capped_hours=power_capped_hours,
        sdc_events=sdc_events if sdc_on else None,
        sdc_detected=sdc_detected if sdc_on else None,
        sdc_escaped=(sdc_escaped + len(sdc_pending)) if sdc_on else None,
        spare_shortfall_h=spare_shortfall_h if spare_on else None,
        curtailment=_curtail_summary(curt_tally),
    )
    return trace, log, summary
