"""Pure physics engine for the Data Domain dedupe simulator.

``simulate(scenario)`` returns the deterministic day-by-day trace of a
backup estate writing into a deduplicating store. Same purity rule as
every twin in this repo: no FastAPI, no IO, no timers, no randomness —
the frontend owns the playback clock, and each ``SimState`` is plain data.

The model is an **analytic chunk-liveness model**, not a hash simulation:
chunk novelty fractions are computed in closed form from the data's own
properties. What emerges — and is asserted in the tests rather than
configured anywhere — is the dedupe ratio:

* **Capacity conservation, every day**: physical(t) = physical(t−1) +
  novel(t) − reclaimed(t), and ratio = logical ÷ physical. The ledger
  balances exactly; the ratio is its quotient, never an input.
* **Generational dedupe**: each retained backup is logically a full, but
  only changed data adds chunks — so the ratio *grows* with retention.
* **Entropy kills the machinery twice**: high entropy alone kills local
  compression (cf → 1); host-side encryption (fresh session keys every
  backup) kills cross-generation dedupe too, and the ratio collapses to
  ~1:1. Ransomware is the adversarial version: the *changed* portion of
  the stream turns to ciphertext, so the stream-entropy instrument fires
  days before any capacity curve bends — the smoke-alarm bridge to the
  DellCyberDetect twin, seen from the backup side.

How the ledger works: the store is the current dataset image plus a
history window of stranded old versions (one entry per retained older
generation). Novel bytes enter the image; replaced bytes migrate from the
image into history; cleaning (GC) pops history entries as generations age
out of retention. Each flow is conserved, so the identity above holds by
construction.

Ingest (DCI-053) is the lowest of three ceilings, each from a stated
quantity: the disks' random reads spent on fingerprint lookups (Summary
Vector false positives on novel chunks, cache misses on duplicates, the
second growing as the image fragments across more days of log), the
sequential write rate over what is novel, and Dell's published maximum with
DD Boost. The mechanism is in ``index_model.py`` and derived in MODEL.md.

Restore (TI-091): the same log says how many containers the whole of
tonight's backup is spread over, and so how fast it could be read back. It
is a modelled figure with no read-ahead, restore cache or defragmentation.

Licensed capacity (DCI-052): on an appliance with capacity tiers the store
is full at the licence, the installed disks set how far a licence can be
raised, and a shelf raises that ceiling when it arrives.
"""

from __future__ import annotations

import math

from .constants import APPLIANCES, value as C
from .index_model import (
    bloom_fpr,
    ingest_ceilings,
    io_per_chunk,
    restore_ceiling,
    segment_miss_rate,
)
from .cleaning import (
    SPACE_ALERT_PCT,
    CleanDay,
    CleanPolicy,
    is_clean_day,
    next_clean_in_days,
    retry_active,
)
from .models import (
    Appliance,
    LogEntry,
    Scenario,
    SimState,
    Summary,
)


def local_compression(entropy_pct: float) -> float:
    """Local (lz) compression factor: lz_max at entropy 0, 1.0 at 100."""
    lz_max = C("lz_max_ratio")
    return 1.0 + (lz_max - 1.0) * (1.0 - entropy_pct / 100.0)


def snap_licence(appliance: Appliance, tbu: float, ceiling: float) -> float:
    """A licence figure the appliance can hold: a whole number of steps
    (rounded up), at least the minimum, at most the installed ceiling."""
    step = appliance.licence_step_tbu or 1.0
    low = appliance.min_licence_tbu or step
    snapped = math.ceil(tbu / step - 1e-9) * step
    return max(low, min(snapped, ceiling))


def resolve_capacity(scenario: Scenario) -> tuple[float, float | None, int | None]:
    """(usable TB the store is full at, installed ceiling, tier index).

    An appliance sold at one size returns its usable capacity and two Nones.
    One with tiers returns the licence (the scenario's, snapped; the whole
    installed ceiling when the scenario names none)."""
    appliance = APPLIANCES[scenario.appliance]
    if not appliance.tiers:
        return appliance.usable_tb, None, None
    tier = scenario.installed_tier
    if tier is None:
        tier = appliance.default_tier or 0
    tier = max(0, min(tier, len(appliance.tiers) - 1))
    ceiling = appliance.tiers[tier].active_tbu
    wanted = scenario.licensed_tbu if scenario.licensed_tbu is not None else ceiling
    return snap_licence(appliance, wanted, ceiling), ceiling, tier


def _gbps(bytes_per_s: float | None) -> float | None:
    return None if bytes_per_s is None else round(bytes_per_s / 1e9, 3)


def simulate(scenario: Scenario) -> tuple[list[SimState], list[LogEntry], Summary]:
    trace, log, summary, _ledger = _simulate(scenario, None)
    return trace, log, summary


def simulate_cleaning(
    scenario: Scenario, policy: CleanPolicy,
) -> tuple[list[SimState], list[LogEntry], Summary, list[CleanDay]]:
    """The same run with the cleaner on a schedule and Retention Lock
    (DCI-294). Space comes back only on a clean day, a delete the lock
    refuses moves the generation to ``held_by_lock``, and a lock that ends
    with nobody re-sending the delete leaves it ``orphaned_by_lock``. The
    fourth value is the per-day ledger, whose four buckets add up to the
    trace's ``physical_tb``. A default ``CleanPolicy`` gives ``simulate``'s
    trace exactly."""
    return _simulate(scenario, policy)


def _simulate(
    scenario: Scenario, policy: CleanPolicy | None,
) -> tuple[list[SimState], list[LogEntry], Summary, list[CleanDay]]:
    ds = scenario.dataset
    appliance = APPLIANCES[scenario.appliance]
    retention = scenario.schedule.retention_days
    events = sorted(scenario.events, key=lambda e: e.at_day)

    full = ds.full_tb
    change = ds.daily_change_pct / 100.0
    entropy = ds.entropy_pct
    base_entropy = ds.entropy_pct
    enc_entropy = C("encrypted_entropy_pct")
    ovh = C("metadata_overhead_fraction")
    chunk_bytes = C("avg_chunk_kb") * 1024.0
    entry_bytes = C("index_entry_bytes")
    alarm_delta = C("entropy_alarm_delta")
    alarm_floor = C("entropy_alarm_floor_pct")

    # The index's fixed quantities (DCI-053).
    region_chunks = C("change_region_kib") * 1024.0 / chunk_bytes
    # Chunk slots in a container before compression packs more in.
    container_slots = C("container_mb") * 1024.0 * 1024.0 / chunk_bytes
    hashes = C("summary_vector_hashes")
    vector_bits = appliance.index_ram_gb * 1e9 * 8.0 * C("filter_ram_fraction")
    cache_bytes = appliance.index_ram_gb * 1e9 * (1.0 - C("filter_ram_fraction"))
    lpc_containers = cache_bytes / (
        container_slots * C("lz_max_ratio") * entry_bytes
    )
    flash = appliance.drive_kind == "ssd"
    drive_iops = C("ssd_random_iops") if flash else C("hdd_random_iops")
    drive_write = (C("ssd_seq_write_mbps") if flash else C("hdd_seq_write_mbps")) * 1e6
    cpu_ceiling = appliance.boost_max_tb_per_hr * 1e12 / 3600.0
    # Restore (TI-091).
    drive_read = (C("ssd_seq_read_mbps") if flash else C("hdd_seq_read_mbps")) * 1e6
    container_bytes = C("container_mb") * 1024.0 * 1024.0

    # Licensed capacity (DCI-052).
    usable, ceiling, tier = resolve_capacity(scenario)
    tiers = appliance.tiers or []
    licensed = usable if tiers else None
    data_drives = tiers[tier].data_drives if tier is not None else appliance.data_drives
    shelves_due: list[int] = []      # arrival days of shelves on order
    planning_logged = False
    lead_time = C("shelf_lead_time_days")

    # Mutable estate state.
    host_encrypted = False
    rebaseline_due = False   # the next clear backup matches no ciphertext
    rw_rate = 0.0            # ransomware: fraction of dataset newly encrypted per day
    enc_fraction = 0.0       # F: fraction of the dataset sitting encrypted at rest
    # The store ledger (physical TB, before metadata overhead).
    image_clean_phys = 0.0   # current image, clean portion (compresses)
    image_enc_phys = 0.0     # current image, ciphertext portion (cf = 1)
    history: list[float] = []  # stranded old-version physical, one per older gen
    # The same strandings in logical TB: with the image, the unique chunks.
    history_logical: list[float] = []
    # The generation each history entry dies with (DCI-294): the newest
    # backup that still needs those old versions.
    history_born: list[int] = []
    # Cleaning-policy buckets, each entry [generation, physical, logical].
    # All three stay empty on the default path.
    reclaimable: list[list[float]] = []
    held: list[list[float]] = []
    orphaned: list[list[float]] = []
    ledger: list[CleanDay] = []
    lock_logged = False
    orphan_logged = False
    retry_logged = False
    space_alerted = False
    # The log, one segment per day that wrote anything, as fractions of the
    # image: [size, still-live clean part, still-live ciphertext part,
    # chunks per container]. Ciphertext at rest is never rewritten.
    segments: list[list[float]] = []
    chain_depth = 0

    trace: list[SimState] = []
    log: list[LogEntry] = []
    ei = 0
    alarm_day = -1
    capacity_full_day = -1
    # The capacity-side watch: once something disturbs the estate
    # (ransomware, host encryption) the engine projects the pre-disturbance
    # straight line forward and notes the first day physical leaves it by
    # more than the notice margin. It exists so "weeks later" is a number.
    notice_margin = C("capacity_notice_margin_pct") / 100.0
    trend_window = int(C("capacity_trend_window_days"))
    disturbed_day = -1       # day the first disturbance took effect
    trend_anchor = 0.0       # physical TB on that day
    trend_slope = 0.0        # TB/day over the window before it
    capacity_notice_day = -1
    warned_capacity = False
    gc_started = False
    peak_entropy = 0.0
    peak_window = 0.0
    worst_restore = 0.0
    last_limit = "idle"

    for day in range(scenario.duration_days + 1):
        # Shelves on order arrive before the day's events and backup.
        while shelves_due and shelves_due[0] <= day and tier is not None:
            shelves_due.pop(0)
            tier += 1
            ceiling = tiers[tier].active_tbu
            data_drives = tiers[tier].data_drives
            planning_logged = False
            log.append(LogEntry(
                day=day, severity="info",
                message=f"Shelf arrived ({tiers[tier].label}): the installed "
                        f"disks now allow up to {ceiling:g} TBu. The licence "
                        f"is still {licensed:g} TBu",
            ))

        # Apply due events (they take effect before the day's backup).
        while ei < len(events) and events[ei].at_day <= day:
            ev = events[ei]
            ei += 1
            if ev.action == "set-change-rate" and ev.value is not None:
                change = max(0.0, min(1.0, ev.value / 100.0))
                log.append(LogEntry(day=day, severity="info",
                                    message=f"Daily change rate set to {ev.value:g}%"))
            elif ev.action == "set-entropy" and ev.value is not None:
                entropy = max(0.0, min(100.0, ev.value))
                log.append(LogEntry(day=day, severity="info",
                                    message=f"Dataset entropy set to {ev.value:g}"))
            elif ev.action == "enable-host-encryption":
                if not host_encrypted:
                    host_encrypted = True
                    if disturbed_day < 0:
                        disturbed_day = day
                    log.append(LogEntry(
                        day=day, severity="warning",
                        message="Source enabled host-side encryption — every "
                                "backup is now unique ciphertext",
                    ))
            elif ev.action == "disable-host-encryption":
                if host_encrypted:
                    host_encrypted = False
                    log.append(LogEntry(day=day, severity="info",
                                        message="Host-side encryption disabled — "
                                                "next backup re-baselines in clear"))
            elif ev.action == "ransomware-start" and ev.value is not None:
                rw_rate = max(0.0, min(1.0, ev.value / 100.0))
                if rw_rate > 0 and disturbed_day < 0:
                    disturbed_day = day
                log.append(LogEntry(
                    day=day, severity="critical",
                    message=f"Ransomware begins encrypting ~{ev.value:g}% of the "
                            "dataset per day (undetected at the source)",
                ))
            elif ev.action == "ransomware-stop":
                rw_rate = 0.0
                log.append(LogEntry(
                    day=day, severity="info",
                    message=(
                        f"Ransomware halted with {100.0 * enc_fraction:.0f}% of "
                        "the dataset encrypted. Encrypted files are no longer "
                        "edited in this model, so ordinary daily churn now "
                        f"comes from the clean {100.0 * (1.0 - enc_fraction):.0f}% only"
                    ),
                ))
            elif ev.action == "add-licence":
                asked = ev.value if ev.value is not None else (appliance.licence_step_tbu or 0.0)
                if tier is None or licensed is None or ceiling is None:
                    log.append(LogEntry(
                        day=day, severity="info",
                        message=f"{appliance.name} is sold at one capacity: "
                                "there is no licence to raise",
                    ))
                elif not math.isfinite(asked) or asked <= 0:
                    log.append(LogEntry(
                        day=day, severity="info",
                        message="Licence request ignored: it asked for no capacity",
                    ))
                else:
                    step = appliance.licence_step_tbu or 1.0
                    wanted = licensed + math.ceil(min(asked, 1e6) / step - 1e-9) * step
                    if wanted > ceiling + 1e-9:
                        log.append(LogEntry(
                            day=day, severity="warning",
                            message=f"Licence request refused: {wanted:g} TBu is "
                                    f"more than the installed disks hold "
                                    f"({ceiling:g} TBu, {tiers[tier].label}). "
                                    "A shelf has to arrive first",
                        ))
                    else:
                        licensed = wanted
                        usable = wanted
                        warned_capacity = False
                        log.append(LogEntry(
                            day=day, severity="info",
                            message=f"Licence raised to {licensed:g} TBu with a "
                                    f"key. Nothing was installed; the disks "
                                    f"allow up to {ceiling:g} TBu",
                        ))
            elif ev.action == "add-shelf":
                if tier is None:
                    log.append(LogEntry(
                        day=day, severity="info",
                        message=f"{appliance.name} has no capacity tiers in "
                                "this model: no shelf was ordered",
                    ))
                elif tier + len(shelves_due) >= len(tiers) - 1:
                    log.append(LogEntry(
                        day=day, severity="warning",
                        message="Shelf order refused: the appliance is already "
                                f"at its largest configuration "
                                f"({tiers[-1].label}, {tiers[-1].active_tbu:g} TBu)",
                    ))
                else:
                    lead = ev.value if ev.value is not None else lead_time
                    if not math.isfinite(lead):
                        lead = lead_time
                    lead_days = int(math.ceil(max(0.0, min(lead, 3650.0))))
                    shelves_due.append(day + lead_days)
                    shelves_due.sort()
                    log.append(LogEntry(
                        day=day, severity="info",
                        message=f"Shelf ordered: it arrives on day "
                                f"{day + lead_days} ({lead_days} days). Until "
                                f"then the disks hold {ceiling:g} TBu at most",
                    ))
                    # A shelf with no lead time is there for today's backup.
                    while shelves_due and shelves_due[0] <= day:
                        shelves_due.pop(0)
                        tier += 1
                        ceiling = tiers[tier].active_tbu
                        data_drives = tiers[tier].data_drives
                        planning_logged = False

        cf = local_compression(entropy)
        gc_reclaimed = 0.0
        todays_novel = 0.0
        todays_logical = 0.0
        todays_unique = 0.0      # logical TB that matched nothing stored
        todays_stranded = 0.0    # physical TB moved from the image to history
        stream_entropy = 0.0
        miss_rate = 0.0

        if day == 0:
            # Empty store — the state before the first backup.
            pass
        elif host_encrypted or day == 1 or rebaseline_due:
            # A backup in which nothing matches what is stored: the first
            # full, every host-encrypted backup (fresh session keys), and the
            # first clear backup after encryption is switched off.
            todays_logical = full
            todays_unique = full
            if day > 1:
                todays_stranded = image_clean_phys + image_enc_phys
                history.append(todays_stranded)
                history_logical.append(full)
                history_born.append(day - 1)
            if host_encrypted:
                image_clean_phys = 0.0
                image_enc_phys = full
                stream_entropy = enc_entropy
                rebaseline_due = True
            else:
                image_clean_phys = (1.0 - enc_fraction) * full / cf
                image_enc_phys = enc_fraction * full
                stream_entropy = (
                    (1.0 - enc_fraction) * entropy + enc_fraction * enc_entropy
                )
                if day > 1:
                    log.append(LogEntry(
                        day=day, severity="info",
                        message=f"Re-baseline in clear: {full:g} TB logical "
                                "matched nothing in the encrypted store",
                    ))
                rebaseline_due = False
            todays_novel = image_clean_phys + image_enc_phys
            if day == 1:
                log.append(LogEntry(day=day, severity="info",
                                    message=f"First full backup: {full:g} TB logical, "
                                            f"{todays_novel:.1f} TB stored"))
            segments = [[
                1.0, 1.0 - enc_fraction, enc_fraction,
                container_slots * full / todays_novel
                if todays_novel > 0 else container_slots,
            ]]
            chain_depth = 0
        else:
            todays_logical = full
            clean_frac = 1.0 - enc_fraction
            clean_logical = clean_frac * full
            clean_density = (
                image_clean_phys / clean_logical if clean_logical > 0 else 0.0
            )
            # Ransomware converts clean data to ciphertext; ordinary churn
            # rewrites other clean data, and can take no more than ransomware
            # left clean. A byte is charged to one or the other, never both,
            # so the day's changed data never exceeds the day's backup.
            newly = min(rw_rate, clean_frac)
            newly_logical = newly * full
            churn_frac = min(change * clean_frac, clean_frac - newly)
            churn_logical = churn_frac * full
            changed_frac = churn_frac + newly

            stranded = (churn_logical + newly_logical) * clean_density
            churn_novel = churn_logical / cf
            rw_novel = newly_logical * 1.0

            image_clean_phys = max(0.0, image_clean_phys + churn_novel - stranded)
            image_enc_phys += newly_logical
            enc_fraction += newly

            history.append(stranded)
            history_logical.append(churn_logical + newly_logical)
            history_born.append(day - 1)
            todays_stranded = stranded
            todays_novel = churn_novel + rw_novel
            changed_logical = churn_logical + newly_logical
            todays_unique = changed_logical
            stream_entropy = (
                (churn_logical * entropy + newly_logical * enc_entropy)
                / changed_logical
                if changed_logical > 0 else entropy
            )

            # The log: every clean region is rewritten today with the same
            # probability, so each segment's live clean part shrinks by it.
            hazard = changed_frac / clean_frac if clean_frac > 0 else 0.0
            keep = max(0.0, 1.0 - hazard)
            for seg in segments:
                seg[1] *= keep
            miss_rate, _dup = segment_miss_rate(
                ((seg[0], seg[1] + seg[2], seg[3]) for seg in segments),
                region_chunks,
            )
            if changed_frac > 0 and todays_novel > 0:
                segments.append([
                    changed_frac, churn_frac, newly,
                    container_slots * changed_logical / todays_novel,
                ])
            chain_depth += 1

        refused_today = 0
        clean_ran = policy is not None and is_clean_day(
            day, policy.clean_every_days, policy.clean_weekday,
        )
        if day >= 2 and policy is not None:
            # DCI-294. 1: the application expires what left the retention
            # window. A lock still standing refuses the delete.
            while len(history) > retention - 1:
                entry = [history_born.pop(0), history.pop(0), history_logical.pop(0)]
                if day - entry[0] < policy.lock_days:
                    held.append(entry)
                    refused_today += 1
                else:
                    reclaimable.append(entry)
            if refused_today and not lock_logged:
                lock_logged = True
                log.append(LogEntry(
                    day=day, severity="warning",
                    message=f"Retention Lock refused the delete of backup "
                            f"{int(held[0][0])}: it is {retention} days old "
                            f"and locked for {policy.lock_days}. The catalog "
                            "lists it as expired; the appliance still holds it",
                ))
            # 2: locks that have run out. The appliance does not delete the
            # file; it goes only if the delete is sent again.
            retrying = retry_active(policy, day)
            while held and day - held[0][0] >= policy.lock_days:
                (reclaimable if retrying else orphaned).append(held.pop(0))
            if orphaned and not orphan_logged:
                orphan_logged = True
                log.append(LogEntry(
                    day=day, severity="warning",
                    message=f"The lock on backup {int(orphaned[0][0])} has "
                            "ended and nobody sent its delete again: no "
                            "clean will reclaim it",
                ))
            if retrying and orphaned:
                if not retry_logged:
                    retry_logged = True
                    log.append(LogEntry(
                        day=day, severity="info",
                        message=f"Deletes re-sent for {len(orphaned)} "
                                "backups whose locks had ended: the next "
                                "clean can reclaim them",
                    ))
                reclaimable.extend(orphaned)
                orphaned = []
            # 3: the scheduled clean. Whole, as on the default path.
            if clean_ran:
                for entry in reclaimable:
                    gc_reclaimed += entry[1]
                reclaimable = []
            if gc_reclaimed > 0 and not gc_started:
                gc_started = True
                log.append(LogEntry(
                    day=day, severity="info",
                    message=(
                        f"Retention window full ({retention} generations) — "
                        "cleaning now reclaims expired chunks"
                        if policy.clean_every_days == 1 else
                        f"First clean with something to reclaim: "
                        f"{gc_reclaimed * (1.0 + ovh):.2f} TB of expired "
                        "backups, freed today and not on the days they expired"
                    ),
                ))
        elif day >= 2:
            # Cleaning: generations aging out of retention free their
            # stranded old versions.
            while len(history) > retention - 1:
                gc_reclaimed += history.pop(0)
                history_logical.pop(0)
                history_born.pop(0)
            if gc_reclaimed > 0 and not gc_started:
                gc_started = True
                log.append(LogEntry(
                    day=day, severity="info",
                    message=f"Retention window full ({retention} generations) — "
                            "cleaning now reclaims expired chunks",
                ))

        retained = min(day, retention)
        catalog_generations = retained
        # Backups whose delete was refused are still files on the appliance.
        retained += len(held) + len(orphaned)
        logical = retained * full
        reclaimable_phys = sum(e[1] for e in reclaimable)
        held_phys = sum(e[1] for e in held)
        orphaned_phys = sum(e[1] for e in orphaned)
        physical_data = (
            image_clean_phys + image_enc_phys + sum(history)
            + reclaimable_phys + held_phys + orphaned_phys
        )
        physical = physical_data * (1.0 + ovh)
        ratio = (logical / physical) if physical > 0 else 0.0
        capacity_used = 100.0 * physical / usable

        # The smoke alarm: entropy of what *changed* in today's stream.
        peak_entropy = max(peak_entropy, stream_entropy)
        alarm = day >= 1 and (
            stream_entropy >= base_entropy + alarm_delta
            or stream_entropy >= alarm_floor
        )
        if alarm and alarm_day < 0:
            alarm_day = day
            log.append(LogEntry(
                day=day, severity="critical",
                message=f"Entropy alarm: today's changed data reads "
                        f"{stream_entropy:.0f}% random (baseline "
                        f"{base_entropy:g}%) — encrypted-write pattern",
            ))

        if capacity_used >= C("capacity_warn_pct") and not warned_capacity:
            warned_capacity = True
            log.append(LogEntry(
                day=day, severity="warning",
                message=(
                    f"Store at {capacity_used:.0f}% of the {usable:g} TBu licence"
                    if licensed is not None else
                    f"Store at {capacity_used:.0f}% of {usable:g} TB usable"
                ),
            ))
        if capacity_used >= 100.0 and capacity_full_day < 0:
            capacity_full_day = day
            log.append(LogEntry(
                day=day, severity="critical",
                message=(
                    f"Store full at the {usable:g} TBu licence — in "
                    "production, backups now fail"
                    if licensed is not None else
                    "Store full — in production, backups now fail"
                ),
            ))

        # Capacity-side detection: physical vs the pre-disturbance trend.
        trend_tb = 0.0
        if disturbed_day >= 0:
            if day == disturbed_day:
                trend_anchor = physical
                # Slope over completed backups only: day 0 is the empty
                # store, and the first full is a step, not a trend.
                back = min(trend_window, max(0, len(trace) - 2))
                trend_slope = (
                    (physical - trace[-back].physical_tb) / back if back > 0 else 0.0
                )
            trend_tb = trend_anchor + trend_slope * (day - disturbed_day)
            if (
                capacity_notice_day < 0
                and day > disturbed_day
                and trend_tb > 0
                and physical > (1.0 + notice_margin) * trend_tb
            ):
                capacity_notice_day = day
                log.append(LogEntry(
                    day=day, severity="warning",
                    message=f"Capacity notice: physical {physical:.0f} TB is "
                            f"more than {100.0 * notice_margin:g}% above the "
                            f"pre-event trend ({trend_tb:.0f} TB)",
                ))

        # The planning line (DCI-052): growth that reaches the installed
        # disks sooner than a shelf can be delivered.
        if (
            ceiling is not None and tier is not None and not planning_logged
            and not shelves_due and day >= 3
        ):
            back = min(trend_window, day - 1)
            slope = (physical - trace[-back].physical_tb) / back
            if slope > 0 and physical < ceiling:
                days_left = (ceiling - physical) / slope
                if days_left <= lead_time:
                    planning_logged = True
                    by_day = day + int(math.ceil(days_left))
                    last = tier >= len(tiers) - 1
                    key = (
                        f"The licence can be raised to {ceiling:g} TBu today; "
                        "past that, "
                        if licensed is not None and licensed < ceiling else
                        f"The licence is already the full {ceiling:g} TBu, so "
                        "no key helps: "
                    )
                    log.append(LogEntry(
                        day=day, severity="warning",
                        message=(
                            f"Growing {slope:.2f} TB a day, the store reaches "
                            f"the installed disks' {ceiling:g} TBu around day "
                            f"{by_day}. " + key
                            + ("there is no larger configuration to order"
                               if last else
                               f"a shelf must arrive by day {by_day}")
                        ),
                    ))

        # The fingerprint index and the three ingest ceilings (DCI-053).
        image_logical = full if day >= 1 else 0.0
        # Chunks nothing has cleaned are still in the index (DCI-294).
        waiting_logical = (
            sum(e[2] for e in reclaimable) + sum(e[2] for e in held)
            + sum(e[2] for e in orphaned)
        )
        unique_chunks = (
            (image_logical + sum(history_logical) + waiting_logical)
            * 1e12 / chunk_bytes
        )
        index_gb = unique_chunks * entry_bytes / 1e9
        bits_per_chunk = vector_bits / unique_chunks if unique_chunks > 0 else 0.0
        fpr = bloom_fpr(bits_per_chunk, hashes) if unique_chunks > 0 else 0.0
        reads = 0.0
        disk_c: float | None = None
        write_c: float | None = None
        limit = "idle"
        rate = 0.0
        window_h = 0.0
        if todays_logical > 0:
            reads = io_per_chunk(todays_unique / todays_logical, fpr, miss_rate)
            disk_c, write_c, _cpu, limit, rate = ingest_ceilings(
                reads_per_chunk=reads,
                chunk_bytes=chunk_bytes,
                random_iops=data_drives * drive_iops,
                seq_write_bytes_per_s=data_drives * drive_write,
                novel_physical_per_logical=todays_novel / todays_logical,
                cpu_bytes_per_s=cpu_ceiling,
            )
            window_h = todays_logical * 1e12 / rate / 3600.0
            if limit == "disk" and last_limit != "disk":
                log.append(LogEntry(
                    day=day, severity="info",
                    message=f"Lookups now set the pace: {1000.0 * reads:.1f} "
                            "disk reads per 1,000 chunks, and the drives' "
                            f"random reads allow {rate / 1e9:.1f} GB/s",
                ))
            last_limit = limit
        peak_window = max(peak_window, window_h)

        # Restore (TI-091): read all of tonight's backup back. The log now
        # holds today's segment too, and every live chunk counts.
        restore_rate = 0.0
        restore_h = 0.0
        restore_disk: float | None = None
        per_read = 0.0
        if todays_logical > 0:
            containers_per_chunk, _live = segment_miss_rate(
                ((seg[0], seg[1] + seg[2], seg[3]) for seg in segments),
                region_chunks,
            )
            _loads, per_read, restore_disk, restore_rate = restore_ceiling(
                containers_per_chunk,
                chunk_bytes=chunk_bytes,
                container_bytes=container_bytes,
                data_drives=data_drives,
                random_iops=drive_iops,
                seq_read_bytes_per_s=drive_read,
                cpu_bytes_per_s=cpu_ceiling,
            )
            restore_h = todays_logical * 1e12 / restore_rate / 3600.0
        worst_restore = max(worst_restore, restore_h)
        logical_ingest = rate / 1e9
        ingest = logical_ingest * (todays_novel / todays_logical if todays_logical > 0 else 0.0)

        region_load = {
            "streams": 1.0 if day >= 1 else 0.0,
            "boost": round(
                min(1.0, todays_novel / todays_logical) if todays_logical > 0 else 0.0, 3,
            ),
            "chunker": 1.0 if day >= 1 else 0.0,
            # Share of the drives' random reads the lookups are using.
            "index": round(min(1.0, rate / disk_c), 3) if disk_c else 0.0,
            "store": round(min(1.0, capacity_used / 100.0), 3),
            "cleaner": 1.0 if gc_reclaimed > 0 else 0.0,
        }

        trace.append(SimState(
            day=day,
            generations_retained=retained,
            logical_tb=round(logical, 3),
            physical_tb=round(physical, 3),
            dedupe_ratio=round(ratio, 2),
            todays_logical_tb=round(todays_logical, 3),
            todays_novel_physical_tb=round(todays_novel, 4),
            gc_reclaimed_tb=round(gc_reclaimed, 4),
            todays_unique_logical_tb=round(todays_unique, 4),
            todays_stranded_tb=round(todays_stranded, 4),
            capacity_used_pct=round(capacity_used, 2),
            licensed_tbu=licensed,
            installed_ceiling_tbu=ceiling,
            ceiling_used_pct=(
                round(100.0 * physical / ceiling, 2) if ceiling is not None else None
            ),
            capacity_trend_tb=round(trend_tb, 3),
            capacity_noticed=capacity_notice_day >= 0,
            stream_entropy_pct=round(stream_entropy, 1),
            entropy_alarm=alarm,
            host_encrypted=host_encrypted,
            ransomware_active=rw_rate > 0,
            encrypted_fraction_pct=round(100.0 * enc_fraction, 2),
            unique_chunks_m=round(unique_chunks / 1e6, 1),
            index_gb=round(index_gb, 2),
            chain_depth=chain_depth,
            lpc_miss_rate=round(miss_rate, 6),
            filter_bits_per_chunk=round(min(bits_per_chunk, 1e6), 2),
            filter_fpr=round(fpr, 6),
            io_per_chunk=round(reads, 6),
            disk_ceiling_gbps=_gbps(disk_c),
            write_ceiling_gbps=_gbps(write_c),
            cpu_ceiling_gbps=round(cpu_ceiling / 1e9, 3),
            ingest_limit=limit,
            ingest_gbps=round(ingest, 3),
            logical_ingest_gbps=round(logical_ingest, 3),
            backup_window_hours=round(window_h, 3),
            restore_gbps=round(restore_rate / 1e9, 3),
            restore_hours=round(restore_h, 3),
            restore_disk_gbps=_gbps(restore_disk),
            restore_mb_per_read=round(per_read / 1e6, 3),
            region_load=region_load,
        ))

        if policy is not None:
            space_alert = capacity_used >= SPACE_ALERT_PCT
            if space_alert and not space_alerted:
                space_alerted = True
                log.append(LogEntry(
                    day=day, severity="warning",
                    message=f"Space alert: the store is at "
                            f"{capacity_used:.1f}% of {usable:g} TB, past the "
                            f"{SPACE_ALERT_PCT:g}% warning threshold. The "
                            f"catalog lists {catalog_generations} backups; "
                            f"the appliance holds {retained}",
                ))
            ledger.append(CleanDay(
                day=day,
                live_tb=round(
                    (image_clean_phys + image_enc_phys + sum(history)) * (1.0 + ovh), 4,
                ),
                reclaimable_tb=round(reclaimable_phys * (1.0 + ovh), 4),
                held_by_lock_tb=round(held_phys * (1.0 + ovh), 4),
                orphaned_by_lock_tb=round(orphaned_phys * (1.0 + ovh), 4),
                reclaimed_tb=round(gc_reclaimed * (1.0 + ovh), 4),
                clean_ran=clean_ran,
                next_clean_in_days=next_clean_in_days(
                    day, policy.clean_every_days, policy.clean_weekday,
                ),
                catalog_generations=catalog_generations,
                appliance_generations=retained,
                deletes_refused=refused_today,
                held_generations=len(held),
                orphaned_generations=len(orphaned),
                space_alert=space_alert,
            ))

    last = trace[-1]
    summary = Summary(
        final_ratio=last.dedupe_ratio,
        final_logical_tb=last.logical_tb,
        final_physical_tb=last.physical_tb,
        peak_stream_entropy_pct=round(peak_entropy, 1),
        alarm_day=alarm_day,
        capacity_full_day=capacity_full_day,
        capacity_notice_day=capacity_notice_day,
        final_capacity_used_pct=last.capacity_used_pct,
        peak_backup_window_hours=round(peak_window, 3),
        worst_restore_hours=round(worst_restore, 3),
        summary_vector_gb=round(vector_bits / 8e9, 2),
        lpc_containers=round(lpc_containers, 0),
    )
    return trace, log, summary, ledger
