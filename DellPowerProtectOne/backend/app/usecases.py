"""Use-case build sheets for the PowerProtect One twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). The deployments are representative, not named
customers; hand-off counts come from the engine's seam list and sizes are
illustrative."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="two-admins",
        title="A two-person team that used to run two products",
        summary=(
            L(
                standard=(
                    "A mid-sized IT department where the backup administrator and "
                    "the storage administrator are the same two people, and every "
                    "seam between consoles is their time."
                ),
                novice=(
                    "A medium-sized IT department has two people who between them "
                    "look after both the backups and the backup storage. Every time "
                    "they have to cross from one control screen to another, it "
                    "costs them time."
                ),
                expert=(
                    "A two-person team that is both backup and storage admin; every "
                    "console seam is their time."
                ),
            )
        ),
        narrative=[
            (
                L(
                    standard=(
                        "The team protects a few hundred virtual machines and a "
                        "handful of databases. On separately deployed products the "
                        "work divides along a line that does not match the people: "
                        "policies and jobs in Data Manager, storage units, lock "
                        "settings and capacity on the Data Domain. Each of the six "
                        "seams this twin counts is small. Together they are the "
                        "reason a new policy takes an afternoon and an upgrade takes "
                        "a change window and a compatibility table."
                    ),
                    novice=(
                        "The team protects a few hundred virtual machines and a handful "
                        "of databases. When the backup software and the backup storage "
                        "are separate products, the work is divided along a line that "
                        "has nothing to do with who the people are. The backup rules "
                        "(policies) and the jobs are in Data Manager. The storage "
                        "spaces, the lock settings and the amount of room left are on "
                        "the Data Domain. This twin counts six places where a setting "
                        "has to be carried by hand from one product to the other. Each "
                        "one is small. Together they are the reason a new policy takes "
                        "an afternoon, and an upgrade needs a planned maintenance slot "
                        "and a table of which versions work together."
                    ),
                    expert=(
                        "A few hundred VMs and some databases. On separate products the "
                        "work splits by console, not by person: policies and jobs in "
                        "Data Manager; storage units, lock and capacity on the Data "
                        "Domain. The twin counts six seams, each small; together a "
                        "policy takes an afternoon and an upgrade takes a change window "
                        "and a compatibility table."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "On PowerProtect One the same team writes the policy once "
                        "and the storage unit appears with it. Identity is set "
                        "once, the dashboard shows the failed job beside the full "
                        "storage unit that caused it, and updates are one action. "
                        "What does not change is the first full backup, which still "
                        "takes as long as the data takes to move. Dell's claim for "
                        "the saving is 50% less management overhead, from its own "
                        "analysis; the twin's own count is six hand-offs removed "
                        "over one policy's life."
                    ),
                    novice=(
                        "With PowerProtect One the same team writes a policy once, and "
                        "the storage space for it appears along with it. Sign-in and "
                        "permissions are set up once. The summary screen shows a failed "
                        "job right beside the full storage space that caused it. "
                        "Updates are one action. One thing does not change. The first "
                        "complete backup still takes as long as the data takes to "
                        "travel. Dell claims the product cuts the effort of managing "
                        "backups by 50%, a figure from its own analysis. This twin's "
                        "own count is more modest and more specific: six hand-carried "
                        "settings removed over the life of one policy."
                    ),
                    expert=(
                        "On PowerProtect One the policy is written once and creates its "
                        "storage unit; identity is set once; the dashboard correlates "
                        "the failed job with the full storage unit; updates are one "
                        "action. The first full still takes as long as the data takes "
                        "to move. Dell claims 50% less management overhead (own "
                        "analysis); the twin counts six hand-offs removed per policy."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="one-appliance", qty=1,
                rationale="One appliance replaces a Data Manager deployment and a Data Domain system.",
            ),
            UseCaseItem(
                category_id="control", option_id="single-console", qty=1,
                rationale="The point of the exercise: policies, assets and storage in one place.",
            ),
            UseCaseItem(
                category_id="identity", option_id="sso", qty=1,
                rationale="Accounts follow the company directory on both halves at once.",
            ),
            UseCaseItem(
                category_id="identity", option_id="mfa", qty=1,
                rationale="One sign-in now reaches everything, so a password alone must not be enough.",
            ),
            UseCaseItem(
                category_id="policy", option_id="policy-core", qty=1,
                rationale="One policy for the virtual estate; its storage unit is created with it.",
            ),
            UseCaseItem(
                category_id="workloads", option_id="wl-virtual", qty=1,
                rationale="The bulk of the estate.",
            ),
            UseCaseItem(
                category_id="lifecycle", option_id="one-click-update", qty=1,
                rationale="No compatibility matrix between two products to read before each upgrade.",
            ),
        ],
        outcomes=[
            Stat(label="Consoles", value="1, against 2"),
            Stat(label="Hand-offs over one policy's life", value="0, against 6 (the twin's count)"),
            Stat(label="First full backup", value="Unchanged: the data still has to move"),
            Stat(label="Dell's claim", value="50% less management overhead (Dell internal analysis)"),
        ],
    ),
    UseCase(
        id="keep-the-backup-tool",
        title="Keeping the backup software you already run",
        summary=(
            L(
                standard=(
                    "An organisation standardised on a third-party backup "
                    "application adopts the platform's storage first, through DD "
                    "Boost, and moves nothing else."
                ),
                novice=(
                    "An organisation already does all its backups with software "
                    "from another company. It starts using this product only for "
                    "its storage, reached through DD Boost, and changes nothing "
                    "else."
                ),
                expert=(
                    "A third-party backup shop adopts the storage first, over DD "
                    "Boost, and moves nothing else."
                ),
            )
        ),
        narrative=[
            (
                L(
                    standard=(
                        "Years of job definitions, restore runbooks and operator "
                        "habit live in the existing backup application. Replacing "
                        "it is a project nobody has asked for. What the "
                        "organisation wants is better protection storage: more "
                        "reduction, and copies an intruder cannot delete. A storage "
                        "unit is created from the Infrastructure tab, given a quota, "
                        "a stream limit and retention lock, and exposed through DD "
                        "Boost. The existing application writes to it as a target "
                        "with no change to its own stack."
                    ),
                    novice=(
                        "The backup software the organisation already uses holds years "
                        "of work: the definitions of every job, the written steps for "
                        "restoring data, and the habits of the people who run it. "
                        "Replacing it would be a large project that nobody has asked "
                        "for. What the organisation actually wants is better storage "
                        "for its backups. It wants the data shrunk further, and it "
                        "wants copies that an intruder cannot delete. So an "
                        "administrator makes a storage space from the Infrastructure "
                        "tab. They give it a size limit, a cap on how many jobs may "
                        "write at once and the lock against early deletion. Then they "
                        "open it to the outside through DD Boost. The existing backup "
                        "software writes its backups there, and nothing about that "
                        "software has to change."
                    ),
                    expert=(
                        "The incumbent application holds years of job definitions, "
                        "runbooks and habit; replacing it is unwanted. The need is "
                        "better protection storage: more reduction and undeletable "
                        "copies. A storage unit is created from the Infrastructure tab "
                        "with quota, stream limit and retention lock, exposed over DD "
                        "Boost, and the application writes to it unchanged."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The honest shape of the result is two consoles, not one: "
                        "the third-party tool's for its jobs, and PowerProtect One's "
                        "for the storage, its lock, its capacity and its health. "
                        "The control plane covers Dell's two halves and does not "
                        "reach into another vendor's scheduler. New workloads can be "
                        "put under native policies later, on the same store, at "
                        "whatever pace suits."
                    ),
                    novice=(
                        "To be honest about the result, the organisation ends up with "
                        "two control screens and not one. The other company's software "
                        "has its own screen for its jobs. PowerProtect One has the "
                        "screen for the storage: its lock, how full it is and whether "
                        "it is healthy. The single control plane covers Dell's two "
                        "halves. It does not reach inside another company's scheduler. "
                        "Later on, new things to protect can be put under PowerProtect "
                        "One's own policies, using the same storage, as quickly or as "
                        "slowly as suits the organisation."
                    ),
                    expert=(
                        "The honest result is two consoles: the third-party tool's for "
                        "jobs, PowerProtect One's for the storage, lock, capacity and "
                        "health. The control plane does not reach another vendor's "
                        "scheduler. New workloads can move to native policies on the "
                        "same store later."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="one-appliance", qty=1,
                rationale="Adopted for its storage first.",
            ),
            UseCaseItem(
                category_id="open-access", option_id="boost-partners", qty=1,
                rationale="The existing application keeps running and gains a DD Boost target.",
            ),
            UseCaseItem(
                category_id="open-access", option_id="boost-protocol", qty=1,
                rationale="Source-side deduplication cuts what crosses the network.",
            ),
            UseCaseItem(
                category_id="storage", option_id="storage-units", qty=2,
                rationale="One unit per tenant of the store, each with its own quota and stream limit.",
            ),
            UseCaseItem(
                category_id="security", option_id="retention-lock-modes", qty=1,
                rationale="Locked copies are the reason for the move.",
            ),
        ],
        outcomes=[
            Stat(label="Backup software replaced", value="None"),
            Stat(label="Consoles", value="2: the third-party tool's, and this one for storage"),
            Stat(label="Dell orchestration used", value="None for these jobs; available later on the same store"),
        ],
    ),
    UseCase(
        id="regulated-retention",
        title="A regulated firm that must prove retention",
        summary=(
            L(
                standard=(
                    "Records kept unalterable for a fixed period, under "
                    "cryptography an auditor recognises, with one audit trail."
                ),
                novice=(
                    "Some records must be kept for a fixed number of years in a "
                    "form that nobody can change. They must be protected by "
                    "encryption of a kind an inspector will accept, and there must "
                    "be a single record of who did what."
                ),
                expert=(
                    "WORM retention under recognised cryptography with one audit "
                    "trail."
                ),
            )
        ),
        narrative=[
            (
                L(
                    standard=(
                        "The firm's regulator requires that certain records cannot "
                        "be changed or deleted for a set number of years, and the "
                        "firm's own security policy requires validated cryptography "
                        "and a second factor on every administrative sign-in. The "
                        "retention period and the lock are written in one policy. "
                        "Compliance-mode retention lock means not even an elevated "
                        "administrator can shorten it. In-flight data is encrypted, "
                        "at-rest encryption is switched on, and StorageReview "
                        "reports FIPS 140-2 support for cryptographic operations."
                    ),
                    novice=(
                        "The firm's regulator says that certain records must not be "
                        "changed or deleted for a set number of years. The firm's own "
                        "security rules add two more demands. The encryption must have "
                        "been officially tested, and every administrator must give a "
                        "second proof of identity when signing in. Here the keeping "
                        "period and the lock are both written in one policy. The lock "
                        "is set to compliance mode, which means that not even an "
                        "administrator with the highest permissions can shorten it. "
                        "Data is scrambled while it travels, scrambling of stored data "
                        "is switched on, and StorageReview reports that the product "
                        "supports FIPS 140-2, the United States government standard for "
                        "encryption components."
                    ),
                    expert=(
                        "The regulator requires fixed-term immutability; internal "
                        "policy requires validated cryptography and MFA on every admin "
                        "sign-in. Retention and lock are written in one policy, in "
                        "compliance mode, which no elevated administrator can shorten. "
                        "In-flight encryption, at-rest enabled, FIPS 140-2 support "
                        "reported by StorageReview."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "For the auditor the gain is a single record: who changed "
                        "the policy, when, and what the store was told to enforce, "
                        "in one audit log, where two products gave two logs to "
                        "reconcile. Two things the firm should confirm with Dell, "
                        "because the sources this twin used do not state them: "
                        "which validated cryptographic modules and certificates "
                        "apply, and whether compliance mode requires a separate "
                        "security-officer role. An isolated vault copy is a further "
                        "step, described in the DellPowerProtect twin."
                    ),
                    novice=(
                        "For the inspector, the benefit is one record in place of two. "
                        "A single log shows who changed the policy, when they changed "
                        "it, and what the storage was told to enforce. With two "
                        "products there were two logs that had to be compared with each "
                        "other. The firm should confirm two things with Dell, because "
                        "the sources this twin used do not state them. The first is "
                        "exactly which tested encryption components and certificates "
                        "apply. The second is whether compliance mode needs a separate "
                        "security officer account. Keeping a further copy in an "
                        "isolated vault is another step, and the DellPowerProtect twin "
                        "describes it."
                    ),
                    expert=(
                        "For the auditor: one log of who changed the policy, when, and "
                        "what the store enforced, against two logs to reconcile. To "
                        "confirm with Dell, as unstated in the sources: the validated "
                        "modules and certificates, and whether compliance mode requires "
                        "a separate security-officer role. A vault copy is a further "
                        "step (DellPowerProtect twin)."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="one-appliance", qty=1,
                rationale="One system to certify and audit.",
            ),
            UseCaseItem(
                category_id="security", option_id="retention-lock-modes", qty=1,
                rationale="Compliance mode, for records that must not be alterable.",
            ),
            UseCaseItem(
                category_id="security", option_id="encryption-fips", qty=1,
                rationale="At-rest encryption on; cryptography under FIPS 140-2.",
            ),
            UseCaseItem(
                category_id="identity", option_id="rbac-audit", qty=1,
                rationale="Operators cannot change retention; every change is logged once.",
            ),
            UseCaseItem(
                category_id="identity", option_id="mfa", qty=1,
                rationale="Required by the firm's own policy for administrative access.",
            ),
            UseCaseItem(
                category_id="policy", option_id="policy-extended", qty=1,
                rationale="Replication and vaulting are options on the same policy.",
            ),
            UseCaseItem(
                category_id="security", option_id="anomaly-detection", qty=1,
                rationale="An early warning beside the jobs that produced it.",
            ),
        ],
        outcomes=[
            Stat(label="Where retention and lock are defined", value="One policy"),
            Stat(label="Audit trails", value="1, against 2"),
            Stat(label="To confirm with Dell", value="Validated modules and certificates; security-officer requirement"),
        ],
    ),
]
