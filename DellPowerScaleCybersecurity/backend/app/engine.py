"""Pure incident engine for the PowerScale Cybersecurity Suite twin.

``simulate()`` returns the deterministic trace of one ransomware incident on a
serving PowerScale cluster: a stolen account encrypts files, the detector
sees the behaviour in the audit stream, protective snapshots are taken, the
account is denied on every share, the vault's replication is held, and the
damage is restored. Same purity rule as every other twin in this repo: no
FastAPI, no IO, no timers — the frontend owns the playback clock, and each
``IncidentState`` is plain data.

The one idea is a count, so the count is computed, not typed in:

* ``ACCESS`` says which identity's directory groups reach which shares.
* Every step carries ``denied_users``. ``bystanders_interrupted(denied)``
  counts the denied identities other than the compromised one. That is the
  hero counter, ``unaffected_users_interrupted``; the model refuses any value
  but 0.
* The honest cost is computed the same way. ``files_encrypted_at(t)`` is the
  encryption rate times the seconds between the first encrypted file and
  ``t``, stopped at the lockout. It is above zero at the lockout because the
  detector reads the audit stream after each operation completes.
* The cleanup is a ledger. Files encrypted after the protective snapshot are
  clean inside it; files encrypted before it are encrypted inside it and
  come from the older scheduled snapshot. The two add up to
  ``files_encrypted`` exactly.

What is sourced and what is not: that the Cybersecurity bundle monitors user
and file-access behaviour, locks affected accounts, and gates the vault on
"no active threats" is Dell's description. The severity ladder (warning,
major, critical), snapshots on the shares the user reaches, and lockout by
directory-group reach follow Superna's documentation of Ransomware Defender;
that the suite uses the same engine is this twin's inference. The order
"snapshots at major, deny at critical", and every count, rate and time here,
are illustrative.
"""

from __future__ import annotations

from .leveling import L
from .models import IncidentState

# --- the constants -----------------------------------------------------------

PHASES = (
    "steady", "intrusion", "encrypt", "signal", "snapshot", "lockout",
    "vaulthold", "triage", "restore", "reinstate", "vaultsync", "resumed",
)

USERS = ("user-1", "user-2", "user-3", "user-4", "user-5", "user-6")
SHARES = ("share-projects", "share-finance", "share-home")

#: Which shares each identity's directory groups reach (illustrative estate).
ACCESS: dict[str, tuple[str, ...]] = {
    "user-1": ("share-projects", "share-home"),
    "user-2": ("share-projects", "share-home"),
    "user-3": ("share-finance", "share-home"),
    "user-4": ("share-finance", "share-home"),
    "user-5": ("share-projects",),
    "user-6": ("share-home",),
}

#: The account whose credentials are stolen.
COMPROMISED = "user-4"

CLUSTER = "onefs"
AUDIT = "audit-stream"
DETECTOR = "detector"
SNAPSHOTS = "snapshots"
GAP = "air-gap"
VAULT = "vault"
SIEM = "siem"
DR = "dr-cluster"

#: Illustrative seconds since the start of the trace.
T = {
    "steady": 0,
    "intrusion": 600,
    "encrypt": 630,
    "signal": 660,
    "snapshot": 680,
    "lockout": 700,
    "vaulthold": 3_600,
    "triage": 5_400,
    "restore": 14_400,
    "reinstate": 18_000,
    "vaultsync": 21_600,
    "resumed": 25_200,
}

#: The first file is encrypted ten seconds before the ``encrypt`` step is drawn.
T_FIRST_ENCRYPTED = 620
#: Illustrative: a single client encrypting small office files.
ENCRYPT_FILES_PER_SECOND = 8
#: Illustrative: how old the last scheduled snapshot is when the attack starts.
SCHEDULED_SNAPSHOT_AGE_HOURS = 6

#: Phases during which the detector has an event open.
EVENT_PHASES = ("signal", "snapshot", "lockout", "vaulthold", "triage", "restore")
#: Phases during which the compromised account is denied.
DENIED_PHASES = ("lockout", "vaulthold", "triage", "restore")

SEVERITY = {
    "signal": "warning",
    "snapshot": "major",
    "lockout": "critical",
    "vaulthold": "critical",
    "triage": "critical",
    "restore": "critical",
}


# --- the arithmetic ----------------------------------------------------------


def phase_index(phase: str) -> int:
    return PHASES.index(phase)


def shares_reachable(user: str) -> tuple[str, ...]:
    return ACCESS[user]


def denied_at(phase: str) -> list[str]:
    return [COMPROMISED] if phase in DENIED_PHASES else []


def bystanders_interrupted(denied: list[str]) -> int:
    """Identities that lost access and are not the compromised one."""
    return sum(1 for user in denied if user != COMPROMISED)


def files_encrypted_at(seconds: int) -> int:
    """Files encrypted by ``seconds``: the rate times the time the account
    has been encrypting, which stops when the account is denied."""
    running = min(seconds, T["lockout"]) - T_FIRST_ENCRYPTED
    return ENCRYPT_FILES_PER_SECOND * max(running, 0)


def clean_in_event_snapshot() -> int:
    """Files encrypted after the protective snapshot: clean inside it."""
    return files_encrypted_at(T["lockout"]) - files_encrypted_at(T["snapshot"])


def from_scheduled_snapshot() -> int:
    """Files already encrypted when the protective snapshot was taken: they
    come from the older scheduled snapshot, and lose the edits since it."""
    return files_encrypted_at(T["snapshot"])


def working_users(phase: str) -> list[str]:
    denied = set(denied_at(phase))
    return [u for u in USERS if u not in denied]


def _lit(phase: str, *regions: str) -> list[str]:
    """The step's regions: every identity that still has access, every share
    and the cluster — which serve on every step — then the step's own."""
    return [*working_users(phase), *SHARES, CLUSTER, *regions]


def _counters(phase: str) -> dict:
    denied = denied_at(phase)
    i = phase_index(phase)
    encrypted = files_encrypted_at(T[phase])
    restored = i >= phase_index("restore")
    from_event = clean_in_event_snapshot() if restored else 0
    from_scheduled = from_scheduled_snapshot() if restored else 0
    event_open = phase in EVENT_PHASES
    return dict(
        denied_users=denied,
        users_total=len(USERS),
        users_with_access=len(USERS) - len(denied),
        unaffected_users_interrupted=bystanders_interrupted(denied),
        cluster_serving=True,
        severity=SEVERITY.get(phase, "none"),
        event_open=event_open,
        files_encrypted=encrypted,
        protective_snapshots=(
            len(shares_reachable(COMPROMISED)) if i >= phase_index("snapshot") else 0
        ),
        files_restored_from_event_snapshot=from_event,
        files_restored_from_scheduled_snapshot=from_scheduled,
        files_awaiting_restore=encrypted - from_event - from_scheduled,
        vault_replication_held=event_open,
        vault_link_open=phase == "vaultsync",
        elapsed_seconds=T[phase],
    )


def simulate() -> list[IncidentState]:
    """One ransomware incident, from steady state back to steady state."""
    total = files_encrypted_at(T["lockout"])
    at_signal = files_encrypted_at(T["signal"])
    at_snapshot = files_encrypted_at(T["snapshot"])
    recent = clean_in_event_snapshot()
    older = from_scheduled_snapshot()
    reach = len(shares_reachable(COMPROMISED))
    lag = T["lockout"] - T_FIRST_ENCRYPTED
    age = SCHEDULED_SNAPSHOT_AGE_HOURS

    return [
        IncidentState(
            step=0,
            phase="steady",
            label="Six identities at work on one cluster",
            description=L(
                novice=(
                    "This is an ordinary working day on a shared storage "
                    "system, Dell's PowerScale. Six accounts, shown across "
                    "the top, are opening and saving files through three "
                    "shared folders. All three folders live on one storage "
                    "system. Every time anyone opens, changes or renames a "
                    "file, the storage system writes a line in a running "
                    "log. At the bottom of the map, off to one side, a "
                    "piece of add-on software reads that log. It is looking "
                    "for one thing: an account that suddenly behaves like "
                    "ransomware, the kind of malicious program that "
                    "scrambles files for money. Right now nothing is wrong. "
                    "A second storage system elsewhere is being kept up to "
                    "date in case this site is ever lost."
                ),
                plain=(
                    "Normal service. Six identities do file I/O through "
                    "three shares on one PowerScale cluster. The cluster "
                    "emits an audit stream, a log of every open, write, "
                    "rename and delete with the identity that did it, and "
                    "the suite's Cybersecurity bundle reads it. The "
                    "detector is not in front of the cluster: requests do "
                    "not pass through it. The Disaster Recovery bundle is "
                    "keeping a second cluster in sync. Nothing is denied and "
                    "no event is open."
                ),
                standard=(
                    "Steady state. Six identities work through three shares "
                    "onto one OneFS file system; which shares each reaches "
                    "is set by its directory groups. The cluster emits its "
                    "protocol audit stream and the Cybersecurity bundle "
                    "reads it, beside the data path and not in it. The "
                    "Disaster Recovery bundle is syncing data and "
                    "configuration to its target cluster. deniedUsers is "
                    "empty, severity is none, and the air gap to the vault "
                    "is closed, which is its normal state."
                ),
                technical=(
                    "Steady: 6 identities, 3 shares, one OneFS namespace. "
                    "Audit stream to the detector, out of band. DR sync "
                    "running. deniedUsers [], severity none, vault link "
                    "closed."
                ),
                expert="Steady. 6 identities, audit stream read out of band, nothing denied.",
            ),
            active_regions=_lit("steady", AUDIT, DETECTOR, DR),
            cycle_cost=1,
            **_counters("steady"),
        ),
        IncidentState(
            step=1,
            phase="intrusion",
            label="A stolen account signs in, and nothing looks wrong",
            description=L(
                novice=(
                    "Someone in finance has had their password stolen, "
                    "perhaps through a fake email. A criminal's program is "
                    "now signed in as that person, shown as Finance B. To "
                    "the storage system this is a perfectly valid sign-in: "
                    "the name is right and the password is right. The "
                    "program looks around the two shared folders that "
                    "person is allowed to use, finance and home. Opening "
                    "and listing files is what real people do all day, so "
                    "the watching software has nothing to object to. No "
                    "file has been harmed yet. Storage alone cannot tell a "
                    "thief from the owner at this point, and this twin does "
                    "not pretend it can."
                ),
                plain=(
                    "Finance B's credentials have been stolen and "
                    "ransomware on a workstation signs in with them. The "
                    "cluster sees a valid login from a known account. The "
                    "program lists the two shares that account can reach, "
                    "finance and home. Listing and reading are normal "
                    "behaviour, so no detector fires. No file is encrypted "
                    "yet. The cluster cannot know the login is hostile; "
                    "only behaviour will show it."
                ),
                standard=(
                    "Credential theft. Ransomware on a workstation "
                    "authenticates as Finance B and enumerates the shares "
                    "that identity's groups reach: finance and home, two of "
                    "three. To OneFS this is a valid session, and "
                    "enumeration is indistinguishable from ordinary use, so "
                    "severity stays none and filesEncrypted is 0. The suite "
                    "does not claim to stop the sign-in. Stopping a stolen "
                    "credential at the door is identity's job, the "
                    "DellFortZero twin's subject; this product's claim "
                    "begins when the session misbehaves."
                ),
                technical=(
                    "Valid session as Finance B from a compromised client; "
                    "enumerates finance and home (its group reach). Reads "
                    "and listings only: no detector fires, severity none, "
                    "filesEncrypted 0."
                ),
                expert="Stolen credential, valid session, enumeration. No signal. 0 encrypted.",
            ),
            active_regions=_lit("intrusion", AUDIT, DETECTOR),
            cycle_cost=1,
            **_counters("intrusion"),
        ),
        IncidentState(
            step=2,
            phase="encrypt",
            label="Encryption starts, and the detector has not caught up",
            description=L(
                novice=(
                    "The criminal's program starts its real work. It opens "
                    "a file, replaces what is inside with scrambled data, "
                    "renames it, and moves to the next, eight files every "
                    "second in this example. Ten seconds in, "
                    f"{files_encrypted_at(T['encrypt'])} files are gone. "
                    "Nothing on the map has reacted, and that is not a "
                    "fault. The watching software does not stand between "
                    "people and their files, checking each request before "
                    "it happens. It reads the log afterwards. That design "
                    "means nobody's work is ever slowed down by it. It also "
                    "means there is always a short head start for an "
                    "attacker, and this is it. The other five accounts are "
                    "working normally."
                ),
                plain=(
                    "The ransomware begins encrypting: open, overwrite, "
                    "rename, repeat, at 8 files a second here. "
                    f"{files_encrypted_at(T['encrypt'])} files are "
                    "encrypted and no event is open. The detector works "
                    "from the audit stream, which records an operation "
                    "after it completes, and it needs enough of them to "
                    "tell a pattern from a person saving a spreadsheet. "
                    "Being out of the data path costs users nothing and "
                    "costs the defender these seconds."
                ),
                standard=(
                    "Encryption starts on finance and home at an "
                    "illustrative 8 files per second. Ten seconds in, "
                    f"filesEncrypted is {files_encrypted_at(T['encrypt'])} "
                    "and severity is still none. This is the cost of where "
                    "the detector sits. It is out of band: it reads audit "
                    "events after the operations they describe, and judges "
                    "groups of them per identity, so a pattern has to exist "
                    "before it can be recognised. An inline filter could "
                    "refuse the first write and would put itself in every "
                    "file operation the cluster serves. The five other "
                    "identities are unaffected."
                ),
                technical=(
                    "Open/overwrite/rename loop at 8 files/s on finance and "
                    f"home. t+10 s: {files_encrypted_at(T['encrypt'])} "
                    "files, no event. Out-of-band detection on completed "
                    "audit events needs a pattern before it can score one."
                ),
                expert=(
                    f"Encrypting at 8 files/s; {files_encrypted_at(T['encrypt'])} "
                    "gone, no event yet. Out-of-band lag."
                ),
            ),
            active_regions=_lit("encrypt", AUDIT, DETECTOR),
            cycle_cost=1,
            **_counters("encrypt"),
        ),
        IncidentState(
            step=3,
            phase="signal",
            label="The behaviour crosses a threshold: an event opens",
            description=L(
                novice=(
                    "Forty seconds after the first file was scrambled, the "
                    "watching software has seen enough. One account is "
                    "opening, rewriting and renaming files far faster than "
                    "a person could, one after another, and that pattern "
                    "matches what ransomware does. It opens a case, called "
                    "an event, against the Finance B account at the lowest "
                    f"level, a warning. By now {at_signal} files have been "
                    "scrambled. Notice what the software did not do. It did "
                    "not open any file to look inside. It judged the "
                    "account by its actions alone. One thing does change at "
                    "once: the disconnected backup system on the right will "
                    "not be allowed to take a copy while this case is open."
                ),
                plain=(
                    "The detector raises an event against Finance B at "
                    "warning severity. Its evidence is the audit stream: "
                    "one identity doing opens, overwrites and renames at "
                    f"machine speed. {at_signal} files are encrypted so "
                    "far. No file content was inspected; the judgement is "
                    "about behaviour. From this step replication to the "
                    "vault is on hold, so nothing damaged can be copied "
                    "across while the event is open. The account still has "
                    "access."
                ),
                standard=(
                    "First signal. The detector's behaviour models fire on "
                    "Finance B's file events and an event opens at warning "
                    f"severity, with filesEncrypted at {at_signal}. The "
                    "evidence is who did what, how fast and in what order; "
                    "nothing reads the bytes. That is the line between this "
                    "product and the DellCyberDetect twin, which inspects "
                    "snapshot contents and which Dell has not announced for "
                    "PowerScale. vaultReplicationHeld turns true here: Dell "
                    "states the vault is reachable only after the "
                    "Cybersecurity bundle verifies no active threat. The "
                    "detector logic and its thresholds are not published; "
                    "the forty seconds is illustrative."
                ),
                technical=(
                    "Event opened on Finance B, severity warning, from "
                    f"audit-event behaviour; {at_signal} files encrypted. "
                    "No content inspection. vaultReplicationHeld true. "
                    "Detector logic and thresholds unpublished; timing "
                    "illustrative."
                ),
                expert=f"Warning event on Finance B at {at_signal} files. Behavioural. Vault replication held.",
            ),
            active_regions=_lit("signal", AUDIT, DETECTOR),
            cycle_cost=2,
            **_counters("signal"),
        ),
        IncidentState(
            step=4,
            phase="snapshot",
            label="The event escalates and protective snapshots are taken",
            description=L(
                novice=(
                    "The pattern continues and the case is raised to the "
                    "next level. Before doing anything to the account, the "
                    "software takes a snapshot, a frozen picture of the "
                    "files as they are this second, of each shared folder "
                    f"that account can reach. That is {reach} folders, "
                    "finance and home, not all three: the projects folder "
                    "is out of that account's reach and is left alone. The "
                    "snapshot stops things getting worse on paper, since "
                    "whatever is still unharmed now can be got back. It is "
                    f"not a clean copy, though. The {at_snapshot} files "
                    "scrambled before this moment are scrambled inside the "
                    "snapshot too. Those will need an older copy."
                ),
                plain=(
                    "Severity rises to major. The detector takes "
                    f"protective snapshots on the {reach} shares Finance B "
                    "can reach, finance and home. Projects is not "
                    "snapshotted because that account cannot touch it. A "
                    "snapshot preserves the present, not the past: the "
                    f"{at_snapshot} files encrypted before it are encrypted "
                    "inside it. What it guarantees is that everything "
                    "still clean at this second can be recovered exactly. "
                    "The account still has access, and the encryption is "
                    "still running."
                ),
                standard=(
                    "Escalation to major. The detector takes protective "
                    "snapshots on the shares the suspect identity's groups "
                    f"reach: protectiveSnapshots is {reach}, not 3. The "
                    "response is scoped by the account, as everything "
                    "after it will be. filesEncrypted is "
                    f"{at_snapshot}, and those files are encrypted inside "
                    "the new snapshots; only what is still clean now is "
                    "preserved by them. In Superna's documentation "
                    "snapshots are taken on the user's share paths and "
                    "expire after 48 hours by default, and a major event "
                    "starts a grace timer before lockout. Taking them at "
                    "major and denying at critical is this twin's ordering."
                ),
                technical=(
                    f"Severity major. Protective snapshots on {reach} "
                    "shares (the suspect's group reach), none on projects. "
                    f"{at_snapshot} files already encrypted are encrypted "
                    "in those snapshots. 48 h default expiry per Superna; "
                    "snapshot-at-major ordering is the twin's."
                ),
                expert=(
                    f"Major. {reach} protective snapshots (suspect's reach "
                    f"only). {at_snapshot} files predate them."
                ),
            ),
            active_regions=_lit("snapshot", AUDIT, DETECTOR, SNAPSHOTS),
            cycle_cost=2,
            **_counters("snapshot"),
        ),
        IncidentState(
            step=5,
            phase="lockout",
            label="The account is cut off; the cluster keeps serving",
            description=L(
                novice=(
                    "This is the moment the product exists for. The case "
                    "reaches its highest level and the software blocks the "
                    "Finance B account from every shared folder. The "
                    "scrambling stops at once, because the criminal's "
                    "program is signed in as that account and now has no "
                    "way in. Look at the top row. One box has gone dark and "
                    "five are still lit. Finance A, who uses exactly the "
                    "same two folders, is still working in them. The "
                    "folders are all open and the storage system never "
                    "paused. The count of other people interrupted is "
                    f"zero. The cost is the other number: {total} files "
                    f"were scrambled in the {lag} seconds before the block "
                    "landed."
                ),
                plain=(
                    "Severity reaches critical and the detector locks "
                    "Finance B out: the account is denied on every share "
                    "it could reach. The encryption stops because its "
                    "session can no longer write. Five accounts still have "
                    "access, including Finance A, which has the same "
                    "permissions on the same shares. No share was closed "
                    "and no protocol was stopped. Bystanders interrupted: "
                    f"0. Files encrypted before the lock: {total}, over "
                    f"{lag} seconds. Both numbers are the product."
                ),
                standard=(
                    "The account is cut off, not the cluster. At critical "
                    "severity the detector denies Finance B on the shares "
                    "its groups reach, and deniedUsers is that one "
                    "identity. Finance A is in the same groups, on the "
                    "same shares, and is still lit: the lock is on the "
                    "identity, not on the share or the directory. Every "
                    "share and the cluster stay up. "
                    "unaffectedUsersInterrupted is 0, computed from the "
                    "denied list. The honest cost stands beside it: "
                    f"filesEncrypted froze at {total}, which is 8 files a "
                    f"second for the {lag} seconds between the first "
                    "encrypted file and the deny. A shorter threshold would "
                    "lower that number and raise the number of real people "
                    "locked out by mistake. Dell's wording is that the "
                    "bundle automatically locks affected user accounts; "
                    "the timings are illustrative."
                ),
                technical=(
                    "Severity critical: deny for Finance B on finance and "
                    "home. deniedUsers [user-4]; Finance A (same groups, "
                    "same shares) unaffected; all shares and the namespace "
                    "serving. unaffectedUsersInterrupted 0 (derived). "
                    f"filesEncrypted frozen at {total} = 8/s x {lag} s. "
                    "Threshold trades this number against false lockouts."
                ),
                expert=(
                    f"Critical: Finance B denied. 5/6 identities working, "
                    f"0 bystanders, {total} files in {lag} s."
                ),
            ),
            active_regions=_lit("lockout", AUDIT, DETECTOR, SNAPSHOTS),
            cycle_cost=3,
            **_counters("lockout"),
        ),
        IncidentState(
            step=6,
            phase="vaulthold",
            label="The vault's sync window arrives and the gap stays shut",
            description=L(
                novice=(
                    "About an hour has passed. On the right of the map is a "
                    "second storage system kept as a last-resort copy. It "
                    "is normally disconnected, and the strip between it "
                    "and everything else is that disconnection, called an "
                    "air gap. On a schedule the connection opens briefly, "
                    "fresh data is copied across, and it closes again. That "
                    "scheduled moment has just arrived, and nothing "
                    "happens. The gap and the vault stay dark. The "
                    "watching software still has an open case, and the "
                    "rule is that nothing crosses while it does. Otherwise "
                    f"the {total} scrambled files would be copied into the "
                    "one place meant to stay clean."
                ),
                plain=(
                    "The scheduled replication to the Airgap Vault is due. "
                    "It does not run. The vault's link opens only when the "
                    "Cybersecurity bundle reports no active threat, and an "
                    "event is still open. Without that rule the sync would "
                    f"carry {total} encrypted files into the isolated copy. "
                    "Neither the gap nor the vault is lit on this step. "
                    "Five accounts are still working; Finance B is still "
                    "denied."
                ),
                standard=(
                    "The vault's replication window arrives and is "
                    "skipped. Dell states the vault is accessible only "
                    "after the Cybersecurity bundle verifies there are no "
                    "active threats; eventOpen is true, so "
                    "vaultReplicationHeld is true and vaultLinkOpen is "
                    "false, and neither the gap nor the vault lights. "
                    "Replication copies whatever is there, and what is "
                    f"there includes {total} encrypted files. Worth saying "
                    "plainly: the gate is behavioural. It knows an account "
                    "is misbehaving; it does not certify the bytes, which "
                    "is the content question the DellCyberDetect twin asks "
                    "of PowerStore and PowerMax."
                ),
                technical=(
                    "Vault sync due; held. eventOpen true gives "
                    "vaultReplicationHeld true, vaultLinkOpen false. Gap "
                    f"and vault dark. Would otherwise replicate {total} "
                    "encrypted files. The gate is behavioural, not a "
                    "content verdict."
                ),
                expert="Vault window skipped: event open, link shut. Behavioural gate only.",
            ),
            active_regions=_lit("vaulthold", AUDIT, DETECTOR),
            cycle_cost=2,
            **_counters("vaulthold"),
        ),
        IncidentState(
            step=7,
            phase="triage",
            label="People read the event: which account, which files, when",
            description=L(
                novice=(
                    "Now people take over. The security team has been "
                    "alerted through their own monitoring system, shown at "
                    "the bottom of the map. They open the case and find a "
                    "list: the account involved, the files it touched, and "
                    "the times. That list comes from the same log the "
                    "watching software reads. It is a list of what the "
                    "account did, which is not quite the same as a list of "
                    "what is damaged, but for one account over eighty "
                    "seconds it is close enough to work from. Someone also "
                    "has to find the infected computer the password was "
                    "stolen from. The storage system cannot do that part."
                ),
                plain=(
                    "The event has reached the security team through "
                    "their SIEM. Administrators review it: the identity, "
                    "the files it wrote and renamed, and the timestamps, "
                    "all from the audit record. That list is what the "
                    f"restore will work from: {total} files on two shares. "
                    "It is a record of actions, not an inspection of "
                    "content. Meanwhile the workstation the credential "
                    "came from has to be found and cleaned, which is "
                    "outside the storage."
                ),
                standard=(
                    "Triage. The event is in the security team's SIEM, "
                    "and administrators read what the detector kept: the "
                    "identity, the files behind each signal, the actions "
                    "taken. The file list is an audit record of what that "
                    "account touched, so the scope of the restore is "
                    "known without scanning anything: "
                    f"filesAwaitingRestore is {total}. That works because "
                    "the attack was one loud account over one short "
                    "window. Encryption slow enough to stay under the "
                    "threshold would leave no event and no list, and "
                    "telling clean snapshots from damaged ones would then "
                    "need content analysis this suite does not do. Dell "
                    "says the bundle integrates with third-party SIEM, SOAR "
                    "and endpoint protection; the unbuilt DellMDR spec is "
                    "about the people on the receiving end."
                ),
                technical=(
                    "Event in the SIEM. Scope from the audit record: "
                    f"identity, {total} files, two shares, timestamps. No "
                    "scan needed for a single loud identity; a sub-threshold "
                    "attack would leave no list. Endpoint cleanup is out of "
                    "the storage's reach."
                ),
                expert=f"Triage from the audit record: {total} files, one identity. No content scan.",
            ),
            active_regions=_lit("triage", AUDIT, DETECTOR, SIEM),
            cycle_cost=3,
            **_counters("triage"),
        ),
        IncidentState(
            step=8,
            phase="restore",
            label="The damaged files are restored from snapshots",
            description=L(
                novice=(
                    "This is the longest part of the whole story. The block "
                    "took seconds; putting things right takes the "
                    "afternoon. Every scrambled file is replaced with an "
                    "earlier good version, and there are two places those "
                    f"come from. {recent} files were scrambled after the "
                    "safety snapshot was taken, so the snapshot holds them "
                    f"exactly as they were, seconds old. The other {older} "
                    "were scrambled before it, so they come from the last "
                    f"routine snapshot, which is {age} hours old in this "
                    "example. Any changes saved to those files during "
                    f"those {age} hours are lost. That adds up to all "
                    f"{total}. The five other accounts worked through all "
                    "of it."
                ),
                plain=(
                    "Restore, the longest stage. Each encrypted file is "
                    "replaced from a snapshot. The ledger has two lines. "
                    f"{recent} files were encrypted after the protective "
                    "snapshot, so it holds clean copies seconds old. "
                    f"{older} were encrypted before it and come from the "
                    f"last scheduled snapshot, {age} hours old here, "
                    "losing any edits made since. "
                    f"{recent} + {older} = {total}; nothing is left "
                    "encrypted. The lockout took seconds and this takes "
                    "hours, most of it people checking."
                ),
                standard=(
                    "The restore is the longest stage, and it is where the "
                    f"{lag}-second head start is paid for. The ledger "
                    f"closes exactly: {recent} files were encrypted after "
                    "the protective snapshots and are restored from them, "
                    f"clean and seconds old; {older} were encrypted before "
                    "and are restored from the last scheduled snapshot, "
                    f"{age} hours old in this trace, with whatever was "
                    f"saved to them in those hours lost. {recent} + {older} "
                    f"= {total} and filesAwaitingRestore is 0. Finance B "
                    "is still denied and the other five never stopped. How "
                    "much is lost here is decided by the snapshot "
                    "schedule, a OneFS setting, not by the suite."
                ),
                technical=(
                    f"Restore (max dwell). {recent} from the protective "
                    f"snapshots, {older} from the {age} h-old scheduled "
                    f"snapshot (edits since lost); sum {total}, awaiting 0. "
                    "RPO for the pre-snapshot files is the snapshot "
                    "schedule's."
                ),
                expert=(
                    f"Restore: {recent} from event snapshots + {older} from "
                    f"the {age} h scheduled one = {total}."
                ),
            ),
            active_regions=_lit("restore", SNAPSHOTS, DETECTOR),
            cycle_cost=6,
            **_counters("restore"),
        ),
        IncidentState(
            step=9,
            phase="reinstate",
            label="The account is cleaned and given its access back",
            description=L(
                novice=(
                    "The infected computer has been wiped and the person "
                    "in finance has a new password. An administrator tells "
                    "the software to restore the account, and the block on "
                    "the shared folders is lifted. All six boxes on the top "
                    "row are lit again. The case is closed. The block was "
                    "placed by software in seconds, but lifting it was a "
                    "decision a person made, after checking. For about "
                    "five hours one member of staff could not reach their "
                    "files, and that is the full extent of the outage: one "
                    "person, and the right one."
                ),
                plain=(
                    "The workstation is clean and the password is reset. "
                    "An administrator restores the user, which removes the "
                    "deny on its shares, and closes the event. Six of six "
                    "accounts have access. The lockout was automatic; the "
                    "reinstatement is a human decision. Total interruption "
                    "across the incident: one account for about five "
                    "hours, zero others, and no cluster downtime."
                ),
                standard=(
                    "Reinstatement. With the endpoint cleaned and the "
                    "credential reset, an administrator restores the user "
                    "and the deny entries come off; deniedUsers is empty "
                    "and the event is closed, so severity returns to none. "
                    "Locking was the software's decision and unlocking is "
                    "a person's, recorded in the event history. This is "
                    "also the path for a false positive, the honest "
                    "failure mode of behaviour detection: a legitimate bulk "
                    "job that looks like ransomware gets one account "
                    "locked until somebody restores it."
                ),
                technical=(
                    "Restore-user action: deny entries removed, event "
                    "closed, severity none, deniedUsers []. Human decision, "
                    "logged. Same path clears a false-positive lockout."
                ),
                expert="User restored by an admin; event closed; 6/6 with access.",
            ),
            active_regions=_lit("reinstate", AUDIT, DETECTOR),
            cycle_cost=1,
            **_counters("reinstate"),
        ),
        IncidentState(
            step=10,
            phase="vaultsync",
            label="With no event open, the air gap opens for one sync",
            description=L(
                novice=(
                    "Now that the case is closed, the disconnected backup "
                    "system on the right is allowed its copy. The strip "
                    "between the two sides lights up: the connection is "
                    "open. The restored files are copied across, and then "
                    "the connection is closed again until next time. This "
                    "is the only step in the whole story where that strip "
                    "is lit. The backup system is there for a much worse "
                    "day than this one, when the main system itself cannot "
                    "be trusted. Today it was never needed. It simply "
                    "waited until it was safe."
                ),
                plain=(
                    "The detector reports no active threat, so the Airgap "
                    "Vault's replication runs: the link opens, the "
                    "restored data is copied to the vault cluster, and the "
                    "link closes. This is the one step where the gap is "
                    "lit. The vault was not used for this recovery; "
                    "snapshots on the production cluster were enough. It "
                    "exists for the case where production is lost."
                ),
                standard=(
                    "The held sync runs. eventOpen is false, so "
                    "vaultReplicationHeld clears and vaultLinkOpen is true "
                    "for this step and no other; the gap and the vault "
                    "light together and go dark again. The vault took no "
                    "part in the recovery, which came from snapshots on "
                    "the production cluster. Its job is the day production "
                    "cannot be trusted at all, the scenario the "
                    "DellPowerProtect twin walks through for backup "
                    "copies. What crossed is data the detector saw no bad "
                    "behaviour around, which is a weaker statement than "
                    "data verified clean."
                ),
                technical=(
                    "No event: hold clears, link opens for one sync, then "
                    "closes. Gap and vault lit on this step only. Vault "
                    "unused in the recovery. Gate is absence of behavioural "
                    "signal, not content verification."
                ),
                expert="Event closed: one vault sync, gap lit once, then shut.",
            ),
            active_regions=_lit("vaultsync", DETECTOR, GAP, VAULT),
            cycle_cost=2,
            **_counters("vaultsync"),
        ),
        IncidentState(
            step=11,
            phase="resumed",
            label="Steady again: nobody else was interrupted",
            description=L(
                novice=(
                    "Back to an ordinary day. Six accounts are working, "
                    "the log is being read, the far-away spare system is "
                    "being kept up to date, and the gap to the backup is "
                    "closed. Here is the whole incident in numbers. Other "
                    "people interrupted: none, at any point. Minutes the "
                    "storage system was down: none. Files scrambled before "
                    f"the block: {total}, all put back, though {older} of "
                    f"them went back to how they were {age} hours earlier. "
                    "These figures are made up to show the shape of the "
                    "thing; the real ones depend on how fast an attack "
                    "runs and how the software is tuned. Dell does not "
                    "publish those timings."
                ),
                plain=(
                    "Steady state again. Totals for the incident: 0 "
                    "bystanders interrupted, 0 cluster downtime, 1 account "
                    f"denied for about five hours, {total} files encrypted "
                    f"before the lock, all restored, {older} of them from "
                    f"a snapshot {age} hours old. The counts and timings "
                    "are illustrative; Dell publishes no detection-time "
                    "figures for the suite. The vault is in sync and its "
                    "link is closed."
                ),
                standard=(
                    "Steady again. Across the incident "
                    "unaffectedUsersInterrupted never left 0 and the "
                    "cluster served on every step. The cost was "
                    f"{total} files encrypted in the {lag} seconds before "
                    f"the deny, all restored, {older} from a snapshot "
                    f"{age} hours old. Those figures are illustrative: "
                    "Dell publishes no detection or lockout timings, and "
                    "the detector's logic is not public. What the suite "
                    "does not cover is also part of the picture: a stolen "
                    "administrator who deletes the snapshots this recovery "
                    "used is OneFS's own problem, answered by SmartLock "
                    "and, from OneFS 9.12, Multi-Party Authorization; and "
                    "an attack quiet enough to stay under the threshold is "
                    "invisible to behaviour detection altogether."
                ),
                technical=(
                    "Steady. Incident totals: 0 bystanders, 0 downtime, 1 "
                    f"identity denied ~5 h, {total} files pre-lockout, "
                    f"{older} rolled back {age} h. All illustrative; no "
                    "published detection timings. Out of scope: privileged "
                    "snapshot deletion (SmartLock, MPA in OneFS 9.12) and "
                    "sub-threshold encryption."
                ),
                expert=(
                    f"Steady. 0 bystanders, 0 downtime, {total} files "
                    "pre-lockout (illustrative), all restored."
                ),
            ),
            active_regions=_lit("resumed", AUDIT, DETECTOR, DR),
            cycle_cost=1,
            **_counters("resumed"),
        ),
    ]
