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
        ),
        PlatformRegion(
            id="control-plane", kind="control", label="PowerProtect One control plane",
            x=4, y=11, w=92, h=7,
            description=(
                "The one console and the interface behind it. A control "
                "plane is the part of a system that decides and configures, "
                "as opposed to the part that moves data. StorageReview "
                "describes this one as a single control plane for policies, "
                "assets and operational workflows, with a tree of systems on "
                "the left and tabs for protection and infrastructure. It is "
                "the only shape on the map that spans both engines. Every "
                "step of the trace after power-on passes through it, and "
                "none passes through anything else. That cuts both ways: it "
                "is also the one thing an attacker would most like to hold, "
                "which is why identity sits directly beneath it."
            ),
        ),
        PlatformRegion(
            id="access", kind="access", label="Identity and roles",
            x=4, y=20, w=26, h=6,
            description=(
                "Who may sign in and what they may do, set once for both "
                "halves. StorageReview lists single sign-on through Okta, "
                "Microsoft Entra ID, PingOne and RSA SecurID; multi-factor "
                "authentication (MFA) with time-based one-time codes from "
                "the usual authenticator apps; role-based access control "
                "(RBAC, permissions attached to roles and not to people); "
                "and audit logging. With two products the same directory, "
                "roles and second factor were configured twice, and an "
                "account removed from one could survive on the other."
            ),
        ),
        PlatformRegion(
            id="dashboard", kind="insight", label="Dashboard and anomaly detection",
            x=37, y=20, w=26, h=6,
            description=(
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
        ),
        PlatformRegion(
            id="updater", kind="lifecycle", label="Licence and updates",
            x=70, y=20, w=26, h=6,
            description=(
                "Licensing and software updates for the whole platform. The "
                "appliance arrives with a temporary licence (24 TB for 90 "
                "days, per StorageReview); a permanent one is applied online "
                "or offline, and capacity expands to the licensed amount in "
                "one click. Updates are checked online or uploaded by hand "
                "and applied in one click. With two products there were two "
                "upgrade packages, and a compatibility matrix to read before "
                "applying either."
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
        ),
        PlatformRegion(
            id="scheduler", kind="orchestration", label="Scheduler and jobs",
            x=33, y=30, w=13, h=14,
            description=(
                "Turns policies into jobs and runs them in their windows. "
                "Progress shows in the job view. This is the engine a "
                "third-party backup tool does not use: when Veeam, Commvault "
                "or HYCU writes to a storage unit here, its own scheduler "
                "runs the job, and this one stays dark for that write."
            ),
        ),
        PlatformRegion(
            id="protection-store", kind="storage", label="Protection storage (Data Domain)",
            x=54, y=30, w=28, h=6.5,
            description=(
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
        ),
        PlatformRegion(
            id="retention-lock", kind="lock", label="Retention lock",
            x=84, y=30, w=12, h=6.5,
            description=(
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
        ),
        PlatformRegion(
            id="su-policy", kind="storageunit", label="Storage unit · policy",
            x=54, y=38, w=20, h=6,
            description=(
                "A storage unit is a named, separately accountable space on "
                "the store, with soft and hard quotas, stream limits (how "
                "many jobs may write at once), retention lock and workload-"
                "specific tuning. This one was created by the policy when "
                "the policy was created. Nobody opened a storage console to "
                "make it, and nobody copied its name or credentials into "
                "the backup software."
            ),
        ),
        PlatformRegion(
            id="su-open", kind="storageunit", label="Storage unit · DD Boost",
            x=76, y=38, w=20, h=6,
            description=(
                "The same kind of storage unit, created from the "
                "Infrastructure tab and exposed externally through DD Boost "
                "instead of being used by an internal policy. A third-party "
                "backup application writes to it as a target, with no change "
                "to that application's own software stack. It has the same "
                "quotas, stream limits and retention lock as its neighbour, "
                "and it is drawn the same size for that reason."
            ),
        ),
        PlatformRegion(
            id="dd-boost", kind="boost", label="DD Boost",
            x=54, y=46.5, w=42, h=4,
            description=(
                "Data Domain's client protocol. With DD Boost the backup "
                "client does part of the deduplication itself and sends only "
                "the pieces the store does not already hold, which cuts "
                "network traffic and load on the storage. Dell's own agents "
                "write through it, and so do the tools of DD Boost ecosystem "
                "partners; StorageReview and Dell name Commvault, Veeam and "
                "HYCU. It is the reason the platform is not closed to other "
                "backup software."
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
        ),
        PlatformRegion(
            id="third-party", kind="thirdparty", label="Third-party backup tool",
            x=76, y=53, w=20, h=10,
            description=(
                "A backup application from another vendor, already in use "
                "and staying in use. It keeps its own catalog, schedules and "
                "console; what it gains is this platform's store as a DD "
                "Boost target. That is the honest edge of one control plane: "
                "it covers Dell's orchestration and Dell's storage, and the "
                "third-party tool's own jobs are still run from that tool. "
                "The storage those jobs fill, its quotas, its lock and its "
                "capacity, is managed here."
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
