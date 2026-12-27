"""Pure timeline engine for the resilience simulator (physics_specs/05).
Tick = one sim-hour; the timeline scrubber is the UI's centre.

Scope boundary, restated where the code lives: the incident is an
abstract corruption process — a start time and a GB/h rate. Nothing
here models how such an event is caused; everything models whether the
architecture survives it: which copies stay intact (what the vault's
operational air gap already holds, and what its syncs carry in), how soon anyone knows (detection latency and its
false-alarm price), how fast someone acts (business hours vs 24/7), and
how long recovery takes (RTO = decision + data ÷ throughput, doubled by
a corrupt first restore).

Fort Zero runs in the same trace as an access-graph mode: blast radius
is a reachable-asset count, and the perimeter-vs-zero-trust comparison
is the whole story.
"""

from __future__ import annotations

from .constants import value as C
from .models import (
    CopyMark,
    LogEntry,
    PolicyOutcome,
    ResilienceConfig,
    RestorePlan,
    Scenario,
    SimState,
    Summary,
    SystemTiming,
)
from .restore import (
    POLICIES,
    Job,
    Slot,
    brute_force_best,
    one_block_downtime,
    pipe_hours,
    schedule,
    weighted_downtime,
    with_remainder,
)

DT_H = 1.0


def business_hours(t_h: int) -> bool:
    """Mon–Fri 08:00–18:00; t=0 is Monday 00:00."""
    day = (t_h // 24) % 7
    hour = t_h % 24
    return day < 5 and 8 <= hour < 18


WEIGHTS_NOTE = (
    "Cost per hour is your input: a relative weight for an hour of each "
    "system being down. It is not data about any company."
)


def simulate(scenario: Scenario) -> tuple[list[SimState], list[LogEntry], Summary]:
    trace, log, summary, _ = simulate_with_plan(scenario)
    return trace, log, summary


def _jobs(cfg: ResilienceConfig) -> list[Job]:
    """The config's systems plus the zero-cost remainder (DCI-090)."""
    return with_remainder(
        [Job(s.id, s.tb, s.cost_per_h, tuple(s.needs)) for s in cfg.systems or []],
        cfg.estate_tb,
    )


def _plan(
    cfg: ResilienceConfig, jobs: list[Job], *, ordered_at_h: int,
    offset_h: float, failed_first: bool,
) -> RestorePlan:
    """Every policy on the same pipe from the same first byte, the chosen
    one in detail, and the brute-force check on the planned order."""
    names = {s.id: s.name for s in cfg.systems or []}
    gbps = cfg.restore_gbps
    by_policy: dict[str, list[Slot]] = {p: schedule(jobs, gbps, p) for p in POLICIES}
    total_h = sum(pipe_hours(j.tb, gbps) for j in jobs)
    outcomes = [PolicyOutcome(
        policy="one-block",
        weighted_downtime=round(one_block_downtime(jobs, gbps, offset_h), 1),
        back_at_h={j.id: round(offset_h + total_h, 2) for j in jobs},
    )]
    for p in ("largest-first", "shared", "as-planned"):
        outcomes.append(PolicyOutcome(
            policy=p,
            weighted_downtime=round(weighted_downtime(jobs, by_policy[p], offset_h), 1),
            back_at_h={s.id: round(offset_h + s.back_at_h, 2) for s in by_policy[p]},
        ))
    chosen = {s.id: s for s in by_policy[cfg.restore_order]}
    timings = sorted((
        SystemTiming(
            id=j.id, name=names.get(j.id, "Everything else"), tb=round(j.tb, 2),
            cost_per_h=j.cost_per_h, needs=list(j.needs),
            pipe_hours=round(pipe_hours(j.tb, gbps), 2),
            start_h=round(offset_h + chosen[j.id].start_h, 2),
            back_at_h=round(offset_h + chosen[j.id].back_at_h, 2),
        ) for j in jobs
    ), key=lambda s: s.back_at_h)
    greedy = weighted_downtime(jobs, by_policy["as-planned"], offset_h)
    best = brute_force_best(jobs, gbps, offset_h)
    return RestorePlan(
        policy=cfg.restore_order,
        ordered_at_h=ordered_at_h,
        move_starts_after_h=round(offset_h, 2),
        failed_first_attempt=failed_first,
        total_cost_per_h=sum(j.cost_per_h for j in jobs),
        weighted_downtime=round(
            weighted_downtime(jobs, by_policy[cfg.restore_order], offset_h), 1
        ),
        last_back_at_h=round(offset_h + total_h, 2),
        systems=timings,
        policies=outcomes,
        brute_force_checked=best is not None,
        best_weighted_downtime=None if best is None else round(best[0], 1),
        best_order=[] if best is None else best[1],
        greedy_is_optimal=None if best is None else greedy <= best[0] * (1 + 1e-9) + 1e-9,
        weights_note=WEIGHTS_NOTE,
    )


def simulate_with_plan(
    scenario: Scenario,
) -> tuple[list[SimState], list[LogEntry], Summary, RestorePlan | None]:
    """``simulate`` plus the restore order's outcome, which is None unless
    the config splits the estate into systems."""
    cfg = scenario.config
    events = sorted(scenario.events, key=lambda e: e.at_h)
    p = cfg.product
    detection_on = cfg.detection or p == "cyberdetect"

    clean_tb = cfg.estate_tb
    corrupted_tb = 0.0
    incident_active = False
    incident_start = -1
    spread_gbh = 0.0
    slow = False
    contained = False
    contain_time = -1.0
    detected = False
    detect_time = -1.0
    false_alarms = 0
    investigation_h = 0.0
    alerts_backlog = 0.0
    # Backup bookkeeping: list of (taken_at_h, clean: bool, in_vault: bool).
    repo_copies: list[tuple[int, bool]] = []
    vault_copies: list[tuple[int, bool]] = []
    last_vault_sync = 0
    restoring = False
    restore_done_h = -1.0
    restore_from_clean = True
    restore_started = -1.0
    failed_restores = 0
    recovered = False
    rto_actual = 0.0
    # The restore's two terms, kept apart so the UI can show them apart:
    # hours deciding and validating, then hours moving bytes.
    move_start_h = -1.0
    restore_failed = False
    rpo_realised = -1.0
    # Restore order (DCI-090): with systems set, the same pipe hours are
    # spent system by system. back_abs is the hour each one lands.
    jobs = _jobs(cfg) if cfg.systems is not None else []
    names = {s.id: s.name for s in cfg.systems or []}
    total_w = sum(j.cost_per_h for j in jobs)
    back_abs: dict[str, float] = {}
    announced: set[str] = set()
    outage_h = 0.0
    peak_blast_gb = 0.0
    repo_loss_logged = False
    # A detector that has fired stops the sync until recovery; after it,
    # the sync takes only copies made since (a modelling choice).
    sync_suspended = False
    suspended_logged = False
    resume_after_h = -1
    # Fort Zero.
    compromised = False
    compromise_start = -1
    reachable = 0
    stale_grants = 0.0

    trace: list[SimState] = []
    log: list[LogEntry] = []
    ei = 0
    peak_reachable = 0

    steps = int(scenario.duration_h / DT_H)
    for step in range(steps + 1):
        t = int(step * DT_H)

        while ei < len(events) and events[ei].at_h <= t:
            ev = events[ei]
            ei += 1
            if ev.action in ("incident", "slow-incident"):
                incident_active = True
                incident_start = t
                slow = ev.action == "slow-incident"
                spread_gbh = ev.value if ev.value is not None else (
                    20.0 if slow else 500.0
                )
                log.append(LogEntry(
                    t_h=t, severity="critical",
                    message=(
                        f"Incident script: corruption begins, {spread_gbh:g} GB/h"
                        + (" (low and slow)" if slow else "")
                    ),
                ))
            elif ev.action == "contain":
                if incident_active and not contained:
                    contained = True
                    contain_time = t - incident_start
                    log.append(LogEntry(t_h=t, severity="warning",
                                        message="Containment (manual) — spread stopped"))
            elif ev.action == "attempt-restore":
                if not restoring and not recovered:
                    restoring = True
                    restore_started = t
                    # Which copy? Detection names the last clean point. A
                    # loud incident at least dates itself, so the operator
                    # picks a pre-incident copy. A quiet one leaves only
                    # the newest copy — which may be silently corrupt.
                    # The newest copy a blind operator would pull: the
                    # vault's, if it holds any, because the repository is
                    # the side production could reach.
                    held_copies = vault_copies or repo_copies
                    newest = held_copies[-1] if held_copies else None
                    newest_name = (
                        "the newest vault copy" if vault_copies
                        else "the newest backup"
                    )
                    vault_ok = [c for c in vault_copies if c[1]]
                    any_ok = vault_ok or [c for c in repo_copies if c[1]]
                    blind = False
                    if detection_on and detected:
                        restore_from_clean = True
                        source = "the identified last-clean point"
                    elif incident_active and not slow:
                        restore_from_clean = bool(any_ok)
                        source = "a pre-incident copy (the onset was obvious)"
                    elif newest is not None and not newest[1]:
                        restore_from_clean = False
                        source = f"{newest_name} (unverified)"
                        blind = True
                    else:
                        restore_from_clean = True
                        source = newest_name
                        blind = True
                    if not any_ok:
                        restoring = False
                        restore_failed = True
                        log.append(LogEntry(
                            t_h=t, severity="critical",
                            message=(
                                "No backup exists intact to restore from — "
                                + (
                                    "the repository was reachable, and the "
                                    "vault's syncs carried corrupt copies in "
                                    "until the clean ones aged out"
                                    if cfg.vault and vault_copies else
                                    "every retained copy sat in the "
                                    "repository, and the repository was "
                                    "reachable"
                                )
                            ),
                        ))
                    else:
                        decide_h = C("decision_hours")
                        move_h = cfg.estate_tb * 1000.0 / (cfg.restore_gbps * 3600.0)
                        hours = decide_h + move_h
                        restore_done_h = t + hours
                        move_start_h = t + decide_h
                        if jobs:
                            back_abs = {
                                s.id: move_start_h + s.back_at_h
                                for s in schedule(jobs, cfg.restore_gbps, cfg.restore_order)
                            }
                        in_vault = vault_copies if blind else vault_ok
                        held = "the vault" if in_vault else "the repository"
                        clean_ts = [ts for ts, ok in repo_copies if ok] + \
                            [ts for ts, ok in vault_copies if ok]
                        rpo_realised = float(t - max(clean_ts))
                        log.append(LogEntry(
                            t_h=t, severity="info",
                            message=(
                                f"Restore ordered from {source}, held in {held} — "
                                f"≈ {decide_h:.0f} h deciding and validating + "
                                f"≈ {move_h:.0f} h moving {cfg.estate_tb:g} TB at "
                                f"{cfg.restore_gbps:g} GB/s ≈ {hours:.0f} h"
                            ),
                        ))
            elif ev.action == "compromise":
                compromised = True
                compromise_start = t
                log.append(LogEntry(
                    t_h=t, severity="critical",
                    message="One identity marked hostile (abstract) — watch the reachable set",
                ))
            elif ev.action == "access-review":
                pruned = int(stale_grants)
                stale_grants = 0.0
                log.append(LogEntry(
                    t_h=t, severity="info",
                    message=f"Access review — {pruned} stale grants pruned",
                ))

        # --- Corruption spread & containment -------------------------------
        if incident_active and not contained:
            delta = min(spread_gbh / 1000.0 * DT_H, clean_tb)
            clean_tb -= delta
            corrupted_tb += delta

        # --- Backups (per policy) ------------------------------------------
        if t > 0 and t % cfg.backup_every_h == 0:
            is_clean = corrupted_tb < 0.001
            repo_copies.append((t, is_clean))
            if len(repo_copies) > cfg.retention_copies:
                repo_copies.pop(0)
        # The incident also corrupts the *standard repository* — backups
        # reachable from production are encrypted too (spec 05's
        # devastating, common pattern, shown abstractly).
        if incident_active and not contained and repo_copies:
            if not repo_loss_logged:
                repo_loss_logged = True
                held_vault = sum(1 for _, ok in vault_copies if ok)
                log.append(LogEntry(
                    t_h=t, severity="critical",
                    message=(
                        f"The backup repository is reachable from production: "
                        f"all {len(repo_copies)} retained copies are corrupted "
                        f"with it ({len(repo_copies)} backups taken so far, of "
                        f"the {cfg.retention_copies} the policy keeps). "
                        + (
                            f"Production cannot reach the vault: the "
                            f"{held_vault} intact copies already in it stay "
                            "intact. The gap does not inspect what it takes "
                            "in, so each later sync carries the newest "
                            "repository copy, clean or not, unless detection "
                            "suspends it"
                            if cfg.vault else
                            "There is no vault, so no copy is out of reach"
                        )
                    ),
                ))
            repo_copies = [(ts, False) for ts, _ in repo_copies]
        # --- Detection ------------------------------------------------------
        # Read before the sync, so the hour that fires is already suspended.
        score = min(100.0, 100.0 * corrupted_tb / max(cfg.estate_tb * 0.2, 0.01))
        if detection_on and incident_active and not detected:
            latency_needed = C("detect_threshold_base_h") / cfg.sensitivity
            if slow:
                latency_needed *= 2.0
            if t - incident_start >= latency_needed:
                detected = True
                detect_time = t - incident_start
                log.append(LogEntry(
                    t_h=t, severity="critical",
                    message=(
                        f"Content analysis fired {detect_time:.0f} h after "
                        "onset — last clean recovery point identified"
                    ),
                ))

        # --- Vault sync -----------------------------------------------------
        # The gap opens briefly on schedule and takes the newest repository
        # copy, clean or not: isolating a copy does not inspect it. Copies
        # inside are locked and unreachable between windows. Suspending the
        # sync once the detector fires is this model's assumption.
        sync_suspended = cfg.vault and detection_on and detected and not recovered
        if sync_suspended and not suspended_logged:
            suspended_logged = True
            log.append(LogEntry(
                t_h=t, severity="warning",
                message=(
                    "Vault sync suspended: the detector has flagged the data, "
                    "so nothing more is copied in until recovery (a modelling "
                    "choice of this simulator)"
                ),
            ))
        vault_copied = False
        if cfg.vault and not sync_suspended and t > 0 \
                and t % cfg.vault_sync_every_h == 0:
            newest_vaulted = vault_copies[-1][0] if vault_copies else -1
            if repo_copies and repo_copies[-1][0] > max(newest_vaulted, resume_after_h):
                vault_copies.append(repo_copies[-1])
                vault_copied = True
                if len(vault_copies) > cfg.retention_copies:
                    vault_copies.pop(0)
            last_vault_sync = t

        # False alarms accrue with sensitivity (the ROC price).
        if detection_on and t > 0 and t % 720 == 0:
            month_alarms = int(
                C("false_alarms_per_month_per_sensitivity") * cfg.sensitivity
            )
            false_alarms += month_alarms
            investigation_h += month_alarms * C("investigation_h_per_alarm")
            if month_alarms:
                log.append(LogEntry(
                    t_h=t, severity="info",
                    message=f"{month_alarms} false alarms this month — "
                            f"{month_alarms * C('investigation_h_per_alarm'):.0f} h investigated",
                ))

        # --- Response: containment via the alert queue ---------------------
        noise_rate = cfg.noise_alerts_day / 24.0
        if cfg.response == "mdr":
            alerts_backlog = 0.0
            if incident_active and detected and not contained:
                if t - incident_start - max(detect_time, 0) >= C("mdr_triage_h"):
                    contained = True
                    contain_time = t - incident_start
                    log.append(LogEntry(
                        t_h=t, severity="warning",
                        message="MDR containment — spread stopped (24/7 triage)",
                    ))
        else:
            if business_hours(t):
                worked = cfg.inhouse_capacity_day / 10.0  # per business hour
                alerts_backlog = max(0.0, alerts_backlog + noise_rate - worked)
                if incident_active and detected and not contained \
                        and alerts_backlog < 1.0:
                    if t - incident_start - max(detect_time, 0) >= C("inhouse_triage_h"):
                        contained = True
                        contain_time = t - incident_start
                        log.append(LogEntry(
                            t_h=t, severity="warning",
                            message="In-house containment — during business hours, after the queue",
                        ))
            else:
                alerts_backlog += noise_rate

        # --- Recovery -------------------------------------------------------
        progress = 0.0
        restore_stage = ""
        if restoring:
            # Progress counts bytes moved, so it sits at zero through the
            # decision hours and only then starts to climb.
            span = restore_done_h - move_start_h
            if t < move_start_h:
                restore_stage = "deciding"
            else:
                restore_stage = "moving"
                progress = min(100.0, 100.0 * (t - move_start_h) / span) if span else 100.0
            # A system that lands from a clean copy is back in service; one
            # that lands from a corrupt copy is not, and nobody knows yet.
            if restore_from_clean:
                for j in jobs:
                    if j.id not in announced and (
                        back_abs[j.id] <= t or t >= restore_done_h
                    ):
                        announced.add(j.id)
                        share = (
                            100.0 * sum(k.cost_per_h for k in jobs if k.id in announced)
                            / total_w if total_w else 0.0
                        )
                        log.append(LogEntry(
                            t_h=t, severity="info",
                            message=(
                                f"Back in service: {names.get(j.id, 'Everything else')} "
                                f"({j.tb:g} TB), {back_abs[j.id] - restore_started:.1f} h "
                                f"after the restore order — {share:.0f}% of the "
                                "hourly cost you entered is running again"
                            ),
                        ))
            if t >= restore_done_h:
                if restore_from_clean:
                    recovered = True
                    restoring = False
                    if detected:
                        resume_after_h = t
                    rto_actual = t - restore_started
                    clean_tb = cfg.estate_tb
                    corrupted_tb = 0.0
                    incident_active = False
                    restore_stage = ""
                    outage_h = float(t - incident_start) if incident_start >= 0 else 0.0
                    log.append(LogEntry(
                        t_h=t, severity="info",
                        message=(
                            f"Recovery complete — RTO {rto_actual:.0f} h, counted "
                            "from the restore order"
                            + (
                                f"; {outage_h:.0f} h since the incident began"
                                if incident_start >= 0 else ""
                            )
                        ),
                    ))
                else:
                    failed_restores += 1
                    have_clean = any(ok for _, ok in repo_copies) or \
                        any(ok for _, ok in vault_copies)
                    if have_clean:
                        restore_from_clean = True
                        move_start_h = t + C("failed_restore_penalty_h")
                        restore_done_h = move_start_h \
                            + cfg.estate_tb * 1000.0 / (cfg.restore_gbps * 3600.0)
                        if jobs:
                            # The order is run again from the penalty time.
                            back_abs = {
                                s.id: move_start_h + s.back_at_h
                                for s in schedule(jobs, cfg.restore_gbps, cfg.restore_order)
                            }
                        clean_ts = [ts for ts, ok in repo_copies if ok] + \
                            [ts for ts, ok in vault_copies if ok]
                        rpo_realised = float(t - max(clean_ts))
                        log.append(LogEntry(
                            t_h=t, severity="critical",
                            message=(
                                "Restored data was CORRUPT — falling back to an "
                                "older copy and restarting (the restore-and-pray tax)"
                            ),
                        ))
                    else:
                        restoring = False
                        restore_failed = True
                        restore_stage = ""
                        rpo_realised = -1.0
                        log.append(LogEntry(
                            t_h=t, severity="critical",
                            message="Restored data was CORRUPT and no intact copy remains",
                        ))

        # --- RPO gauge ------------------------------------------------------
        clean_points = [ts for ts, ok in repo_copies if ok] + \
            [ts for ts, ok in vault_copies if ok]
        last_clean_age = float(t - max(clean_points)) if clean_points else float(t)

        # --- Fort Zero access graph ----------------------------------------
        if p == "fortzero":
            stale_grants += cfg.assets * C("grant_decay_per_user_month") / 720.0
            if cfg.review_cadence_days and t > 0 \
                    and t % (cfg.review_cadence_days * 24) == 0:
                stale_grants = 0.0
            if compromised:
                if cfg.architecture == "perimeter":
                    target = int(cfg.assets * C("perimeter_reach_fraction"))
                else:
                    base_reach = cfg.grants_per_user + int(stale_grants / max(cfg.assets, 1))
                    target = max(1, int(base_reach / max(cfg.microseg_segments, 1)) + 1)
                grow = int(C("spread_hops_per_h") * DT_H)
                reachable = min(target, reachable + max(grow, 1))
            peak_reachable = max(peak_reachable, reachable)
        checks = int(
            C("zt_policy_checks") if cfg.architecture == "zerotrust"
            else C("perimeter_policy_checks")
        )

        transfer_h = cfg.estate_tb * 1000.0 / (cfg.restore_gbps * 3600.0)
        rto_estimate = (
            rto_actual if recovered else C("decision_hours") + transfer_h
        )
        if incident_active and incident_start >= 0 and not recovered:
            outage_h = float(t - incident_start)
        peak_blast_gb = max(peak_blast_gb, corrupted_tb * 1000.0)

        recovered_weight: float | None = None
        if cfg.systems is not None:
            if recovered:
                recovered_weight = 100.0
            elif total_w:
                recovered_weight = round(
                    100.0 * sum(j.cost_per_h for j in jobs if j.id in announced)
                    / total_w, 1
                )
            else:
                recovered_weight = 0.0

        vault_intact = sum(1 for _, ok in vault_copies if ok)
        repo_intact = sum(1 for _, ok in repo_copies if ok)
        # The same lists, copy by copy, for the map's shelves (DCI-056).
        repo_shelf = [CopyMark(age_h=t - ts, intact=ok) for ts, ok in repo_copies]
        vault_shelf = [CopyMark(age_h=t - ts, intact=ok) for ts, ok in vault_copies]
        # Hours until the gap next opens: 0 in the sync hour itself, which
        # is the hour the "gap" load below reads 100.
        sync_suspended = cfg.vault and detection_on and detected and not recovered
        next_sync_in_h = (
            (cfg.vault_sync_every_h - t % cfg.vault_sync_every_h)
            % cfg.vault_sync_every_h
            if cfg.vault else -1
        )
        backup_storage = (
            len(repo_copies) * cfg.change_gb_day / 1000.0
            * cfg.backup_every_h / 24.0 / cfg.dedupe_ratio
            + cfg.estate_tb / cfg.dedupe_ratio
        )

        region_load = {
            "estate": round(100.0 * corrupted_tb / cfg.estate_tb, 1),
            # An empty repository (before the first backup) is quiet, not corrupt.
            "backup": round(
                100.0 * (1.0 - repo_intact / len(repo_copies))
                if repo_copies else 0.0, 1
            ),
            "gap": round(100.0 if (t - last_vault_sync) < 1 else 0.0, 1),
            "vault": round(0.0 if vault_intact else 50.0, 1),
            "analytics": round(score if detection_on else 0.0, 1),
            "queue": round(min(100.0, alerts_backlog * 2), 1),
            "responder": round(100.0 if contained else (50.0 if detected else 0.0), 1),
            "identity": round(100.0 if compromised else 0.0, 1),
            "segments": round(100.0 / max(cfg.microseg_segments, 1), 1),
            "policy": round(min(100.0, checks * 10.0), 1),
        }

        trace.append(SimState(
            t_h=t,
            clean_tb=round(clean_tb, 2),
            corrupted_tb=round(corrupted_tb, 2),
            incident_active=incident_active,
            contained=contained,
            backup_storage_tb=round(backup_storage, 2),
            repo_copies_intact=repo_intact,
            vault_copies_intact=vault_intact,
            last_clean_point_age_h=round(last_clean_age, 1),
            repo_shelf=repo_shelf,
            vault_shelf=vault_shelf,
            next_sync_in_h=next_sync_in_h,
            sync_suspended=sync_suspended,
            vault_copied=vault_copied,
            retention_copies=cfg.retention_copies,
            corruption_score=round(score, 1),
            detected=detected,
            detection_latency_h=round(max(detect_time, 0.0), 1),
            false_alarms_cum=false_alarms,
            investigation_hours_cum=round(investigation_h, 1),
            alerts_backlog=int(alerts_backlog),
            time_to_contain_h=round(max(contain_time, 0.0), 1),
            blast_radius_gb=round(corrupted_tb * 1000.0, 1),
            restoring=restoring,
            restore_progress_pct=round(progress, 1),
            rto_hours=round(rto_estimate, 1),
            decision_hours=round(C("decision_hours"), 1),
            transfer_hours=round(transfer_h, 1),
            restore_stage=restore_stage,
            restore_failed=restore_failed,
            rpo_realised_h=round(rpo_realised, 1),
            outage_hours=round(outage_h, 1),
            peak_blast_gb=round(peak_blast_gb, 1),
            recovered=recovered,
            failed_restores=failed_restores,
            reachable_assets=reachable,
            policy_checks_per_session=checks,
            stale_grants=int(stale_grants),
            region_load=region_load,
            recovered_weight_pct=recovered_weight,
        ))

    last = trace[-1]
    summary = Summary(
        # Realised RPO: how old the clean copy was when the restore was
        # ordered — the same number the instruments freeze on screen.
        rpo_hours=last.last_clean_point_age_h if not recovered else round(
            rpo_realised, 1
        ),
        rto_hours=round(rto_actual if recovered else last.rto_hours, 1),
        blast_radius_gb=last.blast_radius_gb if not recovered else round(
            max(s.blast_radius_gb for s in trace), 1
        ),
        detection_latency_h=last.detection_latency_h,
        time_to_contain_h=last.time_to_contain_h,
        false_alarms=false_alarms,
        data_recovered_tb=round(cfg.estate_tb if recovered else 0.0, 1),
        recovery_succeeded=recovered,
        failed_restores=failed_restores,
        peak_reachable_assets=peak_reachable,
    )
    plan: RestorePlan | None = None
    if cfg.systems is not None:
        ordered = restore_started >= 0 and move_start_h >= 0
        plan = _plan(
            cfg, jobs,
            ordered_at_h=int(restore_started) if ordered else -1,
            offset_h=(move_start_h - restore_started) if ordered
            else C("decision_hours"),
            failed_first=failed_restores > 0,
        )
    return trace, log, summary, plan
