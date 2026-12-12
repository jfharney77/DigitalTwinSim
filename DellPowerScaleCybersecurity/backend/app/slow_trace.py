"""The same incident, run slowly enough that nothing fires (DCI-228).

Pure, like ``engine.py``: it turns the arithmetic in ``slow.py`` into the
twin's own ``IncidentState`` steps and a report. The fast incident is not
touched. Under every detector the attacker writes at the fastest rate that
detector lets pass, so no event ever opens: nobody is denied (bystanders
included, so the hero counter stays 0), no protective snapshot is taken, and
the vault's scheduled copy runs with the damaged files in it.
"""

from __future__ import annotations

from . import slow
from .engine import (
    AUDIT,
    DETECTOR,
    ENCRYPT_FILES_PER_SECOND,
    GAP,
    T,
    T_FIRST_ENCRYPTED,
    USERS,
    VAULT,
    _lit,
)
from .leveling import L
from .models import (
    DetectorOption,
    IncidentState,
    OwnerProfile,
    SlowReport,
    TraceImplied,
    WindowRow,
)

#: Seconds in one day.
DAY_S = 86_400

_NAMES = {
    "rate": "One rate threshold",
    "by-period": "Rate, with a night threshold",
    "daily-total": "Night threshold and a daily total",
}


def _summary(detector: str) -> str:
    if detector == "rate":
        return L(
            novice=(
                "One limit on how many files an account may change in any "
                "hour, the same by day and by night. It has to be set high "
                "enough that the owner's rare big copies do not trip it."
            ),
            standard=(
                "One one-hour threshold for all hours, set by the owner's "
                "rare copy bursts."
            ),
            expert="Single 1 h sliding threshold, burst-tail bound.",
        )
    if detector == "by-period":
        return L(
            novice=(
                "A second, much lower limit is used at night, when the owner "
                "is away and changes almost nothing."
            ),
            standard=(
                "A second threshold set from night behaviour replaces the day "
                "one outside working hours."
            ),
            expert="Per-period thresholds; night set from night background.",
        )
    return L(
        novice=(
            "On top of the night limit, one more counts everything the "
            "account changed over the whole working day. It can only go off "
            "once the day's allowance is used up, so it reports late."
        ),
        standard=(
            "The night threshold plus a count over the whole working day. The "
            "total trips only once the day's count is used up, so it reports "
            "late in the day."
        ),
        expert="Night threshold plus a daily cumulative count; late detection.",
    )


def _notes() -> list[str]:
    return [
        L(
            novice=(
                "Every figure about the owner is a guess you can change. "
                "Real detectors also look at file names, file types and trap "
                "files. This only counts changes."
            ),
            standard=(
                "A counts-only model of the threshold this twin describes, "
                "not of Dell's or Superna's detector. Real detectors also use "
                "rename patterns, file types and decoy files. Every activity "
                "figure is an estimate."
            ),
            expert="Counts only; not Dell's or Superna's logic. Inputs estimated.",
        ),
        L(
            novice=(
                "A big copy is treated as landing all at once inside one "
                "window. That makes the short windows look worse than they "
                "would be if copies took time."
            ),
            standard=(
                "One modifying write is one file and one event, and a copy "
                "burst lands inside one window. That raises the threshold a "
                "short window needs."
            ),
            expert="1 write = 1 event; bursts instantaneous (pessimistic for short W).",
        ),
        L(
            novice=(
                "Each limit is allowed its own one false alarm a year, so "
                "running three limits can mean up to three a year. The "
                "attacker accepts a one in twenty chance of being caught by "
                "each."
            ),
            standard=(
                "Each threshold spends its own budget of one false lockout a "
                "year, so three thresholds cost up to three. The attacker "
                "accepts 5 % a day of being seen by each."
            ),
            expert="Budgets and 5 % attacker risk are per threshold, not joint.",
        ),
    ]


def report(profile: OwnerProfile | None = None) -> SlowReport:
    wire = profile or OwnerProfile()
    p = slow.ActivityProfile(**wire.model_dump())
    budget = slow.DEFAULT_BUDGET
    detectors = []
    for d in slow.DETECTORS:
        night, day = slow.files_per_day(p, d)
        detectors.append(
            DetectorOption(
                id=d,
                name=_NAMES[d],
                summary=_summary(d),
                night_files=night,
                day_files=day,
                files_per_day=night + day,
                days_to_reach=slow.days_to_reach(slow.REACH_FILES, night, day),
                false_lockouts_per_year_budget=int(
                    slow.THRESHOLDS_RUN[d] * budget.false_lockouts_per_year
                ),
            )
        )
    theta_day, extra = slow.daily_total(p)
    night = slow.night_for(p)
    implied = slow.trace_implied(p, ENCRYPT_FILES_PER_SECOND, T["signal"] - T_FIRST_ENCRYPTED)
    return SlowReport(
        profile=wire,
        calibrated=slow.is_calibrated(p),
        seed=slow.SEED,
        days=slow.CALIBRATION_DAYS,
        reach_files=slow.REACH_FILES,
        windows=[WindowRow(**row) for row in slow.window_rows(p)],
        night_threshold=night.threshold,
        night_files=int(night.night_allowance * p.night_s / slow.HOUR),
        daily_threshold=theta_day,
        daily_extra_files=extra,
        detectors=detectors,
        trace_implied=TraceImplied(**implied, working_days=budget.working_days),
        notes=_notes(),
    )


def _state(step: int, phase: str, label: str, description: str, files: int,
           seconds: int, *extra: str, vault_open: bool = False) -> IncidentState:
    return IncidentState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=_lit(phase, *extra),
        denied_users=[],
        users_total=len(USERS),
        users_with_access=len(USERS),
        unaffected_users_interrupted=0,
        cluster_serving=True,
        severity="none",
        event_open=False,
        files_encrypted=files,
        protective_snapshots=0,
        files_restored_from_event_snapshot=0,
        files_restored_from_scheduled_snapshot=0,
        files_awaiting_restore=files,
        vault_replication_held=False,
        vault_link_open=vault_open,
        elapsed_seconds=seconds,
        cycle_cost=2,
    )


def simulate_slow(detector: str = "daily-total") -> list[IncidentState]:
    """The slow attack under one detector, for the default owner."""
    p = slow.DEFAULT_PROFILE
    night, day = slow.files_per_day(p, detector)
    per_day = night + day
    total_days = slow.days_to_reach(slow.REACH_FILES, night, day)
    reach = slow.REACH_FILES
    half = max(2, total_days // 2)
    night_s = int(p.night_s)

    def after(days: int) -> int:
        return min(reach, per_day * days)

    watch = (AUDIT, DETECTOR)
    return [
        _state(
            0, "steady", "The same cluster, before a patient attack",
            L(
                novice=(
                    "The same six accounts and the same watching software. "
                    "This time the attacker knows how the software counts and "
                    "is in no hurry."
                ),
                standard=(
                    "The same estate as the fast incident. This attacker "
                    "writes at the fastest rate the chosen detector lets pass."
                ),
                expert="Same estate; attacker paced to the threshold.",
            ),
            0, 0, *watch,
        ),
        _state(
            1, "intrusion", "A stolen account signs in and waits",
            L(
                novice="Finance B's password is stolen. The program signs in and waits for the evening.",
                standard="Finance B's credential is stolen. The session is valid and the pace is chosen in advance.",
                expert="Valid session; rate preselected.",
            ),
            0, T["intrusion"], *watch,
        ),
        _state(
            2, "encrypt", "The first night: files change and no event opens",
            L(
                novice=(
                    f"Overnight the program scrambles {night:,} files, "
                    "never enough in any one hour to set off the alarm. "
                    "These numbers rest on guesses about how the real "
                    "owner works."
                ),
                standard=(
                    f"One night: {night:,} files encrypted under this "
                    f"detector ({_NAMES[detector].lower()}). No event, so no "
                    "snapshot and no lockout. The owner's activity behind the "
                    "threshold is an estimate."
                ),
                expert=f"Night one: {night:,} files, no event (estimate).",
            ),
            night, night_s, *watch,
        ),
        _state(
            3, "encrypt", "The first working day: hidden in the owner's own noise",
            L(
                novice=(
                    f"In working hours the program adds {day:,} more on top "
                    f"of the owner's own work, {per_day:,} files in a day and "
                    "a night. The watching software sees a busy account and "
                    "nothing more."
                ),
                standard=(
                    f"By day the attacker adds {day:,} files to the owner's "
                    f"own writes: {per_day:,} a day in all, at a 5 % daily "
                    "chance per threshold of being seen."
                ),
                expert=f"Day one: +{day:,}; {per_day:,}/day.",
            ),
            after(1), DAY_S, *watch,
        ),
        _state(
            4, "encrypt", "Halfway through the account's reach",
            L(
                novice=(
                    f"After {half} days about half of what this account can "
                    "open is scrambled. Nobody has been blocked, and no "
                    "safety copy has been taken."
                ),
                standard=(
                    f"Day {half}: {after(half):,} of an estimated "
                    f"{reach:,} files. No protective snapshot exists, since "
                    "only an event takes one."
                ),
                expert=f"Day {half}: {after(half):,}/{reach:,}; no event snapshots.",
            ),
            after(half), half * DAY_S, *watch,
        ),
        _state(
            5, "encrypt", "Everything the account can reach is encrypted",
            L(
                novice=(
                    f"After {total_days} days every file this account can "
                    f"open, {reach:,} in this estimate, has been scrambled. "
                    "Getting them back depends on how far the ordinary "
                    "snapshots go back."
                ),
                standard=(
                    f"Day {total_days}: all {reach:,} files (estimate). "
                    "Recovery now rests on the scheduled snapshots and their "
                    "retention, which the suite does not set."
                ),
                expert=f"Day {total_days}: reach exhausted, {reach:,} files.",
            ),
            reach, total_days * DAY_S, *watch,
        ),
        _state(
            6, "vaultsync", "The vault takes its copy, damage included",
            L(
                novice=(
                    "No alarm was ever raised, so the backup system kept "
                    "taking its copies on schedule, scrambled files and all. "
                    "The gate only asks whether an alarm is open."
                ),
                standard=(
                    "No event was ever open, so the air gap opened on "
                    "schedule and the encrypted files crossed. The gate is "
                    "behavioural: it cannot tell a quiet attack from none."
                ),
                expert="No event: vault syncs encrypted data. Behavioural gate.",
            ),
            reach, total_days * DAY_S + 3600, DETECTOR, GAP, VAULT, vault_open=True,
        ),
    ]
