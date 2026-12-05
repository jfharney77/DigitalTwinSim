"""Capability catalog for the PowerProtect One twin — backend data, not
frontend code, exactly like the other twins. Categories map onto the platform
map's regions via ``region_ids`` so the UI can light up where an option lives.
Copy is written for a technically skilled reader new to data protection:
control plane, protection policy, storage unit, DD Boost, retention lock and
synthetic full are spelled out on first use. Facts come from StorageReview's
May 2026 review and Dell's product page; Dell's numeric claims are labelled as
Dell's, and what the sources do not state is said to be unstated."""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_ORCH = ["asset-inventory", "policy-engine", "scheduler"]
_ASSETS = ["assets-vm", "assets-db", "assets-nas"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Platform and form factor",
        blurb=(
            L(
                standard=(
                    "What you actually receive: an appliance holding both the "
                    "orchestration software and the protection storage."
                ),
                novice=(
                    "What actually arrives is a single machine, called an "
                    "appliance. It holds both the software that organises the "
                    "backups and the storage that keeps the copies."
                ),
                expert=(
                    "One appliance: orchestration software plus protection storage."
                ),
            )
        ),
        limits="Model numbers and capacities are on Dell's appliance spec sheet and are not reproduced here; Dell has signalled more Data Domain models after launch, without dates",
        region_ids=["appliance", "control-plane"],
        options=[
            CatalogOption(
                id="one-appliance",
                name="PowerProtect One appliance",
                summary=(
                    "A rack appliance running Data Manager and Data Domain "
                    "under one control plane, managed out-of-band through iDRAC."
                ),
                details=(
                    "Dell publishes a spec sheet for the PowerProtect One "
                    "appliance, and StorageReview's review unit was a rack "
                    "server set up through host networking, time settings and "
                    "iDRAC (the baseboard management controller on Dell "
                    "servers). Dell's product page references Intel Xeon 6. "
                    "The sources this twin used do not list models, drive "
                    "configurations or capacities, so none are given here. "
                    "A software-only or cloud form is not described in them "
                    "either."
                ),
            ),
            CatalogOption(
                id="separate-products",
                name="Data Manager and Data Domain, deployed apart",
                summary=(
                    "The arrangement PowerProtect One replaces, and the "
                    "counterfactual this twin's trace counts against."
                ),
                details=(
                    L(
                        standard=(
                            "PowerProtect Data Manager as its own deployment with "
                            "its own console, and one or more PowerProtect Data "
                            "Domain systems each with Data Domain System Manager (or "
                            "Data Domain Management Center across several). Data "
                            "Manager registers a Data Domain as protection storage "
                            "using credentials created on it. It works, and a very "
                            "large installed base runs this way; the cost is the "
                            "seams between the two consoles that the trace lists. "
                            "How such an estate moves to PowerProtect One is not "
                            "stated in the sources used here."
                        ),
                        novice=(
                            "This is the older arrangement, with two separate products. "
                            "PowerProtect Data Manager, the backup software, is installed "
                            "by itself and has its own control screen. One or more "
                            "PowerProtect Data Domain storage systems each have their own "
                            "screen too, called Data Domain System Manager, or Data Domain "
                            "Management Center when there are several. Data Manager is told "
                            "about a Data Domain by typing in login details that were "
                            "created on the storage. This works, and a very large number of "
                            "organisations run this way today. The cost is the set of gaps "
                            "between the two screens that the playback lists, where a "
                            "person has to carry a setting across. The sources used here do "
                            "not say how an organisation moves from this arrangement to "
                            "PowerProtect One."
                        ),
                        expert=(
                            "Data Manager with its own console, plus Data Domain systems "
                            "each with DDSM (or DDMC across several), registered using "
                            "credentials created on the storage. Works, and has a very "
                            "large installed base; the cost is the console seams the trace "
                            "lists. Migration path to PowerProtect One is unstated in the "
                            "sources."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="control",
        name="Control plane",
        blurb=(
            L(
                standard=(
                    "The one console, and what it concretely covers: policies, "
                    "assets, storage, jobs, health."
                ),
                novice=(
                    "The single control screen, and the specific things it covers: "
                    "the backup rules (policies), the things being protected "
                    "(assets), the storage, the backup jobs and the health of the "
                    "system."
                ),
                expert=(
                    "One console over policies, assets, storage, jobs and health."
                ),
            )
        ),
        limits="Covers Dell's orchestration and Dell's storage; a third-party backup tool keeps its own console for its own jobs",
        region_ids=["control-plane", "dashboard"],
        options=[
            CatalogOption(
                id="single-console",
                name="Single console for policies, assets and storage",
                summary=(
                    "Protection and Infrastructure tabs in one interface, "
                    "over a tree of registered systems."
                ),
                details=(
                    L(
                        standard=(
                            "A control plane is the part of a system that decides "
                            "and configures, as distinct from the data plane that "
                            "moves bytes. StorageReview describes PowerProtect One's "
                            "as a single control plane for policies, assets and "
                            "operational workflows: assets and policies under a "
                            "Protection tab, storage units under an Infrastructure "
                            "tab, and several registered systems managed from one "
                            "view. Dell claims 50% less management overhead; the "
                            "footnote attributes that to Dell's internal analysis of "
                            "October 2025."
                        ),
                        novice=(
                            "A control plane is the part of a system that makes decisions "
                            "and changes settings. The other part, which moves the actual "
                            "data, is called the data plane. The review site StorageReview "
                            "describes PowerProtect One's as a single control plane for "
                            "policies, assets and operational workflows. The things being "
                            "protected and the rules for protecting them are under a tab "
                            "called Protection. The storage spaces are under a tab called "
                            "Infrastructure. Several systems that have been added can all "
                            "be managed from the one view. Dell claims this cuts the effort "
                            "of management by 50%. The footnote to that claim says it comes "
                            "from Dell's own internal analysis of October 2025."
                        ),
                        expert=(
                            "Control plane as distinct from data plane. Per StorageReview: "
                            "one control plane for policies, assets and operational "
                            "workflows; Protection tab for assets and policies, "
                            "Infrastructure tab for storage units, multiple registered "
                            "systems in one view. Dell claims 50% less management overhead "
                            "(internal analysis, October 2025)."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="unified-dashboard",
                name="Unified dashboard",
                summary=(
                    "Jobs, health, capacity, protected assets, reduction and "
                    "anomalies across every registered system in one view."
                ),
                details=(
                    L(
                        standard=(
                            "Job activity (running, completed, failed), health "
                            "broken into services, protection, storage and security, "
                            "active-tier usage and free space, total protected "
                            "assets, recent anomalies and data-reduction efficiency. "
                            "The practical gain is correlation: a failed job and the "
                            "full storage unit that caused it are on the same page. "
                            "Fleet-wide trending across many products is a different "
                            "tool's job; see the DellCloudIQ twin."
                        ),
                        novice=(
                            "The summary screen shows backup jobs that are running, "
                            "finished or failed. It shows health, divided into services, "
                            "protection, storage and security. It shows how much of the "
                            "main storage is used and how much is free, the total number of "
                            "things protected, recent warnings, and how much the data has "
                            "been shrunk. The practical benefit is being able to connect "
                            "one thing with another. A failed job and the full storage "
                            "space that caused it are on the same page. Following trends "
                            "across a whole fleet of different products is a job for a "
                            "different tool, shown in the DellCloudIQ twin."
                        ),
                        expert=(
                            "Job activity, health by services, protection, storage and "
                            "security, active-tier usage and free space, protected assets, "
                            "recent anomalies, reduction efficiency. The gain is "
                            "correlation: failed job and full storage unit on one page. "
                            "Fleet-wide trending is CloudIQ's job."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="ai-assistant",
                name="AI assistant",
                summary=(
                    "Plain-language questions about protection status, "
                    "answered from live telemetry with links into the console."
                ),
                details=(
                    L(
                        standard=(
                            "The assistant answers questions such as which backups "
                            "failed or which systems are unprotected, using "
                            "real-time telemetry and curated Dell product knowledge, "
                            "and links to the relevant view. Per StorageReview it "
                            "connects to a large language model the customer hosts, "
                            "through a configurable API endpoint: setup needs a base "
                            "URL, an API key and a model selection. No model ships "
                            "inside the appliance according to that description."
                        ),
                        novice=(
                            "The assistant answers questions typed in ordinary language, "
                            "such as which backups failed or which systems are not "
                            "protected. It uses up-to-the-minute readings from the system "
                            "and a selected body of Dell product knowledge, and it gives a "
                            "link to the screen that shows the answer. According to "
                            "StorageReview it works by connecting to a large language model "
                            "that the customer runs. Setting it up needs three things: a "
                            "web address for the model, a secret key that proves permission "
                            "to use it, and a choice of model. Going by that description, "
                            "no AI model comes inside the appliance."
                        ),
                        expert=(
                            "Natural-language questions (failed backups, unprotected "
                            "systems) answered from real-time telemetry and curated Dell "
                            "product knowledge, with links into the console. Per "
                            "StorageReview it calls a customer-hosted LLM through a "
                            "configurable endpoint: base URL, API key, model selection. No "
                            "model ships in the appliance by that description."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="identity",
        name="Identity and access",
        blurb=(
            L(
                standard=(
                    "One sign-in now reaches both policies and storage, so who "
                    "holds it matters more than it did."
                ),
                novice=(
                    "A single sign-in now reaches both the backup rules and the "
                    "storage. So it matters more than it used to who holds that "
                    "sign-in."
                ),
                expert=(
                    "One sign-in spans policies and storage, which raises its "
                    "value."
                ),
            )
        ),
        limits="Set once for both halves; the sources do not say whether compliance-mode retention lock still requires a separate security-officer role",
        region_ids=["access"],
        options=[
            CatalogOption(
                id="sso",
                name="Single sign-on",
                summary="Sign-in delegated to the organisation's identity provider.",
                details=(
                    L(
                        standard=(
                            "StorageReview lists Okta, Microsoft Entra ID, PingOne "
                            "and RSA SecurID. Single sign-on means an account "
                            "disabled in the directory loses access here at once, "
                            "on both the policy side and the storage side, which was "
                            "not guaranteed when each product kept its own users."
                        ),
                        novice=(
                            "Single sign-on means people sign in through the login service "
                            "their organisation already uses for everything else. "
                            "StorageReview lists Okta, Microsoft Entra ID, PingOne and RSA "
                            "SecurID. The benefit shows when someone leaves. Once their "
                            "account is switched off in the organisation's directory, they "
                            "lose access here straight away, on the side with the backup "
                            "rules and on the storage side alike. That was not guaranteed "
                            "when each of the two products kept its own list of users."
                        ),
                        expert=(
                            "Okta, Entra ID, PingOne, RSA SecurID (StorageReview). A "
                            "directory-disabled account loses access at once on both the "
                            "policy and storage sides, which separate user stores did not "
                            "guarantee."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="mfa",
                name="Multi-factor authentication",
                summary="Time-based one-time codes from a standard authenticator app.",
                details=(
                    L(
                        standard=(
                            "TOTP (time-based one-time password) codes from Google "
                            "Authenticator, Microsoft Authenticator, Authy, Duo or "
                            "LastPass, per the review. With one console controlling "
                            "everything, a stolen password alone must not be enough; "
                            "this is the control that makes one control plane a "
                            "reasonable trade."
                        ),
                        novice=(
                            "Multi-factor authentication asks for a second proof of "
                            "identity besides the password. Here the second proof is a "
                            "TOTP, a time-based one-time password: a short code that "
                            "changes every few seconds. It comes from a phone app, and the "
                            "review names Google Authenticator, Microsoft Authenticator, "
                            "Authy, Duo and LastPass. Because one screen now controls "
                            "everything, a stolen password alone must not be enough to get "
                            "in. This is the safeguard that makes putting everything behind "
                            "one control plane a reasonable bargain."
                        ),
                        expert=(
                            "TOTP from Google Authenticator, Microsoft Authenticator, "
                            "Authy, Duo or LastPass, per the review. With one console over "
                            "everything, a stolen password alone must not suffice; this is "
                            "what makes one control plane a reasonable trade."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="rbac-audit",
                name="Roles and audit log",
                summary=(
                    "Permissions attached to roles, and a record of who did what."
                ),
                details=(
                    L(
                        standard=(
                            "Role-based access control (RBAC) lets an operator run "
                            "and monitor jobs without being able to change retention "
                            "or delete copies. The audit log records administrative "
                            "actions across both halves in one place, where before "
                            "there were two logs to reconcile."
                        ),
                        novice=(
                            "Role-based access control, or RBAC, attaches permissions to a "
                            "job role and not to a named person. With it, an operator can "
                            "be allowed to run backup jobs and watch them without being "
                            "able to change how long copies are kept or to delete them. The "
                            "audit log is a record of what administrators did. It covers "
                            "both halves of the product in one place. Before, there were "
                            "two logs that had to be compared with each other."
                        ),
                        expert=(
                            "RBAC lets an operator run and monitor jobs without rights over "
                            "retention or deletion. One audit log across both halves, where "
                            "there were two to reconcile."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="policy",
        name="Protection policies",
        blurb=(
            L(
                standard=(
                    "The record this twin follows: which assets, how often, how "
                    "long, locked or not, and where else the copies go."
                ),
                novice=(
                    "A protection policy is the set of rules this twin follows from "
                    "start to finish. It says which things to back up, how often, "
                    "how long to keep the copies, whether they are locked against "
                    "deletion, and where else the copies are sent."
                ),
                expert=(
                    "The object the trace follows: assets, frequency, retention, "
                    "lock, further destinations."
                ),
            )
        ),
        limits="A policy creates a new storage unit by default; an existing one can be selected instead",
        region_ids=["policy-engine", "scheduler", "su-policy"],
        options=[
            CatalogOption(
                id="policy-core",
                name="Schedule, window and retention",
                summary=(
                    "Backup type and frequency, synthetic-full schedule, "
                    "execution window and retention period."
                ),
                details=(
                    L(
                        standard=(
                            (
                                "Assets are assigned to a policy and given a backup objective. "
                                "A synthetic full is "
                                + term("synthetic full", "a full backup assembled on the storage from an earlier full plus the changes since")
                                + ", so the source is not read end to end again. The execution "
                                "window limits when jobs may run. Retention says how long each "
                                "copy is kept. Progress is followed in the job view."
                            )
                        ),
                        novice=(
                            "The things to be protected, called assets, are assigned to a "
                            "policy and given a goal for their backups. One kind of backup "
                            "needs explaining. A synthetic full is a complete backup that "
                            "the storage puts together by itself, from an earlier complete "
                            "backup plus everything that has changed since. That way the "
                            "original system does not have to be read from beginning to end "
                            "again. The execution window sets the hours during which jobs "
                            "are allowed to run. Retention is how long each copy is kept. "
                            "Progress can be followed in the job view."
                        ),
                        expert=(
                            "Assets are assigned to a policy with a backup objective. A "
                            "synthetic full is assembled on the store from a prior full "
                            "plus changes, sparing the source a full read. Execution window "
                            "bounds job times; retention sets copy lifetime; progress in "
                            "the job view."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="policy-extended",
                name="Replication, vaulting, cloud tier and archive",
                summary=(
                    "Further destinations for the copies, set as options on "
                    "the same policy."
                ),
                details=(
                    L(
                        standard=(
                            "A policy can also replicate its copies to another "
                            "system, send them to a cyber recovery vault, tier them "
                            "to cloud storage, or archive them. StorageReview lists "
                            "these as policy options without detail. What a vault "
                            "does and why its link is closed most of the time is the "
                            "DellPowerProtect twin's subject; this twin stops at the "
                            "fact that the option sits in the policy and not in a "
                            "second console."
                        ),
                        novice=(
                            "A policy can also do four more things with its copies. It can "
                            "send duplicates to another system, which is called "
                            "replication. It can send them to a cyber recovery vault, an "
                            "isolated store kept for recovering after an attack. It can "
                            "move them to cloud storage, or put them into an archive. "
                            "StorageReview lists these as options in a policy and gives no "
                            "further detail. What a vault does, and why its connection is "
                            "closed most of the time, is the subject of the "
                            "DellPowerProtect twin. This twin goes no further than one "
                            "fact: the option is in the policy and not on a second control "
                            "screen."
                        ),
                        expert=(
                            "Policy options to replicate, vault, cloud-tier or archive "
                            "copies, listed by StorageReview without detail. Vault "
                            "behaviour is the DellPowerProtect twin's subject; here the "
                            "point is that the option sits in the policy, not a second "
                            "console."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="workloads",
        name="Assets and workloads",
        blurb="What can be put under a policy.",
        limits="The 240-asset estate in the trace is illustrative; discovery mechanics are Data Manager's and are not described in the PowerProtect One review",
        region_ids=["asset-inventory", *_ASSETS],
        options=[
            CatalogOption(
                id="wl-virtual",
                name="Virtual machines and containers",
                summary="VMware, Hyper-V, Nutanix AHV and Kubernetes.",
                details=(
                    "The hypervisors and container platform the review "
                    "lists. In Data Manager these are reached by registering "
                    "an asset source, such as a vCenter or a cluster, from "
                    "which individual assets are discovered and then "
                    "assigned to policies."
                ),
            ),
            CatalogOption(
                id="wl-apps",
                name="Databases and applications",
                summary="Oracle, SQL, Exchange and SAP HANA.",
                details=(
                    L(
                        standard=(
                            "Application-aware protection, so that a restored "
                            "database is consistent and its logs can be replayed. "
                            "Storage units can carry workload-specific tuning; the "
                            "review gives Oracle as its example."
                        ),
                        novice=(
                            "A database cannot simply be copied while it is busy, because "
                            "the copy might catch it halfway through a change. "
                            "Application-aware protection means the backup understands the "
                            "database. A restored database is then in a sound state, and "
                            "its logs, the running record of recent changes, can be played "
                            "back to bring it up to date. Storage spaces can also be tuned "
                            "to suit a particular kind of data, and the review gives Oracle "
                            "as its example."
                        ),
                        expert=(
                            "Application-aware, so restores are consistent and logs can be "
                            "replayed. Storage units can carry workload tuning; the "
                            "review's example is Oracle."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="wl-file",
                name="File systems and NAS",
                summary="File servers and network-attached storage shares.",
                details=(
                    "File-level protection for servers and for NAS shares. "
                    "See the DellPowerScale twin for the kind of scale-out "
                    "NAS such a policy might cover."
                ),
            ),
            CatalogOption(
                id="wl-storage-direct",
                name="Storage Direct Protection",
                summary=(
                    "Backups taken straight from Dell PowerStore and "
                    "PowerMax arrays."
                ),
                details=(
                    L(
                        standard=(
                            "The array sends its snapshots to protection storage "
                            "directly, without the data passing through the "
                            "application host. Listed in the review for PowerStore "
                            "and PowerMax; those arrays are the subjects of the "
                            "DellPowerStore and DellPowerMax twins."
                        ),
                        novice=(
                            "Here the storage system that holds the working data, called an "
                            "array, sends its own snapshots straight to the backup storage. "
                            "A snapshot is a frozen picture of the data at one moment. The "
                            "data does not pass through the server that runs the "
                            "application on its way. The review lists this for Dell's "
                            "PowerStore and PowerMax arrays, which are the subjects of the "
                            "DellPowerStore and DellPowerMax twins."
                        ),
                        expert=(
                            "Array snapshots go directly to protection storage, bypassing "
                            "the application host. Listed for PowerStore and PowerMax (see "
                            "their twins)."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Protection storage",
        blurb=(
            L(
                standard=(
                    "The Data Domain half: where copies are kept, in storage units "
                    "with their own limits."
                ),
                novice=(
                    "This is the storage half of the product, which comes from "
                    "Dell's Data Domain line. It is where the backup copies are "
                    "kept. The storage is divided into named spaces called storage "
                    "units, and each has its own limits."
                ),
                expert=(
                    "The Data Domain half: copies in storage units with per-unit "
                    "limits."
                ),
            )
        ),
        limits="Dell quotes 75:1 typical data reduction from its own testing and telemetry; real ratios depend on the data (see PhysicsDataDomain)",
        region_ids=["protection-store", "su-policy", "su-open"],
        options=[
            CatalogOption(
                id="storage-units",
                name="Storage units",
                summary=(
                    "Named spaces on the store with quotas, stream limits, "
                    "retention lock and workload tuning."
                ),
                details=(
                    L(
                        standard=(
                            "A storage unit gives one consumer of the store its own "
                            "accounting and limits: a soft quota that warns and a "
                            "hard quota that stops writes, a cap on concurrent "
                            "streams, retention lock, and tuning for the workload. "
                            "It serves either an internal policy or an external DD "
                            "Boost client. Units are created from the Infrastructure "
                            "tab, or by a policy when the policy is created."
                        ),
                        novice=(
                            "A storage unit gives one user of the storage its own separate "
                            "count of space used and its own limits. A soft quota gives a "
                            "warning when it is reached. A hard quota stops any more data "
                            "being written. There is a cap on how many backup jobs may "
                            "write at the same moment, the lock against early deletion, and "
                            "settings tuned to the kind of data. A storage unit serves one "
                            "of two kinds of user: a policy inside the product, or outside "
                            "backup software that connects through DD Boost. Storage units "
                            "are made from the Infrastructure tab, or made by a policy at "
                            "the moment the policy is created."
                        ),
                        expert=(
                            "Per-consumer accounting and limits: soft quota (warns), hard "
                            "quota (stops writes), concurrent-stream cap, retention lock, "
                            "workload tuning. Serves an internal policy or an external DD "
                            "Boost client. Created from the Infrastructure tab or by a "
                            "policy at creation."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="tiers",
                name="Active and cloud tiers",
                summary=(
                    "Recent copies on the appliance, older ones optionally "
                    "in object storage."
                ),
                details=(
                    L(
                        standard=(
                            "The active tier is the appliance's own deduplicated "
                            "storage. A cloud tier moves long-retention copies to "
                            "object storage while keeping them under the same "
                            "policy. The dashboard reports active-tier usage and "
                            "free space."
                        ),
                        novice=(
                            "The active tier is the storage inside the appliance itself, "
                            "where each distinct piece of data is kept only once. A cloud "
                            "tier is optional. It moves copies that must be kept for a long "
                            "time out to object storage in a cloud, and they stay under the "
                            "same policy. The summary screen reports how much of the active "
                            "tier is used and how much is free."
                        ),
                        expert=(
                            "Active tier: the appliance's deduplicated storage. Cloud tier: "
                            "long-retention copies in object storage under the same policy. "
                            "Dashboard reports active-tier usage and free space."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="capacity-licence",
                name="Capacity licensing",
                summary=(
                    "A 24 TB, 90-day temporary licence included; capacity "
                    "expanded to the licensed amount in one click."
                ),
                details=(
                    "Per StorageReview, the appliance includes a temporary "
                    "licence for up to 24 TB over 90 days. A permanent "
                    "licence is applied online or offline, after which "
                    "usable capacity is expanded to the licensed amount "
                    "with a single click. Prices are not published."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="open-access",
        name="Open access through DD Boost",
        blurb=(
            L(
                standard=(
                    "The storage is not reserved for Dell's backup software: other "
                    "tools write to it as a target."
                ),
                novice=(
                    "The storage is not kept only for Dell's own backup software. "
                    "Backup tools from other companies can write their backups to "
                    "it as well."
                ),
                expert=(
                    "Open to other backup tools as a target."
                ),
            )
        ),
        limits="The other tool keeps its own scheduler, catalog and console; only the storage it fills is managed here",
        region_ids=["dd-boost", "su-open", "third-party"],
        options=[
            CatalogOption(
                id="boost-protocol",
                name="DD Boost",
                summary=(
                    "Data Domain's client protocol, which deduplicates at "
                    "the source and sends only new data."
                ),
                details=(
                    L(
                        standard=(
                            "With DD Boost the client side splits the backup into "
                            "segments, asks the store which it already has, and "
                            "sends only the rest. Less data crosses the network and "
                            "the store does less work. Dell's own agents use it, and "
                            "so can any backup application that has integrated it."
                        ),
                        novice=(
                            "With DD Boost, the computer being backed up does some of the "
                            "work. It cuts the backup into pieces called segments. It asks "
                            "the storage which of those pieces it already has, and sends "
                            "only the ones that are missing. Less data crosses the network, "
                            "and the storage has less to do. Dell's own backup agents use "
                            "DD Boost. So can any backup software whose maker has built DD "
                            "Boost into it."
                        ),
                        expert=(
                            "The client segments the backup, asks the store which segments "
                            "it holds, and sends only the rest: less on the wire, less work "
                            "at the store. Used by Dell's agents and any application that "
                            "has integrated it."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="boost-partners",
                name="Third-party backup applications",
                summary=(
                    "Commvault, Veeam, HYCU and other DD Boost ecosystem "
                    "partners."
                ),
                details=(
                    L(
                        standard=(
                            "A storage unit is exposed externally through DD Boost "
                            "and the third-party application writes to it directly, "
                            "with no change to that application's own software "
                            "stack. StorageReview and Dell's sponsored coverage name "
                            "Commvault, Veeam and HYCU. This is what Dell means by "
                            "an open architecture: an organisation can adopt the "
                            "platform's storage without replacing backup software "
                            "it already runs."
                        ),
                        novice=(
                            "A storage space is opened to the outside through DD Boost. "
                            "Backup software from another company then writes to it "
                            "directly, and nothing in that software has to be changed. "
                            "StorageReview, and articles that Dell sponsored, name "
                            "Commvault, Veeam and HYCU. This is what Dell means when it "
                            "calls the design an open architecture. An organisation can "
                            "start using this product's storage without replacing the "
                            "backup software it already runs."
                        ),
                        expert=(
                            "A storage unit exposed over DD Boost; the third-party "
                            "application writes directly, stack unchanged. Commvault, Veeam "
                            "and HYCU are named by StorageReview and Dell's sponsored "
                            "coverage. Dell's open architecture: adopt the storage without "
                            "replacing the backup software."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="security",
        name="Hardening and immutability",
        blurb=(
            L(
                standard=(
                    "What protects the copies from someone who has got in, and what "
                    "the cryptography is certified against."
                ),
                novice=(
                    "Two things are covered here. One is what protects the backup "
                    "copies from a person who has already broken in. The other is "
                    "which official standards the encryption has been tested "
                    "against."
                ),
                expert=(
                    "Copy protection against an insider or intruder, and the "
                    "cryptographic certifications."
                ),
            )
        ),
        limits="StorageReview reports FIPS 140-2 for cryptographic operations (it writes '140/2') and Common Criteria readiness; certificate numbers and levels are not given",
        region_ids=["retention-lock", "protection-store", "dashboard"],
        options=[
            CatalogOption(
                id="retention-lock-modes",
                name="Retention lock: governance and compliance",
                summary=(
                    "Copies cannot be deleted or altered before their "
                    "retention expires, even by an elevated administrator."
                ),
                details=(
                    L(
                        standard=(
                            "Governance mode enforces the lock but allows it to be "
                            "reverted with the right authority. Compliance mode does "
                            "not allow that at all, which is what regulators asking "
                            "for write-once storage mean. The lock is requested in "
                            "the policy or on the storage unit and enforced by the "
                            "store."
                        ),
                        novice=(
                            "The lock has two modes. Governance mode enforces the lock, but "
                            "someone with the right authority can undo it. Compliance mode "
                            "does not allow that at all, for anyone. Compliance mode is "
                            "what regulators mean when they ask for write-once storage, "
                            "where data can be written one time and never altered "
                            "afterwards. The lock is asked for in the policy or on the "
                            "storage space, and the storage is what enforces it."
                        ),
                        expert=(
                            "Governance: enforced, revertible with authority. Compliance: "
                            "not revertible, the WORM regulators mean. Requested in the "
                            "policy or on the storage unit, enforced by the store."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="encryption-fips",
                name="Encryption and FIPS 140-2",
                summary=(
                    "All in-flight data encrypted; at-rest encryption "
                    "optional; FIPS 140-2 for cryptographic operations."
                ),
                details=(
                    L(
                        standard=(
                            "FIPS 140-2 is the US federal standard for cryptographic "
                            "modules. The review says the platform supports it for "
                            "cryptographic operations, that Common Criteria "
                            "readiness is part of the same posture, and that Dell "
                            "runs ongoing scans for malware, rootkits, operating-"
                            "system vulnerabilities, container integrity and web API "
                            "flaws. Which validated modules and certificate numbers "
                            "apply is not stated there."
                        ),
                        novice=(
                            "FIPS 140-2 is the United States government's standard for the "
                            "components that carry out encryption. The review says the "
                            "product supports it for its encryption work. It says that "
                            "readiness for Common Criteria, an international security "
                            "evaluation, is part of the same approach. And it says Dell "
                            "runs continuing scans for five things: malicious software, "
                            "rootkits (malicious software that hides deep in a system), "
                            "weaknesses in the operating system, tampering with the "
                            "product's software containers, and flaws in its web interface "
                            "for programs. The review does not say exactly which tested "
                            "components and certificate numbers apply."
                        ),
                        expert=(
                            "FIPS 140-2 supported for cryptographic operations; Common "
                            "Criteria readiness part of the same posture; ongoing scans for "
                            "malware, rootkits, OS vulnerabilities, container integrity and "
                            "web API flaws (per the review). Validated modules and "
                            "certificate numbers unstated."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="anomaly-detection",
                name="Anomaly detection",
                summary=(
                    "Backup data examined for patterns that suggest "
                    "corruption, misconfiguration or ransomware."
                ),
                details=(
                    L(
                        standard=(
                            "Flagged events appear in a dedicated view where they "
                            "can be reported on, marked safe or isolated; custom "
                            "rules and policy-level exclusions reduce false "
                            "positives. Dell's sponsored coverage describes it as "
                            "machine-learning based and working from metadata, "
                            "configuration and behaviour. It is an early warning. "
                            "Reading every byte to name the last clean copy is a "
                            "different capability; see the DellCyberDetect twin."
                        ),
                        novice=(
                            "Events that the product flags as suspicious appear in their "
                            "own view. There an administrator can report on them, mark them "
                            "as safe, or set the suspect data apart. Custom rules, and "
                            "exclusions written into a policy, cut down the false alarms. "
                            "Articles that Dell sponsored describe the feature as based on "
                            "machine learning, and as working from information about the "
                            "backups, from settings and from behaviour. It is an early "
                            "warning and no more. Reading every byte of the data to name "
                            "the last clean copy is a different ability, shown in the "
                            "DellCyberDetect twin."
                        ),
                        expert=(
                            "Flagged events get a dedicated view: report, mark safe or "
                            "isolate; custom rules and policy-level exclusions cut false "
                            "positives. Described in Dell's sponsored coverage as ML over "
                            "metadata, configuration and behaviour. An early warning; "
                            "full-content analysis to name the last clean copy is "
                            "DellCyberDetect's."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="lifecycle",
        name="Day one and updates",
        blurb=(
            L(
                standard=(
                    "Getting it running and keeping it current, without a "
                    "compatibility matrix between two products."
                ),
                novice=(
                    "Getting the product running on the first day and keeping its "
                    "software up to date afterwards. There is no longer a table to "
                    "consult showing which versions of two separate products work "
                    "together."
                ),
                expert=(
                    "Deployment and updates, with no cross-product compatibility "
                    "matrix."
                ),
            )
        ),
        limits="Under ten minutes to usable is one reviewer's run; 75% faster deployment is Dell's internal analysis",
        region_ids=["updater", "appliance", *_ORCH],
        options=[
            CatalogOption(
                id="day-one",
                name="Get Started workflow",
                summary=(
                    "Networking, time and iDRAC, then notifications, "
                    "AutoSupport, security and licence."
                ),
                details=(
                    L(
                        standard=(
                            (
                                "Initial setup covers host networking, time settings and iDRAC "
                                "access. A Get Started workflow then walks through email "
                                "notifications, AutoSupport ("
                                + term("AutoSupport", "Dell's phone-home support telemetry")
                                + "), security settings and licensing. StorageReview had the "
                                "system up and usable in under ten minutes once the "
                                "configuration was applied. Dell claims a 75% reduction in "
                                "deployment time, from an internal analysis dated April 2026."
                            )
                        ),
                        novice=(
                            "The first setup covers the machine's network settings, its "
                            "clock, and access to its iDRAC, the small management computer "
                            "inside Dell servers. A guided sequence called Get Started then "
                            "leads the administrator through four things: email alerts, "
                            "AutoSupport (a feature that sends readings back to Dell's "
                            "support team), security settings and the licence. "
                            "StorageReview had the system running and ready to use in under "
                            "ten minutes once the settings were applied. Dell claims that "
                            "deployment takes 75% less time, a figure from an internal "
                            "analysis dated April 2026."
                        ),
                        expert=(
                            "Host networking, time, iDRAC; then Get Started: email "
                            "notifications, AutoSupport, security, licensing. "
                            "StorageReview: usable in under ten minutes once configured. "
                            "Dell claims 75% less deployment time (internal analysis, April "
                            "2026)."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="one-click-update",
                name="One-click updates",
                summary=(
                    "Updates checked online or uploaded, applied to both "
                    "halves in one action."
                ),
                details=(
                    L(
                        standard=(
                            "The platform checks online with Dell or accepts a "
                            "manually uploaded package, which matters for sites with "
                            "no outbound connection. Applying it is one click. With "
                            "separately deployed products, Data Manager and the Data "
                            "Domain operating system are upgraded independently and "
                            "must be kept at versions that are supported together."
                        ),
                        novice=(
                            "The product can check with Dell over the internet for updates. "
                            "It can also accept an update file that someone has uploaded by "
                            "hand, which matters for sites that allow no outgoing "
                            "connections. Applying the update takes one click. When the two "
                            "halves were separate products, Data Manager and the Data "
                            "Domain's operating system were upgraded separately. They had "
                            "to be kept at versions that Dell supports together."
                        ),
                        expert=(
                            "Online check or manual upload (for sites with no outbound "
                            "connection), applied in one click. Separately deployed, Data "
                            "Manager and DD OS upgrade independently and must stay at "
                            "mutually supported versions."
                        ),
                    )
                ),
            ),
        ],
    ),
]
