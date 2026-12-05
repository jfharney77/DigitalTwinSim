"""Use-case build sheets for the PowerScale Cybersecurity Suite twin — backend
data. Every ``category_id``/``option_id`` must resolve against catalog.py
(enforced in tests/test_catalog.py). The deployments are representative, not
named customers, and their sizes are illustrative."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="hospital-imaging",
        title="A hospital imaging archive that cannot go offline",
        summary=(
            "Radiology reads from one PowerScale cluster around the clock. "
            "Taking a share down to stop an attack would stop the reading "
            "room too."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "The cluster holds the hospital's medical images and the "
                        "working directories of the people who read them. Before "
                        "the suite, the storage team's only fast response to "
                        "ransomware on a share was to disable the protocol or the "
                        "share, which is an outage for every clinician using it. "
                        "The decision to do that falls to whoever is on call, at "
                        "the moment they know least."
                    ),
                    novice=(
                        "The cluster holds the hospital's medical images, "
                        "such as scans and X-rays. It also holds the "
                        "working folders of the people who read those "
                        "images. Before the suite, the storage team had "
                        "only one quick answer to ransomware in a shared "
                        "folder. It could switch off that folder, or "
                        "switch off the whole way people connect to the "
                        "storage. Either way, every doctor and technician "
                        "using it is cut off at once. And the decision to "
                        "do that lands on whoever happens to be on call, "
                        "at the very moment when they understand least "
                        "about what is going on."
                    ),
                    expert=(
                        "Medical images and readers' working directories "
                        "on one cluster. Without the suite the only fast "
                        "response is disabling the protocol or the share: "
                        "an outage for every clinician, decided by "
                        "whoever is on call with the least information."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "With the Cybersecurity bundle the response is scoped to "
                        "the account. One login is denied and the reading room "
                        "carries on, which is the trace in this twin. The hospital "
                        "still loses the files encrypted before the lock and "
                        "restores them from snapshots, so it shortens its snapshot "
                        "schedule on working directories; the archive itself sits "
                        "in SmartLock directories that a user session cannot "
                        "alter. The vault holds a copy for the day the cluster "
                        "itself cannot be trusted."
                    ),
                    novice=(
                        "With the Cybersecurity bundle, the response is "
                        "aimed at one account. One login is refused and "
                        "everyone else in the reading room carries on "
                        "working. That is the story the trace in this "
                        "twin plays. The hospital still loses the files "
                        "that were scrambled before the lock, and it puts "
                        "them back from snapshots, the frozen earlier "
                        "copies. So it takes snapshots of its working "
                        "folders more often, to lose less when that "
                        "happens. The archive of images is kept in "
                        "SmartLock folders, where a file cannot be "
                        "changed once it is stored, so nothing a "
                        "logged-in user does can alter it. The vault, the "
                        "copy kept apart from everything else, is there "
                        "for the day the cluster itself cannot be "
                        "trusted."
                    ),
                    expert=(
                        "With the Cybersecurity bundle the response is "
                        "scoped to the account: one login denied, the "
                        "reading room continues, as in the trace. Files "
                        "encrypted before the lock are restored from "
                        "snapshots, so the working directories get a "
                        "shorter schedule. The archive sits in SmartLock "
                        "directories a user session cannot alter. The "
                        "vault covers an untrusted cluster."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="suite", option_id="suite-full", qty=1,
                rationale="Detection on production, a gated vault copy, and a failover target for the clinical service.",
            ),
            UseCaseItem(
                category_id="response", option_id="respond-lockout", qty=1,
                rationale="The point: deny one account without taking a share away from the reading room.",
            ),
            UseCaseItem(
                category_id="snapshots", option_id="snap-scheduled", qty=1,
                rationale="Hourly on working directories, because the schedule sets how much is lost on files encrypted before detection.",
            ),
            UseCaseItem(
                category_id="onefs-hardening", option_id="onefs-smartlock", qty=1,
                rationale="Finalised studies are records; a user session should not be able to change them at all.",
            ),
            UseCaseItem(
                category_id="vault", option_id="vault-gated-sync", qty=1,
                rationale="An isolated copy that never takes a sync while an event is open.",
            ),
        ],
        outcomes=[
            Stat(label="Other users interrupted by a lockout", value="0 (the twin's computed counter)"),
            Stat(label="Files lost before the lock", value="Not zero; bounded by the detection delay and paid back from snapshots"),
            Stat(label="Cluster downtime in the trace", value="None"),
        ],
    ),
    UseCase(
        id="studio-render",
        title="A media studio whose own jobs look like ransomware",
        summary=(
            "A render farm renames and rewrites thousands of files a "
            "minute through one service account. Behaviour detection sees "
            "exactly that."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "Artists work as named users; the farm works as one "
                        "service account. To a detector that judges opens, writes "
                        "and renames per identity, the farm on a deadline night is "
                        "the loudest thing on the cluster. A lockout on that "
                        "account would not interrupt zero bystanders. It would "
                        "stop every render in the building, because one identity "
                        "stands for all of them."
                    ),
                    novice=(
                        "In a film or animation studio, each artist logs "
                        "in under their own name. The render farm is "
                        "different. It is a room of computers that turn "
                        "the artists' work into finished images, and all "
                        "of those computers write their files under one "
                        "shared login, called a service account. The "
                        "detector judges each account by how many files "
                        "it opens, writes and renames. On the night "
                        "before a deadline, the farm is the busiest "
                        "account on the whole cluster by far. Locking "
                        "that account would not leave everyone else "
                        "untouched, the way locking one artist would. It "
                        "would stop every render in the building, because "
                        "that one account stands for all of them."
                    ),
                    expert=(
                        "Artists are named users; the farm is one service "
                        "account. To a per-identity behaviour detector "
                        "the farm on deadline night is the loudest "
                        "identity on the cluster. Locking it would not "
                        "spare bystanders: it stops every render, because "
                        "one identity stands for all of them."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The studio runs a learning period first and reads the "
                        "events its own pipeline produces. The service account is "
                        "then put in monitor mode, alert and snapshot without "
                        "lockout, and automatic lockout is kept for the named "
                        "users, where it is precise. That is a deliberate gap: an "
                        "attacker with the farm's credential is slowed by nothing "
                        "but a human reading an alert. The better fix is outside "
                        "the product, giving each farm node its own identity."
                    ),
                    novice=(
                        "So the studio starts with a learning period. The "
                        "software is run without locking anyone, and the "
                        "studio studies the alarms its own everyday work "
                        "sets off. After that, the farm's shared account "
                        "is put in monitor mode. In that mode the "
                        "software sends a warning and takes snapshots but "
                        "does not lock the account. Automatic locking is "
                        "kept for the artists' own accounts, where it "
                        "stops one person and nobody else. This leaves a "
                        "gap, and the studio knows it. If an attacker "
                        "gets hold of the farm's login, nothing slows the "
                        "attack down except a person reading a warning. "
                        "The better fix is not something the product can "
                        "do. It is to give every computer in the farm a "
                        "login of its own."
                    ),
                    expert=(
                        "The studio runs a learning period, then puts the "
                        "service account in monitor mode (alert and "
                        "snapshot, no lockout) and keeps automatic "
                        "lockout for named users. A deliberate gap: the "
                        "farm's credential is guarded only by a human "
                        "reading an alert. The real fix is outside the "
                        "product: an identity per farm node."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="suite", option_id="suite-cyber-only", qty=1,
                rationale="Detection and response on the production cluster; the studio already replicates elsewhere.",
            ),
            UseCaseItem(
                category_id="tuning", option_id="tune-learning", qty=1,
                rationale="See what the pipeline triggers before any lockout is live.",
            ),
            UseCaseItem(
                category_id="response", option_id="respond-monitor", qty=1,
                rationale="For the farm's service account: an event and snapshots, no deny.",
            ),
            UseCaseItem(
                category_id="identity", option_id="id-service", qty=1,
                rationale="The account that breaks the one-identity-one-user assumption the lockout relies on.",
            ),
            UseCaseItem(
                category_id="identity", option_id="id-directory", qty=1,
                rationale="Named artists, where automatic lockout stops one person and nobody else.",
            ),
        ],
        outcomes=[
            Stat(label="Automatic lockout", value="Named users only"),
            Stat(label="Service account", value="Monitor mode: alerts and snapshots, no lockout"),
            Stat(label="Accepted risk", value="A stolen farm credential is stopped by a person, not by the software"),
        ],
    ),
    UseCase(
        id="university-admin-theft",
        title="A research university that assumes an administrator will be phished",
        summary=(
            "Per-user lockout handles a stolen student or staff account. "
            "It does nothing about a stolen storage administrator, so the "
            "university layers OneFS's own controls underneath."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "Thousands of accounts, many of them on unmanaged laptops, "
                        "reach research shares on one cluster. Stolen user "
                        "credentials are routine, and the Cybersecurity bundle is "
                        "bought for that: one account denied, the lab next door "
                        "unaffected, the files restored from snapshots."
                    ),
                    novice=(
                        "A university has thousands of accounts. Many of "
                        "them are used from personal laptops that the "
                        "university does not control. All of them can "
                        "reach shared research folders on one cluster. "
                        "Passwords get stolen all the time. The "
                        "Cybersecurity bundle is bought for exactly that. "
                        "One account is refused, the lab next door "
                        "notices nothing, and the damaged files are put "
                        "back from snapshots."
                    ),
                    expert=(
                        "Thousands of accounts, many on unmanaged "
                        "laptops, on one cluster's research shares. "
                        "Stolen user credentials are routine and are what "
                        "the Cybersecurity bundle is bought for: one "
                        "account denied, neighbours unaffected, files "
                        "restored from snapshots."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The security office asks the next question. The recovery "
                        "depends on snapshots, and an administrator can delete "
                        "snapshots. So the cluster moves to OneFS 9.12 and turns "
                        "on Multi-Party Authorization, which makes certain "
                        "privileged actions wait for a second administrator, and "
                        "Root Lockdown Mode. Those are file-system features, not "
                        "part of the suite, and Dell's release notes say "
                        "Multi-Party Authorization is off until enabled. The "
                        "vault is the last layer, for the case where both fail. "
                        "Events go to the security office's SIEM, since a locked "
                        "account is their first notice of a phished one."
                    ),
                    novice=(
                        "Then the security office asks what comes next. "
                        "Getting files back depends on snapshots, and an "
                        "administrator is able to delete snapshots. What "
                        "if it is an administrator's login that gets "
                        "stolen? To cover that, the cluster is moved up "
                        "to OneFS 9.12 and two of its features are "
                        "switched on. Multi-Party Authorization makes "
                        "certain powerful actions wait until a second "
                        "administrator approves them. Root Lockdown Mode "
                        "shuts off the all-powerful root account. Both "
                        "belong to the file system and not to the suite, "
                        "and Dell's release notes say Multi-Party "
                        "Authorization stays off until someone turns it "
                        "on. The vault is the last line of defence, for "
                        "the case where both of the others fail. Alarms "
                        "are also sent to the security office's SIEM, the "
                        "system that gathers warnings. A locked account "
                        "is often the first sign the office gets that "
                        "someone was tricked into giving up a password."
                    ),
                    expert=(
                        "Next question: recovery depends on snapshots, "
                        "and an administrator can delete them. So OneFS "
                        "9.12 with Multi-Party Authorization "
                        "(second-administrator approval for certain "
                        "privileged actions, off until enabled per Dell's "
                        "release notes) and Root Lockdown Mode, both "
                        "file-system features. The vault is the last "
                        "layer. Events go to the SIEM: a locked account "
                        "is the first notice of a phished one."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="suite", option_id="suite-full", qty=1,
                rationale="Lockout for the common case, a gated vault for the worst one.",
            ),
            UseCaseItem(
                category_id="detection", option_id="detect-behaviour", qty=1,
                rationale="Thousands of identities, no agent on their laptops: the audit stream is the only place to watch them all.",
            ),
            UseCaseItem(
                category_id="onefs-hardening", option_id="onefs-mpa", qty=1,
                rationale="A stolen administrator alone should not be able to remove the snapshots recovery depends on.",
            ),
            UseCaseItem(
                category_id="onefs-hardening", option_id="onefs-root-lockdown", qty=1,
                rationale="Root cannot be locked out per account, so root is taken out of use.",
            ),
            UseCaseItem(
                category_id="integrations", option_id="int-siem-soar", qty=1,
                rationale="The lockout event is the security office's evidence that a credential is stolen.",
            ),
            UseCaseItem(
                category_id="vault", option_id="vault-cluster", qty=1,
                rationale="A copy out of reach of any production credential.",
            ),
        ],
        outcomes=[
            Stat(label="Stolen user account", value="Denied on its shares; others keep working"),
            Stat(label="Stolen administrator", value="Outside the suite; answered by Multi-Party Authorization and Root Lockdown Mode in OneFS 9.12"),
            Stat(label="Quiet, slow encryption", value="Not seen by behaviour detection; no content analysis is announced for PowerScale"),
        ],
    ),
]
