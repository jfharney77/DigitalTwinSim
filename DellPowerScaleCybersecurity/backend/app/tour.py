"""The narrated tour of the PowerScale Cybersecurity Suite — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: nine beats that
start on the whole map, follow one stolen account down the data path, drop
beneath the cluster to the audit stream and the detector that reads it, come
back up for the lockout, look across the air gap, consider the attack that is
slow enough to pass, and end on the whole map.
The frontend player owns the clock; nothing here knows about time, IO or the
web (AST-checked in ``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``account-cut-off-not-the-cluster``: one identity is
denied, five keep working, and the cluster never stops. Every claim the
scripts make is one the engine, the anatomy or ``tests/test_engine.py``
already makes; the trace index named in each beat is the step whose
description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``PlatformAnatomy`` is unchanged:

    0  the data path and the vault side: identities, shares, the cluster,
       the air gap and the vault
    1  what hangs beneath the cluster: snapshots, the audit stream, the
       detector, the SIEM and the DR cluster
"""

from __future__ import annotations

from twinkit.tour import (
    TourChoice,
    TourQuestion,
    CameraTarget,
    Tour,
    TourPhoto,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .engine import (
    COMPROMISED,
    SHARES,
    T,
    T_FIRST_ENCRYPTED,
    USERS,
    clean_in_event_snapshot,
    files_encrypted_at,
    from_scheduled_snapshot,
    shares_reachable,
    working_users,
)
from .leveling import L
from .models import PlatformAnatomy
from .slow import DEFAULT_PROFILE, files_per_day

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "account-cut-off-not-the-cluster"

_PATH = 0
_BENEATH = 1

_PATH_KINDS = {"user", "share", "namespace", "gap", "vault"}


def layer_map(anatomy: PlatformAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    return {
        r.id: (_PATH if r.kind in _PATH_KINDS else _BENEATH)
        for r in anatomy.regions
    }


#: What each tour photo shows, as region ids: a step may show a photo only
#: while it lights at least one of them (checked in ``tests/test_tour.py``).
PHOTO_REGIONS: dict[str, tuple[str, ...]] = {
    "powerscale-f600-nodes": ("onefs",),
}


def _photos() -> list[TourPhoto]:
    """Licensed photographs, locked in ``photos.lock.json``; the strings are
    literals copied from ``scripts/fetch_images.py --show`` (docs/IMAGE_PIPELINE.md)."""
    return [
        TourPhoto(
            id="powerscale-f600-nodes",
            url="/photos/powerscale-f600-nodes-1600.webp",
            caption="Three Dell PowerScale F600 nodes racked as one small cluster. The suite in this twin is software; this is the kind of cluster it watches, and the one whose shares stay up while one account is locked out.",
            credit="Btrs · CC BY-SA 4.0 · Wikimedia Commons",
        ),
    ]


def build_tour(anatomy: PlatformAnatomy) -> Tour:
    """The Cybersecurity Suite tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    total = files_encrypted_at(T["lockout"])
    lag = T["lockout"] - T_FIRST_ENCRYPTED
    recent = clean_in_event_snapshot()
    older = from_scheduled_snapshot()
    reach = list(shares_reachable(COMPROMISED))
    still_working = working_users("lockout")
    night_one = files_per_day(DEFAULT_PROFILE, "rate")[0]
    total_day = sum(files_per_day(DEFAULT_PROFILE, "daily-total"))

    steps = [
        TourStep(
            id="one-cluster-many-identities",
            title="One cluster, many identities",
            script=L(
                novice=(
                    "This map shows a shared storage system, Dell's "
                    "PowerScale, on an ordinary day. Across the top are six "
                    "accounts, people and programs that open and save "
                    "files. Below them are three shared folders, and below "
                    "those the storage system that holds everything. All "
                    "six accounts are drawn the same, on purpose. Further "
                    "down, off the main path, sits add-on software that "
                    "reads a log of who did what. On the far right, behind "
                    "a gap, is a spare storage system kept disconnected. "
                    "This tour follows one attack and asks one question: "
                    "when one account turns hostile, who else gets hurt?"
                ),
                standard=(
                    "A PowerScale cluster on a working day. Six identities "
                    "across the top, three shares, and one OneFS file "
                    "system under all of them. Beneath the cluster, off the "
                    "data path: snapshots, the audit stream, and the "
                    "Cybersecurity bundle that reads it. Right of the full-"
                    "height strip is the Airgap Vault. The identities are "
                    "drawn identical because the detector has no list of "
                    "suspects. Nothing is denied."
                ),
                expert=(
                    "Six identities, three shares, one namespace. Detector "
                    "below, out of band. Vault right of the gap. Steady."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_PATH,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="encryption-looks-like-work",
            photo_id="powerscale-f600-nodes",
            title="A stolen account starts encrypting",
            script=L(
                novice=(
                    "We have moved in on the top of the map. The account "
                    "called Finance B has had its password stolen, and a "
                    "criminal's program is signed in as that person. It "
                    "has started scrambling files in the two shared "
                    "folders that account may use, finance and home, at "
                    "eight files a second in this example. To the storage "
                    "system, each of these is a valid request from a valid "
                    "account. Nothing has reacted yet. The watching "
                    "software does not stand in the doorway checking "
                    "requests. It reads the log afterwards, and so far the "
                    "log is only a few seconds long."
                ),
                standard=(
                    "Finance B's credential is stolen and ransomware is "
                    "encrypting through that session: finance and home, "
                    "the two shares its groups reach, at an illustrative 8 "
                    "files a second. Each operation is a valid request "
                    "from an authenticated identity. filesEncrypted is "
                    f"{files_encrypted_at(T['encrypt'])} and severity is "
                    "none. The detector is out of band and needs a pattern "
                    "before it can score one."
                ),
                expert=(
                    "Stolen session encrypting finance and home at 8 "
                    f"files/s. {files_encrypted_at(T['encrypt'])} gone, no "
                    "event."
                ),
            ),
            camera=frame(*USERS, *SHARES, "onefs"),
            region_ids=[COMPROMISED, *reach, "onefs"],
            layer_reveal=_PATH,
            trace_cursor=2,
            duration_ms=24_000,
        ),
        TourStep(
            id="watcher-beside-the-path",
            title="The watcher is beside the path, not in it",
            script=L(
                novice=(
                    "Now we are underneath the storage system. This is "
                    "where the watching software lives, and where it sits "
                    "explains everything else. The storage system writes a "
                    "log of each thing an account does, and the software "
                    "reads that log. File requests do not pass through it, "
                    "so it never slows anyone down. But it only hears "
                    "about a change after the change is made. Forty "
                    "seconds in, it has seen enough of the pattern to open "
                    "a case against Finance B. It has not looked inside a "
                    "single file. It is judging what the account does, not "
                    "what the files contain."
                ),
                standard=(
                    "Below the cluster. OneFS emits the audit stream, and "
                    "the Cybersecurity bundle reads it: per identity, "
                    "which paths were opened, written, renamed, and how "
                    "fast. It is drawn below the cluster because no "
                    "request passes through it, which costs users nothing "
                    "and costs the defender a head start. An event opens "
                    "at warning with filesEncrypted at "
                    f"{files_encrypted_at(T['signal'])}. The evidence is "
                    "behaviour. Nothing reads file contents, which is the "
                    "DellCyberDetect twin's method and is not announced "
                    "for PowerScale."
                ),
                expert=(
                    "Audit stream to detector, out of band. Warning at "
                    f"{files_encrypted_at(T['signal'])} files. Behaviour, "
                    "not content."
                ),
            ),
            camera=frame("onefs", "snapshots", "audit-stream", "detector", "siem"),
            region_ids=["onefs", "audit-stream", "detector"],
            layer_reveal=_BENEATH,
            trace_cursor=3,
            duration_ms=26_000,
        ),
        TourStep(
            id="snapshots-on-its-reach",
            title="Snapshots, only where that account can reach",
            script=L(
                novice=(
                    "The case has been raised a level. Before touching the "
                    "account, the software takes a snapshot, a frozen "
                    "picture of the files as they are right now. It does "
                    "this for two of the three shared folders: the two "
                    "Finance B can reach. The third folder is beyond that "
                    "account's reach, so it is left alone. From here on, "
                    "anything still unharmed can be got back exactly. The "
                    "snapshot is not a cure, though. Files scrambled "
                    "before this second are scrambled inside it as well, "
                    "and those will need an older copy."
                ),
                standard=(
                    "Severity major. Protective snapshots are taken on "
                    "finance and home, the shares the suspect identity "
                    "reaches, and not on projects: protectiveSnapshots is "
                    "2, not 3. The response is scoped by the account from "
                    "this step on. "
                    f"{files_encrypted_at(T['snapshot'])} files were "
                    "encrypted before the snapshots and are encrypted "
                    "inside them. In Superna's documentation these "
                    "snapshots expire after 48 hours by default."
                ),
                expert=(
                    "Major: 2 protective snapshots, suspect's reach only. "
                    f"{files_encrypted_at(T['snapshot'])} files predate them."
                ),
            ),
            camera=frame(*SHARES, "onefs", "snapshots", "audit-stream"),
            region_ids=[*reach, "onefs", "snapshots"],
            layer_reveal=_BENEATH,
            trace_cursor=4,
            duration_ms=22_000,
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer (spec 29).
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The stolen account is called Finance B. Another "
                        "person, Finance A, belongs to the same groups "
                        "and uses the same shared folders. In a moment "
                        "the software will act against the attack. What "
                        "do you think happens to Finance A?"
                    ),
                    standard=(
                        "Finance A is in the same groups as the stolen "
                        "account and works on the same shares. When the "
                        "lockout lands, what happens to Finance A?"
                    ),
                    expert=(
                        "Finance A shares Finance B's groups and shares. "
                        "Effect of the lockout on Finance A?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "Finance A is locked out as well, because the "
                            "software shuts the two shared folders that "
                            "the attacker was using"
                        ),
                        standard=(
                            "Finance A is locked out too, because the "
                            "lock is placed on the two shares the "
                            "attacker reached"
                        ),
                        expert=(
                            "Denied too; the lock is per share"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "Finance A can still open files but cannot "
                            "save any changes until the attack has been "
                            "cleaned up"
                        ),
                        standard=(
                            "Finance A is held read-only on those shares "
                            "until the event is closed"
                        ),
                        expert=(
                            "Read-only until the event closes"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "Nothing happens to Finance A, who carries on "
                            "working. Only the Finance B account is "
                            "refused, because the lock is put on the "
                            "account and not on the folders"
                        ),
                        standard=(
                            "Nothing: Finance A keeps working, because "
                            "only the Finance B identity is denied and "
                            "the shares keep serving"
                        ),
                        expert=(
                            "Unaffected; the deny is on the Finance B "
                            "identity only"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "One account is refused and nothing else changes. "
                        "The software refuses Finance B on the shared "
                        "folders its groups can reach. Finance A is in "
                        "the same groups, on the same folders, and is "
                        "still working, because the lock is on the "
                        "account. Every shared folder and the whole "
                        "storage system keep serving. The count of other "
                        "people interrupted is 0. The price is the files "
                        "scrambled before the lock arrived."
                    ),
                    standard=(
                        "At critical severity the detector denies Finance "
                        "B on the shares its groups reach. Finance A is "
                        "in the same groups, on the same shares, and is "
                        "still lit: the lock is on the identity. Every "
                        "share and the cluster keep serving. "
                        "unaffectedUsersInterrupted is 0, computed from "
                        "the denied list. The cost is the files encrypted "
                        "before the deny."
                    ),
                    expert=(
                        "Critical: Finance B denied on its reachable "
                        "shares; Finance A, same groups, still lit. "
                        "Shares and cluster serving. "
                        "unaffectedUsersInterrupted 0."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The account is cut off, not the cluster",
            script=L(
                novice=(
                    "This is the moment the product exists for. The "
                    "software has blocked the Finance B account from every "
                    "shared folder, and the scrambling has stopped. Look "
                    "along the top row. One box is dark and five are lit. "
                    "Finance A, right beside it, uses exactly the same two "
                    "folders and is still working in them. No folder was "
                    "closed. The storage system did not pause. The number "
                    "of other people interrupted is zero. The cost is the "
                    f"other number: {total} files were scrambled in the "
                    f"{lag} seconds before the block landed, because the "
                    "software reads the log after the fact."
                ),
                standard=(
                    "One account is denied and nothing else changes. At "
                    "critical severity the detector denies Finance B on the "
                    "shares its groups reach. Five identities are still lit, "
                    "Finance A among them, in the same groups on the same "
                    "shares: the lock is on the identity. Every share and "
                    "the cluster keep serving. unaffectedUsersInterrupted "
                    "is 0, computed from the denied list. The cost is "
                    f"filesEncrypted, frozen at {total}: 8 files a second "
                    f"for {lag} seconds. Dell says the bundle "
                    "automatically locks affected user accounts; the "
                    "timings here are illustrative."
                ),
                expert=(
                    "Critical: Finance B denied on its shares. 5 of 6 "
                    f"working, 0 bystanders, {total} files in {lag} s."
                ),
            ),
            camera=frame(*USERS, *SHARES, "onefs"),
            region_ids=[*still_working, *SHARES, "onefs"],
            layer_reveal=_BENEATH,
            trace_cursor=5,
            duration_ms=30_000,
        ),
        TourStep(
            id="vault-stays-shut",
            title="The vault will not take a copy yet",
            script=L(
                novice=(
                    "Over on the right is the spare storage system, kept "
                    "disconnected behind the tall strip, which is called "
                    "an air gap. On a schedule the connection opens, fresh "
                    "data is copied over, and it closes. That scheduled "
                    "time has now come, and nothing happens. The strip "
                    "stays dark. The watching software still has its case "
                    "open, and while it does, nothing may cross. If the "
                    f"copy had gone ahead, {total} scrambled files would "
                    "now be sitting in the one place meant to stay clean."
                ),
                standard=(
                    "The Airgap Vault's replication window arrives and is "
                    "skipped. Dell states the vault is accessible only "
                    "after the Cybersecurity bundle verifies there are no "
                    "active threats. eventOpen is true, so "
                    "vaultReplicationHeld is true and the gap and the "
                    "vault stay dark. The gate is behavioural: it knows an "
                    "account is misbehaving, and does not certify bytes."
                ),
                expert="Vault window skipped while the event is open. Gap dark. Behavioural gate.",
            ),
            camera=frame("audit-stream", "detector", "air-gap", "vault"),
            region_ids=["detector"],
            layer_reveal=_BENEATH,
            trace_cursor=6,
            duration_ms=22_000,
        ),
        TourStep(
            id="cleanup-is-the-long-part",
            title="The cleanup is the long part",
            script=L(
                novice=(
                    "The block took seconds. Putting things right takes "
                    "the afternoon, and it is the longest step in the "
                    "story. Each scrambled file is replaced by an earlier "
                    f"good version. {recent} of them were scrambled after "
                    "the safety snapshot, so it holds them exactly as they "
                    f"were. The other {older} were scrambled before it and "
                    "come from the last routine snapshot, six hours old in "
                    "this example, so six hours of changes to those files "
                    f"are lost. Together that is all {total}. Meanwhile "
                    "the other five accounts have been working the whole "
                    "time."
                ),
                standard=(
                    "The restore, the longest stage. The ledger closes "
                    f"exactly: {recent} files encrypted after the "
                    "protective snapshots come back from them, seconds "
                    f"old; {older} encrypted before come from the last "
                    "scheduled snapshot, six hours old here, and lose the "
                    f"edits since. {recent} + {older} = {total}. How much "
                    "is lost is set by the snapshot schedule, not by the "
                    "suite. Five identities worked through it."
                ),
                expert=(
                    f"Restore, max dwell: {recent} from event snapshots + "
                    f"{older} from the scheduled one = {total}."
                ),
            ),
            camera=frame(*SHARES, "onefs", "snapshots", "audit-stream"),
            region_ids=[*reach, "onefs", "snapshots"],
            layer_reveal=_BENEATH,
            trace_cursor=8,
            duration_ms=24_000,
        ),
        TourStep(
            id="slow-enough-to-pass",
            title="Slow enough to pass under the limit",
            script=L(
                novice=(
                    "Now suppose the attacker is patient. The software "
                    "counts changes, and its limit has to sit above the "
                    "owner's own big copies, or the owner gets locked out. "
                    "Stay under the limit and no alarm is raised. With one "
                    f"limit for every hour, about {night_one:,} files can be "
                    "scrambled in a single night. No alarm means this copy "
                    "to the spare system goes ahead, damage and all. A lower "
                    "night limit and a daily total cut the pace to about "
                    f"{total_day:,} files a day. All of these numbers are "
                    "estimates built on a guess about how the owner works."
                ),
                standard=(
                    "A patient attacker never trips a count threshold that "
                    "has to clear the owner's own rare copy bursts. Under "
                    f"one one-hour limit about {night_one:,} files a night go "
                    "unseen, no event opens and the vault takes them on "
                    "schedule. A night threshold and a daily total bring the "
                    f"pace to about {total_day:,} a day. Estimates from a "
                    "counts-only model, not Dell's detector."
                ),
                expert=(
                    f"Sub-threshold: ~{night_one:,}/night on one 1 h limit, "
                    f"~{total_day:,}/day with night and daily limits. No "
                    "event, vault syncs. Estimates."
                ),
            ),
            camera=frame(*USERS, "onefs", "audit-stream", "detector", "air-gap", "vault"),
            region_ids=["detector", "air-gap", "vault"],
            layer_reveal=_BENEATH,
            trace_cursor=10,
            duration_ms=28_000,
        ),
        TourStep(
            id="nobody-else-interrupted",
            title="Back to work, and what this did not cover",
            script=L(
                novice=(
                    "Back to the whole picture. The infected computer was "
                    "cleaned, the account was given its access back by a "
                    "person, and the spare system took its copy once the "
                    "case was closed. Across the whole incident nobody "
                    "else was interrupted and the storage system never "
                    f"stopped. {total} files were scrambled and all were "
                    "put back. Two things this software does not do. It "
                    "cannot see a slow, quiet attack that never trips its "
                    "alarm. And it does not stop a stolen administrator "
                    "account from deleting snapshots; the storage system "
                    "has separate protections for that. The numbers in "
                    "this tour are examples, not Dell's figures."
                ),
                standard=(
                    "Steady again. The user was restored by an "
                    "administrator, and the vault synced once the event "
                    "closed. unaffectedUsersInterrupted stayed 0 and the "
                    f"cluster served throughout; {total} files were "
                    "encrypted and restored. Outside this product's reach: "
                    "encryption slow enough to stay under the threshold, "
                    "and a stolen administrator deleting snapshots, which "
                    "OneFS answers with SmartLock and, from 9.12, "
                    "Multi-Party Authorization. Counts and timings are "
                    "illustrative; Dell publishes none."
                ),
                expert=(
                    f"Steady. 0 bystanders, 0 downtime, {total} files "
                    "restored. Blind to sub-threshold attacks; admin theft "
                    "is OneFS's (SmartLock, MPA)."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[*USERS, *SHARES, "onefs", "audit-stream", "detector", "dr-cluster"],
            layer_reveal=_PATH,
            trace_cursor=11,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="powerscale-cybersecurity-tour",
        title="The account is cut off, not the cluster",
        intro=L(
            novice=(
                "A guided walk through one ransomware attack on a shared "
                "storage system, narrated beat by beat. Sit back and watch, "
                "or pause and click anything to look closer; the tour waits "
                "for you."
            ),
            standard=(
                "A narrated walk through one ransomware incident on a "
                "PowerScale cluster. Watch it play, or pause and explore; "
                "Resume tour brings the camera back."
            ),
            expert="Narrated incident walk-through. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=_photos(),
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: PlatformAnatomy) -> TourResponse:
    """The ``GET /api/tour`` payload: the tour plus the layer map and bounds."""
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
