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

from .models import CatalogCategory, CatalogOption

_USERS = ["user-1", "user-2", "user-3", "user-4", "user-5", "user-6"]
_SHARES = ["share-projects", "share-finance", "share-home"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="suite",
        name="The suite and its bundles",
        blurb=(
            "Three software bundles for PowerScale clusters, which Dell "
            "says can be taken together or separately."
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
            "How the software decides an account is hostile: by what the "
            "account does, read from the audit stream."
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
            ),
            CatalogOption(
                id="detect-content-elsewhere",
                name="Content analysis (a different product, not in this suite)",
                summary=(
                    "Reading the bytes of snapshots to tell clean copies "
                    "from damaged ones is Dell Cyber Detect's method."
                ),
                details=(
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
            ),
        ],
    ),
    CatalogCategory(
        id="response",
        name="Response and its scope",
        blurb=(
            "What happens when an event is raised, and to whom. The unit "
            "of response is the account."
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
            ),
            CatalogOption(
                id="respond-monitor",
                name="Monitor only",
                summary=(
                    "Alert and snapshot without locking anyone out."
                ),
                details=(
                    "A mode in Superna's documentation that raises the "
                    "event and takes the snapshots but leaves access "
                    "alone, selectable by path, client address or user. It "
                    "is how a site learns what its own bulk jobs look like "
                    "before trusting automatic lockout, and the right "
                    "setting for accounts whose interruption would be worse "
                    "than the risk. The cost is plain: the encryption runs "
                    "until a person stops it."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="snapshots",
        name="Snapshots",
        blurb=(
            "Where the restored files come from. Two kinds matter, and the "
            "difference between them is the size of the loss."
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
                    "In Superna's documentation these are taken on the SMB "
                    "share paths the user can access and expire after 48 "
                    "hours by default. They fix the damage at its current "
                    "size: anything clean when they are taken can be "
                    "restored exactly. They do not reach back in time. In "
                    "the trace 160 of 640 files are recovered from them."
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
                    "A OneFS feature, not part of the suite, and the thing "
                    "the suite's recovery quietly depends on. Files "
                    "encrypted before the protective snapshot come from "
                    "the most recent scheduled one, and lose whatever was "
                    "saved since. A site with daily snapshots loses up to a "
                    "day on those files; one with hourly snapshots loses up "
                    "to an hour. The trace assumes six hours."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="vault",
        name="Airgap Vault",
        blurb=(
            "An isolated copy on a second PowerScale cluster behind a "
            "replication link that is normally closed."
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
            "Failover of the whole file service to another cluster. A "
            "different problem from a hostile account."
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
            "How the event reaches the people and tools that deal with the "
            "rest of the incident."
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
            "Protections built into the file system itself, aimed at a "
            "different thief: one holding administrator rights."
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
            "What counts as an account, and which doors the lockout can "
            "close."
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
                    "The hero counter in this twin is zero because each "
                    "identity is one user. A render farm or pipeline that "
                    "writes as a single service account is, to the "
                    "detector, one identity doing an enormous amount of "
                    "renaming, and a lockout stops the whole farm. Such "
                    "accounts are usually run in monitor mode or exempted, "
                    "which is a risk accepted knowingly."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="tuning",
        name="Thresholds and false positives",
        blurb=(
            "The dial behind both headline numbers: a lower threshold "
            "loses fewer files and locks out more innocent accounts."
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
                    "In the trace the lock lands 80 seconds after the "
                    "first encrypted file and 640 files are lost first. "
                    "Both figures are illustrative and both move with this "
                    "setting. Halving the delay halves the files and "
                    "raises the rate at which real users are locked out "
                    "mid-task. There is no setting that brings the files "
                    "to zero, because the detector learns of a write after "
                    "the write."
                ),
            ),
        ],
    ),
]
