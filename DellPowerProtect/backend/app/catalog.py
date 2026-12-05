"""Component catalog: what a PowerProtect Cyber Recovery deployment is
built from, as data.

Same pattern as the other twins: categories map onto site regions via
``region_ids`` (ids from anatomy.py; an empty list means the item is not a
drawn part of the map — cloud tiers, services). Written for a technically
skilled reader new to data protection; jargon (dedupe, DD Boost, Retention
Lock, air gap, CyberSense, RPO/RTO, ...) is spelled out on first use.
Figures are Dell's own product-literature numbers from its 2025
announcements (vendor claims, not benchmarks), sourced in anatomy.py.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="appliance",
        name="Data Domain appliances",
        blurb=(
            "The purpose-built backup appliance itself — chosen twice in a "
            "Cyber Recovery design, once for production and once for the "
            "vault. The 2025 all-flash generation changed the headline "
            "number from capacity to restore speed."
        ),
        limits="From 8 TB usable (DD3410) to petabyte-class flagships; usable grows in place",
        region_ids=["dd-prod", "dd-vault"],
        options=[
            CatalogOption(
                id="app-allflash",
                name="Data Domain All-Flash appliance",
                summary="The 2025 all-flash DD9910F: Dell claims up to 4× faster restores, 65:1 reduction, 40% less rack.",
                details=L(
                    standard=(
                        "The all-flash generation (the DD9910F, announced at Dell "
                        "Technologies World in May 2025) rebuilds Data Domain on "
                        "flash media. Against the disk DD9910, Dell quotes up to "
                        "4× faster restores, 2× faster replication, 2.8× faster "
                        "CyberSense analytics, 40% less rack space, and up to "
                        "80% power savings — with up to 65:1 data reduction "
                        "quoted at launch (Dell's pages now say up to 75:1). All "
                        "of these are Dell's own test figures. The design point is honest about what "
                        "changed in the world: backups used to be judged on "
                        "how cheaply they ingested; after ransomware, they are "
                        "judged on how fast they restore."
                    ),
                    novice=(
                        "Data Domain is Dell's backup appliance, a machine built only to "
                        "store backup copies. The all-flash version, the DD9910F, was "
                        "announced at Dell Technologies World in May 2025. It stores the "
                        "backups on flash, the fast kind of storage with no moving parts, "
                        "where earlier models used spinning disks. Compared with the disk "
                        "model DD9910, Dell quotes restores up to 4 times faster, copying "
                        "to another site up to 2 times faster, CyberSense scans up to 2.8 "
                        "times faster, 40% less rack space and up to 80% less power. At "
                        "launch Dell also quoted that the data shrinks by up to 65 to 1 "
                        "(its pages now say up to 75 to 1). All of these come from Dell's "
                        "own tests. The reason for the redesign is a change in what "
                        "backups are for. They used to be judged on how cheaply they "
                        "could take data in. Since ransomware, they are judged on how "
                        "fast they can give it back."
                    ),
                    expert=(
                        "DD9910F (May 2025): Data Domain on flash. Versus the disk "
                        "DD9910, Dell's own figures: up to 4× restore, 2× replication, "
                        "2.8× CyberSense, 40% less rack, up to 80% power savings, up to "
                        "65:1 reduction at launch (now 75:1). Design point: restore "
                        "speed, not ingest cost."
                    ),
                ),
            ),
            CatalogOption(
                id="app-dd9910",
                name="Data Domain DD9910 (disk flagship)",
                summary="The high-end disk-era appliance for petabyte-scale estates.",
                details=L(
                    standard=(
                        "The established flagship: petabyte-class usable "
                        "capacity (Dell lists up to 158.4 PB logical after "
                        "dedupe), "
                        "high-throughput ingest via DD Boost, and cloud tiering "
                        "for long-term retention. In mixed fleets it remains "
                        "the deep archive tier while all-flash takes the "
                        "restore-critical estates — DDMC manages both as one "
                        "fleet."
                    ),
                    novice=(
                        "This is the long-standing top model, built on spinning disks, "
                        "for very large organisations. It holds data on the petabyte "
                        "scale; a petabyte is a million gigabytes. Dell lists up to 158.4 "
                        "petabytes of backups after duplicate data has been removed. It "
                        "takes data in quickly using DD Boost, and it can move old "
                        "backups out to cloud storage for long-term keeping. Where an "
                        "organisation owns both kinds, this one keeps the deep archive "
                        "while the all-flash model looks after the systems that must be "
                        "restored fast. A tool called DDMC manages both as one fleet."
                    ),
                    expert=(
                        "Disk flagship: up to 158.4 PB logical (Dell), high-throughput DD "
                        "Boost ingest, cloud tiering for long-term retention. In mixed "
                        "fleets it is the deep archive tier beside all-flash, under one "
                        "DDMC."
                    ),
                ),
            ),
            CatalogOption(
                id="app-dd3410",
                name="Data Domain DD3410 (edge/ROBO)",
                summary="Compact entry appliance, successor to the DD3300: from 8 TBu, grow-in-place, full DDOS.",
                details=L(
                    standard=(
                        "The small end of the family (announced September 2025 "
                        "for Q1 2026 availability): a "
                        "compact appliance for remote offices and smaller "
                        "estates that starts at 8 TB usable and grows in place "
                        "to 32 TBu by license, no hardware change (Dell's "
                        "product page has since listed up to 40 TB). It runs the "
                        "same DDOS filesystem — same dedupe, same Boost, same "
                        "Retention Lock — so a branch office replicates into "
                        "the same core and vault architecture as the data "
                        "center, and the recovery story is uniform."
                    ),
                    novice=(
                        "This is the small model in the family, announced in September "
                        "2025 to go on sale in early 2026. It is a compact machine for "
                        "branch offices and smaller organisations. It starts at 8 "
                        "terabytes of usable space and can grow to 32 by buying a "
                        "licence, with no hardware to change (Dell's product page has "
                        "since listed up to 40). It runs the same software, DDOS, as the "
                        "big models. That means the same removal of duplicate data, the "
                        "same DD Boost, and the same Retention Lock that stops copies "
                        "being changed. So a branch office sends its backups into the "
                        "same central machine and the same vault as the main data centre, "
                        "and recovering a branch works the same way as recovering "
                        "anything else."
                    ),
                    expert=(
                        "Entry appliance (announced September 2025, Q1 2026): 8 TBu "
                        "growing in place to 32 by license (Dell's page now lists up to "
                        "40). Full DDOS: same dedupe, Boost, Retention Lock, so branches "
                        "replicate into the same core and vault with a uniform recovery "
                        "story."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="ddos",
        name="DDOS software & protocols",
        blurb=(
            "The filesystem is the product: deduplication, integrity "
            "architecture, and the Boost protocol that makes clients part "
            "of the appliance."
        ),
        limits="Ships on every Data Domain; features license-enabled",
        region_ids=["dd-prod", "dd-vault"],
        options=[
            CatalogOption(
                id="ddos-dedupe",
                name="Variable-length deduplication",
                summary="Recognizes repeated segments at any offset; up to 65:1 with compression.",
                details=L(
                    standard=(
                        "Fixed-block dedupe breaks when data shifts by a byte; "
                        "Data Domain's variable-length segmentation finds the "
                        "same content at any offset, which is why real backup "
                        "streams — the same estate, nightly, forever — collapse "
                        "so dramatically. Local compression stacks on top. The "
                        "ratio is not vanity: it sets the cost of every "
                        "downstream copy, including the vault's."
                    ),
                    novice=(
                        "Deduplication means storing each piece of data only once, "
                        "however many times it turns up. Simple versions cut data into "
                        "blocks of a fixed size, and they fail if the data shifts along "
                        "by even one byte, because then no block matches any more. Data "
                        "Domain cuts the data into pieces of varying length at points "
                        "chosen from the content itself, so it finds the same content "
                        "wherever it sits. Backups repeat themselves enormously, because "
                        "they are the same systems copied every night, so they shrink a "
                        "great deal. Ordinary compression is then applied on top. The "
                        "shrink ratio is not for showing off. It sets the cost of every "
                        "further copy, including the one in the vault."
                    ),
                    expert=(
                        "Variable-length segmentation finds repeats at any offset where "
                        "fixed-block dedupe breaks on a one-byte shift; local compression "
                        "stacks on top. The ratio sets the cost of every downstream copy, "
                        "the vault's included."
                    ),
                ),
            ),
            CatalogOption(
                id="ddos-boost",
                name="DD Boost",
                summary="Client-side dedupe: only never-seen segments cross the wire.",
                details=L(
                    standard=(
                        "DD Boost embeds part of the deduplication in the "
                        "backup client or application plug-in: the client "
                        "fingerprints segments and sends only those the "
                        "appliance lacks. Backup windows shrink, LANs breathe, "
                        "and databases can stream via native tools (RMAN, "
                        "SAP BR*Tools) straight to the appliance. Boost is also "
                        "how PPDM, NetWorker, and the third-party ecosystem "
                        "integrate."
                    ),
                    novice=(
                        "DD Boost moves part of the duplicate-removing work to the "
                        "computer being backed up. That computer works out a fingerprint "
                        "for each piece of its data and sends only the pieces the "
                        "appliance does not already have. Less data crosses the network, "
                        "so backups finish sooner and the network is less crowded. "
                        "Databases can also send their backups straight to the appliance "
                        "using their own built-in tools, such as Oracle's RMAN or SAP "
                        "BR*Tools. Boost is also the way Dell's PPDM and NetWorker, and "
                        "backup products from other companies, connect to the appliance."
                    ),
                    expert=(
                        "Client-side dedupe: the client fingerprints segments and sends "
                        "only those the appliance lacks. Shorter windows, lighter LAN, "
                        "native database streaming (RMAN, SAP BR*Tools). Also the "
                        "integration point for PPDM, NetWorker and third parties."
                    ),
                ),
            ),
            CatalogOption(
                id="ddos-dia",
                name="Data Invulnerability Architecture",
                summary="End-to-end checksums and verify-after-write inside the filesystem.",
                details=L(
                    standard=(
                        "DDOS assumes storage lies: every write is checksummed "
                        "end to end, verified after landing, and continuously "
                        "scrubbed; RAID-6 plus fault isolation covers the "
                        "hardware. For a backup appliance this paranoia is the "
                        "job description — the worst failure mode in data "
                        "protection is discovering at restore time that the "
                        "copy was quietly rotten."
                    ),
                    novice=(
                        "DDOS, the appliance's software, assumes that storage hardware "
                        "can silently get things wrong. So every piece of data gets a "
                        "checksum, a short number worked out from the data that will no "
                        "longer match if the data changes. The data is checked again "
                        "after it is written, and checked over and over while it sits "
                        "there. A scheme called RAID-6, which survives two failed drives, "
                        "covers the hardware, along with ways of containing a fault. For "
                        "a backup appliance this suspicion is the whole job. The worst "
                        "thing that can happen in data protection is to find out, at the "
                        "moment you need to restore, that the copy had quietly gone bad."
                    ),
                    expert=(
                        "End-to-end checksums, verify-after-write and continuous "
                        "scrubbing, with RAID-6 and fault isolation underneath. The "
                        "failure it exists to prevent is discovering at restore time that "
                        "the copy was silently corrupt."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="immutability",
        name="Immutability & hardening",
        blurb=(
            "What 'they can't delete the backups' actually means, "
            "mechanically: WORM enforcement, separated duties, and a "
            "hardware root of trust."
        ),
        limits="Retention Lock Governance or Compliance, per MTree",
        region_ids=["dd-vault"],
        options=[
            CatalogOption(
                id="imm-retlock",
                name="Retention Lock Compliance",
                summary="Filesystem WORM no admin, root, or vendor can override early.",
                details=L(
                    standard=(
                        "Retention Lock "
                        + term("Retention Lock", "makes files write-once-read-many until a per-file retention clock expires")
                        + ". The Governance "
                        "edition lets a privileged security officer intervene; "
                        "the Compliance edition — built for SEC 17a-4-class "
                        "regulation — removes even that: dual-authorization "
                        "setup, a hardened security-officer role, and no "
                        "override path for administrators or for Dell. In the "
                        "vault, Compliance mode is what turns 'a second copy' "
                        "into 'a copy that provably cannot be rewritten'."
                    ),
                    novice=(
                        "Retention Lock makes a file WORM, write once, read many: it can "
                        "be read but not changed or deleted until a timer set on that "
                        "file runs out. There are two editions. Governance lets a "
                        "specially privileged security officer step in. Compliance, built "
                        "for strict financial record-keeping rules of the SEC 17a-4 kind, "
                        "removes even that. Setting it up takes two people's approval, "
                        "the security officer's role is tightly protected, and there is "
                        "no way round the lock for administrators or for Dell. In the "
                        "vault, Compliance mode is what turns 'a second copy' into 'a "
                        "copy that provably cannot be rewritten'."
                    ),
                    expert=(
                        "Per-file WORM until the retention clock expires. Governance "
                        "allows security-officer intervention; Compliance (SEC 17a-4 "
                        "class) does not: dual-authorization setup, hardened "
                        "security-officer role, no override for admins or Dell. In the "
                        "vault it makes the copy provably unrewritable."
                    ),
                ),
            ),
            CatalogOption(
                id="imm-hardening",
                name="System hardening + root of trust",
                summary="Signed firmware, secure boot, dual authorization for destructive ops.",
                details=L(
                    standard=(
                        "The appliance itself is hardened: measured secure "
                        "boot on a hardware root of trust, signed DDOS "
                        "images, role separation between backup admin and "
                        "security officer, and dual authorization on "
                        "destructive operations like MTree deletion or "
                        "retention changes. The threat model is explicit — the "
                        "attacker *has* the admin password, because in real "
                        "incidents they usually do."
                    ),
                    novice=(
                        "The appliance itself is built to resist tampering. When it "
                        "starts, it checks each piece of its own software against a "
                        "trusted chip in the hardware, and it only runs DDOS software "
                        "that carries Dell's digital signature. The backup administrator "
                        "and the security officer are separate roles. Destructive "
                        "actions, such as deleting a section of the file system (an "
                        "MTree) or changing how long copies are kept, need two people to "
                        "approve. The design openly assumes the attacker already has the "
                        "administrator's password, because in real incidents they usually "
                        "do."
                    ),
                    expert=(
                        "Measured secure boot on a hardware root of trust, signed DDOS "
                        "images, backup-admin and security-officer role separation, dual "
                        "authorization for MTree deletion and retention changes. Threat "
                        "model: the attacker holds the admin password."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cyberrecovery",
        name="Cyber Recovery vault",
        blurb=(
            "The architecture around the second appliance: the vault "
            "environment, the automated air gap, and the runbooks that "
            "make recovery a rehearsal instead of an improvisation."
        ),
        limits="One vault serves many production sources",
        region_ids=["gap", "dd-vault", "recovery-host"],
        options=[
            CatalogOption(
                id="cr-software",
                name="PowerProtect Cyber Recovery software",
                summary="Automates the gap, the sync, the lock, and the recovery workflow.",
                details=L(
                    standard=(
                        "Cyber Recovery is the control plane inside the vault: "
                        "it opens the air gap on schedule, drives the "
                        "replication sync, applies Retention Lock to each "
                        "copy, triggers CyberSense analysis, and orchestrates "
                        "recovery workflows back toward production. It runs in "
                        "the vault and answers only to the vault — production "
                        "has no session, credential, or API path into it."
                    ),
                    novice=(
                        "Cyber Recovery is the software that runs the vault, the "
                        "locked-away second site. It opens the connection to the outside "
                        "on a timetable, runs the copying of new backups in, locks each "
                        "copy so it cannot be changed, starts the CyberSense check of the "
                        "copy, and guides the steps for bringing data back to the "
                        "everyday systems. It runs inside the vault and takes orders only "
                        "from inside the vault. The everyday systems, called production, "
                        "have no login, no password and no software route into it."
                    ),
                    expert=(
                        "The vault's control plane: opens the gap on schedule, drives the "
                        "sync, applies Retention Lock, triggers CyberSense, orchestrates "
                        "recovery. Runs in the vault; production has no session, "
                        "credential or API path to it."
                    ),
                ),
            ),
            CatalogOption(
                id="cr-airgap",
                name="Operational air gap",
                summary="A vault-owned link, closed by default, open minutes a day.",
                details=L(
                    standard=(
                        "The gap is an automated network control, not a person "
                        "with a patch cable: the replication link exists only "
                        "while the vault raises it, and dedupe keeps those "
                        "windows to minutes. 'Operational' distinguishes it "
                        "from a physical offline copy — it is connected briefly "
                        "and automatically, which is what makes daily vault "
                        "points practical without a nightly human ritual."
                    ),
                    novice=(
                        "An air gap is a deliberate break between the everyday systems "
                        "and the vault. Here it is not a person unplugging a cable. It is "
                        "an automatic network control. The link exists only while the "
                        "vault switches it on. Because only new, never-seen pieces of "
                        "data need to cross, the link is needed for just minutes. "
                        "'Operational' sets it apart from a copy kept physically offline, "
                        "such as a tape on a shelf. This one connects briefly and by "
                        "itself, which is what makes a fresh vault copy every day "
                        "practical without someone doing a manual job every night."
                    ),
                    expert=(
                        "An automated, vault-raised network control, not a patch cable; "
                        "dedupe keeps windows to minutes. 'Operational' as opposed to a "
                        "physical offline copy: brief automatic connection makes daily "
                        "vault points practical."
                    ),
                ),
            ),
            CatalogOption(
                id="cr-cleanroom",
                name="Clean-room recovery environment",
                summary="Isolated compute in the vault to validate before restoring.",
                details=L(
                    standard=(
                        "Recovery hosts inside the vault mount candidate "
                        "copies on an isolated network, boot the applications, "
                        "and prove the restore point is whole before anything "
                        "flows back to production. Incident-response reality "
                        "drives the design: after an attack, production "
                        "networks are crime scenes and possibly still hostile "
                        "— the first clean copy must come up somewhere the "
                        "attacker has never been."
                    ),
                    novice=(
                        "A clean room is a set of computers inside the vault, on a "
                        "network cut off from everything else. During a recovery the team "
                        "opens the candidate backup copies there, starts the "
                        "applications, and proves the copy is complete and working before "
                        "anything is sent back to the everyday systems. The reason comes "
                        "from real incidents. After an attack, the everyday network is a "
                        "crime scene and may still have the attacker in it. The first "
                        "clean copy has to be started somewhere the attacker has never "
                        "been."
                    ),
                    expert=(
                        "Isolated vault compute mounts candidate copies, boots the "
                        "applications and proves the restore point before anything "
                        "returns to production. Post-attack, production is a crime scene "
                        "and possibly still hostile."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="analytics",
        name="CyberSense analytics",
        blurb=(
            "The vault's intelligence: content-level machine learning that "
            "answers the only question that matters at 3 a.m. — which "
            "copy is clean?"
        ),
        limits="Scans inside the vault; verdict per restore point",
        region_ids=["cybersense"],
        options=[
            CatalogOption(
                id="cs-analytics",
                name="CyberSense integrity analytics",
                summary="200+ content signals — entropy, corruption, mass renames — per scan.",
                details=L(
                    standard=(
                        "CyberSense indexes the vaulted copies at the content "
                        "level and evaluates over 200 statistics against every "
                        "prior scan: entropy jumps that betray encryption, "
                        "malformed file internals, mass renames and "
                        "extensions, database page corruption. Machine-"
                        "learning models trained on ransomware families turn "
                        "the signals into a per-restore-point verdict with "
                        "what Dell and Index Engines state is up to 99.99% "
                        "confidence (their figure) — the difference between restoring data "
                        "and restoring the infection. The 2025 all-flash "
                        "platform runs these scans up to 2.8× faster."
                    ),
                    novice=(
                        "CyberSense reads the contents of the copies in the vault, not "
                        "just their names and sizes. Each time it scans, it works out "
                        "more than 200 measurements and compares them with every earlier "
                        "scan. It looks for data that has suddenly become random-looking, "
                        "which is what scrambling by ransomware causes (the measure of "
                        "that randomness is called entropy). It looks for files whose "
                        "insides are broken, for files renamed in bulk, and for damaged "
                        "pages in databases. Machine-learning models trained on known "
                        "families of ransomware turn those signs into a verdict on each "
                        "copy. Dell and Index Engines, the company behind the technology, "
                        "say the confidence is up to 99.99%; that is their figure. The "
                        "verdict is the difference between restoring your data and "
                        "restoring the infection. The 2025 all-flash model runs these "
                        "scans up to 2.8 times faster."
                    ),
                    expert=(
                        "Content-level indexing of vaulted copies, 200+ statistics "
                        "compared against every prior scan: entropy jumps, malformed "
                        "internals, mass renames, database page corruption. ML models "
                        "yield a per-restore-point verdict at up to 99.99% confidence "
                        "(Dell and Index Engines' figure). Up to 2.8× faster on "
                        "all-flash."
                    ),
                ),
            ),
            CatalogOption(
                id="cs-forensics",
                name="Post-attack forensics",
                summary="Which files, when, and how — the attack's shape from the copies.",
                details=L(
                    standard=(
                        "Because CyberSense keeps content statistics per scan "
                        "per copy, it can reconstruct an attack's timeline "
                        "after the fact: when corruption first appears, which "
                        "systems and files it touched, how it spread. That "
                        "feeds the incident response (what to restore, what to "
                        "quarantine) and the insurers' and regulators' "
                        "questions that follow every serious incident."
                    ),
                    novice=(
                        "CyberSense keeps its measurements for every scan of every copy. "
                        "So after an attack it can work backwards and rebuild the story: "
                        "when the damage first appeared, which systems and files it "
                        "touched, and how it spread. That tells the people handling the "
                        "incident what to restore and what to keep shut away. It also "
                        "answers the questions that insurers and regulators ask after "
                        "every serious incident."
                    ),
                    expert=(
                        "Per-scan, per-copy content statistics let it reconstruct the "
                        "timeline: first corruption, systems and files touched, spread. "
                        "Feeds restore and quarantine decisions and the insurers' and "
                        "regulators' questions."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="backup",
        name="Backup software",
        blurb=(
            "The orchestration layer that feeds the appliance. Dell's own "
            "PPDM leads, but Data Domain is deliberately promiscuous — "
            "most major backup products speak Boost."
        ),
        limits="PPDM, NetWorker, Avamar + broad third-party ecosystem",
        region_ids=["backup-server"],
        options=[
            CatalogOption(
                id="bk-ppdm",
                name="PowerProtect Data Manager (PPDM)",
                summary="Dell's modern orchestration: policies, SaaS option, Kubernetes-aware.",
                details=L(
                    standard=(
                        "PPDM is the current-generation backup control plane: "
                        "policy-driven protection for VMware, databases, "
                        "Kubernetes, and file workloads, streaming to Data "
                        "Domain via Boost, with Transparent Snapshots for "
                        "low-impact VM backup. It integrates directly with the "
                        "Cyber Recovery workflow, and its catalog is itself "
                        "protected — the twin's attack step shows why that "
                        "matters."
                    ),
                    novice=(
                        "PowerProtect Data Manager, or PPDM, is Dell's current software "
                        "for running backups. You set rules, and it backs up virtual "
                        "machines, databases, Kubernetes applications and file shares to "
                        "match, sending the data to Data Domain through DD Boost. A "
                        "feature called Transparent Snapshots backs up virtual machines "
                        "with little slowdown to them. PPDM connects directly to the "
                        "Cyber Recovery steps in the vault. Its catalog, the index of "
                        "what was backed up and where, is itself protected. The attack "
                        "step in this twin shows why that matters."
                    ),
                    expert=(
                        "Current-generation control plane: policy-driven protection for "
                        "VMware, databases, Kubernetes and file, via Boost, with "
                        "Transparent Snapshots. Integrates with Cyber Recovery; its "
                        "catalog is itself protected (see the attack step)."
                    ),
                ),
            ),
            CatalogOption(
                id="bk-ecosystem",
                name="Third-party ecosystem",
                summary="NetWorker, Commvault, Veeam, Veritas, Oracle RMAN — all land on DD.",
                details=L(
                    standard=(
                        "Data Domain's ecosystem is a deliberate moat: "
                        "long-standing Boost integrations for Dell NetWorker "
                        "and Avamar, plus Commvault, Veeam, Veritas "
                        "NetBackup, and native database tools. An organization "
                        "rarely has one backup product; the appliance and the "
                        "vault architecture work regardless, and CyberSense's "
                        "September 2025 update extended analytics to Commvault "
                        "client-direct Oracle backups."
                    ),
                    novice=(
                        "Many backup products can store their backups on Data Domain, and "
                        "Dell has made sure of that on purpose. There are long-standing "
                        "DD Boost connections for Dell's own NetWorker and Avamar, for "
                        "Commvault, Veeam and Veritas NetBackup from other companies, and "
                        "for the backup tools built into databases. An organisation "
                        "rarely has just one backup product. The appliance and the vault "
                        "work whichever ones it has. In September 2025 CyberSense's "
                        "checking was extended to cover Oracle database backups that "
                        "Commvault sends directly."
                    ),
                    expert=(
                        "Boost integrations for NetWorker, Avamar, Commvault, Veeam, "
                        "Veritas NetBackup and native database tools; the appliance and "
                        "vault work regardless of backup product. September 2025: "
                        "CyberSense extended to Commvault client-direct Oracle backups."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="replication",
        name="Replication & tiering",
        blurb=(
            "How copies travel: dedupe-aware replication between "
            "appliances, and cloud tiers for long-term retention."
        ),
        limits="Only unique segments cross any link",
        region_ids=["dd-prod", "gap", "dd-vault"],
        options=[
            CatalogOption(
                id="rep-mtree",
                name="MTree replication",
                summary="Dedupe-aware, encrypted replication — the vault's transport.",
                details=L(
                    standard=(
                        "MTree replication mirrors "
                        + term("MTree", "a logical partition of the filesystem")
                        + " between appliances, sending only segments "
                        "the destination lacks, encrypted in flight. It is the "
                        "transport under the air gap: because the wire carries "
                        "uniques, a nightly vault sync is minutes — and the "
                        "2025 all-flash generation doubles replication speed "
                        "again. The same mechanism serves ordinary DR "
                        "replication between sites."
                    ),
                    novice=(
                        "An MTree is a section of the appliance's file system. MTree "
                        "replication keeps a copy of one section on a second appliance. "
                        "It sends only the pieces the other side does not already have, "
                        "and it scrambles them on the way so nobody can read them in "
                        "transit. This is how copies travel across the air gap into the "
                        "vault. Because only new pieces cross, a nightly vault update "
                        "takes minutes, and the 2025 all-flash model doubles the copying "
                        "speed again. The same method is used for ordinary copying "
                        "between two sites in case one is lost."
                    ),
                    expert=(
                        "Mirrors an MTree between appliances, sending only missing "
                        "segments, encrypted in flight. The transport under the air gap: "
                        "nightly sync in minutes, 2× faster on the 2025 all-flash "
                        "generation. Also used for ordinary DR replication."
                    ),
                ),
            ),
            CatalogOption(
                id="rep-cloudtier",
                name="DD Cloud Tier",
                summary="Cold restore points age out to object storage, still deduped.",
                details=L(
                    standard=(
                        "Cloud Tier moves aged backup data to object storage "
                        "(AWS, Azure, ECS/ObjectScale) natively from DDOS, "
                        "still deduplicated and still restorable through the "
                        "same catalog. Long-term retention — the seven-year "
                        "compliance tail — stops competing with hot restore "
                        "points for appliance capacity. It complements the "
                        "vault; it does not replace it, because object-store "
                        "credentials live in production's world."
                    ),
                    novice=(
                        "Cloud Tier moves old backups out of the appliance to object "
                        "storage, a cheap kind of bulk storage run by cloud providers "
                        "such as AWS and Azure, or by Dell's own ECS and ObjectScale. The "
                        "data stays deduplicated and can still be restored through the "
                        "same index. That way, backups that must be kept for years, such "
                        "as the seven years some rules demand, stop taking up space "
                        "needed for recent copies that may have to be restored quickly. "
                        "It works alongside the vault and does not replace it. The "
                        "passwords for that cloud storage live among the everyday "
                        "systems, where an attacker could get them."
                    ),
                    expert=(
                        "Ages backup data to object storage (AWS, Azure, ECS/ObjectScale) "
                        "natively, still deduplicated and restorable from the same "
                        "catalog. Frees appliance capacity from the seven-year tail. "
                        "Complements the vault, never replaces it: the object-store "
                        "credentials live in production."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="integration",
        name="Estate integration",
        blurb=(
            "The appliances do not exist alone: primary storage arrays "
            "back up straight to them, and the twins in this repo meet "
            "here."
        ),
        limits="Native paths from PowerStore, PowerMax, and PowerScale",
        region_ids=["workload-vm", "workload-db"],
        options=[
            CatalogOption(
                id="int-storage",
                name="PowerStore / PowerMax direct backup",
                summary="Array snapshots stream to Data Domain without a media server.",
                details=L(
                    standard=(
                        "Dell's primary arrays integrate natively: PowerStore "
                        "and PowerMax can send snapshot-based backups directly "
                        "to Data Domain, no intermediate media server, "
                        "orchestrated by PPDM. For this repo, that closes a "
                        "loop: the PowerMax twin's cyber-resiliency vault use "
                        "case is, concretely, this twin's architecture with a "
                        "PowerMax on the left edge."
                    ),
                    novice=(
                        "PowerStore and PowerMax are Dell's main storage arrays, the "
                        "systems that applications use every day. They can send backups "
                        "made from their snapshots, saved point-in-time copies, straight "
                        "to Data Domain. No separate backup server is needed in between, "
                        "and PPDM directs the process. Within this repo that joins two "
                        "twins together. The PowerMax twin has a use case about a vault "
                        "for surviving cyber attacks. That use case is this twin's "
                        "design, with a PowerMax as the system on the left edge."
                    ),
                    expert=(
                        "PowerStore and PowerMax send snapshot-based backups directly to "
                        "Data Domain under PPDM, with no media server. The PowerMax "
                        "twin's cyber-resiliency vault use case is this architecture with "
                        "a PowerMax on the left edge."
                    ),
                ),
            ),
            CatalogOption(
                id="int-cloudiq",
                name="CloudIQ / AIOps observability",
                summary="Fleet health, capacity forecasts, and anomaly alerts for the estate.",
                details=L(
                    standard=(
                        "Data Domain fleets report into Dell's AIOps platform "
                        "(the CloudIQ twin): capacity forecasting says when "
                        "the appliance fills, anomaly detection flags unusual "
                        "backup behavior — a sudden dedupe-ratio collapse is a "
                        "classic early ransomware tell, since encrypted data "
                        "does not deduplicate. The observability twin and this "
                        "twin are watching the same estate from different "
                        "angles."
                    ),
                    novice=(
                        "Data Domain appliances report their health to CloudIQ, Dell's "
                        "monitoring service that uses machine learning to spot trouble "
                        "(this repo has a CloudIQ twin). It forecasts when an appliance "
                        "will fill up. It also flags backups that behave oddly. One "
                        "classic early sign of ransomware is the shrink ratio suddenly "
                        "collapsing, because scrambled data has no repeats left to "
                        "remove. The CloudIQ twin and this twin are watching the same "
                        "systems from two different sides."
                    ),
                    expert=(
                        "Fleets report into CloudIQ: capacity forecasting and anomaly "
                        "detection. A sudden dedupe-ratio collapse is a classic early "
                        "ransomware tell, since encrypted data does not deduplicate."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="services",
        name="Resilience services",
        blurb=(
            "The people part: vault design, rehearsals, and who answers "
            "the phone during the worst week of the company's life."
        ),
        limits="Design, residency, and incident retainers",
        region_ids=[],
        options=[
            CatalogOption(
                id="svc-design",
                name="Vault design & deployment services",
                summary="Sizing, isolation review, and runbook build for the vault.",
                details=L(
                    standard=(
                        "A vault is an architecture, not an SKU: what gets "
                        "vaulted and how often, how the gap is isolated at "
                        "the network layer, who holds the security-officer "
                        "role, what the recovery runbooks say. Dell's services "
                        "stand the vault up and — more important — rehearse "
                        "it, because the first full restore should never be "
                        "the real one."
                    ),
                    novice=(
                        "A vault is a design, not a product you order by part number. "
                        "Someone has to decide what goes into the vault and how often, "
                        "how the gap is kept shut at the network level, who holds the "
                        "security officer's role, and what the written recovery steps "
                        "say. Dell's services team builds the vault and, more "
                        "importantly, practises using it. The first full restore should "
                        "never be the real one."
                    ),
                    expert=(
                        "A vault is an architecture, not an SKU: scope and cadence, "
                        "network isolation of the gap, the security-officer role, the "
                        "runbooks. Dell's services stand it up and rehearse it."
                    ),
                ),
            ),
            CatalogOption(
                id="svc-response",
                name="Incident response & recovery retainer",
                summary="A practiced team on call for the recovery itself.",
                details=L(
                    standard=(
                        "When the attack lands, the in-house team is "
                        "firefighting identity, networks, and executives at "
                        "once. A retainer puts a practiced recovery team on "
                        "the vault side — reading CyberSense verdicts, running "
                        "the clean room, sequencing the restore — turning the "
                        "twin's final phase from heroics into procedure."
                    ),
                    novice=(
                        "When an attack hits, the organisation's own staff are fighting "
                        "several fires at once: stolen logins, broken networks and "
                        "anxious executives. A retainer is a standing agreement that puts "
                        "a practised recovery team on call. That team works on the vault "
                        "side. It reads the CyberSense verdicts, runs the clean room and "
                        "decides the order in which systems are restored. It turns the "
                        "last phase of this twin from heroics into procedure."
                    ),
                    expert=(
                        "A retained, practiced team on the vault side reads CyberSense "
                        "verdicts, runs the clean room and sequences the restore while "
                        "in-house staff handle identity, networks and executives."
                    ),
                ),
            ),
        ],
    ),
]
