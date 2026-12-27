"""``snapshot-flood``: a retention counted in copies, spent by the attacker.

A third failure trace over the same ``DetectState``; same purity rule as the
engine (no FastAPI, no IO, no timers, nothing random).

The array in this twin keeps the last seven scheduled snapshots. Somebody
holding a storage administrator's credential does not have to delete one: with
the volume already encrypted, they change the schedule from daily to every ten
minutes and leave the count at seven. Each new copy of the encrypted volume
recycles the oldest, and the oldest ones are the clean ones. Seven copies
later there is no clean copy, seventy minutes after the first.

What is documented and what is not (read 2026-12-12; see the README):

- PowerMax snapshot policies can retain by a maximum count; the interval can
  be changed on an active policy and can be as short as ten minutes; creating
  and modifying policies takes StorageAdmin rights when role-based access
  control is in use. Secure Snaps
  may only be terminated after they expire or by customer-authorized Dell
  Support.
- PowerStore expires snapshots by date, not by count, so **this trace is not
  PowerStore behaviour**. An on-demand snapshot there carries its own
  retention and, short of the per-resource maximum, pushes nothing out.
- That is also why the flood here is the schedule's own copies and not
  on-demand ones: neither document says an on-demand snapshot evicts a
  scheduled one.
- Assumption: copies taken after the interval change count against the same
  maximum as those taken before, and the one recycled is the oldest (the
  count rule implies it; the page does not say it in those words).
- Assumption: with the lock on, the array keeps a locked copy past the count.
  Dell says that of persistent policy snapshots; it was not found stated for
  Secure Snaps.

Intervals, hours and counts are illustrative.
"""

from __future__ import annotations

from .anatomy import TOTAL_SNAPSHOTS
from .leveling import L
from .models import DetectState, ScenarioInfo, SourceLink

SNAPSHOT_FLOOD = "snapshot-flood"

SCHEDULE_MINUTES = 24 * 60
FLOOD_MINUTES = 10
FLOOD_TOTAL_MINUTES = FLOOD_MINUTES * TOTAL_SNAPSHOTS
#: Copies taken by the first flood step.
_FIRST_WAVE = 4
#: The vault's newest clean copy was synced a day before the trace begins.
_VAULT_COPY_TAKEN_AT_HOURS = -24

_SNAPSHOTS = [f"snap-{i}" for i in range(1, TOTAL_SNAPSHOTS + 1)]
_ROW = ["array", *_SNAPSHOTS]


def simulate_snapshot_flood(locked: bool = False) -> list[DetectState]:
    """The incident; ``locked`` holds the seven clean copies until a date."""

    def state(step: int, phase: str, label: str, description: str, hours: int,
              taken: int, corrupted: int, *, expired: int = 0,
              interval: int = SCHEDULE_MINUTES, **extra) -> DetectState:
        return DetectState(
            step=step,
            phase=phase,
            label=label,
            description=description,
            elapsed_hours=hours,
            snapshots_taken=taken,
            snapshots_expired=expired,
            snapshots_corrupted=corrupted,
            content_confidence_percent=extra.pop("confidence", 0),
            active_regions=extra.pop("active", _ROW),
            snapshot_interval_minutes=interval,
            locked_copies=TOTAL_SNAPSHOTS if locked else None,
            **extra,
        )

    clean = state(
        0, "clean", "Seven daily copies, kept by count",
        L(
            novice=(
                "The storage system takes a copy of the data, called a "
                "snapshot, once a day, and keeps the newest seven. Note how "
                "that rule is written. It does not say 'keep each copy for a "
                "week'. It says 'keep seven copies'. As long as one is taken "
                "a day, the two mean the same thing. "
                + ("Here the copies are also locked: none of them can be "
                   "removed before its date, whatever anyone asks."
                   if locked else
                   "Nothing stops a copy being removed when an eighth arrives.")
            ),
            standard=(
                "A snapshot policy takes one copy a day and retains a maximum "
                "of seven, so the eighth recycles the first. PowerMax "
                "snapshot policies can be set this way. PowerStore instead "
                "gives each snapshot an expiry date, so this incident is not "
                "shown as PowerStore behaviour. "
                + ("These seven are also locked (Secure Snaps on PowerMax, "
                   "Secure Snapshot on PowerStore): no role can end one "
                   "before its expiry. Seven days is illustrative."
                   if locked else
                   "None of the seven is locked. Seven copies and a daily "
                   "interval are illustrative.")
            ),
            expert=(
                "Count-based retention, keep 7, daily (illustrative). "
                + ("Secure snapshots: expiry is the only exit."
                   if locked else "Unlocked; recycle on the 8th.")
            ),
        ),
        0, TOTAL_SNAPSHOTS, 0,
    )
    adminuse = state(
        1, "adminuse", "A stolen storage administrator's password",
        L(
            novice=(
                "The attacker signs in to the storage system with a stolen "
                "password belonging to someone who manages it. That job "
                "includes changing how often copies are taken. Nothing has "
                "been deleted or changed yet, and a sign-in by a real account "
                "looks ordinary."
            ),
            standard=(
                "The attacker holds a storage credential. On PowerMax, "
                "creating and modifying snapshot policies takes StorageAdmin "
                "rights where role-based access control is in use. The same "
                "credential could delete unlocked snapshots outright; "
                "changing the schedule deletes nothing by hand, and the "
                "array does the deleting itself."
            ),
            expert=(
                "Stolen StorageAdmin credential: enough to edit the snapshot "
                "policy. No snapshot deleted by hand."
            ),
        ),
        2, TOTAL_SNAPSHOTS, 0, cycle_cost=2,
    )
    encrypt = state(
        2, "encrypt", "The volume is encrypted between two daily copies",
        L(
            novice=(
                "The attacker scrambles the files on the live data, keeping "
                "the names the same. The next daily copy is not due for some "
                "hours, so for now none of the seven saved copies contains "
                "the damage. All seven are still good."
            ),
            standard=(
                "Encryption runs on the production volume, extensions "
                "preserved, after the newest scheduled copy and before the "
                "next. The volume is corrupted and no snapshot holds it yet: "
                "seven of seven are clean, and metadata alerts are zero in "
                "this model."
            ),
            expert=(
                "Volume encrypted inside one interval; 0/7 copies affected; "
                "alerts 0 (assumed evasion)."
            ),
        ),
        19, TOTAL_SNAPSHOTS, 0, active=["array"], cycle_cost=2,
    )

    def flood(step: int, hours: int, new: int, label: str, text: str) -> DetectState:
        return state(
            step, "flood", label, text, hours, TOTAL_SNAPSHOTS + new, new,
            expired=0 if locked else new, interval=FLOOD_MINUTES, cycle_cost=2,
        )

    wave = flood(
        3, 20, _FIRST_WAVE,
        "The schedule is cut to ten minutes and locked copies stay"
        if locked else "The schedule is cut to ten minutes and clean copies fall off",
        L(
            novice=(
                "The attacker changes one setting: take a copy every ten "
                "minutes instead of once a day. The number to keep stays at "
                "seven. Four new copies have been taken, each of the "
                "scrambled data. "
                + ("The array wants to drop the four oldest to make room. "
                   "They are locked, so it cannot, and it now holds eleven "
                   "copies."
                   if locked else
                   "To make room, the four oldest copies were removed, and "
                   "those were good ones. Three good copies are left.")
            ),
            standard=(
                "The policy interval is changed from daily to ten minutes "
                "with the count left at seven. Dell documents that an active "
                "PowerMax policy can be modified, and ten minutes is its "
                "shortest interval. Four copies of the encrypted volume "
                "exist. "
                + ("The count rule would recycle the four oldest, which are "
                   "locked, so the eviction is refused and eleven are held. "
                   "Keeping them past the count is an assumption here."
                   if locked else
                   "Each one recycled the oldest retained copy, so four clean "
                   "snapshots are gone and three remain.")
            ),
            expert=(
                "Interval 1440 to 10 min, count 7. +4 dirty copies; "
                + ("eviction refused, 11 held (assumption)."
                   if locked else "4 clean recycled, 3 remain.")
            ),
        ),
    )
    total = flood(
        4, 21, TOTAL_SNAPSHOTS,
        "Seventy minutes on: fourteen copies, seven still clean"
        if locked else "Seventy minutes on: seven copies, all encrypted",
        L(
            novice=(
                "Seven new copies in seventy minutes. "
                + ("The seven good ones are still there because they are "
                   "locked, beside seven bad ones. "
                   if locked else
                   "Every good copy has been pushed out. The array still "
                   "holds seven copies and every one is of scrambled data. "
                   "The attacker who waits out a seven-day window needs more "
                   "than a week for this. ")
                + "The alarms watching the files have raised nothing. A run "
                "of extra snapshots and a changed schedule would show in the "
                "storage system's own activity log, if somebody is reading it. "
                "This twin does not claim Cyber Detect watches that log."
            ),
            standard=(
                f"{FLOOD_TOTAL_MINUTES} minutes after the edit, seven copies "
                "of the encrypted volume exist. "
                + ("The seven locked clean ones are still held, so the array "
                   "has fourteen. "
                   if locked else
                   "All seven retained snapshots are corrupted and seven clean "
                   "ones have been recycled, in less than one of the old daily "
                   "intervals. ")
                + "Metadata alerts stay at zero. A policy edit and a burst of "
                "snapshots are things an audit log could show; this twin does "
                "not claim Cyber Detect watches it."
            ),
            expert=(
                f"T+{FLOOD_TOTAL_MINUTES} min: "
                + ("14 held, 7 locked clean." if locked else
                   "7/7 retained dirty, 7 clean recycled.")
                + " Alerts 0. Audit log could show the edit; not claimed for "
                "Cyber Detect."
            ),
        ),
    )
    expired = total.snapshots_expired
    taken = total.snapshots_taken
    after = dict(expired=expired, interval=FLOOD_MINUTES)

    inspect = state(
        5, "inspect", "Somebody reports unreadable files and the copies are read",
        L(
            novice=(
                "A user notices files that will not open and reports it. "
                "Somebody starts the content check by hand; it was not on a "
                "timetable. It opens the copies and reads what is inside them."
            ),
            standard=(
                "A user report, not an alert, starts an on-demand content "
                "inspection; no scan was scheduled. It reads inside each copy. "
                "Confidence is zero until the reading has been scored."
            ),
            expert=(
                "On-demand read after a user report; nothing scheduled. "
                "Confidence 0 until scored."
            ),
        ),
        27, taken, TOTAL_SNAPSHOTS, active=[*_ROW, "inspect"], cycle_cost=6, **after,
    )
    classify = state(
        6, "classify",
        "Seven copies score bad, seven score good" if locked
        else "Every copy on the array scores bad",
        L(
            novice=(
                "The trained model scores what was read. "
                + ("The seven new copies are corrupted and the seven locked "
                   "ones are good."
                   if locked else
                   "All seven copies are corrupted.")
            ),
            standard=(
                "The classifier scores the content. "
                + ("Seven newer snapshots are classified corrupted and the "
                   "seven locked ones clean."
                   if locked else
                   "Seven of seven retained snapshots are classified corrupted.")
            ),
            expert="14 scored: 7 dirty, 7 clean." if locked else "7/7 dirty.",
        ),
        29, taken, TOTAL_SNAPSHOTS,
        active=[*_ROW, "inspect", "classifier", "models"], confidence=99,
        cycle_cost=3, **after,
    )

    if locked:
        verdict_extra = dict(
            verdict="clean-copy-named",
            last_clean_snapshot=TOTAL_SNAPSHOTS,
            last_clean_taken_at_hours=0,
        )
        verdict = state(
            7, "verdict", "The last clean copy is still there, and it is named",
            L(
                novice=(
                    "The report names copy 7 of the locked row, taken before "
                    "the files were scrambled. It is there because the lock "
                    "is a date: taking more copies could not move it."
                ),
                standard=(
                    "The verdict names snapshot 7, the newest of the locked "
                    "copies, taken at t+0h. The flood added copies and removed "
                    "none. The lock holds it until its expiry, so the restore "
                    "has to happen, or the lock be extended, before that date."
                ),
                expert=(
                    "Named: snapshot 7 (t+0h). Locked until expiry; restore "
                    "or extend before then."
                ),
            ),
            30, taken, TOTAL_SNAPSHOTS,
            active=[*_SNAPSHOTS, "classifier", "verdict"], confidence=99,
            **after, **verdict_extra,
        )
        recovery = dict(recovery_source="array-snapshot", recovery_point_age_hours=31)
        recover = state(
            8, "recover", "Restore from the locked copy",
            L(
                novice=(
                    "The data is restored from that copy, on the same storage "
                    "system. It is 31 hours old (an example figure)."
                ),
                standard=(
                    "Recovery reads from the named snapshot on this array. The "
                    "recovery point is 31 hours old (illustrative), and no "
                    "vault is needed."
                ),
                expert="Array restore from snapshot 7; RPO 31 h (illustrative).",
            ),
            31, taken, TOTAL_SNAPSHOTS,
            active=["verdict", "recovery", "array", _SNAPSHOTS[-1]], confidence=99,
            cycle_cost=3, **after, **verdict_extra, **recovery,
        )
    else:
        verdict_extra = dict(verdict="no-clean-copy-on-array")
        verdict = state(
            7, "verdict", "No clean copy on this array",
            L(
                novice=(
                    "The report says there is no clean copy on this storage "
                    "system, and names none. That is correct: all seven hold "
                    "scrambled data. The good ones were not deleted by hand. "
                    "The array removed them itself, following its rule."
                ),
                standard=(
                    "No snapshot is named. Every retained copy is corrupted, "
                    "and the clean ones were recycled by the count rule. "
                    "Content inspection can only judge the copies that still "
                    "exist."
                ),
                expert="No clean copy; none named. Clean set recycled by count.",
            ),
            30, taken, TOTAL_SNAPSHOTS,
            active=[*_SNAPSHOTS, "classifier", "verdict"], confidence=99,
            failed_regions=["recovery"], **after, **verdict_extra,
        )
        recovery = dict(
            recovery_source="powerprotect-vault",
            recovery_point_age_hours=32 - _VAULT_COPY_TAKEN_AT_HOURS,
        )
        recover = state(
            8, "recover", "Recover from the PowerProtect vault",
            L(
                novice=(
                    "Recovery comes from a separate, locked set of backup "
                    "copies called the PowerProtect Cyber Recovery vault. This "
                    "only works because this data was also being backed up. "
                    "The restored data is 56 hours old (an example figure)."
                ),
                standard=(
                    "Recovery moves off the array to the PowerProtect Cyber "
                    "Recovery vault, assuming the volume was in the backup "
                    "set. The vault copy predates the incident and the "
                    "restored data is 56 hours old (illustrative), against 31 "
                    "when the array's copies are locked."
                ),
                expert="Vault restore; RPO 56 h vs 31 h locked (illustrative).",
            ),
            32, taken, TOTAL_SNAPSHOTS,
            active=["verdict", "recovery", "array"], confidence=99,
            cycle_cost=4, **after, **verdict_extra, **recovery,
        )

    # A checked baseline is taken and the corrupted set exported and removed.
    restored = state(
        9, "restored",
        "Back in service on the daily schedule",
        L(
            novice=(
                "The data is back, the schedule is set to daily again, the "
                "stolen password is changed, and a fresh copy is taken and "
                "checked. The bad copies are exported for investigators and "
                "removed. The lesson: a promise to keep seven copies can be "
                "used up by anyone who can make copies happen faster. A lock "
                "that lasts until a date cannot."
            ),
            standard=(
                "The schedule returns to daily, the credential is revoked, a "
                "new snapshot is taken and inspected, and the corrupted set is "
                "exported and removed. A count is a retention period only "
                "while the schedule holds; a time-based lock holds whatever "
                "the schedule does. A lock chosen only when a policy is "
                "created, as Secure Snaps is on PowerMax, has to be in place "
                "beforehand."
            ),
            expert=(
                "Count x interval is retention only while interval is "
                "trusted. Time-based lock, set in advance."
            ),
        ),
        36, taken + 1, 0, expired=expired + TOTAL_SNAPSHOTS,
        active=["array", _SNAPSHOTS[-1], "inspect", "classifier"], confidence=99,
        **verdict_extra, **recovery,
    )
    return [clean, adminuse, encrypt, wave, total, inspect, classify, verdict,
            recover, restored]


_SOURCES = [
    SourceLink(
        label="Dell PowerMax and VMAX All Flash: Snapshot Policies (maximum "
        "snapshot count, parameters changeable on active policies, StorageAdmin "
        "rights, Secure Snaps end only at expiry or through Dell Support)",
        url="https://www.dell.com/en-us/infohub/articles/dell-emc-powermax-and-vmax-all-flash-snapshot-policies-2",
    ),
    SourceLink(
        label="Dell PowerStore: Snapshots and Thin Clones (each snapshot expires "
        "on its own date; secure snapshots cannot be deleted by any role)",
        url="https://www.dell.com/en-us/infohub/articles/dell-powerstore-snapshots-and-thin-clones",
    ),
    SourceLink(
        label="Dell PowerStore Protecting Your Data: secure snapshots (expiry "
        "can be extended, not reduced)",
        url="https://www.dell.com/support/manuals/en-us/powerstore-1000/pwrstr-protect-data/secure-snapshots?guid=guid-7f8ea14d-ddcd-402b-95a1-9410475e775b&lang=en-us",
    ),
]

FLOOD_INFO = ScenarioInfo(
    id=SNAPSHOT_FLOOD,
    name="Retention spent by new snapshots",
    summary=(
        "The array keeps the last seven snapshots, by count. With the volume "
        "already encrypted, a stolen storage credential cuts the schedule to "
        "ten minutes, and seven new copies push seven clean ones out. Locking "
        "the clean copies until a date prevents it."
    ),
    hero_label="clean copies on the array",
    hero_value="0",
    retention_hours=TOTAL_SNAPSHOTS * SCHEDULE_MINUTES // 60,
    sources=_SOURCES,
    heading="Seven more snapshots, and none of the seven is clean",
    intro=L(
        novice=(
            "The array promises to keep seven copies, not to keep a copy for "
            "seven days. An attacker who can change how often copies are "
            "taken can use up that promise in about an hour, without deleting "
            "anything by hand. Play the trace, then tick 'Lock the clean "
            "copies' and play it again."
        ),
        standard=(
            "Retention counted in copies can be spent. The attacker shortens "
            "the snapshot interval, and each new copy of already encrypted "
            "data recycles a clean one. Tick 'Lock the clean copies' for the "
            "same attack against copies held until an expiry date. This is "
            "count-based retention, which PowerMax snapshot policies offer; "
            "PowerStore snapshots expire by date and are not evicted this way."
        ),
        expert=(
            "Count-based retention spent by a shortened interval; time-based "
            "lock as the branch. PowerMax-style policy, not PowerStore."
        ),
    ),
    map_note=L(
        novice=(
            "Copies pushed off the row leave at the left. The row looks the "
            "same before and after, because nothing has read inside the copies "
            "yet. The same story with a narrator, for the ordinary incident, "
            "is under Guided tour."
        ),
        standard=(
            "Recycled copies leave at the left of the row. With the lock on, "
            "nothing leaves and the newer copies are tallied under it. The "
            "Guided tour narrates the baseline incident."
        ),
        expert="Recycled slots exit left; locked branch tallies the excess. Tour: baseline.",
    ),
    counters_note=L(
        novice=(
            "Watch the clean-copies row fall from 7 to 3 to 0, about an hour "
            "after the schedule changes, with the alerts row at zero. With the "
            "lock on it stays at 7. Intervals and hours are examples."
        ),
        standard=(
            "Unlocked, clean copies go 7, 3, 0 within seventy minutes and the "
            "restored data is 56h old, from the vault. Locked, they stay at 7 "
            "and it is 31h old, from the array. Values are illustrative."
        ),
        expert="Clean 7 to 0 in 70 min; RPO 56h vault, 31h locked. Illustrative.",
    ),
)
