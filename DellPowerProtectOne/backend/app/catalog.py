"""Capability catalog for the PowerProtect One twin — backend data, not
frontend code, exactly like the other twins. Categories map onto the platform
map's regions via ``region_ids`` so the UI can light up where an option lives.
Copy is written for a technically skilled reader new to data protection:
control plane, protection policy, storage unit, DD Boost, retention lock and
synthetic full are spelled out on first use. Facts come from StorageReview's
May 2026 review and Dell's product page; Dell's numeric claims are labelled as
Dell's, and what the sources do not state is said to be unstated."""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

_ORCH = ["asset-inventory", "policy-engine", "scheduler"]
_ASSETS = ["assets-vm", "assets-db", "assets-nas"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Platform and form factor",
        blurb=(
            "What you actually receive: an appliance holding both the "
            "orchestration software and the protection storage."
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
            ),
        ],
    ),
    CatalogCategory(
        id="control",
        name="Control plane",
        blurb=(
            "The one console, and what it concretely covers: policies, "
            "assets, storage, jobs, health."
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
            ),
            CatalogOption(
                id="unified-dashboard",
                name="Unified dashboard",
                summary=(
                    "Jobs, health, capacity, protected assets, reduction and "
                    "anomalies across every registered system in one view."
                ),
                details=(
                    "Job activity (running, completed, failed), health "
                    "broken into services, protection, storage and security, "
                    "active-tier usage and free space, total protected "
                    "assets, recent anomalies and data-reduction efficiency. "
                    "The practical gain is correlation: a failed job and the "
                    "full storage unit that caused it are on the same page. "
                    "Fleet-wide trending across many products is a different "
                    "tool's job; see the DellCloudIQ twin."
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
                    "The assistant answers questions such as which backups "
                    "failed or which systems are unprotected, using "
                    "real-time telemetry and curated Dell product knowledge, "
                    "and links to the relevant view. Per StorageReview it "
                    "connects to a large language model the customer hosts, "
                    "through a configurable API endpoint: setup needs a base "
                    "URL, an API key and a model selection. No model ships "
                    "inside the appliance according to that description."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="identity",
        name="Identity and access",
        blurb=(
            "One sign-in now reaches both policies and storage, so who "
            "holds it matters more than it did."
        ),
        limits="Set once for both halves; the sources do not say whether compliance-mode retention lock still requires a separate security-officer role",
        region_ids=["access"],
        options=[
            CatalogOption(
                id="sso",
                name="Single sign-on",
                summary="Sign-in delegated to the organisation's identity provider.",
                details=(
                    "StorageReview lists Okta, Microsoft Entra ID, PingOne "
                    "and RSA SecurID. Single sign-on means an account "
                    "disabled in the directory loses access here at once, "
                    "on both the policy side and the storage side, which was "
                    "not guaranteed when each product kept its own users."
                ),
            ),
            CatalogOption(
                id="mfa",
                name="Multi-factor authentication",
                summary="Time-based one-time codes from a standard authenticator app.",
                details=(
                    "TOTP (time-based one-time password) codes from Google "
                    "Authenticator, Microsoft Authenticator, Authy, Duo or "
                    "LastPass, per the review. With one console controlling "
                    "everything, a stolen password alone must not be enough; "
                    "this is the control that makes one control plane a "
                    "reasonable trade."
                ),
            ),
            CatalogOption(
                id="rbac-audit",
                name="Roles and audit log",
                summary=(
                    "Permissions attached to roles, and a record of who did what."
                ),
                details=(
                    "Role-based access control (RBAC) lets an operator run "
                    "and monitor jobs without being able to change retention "
                    "or delete copies. The audit log records administrative "
                    "actions across both halves in one place, where before "
                    "there were two logs to reconcile."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="policy",
        name="Protection policies",
        blurb=(
            "The record this twin follows: which assets, how often, how "
            "long, locked or not, and where else the copies go."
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
                    "Assets are assigned to a policy and given a backup "
                    "objective. A synthetic full is a full backup assembled "
                    "on the storage from an earlier full plus the changes "
                    "since, so the source is not read end to end again. The "
                    "execution window limits when jobs may run. Retention "
                    "says how long each copy is kept. Progress is followed "
                    "in the job view."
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
                    "A policy can also replicate its copies to another "
                    "system, send them to a cyber recovery vault, tier them "
                    "to cloud storage, or archive them. StorageReview lists "
                    "these as policy options without detail. What a vault "
                    "does and why its link is closed most of the time is the "
                    "DellPowerProtect twin's subject; this twin stops at the "
                    "fact that the option sits in the policy and not in a "
                    "second console."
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
                    "Application-aware protection, so that a restored "
                    "database is consistent and its logs can be replayed. "
                    "Storage units can carry workload-specific tuning; the "
                    "review gives Oracle as its example."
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
                    "The array sends its snapshots to protection storage "
                    "directly, without the data passing through the "
                    "application host. Listed in the review for PowerStore "
                    "and PowerMax; those arrays are the subjects of the "
                    "DellPowerStore and DellPowerMax twins."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Protection storage",
        blurb=(
            "The Data Domain half: where copies are kept, in storage units "
            "with their own limits."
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
                    "A storage unit gives one consumer of the store its own "
                    "accounting and limits: a soft quota that warns and a "
                    "hard quota that stops writes, a cap on concurrent "
                    "streams, retention lock, and tuning for the workload. "
                    "It serves either an internal policy or an external DD "
                    "Boost client. Units are created from the Infrastructure "
                    "tab, or by a policy when the policy is created."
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
                    "The active tier is the appliance's own deduplicated "
                    "storage. A cloud tier moves long-retention copies to "
                    "object storage while keeping them under the same "
                    "policy. The dashboard reports active-tier usage and "
                    "free space."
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
            "The storage is not reserved for Dell's backup software: other "
            "tools write to it as a target."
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
                    "With DD Boost the client side splits the backup into "
                    "segments, asks the store which it already has, and "
                    "sends only the rest. Less data crosses the network and "
                    "the store does less work. Dell's own agents use it, and "
                    "so can any backup application that has integrated it."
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
                    "A storage unit is exposed externally through DD Boost "
                    "and the third-party application writes to it directly, "
                    "with no change to that application's own software "
                    "stack. StorageReview and Dell's sponsored coverage name "
                    "Commvault, Veeam and HYCU. This is what Dell means by "
                    "an open architecture: an organisation can adopt the "
                    "platform's storage without replacing backup software "
                    "it already runs."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="security",
        name="Hardening and immutability",
        blurb=(
            "What protects the copies from someone who has got in, and what "
            "the cryptography is certified against."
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
                    "Governance mode enforces the lock but allows it to be "
                    "reverted with the right authority. Compliance mode does "
                    "not allow that at all, which is what regulators asking "
                    "for write-once storage mean. The lock is requested in "
                    "the policy or on the storage unit and enforced by the "
                    "store."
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
                    "FIPS 140-2 is the US federal standard for cryptographic "
                    "modules. The review says the platform supports it for "
                    "cryptographic operations, that Common Criteria "
                    "readiness is part of the same posture, and that Dell "
                    "runs ongoing scans for malware, rootkits, operating-"
                    "system vulnerabilities, container integrity and web API "
                    "flaws. Which validated modules and certificate numbers "
                    "apply is not stated there."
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
                    "Flagged events appear in a dedicated view where they "
                    "can be reported on, marked safe or isolated; custom "
                    "rules and policy-level exclusions reduce false "
                    "positives. Dell's sponsored coverage describes it as "
                    "machine-learning based and working from metadata, "
                    "configuration and behaviour. It is an early warning. "
                    "Reading every byte to name the last clean copy is a "
                    "different capability; see the DellCyberDetect twin."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="lifecycle",
        name="Day one and updates",
        blurb=(
            "Getting it running and keeping it current, without a "
            "compatibility matrix between two products."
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
                    "Initial setup covers host networking, time settings "
                    "and iDRAC access. A Get Started workflow then walks "
                    "through email notifications, AutoSupport (Dell's "
                    "phone-home support telemetry), security settings and "
                    "licensing. StorageReview had the system up and usable "
                    "in under ten minutes once the configuration was "
                    "applied. Dell claims a 75% reduction in deployment "
                    "time, from an internal analysis dated April 2026."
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
                    "The platform checks online with Dell or accepts a "
                    "manually uploaded package, which matters for sites with "
                    "no outbound connection. Applying it is one click. With "
                    "separately deployed products, Data Manager and the Data "
                    "Domain operating system are upgraded independently and "
                    "must be kept at versions that are supported together."
                ),
            ),
        ],
    ),
]
