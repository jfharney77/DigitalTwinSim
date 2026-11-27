"""Use-case build sheets for the PowerProtect One twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). The deployments are representative, not named
customers; hand-off counts come from the engine's seam list and sizes are
illustrative."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="two-admins",
        title="A two-person team that used to run two products",
        summary=(
            "A mid-sized IT department where the backup administrator and "
            "the storage administrator are the same two people, and every "
            "seam between consoles is their time."
        ),
        narrative=[
            (
                "The team protects a few hundred virtual machines and a "
                "handful of databases. On separately deployed products the "
                "work divides along a line that does not match the people: "
                "policies and jobs in Data Manager, storage units, lock "
                "settings and capacity on the Data Domain. Each of the six "
                "seams this twin counts is small. Together they are the "
                "reason a new policy takes an afternoon and an upgrade takes "
                "a change window and a compatibility table."
            ),
            (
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
            "An organisation standardised on a third-party backup "
            "application adopts the platform's storage first, through DD "
            "Boost, and moves nothing else."
        ),
        narrative=[
            (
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
            (
                "The honest shape of the result is two consoles, not one: "
                "the third-party tool's for its jobs, and PowerProtect One's "
                "for the storage, its lock, its capacity and its health. "
                "The control plane covers Dell's two halves and does not "
                "reach into another vendor's scheduler. New workloads can be "
                "put under native policies later, on the same store, at "
                "whatever pace suits."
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
            "Records kept unalterable for a fixed period, under "
            "cryptography an auditor recognises, with one audit trail."
        ),
        narrative=[
            (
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
            (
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
