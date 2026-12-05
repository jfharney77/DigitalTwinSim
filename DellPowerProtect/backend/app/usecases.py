"""Worked use cases: what PowerProtect + Cyber Recovery actually gets
deployed for.

Each use case is a narrative plus a build sheet whose category/option ids
must resolve against catalog.py (enforced in tests/test_catalog.py).
Written for a technically skilled reader new to data protection.
Quantities count the unit named (appliances, sites, vaults).
"""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="hospital",
        title="Hospital ransomware vault",
        summary=(
            "A regional health system puts its EHR and imaging estate "
            "behind an all-flash Data Domain and a Cyber Recovery vault — "
            "because for a hospital, restore time is measured in diverted "
            "ambulances."
        ),
        narrative=[
            L(
                standard=(
                    "The workload: a regional health system — electronic "
                    "health records, PACS imaging, pharmacy, scheduling. "
                    "Healthcare is ransomware's favorite sector for a grim "
                    "reason: the victim cannot wait. Every hour of EHR "
                    "downtime is paper charting, cancelled procedures, and "
                    "ambulances diverted to other hospitals, so the pressure "
                    "to pay is enormous — unless recovery is fast enough to "
                    "make the ransom the slower option."
                ),
                novice=(
                    "The customer is a regional group of hospitals. Its systems hold "
                    "electronic health records (EHR), medical images, pharmacy and "
                    "scheduling. Ransomware gangs favour healthcare for a grim "
                    "reason: the victim cannot wait. Every hour without the records "
                    "system means charting on paper, cancelled procedures and "
                    "ambulances sent to other hospitals. So the pressure to pay is "
                    "enormous, unless recovery is fast enough that paying the ransom "
                    "would be the slower choice."
                ),
                expert=(
                    "A regional health system: EHR, PACS imaging, pharmacy, "
                    "scheduling. Healthcare is targeted because downtime is "
                    "intolerable (paper charting, cancelled procedures, diverted "
                    "ambulances), so recovery must be faster than paying."
                ),
            ),
            L(
                standard=(
                    "The design: an all-flash production Data Domain takes "
                    "nightly PPDM backups of the whole estate (the EHR "
                    "database through application-aware agents, imaging as "
                    "file workloads), and a Cyber Recovery vault syncs daily "
                    "through the operational air gap with Retention Lock "
                    "Compliance on every copy — HIPAA's integrity "
                    "requirements and the vault's immutability point the same "
                    "direction. CyberSense scans every vaulted copy, tuned "
                    "attention on the database: page-level corruption in an "
                    "EHR is exactly the signature it exists to catch."
                ),
                novice=(
                    "The design has two parts. First, an all-flash Data Domain "
                    "appliance at the main site takes backups of everything every "
                    "night, directed by PPDM, Dell's backup software. The records "
                    "database is backed up by software that understands databases, "
                    "and the images are backed up as files. Second, a Cyber Recovery "
                    "vault, a locked-away second site, receives a copy every day "
                    "through an air gap that opens only briefly. Every copy there is "
                    "locked with Retention Lock Compliance, so nobody can change it. "
                    "The health-privacy law HIPAA requires that records stay intact, "
                    "and the vault's locking serves the same end. CyberSense scans "
                    "every copy in the vault and pays particular attention to the "
                    "database, because damaged pages inside a records database are "
                    "exactly the sign it was built to catch."
                ),
                expert=(
                    "All-flash production Data Domain takes nightly PPDM backups (EHR "
                    "via application-aware agents, imaging as file); a Cyber Recovery "
                    "vault syncs daily through the operational air gap under "
                    "Retention Lock Compliance, aligned with HIPAA integrity. "
                    "CyberSense scans every copy, with attention on database page "
                    "corruption."
                ),
            ),
            L(
                standard=(
                    "The metric that justified the all-flash premium is the "
                    "restore: at up to 4× disk speed, the EHR database comes "
                    "back in hours. The clean room is rehearsed quarterly "
                    "with the incident-response retainer team, so the 3 a.m. "
                    "version of the recovery is a checklist someone has "
                    "already run four times this year."
                ),
                novice=(
                    "What justified paying more for flash is the speed of the "
                    "restore. At up to 4 times the speed of disk, the records "
                    "database is back in hours. The clean room, the isolated place in "
                    "the vault where restores are tested, is practised every three "
                    "months with the on-call recovery team. So when a real recovery "
                    "happens at 3 a.m., it is a checklist someone has already run "
                    "four times that year."
                ),
                expert=(
                    "The all-flash premium is justified by restore: up to 4× disk "
                    "speed, the EHR back in hours. Quarterly clean-room rehearsal "
                    "with the retainer team makes the real recovery a practiced "
                    "checklist."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="appliance", option_id="app-allflash", qty=2,
                rationale=(
                    "One for production, one in the vault — restore speed "
                    "is the point, and the vault restores too."
                ),
            ),
            UseCaseItem(
                category_id="backup", option_id="bk-ppdm", qty=1,
                rationale="Application-aware EHR and imaging policies, one control plane.",
            ),
            UseCaseItem(
                category_id="cyberrecovery", option_id="cr-software", qty=1,
                rationale="Automates gap, sync, lock, and the recovery workflow.",
            ),
            UseCaseItem(
                category_id="immutability", option_id="imm-retlock", qty=1,
                rationale="Compliance-mode WORM aligns with HIPAA integrity duties.",
            ),
            UseCaseItem(
                category_id="analytics", option_id="cs-analytics", qty=1,
                rationale="Database-corruption signatures decide which copy is clean.",
            ),
            UseCaseItem(
                category_id="cyberrecovery", option_id="cr-cleanroom", qty=1,
                rationale="Restores rehearsed quarterly, off any attacker-touched network.",
            ),
            UseCaseItem(
                category_id="services", option_id="svc-response", qty=1,
                rationale="A practiced team on call — the hospital's staff will be busy.",
            ),
        ],
        outcomes=[
            Stat(label="EHR restore target", value="Hours, not weeks"),
            Stat(label="Vault cadence", value="Daily sync, minutes of gap exposure"),
            Stat(label="Immutability", value="Retention Lock Compliance on every copy"),
            Stat(label="Rehearsal", value="Quarterly clean-room restore drills"),
        ],
    ),
    UseCase(
        id="bank",
        title="Bank compliance & cyber resilience",
        summary=(
            "A mid-size bank pairs SEC-grade immutable retention with a "
            "vault that satisfies its regulator's operational-resilience "
            "rules — one architecture answering two mandates."
        ),
        narrative=[
            L(
                standard=(
                    "The workload: core banking, trading records, and the "
                    "communications archives regulators care about. Two "
                    "mandates converge: records-retention rules (SEC 17a-4 "
                    "class) demand provably unalterable storage for years, and "
                    "operational-resilience regulation (DORA in Europe, "
                    "FFIEC guidance in the US) demands demonstrated ability "
                    "to recover core services from destructive cyber attack. "
                    "Historically those were two systems; here they are one "
                    "architecture."
                ),
                novice=(
                    "The customer is a bank, with its core banking systems, its "
                    "trading records and the archives of messages that regulators "
                    "care about. Two sets of rules meet here. Record-keeping rules, "
                    "of the kind the US securities regulator sets in SEC 17a-4, "
                    "demand storage that provably cannot be altered, for years. Rules "
                    "on operational resilience (DORA in Europe, FFIEC guidance in the "
                    "US) demand proof that the bank can recover its main services "
                    "after a destructive cyber attack. In the past those needs were "
                    "met by two separate systems. Here one design meets both."
                ),
                expert=(
                    "Core banking, trading records, communications archives. Records "
                    "retention (SEC 17a-4 class) demands provably unalterable "
                    "storage; operational resilience (DORA, FFIEC) demands "
                    "demonstrated recovery from destructive attack. One architecture "
                    "answers both."
                ),
            ),
            L(
                standard=(
                    "The design: Retention Lock Compliance mode is the load-"
                    "bearing choice — dual-authorization setup, a separated "
                    "security-officer role, and no early-unlock path for "
                    "admins or for Dell, which is what lets the WORM copies "
                    "stand in for optical-era compliance storage. The vault "
                    "doubles as the resilience answer: daily air-gapped "
                    "copies of the core-banking estate, CyberSense verdicts "
                    "as the evidence trail, and clean-room recovery exercises "
                    "whose reports go straight into the regulator's annual "
                    "resilience testing file."
                ),
                novice=(
                    "The choice everything rests on is Retention Lock in Compliance "
                    "mode, which makes stored copies impossible to change or delete "
                    "until their time is up. Setting it up needs two people's "
                    "approval. The security officer is a separate role. There is no "
                    "way to unlock early, for administrators or for Dell. That is "
                    "what lets these locked copies take the place of the write-once "
                    "optical discs that compliance storage used to rely on. The vault "
                    "also answers the resilience rules. It holds daily copies of the "
                    "core banking systems behind the air gap. CyberSense's verdicts "
                    "form the trail of evidence. And the reports from practice "
                    "recoveries in the clean room go straight into the file for the "
                    "regulator's yearly resilience testing."
                ),
                expert=(
                    "Retention Lock Compliance is load-bearing: dual authorization, "
                    "separated security officer, no early unlock for admins or Dell, "
                    "so WORM copies stand in for optical-era compliance storage. The "
                    "vault is the resilience answer: daily air-gapped copies, "
                    "CyberSense verdicts as evidence, clean-room exercise reports for "
                    "the regulator's annual testing file."
                ),
            ),
            L(
                standard=(
                    "Long-term retention rides Cloud Tier: the seven-year "
                    "tail ages to object storage still deduplicated, keeping "
                    "the appliances sized for hot restore points rather than "
                    "archives. Forensics matter more than usual — after any "
                    "incident a bank answers to its regulator in detail, and "
                    "CyberSense's per-copy timeline of what corrupted when is "
                    "the difference between a report and a shrug."
                ),
                novice=(
                    "Records that must be kept for years are handled by Cloud Tier. "
                    "Copies up to seven years old move out to cheap bulk storage, "
                    "still with duplicates removed, so the appliances only need to be "
                    "big enough for recent copies that might have to be restored "
                    "quickly. The ability to investigate afterwards matters more than "
                    "usual here. After any incident a bank must answer to its "
                    "regulator in detail. CyberSense keeps a timeline, for each copy, "
                    "of what was damaged and when. With it the bank can hand over a "
                    "report. Without it, all it could offer is a shrug."
                ),
                expert=(
                    "Cloud Tier carries the seven-year tail to object storage, still "
                    "deduplicated, keeping appliances sized for hot restore points. "
                    "Forensics matter more: CyberSense's per-copy corruption timeline "
                    "is what a bank's detailed regulatory report rests on."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="appliance", option_id="app-dd9910", qty=2,
                rationale="Petabyte-class estates; production and vault sized alike.",
            ),
            UseCaseItem(
                category_id="immutability", option_id="imm-retlock", qty=1,
                rationale="Compliance mode is the SEC-grade WORM the records rules demand.",
            ),
            UseCaseItem(
                category_id="immutability", option_id="imm-hardening", qty=1,
                rationale="Separated duties + dual authorization for the audit narrative.",
            ),
            UseCaseItem(
                category_id="cyberrecovery", option_id="cr-airgap", qty=1,
                rationale="Daily vault points evidence the resilience mandate.",
            ),
            UseCaseItem(
                category_id="analytics", option_id="cs-forensics", qty=1,
                rationale="Per-copy corruption timelines for regulator-grade reporting.",
            ),
            UseCaseItem(
                category_id="replication", option_id="rep-cloudtier", qty=1,
                rationale="Seven-year retention tail ages to object storage, still deduped.",
            ),
            UseCaseItem(
                category_id="services", option_id="svc-design", qty=1,
                rationale="Vault isolation and runbooks built to survive an audit.",
            ),
        ],
        outcomes=[
            Stat(label="Records compliance", value="SEC 17a-4-class WORM retention"),
            Stat(label="Resilience evidence", value="Drilled recoveries + scan verdicts"),
            Stat(label="Retention economics", value="Hot points on-array, tail in cloud"),
            Stat(label="Forensics", value="Attack timeline per vaulted copy"),
        ],
    ),
    UseCase(
        id="robo",
        title="Branch offices into one vault",
        summary=(
            "Forty retail branches each run a compact DD3410; everything "
            "replicates into one core Data Domain and one shared Cyber "
            "Recovery vault — uniform recovery for a very non-uniform "
            "estate."
        ),
        narrative=[
            L(
                standard=(
                    "The workload: a retailer with forty branches, each with "
                    "a small local footprint — point-of-sale databases, file "
                    "servers, a handful of VMs. Nobody staffs backup at a "
                    "branch, WAN links are modest, and yet a ransomware crew "
                    "that lands in one store's network expects to reach the "
                    "whole estate. The classic ROBO (remote office / branch "
                    "office) problem, with a modern threat model."
                ),
                novice=(
                    "The customer is a retailer with forty shops. Each shop has a "
                    "small amount of computing: the databases behind the tills, some "
                    "file servers and a handful of virtual machines. Nobody at a shop "
                    "is employed to look after backups, and the network links back to "
                    "head office are modest. Yet a ransomware gang that gets into one "
                    "shop's network expects to reach every other shop from there. "
                    "This is the classic problem known as ROBO, remote office and "
                    "branch office, with a modern kind of threat added."
                ),
                expert=(
                    "Forty branches, each with point-of-sale databases, file servers "
                    "and a few VMs. No backup staff, modest WAN, and an attacker in "
                    "one store expects the whole estate. Classic ROBO with a modern "
                    "threat model."
                ),
            ),
            L(
                standard=(
                    "The design: a DD3410 in each branch — small enough for a "
                    "closet, 8 TBu growing in place to 32 as the store's data "
                    "does, running the same DDOS as the data center. Local "
                    "backups restore locally at LAN speed (a dead POS server "
                    "is back before lunch), and MTree replication forwards "
                    "only unique segments over the WAN to the core appliance "
                    "— after cross-branch dedupe, forty nearly-identical "
                    "store images cost barely more than one. The core then "
                    "vaults into a single shared Cyber Recovery vault: one "
                    "air gap, one CyberSense, one clean room serving the "
                    "whole chain."
                ),
                novice=(
                    "Each shop gets a DD3410, a backup appliance small enough for a "
                    "cupboard. It starts with 8 terabytes of usable space and grows "
                    "to 32 as the shop's data grows, and it runs the same DDOS "
                    "software as the data centre's machines. A shop restores from its "
                    "own appliance at the speed of its local network, so a dead till "
                    "server is back before lunch. Each appliance also forwards its "
                    "backups to a central appliance over the long-distance link, "
                    "sending only the pieces the centre does not already have. Forty "
                    "shops run nearly identical systems, so once the shared pieces "
                    "are stored only once, forty of them cost barely more than one. "
                    "The central appliance then copies into a single shared Cyber "
                    "Recovery vault. One air gap, one CyberSense and one clean room "
                    "serve the whole chain."
                ),
                expert=(
                    "A DD3410 per branch (8 TBu growing to 32, same DDOS). Local "
                    "restores at LAN speed; MTree replication sends only uniques over "
                    "the WAN, and cross-branch dedupe makes forty near-identical "
                    "images cost barely more than one. The core vaults into one "
                    "shared Cyber Recovery vault."
                ),
            ),
            L(
                standard=(
                    "The operational win is uniformity: every branch, the "
                    "core, and the vault speak one filesystem and one "
                    "catalog, so the recovery runbook for store #7 is the "
                    "runbook for store #34. AIOps observability watches the "
                    "fleet — a branch whose dedupe ratio suddenly collapses "
                    "is a branch whose data stopped looking like data, which "
                    "is how one store's incident gets caught before it "
                    "becomes the chain's."
                ),
                novice=(
                    "The gain in day-to-day running is that everything is the same. "
                    "Every shop, the centre and the vault use one file system and one "
                    "index of backups, so the written recovery steps for shop number "
                    "7 are the steps for shop number 34. Dell's monitoring service "
                    "watches all the appliances. If the shrink ratio at one shop "
                    "suddenly collapses, that shop's data has stopped looking like "
                    "normal data, which is what happens when ransomware scrambles it. "
                    "That is how one shop's incident gets caught before it becomes "
                    "the whole chain's."
                ),
                expert=(
                    "Uniformity: one filesystem and one catalog everywhere, so one "
                    "runbook fits every store. AIOps watches the fleet; a branch "
                    "whose dedupe ratio collapses is caught before the incident "
                    "spreads to the chain."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="appliance", option_id="app-dd3410", qty=40,
                rationale="One compact appliance per branch; grow-in-place by license.",
            ),
            UseCaseItem(
                category_id="appliance", option_id="app-allflash", qty=2,
                rationale="Core target + shared vault; restores for any branch run fast.",
            ),
            UseCaseItem(
                category_id="ddos", option_id="ddos-boost", qty=1,
                rationale="Client-side dedupe keeps branch WAN traffic to uniques.",
            ),
            UseCaseItem(
                category_id="replication", option_id="rep-mtree", qty=40,
                rationale="Every branch replicates into the core, encrypted, deduped.",
            ),
            UseCaseItem(
                category_id="cyberrecovery", option_id="cr-software", qty=1,
                rationale="One vault, one gap, one recovery workflow for the chain.",
            ),
            UseCaseItem(
                category_id="analytics", option_id="cs-analytics", qty=1,
                rationale="Scans the consolidated copies; flags the branch that turned.",
            ),
            UseCaseItem(
                category_id="integration", option_id="int-cloudiq", qty=1,
                rationale="Fleet-wide capacity forecasts and dedupe-anomaly alerts.",
            ),
        ],
        outcomes=[
            Stat(label="Branches protected", value="40 · one uniform runbook"),
            Stat(label="WAN cost", value="Unique segments only, after dedupe"),
            Stat(label="Local restores", value="LAN-speed at every branch"),
            Stat(label="Vaults to operate", value="One, for the entire chain"),
        ],
    ),
]
