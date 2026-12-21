"""Pure policy-lifecycle engine for PowerProtect One.

``simulate()`` returns the deterministic trace of one protection policy on
one control plane: the appliance set up, identity configured, assets added,
the policy written, its storage unit provisioned, the first full backup, a
third-party tool given a DD Boost target, and the policy then watched,
changed and carried through an update. Same purity rule as every other twin
in this repo: no FastAPI, no IO, no timers — the frontend owns the playback
clock, and each ``PolicyState`` is plain data.

The one idea is a count, so the count is computed, not typed in:

* ``SEAMS`` lists the places where a separately deployed PowerProtect Data
  Manager and PowerProtect Data Domain meet: a value set in one console that
  has to be entered, matched or repeated in the other. Each seam names the
  phase at which the two-product deployment crosses it.
* ``cf_handoffs_at(phase)`` counts the seams crossed by that phase. That is
  the counterfactual counter on every step.
* The platform's own ``manual_handoffs`` is 0 on every step, and the model
  refuses any other value. ``control_planes`` is 0 while the appliance is
  dark and 1 from then on.

The seam list is this twin's reading of how the two products are administered
when deployed apart, taken from their public administration model (Data
Manager registers a Data Domain as protection storage with credentials;
DD Boost users and storage units for other backup tools are made on the
Data Domain; retention-lock mode is a storage setting and the retention
period a policy setting; each product has its own dashboard, users and
upgrade package). It is not a count Dell has published. Dell's own figure for
the benefit, 50% less management overhead, is an internal analysis and is
labelled as such wherever the copy mentions it.

Asset counts and timings are illustrative.
"""

from __future__ import annotations

from .leveling import L
from .models import PolicyState, Seam

# --- the constants -----------------------------------------------------------

PHASES = (
    "racked", "setup", "identity", "assets", "policy", "provision",
    "protect", "open", "watch", "change", "update", "steady",
)

#: Illustrative estate: 180 virtual machines, 40 databases, 20 NAS shares.
ASSETS = 240

CONTROL = "control-plane"
GHOST = "second-console"
ORCHESTRATION = ["asset-inventory", "policy-engine", "scheduler"]
ASSET_REGIONS = ["assets-vm", "assets-db", "assets-nas"]
STORE = ["protection-store", "retention-lock"]

#: Where two separately deployed products meet. Ordered by phase.
SEAMS: tuple[Seam, ...] = (
    Seam(
        id="identity-twice",
        phase="identity",
        regions=("access", "protection-store"),
        title="Identity configured twice",
        separately=(
            "Directory, roles and second factor are set up in Data Manager "
            "and again on the Data Domain. An account removed from one can "
            "survive on the other."
        ),
        here="Single sign-on, MFA and roles are set once, for both halves.",
    ),
    Seam(
        id="register-storage",
        phase="provision",
        regions=("policy-engine", "su-policy"),
        title="Storage registered with credentials",
        separately=(
            "A DD Boost user is created on the Data Domain and its address "
            "and credentials are entered into Data Manager, which can then "
            "use it as protection storage."
        ),
        here="Creating the policy creates its storage unit. There is nothing to register.",
    ),
    Seam(
        id="third-party-target",
        phase="open",
        regions=("third-party", "su-open"),
        title="A target for another backup tool",
        separately=(
            "The storage unit and DD Boost user for a third-party tool are "
            "made in the Data Domain's own console, out of sight of Data "
            "Manager's."
        ),
        here=(
            "The storage unit is created from the Infrastructure tab of the "
            "same console and exposed through DD Boost."
        ),
    ),
    Seam(
        id="two-dashboards",
        phase="watch",
        regions=("dashboard", "protection-store"),
        title="Jobs in one place, capacity in another",
        separately=(
            "Job results are in Data Manager; capacity, storage health and "
            "storage alerts are in the Data Domain's console. Tying a failed "
            "job to a full storage unit means opening both."
        ),
        here="One dashboard shows jobs, health, capacity and anomalies together.",
    ),
    Seam(
        id="lock-and-retention",
        phase="change",
        regions=("policy-engine", "retention-lock"),
        title="Lock mode and retention period must agree",
        separately=(
            "Retention-lock mode is enabled on the Data Domain; the "
            "retention period is set in the Data Manager policy. Changing "
            "one means checking the other."
        ),
        here="The policy holds both, and the store enforces what the policy says.",
    ),
    Seam(
        id="two-updates",
        phase="update",
        regions=("updater", "appliance"),
        title="Two upgrade packages and a compatibility matrix",
        separately=(
            "Each product is upgraded on its own, in an order and at "
            "versions the compatibility matrix allows."
        ),
        here="One update, checked online or uploaded, applied in one click.",
    ),
)


# --- the arithmetic ----------------------------------------------------------


def phase_index(phase: str) -> int:
    return PHASES.index(phase)


def cf_handoffs_at(phase: str) -> int:
    """Seams a separately deployed pair has crossed by ``phase``."""
    i = phase_index(phase)
    return sum(1 for seam in SEAMS if phase_index(seam.phase) <= i)


def cf_crosses(phase: str) -> bool:
    """Whether the two-product deployment crosses a seam in this phase."""
    return any(seam.phase == phase for seam in SEAMS)


def consoles_for(phase: str) -> tuple[int, int]:
    """(consoles here, consoles for separate products) once anything is up."""
    return (0, 0) if phase == "racked" else (1, 2)


def _lit(phase: str, *regions: str) -> list[str]:
    """The step's regions: the control plane first on every powered step, and
    the ghost console whenever the counterfactual crosses a seam here."""
    if phase == "racked":
        return []
    head = [GHOST, CONTROL] if cf_crosses(phase) else [CONTROL]
    return [*head, *regions]


def _counters(phase: str) -> dict[str, int]:
    ours, theirs = consoles_for(phase)
    return dict(
        control_planes=ours,
        consoles_touched=ours,
        manual_handoffs=0,
        cf_consoles=theirs,
        cf_handoffs=cf_handoffs_at(phase),
    )


def simulate() -> list[PolicyState]:
    """One protection policy, from a dark appliance to steady nightly jobs."""
    return [
        PolicyState(
            step=0,
            phase="racked",
            label="Racked and cabled, dark",
            description=L(
                novice=(
                    "A new backup system sits in a rack, switched off. Its "
                    "job will be to keep copies of a company's data so that "
                    "data can be brought back after a mistake, a failure or "
                    "an attack. Doing that has usually meant buying two "
                    "products: software that decides what to copy and when, "
                    "and storage that keeps the copies. Each came with its "
                    "own screen to manage it. This machine, Dell's "
                    "PowerProtect One, holds both and manages them from a "
                    "single place. Nothing is running yet, so every counter "
                    "reads zero."
                ),
                plain=(
                    "A PowerProtect One appliance is racked and cabled, not "
                    "yet powered. It holds two things that used to be bought "
                    "and managed apart: backup software (PowerProtect Data "
                    "Manager) and backup storage (PowerProtect Data Domain). "
                    "The trace that follows is not about the data. It follows "
                    "one backup policy and counts how often anyone has to "
                    "leave one console for another. All counters are zero."
                ),
                standard=(
                    "A PowerProtect One appliance sits racked and cabled, "
                    "dark. Inside are the two halves of Dell's data "
                    "protection line, PowerProtect Data Manager (inventory, "
                    "policies, job scheduling) and PowerProtect Data Domain "
                    "(deduplicating protection storage), which until May 2026 "
                    "were deployed and administered as separate products. "
                    "This trace follows a protection policy through its life "
                    "and keeps two sets of counters: this platform's, and a "
                    "counterfactual's for the same job on separate products. "
                    "Nothing exists yet, so both read zero."
                ),
                technical=(
                    "Appliance dark. PPDM and DD engines present, no control "
                    "plane up. controlPlanes = 0, cfConsoles = 0, no seams "
                    "crossed. The trace is the policy lifecycle, with a "
                    "PPDM + DD counterfactual per step."
                ),
                expert="Dark. controlPlanes 0; cf 0 / 0.",
            ),
            active_regions=_lit("racked"),
            assets_discovered=0,
            assets_protected=0,
            policies_defined=0,
            policy_revision=0,
            storage_units=0,
            third_party_writers=0,
            anomalies_flagged=0,
            elapsed_minutes=0,
            cycle_cost=1,
            **_counters("racked"),
        ),
        PolicyState(
            step=1,
            phase="setup",
            label="Day one: one system, one console",
            description=L(
                novice=(
                    "The machine is switched on and set up. An administrator "
                    "gives it a network address and the correct time, and "
                    "connects to its built-in management chip, which Dell "
                    "calls iDRAC. A short checklist follows: where to send "
                    "alert emails, security settings, and the licence. A "
                    "trial licence for 24 terabytes comes with it. A "
                    "reviewer at StorageReview had the system usable in "
                    "under ten minutes at this point. What matters for this "
                    "story is the count: there is now one place to manage "
                    "everything. With two separate products there would "
                    "already be two, each set up on its own."
                ),
                plain=(
                    "Power on and first-time setup: host networking, time, "
                    "iDRAC access, then a Get Started workflow for email "
                    "notifications, AutoSupport, security settings and "
                    "licensing. A 24 TB, 90-day temporary licence is "
                    "included. StorageReview had its unit usable in under "
                    "ten minutes once the configuration was applied. One "
                    "console now exists. Two separate products would mean "
                    "two installs and two consoles."
                ),
                standard=(
                    "Day one. Setup covers host networking, time settings "
                    "and iDRAC access (iDRAC is the management controller on "
                    "the appliance's server hardware), then a Get Started "
                    "workflow for email notifications, AutoSupport, security "
                    "settings and licensing; the appliance ships with a "
                    "temporary licence for 24 TB over 90 days. StorageReview "
                    "reports its unit up and usable in under ten minutes "
                    "once the configuration was applied, and Dell claims a "
                    "75% reduction in deployment time from its own analysis. "
                    "controlPlanes becomes 1 and stays there. The "
                    "counterfactual already shows 2 consoles: Data Manager's "
                    "and the Data Domain's, each deployed on its own."
                ),
                technical=(
                    "Day-1: host network, NTP, iDRAC (read-only account "
                    "included); Get Started: notifications, AutoSupport, "
                    "security, licence (temp 24 TB / 90 d). controlPlanes "
                    "0 -> 1, consolesTouched 1; cfConsoles 2 (PPDM UI + DD "
                    "System Manager). Under 10 min in StorageReview's run."
                ),
                expert="Day-1 done. controlPlanes 1; cf consoles 2.",
            ),
            active_regions=_lit("setup", "appliance", "updater"),
            assets_discovered=0,
            assets_protected=0,
            policies_defined=0,
            policy_revision=0,
            storage_units=0,
            third_party_writers=0,
            anomalies_flagged=0,
            elapsed_minutes=10,
            cycle_cost=2,
            **_counters("setup"),
        ),
        PolicyState(
            step=2,
            phase="identity",
            label="Identity set once: sign-on, second factor and roles",
            description=L(
                novice=(
                    "Before anything is protected, the administrator decides "
                    "who may sign in and what each person may do. The system "
                    "is connected to the company's existing login service, "
                    "so staff use their normal accounts. A second proof of "
                    "identity is switched on, the six-digit code from a "
                    "phone app. Roles are handed out so that, say, an "
                    "operator can run backups but cannot delete them. This "
                    "is done once and covers the whole machine. With two "
                    "products it is done twice, and that is the first time "
                    "the dashed box at the top lights up: the first setting "
                    "that would have to be repeated on a second screen."
                ),
                plain=(
                    "Identity is configured once: single sign-on to the "
                    "company's identity provider, multi-factor authentication "
                    "with one-time codes, roles, and audit logging. It "
                    "applies to both the policy side and the storage side. "
                    "On separate products the same work is done in each, "
                    "which is the first hand-off the counterfactual counts. "
                    "The dashed second console lights."
                ),
                standard=(
                    "Identity, set once for both halves: single sign-on "
                    "(StorageReview lists Okta, Microsoft Entra ID, PingOne "
                    "and RSA SecurID), multi-factor authentication with "
                    "time-based one-time codes, role-based access control "
                    "and audit logging. This is where one control plane "
                    "earns something concrete and also where it concentrates "
                    "risk: one sign-in now reaches policies and storage, so "
                    "the second factor is not optional in practice. The "
                    "counterfactual crosses its first seam here, identity "
                    "configured twice, and the ghost console lights."
                ),
                technical=(
                    "SSO (Okta / Entra ID / PingOne / RSA SecurID), TOTP "
                    "MFA, RBAC, audit log: one configuration for both "
                    "engines. Seam 1 (identity-twice): cfHandoffs 0 -> 1. "
                    "manualHandoffs 0."
                ),
                expert="SSO/MFA/RBAC once. cf seam 1: identity twice.",
            ),
            active_regions=_lit("identity", "access"),
            assets_discovered=0,
            assets_protected=0,
            policies_defined=0,
            policy_revision=0,
            storage_units=0,
            third_party_writers=0,
            anomalies_flagged=0,
            elapsed_minutes=25,
            cycle_cost=1,
            **_counters("identity"),
        ),
        PolicyState(
            step=3,
            phase="assets",
            label="Assets added: 240 found, none protected",
            description=L(
                novice=(
                    "Now the system has to learn what there is to protect. "
                    "The administrator points it at the places the company's "
                    "computing lives, and it comes back with a list: virtual "
                    "machines (computers that exist as software), databases, "
                    "and shared file storage. In this example it finds 240 "
                    "items, a number made up for illustration. Each one is "
                    "called an asset. Finding an asset is not the same as "
                    "protecting it. Nothing has been copied yet, and the "
                    "list says so plainly: 240 found, 0 protected. That gap "
                    "is exactly what the next step closes."
                ),
                plain=(
                    "Assets are added to the inventory: virtual machines, "
                    "databases and NAS shares, 240 in this illustrative "
                    "estate. They are visible but unprotected, because no "
                    "policy covers them yet. The inventory showing an asset "
                    "as unprotected is useful in itself: it is the list of "
                    "what would be lost today."
                ),
                standard=(
                    "Assets are added to the inventory: 240 of them in this "
                    "illustrative estate, across virtual machines, databases "
                    "and NAS. In Data Manager an asset source such as a "
                    "vCenter is registered and its assets are discovered "
                    "from it; StorageReview's review of PowerProtect One "
                    "says only that assets are added before a policy is "
                    "assigned, so the mechanics here are Data Manager's. "
                    "assetsDiscovered is 240 and assetsProtected is 0. No "
                    "storage has been touched and none exists for these "
                    "assets yet. No seam is crossed: with separate products "
                    "this step also happens in one console."
                ),
                technical=(
                    "Inventory populated: 240 assets (VM / DB / NAS, "
                    "illustrative). Discovery mechanics per PPDM asset "
                    "sources; not described in the PowerProtect One review. "
                    "assetsProtected 0, storageUnits 0, no seam."
                ),
                expert="240 assets in inventory, 0 protected. No seam.",
            ),
            active_regions=_lit("assets", "asset-inventory", *ASSET_REGIONS),
            assets_discovered=ASSETS,
            assets_protected=0,
            policies_defined=0,
            policy_revision=0,
            storage_units=0,
            third_party_writers=0,
            anomalies_flagged=0,
            elapsed_minutes=40,
            cycle_cost=1,
            **_counters("assets"),
        ),
        PolicyState(
            step=4,
            phase="policy",
            label="One policy: what, how often, how long",
            description=L(
                novice=(
                    "The administrator writes the rule, which backup people "
                    "call a policy. It says which assets it covers, how "
                    "often to copy them, at what hours the copying may run, "
                    "and how long each copy is kept. It can also say the "
                    "copies must be locked, meaning nobody, not even an "
                    "administrator, can delete them before their time is up. "
                    "That lock is what protects backups from an attacker "
                    "who has stolen a password. Everything about the rule is "
                    "written in one form, on one screen. At this moment the "
                    "rule exists but has not been acted on."
                ),
                plain=(
                    "A protection policy is created under the Protection "
                    "tab: the assets it covers, a backup objective, "
                    "frequency and type, the window jobs may run in, the "
                    "retention period, and retention lock. Replication, "
                    "vaulting, cloud tiering and archiving are options on "
                    "the same policy. The policy is written once, in one "
                    "place. It has not run yet."
                ),
                standard=(
                    "The policy. Under the Protection tab the 240 assets "
                    "are assigned to one policy with a backup objective: "
                    "frequency and type, synthetic-full schedule, execution "
                    "window, retention period and retention lock (governance "
                    "or compliance mode). Replication, vaulting, cloud "
                    "tiering and archiving are options on the same policy; "
                    "what happens to a vaulted copy is the DellPowerProtect "
                    "twin's story and is left there. policiesDefined is 1 "
                    "at revision 1. This is the only place in the whole "
                    "trace where the protection intent is written down, and "
                    "everything after it is the platform acting on that one "
                    "record."
                ),
                technical=(
                    "Policy created: asset set, schedule, synthetic fulls, "
                    "window, retention, Retention Lock mode; replication / "
                    "vault / cloud tier / archive as policy options. "
                    "policiesDefined 1, policyRevision 1. No storage object "
                    "exists yet; no seam."
                ),
                expert="Policy r1 defined: 240 assets, schedule, retention, lock.",
            ),
            active_regions=_lit("policy", "asset-inventory", "policy-engine"),
            assets_discovered=ASSETS,
            assets_protected=0,
            policies_defined=1,
            policy_revision=1,
            storage_units=0,
            third_party_writers=0,
            anomalies_flagged=0,
            elapsed_minutes=55,
            cycle_cost=1,
            **_counters("policy"),
        ),
        PolicyState(
            step=5,
            phase="provision",
            label="The policy makes its own storage unit: no hand-off",
            description=L(
                novice=(
                    "This is the idea the product is built around. The "
                    "moment the rule is saved, the storage half of the "
                    "machine sets aside a space for its copies. That space "
                    "is called a storage unit. It gets a size limit, a limit "
                    "on how many jobs may write to it at once, and the lock "
                    "the rule asked for. Nobody opened a second screen to "
                    "make it. Nobody copied an address, a user name or a "
                    "password from one product into the other. With two "
                    "separate products, that copying is a real step: an "
                    "account is created on the storage and its details are "
                    "typed into the backup software. The dashed box lights "
                    "to mark it. Here the counter for hand-offs stays at "
                    "zero."
                ),
                plain=(
                    "Creating the policy creates a storage unit for it by "
                    "default: a named space on the Data Domain side with "
                    "quotas, stream limits and retention lock. The policy "
                    "side told the storage side directly. On separate "
                    "products the storage has to be registered first: a DD "
                    "Boost user is made on the Data Domain and its address "
                    "and credentials are entered in Data Manager. That is "
                    "the second hand-off the counterfactual counts. Here "
                    "manualHandoffs is still 0."
                ),
                standard=(
                    "The one idea, in one step. Saving the policy creates "
                    "its storage unit by default (an existing unit can be "
                    "chosen): a space on the protection store with soft and "
                    "hard quotas, stream limits, workload tuning, and the "
                    "retention lock the policy asked for. Both engines are "
                    "lit, and the only thing between them is the control "
                    "plane. In the two-product deployment this is the seam "
                    "everyone meets first: a DD Boost user is created on the "
                    "Data Domain and its address and credentials are entered "
                    "into Data Manager so it can be used as protection "
                    "storage. The ghost console lights and cfHandoffs "
                    "reaches 2. storageUnits is 1 and manualHandoffs is 0, "
                    "which is the whole claim."
                ),
                technical=(
                    "Policy save provisions an SU (quotas, stream limits, "
                    "workload tuning, Retention Lock per policy). "
                    "Orchestration and storage engines both active under "
                    "the control plane. Seam 2 (register-storage): Boost "
                    "user on DD + credentials into PPDM. cfHandoffs 2, "
                    "manualHandoffs 0, storageUnits 1."
                ),
                expert="Policy save -> SU. cf seam 2: register DD in PPDM. Ours 0.",
            ),
            active_regions=_lit("provision", "policy-engine", "su-policy", *STORE),
            assets_discovered=ASSETS,
            assets_protected=0,
            policies_defined=1,
            policy_revision=1,
            storage_units=1,
            third_party_writers=0,
            anomalies_flagged=0,
            elapsed_minutes=56,
            cycle_cost=2,
            **_counters("provision"),
        ),
        PolicyState(
            step=6,
            phase="protect",
            label="First full backup: the data still has to move",
            description=L(
                novice=(
                    "Now the rule runs for the first time, and this is the "
                    "slow part. Every one of the 240 assets has to be read "
                    "from start to finish and sent to the storage, because "
                    "the storage has never seen any of it before. In this "
                    "example that takes about nine hours, an invented but "
                    "realistic figure. Later backups are far quicker, since "
                    "only what changed needs sending. It is worth being "
                    "plain about what a single screen did and did not buy. "
                    "It saved the setting-up and the retyping. It did not "
                    "make this first copy any faster, and nothing about one "
                    "control plane could. When it finishes, all 240 assets "
                    "are protected for the first time."
                ),
                plain=(
                    "The scheduler runs the policy's first job: a full "
                    "backup of all 240 assets, written through DD Boost into "
                    "the policy's storage unit and locked. It is the longest "
                    "stage in the trace, about nine hours here "
                    "(illustrative), because every byte is new to the "
                    "store. Unifying the consoles shortened configuration, "
                    "not this. assetsProtected goes from 0 to 240."
                ),
                standard=(
                    "The first full backup, and the longest stage in the "
                    "trace. The scheduler starts the policy's job in its "
                    "window; agents read all 240 assets and write through "
                    "DD Boost into the policy's storage unit, where the "
                    "copies are retention-locked. Roughly nine hours here, "
                    "illustrative. The first full is slow because nothing "
                    "has been stored before and so little can be "
                    "deduplicated against (the PhysicsDataDomain app shows "
                    "why later backups shrink). The honest accounting: one "
                    "control plane removed the hand-offs before this step "
                    "and removes nothing from it. The same nine hours are "
                    "spent on separate products. assetsProtected reaches "
                    "240; no seam is crossed."
                ),
                technical=(
                    "First full: scheduler -> agents -> DD Boost -> policy "
                    "SU, Retention Lock applied. Unique max cycleCost; "
                    "~9 h illustrative, identical in the counterfactual. "
                    "assetsProtected 0 -> 240. No seam."
                ),
                expert="First full, 240 assets, ~9 h. Max dwell. Same either way.",
            ),
            active_regions=_lit(
                "protect", "scheduler", *ASSET_REGIONS, "dd-boost", "su-policy", *STORE,
            ),
            assets_discovered=ASSETS,
            assets_protected=ASSETS,
            policies_defined=1,
            policy_revision=1,
            storage_units=1,
            third_party_writers=0,
            anomalies_flagged=0,
            elapsed_minutes=596,
            cycle_cost=8,
            **_counters("protect"),
        ),
        PolicyState(
            step=7,
            phase="open",
            label="A third-party backup tool writes to the same storage",
            description=L(
                novice=(
                    "Many companies already use backup software from "
                    "another maker for part of what they run, and do not "
                    "want to replace it. PowerProtect One lets that software "
                    "keep working and simply gives it somewhere to put its "
                    "copies. The administrator makes a second storage unit "
                    "and opens it through DD Boost, the way backup programs "
                    "talk to this kind of storage. The other program, for "
                    "example Veeam, Commvault or HYCU, starts writing to it. "
                    "Notice what stays dark on the map: Dell's own "
                    "job-running part is not involved. And notice the limit: "
                    "that other program still has its own screen for its "
                    "own jobs. One control plane covers Dell's two halves, "
                    "not every product in the building."
                ),
                plain=(
                    "A second storage unit is created from the "
                    "Infrastructure tab and exposed through DD Boost. A "
                    "third-party backup application (Commvault, Veeam and "
                    "HYCU are named) writes to it as a target, with no "
                    "change to its own software. Dell's scheduler is not "
                    "involved. The third-party tool keeps its own console "
                    "for its jobs; the storage it fills is managed here. On "
                    "separate products this unit and its Boost user are made "
                    "in the Data Domain's console: hand-off three."
                ),
                standard=(
                    "The platform is open on its storage side. A second "
                    "storage unit is created from the Infrastructure tab and, "
                    "instead of serving an internal policy, is exposed "
                    "externally through DD Boost; a third-party backup "
                    "application writes to it directly, with no change to "
                    "its own stack. StorageReview and Dell name Commvault, "
                    "Veeam and HYCU among DD Boost ecosystem partners. No "
                    "orchestration region is lit: the other tool brings its "
                    "own scheduler and catalog, and keeps its own console "
                    "for them, which is the honest edge of the claim. What "
                    "the control plane covers is the storage those jobs "
                    "fill. The counterfactual makes this unit in the Data "
                    "Domain's console, out of Data Manager's sight: seam 3."
                ),
                technical=(
                    "Infrastructure tab: new SU exported over DD Boost to a "
                    "third-party application (Commvault / Veeam / HYCU "
                    "named). Orchestration engine dark; store, lock, Boost "
                    "active. storageUnits 2, thirdPartyWriters 1. Seam 3 "
                    "(third-party-target): cfHandoffs 3."
                ),
                expert="2nd SU over DD Boost to a 3rd-party tool. PPDM engine dark. cf 3.",
            ),
            active_regions=_lit(
                "open", "third-party", "dd-boost", "su-open", *STORE,
            ),
            assets_discovered=ASSETS,
            assets_protected=ASSETS,
            policies_defined=1,
            policy_revision=1,
            storage_units=2,
            third_party_writers=1,
            anomalies_flagged=0,
            elapsed_minutes=626,
            cycle_cost=1,
            **_counters("open"),
        ),
        PolicyState(
            step=8,
            phase="watch",
            label="One dashboard: jobs, capacity, health and an anomaly",
            description=L(
                novice=(
                    "A day later the administrator opens the dashboard. On "
                    "one page it shows which backup jobs ran, which failed, "
                    "how full the storage is, and whether the machine is "
                    "healthy. It also shows a warning. The system has "
                    "noticed that last night's copy of one asset looks "
                    "unusual, in a way that can mean a fault, a wrong "
                    "setting or an attack. The administrator can mark it "
                    "safe or set it aside as suspect. With two products, the "
                    "job results are on one screen and the storage figures "
                    "on another, and working out whether a failed job and a "
                    "full disk are the same problem means opening both. "
                    "That is the fourth hand-off."
                ),
                plain=(
                    "The unified dashboard shows job activity, health "
                    "(services, protection, storage, security), active-tier "
                    "usage, protected assets and recent anomalies together. "
                    "Anomaly detection has flagged one event from last "
                    "night's backup; it can be marked safe or isolated. On "
                    "separate products jobs are in one console and capacity "
                    "and storage alerts in the other: hand-off four. "
                    "Deciding which copy is actually clean is a different "
                    "problem, covered by the DellCyberDetect twin."
                ),
                standard=(
                    "The day after. The unified dashboard puts job activity "
                    "(running, completed, failed), health split into "
                    "services, protection, storage and security, active-tier "
                    "usage, protected-asset totals, data reduction and "
                    "recent anomalies in one view. Built-in anomaly "
                    "detection has flagged one event in last night's backup; "
                    "the administrator can generate a report, mark it safe "
                    "or isolate the suspect data, and add a custom rule if "
                    "it was a false positive. Which copy is clean is the "
                    "DellCyberDetect twin's question, not this one's. The "
                    "counterfactual crosses seam 4: job results live in Data "
                    "Manager, capacity and storage health in the Data "
                    "Domain's console, and correlating them means both."
                ),
                technical=(
                    "Unified dashboard: jobs, health (services / protection "
                    "/ storage / security), active-tier usage, reduction, "
                    "anomalies. anomaliesFlagged 1 (mark safe / isolate / "
                    "custom rule). Seam 4 (two-dashboards): cfHandoffs 4."
                ),
                expert="Dashboard: jobs + capacity + 1 anomaly in one view. cf 4.",
            ),
            active_regions=_lit("watch", "dashboard", "scheduler", "protection-store"),
            assets_discovered=ASSETS,
            assets_protected=ASSETS,
            policies_defined=1,
            policy_revision=1,
            storage_units=2,
            third_party_writers=1,
            anomalies_flagged=1,
            elapsed_minutes=2_066,
            cycle_cost=1,
            **_counters("watch"),
        ),
        PolicyState(
            step=9,
            phase="change",
            label="The policy changes once; storage follows",
            description=L(
                novice=(
                    "Requirements change. An auditor asks for copies to be "
                    "kept 60 days instead of 30, and locked for the whole "
                    "of that time. The administrator opens the rule and "
                    "edits it. That is all. The storage half now holds new "
                    "copies for 60 days and refuses to delete them early, "
                    "because the rule says so. No new storage space is "
                    "made, and no asset loses its protection while the "
                    "change takes effect. With two products the length of "
                    "time lives in the backup software and the lock is "
                    "switched on in the storage, so a change to one means "
                    "checking the other still agrees. That check is the "
                    "fifth hand-off."
                ),
                plain=(
                    "The policy is edited: retention goes from 30 to 60 "
                    "days (illustrative) with the lock extended to match. "
                    "The storage unit applies it to new copies; nothing is "
                    "reprovisioned and no asset becomes unprotected. On "
                    "separate products the retention period is a Data "
                    "Manager setting and the lock mode a Data Domain "
                    "setting, and they have to be kept in agreement: "
                    "hand-off five. policyRevision becomes 2."
                ),
                standard=(
                    "A policy lives longer than its first draft. Retention "
                    "is extended from 30 to 60 days (illustrative) and the "
                    "retention lock with it. The edit is made once, in the "
                    "policy, and the storage unit enforces it on new copies: "
                    "policyRevision goes to 2 while storageUnits, "
                    "assetsProtected and manualHandoffs do not move. A lock "
                    "can be lengthened this way; copies already locked keep "
                    "at least the period they were written with, since "
                    "shortening a lock is what the lock exists to prevent. "
                    "In the two-product deployment the retention period is "
                    "set in the Data Manager policy and the lock mode is "
                    "enabled on the Data Domain, so the change is made in "
                    "one and verified in the other: seam 5."
                ),
                technical=(
                    "Policy r2: retention 30 -> 60 d, lock extended. "
                    "Enforced on the existing SU for new copies; no "
                    "reprovision; existing locks never shorten. Seam 5 "
                    "(lock-and-retention): PPDM policy period vs DD lock "
                    "mode. cfHandoffs 5."
                ),
                expert="Policy r2, retention 60 d. Same SU. cf 5.",
            ),
            active_regions=_lit("change", "policy-engine", "su-policy", "retention-lock"),
            assets_discovered=ASSETS,
            assets_protected=ASSETS,
            policies_defined=1,
            policy_revision=2,
            storage_units=2,
            third_party_writers=1,
            anomalies_flagged=1,
            elapsed_minutes=2_080,
            cycle_cost=1,
            **_counters("change"),
        ),
        PolicyState(
            step=10,
            phase="update",
            label="One update for both halves",
            description=L(
                novice=(
                    "Software needs updating, and backup systems more than "
                    "most, since they hold a copy of everything. Here the "
                    "system checks with Dell for a new version, or the "
                    "administrator uploads one, and a single click applies "
                    "it to the whole machine: the part that holds the rules "
                    "and the part that holds the copies. With two products "
                    "there are two updates. They have to be applied in the "
                    "right order, at versions that are known to work "
                    "together, which means reading a compatibility table "
                    "first. That is the sixth and last hand-off this story "
                    "counts. The rule, its storage unit and its 240 "
                    "protected assets all come through the update unchanged."
                ),
                plain=(
                    "A software update is checked for online, or uploaded "
                    "manually, and applied in one click. It covers both the "
                    "orchestration and the storage side. Separate products "
                    "have separate upgrade packages and a compatibility "
                    "matrix governing which versions may be paired: "
                    "hand-off six. The policy, storage units and protected "
                    "assets are unchanged afterwards."
                ),
                standard=(
                    "Lifecycle. The platform checks online with Dell for an "
                    "update, or takes a manually uploaded package, and "
                    "applies it in one click across both engines. The "
                    "counterfactual crosses its last seam: two upgrade "
                    "packages, applied in an order and at versions the "
                    "compatibility matrix allows. Nothing the policy built "
                    "changes: revision 2, two storage units, 240 assets "
                    "protected. What is not published in the sources this "
                    "twin used is how an existing estate of separately "
                    "deployed Data Manager and Data Domain systems moves "
                    "onto PowerProtect One, so the trace does not show it."
                ),
                technical=(
                    "One-click update (online check or uploaded package) "
                    "across both engines. Seam 6 (two-updates): separate "
                    "PPDM and DDOS upgrades under a compatibility matrix. "
                    "cfHandoffs 6. Policy state unchanged. Migration path "
                    "for existing estates: unpublished."
                ),
                expert="One update, both engines. cf 6. Policy state intact.",
            ),
            active_regions=_lit(
                "update", "updater", *ORCHESTRATION, "protection-store", "appliance",
            ),
            assets_discovered=ASSETS,
            assets_protected=ASSETS,
            policies_defined=1,
            policy_revision=2,
            storage_units=2,
            third_party_writers=1,
            anomalies_flagged=1,
            elapsed_minutes=2_140,
            cycle_cost=2,
            **_counters("update"),
        ),
        PolicyState(
            step=11,
            phase="steady",
            label="Steady: one control plane, zero hand-offs",
            description=L(
                novice=(
                    "The system settles into its routine. Every night the "
                    "rule runs, only the changes are copied, and the copies "
                    "are locked for 60 days. The other maker's backup "
                    "program writes to its own storage unit alongside. "
                    "Across the whole story there was one screen, and "
                    "nobody carried a setting from one product to another. "
                    "Done with two separate products, by this twin's count, "
                    "the same story has two screens and six such hand-offs. "
                    "Dell's own claim is that this halves the management "
                    "work; that figure is Dell's and has not been checked "
                    "independently. What stays the same either way is the "
                    "copying itself, and the need to guard the one screen "
                    "that now controls everything."
                ),
                plain=(
                    "Steady state: nightly incremental jobs under policy "
                    "revision 2, copies locked, the third-party tool writing "
                    "to its own storage unit. Totals: 1 control plane and 0 "
                    "manual hand-offs here, against 2 consoles and 6 "
                    "hand-offs on separate products (this twin's count). "
                    "Dell claims 50% less management overhead from its own "
                    "internal analysis. Backup windows and data movement "
                    "are the same in both worlds."
                ),
                standard=(
                    "Steady state. The scheduler runs the policy nightly, "
                    "agents write through DD Boost into the policy's storage "
                    "unit, copies are locked for 60 days, and the "
                    "third-party tool writes to its own unit on the same "
                    "store. The final count: controlPlanes 1, "
                    "consolesTouched 1, manualHandoffs 0, against 2 consoles "
                    "and 6 seams crossed in the counterfactual. Six is this "
                    "twin's reading of how the two products meet when "
                    "deployed apart, not a Dell figure; Dell's is 50% less "
                    "management overhead, from an internal analysis dated "
                    "October 2025. Two things unification did not change: "
                    "the time data takes to move, and the fact that the "
                    "third-party tool still runs its jobs from its own "
                    "console."
                ),
                technical=(
                    "Steady: nightly incrementals under policy r2, lock 60 "
                    "d, third-party writer on its own SU. controlPlanes 1, "
                    "manualHandoffs 0; cf 2 consoles, 6 seams (twin's "
                    "count; Dell's claim is 50% less management overhead, "
                    "internal analysis, Oct 2025)."
                ),
                expert="Steady. 1 / 0 vs 2 / 6 (twin's count).",
            ),
            active_regions=_lit(
                "steady", "scheduler", *ASSET_REGIONS, "third-party", "dd-boost",
                "su-policy", "su-open", *STORE,
            ),
            assets_discovered=ASSETS,
            assets_protected=ASSETS,
            policies_defined=1,
            policy_revision=2,
            storage_units=2,
            third_party_writers=1,
            anomalies_flagged=1,
            elapsed_minutes=2_200,
            cycle_cost=1,
            **_counters("steady"),
        ),
    ]
