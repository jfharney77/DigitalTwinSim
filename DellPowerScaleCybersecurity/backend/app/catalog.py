"""Capability catalog for the PowerScale Cybersecurity Suite twin — backend
data, not frontend code, exactly like the other twins. Categories map onto
the map's regions via ``region_ids`` so the UI can light up where an option
lives. Copy is written for a technically skilled reader new to NAS security:
audit stream, SMB share, snapshot, air gap, SmartLock and Multi-Party
Authorization are spelled out on first use. Dell's statements come from its
August 2025 blog post and the OneFS 9.12 release notes; mechanics Dell does
not describe are attributed to Superna's documentation of Ransomware
Defender, and what neither states is said to be unstated."""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_USERS = ["user-1", "user-2", "user-3", "user-4", "user-5", "user-6"]
_SHARES = ["share-projects", "share-finance", "share-home"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="suite",
        name="The suite and its bundles",
        blurb=(
            L(
                standard=(
                    "Three software bundles for PowerScale clusters, which Dell "
                    "says can be taken together or separately."
                ),
                novice=(
                    "The suite is three separate pieces of software for "
                    "PowerScale storage clusters. Dell calls each piece a "
                    "bundle, and says a customer can buy all three or "
                    "just some."
                ),
                expert=(
                    "Three bundles, together or separately per Dell."
                ),
            )
        ),
        limits="Dell's post gives no version numbers, licensing terms or general-availability date; ask Dell or a partner",
        region_ids=["detector", "vault", "dr-cluster"],
        options=[
            CatalogOption(
                id="suite-full",
                name="All three bundles",
                summary=(
                    "Cybersecurity, Airgap Vault and Disaster Recovery "
                    "together, each aware of the others."
                ),
                details=(
                    "Dell describes three bundles. The Cybersecurity bundle "
                    "detects and responds on the production cluster. The "
                    "Airgap Vault keeps an isolated copy on another cluster "
                    "and opens its link only when the Cybersecurity bundle "
                    "reports no active threat. The Disaster Recovery bundle "
                    "syncs data and configuration to a failover cluster. "
                    "The integration is the argument for taking all three: "
                    "the vault's gate is the detector's verdict. Dell's blog "
                    "does not name the maker of the software. The earlier "
                    "PowerScale Cyber Protection Suite was built on "
                    "Superna's Eyeglass products, and this twin's mechanics "
                    "follow Superna's documentation on the assumption, "
                    "labelled as one, that the lineage continues."
                ),
            ),
            CatalogOption(
                id="suite-cyber-only",
                name="Cybersecurity bundle alone",
                summary=(
                    "Detection and per-account lockout on the production "
                    "cluster, without a vault or a failover target."
                ),
                details=(
                    "The trace in this twin needs only this bundle until "
                    "the vault steps. On its own it gives detection, "
                    "protective snapshots and lockout, and recovery from "
                    "snapshots on the same cluster. What it does not give "
                    "is a copy anywhere else, so it covers a hostile "
                    "account and not a lost or untrusted cluster."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="detection",
        name="Detection method",
        blurb=(
            L(
                standard=(
                    "How the software decides an account is hostile: by what the "
                    "account does, read from the audit stream."
                ),
                novice=(
                    "How does the software decide that an account has "
                    "been taken over by an attacker? It looks at what the "
                    "account is doing. It learns that from the audit "
                    "stream, the cluster's running record of who did what "
                    "to which file."
                ),
                expert=(
                    "Hostility judged from per-account behaviour in the "
                    "audit stream."
                ),
            )
        ),
        limits="Behavioural only. Detector logic and default thresholds are not published; nothing reads file contents",
        region_ids=["audit-stream", "detector"],
        options=[
            CatalogOption(
                id="detect-behaviour",
                name="Behaviour analytics on the audit stream",
                summary=(
                    "Per-identity patterns of opens, writes, renames and "
                    "deletes, scored after the operations complete."
                ),
                details=(
                    L(
                        standard=(
                            "Dell says the bundle continuously monitors user and "
                            "file-access behaviour for activity such as unexpected "
                            "mass deletions or encryptions. The input is the audit "
                            "stream OneFS emits: a record of which identity did "
                            "what to which path. In Superna's documentation several "
                            "detectors run over groups of file events, each one "
                            "that fires is a signal, and an event is raised when "
                            "signal strength passes a configured threshold; the "
                            "detector logic itself is described as for support "
                            "only. The strength of the method is that it is out of "
                            "band and adds no latency. The weakness is the same "
                            "fact: it acts after the first writes, never before."
                        ),
                        novice=(
                            "Dell says the bundle keeps watching how "
                            "people use files, looking for things such as "
                            "a sudden mass of deletions or of files being "
                            "scrambled. What it watches is the audit "
                            "stream that OneFS produces, a record of "
                            "which account did what to which file. "
                            "Superna's documentation gives a little more "
                            "detail. Several detectors each look at "
                            "groups of file actions. Every detector that "
                            "finds its pattern counts as one signal. When "
                            "the signals add up past a limit that the "
                            "site has set, an alarm, called an event, is "
                            "raised. How the detectors themselves work is "
                            "not published, and the documentation marks "
                            "it as for support staff only. The strong "
                            "point of this method is that the watching "
                            "happens off to one side, so it never slows "
                            "anyone's work. The weak point is the very "
                            "same fact. Because it reads about actions "
                            "after they happen, it can only act after the "
                            "first files have been damaged. It can never "
                            "act before."
                        ),
                        expert=(
                            "Per Dell, continuous monitoring of user and "
                            "file-access behaviour for mass deletions or "
                            "encryptions, read from the OneFS audit "
                            "stream. Per Superna: detectors over groups "
                            "of file events, each firing a signal, an "
                            "event when signal strength passes a "
                            "configured threshold; logic unpublished. Out "
                            "of band, so zero added latency, and for the "
                            "same reason always after the first writes."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="detect-content-elsewhere",
                name="Content analysis (a different product, not in this suite)",
                summary=(
                    "Reading the bytes of snapshots to tell clean copies "
                    "from damaged ones is Dell Cyber Detect's method."
                ),
                details=(
                    L(
                        standard=(
                            "Listed so the contrast is explicit. The DellCyberDetect "
                            "twin models byte-level inspection of snapshots, which "
                            "names the last clean copy even when the attack was "
                            "slow and quiet. Dell has announced that for PowerStore, "
                            "PowerMax and the PowerProtect vault, not for "
                            "PowerScale. This suite answers a different question, "
                            "sooner: which account is doing it, while it is doing "
                            "it. It cannot answer which snapshot is clean except "
                            "from the audit record of what the account touched."
                        ),
                        novice=(
                            "This entry is here to make a difference "
                            "plain. There is another way to look for "
                            "ransomware damage: open the snapshots and "
                            "read the actual contents of the files, to "
                            "tell good copies from damaged ones. The "
                            "DellCyberDetect twin models that method. It "
                            "can name the last good copy even when the "
                            "attack was slow and quiet. Dell has "
                            "announced that method for its PowerStore and "
                            "PowerMax storage and for the PowerProtect "
                            "vault. It has not announced it for "
                            "PowerScale. The suite in this twin answers a "
                            "different question, and answers it sooner: "
                            "which account is doing the damage, while the "
                            "damage is still going on. It cannot say "
                            "which snapshot is clean. The most it can do "
                            "is use the audit record to list the files "
                            "the account touched."
                        ),
                        expert=(
                            "For contrast. The DellCyberDetect twin "
                            "models byte-level snapshot inspection, which "
                            "names the last clean copy even after a slow, "
                            "quiet attack; Dell has announced it for "
                            "PowerStore, PowerMax and the PowerProtect "
                            "vault, not PowerScale. This suite answers "
                            "which account, during the attack. Which "
                            "snapshot is clean it can infer only from the "
                            "audit record of what the account touched."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="response",
        name="Response and its scope",
        blurb=(
            L(
                standard=(
                    "What happens when an event is raised, and to whom. The unit "
                    "of response is the account."
                ),
                novice=(
                    "This is what the software does once it raises an "
                    "alarm, and who feels it. The thing it acts on is one "
                    "account, a single login. It does not act on a whole "
                    "shared folder or on the whole storage system."
                ),
                expert=(
                    "What an event triggers. The unit of response is the "
                    "account."
                ),
            )
        ),
        limits="Lockout follows the account's directory groups; grace periods and severities are configurable and their defaults are not stated by Dell",
        region_ids=[*_USERS, *_SHARES, "detector"],
        options=[
            CatalogOption(
                id="respond-lockout",
                name="Automatic account lockout",
                summary=(
                    "The offending identity is denied on every share it can "
                    "reach; other identities and the cluster are untouched."
                ),
                details=(
                    L(
                        standard=(
                            "Dell's wording is that the bundle automatically locks "
                            "affected user accounts and suspends questionable data "
                            "activity. In Superna's documentation the affected "
                            "shares are worked out from the user's Active Directory "
                            "group membership and the lockout applies on all shares "
                            "on all managed clusters; a critical event locks out "
                            "immediately and a major event after a grace timer an "
                            "administrator can stop. The alternative responses a "
                            "storage team has without this are blunter: disable a "
                            "protocol or take a share offline, which interrupts "
                            "everyone."
                        ),
                        novice=(
                            "Dell says the bundle automatically locks the "
                            "user accounts involved and suspends "
                            "suspicious activity on the data. Superna's "
                            "documentation explains how. The software "
                            "works out which shared folders the user can "
                            "reach, from the groups the user belongs to "
                            "in Active Directory, the organisation's list "
                            "of people and permissions. It then refuses "
                            "that user on all of those folders, on every "
                            "cluster it manages. If the alarm is critical "
                            "the lock is immediate. If it is major, the "
                            "lock comes after a waiting period, and an "
                            "administrator can cancel it during that "
                            "time. Without this, a storage team has only "
                            "cruder tools. It can switch off a whole way "
                            "of connecting to the storage, or take a "
                            "whole shared folder away. Either one stops "
                            "everybody who was using it."
                        ),
                        expert=(
                            "Dell: automatically locks affected user "
                            "accounts and suspends questionable data "
                            "activity. Superna: affected shares derived "
                            "from AD group membership, lockout on all "
                            "shares on all managed clusters; critical "
                            "locks immediately, major after a cancellable "
                            "grace timer. The alternatives, disabling a "
                            "protocol or offlining a share, interrupt "
                            "everyone."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="respond-monitor",
                name="Monitor only",
                summary=(
                    "Alert and snapshot without locking anyone out."
                ),
                details=(
                    (
                        term(
                            "monitor mode",
                            "A mode in Superna's documentation that "
                            "raises the event and takes the snapshots "
                            "but leaves access alone",
                        )
                        + ", selectable by path, client address or user. "
                        "It is how a site learns what its own bulk "
                        "jobs look like before trusting automatic "
                        "lockout, and the right setting for accounts "
                        "whose interruption would be worse than the "
                        "risk. The cost is plain: the encryption runs "
                        "until a person stops it."
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="snapshots",
        name="Snapshots",
        blurb=(
            L(
                standard=(
                    "Where the restored files come from. Two kinds matter, and the "
                    "difference between them is the size of the loss."
                ),
                novice=(
                    "A snapshot is a frozen copy of files as they were at "
                    "one moment, and damaged files are put back from "
                    "snapshots. There are two kinds that matter here. "
                    "Which kind a file comes back from decides how much "
                    "work is lost."
                ),
                expert=(
                    "The restore sources. Protective versus scheduled "
                    "sets the size of the loss."
                ),
            )
        ),
        limits="A protective snapshot holds whatever was already encrypted; the scheduled snapshot's age is the worst-case loss for those files",
        region_ids=["snapshots"],
        options=[
            CatalogOption(
                id="snap-protective",
                name="Protective snapshots on the suspect's shares",
                summary=(
                    "Taken by the detector when an event escalates, on the "
                    "share paths that account reaches."
                ),
                details=(
                    L(
                        standard=(
                            "In Superna's documentation these are taken on the SMB "
                            "share paths the user can access and expire after 48 "
                            "hours by default. They fix the damage at its current "
                            "size: anything clean when they are taken can be "
                            "restored exactly. They do not reach back in time. In "
                            "the trace 160 of 640 files are recovered from them."
                        ),
                        novice=(
                            "Superna's documentation says these snapshots "
                            "are taken on the shared folders the user is "
                            "able to reach, and are deleted after 48 "
                            "hours unless the setting is changed. What "
                            "they do is stop the damage from growing. "
                            "Every file that was still good at the moment "
                            "the snapshot was taken can be put back "
                            "exactly as it was. What they cannot do is "
                            "reach back in time. A file that was already "
                            "scrambled is scrambled in the snapshot too. "
                            "In the trace, 160 of the 640 damaged files "
                            "are recovered from protective snapshots."
                        ),
                        expert=(
                            "Per Superna: taken on the SMB share paths "
                            "the user can access, 48-hour default expiry. "
                            "They cap the damage: anything clean at that "
                            "instant restores exactly. They do not reach "
                            "back. In the trace, 160 of 640 files come "
                            "from them."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="snap-scheduled",
                name="Scheduled OneFS snapshots",
                summary=(
                    "The cluster's own timed snapshots, which hold the "
                    "files that were encrypted before anything was noticed."
                ),
                details=(
                    L(
                        standard=(
                            "A OneFS feature, not part of the suite, and the thing "
                            "the suite's recovery quietly depends on. Files "
                            "encrypted before the protective snapshot come from "
                            "the most recent scheduled one, and lose whatever was "
                            "saved since. A site with daily snapshots loses up to a "
                            "day on those files; one with hourly snapshots loses up "
                            "to an hour. The trace assumes six hours."
                        ),
                        novice=(
                            "These are snapshots the cluster takes by "
                            "itself on a timetable. They are a feature of "
                            "OneFS and not part of the suite, but the "
                            "suite's recovery quietly depends on them. A "
                            "file that was scrambled before the "
                            "protective snapshot was taken has to come "
                            "from the latest scheduled snapshot. Whatever "
                            "was saved to that file after that snapshot "
                            "is lost. A site that takes snapshots once a "
                            "day can lose up to a day of work on those "
                            "files. A site that takes them every hour can "
                            "lose up to an hour. The trace assumes the "
                            "last scheduled snapshot is six hours old."
                        ),
                        expert=(
                            "A OneFS feature outside the suite that its "
                            "recovery depends on. Files encrypted before "
                            "the protective snapshot come from the latest "
                            "scheduled one and lose everything since: up "
                            "to a day on daily snapshots, an hour on "
                            "hourly. The trace assumes six hours."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="vault",
        name="Airgap Vault",
        blurb=(
            L(
                standard=(
                    "An isolated copy on a second PowerScale cluster behind a "
                    "replication link that is normally closed."
                ),
                novice=(
                    "A second PowerScale cluster holds a copy of the data "
                    "and is kept apart from everything else. The only way "
                    "to it is a copying link, and that link is closed "
                    "most of the time."
                ),
                expert=(
                    "Isolated copy on a second cluster behind a normally "
                    "closed replication link."
                ),
            )
        ),
        limits="Needs a second cluster; the gate is the detector's behavioural verdict, not a content scan",
        region_ids=["air-gap", "vault"],
        options=[
            CatalogOption(
                id="vault-gated-sync",
                name="Replication gated on no active threat",
                summary=(
                    "The link opens only when the Cybersecurity bundle "
                    "reports nothing in progress."
                ),
                details=(
                    L(
                        standard=(
                            "Dell states the vault is accessible only after the "
                            "Cybersecurity bundle verifies that there are no active "
                            "threats in the system, and that only clean, verified "
                            "data is replicated to it. In the trace a sync window "
                            "that falls during the event is skipped and one sync "
                            "runs after it closes. Read the word verified with "
                            "care: the check available to this suite is "
                            "behavioural. The DellPowerProtect twin draws the same "
                            "open-briefly-then-shut discipline for backup copies, "
                            "where a content scanner sits inside the vault."
                        ),
                        novice=(
                            "Dell says two things about the vault. It can "
                            "be reached only after the Cybersecurity "
                            "bundle has confirmed there are no active "
                            "threats in the system. And only clean, "
                            "verified data is copied into it. In the "
                            "trace, one planned copying time falls in the "
                            "middle of the attack. That one is skipped, "
                            "and a single copy runs after the alarm has "
                            "been closed. Read the word verified "
                            "carefully. The only check this suite can "
                            "make is a check of behaviour: is any account "
                            "acting like an attacker right now? It does "
                            "not open the files to look inside them. The "
                            "DellPowerProtect twin shows the same habit "
                            "of opening the link briefly and shutting it "
                            "again, for backup copies. In that twin there "
                            "is a scanner inside the vault that does read "
                            "the contents."
                        ),
                        expert=(
                            "Dell: vault accessible only after the "
                            "Cybersecurity bundle verifies no active "
                            "threats; only clean, verified data "
                            "replicates. In the trace a sync window "
                            "inside the event is skipped and one runs "
                            "after close. Verified here means "
                            "behaviourally clear. The DellPowerProtect "
                            "twin draws the same open-then-shut "
                            "discipline with a content scanner inside the "
                            "vault."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="vault-cluster",
                name="Vault cluster",
                summary=(
                    "A dedicated PowerScale cluster that holds the isolated "
                    "copy and nothing else."
                ),
                details=(
                    "The vault is real hardware with its own capacity to "
                    "buy and power. Its sizing follows the data that must "
                    "survive the loss of production, not all data. It "
                    "plays no part in the incident this twin traces, which "
                    "is recovered from snapshots in place; it is for the "
                    "day production cannot be trusted."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="dr",
        name="Disaster Recovery bundle",
        blurb=(
            L(
                standard=(
                    "Failover of the whole file service to another cluster. A "
                    "different problem from a hostile account."
                ),
                novice=(
                    "DR means disaster recovery: moving the whole file "
                    "service to another cluster when the first one is "
                    "lost. That is a different problem from one account "
                    "being used by an attacker."
                ),
                expert=(
                    "Whole-service failover to another cluster. Not the "
                    "hostile-account problem."
                ),
            )
        ),
        limits="Replication copies encrypted files as faithfully as clean ones; it is not ransomware protection on its own",
        region_ids=["dr-cluster"],
        options=[
            CatalogOption(
                id="dr-failover",
                name="Automated failover and failback",
                summary=(
                    "Data and configuration kept in step on a second "
                    "cluster, with failover run as one operation."
                ),
                details=(
                    "Dell says the bundle syncs data and configuration such "
                    "as quotas and snapshots across PowerScale systems and "
                    "automates failover and failback to preconfigured "
                    "clusters. Configuration is the part people forget: a "
                    "replica of the files without the shares, exports and "
                    "quotas is not a service anyone can use."
                ),
            ),
            CatalogOption(
                id="dr-readiness",
                name="Readiness checks",
                summary=(
                    "Continuous checks that a failover would work if it "
                    "were run now."
                ),
                details=(
                    "Dell quotes over 30 readiness checks and centralized "
                    "dashboards. The list of checks is not in Dell's post. "
                    "The value is in finding out on an ordinary day, not "
                    "during the outage, that a share was added on one side "
                    "and never mirrored."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="integrations",
        name="Security-team integrations",
        blurb=(
            L(
                standard=(
                    "How the event reaches the people and tools that deal with the "
                    "rest of the incident."
                ),
                novice=(
                    "Locking the account is only part of dealing with an "
                    "attack. This is how the alarm gets to the other "
                    "people, and the other tools, that handle the rest."
                ),
                expert=(
                    "How the event reaches the rest of incident response."
                ),
            )
        ),
        limits="Dell names the categories (SIEM, SOAR, endpoint protection), not specific products",
        region_ids=["siem", "detector"],
        options=[
            CatalogOption(
                id="int-siem-soar",
                name="SIEM and SOAR",
                summary=(
                    "Events forwarded to the security team's alerting and "
                    "automation platforms."
                ),
                details=(
                    "A SIEM (security information and event management "
                    "system) is where alerts from across the estate are "
                    "collected; a SOAR (security orchestration, automation "
                    "and response) platform runs playbooks on them. Dell "
                    "says the Cybersecurity bundle integrates with "
                    "third-party products of both kinds. The storage "
                    "event is often the first hard evidence that a "
                    "credential is stolen, so it is worth more to the "
                    "people chasing the workstation than to the storage "
                    "team. The unbuilt DellMDR spec in this repo is about "
                    "who reads it at three in the morning."
                ),
            ),
            CatalogOption(
                id="int-endpoint",
                name="Endpoint protection",
                summary=(
                    "Hand-off to the tools that can isolate the infected "
                    "client."
                ),
                details=(
                    "The storage can deny an account. It cannot clean the "
                    "machine the password came from, and until that is "
                    "done reinstating the account restarts the attack. "
                    "Dell lists endpoint protection platforms among the "
                    "integrations without detail."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="onefs-hardening",
        name="OneFS hardening (outside the suite)",
        blurb=(
            L(
                standard=(
                    "Protections built into the file system itself, aimed at a "
                    "different thief: one holding administrator rights."
                ),
                novice=(
                    "These protections are part of the file system "
                    "itself, not part of the suite. They are meant for a "
                    "different kind of thief: one who has stolen an "
                    "administrator's login, with the power to change the "
                    "system's own settings."
                ),
                expert=(
                    "Native OneFS controls, aimed at a stolen "
                    "administrator."
                ),
            )
        ),
        limits="These are OneFS features with their own requirements; Multi-Party Authorization is off by default and needs at least two approvers",
        region_ids=["onefs", "snapshots"],
        options=[
            CatalogOption(
                id="onefs-smartlock",
                name="SmartLock (WORM)",
                summary=(
                    "Directories whose files cannot be changed or deleted "
                    "until a retention period ends."
                ),
                details=(
                    "WORM means write once, read many. SmartLock applies "
                    "it per directory, so locked and ordinary data share "
                    "one file system (the DellPowerScale twin's catalog "
                    "covers it). Ransomware running as a user cannot "
                    "encrypt a committed file. It suits records and "
                    "archives, not working directories people edit all day, "
                    "which is where the trace's damage happens."
                ),
            ),
            CatalogOption(
                id="onefs-mpa",
                name="Multi-Party Authorization",
                summary=(
                    "Certain privileged actions need approval from a "
                    "second administrator before they run."
                ),
                details=(
                    "New in OneFS 9.12. Dell's release notes describe it "
                    "as requiring administrative approval to perform "
                    "certain privileged actions, say that Secure Snapshots "
                    "rely on it, and that S3 Data Protection Mode is "
                    "enabled with it and requires approval for actions "
                    "such as reducing an immutable bucket's retention "
                    "period. It is the answer to a stolen administrator "
                    "deleting the snapshots a recovery depends on, which "
                    "the Cybersecurity bundle's per-user lockout does not "
                    "address. The full list of gated actions is in Dell's "
                    "administration guide and is not reproduced here."
                ),
            ),
            CatalogOption(
                id="onefs-root-lockdown",
                name="Root Lockdown Mode",
                summary=(
                    "Disables and blocks the root account so it cannot "
                    "override other protections."
                ),
                details=(
                    "Also new in OneFS 9.12, per Dell's release notes. It "
                    "matters to this twin for a specific reason: Superna's "
                    "documentation notes that a root user cannot be locked "
                    "out with a deny permission, so a workload running as "
                    "root is outside per-account lockout."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="identity",
        name="Identities and protocols",
        blurb=(
            L(
                standard=(
                    "What counts as an account, and which doors the lockout can "
                    "close."
                ),
                novice=(
                    "The software locks out an account, so it matters "
                    "what an account is. This section covers that, and "
                    "which ways into the storage a lockout is able to "
                    "shut."
                ),
                expert=(
                    "What an identity is, and which access paths lockout "
                    "covers."
                ),
            )
        ),
        limits="Per-account lockout needs per-account identity: shared and root accounts defeat it",
        region_ids=[*_USERS, *_SHARES],
        options=[
            CatalogOption(
                id="id-directory",
                name="Directory users on SMB",
                summary=(
                    "Named Active Directory users reaching SMB shares "
                    "through group membership: the case the trace draws."
                ),
                details=(
                    "The lockout is as precise as the identity. With one "
                    "named account per person, denying the account stops "
                    "one person. In Superna's documentation lockout can "
                    "also apply per NFS client address and to S3 users. "
                    "This is where the DellFortZero twin's argument meets "
                    "storage: a stolen credential is trusted until its "
                    "behaviour says otherwise, and this suite is the part "
                    "that watches the behaviour."
                ),
            ),
            CatalogOption(
                id="id-service",
                name="Service and shared accounts",
                summary=(
                    "One account used by many jobs or many people; locking "
                    "it interrupts all of them."
                ),
                details=(
                    L(
                        standard=(
                            "The hero counter in this twin is zero because each "
                            "identity is one user. A render farm or pipeline that "
                            "writes as a single service account is, to the "
                            "detector, one identity doing an enormous amount of "
                            "renaming, and a lockout stops the whole farm. Such "
                            "accounts are usually run in monitor mode or exempted, "
                            "which is a risk accepted knowingly."
                        ),
                        novice=(
                            "The large counter in this twin reads zero "
                            "because each account in the story belongs to "
                            "one person. Locking it stops only that "
                            "person. Now think of a render farm, a room "
                            "of computers that produce film images, or "
                            "any automated chain of jobs that writes all "
                            "its files under one shared login, called a "
                            "service account. To the detector, that login "
                            "is a single user renaming an enormous number "
                            "of files. If it is locked, the whole farm "
                            "stops. Sites usually set such accounts to "
                            "monitor mode, where the software warns but "
                            "does not lock, or leave them out of "
                            "detection altogether. Either way the site is "
                            "accepting a risk, and it should know that it "
                            "is."
                        ),
                        expert=(
                            "The hero counter is zero because each "
                            "identity is one user. A farm or pipeline "
                            "writing as one service account is a single "
                            "very loud identity, and locking it stops "
                            "everything. Such accounts usually run in "
                            "monitor mode or are exempted: a knowingly "
                            "accepted risk."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="tuning",
        name="Thresholds and false positives",
        blurb=(
            L(
                standard=(
                    "The dial behind both headline numbers: a lower threshold "
                    "loses fewer files and locks out more innocent accounts."
                ),
                novice=(
                    "One setting lies behind both of the main numbers in "
                    "this twin. It is how much evidence the software "
                    "wants before it acts. Ask for less, and fewer files "
                    "are lost before the lock, but more innocent people "
                    "get locked out by mistake."
                ),
                expert=(
                    "One threshold behind both headline numbers: lower "
                    "loses fewer files and locks out more innocent "
                    "accounts."
                ),
            )
        ),
        limits="Dell publishes no detection-time or false-positive figures for the suite",
        region_ids=["detector"],
        options=[
            CatalogOption(
                id="tune-learning",
                name="Learning period",
                summary=(
                    "Run without lockout first, to see what the site's own "
                    "bulk jobs trigger."
                ),
                details=(
                    "Superna's documentation describes a learning mode and "
                    "tuning guidance. Legitimate work can look like "
                    "ransomware: mass renames, a compression job, a "
                    "migration tool. Seeing those as events before "
                    "lockout is enabled is how a site avoids its first "
                    "lockout being a false one."
                ),
            ),
            CatalogOption(
                id="tune-threshold",
                name="Threshold and grace period",
                summary=(
                    "How much evidence is needed, and how long a person "
                    "has to cancel before the lock."
                ),
                details=(
                    L(
                        standard=(
                            "In the trace the lock lands 80 seconds after the "
                            "first encrypted file and 640 files are lost first. "
                            "Both figures are illustrative and both move with this "
                            "setting. Halving the delay halves the files and "
                            "raises the rate at which real users are locked out "
                            "mid-task. There is no setting that brings the files "
                            "to zero, because the detector learns of a write after "
                            "the write."
                        ),
                        novice=(
                            "In the trace the lock arrives 80 seconds "
                            "after the first file is scrambled, and by "
                            "then 640 files have been lost. Both numbers "
                            "are examples, and both depend on this "
                            "setting. Cut the delay in half and half as "
                            "many files are lost. But real people in the "
                            "middle of their work then get locked out "
                            "more often. No setting can bring the number "
                            "of lost files down to zero. The detector "
                            "finds out about a change to a file only "
                            "after the change has been made."
                        ),
                        expert=(
                            "Trace: lock at 80 seconds, 640 files lost "
                            "first, both illustrative and both set here. "
                            "Halving the delay halves the files and "
                            "raises false lockouts. Zero is unreachable: "
                            "the detector learns of a write after the "
                            "write."
                        ),
                    )
                ),
            ),
        ],
    ),
]
