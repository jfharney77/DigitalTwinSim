"""Map data: a PowerScale cluster drawn as a data path with a watcher beside it.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized. It is a logical map, not a picture of any hardware.

Top to bottom, the left two-thirds of the map is the path a file request
takes and then what hangs off the cluster:

* six **identities** in one row, drawn identical — people and service
  accounts doing file I/O;
* three **shares**, the doors those identities come through;
* the **OneFS cluster**, one file system under every share;
* beneath it, off the path, the cluster's **snapshots** and the **audit
  stream** it emits;
* and along the bottom the things that read or act on those: the
  **detector** (the suite's Cybersecurity bundle) under the audit stream, the
  security team's **SIEM**, and the Disaster Recovery bundle's **failover
  cluster**.

To the right, a full-height strip is the **air gap**, and beyond it the
**vault** cluster.

The geometry lessons, all pinned by tests: no identity is drawn differently
from another (the lock falls on whichever one misbehaves); identities sit
above shares above the cluster, and nothing else is in that column of
travel; the detector is below the cluster and reads the audit stream, so it
is not in the data path — which is why it costs no latency and also why
files are lost before it acts; and the vault is strictly right of a gap that
spans the whole height of production.
"""

from __future__ import annotations

from .leveling import L
from .models import PlatformAnatomy, PlatformRegion, Photo, SourceLink, Stat

#: A licensed photograph, locked in ``photos.lock.json`` (docs/IMAGE_PIPELINE.md).
PHOTO_POWERSCALE_F600_NODES = Photo(
    url="/photos/powerscale-f600-nodes-1600.webp",
    caption="Three Dell PowerScale F600 nodes racked as one small cluster. The suite in this twin is software; this is the kind of cluster it watches, and the one whose shares stay up while one account is locked out.",
    credit="Btrs · CC BY-SA 4.0 · Wikimedia Commons",
)

PLATFORM_ILLO = Photo(
    url="/powerscale-cybersecurity-lockout.svg",
    caption=(
        "The lockout, schematically: six identities reach one cluster "
        "through shares; one is denied at the share; the detector that "
        "ordered it sits beside the path, reading the audit stream."
    ),
    credit="Schematic illustration by this project — not a Dell product image",
)

#: (id, label, who they are)
_USERS = (
    ("user-1", "Design A", "A designer working in the projects share and a home directory."),
    ("user-2", "Design B", "A second designer, in the same directory groups as Design A."),
    ("user-3", "Finance A", "A finance analyst with the finance share and a home directory. This account is in exactly the same groups as Finance B, and reaches exactly the same shares."),
    ("user-4", "Finance B", "A finance analyst whose password is stolen in the trace. The account, not the person, is what the detector acts on."),
    ("user-5", "Research", "A research workstation account reading and writing the projects share."),
    ("user-6", "HR", "A human-resources account that uses only its home directory."),
)

_USER_NOTE = (
    " Six identities is illustrative; a real cluster serves thousands. They "
    "are drawn identical on purpose: the detector has no list of suspects, "
    "and the lock falls on whichever account's behaviour crosses the "
    "threshold. An honest limit from Superna's documentation of the engine "
    "Dell has sold for PowerScale since 2021: the root account cannot be "
    "locked out with a deny permission, so shares run as root have no "
    "per-account lockout."
)


def _user(i: int, rid: str, label: str, what: str) -> PlatformRegion:
    return PlatformRegion(
        id=rid, kind="user", label=label,
        x=4 + 11 * i, y=3, w=9, h=7,
        description=what + _USER_NOTE,
    )


def _share(i: int, rid: str, label: str, what: str) -> PlatformRegion:
    return PlatformRegion(
        id=rid, kind="share", label=label,
        x=4 + 22 * i, y=15, w=20, h=7,
        description=what,
    )


ANATOMY = PlatformAnatomy(
    id="powerscale-cybersecurity-suite",
    name="PowerScale Cybersecurity Suite · the account is cut off, not the cluster",
    vendor="Dell Technologies",
    form_factor="Software for PowerScale clusters: three bundles (Cybersecurity, Airgap Vault, Disaster Recovery); the vault and the failover target are further PowerScale clusters",
    generation="PowerScale Cybersecurity Suite · described by Dell in August 2025 · runs beside OneFS, not inside the data path",
    year=2025,
    width=100,
    height=64,
    overview=L(
        novice=(
            "A company's shared files often live on one large storage "
            "system that hundreds of people use at once. Dell's is called "
            "PowerScale. Ransomware is software that scrambles files and "
            "demands payment to unscramble them, and it usually arrives by "
            "stealing one person's password and then working through every "
            "file that person is allowed to open. The PowerScale "
            "Cybersecurity Suite is add-on software that watches a running "
            "log of who opened, changed and renamed which files. When one "
            "account starts behaving like ransomware, the software blocks "
            "that one account from the shared folders. Everyone else carries "
            "on, and the storage system itself is never switched off. The "
            "map shows six accounts across the top, the shared folders they "
            "come through, and the storage system below them. The watching "
            "software sits at the bottom, off to the side of that path. It "
            "reads the log after things happen, so it slows nobody down, "
            "but it also means some files are already scrambled by the time "
            "it acts. This twin counts both: bystanders interrupted, which "
            "stays at zero, and files scrambled before the block, which "
            "does not. On the right, behind a gap, is a second storage "
            "system kept disconnected as a last-resort copy."
        ),
        plain=(
            "PowerScale is Dell's scale-out NAS (network-attached storage): "
            "one cluster, one file system, many users. The Cybersecurity "
            "Suite is three software bundles for it. The Cybersecurity "
            "bundle reads the cluster's audit stream, a log of file opens, "
            "writes, renames and deletes per user, looks for ransomware-like "
            "behaviour, and locks the account responsible. The Airgap Vault "
            "keeps an isolated copy on a second cluster whose link is "
            "normally closed. The Disaster Recovery bundle fails the whole "
            "service over to another cluster. This twin follows one "
            "incident. A stolen account encrypts files; the detector raises "
            "an event, takes snapshots, and denies that account on every "
            "share. The other five accounts keep working and the cluster "
            "never stops serving. The detector is drawn below the data "
            "path because it is not in it, which is why some files are "
            "encrypted before the lock lands."
        ),
        standard=(
            "The PowerScale Cybersecurity Suite is three software bundles "
            "Dell described in August 2025 for PowerScale clusters. The "
            "Cybersecurity bundle monitors user and file-access behaviour "
            "and, in Dell's words, automatically locks affected user "
            "accounts; the Airgap Vault holds an isolated copy that is "
            "reachable only after the Cybersecurity bundle reports no active "
            "threat; the Disaster Recovery bundle syncs data and "
            "configuration and automates failover. The one idea this twin "
            "follows is the unit of response: the account is cut off, not "
            "the cluster. Detection is behavioural, read from the audit "
            "stream OneFS emits, so the detector sits beside the data path "
            "and adds nothing to a file operation. The price of that "
            "position is on the map too: it learns of a write after the "
            "write, so filesEncrypted is above zero by the time the lock "
            "lands, and those files come back from snapshots. "
            "unaffectedUsersInterrupted is 0 on every step and is computed "
            "from the list of denied accounts. This is not the DellCyberDetect "
            "twin's method: nothing here reads file contents, and Dell has "
            "not announced Cyber Detect for PowerScale. Dell's blog does not "
            "name who builds the detection engine; the mechanics drawn here "
            "follow Superna's documentation of the Ransomware Defender "
            "product Dell has sold for PowerScale since 2021, and the "
            "counts and timings are illustrative."
        ),
        technical=(
            "Three bundles over OneFS: Cybersecurity (behaviour analytics on "
            "the protocol audit stream, per-identity lockout, protective "
            "snapshots, SIEM/SOAR hooks), Airgap Vault (replication link "
            "opened only when no event is active) and Disaster Recovery "
            "(data and config sync, automated failover, 30+ readiness "
            "checks per Dell). Out-of-band detection: zero added latency, "
            "nonzero files encrypted before lockout. Response unit is the "
            "identity: deny on the shares its directory groups reach, on "
            "every managed cluster. unaffectedUsersInterrupted is derived "
            "from deniedUsers and constrained to 0. No content inspection; "
            "the clean-copy question is answered from the audit record of "
            "what the account touched, not from the bytes. Engine maker "
            "unnamed by Dell; mechanics per Superna's documentation; "
            "thresholds and timings illustrative."
        ),
        expert=(
            "Audit-stream behaviour analytics, out of band. Response: deny "
            "one identity on its shares; cluster keeps serving. Bystanders "
            "interrupted 0 (derived); files encrypted before lockout > 0. "
            "Vault link gated on no active event. No content analysis."
        ),
    ),
    regions=[
        *[_user(i, rid, label, what) for i, (rid, label, what) in enumerate(_USERS)],
        _share(
            0, "share-projects", "Share: projects",
            "An SMB share (SMB, Server Message Block, is the Windows "
            "file-sharing protocol; NFS exports and S3 buckets are the other "
            "doors) onto the projects directory. Three identities reach it. "
            "The stolen account is not in its group, so the detector takes "
            "no snapshot here and applies no deny here: the response follows "
            "the account's own reach."
        ),
        _share(
            1, "share-finance", "Share: finance",
            "The share onto the finance directory. Finance A and Finance B "
            "both reach it. During the lockout the deny entry is for one "
            "account; the share stays up and Finance A keeps using it."
        ),
        _share(
            2, "share-home", "Share: home",
            "Home directories. Five of the six identities reach it, the "
            "stolen account among them, so it is the second share the "
            "ransomware damages and the second the detector snapshots."
        ),
        PlatformRegion(
            id="onefs", photo=PHOTO_POWERSCALE_F600_NODES, kind="namespace", label="PowerScale cluster · OneFS: one file system",
            x=4, y=27, w=64, h=9,
            description=(
                "The PowerScale cluster running OneFS: every node serves "
                "every share out of one file system (the DellPowerScale twin "
                "is about that namespace and how it grows). Nothing in this "
                "trace takes it offline, pauses a protocol or fails it over. "
                "Its own hardening is separate from the suite and worth "
                "knowing: SmartLock makes directories write-once (WORM), and "
                "OneFS 9.12 added Multi-Party Authorization, which requires "
                "a second administrator's approval for certain privileged "
                "actions, and Root Lockdown Mode. Those protect against a "
                "stolen administrator; this trace is about a stolen user."
            ),
        ),
        PlatformRegion(
            id="snapshots", kind="snapshot", label="Snapshots",
            x=4, y=41, w=30, h=8,
            description=(
                "OneFS snapshots: point-in-time, read-only views of a "
                "directory tree that cost space only as files change. Two "
                "sets matter here. Scheduled snapshots are taken on a timer "
                "(the trace assumes the last one is hours old). Protective "
                "snapshots are taken by the detector on the shares the "
                "suspect account can reach when an event escalates; in "
                "Superna's documentation they expire after 48 hours by "
                "default. A protective snapshot is not automatically clean: "
                "anything encrypted before it was taken is encrypted inside "
                "it."
            ),
        ),
        PlatformRegion(
            id="audit-stream", kind="audit", label="Audit stream",
            x=38, y=41, w=30, h=8,
            description=(
                "The record OneFS emits of protocol operations: which "
                "identity opened, read, wrote, renamed or deleted which "
                "path, and when. It is the detector's only input. It "
                "describes what was done, not what the bytes now contain, "
                "and it reaches the detector after the operation has "
                "completed."
            ),
        ),
        PlatformRegion(
            id="dr-cluster", kind="dr", label="DR cluster",
            x=4, y=54, w=16, h=8,
            description=(
                "The Disaster Recovery bundle's target: a second PowerScale "
                "cluster kept in step with data and with configuration such "
                "as quotas and snapshot schedules, with automated failover "
                "and failback and, Dell says, over 30 readiness checks. It "
                "answers a different question from the rest of this map: "
                "the site is gone, not the account is hostile. The trace "
                "never fails over, and replication is no defence against "
                "ransomware on its own, since it copies encrypted files as "
                "faithfully as clean ones."
            ),
        ),
        PlatformRegion(
            id="siem", kind="siem", label="SIEM / SOAR",
            x=23, y=54, w=11, h=8,
            description=(
                "The security team's own tooling. A SIEM (security "
                "information and event management) collects alerts; a SOAR "
                "(security orchestration, automation and response) acts on "
                "them. Dell says the Cybersecurity bundle integrates with "
                "third-party SIEM, SOAR and endpoint protection platforms. "
                "The storage can deny the account; cleaning the workstation "
                "the password was stolen from is someone else's job, and "
                "this is how they hear about it."
            ),
        ),
        PlatformRegion(
            id="detector", kind="detector", label="Cybersecurity bundle · behaviour detector",
            x=38, y=54, w=30, h=8,
            description=(
                "The suite's Cybersecurity bundle. It reads the audit "
                "stream, runs behaviour detectors over groups of file "
                "events per identity, and when enough fire it raises an "
                "event, takes snapshots and locks the account. It runs "
                "beside the cluster, not in front of it, so no file "
                "operation waits for it. Dell's blog does not name the "
                "engine's maker. In Superna's documentation for Ransomware "
                "Defender, the product Dell has sold for PowerScale since "
                "2021, the detector logic is not published, events carry "
                "warning, major and critical signal counts, a critical "
                "event locks out at once and a major one after a grace "
                "timer an administrator can stop. The thresholds and "
                "timings in the trace are illustrative."
            ),
        ),
        PlatformRegion(
            id="air-gap", kind="gap", label="Air gap",
            x=73, y=3, w=4, h=59,
            description=(
                "An operational air gap: the replication link between "
                "production and the vault, closed except during a sync. "
                "Dell states that the vault is accessible only after the "
                "Cybersecurity bundle verifies there is no active threat. "
                "In the trace the link opens once, after the event is "
                "closed. The DellPowerProtect twin draws the same "
                "discipline for backup copies; this is the file-system "
                "version of it."
            ),
        ),
        PlatformRegion(
            id="vault", kind="vault", label="Airgap Vault",
            x=81, y=22, w=16, h=20,
            description=(
                "A separate PowerScale cluster holding an isolated copy of "
                "the data, managed by the suite's Airgap Vault bundle. It is "
                "the answer for a worse day than the one in this trace: "
                "production itself is lost or cannot be trusted. Its value "
                "depends on what is let across, which is why the sync waits "
                "for the detector. That check is behavioural: it says no "
                "account is misbehaving now, not that every byte crossing "
                "is clean."
            ),
        ),
    ],
    stats=[
        Stat(label="What it is", value="Three software bundles for PowerScale: Cybersecurity, Airgap Vault, Disaster Recovery (Dell)"),
        Stat(label="Described by Dell", value="Dell blog, August 27, 2025; sold through Dell and partners. Dell's post gives no version or general-availability date"),
        Stat(label="Detection", value="Monitors user and file-access behaviour (Dell). Behavioural, from the audit stream; no file contents are read"),
        Stat(label="Response", value="Automatically locks affected user accounts and suspends questionable data activity (Dell); can halt replication"),
        Stat(label="Vault rule", value="Accessible only after the Cybersecurity bundle verifies no active threats (Dell)"),
        Stat(label="Disaster recovery", value="Data and configuration sync, automated failover and failback, over 30 readiness checks (Dell)"),
        Stat(label="Detection engine maker", value="Not named in Dell's post. Mechanics here follow Superna's Ransomware Defender documentation; that it is the same engine is this twin's inference"),
        Stat(label="Protective snapshot expiry", value="48 hours by default (Superna documentation)"),
        Stat(label="OneFS hardening, separate from the suite", value="SmartLock WORM; Multi-Party Authorization and Root Lockdown Mode in OneFS 9.12 (Dell release notes)"),
        Stat(label="In this twin", value="6 identities, 3 shares, 640 files encrypted before lockout, 0 bystanders interrupted — all illustrative except the last, which is computed"),
    ],
    photo=PLATFORM_ILLO,
    sources=[
        SourceLink(
            label="Dell blog — Strengthen Your Defenses with the PowerScale Cybersecurity Suite, August 27, 2025 (the three bundles; account lockout; vault gating; 30+ readiness checks)",
            url="https://www.dell.com/en-us/blog/strengthen-your-defenses-with-the-powerscale-cybersecurity-suite",
        ),
        SourceLink(
            label="Dell — PowerScale OneFS 9.12.0.0 release notes, new features (Multi-Party Authorization, Secure Snapshots, Root Lockdown Mode, S3 Data Protection Mode)",
            url="https://www.dell.com/support/manuals/en-us/isilon-onefs/ifs-pub-onefs-release-notes-91200/new-features?guid=guid-88a29c80-4d3e-448d-900d-7da75d0fa0d2&lang=en-us",
        ),
        SourceLink(
            label="Superna — Ransomware Defender administration guide, security event definitions (signals, per-user lockout by directory group, snapshots on that user's shares, 48-hour expiry)",
            url="https://manuals.supernaeyeglass.com/project-eyeglass-administration-guides/HTML/ransomware-signal-strengths-detailed-explanation.html",
        ),
        SourceLink(
            label="Dell — solution brief H19767, unstructured data storage cybersecurity (PDF; could not be parsed by this project, known from search excerpts only)",
            url="https://www.delltechnologies.com/asset/en-sg/products/storage/briefs-summaries/h19767-sb-unstructured-data-storage-cybersecurity.pdf",
        ),
        SourceLink(
            label="Unstructured Data Tips — OneFS Multi-party Authorization (not opened: certificate error; known from search excerpts only)",
            url="http://www.unstructureddatatips.com/onefs-multi-party-authorization/",
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
INCIDENT_INTRO_TITLE = L(
    novice="One stolen password, one account blocked, and nobody else interrupted",
    plain="One account locked out; the cluster keeps serving",
    standard="The account is cut off, not the cluster",
    technical="Per-identity lockout from audit-stream behaviour analytics",
    expert="unaffectedUsersInterrupted = 0; filesEncrypted > 0",
)

INCIDENT_INTRO = L(
    novice=(
        "Watch one ransomware attack on a shared storage system from start "
        "to finish. Six accounts are working. A criminal signs in with one "
        "person's stolen password and starts scrambling files. The watching "
        "software notices from the activity log, takes a safety copy, and "
        "blocks that one account. Look at two numbers on the right. The "
        "first is how many other people were interrupted, and it stays at "
        "zero. The second is how many files were scrambled before the block, "
        "and it does not: the software reads the log after the fact. The "
        "longest step is the cleanup afterwards, when those files are put "
        "back from earlier copies."
    ),
    plain=(
        "The trace is one ransomware incident on a PowerScale cluster. A "
        "stolen account encrypts files on the two shares it can reach. The "
        "Cybersecurity bundle sees the behaviour in the audit stream, opens "
        "an event, takes protective snapshots and denies that account on "
        "every share. Five other accounts keep working throughout. The "
        "vault's replication stays shut until the event is closed. The "
        "counters show the benefit (0 bystanders interrupted) and the cost "
        "(640 files encrypted before the lock, illustrative), and the "
        "restore that pays that cost back is the longest stage."
    ),
    standard=(
        "The trace is one incident. Six identities work on three shares of "
        "one OneFS cluster. One account's credentials are stolen and it "
        "starts encrypting what its directory groups can reach. The "
        "detector reads the audit stream, so it sees the behaviour only "
        "after the first files are gone; it raises an event, snapshots the "
        "shares that account reaches, and denies the account on them. "
        "unaffectedUsersInterrupted exists to be 0 and is computed from the "
        "denied list on every step; another account in the very same groups "
        "keeps working on the very same shares. filesEncrypted is the "
        "honest cost, frozen at the lockout and paid back in the restore, "
        "the longest stage. The air gap opens once, after the event closes. "
        "Counts, thresholds and timings are illustrative."
    ),
    technical=(
        "Steps 0-2: steady, credential theft, encryption below threshold. "
        "3-5: warning, major with protective snapshots, critical with "
        "per-identity deny (the signature step). 6: vault window held. "
        "7-9: triage, restore (max dwell; ledger: event-snapshot restores + "
        "scheduled-snapshot restores = filesEncrypted), reinstate. 10: one "
        "vault sync. unaffectedUsersInterrupted is derived from deniedUsers "
        "and constrained to 0."
    ),
    expert=(
        "Stolen identity, audit-stream detection, deny on its shares. "
        "0 bystanders; 640 files pre-lockout (illustrative); restore is the "
        "long stage; vault link gated on event closed."
    ),
)
