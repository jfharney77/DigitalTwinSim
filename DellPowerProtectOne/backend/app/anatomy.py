"""Platform-map data: PowerProtect One drawn as one control plane over two engines.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized. It is a logical map, not a picture of the appliance.

Top to bottom the map reads in the order a decision travels:

* the **second console** — the separate Data Domain console a deployment of
  two products has. It is drawn dashed above the storage column and never
  built; it lights only on the steps where the counterfactual in the trace
  would have to cross from one product to the other;
* the **control plane**, one band across the full width. It is the only shape
  on the map that spans both engines, and the tests pin that;
* its three services: **identity**, the **dashboard**, **licence and updates**;
* the two engines side by side with an empty gap between them — the
  **orchestration** half on the left (inventory, policy engine, scheduler:
  what PowerProtect Data Manager does) and the **protection storage** half on
  the right (the deduplicating store, retention lock, storage units, DD
  Boost: what PowerProtect Data Domain does);
* and along the bottom the things outside the platform that write to it: the
  protected **assets** under the orchestration column, and a **third-party
  backup tool** under the storage column, beside the appliance hardware.

The geometry lessons, all pinned by tests: exactly one region spans both
engines; nothing is drawn in the gap between them (a hand-off is not a place
on this map); the ghost console covers the storage column only; and the
third-party tool sits under storage, clear of the orchestration column,
because it reaches the store without using Dell's orchestration at all.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import PlatformAnatomy, PlatformRegion, Photo, SourceLink, Stat

PLATFORM_ILLO = Photo(
    url="/powerprotect-one-control-plane.svg",
    caption=(
        "One control plane, schematically: on the left, two products each "
        "with its own console and values carried between them by hand; on "
        "the right, one console over both engines."
    ),
    credit="Schematic illustration by this project — not a Dell product image",
)

_ASSET_NOTE = (
    " The asset count in the trace (240) is illustrative. Workload support "
    "listed in StorageReview's review: VMware, Hyper-V, Nutanix AHV, "
    "Kubernetes, Oracle, SQL, Exchange, SAP HANA, file systems and NAS."
)


def _asset(i: int, rid: str, label: str, what: str) -> PlatformRegion:
    return PlatformRegion(
        id=rid, kind="asset", label=label,
        x=4 + 14.5 * i, y=53, w=13, h=10,
        description=what + _ASSET_NOTE,
    )


ANATOMY = PlatformAnatomy(
    id="powerprotect-one",
    name="PowerProtect One · one control plane",
    vendor="Dell Technologies",
    form_factor="Appliance (Dell publishes a PowerProtect One appliance spec sheet; the review unit was a rack server managed through iDRAC)",
    generation="PowerProtect Data Manager + PowerProtect Data Domain under one control plane · Dell Technologies World, May 2026",
    year=2026,
    width=100,
    height=66,
    overview=L(
        novice=(
            "Backing up a company's data has long taken two different "
            "products. One is software that knows what needs protecting and "
            "when: it keeps a list of the servers and databases, holds the "
            "rules for how often to copy them and how long to keep the "
            "copies, and starts the jobs. Dell's is called PowerProtect Data "
            "Manager. The other is the storage the copies land on, built to "
            "keep many versions in little space. Dell's is called PowerProtect "
            "Data Domain. Each had its own screen to log in to, its own "
            "users, its own updates, and settings in one often had to be "
            "typed again into the other. PowerProtect One, which Dell "
            "launched in May 2026, puts both under a single set of controls, "
            "which engineers call a control plane. The map shows it as one "
            "band across the top with the two halves beneath it. The dashed "
            "box above the band is the second screen you no longer open. "
            "This twin follows one backup rule, called a policy, from the "
            "moment it is written, and counts how many times anyone has to "
            "carry a setting from one product to the other. The count stays "
            "at zero. What it does not do is make the first backup faster: "
            "the data still has to be copied."
        ),
        plain=(
            "Data protection has usually meant two products: backup software "
            "that tracks assets, holds policies and runs jobs (Dell's is "
            "PowerProtect Data Manager), and protection storage that keeps "
            "the copies (PowerProtect Data Domain). Each had its own console, "
            "users and updates, and some settings had to be entered in both. "
            "PowerProtect One, launched in May 2026, puts both under one "
            "control plane: one console for policies, assets and storage. "
            "The map draws that as a single band over two engines, with the "
            "console you no longer need dashed above the storage side. The "
            "trace follows one policy through its life and counts hand-offs "
            "between consoles: zero here, six on the two-product version by "
            "this twin's count. The storage also stays open: other vendors' "
            "backup tools can write to it through DD Boost, Data Domain's "
            "client protocol. The first full backup is still slow, because "
            "one console does not move data any faster."
        ),
        standard=(
            "Dell PowerProtect One (Dell Technologies World, May 2026) "
            "combines PowerProtect Data Manager, the software that inventories "
            "assets, holds protection policies and schedules jobs, with "
            "PowerProtect Data Domain, the deduplicating protection storage "
            "those jobs write to, under a single control plane for policies, "
            "assets and operational workflows. The map draws the claim "
            "literally: one band spans both engines and nothing else does, "
            "the gap between the engines is empty, and the console a separate "
            "Data Domain would have is drawn dashed and never built. The "
            "trace follows a protection policy, not the data: assets are "
            "added, a policy is written once, creating it makes its storage "
            "unit (a quota'd, lockable namespace on the store), jobs run, and "
            "later edits and updates happen in the same place. The hero "
            "counters are controlPlanes, which exists to be 1, and "
            "manualHandoffs, which exists to be 0; beside them runs a "
            "counterfactual for separately deployed products, which by this "
            "twin's reading crosses six seams. The platform stays open: a "
            "storage unit can be exposed through DD Boost (Data Domain's "
            "client-side dedupe protocol) to Commvault, Veeam, HYCU and other "
            "ecosystem tools. The honest limits: the first full backup is the "
            "longest stage with or without unification, a third-party tool "
            "keeps its own console, and one control plane is one thing to "
            "secure. Dell's figure of 50% less management overhead is Dell's "
            "internal analysis; model numbers and capacities are on a spec "
            "sheet this twin does not reproduce."
        ),
        technical=(
            "PowerProtect One: PPDM (inventory, policy, scheduling) and "
            "Data Domain (DDOS dedupe store, storage units, Retention Lock, "
            "DD Boost) behind one control plane with a unified dashboard, "
            "SSO/MFA/RBAC, licensing and one-click updates. Policy creation "
            "provisions a storage unit by default (quotas, stream limits, "
            "retention lock, workload tuning); storage units can instead be "
            "exposed over DD Boost to third-party backup applications. "
            "Trace = policy lifecycle; invariants: controlPlanes in {0,1}, "
            "manualHandoffs == 0, cfHandoffs = seams crossed (6 at steady, "
            "the twin's count), first full is the unique max cycleCost. "
            "Security per StorageReview: FIPS 140-2 for cryptographic "
            "operations, in-flight encryption always, at-rest optional, "
            "Common Criteria readiness. Capacities, model list and upgrade "
            "path from existing estates: not reproduced here."
        ),
        expert=(
            "PPDM + DD under one control plane. Policy create provisions the "
            "SU; SUs also exportable over DD Boost to third-party tools. "
            "controlPlanes = 1, manualHandoffs = 0, cf = 2 consoles / 6 "
            "seams (twin's count). First full still dominates."
        ),
    ),
    regions=[
        PlatformRegion(
            id="second-console", kind="ghost", label="Second console (not here)",
            x=54, y=2, w=42, h=6,
            description=(
                L(
                    standard=(
                        "The console a separately deployed Data Domain has: Data "
                        "Domain System Manager, or Data Domain Management Center for "
                        "several systems. In that arrangement the storage "
                        "administrator signs in here to create DD Boost users, tune "
                        "storage units, enable retention lock, watch capacity and "
                        "apply storage upgrades, while policies and jobs live in Data "
                        "Manager's own console. On this map it is drawn dashed and is "
                        "never built. It lights only on the steps where the "
                        "two-product counterfactual would have to cross from one "
                        "console to the other. It sits over the storage column and "
                        "nowhere else: it could never see the policy side."
                    ),
                    novice=(
                        "This box shows a second control screen that this product does "
                        "not have. Before PowerProtect One, the backup software (Data "
                        "Manager) and the backup storage (Data Domain) were two "
                        "products, and each had its own screen to sign in to. The "
                        "storage one is called Data Domain System Manager, or Data "
                        "Domain Management Center when there are several storage "
                        "systems. In that older arrangement the storage administrator "
                        "signed in here to create the accounts the backup software uses "
                        "to write (DD Boost users), adjust the storage spaces, switch "
                        "on the lock that stops copies being deleted, watch how full "
                        "the storage was and install storage upgrades. The backup rules "
                        "and the jobs lived on the other screen. On this map the box is "
                        "drawn with a dashed outline and is never built. It lights up "
                        "only on the steps where the older arrangement would have "
                        "forced someone to go from one screen to the other. It sits "
                        "above the storage column and nowhere else, because it could "
                        "never see the side where the backup rules are kept."
                    ),
                    expert=(
                        "The storage-side console of a separately deployed Data Domain: "
                        "DDSM, or DDMC for several systems, where DD Boost users, "
                        "storage units, retention lock, capacity and storage upgrades "
                        "were handled. Dashed, never built; lit only where the "
                        "two-product counterfactual would cross consoles. Sits over the "
                        "storage column only."
                    ),
                )
            ),
        ),
        PlatformRegion(
            id="control-plane", kind="control", label="PowerProtect One control plane",
            x=4, y=11, w=92, h=7,
            description=(
                L(
                    standard=(
                        (
                            "The one console and the interface behind it. A control plane "
                            "is "
                            + term("control plane", "the part of a system that decides and configures, as opposed to the part that moves data")
                            + ". StorageReview describes this one as a single control plane "
                            "for policies, assets and operational workflows, with a tree of "
                            "systems on the left and tabs for protection and "
                            "infrastructure. It is the only shape on the map that spans "
                            "both engines. Every step of the trace after power-on passes "
                            "through it, and none passes through anything else. That cuts "
                            "both ways: it is also the one thing an attacker would most "
                            "like to hold, which is why identity sits directly beneath it."
                        )
                    ),
                    novice=(
                        "This is the one screen an administrator signs in to, together "
                        "with the software behind it. The name control plane means the "
                        "part of a system that makes decisions and changes settings. It "
                        "is separate from the part that actually moves the data. The "
                        "review site StorageReview describes this one as a single "
                        "control plane for policies, assets and operational workflows. "
                        "It shows a tree of systems down the left side and tabs for "
                        "protection and for infrastructure. It is the only shape on the "
                        "map that stretches across both halves of the product, the half "
                        "that decides and the half that stores. Every step of the "
                        "playback after switching on passes through it, and none passes "
                        "through anything else. That has a drawback too. It is the one "
                        "thing an attacker would most like to get hold of. That is why "
                        "the box for sign-in and permissions is drawn directly "
                        "underneath it."
                    ),
                    expert=(
                        "The single console and its API: one control plane for "
                        "policies, assets and operational workflows (StorageReview), "
                        "with a system tree and Protection and Infrastructure tabs. The "
                        "only region spanning both engines; every step after power-on "
                        "goes through it. Also the prime target, hence identity "
                        "directly beneath."
                    ),
                )
            ),
        ),
        PlatformRegion(
            id="access", kind="access", label="Identity and roles",
            x=4, y=20, w=26, h=6,
            description=(
                L(
                    standard=(
                        (
                            "Who may sign in and what they may do, set once for both "
                            "halves. StorageReview lists single sign-on through Okta, "
                            "Microsoft Entra ID, PingOne and RSA SecurID; multi-factor "
                            "authentication (MFA) with time-based one-time codes from the "
                            "usual authenticator apps; role-based access control (RBAC, "
                            + term("RBAC", "permissions attached to roles and not to people")
                            + "); and audit logging. With two products the same directory, "
                            "roles and second factor were configured twice, and an account "
                            "removed from one could survive on the other."
                        )
                    ),
                    novice=(
                        "This part decides who is allowed to sign in and what each "
                        "person is allowed to do. It is set up once, and it covers both "
                        "halves of the product. StorageReview lists four ways to sign "
                        "in through a company's existing login service, called single "
                        "sign-on: Okta, Microsoft Entra ID, PingOne and RSA SecurID. It "
                        "also lists multi-factor authentication (MFA), which asks for a "
                        "second proof besides the password. Here that is a short code "
                        "that changes every few seconds, from one of the usual phone "
                        "apps. Then there is role-based access control (RBAC), where "
                        "permissions are attached to a job role and not to a named "
                        "person. And there is audit logging, a record of who did what. "
                        "When these were two products, the same login service, roles "
                        "and second proof had to be set up twice. An account that was "
                        "removed from one product could go on working in the other."
                    ),
                    expert=(
                        "Authentication and authorization, configured once for both "
                        "halves: SSO via Okta, Entra ID, PingOne or RSA SecurID; TOTP "
                        "MFA; RBAC; audit logging (StorageReview). With two products "
                        "all of it was configured twice, and a deprovisioned account "
                        "could survive on the other."
                    ),
                )
            ),
        ),
        PlatformRegion(
            id="dashboard", kind="insight", label="Dashboard and anomaly detection",
            x=37, y=20, w=26, h=6,
            description=(
                L(
                    standard=(
                        "The unified dashboard: running, completed and failed jobs "
                        "across every registered system, health split into services, "
                        "protection, storage and security, active-tier usage, "
                        "protected-asset totals, data reduction and recent anomalies, "
                        "in one view. Anomaly detection examines backup data for "
                        "patterns that suggest corruption, misconfiguration or "
                        "ransomware; flagged events can be marked safe or isolated, "
                        "and custom rules cut false positives. Deciding which copy "
                        "is clean is the DellCyberDetect twin's subject; here the "
                        "point is only that the flag and the job that produced it "
                        "are on the same screen. An AI assistant answers plain-"
                        "language questions against live telemetry, using a "
                        "large language model the customer hosts."
                    ),
                    novice=(
                        "This is the summary screen. In one view it shows which backup "
                        "jobs are running, finished or failed on every system that has "
                        "been added. It shows the health of the product, divided into "
                        "services, protection, storage and security. It shows how full "
                        "the main storage is, how many things are protected, how much "
                        "the data has been shrunk and any recent warnings. One feature, "
                        "anomaly detection, looks through backup data for patterns that "
                        "suggest something is wrong: damaged data, a wrong setting, or "
                        "ransomware, which is software that locks up files and demands "
                        "payment. An administrator can mark a warning as safe or set "
                        "the suspect data apart, and can write custom rules so there "
                        "are fewer false alarms. Working out which backup copy is the "
                        "last clean one is the subject of another twin, "
                        "DellCyberDetect. The point here is only that the warning and "
                        "the job that caused it appear on the same screen. There is "
                        "also an AI assistant that answers questions asked in ordinary "
                        "language, using current readings from the system. It works "
                        "through a large language model that the customer runs."
                    ),
                    expert=(
                        "Unified dashboard across registered systems: job states, "
                        "health by services, protection, storage and security, "
                        "active-tier usage, protected assets, data reduction, recent "
                        "anomalies. Anomaly detection flags corruption, "
                        "misconfiguration or ransomware patterns; events can be marked "
                        "safe or isolated, with custom rules. Flag and originating job "
                        "share a screen; naming the clean copy is DellCyberDetect's "
                        "subject. AI assistant over live telemetry on a customer-hosted "
                        "LLM."
                    ),
                )
            ),
        ),
        PlatformRegion(
            id="updater", kind="lifecycle", label="Licence and updates",
            x=70, y=20, w=26, h=6,
            description=(
                L(
                    standard=(
                        "Licensing and software updates for the whole platform. The "
                        "appliance arrives with a temporary licence (24 TB for 90 "
                        "days, per StorageReview); a permanent one is applied online "
                        "or offline, and capacity expands to the licensed amount in "
                        "one click. Updates are checked online or uploaded by hand "
                        "and applied in one click. With two products there were two "
                        "upgrade packages, and a compatibility matrix to read before "
                        "applying either."
                    ),
                    novice=(
                        "This part handles two chores for the whole product: the "
                        "licence, which is the permission to use it, and software "
                        "updates. The appliance arrives with a temporary licence that "
                        "allows 24 TB of storage for 90 days, according to "
                        "StorageReview. A permanent licence can be applied with or "
                        "without an internet connection. One click then opens up the "
                        "storage to the amount that was paid for. Updates are found by "
                        "checking online, or uploaded by hand, and are also applied "
                        "with one click. When these were two products, there were two "
                        "upgrade packages. An administrator had to read a table showing "
                        "which versions work together before applying either one."
                    ),
                    expert=(
                        "Licensing and updates for the whole platform. Ships with a "
                        "temporary licence (24 TB, 90 days, per StorageReview); "
                        "permanent licence online or offline; one-click capacity "
                        "expansion and one-click updates from online check or manual "
                        "upload. Two products meant two packages and a compatibility "
                        "matrix."
                    ),
                )
            ),
        ),
        PlatformRegion(
            id="asset-inventory", kind="orchestration", label="Asset inventory",
            x=4, y=30, w=13, h=14,
            description=(
                "The list of things that can be protected, and whether each "
                "one is. In Data Manager an asset source (a vCenter, a "
                "Kubernetes cluster, a database host with an agent) is "
                "registered and its assets are discovered from it. "
                "StorageReview's review says only that assets are added "
                "before a policy is assigned, so the discovery mechanics in "
                "PowerProtect One are taken from Data Manager and not from "
                "the review. An asset with no policy is visible here as "
                "unprotected, which is the question a backup administrator "
                "most needs answered."
            ),
        ),
        PlatformRegion(
            id="policy-engine", kind="orchestration", label="Policy engine",
            x=18.5, y=30, w=13, h=14,
            description=(
                L(
                    standard=(
                        "Where a protection policy lives. A policy names the assets, "
                        "the backup type and frequency, synthetic-full schedules, the "
                        "window jobs may run in, how long copies are kept, whether "
                        "they are retention-locked, and whether they are replicated, "
                        "vaulted, tiered to cloud or archived. In PowerProtect One, "
                        "creating a policy creates a new storage unit for it by "
                        "default (an existing one can be chosen). That one default "
                        "is this twin's signature step: the half that decides tells "
                        "the half that stores, and nobody carries the message."
                    ),
                    novice=(
                        "This is where a protection policy is kept. A policy is a "
                        "written set of rules for backing something up. It says which "
                        "things to protect, what kind of backup to take and how often, "
                        "and the hours during which backup jobs may run. It says how "
                        "long each copy is kept and whether copies are locked so that "
                        "they cannot be deleted early. It can also say whether copies "
                        "are sent on to another system, to an isolated vault, to cloud "
                        "storage or to an archive. In PowerProtect One, making a new "
                        "policy also makes a new space on the storage for its copies, "
                        "called a storage unit, unless the administrator picks an "
                        "existing one. That one built-in behaviour is the step this "
                        "twin is named for. The half of the product that decides tells "
                        "the half that stores what it needs, and no person has to carry "
                        "the message between them."
                    ),
                    expert=(
                        "Holds protection policies: assets, backup type and frequency, "
                        "synthetic-full schedule, execution window, retention, "
                        "retention lock, and replication, vaulting, cloud tier or "
                        "archive. Creating a policy creates its storage unit by default "
                        "(an existing one can be chosen). The signature step: no human "
                        "carries the setting between halves."
                    ),
                )
            ),
        ),
        PlatformRegion(
            id="scheduler", kind="orchestration", label="Scheduler and jobs",
            x=33, y=30, w=13, h=14,
            description=(
                L(
                    standard=(
                        "Turns policies into jobs and runs them in their windows. "
                        "Progress shows in the job view. This is the engine a "
                        "third-party backup tool does not use: when Veeam, Commvault "
                        "or HYCU writes to a storage unit here, its own scheduler "
                        "runs the job, and this one stays dark for that write."
                    ),
                    novice=(
                        "This part turns the written rules into actual backup jobs and "
                        "runs each job during the hours the rules allow. An "
                        "administrator follows progress in the job view. One kind of "
                        "backup does not use this part at all. When backup software "
                        "from another company, such as Veeam, Commvault or HYCU, writes "
                        "to a storage space here, that software's own scheduler runs "
                        "the job. This one stays dark on the map for that write."
                    ),
                    expert=(
                        "Turns policies into jobs inside their windows; progress in the "
                        "job view. Not used by third-party tools: when Veeam, Commvault "
                        "or HYCU writes to a storage unit, its own scheduler runs the "
                        "job and this stays dark."
                    ),
                )
            ),
        ),
        PlatformRegion(
            id="protection-store", kind="storage", label="Protection storage (Data Domain)",
            x=54, y=30, w=28, h=6.5,
            description=(
                L(
                    standard=(
                        "The Data Domain half: deduplicating protection storage, "
                        "with an active tier and an optional cloud tier. "
                        "Deduplication stores each unique piece of data once, so many "
                        "versions of a backup take little more room than one; how "
                        "that ratio emerges is the PhysicsDataDomain app's whole "
                        "subject and is not repeated here. In-flight data is always "
                        "encrypted and encryption at rest is optional (StorageReview). "
                        "Dell quotes a typical 75:1 data reduction; that is Dell's "
                        "figure from internal testing and field telemetry, and "
                        "actual results depend on the data."
                    ),
                    novice=(
                        "This is the storage half of the product, which comes from "
                        "Dell's Data Domain line. It keeps the backup copies. It has a "
                        "main area called the active tier and, as an option, a second "
                        "area in cloud storage. Its special skill is deduplication. It "
                        "stores each distinct piece of data only once, however many "
                        "backups contain it. So keeping many versions of a backup takes "
                        "up little more room than keeping one. How much space that "
                        "saves is the whole subject of another app, PhysicsDataDomain, "
                        "and is not repeated here. Data is always scrambled (encrypted) "
                        "while it travels, and scrambling it while it is stored is "
                        "optional, according to StorageReview. Dell quotes a typical "
                        "data reduction of 75 to 1. That figure is Dell's own, from its "
                        "internal testing and from readings sent back by customers' "
                        "systems, and the real result depends on the data."
                    ),
                    expert=(
                        "The Data Domain half: deduplicating protection storage, active "
                        "tier plus optional cloud tier. In-flight encryption always on, "
                        "at-rest optional (StorageReview). Dell quotes a typical 75:1 "
                        "reduction from internal testing and field telemetry; results "
                        "depend on the data. See PhysicsDataDomain for how the ratio "
                        "emerges."
                    ),
                )
            ),
        ),
        PlatformRegion(
            id="retention-lock", kind="lock", label="Retention lock",
            x=84, y=30, w=12, h=6.5,
            description=(
                L(
                    standard=(
                        "Prevents a stored copy being deleted or changed before its "
                        "retention period ends, even by an administrator with "
                        "elevated rights. Two modes: governance (can be reverted "
                        "with the right authority) and compliance (cannot). The "
                        "policy asks for the lock and the store enforces it. In a "
                        "two-product deployment the lock mode is enabled on the Data "
                        "Domain and the retention period is set in the Data Manager "
                        "policy, and the two have to agree. Whether compliance mode "
                        "here still needs a separate security-officer role on the "
                        "storage side is not stated in the sources this twin used."
                    ),
                    novice=(
                        "Retention lock stops a stored copy from being deleted or "
                        "changed before its keeping period is over. It stops everyone, "
                        "even an administrator with the highest permissions. It has two "
                        "modes. In governance mode the lock can be undone by someone "
                        "with the right authority. In compliance mode it cannot be "
                        "undone by anyone. The policy asks for the lock, and the "
                        "storage is what enforces it. When these were two products, the "
                        "lock mode was switched on at the Data Domain storage and the "
                        "keeping period was set in the Data Manager policy, and the two "
                        "had to match. One thing is not stated in the sources this twin "
                        "used: whether compliance mode here still needs a separate "
                        "security officer account on the storage side."
                    ),
                    expert=(
                        "Blocks deletion or change before retention expires, even by an "
                        "elevated administrator. Governance mode is revertible with "
                        "authority; compliance mode is not. Policy requests, store "
                        "enforces. With two products the mode was set on the Data "
                        "Domain and the period in Data Manager, and they had to agree. "
                        "Whether compliance mode still needs a storage-side security "
                        "officer is unstated in the sources."
                    ),
                )
            ),
        ),
        PlatformRegion(
            id="su-policy", kind="storageunit", label="Storage unit · policy",
            x=54, y=38, w=20, h=6,
            description=(
                L(
                    standard=(
                        (
                            "A storage unit is "
                            + term("storage unit", "a named, separately accountable space on the store")
                            + ", with soft and hard quotas, stream limits (how many jobs may "
                            "write at once), retention lock and workload-specific tuning. "
                            "This one was created by the policy when the policy was "
                            "created. Nobody opened a storage console to make it, and "
                            "nobody copied its name or credentials into the backup "
                            "software."
                        )
                    ),
                    novice=(
                        "A storage unit is a named space set aside on the storage. Its "
                        "use is counted separately from everyone else's. It can have a "
                        "soft limit that gives a warning and a hard limit that stops "
                        "more data being written, both called quotas. It can have a cap "
                        "on how many backup jobs may write to it at the same time, "
                        "called a stream limit. It can have the lock that stops copies "
                        "being deleted early, and settings tuned to the kind of data it "
                        "holds. This particular storage unit was made by the policy at "
                        "the moment the policy was made. Nobody opened a separate "
                        "storage screen to create it. Nobody copied its name or its "
                        "login details into the backup software."
                    ),
                    expert=(
                        "A named, separately accounted space with soft and hard quotas, "
                        "stream limits, retention lock and workload tuning. This one "
                        "was created by the policy at policy creation: no storage "
                        "console opened, no name or credentials copied into the backup "
                        "software."
                    ),
                )
            ),
        ),
        PlatformRegion(
            id="su-open", kind="storageunit", label="Storage unit · DD Boost",
            x=76, y=38, w=20, h=6,
            description=(
                L(
                    standard=(
                        "The same kind of storage unit, created from the "
                        "Infrastructure tab and exposed externally through DD Boost "
                        "instead of being used by an internal policy. A third-party "
                        "backup application writes to it as a target, with no change "
                        "to that application's own software stack. It has the same "
                        "quotas, stream limits and retention lock as its neighbour, "
                        "and it is drawn the same size for that reason."
                    ),
                    novice=(
                        "This is the same kind of named storage space as the one next "
                        "to it, but it was made in a different way and for a different "
                        "user. An administrator created it from the Infrastructure tab "
                        "and opened it to the outside through DD Boost, the storage's "
                        "own protocol for backup software. It is not used by one of the "
                        "product's own policies. Backup software from another company "
                        "writes its backups into it, and that software does not have to "
                        "be changed in any way. This space has the same limits on size, "
                        "the same cap on simultaneous jobs and the same lock against "
                        "early deletion as its neighbour. The map draws the two the "
                        "same size for that reason."
                    ),
                    expert=(
                        "The same kind of storage unit, created from the Infrastructure "
                        "tab and exposed over DD Boost as a target for a third-party "
                        "backup application, whose stack is unchanged. Same quotas, "
                        "stream limits and retention lock as its neighbour, hence the "
                        "same size."
                    ),
                )
            ),
        ),
        PlatformRegion(
            id="dd-boost", kind="boost", label="DD Boost",
            x=54, y=46.5, w=42, h=4,
            description=(
                L(
                    standard=(
                        "Data Domain's client protocol. With DD Boost the backup "
                        "client does part of the deduplication itself and sends only "
                        "the pieces the store does not already hold, which cuts "
                        "network traffic and load on the storage. Dell's own agents "
                        "write through it, and so do the tools of DD Boost ecosystem "
                        "partners; StorageReview and Dell name Commvault, Veeam and "
                        "HYCU. It is the reason the platform is not closed to other "
                        "backup software."
                    ),
                    novice=(
                        "DD Boost is the language that backup software uses to talk to "
                        "Data Domain storage. Its trick is to share the work of "
                        "deduplication, which means storing each distinct piece of data "
                        "only once. The computer being backed up does part of that work "
                        "itself. It sends only the pieces the storage does not already "
                        "hold. That means less traffic on the network and less work for "
                        "the storage. Dell's own backup agents write through DD Boost. "
                        "So does backup software from other companies that have built "
                        "it in, and StorageReview and Dell name Commvault, Veeam and "
                        "HYCU. DD Boost is the reason this product is not closed to "
                        "other companies' backup software."
                    ),
                    expert=(
                        "Data Domain's client protocol: source-side deduplication, "
                        "sending only segments the store lacks, cutting network and "
                        "storage load. Used by Dell's agents and by ecosystem partners "
                        "(Commvault, Veeam, HYCU named). The reason the platform is "
                        "open to other backup software."
                    ),
                )
            ),
        ),
        _asset(
            0, "assets-vm", "Virtual machines",
            "Virtual machines and containers: the bulk of most estates.",
        ),
        _asset(
            1, "assets-db", "Databases",
            "Databases, protected with application-aware agents so a restored "
            "copy is consistent.",
        ),
        _asset(
            2, "assets-nas", "File and NAS",
            "File systems and network-attached storage (NAS) shares.",
        ),
        PlatformRegion(
            id="appliance", kind="platform", label="Appliance and iDRAC",
            x=54, y=53, w=20, h=10,
            description=(
                L(
                    standard=(
                        "The hardware both engines run on. Day-one setup covers host "
                        "networking, time settings and access to iDRAC, the "
                        "baseboard management controller on Dell servers (the "
                        "DellIDRAC twin's subject); a read-only iDRAC account is "
                        "included. StorageReview had its unit usable in under ten "
                        "minutes once the configuration was applied. Dell publishes "
                        "an appliance spec sheet; this twin does not reproduce model "
                        "numbers or capacities from it, and StorageReview notes Dell "
                        "has signalled support for further Data Domain models after "
                        "launch without giving dates."
                    ),
                    novice=(
                        "This is the physical machine that both halves of the product "
                        "run on. Setting it up on the first day means giving it its "
                        "network settings, setting its clock, and arranging access to "
                        "its iDRAC. The iDRAC is a small always-on management computer "
                        "found inside Dell servers, and the DellIDRAC twin is about it. "
                        "A view-only iDRAC account is included. StorageReview had its "
                        "test machine ready to use in under ten minutes once the "
                        "settings had been applied. Dell publishes a specification "
                        "sheet for the appliance, but this twin does not repeat model "
                        "numbers or storage sizes from it. StorageReview also notes "
                        "that Dell has said more Data Domain models will be supported "
                        "after launch, without giving dates."
                    ),
                    expert=(
                        "The appliance under both engines. Day-one: host networking, "
                        "time, iDRAC access, with a read-only iDRAC account included. "
                        "StorageReview: usable in under ten minutes once configured. "
                        "Models and capacities from Dell's spec sheet are not "
                        "reproduced; further Data Domain models signalled without "
                        "dates."
                    ),
                )
            ),
        ),
        PlatformRegion(
            id="third-party", kind="thirdparty", label="Third-party backup tool",
            x=76, y=53, w=20, h=10,
            description=(
                L(
                    standard=(
                        "A backup application from another vendor, already in use "
                        "and staying in use. It keeps its own catalog, schedules and "
                        "console; what it gains is this platform's store as a DD "
                        "Boost target. That is the honest edge of one control plane: "
                        "it covers Dell's orchestration and Dell's storage, and the "
                        "third-party tool's own jobs are still run from that tool. "
                        "The storage those jobs fill, its quotas, its lock and its "
                        "capacity, is managed here."
                    ),
                    novice=(
                        "This is backup software made by another company. The "
                        "organisation already uses it and is going to keep using it. It "
                        "keeps its own list of backups, its own timetables and its own "
                        "control screen. What it gains is the use of this product's "
                        "storage as a place to write its backups, through DD Boost. "
                        "This marks the honest limit of the idea of one control plane. "
                        "The single screen covers Dell's own backup software and Dell's "
                        "storage. The other company's backup jobs are still run from "
                        "that company's software. But the storage those jobs fill up is "
                        "managed here, including its size limits, its lock against "
                        "deletion and how full it is."
                    ),
                    expert=(
                        "Another vendor's backup application, kept in service with its "
                        "own catalog, schedules and console, gaining this store as a DD "
                        "Boost target. The edge of one control plane: its jobs still "
                        "run from that tool; the storage they fill, with its quotas, "
                        "lock and capacity, is managed here."
                    ),
                )
            ),
        ),
    ],
    stats=[
        Stat(label="What it is", value="PowerProtect Data Manager + PowerProtect Data Domain under a single control plane"),
        Stat(label="Launched", value="Dell Technologies World, May 2026"),
        Stat(label="Control plane covers", value="Policies, assets, storage units, job and health views, identity, licensing, updates (StorageReview)"),
        Stat(label="Open storage", value="Storage units exposable through DD Boost; Commvault, Veeam and HYCU named"),
        Stat(label="Workloads", value="VMware, Hyper-V, Nutanix AHV, Kubernetes, Oracle, SQL, Exchange, SAP HANA, file systems, NAS; Storage Direct Protection for PowerStore and PowerMax"),
        Stat(label="Security", value="FIPS 140-2 for cryptographic operations, in-flight encryption, optional at-rest encryption, Common Criteria readiness (StorageReview)"),
        Stat(label="Identity", value="SSO (Okta, Entra ID, PingOne, RSA SecurID), TOTP MFA, RBAC, audit log"),
        Stat(label="Trial licence", value="24 TB for 90 days, included"),
        Stat(label="Dell's claims", value="50% less management overhead (Dell internal analysis, Oct 2025); 75:1 typical data reduction (Dell testing and telemetry, Dec 2025)"),
        Stat(label="Hand-offs in this twin", value="0 here; 6 on separately deployed products (the twin's reading, not Dell's count)"),
    ],
    photo=PLATFORM_ILLO,
    sources=[
        SourceLink(
            label="Dell — PowerProtect One product page (single control plane, open architecture; footnoted claims)",
            url="https://www.dell.com/en-us/shop/cty/sf/powerprotect-one",
        ),
        SourceLink(
            label="StorageReview — Dell PowerProtect One review, May 19, 2026 (hands-on; listed by Dell as a sponsored review)",
            url="https://www.storagereview.com/review/dell-powerprotect-one",
        ),
        SourceLink(
            label="ITPro — 5 top features of Dell PowerProtect One (sponsor content created with Dell; dashboard, anomaly detection, DD Boost partners)",
            url="https://www.itpro.com/security/5-top-features-of-dell-powerprotect-one-the-worlds-most-comprehensive-cyber-resilience-platform",
        ),
        SourceLink(
            label="TechRadar Pro — Five ways Dell PowerProtect One helps simplify cyber resilience (sponsor content created with Dell)",
            url="https://www.techradar.com/pro/five-ways-dell-powerprotect-one-helps-simplify-cyber-resilience",
        ),
        SourceLink(
            label="Tech Edition — Dell updates storage, servers and automation tools for AI data centres (Dell Technologies World 2026 coverage)",
            url="https://www.techedt.com/dell-updates-storage-servers-and-automation-tools-for-ai-data-centres",
        ),
        SourceLink(
            label="iThome — Dell PowerProtect One coverage (Data Manager for management, Data Domain for storage, one control plane)",
            url="https://www.ithome.com.tw/news/175955",
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
POLICY_INTRO_TITLE = L(
    novice="One backup rule, written once, and nobody carrying it between products",
    plain="One policy, one console, no hand-offs",
    standard="One control plane",
    technical="PowerProtect One: a policy's lifecycle with zero console hand-offs",
    expert="controlPlanes = 1, manualHandoffs = 0",
)

POLICY_INTRO = L(
    novice=(
        "Watch one backup rule, called a policy, from the day the equipment "
        "is switched on. Someone sets the system up, lists the servers and "
        "databases to protect, and writes the rule: what to copy, how often, "
        "how long to keep it. From there the platform does the rest. The "
        "counters on the right follow two worlds at once. In the real one "
        "there is a single screen and the hand-off count stays at zero. In "
        "the imaginary one the same job is done with two separate products, "
        "and each time a setting would have to be typed into the second "
        "product the dashed box at the top of the map lights up. The longest "
        "step is the first backup, and one screen does nothing to shorten it."
    ),
    plain=(
        "The trace follows a protection policy, not the data. Setup, "
        "identity, adding assets, writing the policy, the storage unit the "
        "policy creates for itself, the first full backup, a third-party "
        "tool writing to the same storage, the dashboard, a policy edit and "
        "an update. The counters compare this platform with separately "
        "deployed Data Manager and Data Domain: one console against two, and "
        "zero hand-offs against six. The dashed console above the map lights "
        "whenever the two-product version would cross over."
    ),
    standard=(
        "The trace is the life of one protection policy on PowerProtect One. "
        "The appliance is set up, identity is configured once, assets are "
        "added, and a policy is written; creating it provisions its storage "
        "unit, the first full backup runs, a third-party tool is given a DD "
        "Boost storage unit on the same store, and the policy is later "
        "watched, edited and carried through an update. Every step holds two "
        "sets of counters: this platform's (controlPlanes, which exists to "
        "be 1, and manualHandoffs, which exists to be 0) and a "
        "counterfactual for separately deployed Data Manager and Data "
        "Domain, which crosses a seam between consoles six times by this "
        "twin's reading. The dashed second console lights on exactly those "
        "steps. The first full backup is the longest stage in both worlds."
    ),
    technical=(
        "Steps 0-2: day one and identity. 3-5: inventory, policy, and the "
        "storage unit the policy provisions (the signature step). 6: first "
        "full, max dwell. 7: a DD Boost storage unit for a third-party "
        "application; the scheduler stays dark. 8-10: dashboard and anomaly "
        "flag, policy revision 2, one-click update. cfHandoffs is computed "
        "from the served seam list; manualHandoffs is constrained to 0."
    ),
    expert=(
        "Policy lifecycle on one control plane vs PPDM + DD deployed apart: "
        "1 console / 0 hand-offs vs 2 / 6 (twin's count)."
    ),
)
