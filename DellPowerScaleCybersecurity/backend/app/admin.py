"""The same incident with a stolen *administrator*, who can delete snapshots
(TI-088).

Pure, like ``engine.py``. The base incident restores 640 files from two
snapshots. Here the stolen account holds the snapshot privilege and asks for
the scheduled snapshot to be deleted before it encrypts anything.
``mpa="off"``: the delete runs, and after the lockout (a share deny takes no
administrator right away) the script deletes the protective snapshots too, so
everything comes back from the vault copy, which is older. ``mpa="on"``:
OneFS Multi-Party Authorization holds the delete for a second person, so the
base incident's restore ledger holds.

What was read (Dell Info Hub, "Dell PowerScale OneFS: Secure Snapshots"):
with MPA enabled (at least two registered approvers, requester and approver
different people), deleting a snapshot *before its expiry date* needs
approval. A snapshot with no expiry, or one past it, is deleted without.
In OneFS 9.12 a secure snapshot is made only by a schedule with an expiry, so
the detector's on-demand protective snapshots are not covered; a SnapshotIQ
lock can be added or removed without MPA, so it is not the control here.

Assumed, and labelled as such wherever it matters: the detector raises
nothing for a snapshot delete (it is not a file operation; no source read
says either way); the stolen account is a named administrator that also
reaches two shares; and, with MPA on, a second administrator sees the held
request, rejects it and disables the account before the script comes back.
If nobody did, the protective snapshots could be deleted and all the files
would come from the scheduled snapshot instead (``scheduled_holds_all``).
"""

from __future__ import annotations

from .engine import (
    AUDIT,
    COMPROMISED,
    DETECTOR,
    ENCRYPT_FILES_PER_SECOND,
    GAP,
    SCHEDULED_SNAPSHOT_AGE_HOURS,
    SIEM,
    SNAPSHOTS,
    T,
    T_FIRST_ENCRYPTED,
    USERS,
    VAULT,
    _lit,
    bystanders_interrupted,
    clean_in_event_snapshot,
    files_encrypted_at,
    from_scheduled_snapshot,
    shares_reachable,
)
from .leveling import L
from .models import AdminState, AdminSummary, SourceLink

SCENARIO_ID = "stolen-admin"
MPA_SETTINGS = ("off", "on")

#: Estimate: how old the newest vault copy is when the attack starts.
VAULT_AGE_HOURS_DEFAULT = 24
VAULT_AGE_HOURS_MAX = 168

PHASES = (
    "steady", "intrusion", "delete-snapshots", "encrypt", "signal", "lockout",
    "triage", "restore",
)

#: The base incident's clock, plus the delete attempt just before the first
#: encrypted file (illustrative).
CLOCK = {**{p: T[p] for p in PHASES if p in T}, "delete-snapshots": T_FIRST_ENCRYPTED - 10}

SCHEDULED = "scheduled-snapshot"
PROTECTIVE = "protective-snapshots"
VAULT_COPY = "vault"

SECURE_SNAPSHOTS_URL = "https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-secure-snapshots"


def restore_sources(phase: str, mpa: str) -> list[str]:
    """Where a clean copy can still come from at ``phase``."""
    i = PHASES.index(phase)
    sources = []
    if mpa == "on" or i < PHASES.index("delete-snapshots"):
        sources.append(SCHEDULED)
    taken = i >= PHASES.index("lockout")
    survives = mpa == "on" or i < PHASES.index("triage")
    if taken and survives:
        sources.append(PROTECTIVE)
    sources.append(VAULT_COPY)
    return sources


def scheduled_holds_all() -> int:
    """With MPA on and no protective snapshot left: the files the scheduled
    snapshot would have to supply. It predates the attack, so all of them."""
    return files_encrypted_at(T["lockout"])


def _event_open(phase: str, mpa: str) -> bool:
    if phase in ("signal", "lockout", "triage"):
        return True
    # With no local copy the restore needs the vault, which opens only once
    # the event is closed.
    return phase == "restore" and mpa == "on"


def _state(phase: str, mpa: str, vault_age_hours: int, **kwargs) -> AdminState:
    i = PHASES.index(phase)
    denied = [COMPROMISED] if i >= PHASES.index("lockout") else []
    encrypted = files_encrypted_at(CLOCK[phase])
    sources = restore_sources(phase, mpa)
    restoring = phase == "restore"
    from_event = clean_in_event_snapshot() if restoring and PROTECTIVE in sources else 0
    from_scheduled = from_scheduled_snapshot() if restoring and SCHEDULED in sources else 0
    from_vault = encrypted if restoring and mpa == "off" else 0
    event_open = _event_open(phase, mpa)
    if i < PHASES.index("delete-snapshots"):
        delete = "not-tried"
    elif mpa == "off":
        delete = "done"
    else:
        delete = "pending" if i < PHASES.index("triage") else "rejected"
    age = 0
    if restoring:
        age = vault_age_hours if from_vault else SCHEDULED_SNAPSHOT_AGE_HOURS
    severity = "none"
    if event_open:
        severity = "warning" if phase == "signal" else "critical"
    return AdminState(
        step=i,
        phase=phase,
        denied_users=denied,
        users_total=len(USERS),
        users_with_access=len(USERS) - len(denied),
        unaffected_users_interrupted=bystanders_interrupted(denied),
        cluster_serving=True,
        severity=severity,
        event_open=event_open,
        files_encrypted=encrypted,
        protective_snapshots=(
            len(shares_reachable(COMPROMISED)) if PROTECTIVE in sources else 0
        ),
        files_restored_from_event_snapshot=from_event,
        files_restored_from_scheduled_snapshot=from_scheduled,
        files_restored_from_vault=from_vault,
        files_awaiting_restore=encrypted - from_event - from_scheduled - from_vault,
        vault_replication_held=event_open,
        vault_link_open=restoring and from_vault > 0,
        restore_sources=sources,
        snapshot_delete=delete,
        account_disabled=i >= PHASES.index("triage"),
        recovery_point_age_hours=age,
        elapsed_seconds=CLOCK[phase],
        **kwargs,
    )


def simulate_admin(
    mpa: str = "off", vault_age_hours: int = VAULT_AGE_HOURS_DEFAULT
) -> list[AdminState]:
    """The stolen-administrator incident with MPA ``"off"`` or ``"on"``."""
    if mpa not in MPA_SETTINGS:
        raise ValueError(f"mpa must be one of {MPA_SETTINGS}, not {mpa!r}")
    total = files_encrypted_at(T["lockout"])
    recent = clean_in_event_snapshot()
    older = from_scheduled_snapshot()
    sched = SCHEDULED_SNAPSHOT_AGE_HOURS
    rate = ENCRYPT_FILES_PER_SECOND
    at_signal = files_encrypted_at(T["signal"])
    lag = T["lockout"] - T_FIRST_ENCRYPTED
    on = mpa == "on"

    def step(phase: str, label: str, description: str, regions: tuple[str, ...], cost: int) -> AdminState:
        return _state(
            phase, mpa, vault_age_hours,
            label=label, description=description,
            active_regions=_lit("lockout" if PHASES.index(phase) >= PHASES.index("lockout") else "steady", *regions),
            cycle_cost=cost,
        )

    steady = step(
        "steady",
        "Before the attack: two places to recover from",
        L(
            novice=(
                "An ordinary day. Two kinds of spare copy exist. The storage "
                "system takes a snapshot, a frozen picture of the files, on a "
                f"timetable; the latest is {sched} hours old. A second storage "
                "system, the vault, is normally disconnected and holds an "
                f"older copy, {vault_age_hours} hours old in this example. "
                "This time the thief will get the password of an "
                "administrator, a person allowed to manage the storage and "
                "not only to use it."
            ),
            plain=(
                "Normal service, with two restore sources: a scheduled "
                f"snapshot {sched} hours old, and the vault copy "
                f"{vault_age_hours} hours old (an estimate). What changes in "
                "this run is the stolen account: it is an administrator that "
                "can manage snapshots."
            ),
            standard=(
                "The stolen-administrator variant. Restore sources at the "
                f"start: a scheduled snapshot {sched} hours old and a vault "
                f"copy {vault_age_hours} hours old, both illustrative. The "
                "account this time also holds the snapshot privilege (on the "
                "map it is the same box, Finance B). The question is no "
                "longer whether the account can be locked out but whether "
                "there is still something to restore from afterwards."
            ),
            technical=(
                f"Sources: scheduled snapshot ({sched} h), vault "
                f"({vault_age_hours} h, estimate). Compromised identity holds "
                "ISI_PRIV_SNAPSHOT in addition to its share access."
            ),
            expert=f"Admin variant. Sources: snapshot {sched} h, vault {vault_age_hours} h.",
        ),
        (AUDIT, DETECTOR, SNAPSHOTS),
        1,
    )

    intrusion = step(
        "intrusion",
        "An administrator's credential signs in",
        L(
            novice=(
                "The criminal's program signs in with the administrator's "
                "password. The storage system sees a valid sign-in. Nothing "
                "has been changed yet, and nothing on the map reacts."
            ),
            plain=(
                "Ransomware signs in with a stolen administrator credential. "
                "The session is valid, so nothing fires and nothing is "
                "encrypted."
            ),
            standard=(
                "A stolen administrator credential opens a valid session. It "
                "reaches finance and home as a file user and can also manage "
                "snapshots. No event, no file touched."
            ),
            technical=(
                "Valid admin session: share access to finance and home plus "
                "snapshot management. Severity none."
            ),
            expert="Stolen admin credential, valid session. 0 encrypted.",
        ),
        (AUDIT, DETECTOR),
        1,
    )

    if on:
        delete = step(
            "delete-snapshots",
            "The delete is held for a second person",
            L(
                novice=(
                    "Before scrambling anything, the program tries to remove "
                    "the spare copy: it asks for the scheduled snapshot to be "
                    "deleted. A safety setting is switched on here, called "
                    "Multi-Party Authorization. It means one administrator "
                    "cannot do this alone. The request waits until a second, "
                    "different person approves it, so the snapshot stays."
                ),
                plain=(
                    "The script asks to delete the scheduled snapshot. With "
                    "Multi-Party Authorization on, the request is pending "
                    "until a second administrator approves it. The snapshot "
                    "is still there."
                ),
                standard=(
                    "The script asks OneFS to delete the scheduled snapshot "
                    "before its expiry. With Multi-Party Authorization on, "
                    "that is a privileged action: it sits pending until an "
                    "approver who is not the requester allows it (Dell, "
                    "Secure Snapshots). This depends on the snapshot having "
                    "an expiry date from its schedule; one without an expiry "
                    "can be deleted with no approval. The detector raises "
                    "nothing, since no file was touched (assumed)."
                ),
                technical=(
                    "delete_snapshot before expiry: MPA request pending; "
                    "requester cannot self-approve. Covers schedule-made "
                    "snapshots with an expiry. No detector signal (assumed)."
                ),
                expert="Pre-expiry delete pending under MPA. Sources intact.",
            ),
            (AUDIT, SNAPSHOTS),
            2,
        )
    else:
        delete = step(
            "delete-snapshots",
            "The scheduled snapshot is deleted first",
            L(
                novice=(
                    "Before scrambling anything, the program removes the "
                    "spare copy. It deletes the scheduled snapshot, and "
                    "because the account is an administrator the storage "
                    "system does it at once. No file was opened or changed, "
                    "so the watching software has nothing to notice. The "
                    "vault, disconnected, is out of the thief's reach."
                ),
                plain=(
                    "The script deletes the scheduled snapshot. An "
                    "administrator may do that, and with no approval setting "
                    "it happens immediately. It is not a file operation, so "
                    "the detector opens no event. Only the vault copy is left."
                ),
                standard=(
                    "The script deletes the scheduled snapshot. Multi-Party "
                    "Authorization is off, which is its default, so one "
                    "administrator is enough and the delete completes. It is "
                    "not a file-behaviour event and the detector opens "
                    "nothing for it (assumed; no source read says it watches "
                    "administrator actions). The restore source is gone "
                    "before the first file is encrypted."
                ),
                technical=(
                    "Scheduled snapshot deleted, MPA off (default). No "
                    "detector signal (assumed). Remaining source: vault."
                ),
                expert="Snapshot deleted, no approval, no signal. Vault only.",
            ),
            (AUDIT,),
            2,
        )

    encrypt = step(
        "encrypt",
        "Encryption starts",
        L(
            novice=(
                f"Now the scrambling starts, {rate} files a second in this "
                f"example. Ten seconds in, {files_encrypted_at(T['encrypt'])} "
                "files are gone and the watching software, which reads the "
                "log after the fact, has not caught up."
            ),
            plain=(
                f"The ransomware encrypts {rate} files a second on finance "
                f"and home. {files_encrypted_at(T['encrypt'])} are gone and "
                "no event is open yet."
            ),
            standard=(
                "Encryption starts on finance and home at the same "
                f"illustrative {rate} files a second as the base incident: "
                f"{files_encrypted_at(T['encrypt'])} files after ten seconds, "
                "with no event open."
            ),
            technical=(
                f"{rate} files/s; {files_encrypted_at(T['encrypt'])} at "
                "t+10 s, no event."
            ),
            expert=f"{files_encrypted_at(T['encrypt'])} files gone, no event.",
        ),
        (AUDIT, DETECTOR),
        1,
    )

    signal = step(
        "signal",
        "The file behaviour opens an event",
        L(
            novice=(
                "The watching software sees one account rewriting files far "
                f"faster than a person could and opens a case. {at_signal} "
                "files are scrambled so far. It is reacting to the "
                "scrambling, not to the earlier attempt on the snapshot."
            ),
            plain=(
                f"An event opens at warning severity with {at_signal} files "
                "encrypted. The evidence is the file activity."
            ),
            standard=(
                f"First signal, at {at_signal} files. The evidence is the "
                "file activity in the audit stream, the same as in the base "
                "incident; the snapshot request played no part. Vault "
                "replication is held from here."
            ),
            technical=f"Warning event at {at_signal} files, from file events. Vault sync held.",
            expert=f"Warning at {at_signal} files. Vault held.",
        ),
        (AUDIT, DETECTOR),
        2,
    )

    lockout = step(
        "lockout",
        "Protective snapshots, then the account is denied",
        L(
            novice=(
                "The software takes a fresh snapshot of the two folders the "
                "account can reach, then blocks the account from them. The "
                f"scrambling stops at {total} files. The block covers the "
                "shared folders only. It does not take away the account's "
                "administrator rights, so it can still ask the storage system "
                "to delete things."
            ),
            plain=(
                "Protective snapshots are taken on finance and home and the "
                f"account is denied on the shares. {total} files are "
                "encrypted. A share deny does not remove administrator "
                "rights."
            ),
            standard=(
                "Protective snapshots are taken on the two shares, then the "
                f"account is denied on them: encryption stops at {total} files "
                f"after {lag} seconds, and nobody else loses access. What the "
                "deny does not do is revoke administrator rights. The new "
                "snapshots were not made by a schedule, so in OneFS 9.12 "
                "they are not secure snapshots and Multi-Party Authorization "
                "does not guard them."
            ),
            technical=(
                f"Protective snapshots (2), share deny at {total} files. "
                "Management privileges unaffected. On-demand snapshots are "
                "outside MPA in 9.12."
            ),
            expert=f"2 protective snapshots, deny at {total}. Admin rights intact.",
        ),
        (AUDIT, DETECTOR, SNAPSHOTS),
        3,
    )

    if on:
        triage = step(
            "triage",
            "The held request is rejected and the account disabled",
            L(
                novice=(
                    "A second administrator finds the delete request waiting, "
                    "rejects it, and switches the stolen account off "
                    "altogether. Both kinds of snapshot are still there. This "
                    "twin assumes that person looked in time. The fresh "
                    "snapshot was not protected by the approval setting; had "
                    "it been deleted, the files could still all have come "
                    "from the older scheduled one."
                ),
                plain=(
                    "An approver rejects the pending request and disables the "
                    "account. All snapshots survive. That timing is assumed; "
                    "without it the protective snapshots could be deleted, "
                    "and the scheduled snapshot would still cover all "
                    f"{total} files."
                ),
                standard=(
                    "Triage. A second administrator rejects the pending "
                    "request and disables the account. Assumed: they act "
                    "before the script returns for the protective snapshots, "
                    "which Multi-Party Authorization does not cover. What the "
                    "control itself guarantees is the scheduled snapshot, and "
                    f"that alone holds all {total} files, with up to {sched} "
                    "hours of edits lost."
                ),
                technical=(
                    "Request rejected, account disabled (timing assumed). "
                    "Unguarded protective snapshots survive on that "
                    f"assumption; the secure scheduled snapshot covers {total} "
                    "regardless."
                ),
                expert=f"Rejected, disabled. Secure snapshot alone covers {total}.",
            ),
            (AUDIT, DETECTOR, SIEM, SNAPSHOTS),
            3,
        )
        restore = step(
            "restore",
            "Restored from the snapshots, as in the base incident",
            L(
                novice=(
                    f"The files are put back. {recent} come from the fresh "
                    f"snapshot, seconds old, and {older} from the scheduled "
                    f"one, {sched} hours old. The vault is not needed and "
                    "stays disconnected. These are the same numbers as when "
                    "the thief was an ordinary user."
                ),
                plain=(
                    f"Restore from snapshots: {recent} from the protective "
                    f"one, {older} from the {sched}-hour-old scheduled one. "
                    "The vault stays closed."
                ),
                standard=(
                    f"The ledger is the base incident's: {recent} files from "
                    f"the protective snapshot and {older} from the scheduled "
                    f"one, {sched} hours old, {total} in all. The vault is not "
                    "opened; the event is still open."
                ),
                technical=(
                    f"Restore {recent} protective + {older} scheduled = "
                    f"{total}. Recovery point {sched} h. Vault closed."
                ),
                expert=f"{older} + {recent} from snapshots. Vault shut.",
            ),
            (AUDIT, DETECTOR, SNAPSHOTS),
            6,
        )
    else:
        triage = step(
            "triage",
            "The protective snapshots are gone too; the account is disabled",
            L(
                novice=(
                    "People open the case and find no snapshots left. The "
                    "thief was blocked from the folders but was still an "
                    "administrator, and deleted the fresh snapshots as well. "
                    "The team now switches the account off altogether. Only "
                    "the disconnected vault still holds a copy."
                ),
                plain=(
                    "The share deny left the administrator rights in place, "
                    "and the script deleted the protective snapshots. The "
                    "team disables the account. The vault copy is the only "
                    "source left."
                ),
                standard=(
                    "Triage finds no local restore source. After the share "
                    "deny the script used its administrator rights to delete "
                    "the protective snapshots too. The account is disabled, "
                    "which the lockout did not do, and the event can then be "
                    "closed. The vault, behind its closed link, is what is "
                    "left."
                ),
                technical=(
                    "Protective snapshots deleted after the deny; account "
                    "disabled at triage. Sources: vault only."
                ),
                expert="No snapshots left. Account disabled. Vault only.",
            ),
            (AUDIT, DETECTOR, SIEM),
            3,
        )
        restore = step(
            "restore",
            "Restored from the vault copy, which is older",
            L(
                novice=(
                    "With the threat over, the vault is connected and the "
                    f"files are copied back. All {total} come from it, and it "
                    f"is {vault_age_hours} hours old. Work saved to those "
                    "files since then is lost, where the ordinary incident "
                    "lost a few hours at most."
                ),
                plain=(
                    f"The vault opens once no threat is active, and all {total} "
                    f"files are restored from a copy {vault_age_hours} hours "
                    "old. Edits made since are lost."
                ),
                standard=(
                    "The event is closed, so the vault can be reached, and "
                    f"all {total} files come from its copy. The recovery point "
                    f"is {vault_age_hours} hours (an estimate) where the base "
                    f"incident's was {sched} hours for {older} files and "
                    f"seconds for {recent}. Nothing comes from a snapshot, "
                    "because none survives."
                ),
                technical=(
                    f"Vault restore: {total} files, recovery point "
                    f"{vault_age_hours} h (estimate). Snapshot lines 0."
                ),
                expert=f"{total} from vault, RPO {vault_age_hours} h.",
            ),
            (AUDIT, DETECTOR, GAP, VAULT),
            6,
        )

    return [steady, intrusion, delete, encrypt, signal, lockout, triage, restore]


def intro_title() -> str:
    return L(
        novice="What if the thief has an administrator's password?",
        standard="A stolen administrator goes for the snapshots first",
        expert="Stolen admin: restore sources under attack",
    )


def intro(mpa: str) -> str:
    if mpa == "on":
        return L(
            novice=(
                "The same attack, but the stolen password belongs to someone "
                "who may delete snapshots. A setting that needs two people "
                "for that is switched on."
            ),
            standard=(
                "The same incident with an administrator's credential and "
                "Multi-Party Authorization on. The snapshot delete waits for "
                "a second person."
            ),
            expert="Admin credential, MPA on: pre-expiry delete held.",
        )
    return L(
        novice=(
            "The same attack, but the stolen password belongs to someone who "
            "may delete snapshots, and nothing asks for a second person."
        ),
        standard=(
            "The same incident with an administrator's credential and "
            "Multi-Party Authorization off, its default. Watch what is left "
            "to restore from."
        ),
        expert="Admin credential, MPA off: snapshots deleted, vault only.",
    )


def summary() -> AdminSummary:
    """What rests on a source, what is assumed, and the fallback figure."""
    return AdminSummary(
        scheduled_holds_all=scheduled_holds_all(),
        assumptions=[
            L(
                standard=(
                    "Assumed: the detector raises nothing for a snapshot "
                    "delete. No source read says either way."
                ),
                expert="Assumed: no detector event on snapshot delete.",
            ),
            L(
                standard=(
                    "Assumed: with approval on, a second administrator sees "
                    "the held request and disables the account before the "
                    "script returns for the protective snapshots."
                ),
                expert="Assumed: approver disables the account before a second pass.",
            ),
            L(
                standard=(
                    "Estimates: the vault copy's age, the encryption rate and "
                    "every time on the clock."
                ),
                expert="Estimates: vault age, rate, timings.",
            ),
        ],
        sources=[
            SourceLink(
                label="Dell Info Hub — Dell PowerScale OneFS: Secure Snapshots (which snapshot actions Multi-Party Authorization guards; approver rules)",
                url=SECURE_SNAPSHOTS_URL,
            )
        ],
    )
