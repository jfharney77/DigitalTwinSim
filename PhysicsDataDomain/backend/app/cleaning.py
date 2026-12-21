"""The cleaner's schedule and Retention Lock (DCI-294): models and arithmetic.

The engine's default path reclaims an expired generation's space on the day
it leaves the retention window. A real appliance does not: a deleted file's
space comes back only when the scheduled clean runs, and a Retention Lock
refuses the backup application's delete while the lock stands. This module
holds the opt-in policy for those two rules, the per-day ledger row the
engine fills in when a policy is given, and the closed forms the tests pin
the engine against.

Pure module: no FastAPI, no IO, no clock, no randomness. Nothing here reads
an appliance or a scenario, so the arithmetic can be reused on its own:

* ``expired_per_day_tb``   the space one day's expiry frees, steady estate
* ``sawtooth_peak_tb``     the fullest day between two cleans
* ``lock_overhang_tb``     extra space held while locks outlive retention
* ``days_to_fill``         days until a leak of d a day reaches a target
* ``is_clean_day`` / ``next_clean_in_days``   the schedule itself

What is sourced and what is assumed is listed in ``cleaning_presets.py``
(``SOURCES`` and ``ASSUMPTIONS``), and served with every answer.
"""

from __future__ import annotations

import math
from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel

from .models import LogEntry, Scenario, SimState, Summary, Validation

# Dell's default warning threshold for the space-usage alert. See
# cleaning_presets.SOURCES: read from a search summary of Dell KB 000068028
# on 2026-12-19, the page itself returned 403. The threshold is configurable.
SPACE_ALERT_PCT = 90.0


# --- The policy ------------------------------------------------------------

class CleanPolicy(CamelModel):
    """How space comes back. The defaults are the engine's own behaviour:
    a clean every day and no lock, which reproduces the default trace."""

    clean_every_days: int = Field(
        1, ge=1, le=28, description="Days between cleans; 1 is the engine's daily clean",
    )
    clean_weekday: int = Field(
        0, ge=0, le=6, description="Day of the cycle the clean runs on",
    )
    lock_days: int = Field(
        0, ge=0, le=3650, description="Retention Lock on each backup; 0 is none",
    )
    # Whether the backup application sends a refused delete again once the
    # lock has ended. This is a property of the application and its policy,
    # not of the appliance, and it is this model's assumption either way.
    delete_retry: Literal["never", "daily"] = "never"
    # The day someone starts re-sending the refused deletes (the spec's
    # ``retry-deletes`` event). From that day on the run behaves as "daily".
    retry_from_day: int | None = Field(None, ge=0, le=3650)


class CleanScenario(Scenario):
    """A ``Scenario`` plus the cleaning policy: the body of
    ``POST /api/cleaning/simulate``."""

    cleaning: CleanPolicy = CleanPolicy()


# --- The ledger --------------------------------------------------------------

class CleanDay(CamelModel):
    """One day of the space ledger, in physical TB with metadata overhead,
    so the four buckets add up to the trace's ``physical_tb``:

        physical = live + reclaimable + held_by_lock + orphaned_by_lock
    """

    day: int
    live_tb: float               # image plus generations still in retention
    reclaimable_tb: float        # deleted by the application, not yet cleaned
    held_by_lock_tb: float       # delete refused, lock still standing
    orphaned_by_lock_tb: float   # lock ended, nobody sent the delete again
    reclaimed_tb: float          # what today's clean freed (0 on other days)
    clean_ran: bool
    next_clean_in_days: int      # 0 on a clean day
    catalog_generations: int     # backups the application still lists
    appliance_generations: int   # backup files the appliance still holds
    deletes_refused: int         # deletes the lock refused today
    held_generations: int = 0
    orphaned_generations: int = 0
    space_alert: bool            # at or above SPACE_ALERT_PCT of usable
    # The same estate on the engine's default path (clean every day, no
    # lock) on this day: the line the buckets are read against.
    daily_clean_tb: float = 0.0


class CleanSummary(CamelModel):
    """The run against the closed forms. ``steady_tb`` and
    ``expired_per_day_tb`` are measured on the default-path run's last day;
    the three closed-form figures are computed from them and hold on an
    estate that has reached steady state with no events."""

    steady_tb: float
    expired_per_day_tb: float
    peak_physical_tb: float
    peak_day: int
    space_alert_pct: float
    space_alert_day: int           # -1 if the alert never fired
    final_orphaned_generations: int
    final_held_generations: int
    closed_form_sawtooth_peak_tb: float
    closed_form_lock_overhang_tb: float
    # Days of leak from steady state to the alert; None when nothing leaks.
    closed_form_days_to_alert: float | None = None
    closed_form_alert_day: float | None = None


class CleanResponse(CamelModel):
    validations: list[Validation]
    trace: list[SimState]
    log: list[LogEntry]
    summary: Summary
    ledger: list[CleanDay]
    cleaning: CleanSummary


# --- The schedule ------------------------------------------------------------

def is_clean_day(day: int, every: int, cycle_day: int = 0) -> bool:
    """True when the scheduled clean runs on ``day``. ``every`` = 1 is every
    day; 7 with ``cycle_day`` 2 is days 2, 9, 16, ..."""
    return day % every == cycle_day % every


def next_clean_in_days(day: int, every: int, cycle_day: int = 0) -> int:
    """Days from ``day`` to the next scheduled clean; 0 on a clean day."""
    return (cycle_day - day) % every


def retry_active(policy: CleanPolicy, day: int) -> bool:
    """Whether refused deletes are being sent again on ``day``."""
    if policy.delete_retry == "daily":
        return True
    return policy.retry_from_day is not None and day >= policy.retry_from_day


# --- Closed forms (reusable; plain floats in, plain floats out) --------------

def expired_per_day_tb(first_full_physical_tb: float, change_fraction: float) -> float:
    """Space one day's expiry frees on a steady estate with no events: the
    old versions one day's change strands, ``first full x change rate``.
    Give the first full with overhead to get the answer with overhead."""
    return first_full_physical_tb * change_fraction


def sawtooth_peak_tb(steady_tb: float, per_day_tb: float, every: int) -> float:
    """Fullest end-of-day figure when the clean runs every ``every`` days
    and each day's expiry is recorded before that day's clean: the day
    before a clean holds ``every - 1`` days of expired data."""
    return steady_tb + per_day_tb * (every - 1)


def lock_overhang_tb(per_day_tb: float, retention_days: int, lock_days: int) -> float:
    """Extra space held, at steady state, when each backup is locked for
    longer than it is retained and the deletes are sent again after the
    lock: ``lock - retention`` days of expired data. 0 when the lock is
    not longer than retention."""
    return per_day_tb * max(0, lock_days - retention_days)


def days_to_fill(steady_tb: float, per_day_tb: float, target_tb: float) -> float | None:
    """Days for a leak of ``per_day_tb`` a day to take the store from
    ``steady_tb`` to ``target_tb``. None when nothing leaks; 0 when the
    store is already there."""
    if target_tb <= steady_tb:
        return 0.0
    if per_day_tb <= 0:
        return None
    return (target_tb - steady_tb) / per_day_tb


def leak_alert_day(
    steady_tb: float, per_day_tb: float, target_tb: float, retention_days: int,
) -> float | None:
    """The day a never-retried lock reaches ``target_tb``. The leak starts
    the day the first delete is refused (day ``retention + 1``, when
    physical is ``steady + d``), not the day the first lock ends: a held
    backup and an orphaned one take the same space."""
    days = days_to_fill(steady_tb, per_day_tb, target_tb)
    if days is None:
        return None
    return retention_days + math.ceil(days - 1e-9)


# --- Validation ---------------------------------------------------------------

def validate_cleaning(scenario: Scenario, policy: CleanPolicy) -> list[Validation]:
    """Planning findings for the policy; warn, never block."""
    out: list[Validation] = []
    retention = scenario.schedule.retention_days
    if policy.lock_days > retention:
        gap = policy.lock_days - retention
        if policy.delete_retry == "daily":
            out.append(Validation(
                rule_id="lock-outlives-retention", level="warning",
                message=(
                    f"The {policy.lock_days}-day lock is {gap} days longer "
                    f"than the {retention}-day retention: every backup is "
                    f"kept {gap} days past its expiry, and that space is "
                    "part of the plan."
                ),
                source="this model's ledger; lock behaviour per Dell KB 000079803",
            ))
        else:
            when = (
                f" until day {policy.retry_from_day}"
                if policy.retry_from_day is not None else ""
            )
            out.append(Validation(
                rule_id="lock-outlives-retention", level="warning",
                message=(
                    f"The {policy.lock_days}-day lock is longer than the "
                    f"{retention}-day retention and refused deletes are "
                    f"not sent again{when}: every expired backup stays on "
                    "the appliance and nothing reclaims it."
                ),
                source="this model's ledger; lock behaviour per Dell KB "
                       "000079803. Whether an application re-sends a "
                       "refused delete is product-specific (assumption).",
            ))
    else:
        out.append(Validation(
            rule_id="lock-outlives-retention", level="ok",
            message=(
                "No lock outlives retention: every delete is accepted."
                if policy.lock_days else "No Retention Lock."
            ),
            source="this model's ledger",
        ))
    if policy.clean_every_days == 1:
        out.append(Validation(
            rule_id="clean-interval", level="warning",
            message=(
                "Cleaning every day is the engine's simplification. Dell's "
                "default is one clean a week, and this model does not "
                "charge the fragmentation a daily clean costs."
            ),
            source="Dell KB 000012089 (default weekly, Tuesday 06:00)",
        ))
    else:
        out.append(Validation(
            rule_id="clean-interval", level="ok",
            message=(
                f"A clean every {policy.clean_every_days} days: expired "
                f"backups wait up to {policy.clean_every_days - 1} days "
                "for their space to come back."
            ),
            source="this model's ledger",
        ))
    return out


# --- The run against the closed forms -----------------------------------------

def clean_summary(
    trace: list[SimState],
    ledger: list[CleanDay],
    baseline_trace: list[SimState],
    baseline: list[CleanDay],
    policy: CleanPolicy,
    retention_days: int,
    usable_tb: float,
) -> CleanSummary:
    """Fill each ledger row's ``daily_clean_tb`` from the same scenario's run
    under the default policy (its trace and its ledger) and set the run beside the closed
    forms. ``baseline``'s last day supplies the steady footprint and the
    day's expiry, so the closed forms describe an estate that has settled."""
    for row, ref in zip(ledger, baseline_trace):
        row.daily_clean_tb = ref.physical_tb
    steady = baseline_trace[-1].physical_tb
    per_day = baseline[-1].reclaimed_tb
    target = SPACE_ALERT_PCT / 100.0 * usable_tb
    leaks = policy.lock_days > retention_days and policy.delete_retry == "never"
    peak = max(trace, key=lambda s: s.physical_tb)
    days = days_to_fill(steady, per_day, target) if leaks else None
    return CleanSummary(
        steady_tb=steady,
        expired_per_day_tb=per_day,
        peak_physical_tb=peak.physical_tb,
        peak_day=peak.day,
        space_alert_pct=SPACE_ALERT_PCT,
        space_alert_day=next((r.day for r in ledger if r.space_alert), -1),
        final_orphaned_generations=ledger[-1].orphaned_generations,
        final_held_generations=ledger[-1].held_generations,
        closed_form_sawtooth_peak_tb=round(
            sawtooth_peak_tb(steady, per_day, policy.clean_every_days), 3,
        ),
        closed_form_lock_overhang_tb=round(
            lock_overhang_tb(per_day, retention_days, policy.lock_days), 3,
        ),
        closed_form_days_to_alert=None if days is None else round(days, 1),
        closed_form_alert_day=(
            leak_alert_day(steady, per_day, target, retention_days) if leaks else None
        ),
    )
