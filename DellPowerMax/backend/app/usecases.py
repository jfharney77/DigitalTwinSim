"""Worked use cases: what a PowerMax array actually gets deployed for.

Each use case is a narrative plus a bill of materials whose category/option
ids must resolve against catalog.py (enforced in tests/test_catalog.py).
Written for a technically skilled reader new to enterprise storage.
"""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="mainframe-open-consolidation",
        title="Mainframe + open-systems consolidation",
        summary=(
            "One PowerMax 8500 serving both an IBM Z mainframe (FICON and "
            "zHyperLink) and a large open-systems estate, with the array-wide "
            "data reduction and SRDF replication that mission-critical work "
            "demands."
        ),
        narrative=[
            L(
                standard=(
                    "The workload: a data center running an IBM Z mainframe "
                    "alongside hundreds of open-systems hosts — databases, "
                    "application servers, VMware — today split across separate "
                    "storage platforms. The mainframe needs FICON connectivity and "
                    "the lowest possible read latency for its hottest data; the "
                    "open systems need Fibre Channel and NVMe at scale. The goal is "
                    "one array that does both, designed for six-nines availability, so a "
                    "single storage team and one replication strategy cover the "
                    "whole floor."
                ),
                novice=(
                    "The setting is a data centre that runs an IBM mainframe "
                    "next to hundreds of ordinary servers: databases, "
                    "application servers and virtual machines. Today the two "
                    "worlds keep their data on separate storage systems. The "
                    "mainframe has to be connected in its own way, called "
                    "FICON, and wants the fastest possible reads for its "
                    "busiest data. The ordinary servers need the usual storage "
                    "connections in large numbers. The aim is a single storage "
                    "system that serves both and is designed almost never to "
                    "be unavailable. One storage team and one plan for copying "
                    "data to a second site would then cover everything."
                ),
                expert=(
                    "An IBM Z mainframe and hundreds of open-systems hosts on "
                    "separate storage today. Mainframe: FICON and the lowest "
                    "read latency for hot data. Open: FC and NVMe at scale. "
                    "Goal: one six-nines array, one team, one replication "
                    "strategy."
                ),
            ),
            L(
                standard=(
                    "Why PowerMax fits: it is one of the few arrays designed for "
                    "mixed mainframe and open-systems I/O in the same box. FICON "
                    "and zHyperLink modules carry the mainframe; 32 Gb Fibre "
                    "Channel carries the open systems; global inline data reduction "
                    "(guaranteed 3:1 on mainframe, 5:1 on open) applies across all "
                    "of it. The scale-out node-pair design lets the array grow to "
                    "the combined load, and the dual redundant InfiniBand fabric "
                    "means any director reaches any drive with no single fabric to "
                    "lose. SRDF — the replication technology decades of mainframe "
                    "DR is built on — protects both host types with one mechanism."
                ),
                novice=(
                    "PowerMax is one of the few storage systems designed to "
                    "serve a mainframe and ordinary servers from the same "
                    "machine. Some of its plug-in cards connect the mainframe "
                    "and others connect the servers. Its space saving, where "
                    "repeated data is stored once and the rest is compressed, "
                    "applies to all of the data, with a guaranteed saving for "
                    "each kind. The system grows by adding pairs of "
                    "controllers until it can carry the two loads together. "
                    "Its doubled internal network means any controller can "
                    "reach any drive even if one network fails. And SRDF, the "
                    "copying technology that mainframe disaster recovery has "
                    "relied on for decades, protects both kinds of data in one "
                    "way."
                ),
                expert=(
                    "One of the few arrays built for mixed mainframe and open "
                    "I/O. FICON and zHyperLink modules for Z, 32 Gb FC for "
                    "open systems, global inline reduction across both "
                    "(guaranteed 3:1 and 5:1). Node pairs scale to the "
                    "combined load on the dual redundant fabric. SRDF protects "
                    "both host types."
                ),
            ),
            L(
                standard=(
                    "Day to day: storage is provisioned by service level rather "
                    "than by hand-placing data, so a storage group simply gets a "
                    "response-time target the all-NVMe pool holds automatically. "
                    "SRDF replicates the critical volumes to a second site; "
                    "SnapVX takes local restore points; and the cyber-resiliency "
                    "features keep secure, retention-locked snapshots an attacker "
                    "cannot delete. zHyperLink shortcuts the FICON path for the "
                    "mainframe's hottest synchronous reads, cutting their latency "
                    "by an order of magnitude."
                ),
                novice=(
                    "In daily use, nobody decides by hand where data should "
                    "sit. An administrator gives each group of volumes a "
                    "target for how quickly it should respond, and the system "
                    "keeps to it. The most important volumes are copied to a "
                    "second site. Snapshots, which are records of a volume at "
                    "one moment, provide points on site to go back to. Some of "
                    "those snapshots are locked so that an attacker cannot "
                    "delete them. For the data the mainframe reads most, a "
                    "direct fast link skips the usual route and makes those "
                    "reads about ten times quicker."
                ),
                expert=(
                    "Provisioning by service level. SRDF to a second site, "
                    "SnapVX for local restore points, secure retention-locked "
                    "snapshots. zHyperLink shortcuts FICON for the hottest "
                    "synchronous reads, an order of magnitude lower latency."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="array-family",
                option_id="family-8500",
                qty=1,
                rationale=(
                    "Mixed mainframe + large open-systems consolidation is "
                    "exactly the 8500's scale-out, dual-fabric brief."
                ),
            ),
            UseCaseItem(
                category_id="node-pairs",
                option_id="np-multi",
                qty=4,
                rationale=(
                    "Four node pairs give the directors, cache, and front-end "
                    "ports to carry both host types at once with headroom."
                ),
            ),
            UseCaseItem(
                category_id="cpu",
                option_id="cpu-high",
                qty=1,
                rationale=(
                    "High memory config: the fastest Xeons and largest cache "
                    "options for sustained low latency under mixed load."
                ),
            ),
            UseCaseItem(
                category_id="cache",
                option_id="cache-3584",
                qty=1,
                rationale=(
                    "Large cache per node pair keeps the working set resident "
                    "when many latency-critical workloads share the array."
                ),
            ),
            UseCaseItem(
                category_id="drives",
                option_id="drive-15_36tb-tlc",
                qty=48,
                rationale=(
                    "High-density TLC with full RAID 6 support; one DME's "
                    "worth as the starting capacity, growing a drive at a time."
                ),
            ),
            UseCaseItem(
                category_id="raid",
                option_id="raid-r6",
                qty=1,
                rationale=(
                    "Dual parity survives two concurrent failures — the right "
                    "posture with large drives and mission-critical data."
                ),
            ),
            UseCaseItem(
                category_id="front-end-io",
                option_id="fe-fc32",
                qty=8,
                rationale=(
                    "32 Gb FC carries the open-systems SAN and FICON for the "
                    "mainframe on the same module family; matched across nodes."
                ),
            ),
            UseCaseItem(
                category_id="front-end-io",
                option_id="fe-zhyperlink",
                qty=2,
                rationale=(
                    "zHyperLink shortcuts the FICON path for the mainframe's "
                    "hottest synchronous reads."
                ),
            ),
            UseCaseItem(
                category_id="software",
                option_id="sw-srdf",
                qty=1,
                rationale=(
                    "One replication technology — SRDF — protects both "
                    "mainframe and open-systems volumes to the DR site."
                ),
            ),
            UseCaseItem(
                category_id="software",
                option_id="sw-cyber",
                qty=1,
                rationale=(
                    "Secure snapshots and anomaly detection for a platform "
                    "hosting the organization's most critical data."
                ),
            ),
            UseCaseItem(
                category_id="management",
                option_id="mgmt-unisphere",
                qty=1,
                rationale=(
                    "One console and REST API for both host worlds — the "
                    "operational consolidation that pays for the project."
                ),
            ),
        ],
        outcomes=[
            Stat(label="Host worlds served", value="Mainframe + open systems"),
            Stat(label="Data reduction", value="3:1 MF · 5:1 open (guaranteed)"),
            Stat(label="Drive-failure tolerance", value="2 concurrent (RAID 6)"),
            Stat(label="DR", value="One SRDF strategy for both"),
        ],
    ),
    UseCase(
        id="mission-critical-metro",
        title="Mission-critical database with zero-RPO SRDF/Metro",
        summary=(
            "A PowerMax 2500 serving OLTP databases over 64 Gb FC, stretched "
            "active/active across two sites with SRDF/Metro so an entire site "
            "can fail with zero data loss and no host-side failover script."
        ),
        narrative=[
            L(
                standard=(
                    "The workload: a portfolio of latency-critical Oracle and SQL "
                    "Server databases behind a tier-1 application that the business "
                    "will not allow to lose data or go dark. Requirements: "
                    "consistent sub-millisecond writes, a zero recovery-point "
                    "objective (no committed transaction may be lost), and "
                    "transparent survival of losing a whole machine room."
                ),
                novice=(
                    "The setting is a group of databases behind an application "
                    "the business cannot allow to lose data or stop. The "
                    "demands are strict. Writes must be consistently fast, "
                    "each taking less than a thousandth of a second. No "
                    "transaction that has been confirmed may ever be lost, "
                    "which the industry calls a recovery point objective of "
                    "zero. And if an entire machine room is lost, the "
                    "application must carry on without anyone noticing."
                ),
                expert=(
                    "Latency-critical Oracle and SQL Server behind a tier-1 "
                    "application. Requirements: consistent sub-millisecond "
                    "writes, zero RPO, transparent survival of a machine-room "
                    "loss."
                ),
            ),
            L(
                standard=(
                    "Why PowerMax fits: the all-NVMe pool with large cache and "
                    "vault-to-flash protection gives the flat, predictable write "
                    "latency OLTP lives on, and 64 Gb Fibre Channel carries it to "
                    "the hosts. The zero-RPO requirement is met by SRDF/Metro — the "
                    "same database volumes exist active/active on a PowerMax at "
                    "each site, hosts see one volume with paths to both, and every "
                    "write commits at both arrays before it is acknowledged. Losing "
                    "an array, or an entire site, moves nothing but path traffic; "
                    "there is no failover script to test because there is no "
                    "failover. A witness is part of that zero-downtime design "
                    "and belongs in a third failure domain, apart from both "
                    "sites. A single node pair is already fully redundant "
                    "inside each site."
                ),
                novice=(
                    "PowerMax holds all its data on fast flash, answers from a "
                    "large working memory and protects that memory against "
                    "power cuts. Together these give the steady, quick writes "
                    "this kind of database depends on. The rule that nothing "
                    "may be lost is met by SRDF/Metro. The same database "
                    "volumes are live on a PowerMax at each of two sites. The "
                    "servers see one volume, with routes to both systems. "
                    "Every write is stored at both systems before the server "
                    "is told it is done. If a system or a whole site is lost, "
                    "the servers simply use the routes that remain. There is "
                    "no switch-over procedure to test, because nothing "
                    "switches over. To keep it that way when a site is lost, "
                    "a referee called a witness must sit in a third place "
                    "that the same disaster cannot reach. Inside each site, "
                    "one pair of controllers "
                    "already protects against a hardware failure."
                ),
                expert=(
                    "All-NVMe pool, large cache and vault-to-flash give flat "
                    "write latency over 64 Gb FC. Zero RPO from SRDF/Metro: "
                    "the volumes are active/active at both sites, hosts hold "
                    "paths to both, writes commit at both before "
                    "acknowledgement. Losing a site moves only path traffic. "
                    "That requires a witness in a third failure domain. "
                    "One node pair is already redundant within a site."
                ),
            ),
            L(
                standard=(
                    "Day to day: dev and test copies come from SnapVX — a linked "
                    "snapshot of a multi-terabyte production volume is a full-size, "
                    "writable clone in seconds that consumes only changed blocks, "
                    "so weekly refreshes stop costing a DBA weekend and a full copy "
                    "of capacity. Service-level provisioning holds each database's "
                    "response-time target automatically, and the whole lifecycle — "
                    "snapshot, clone, rescan — runs from Ansible next to the "
                    "application code."
                ),
                novice=(
                    "In daily use, developers and testers need copies of the "
                    "live databases. A snapshot attached to a second volume "
                    "gives a complete copy that can be written to, ready in "
                    "seconds, and it takes up space only for the data that is "
                    "later changed. The weekly refresh of test data no longer "
                    "costs a database administrator a weekend, or a whole "
                    "second set of storage. Each database is given a target "
                    "for how fast it should respond, and the system keeps to "
                    "it. The whole routine is run by automation scripts kept "
                    "beside the application's own code."
                ),
                expert=(
                    "Dev/test from linked SnapVX: a full-size writable clone "
                    "of a multi-terabyte volume in seconds, consuming only "
                    "changed blocks. Service levels hold each database's "
                    "target. Snapshot, clone and rescan run from Ansible "
                    "beside the application code."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="array-family",
                option_id="family-2500",
                qty=1,
                rationale=(
                    "A single-cabinet 2500 per site is right-sized for a "
                    "focused, latency-critical database estate."
                ),
            ),
            UseCaseItem(
                category_id="node-pairs",
                option_id="np-single",
                qty=1,
                rationale=(
                    "One node pair is fully redundant inside each site; "
                    "cross-site resilience comes from SRDF/Metro, not more "
                    "node pairs."
                ),
            ),
            UseCaseItem(
                category_id="cpu",
                option_id="cpu-high",
                qty=1,
                rationale="High memory config for sustained OLTP latency.",
            ),
            UseCaseItem(
                category_id="cache",
                option_id="cache-7680",
                qty=1,
                rationale=(
                    "Maximum cache keeps the hot working set in memory — the "
                    "core performance strategy for OLTP."
                ),
            ),
            UseCaseItem(
                category_id="drives",
                option_id="drive-3_84tb-tlc",
                qty=24,
                rationale=(
                    "Many mid-size drives over a few large ones: more drive "
                    "controllers sharing small-block database I/O, wider "
                    "rebuilds."
                ),
            ),
            UseCaseItem(
                category_id="raid",
                option_id="raid-r5",
                qty=1,
                rationale=(
                    "Single-parity efficiency with a fast distributed rebuild "
                    "suits the smaller, high-IOPS drives."
                ),
            ),
            UseCaseItem(
                category_id="fabric",
                option_id="fabric-direct",
                qty=1,
                rationale=(
                    "A single node pair uses the 2500's direct fabric link "
                    "between its two directors."
                ),
            ),
            UseCaseItem(
                category_id="front-end-io",
                option_id="fe-fc64",
                qty=4,
                rationale=(
                    "64 Gb FC in matching pairs across the directors — fabric "
                    "bandwidth stops being the variable in query latency."
                ),
            ),
            UseCaseItem(
                category_id="software",
                option_id="sw-srdf",
                qty=1,
                rationale=(
                    "SRDF/Metro is the zero-RPO, active/active mechanism at the "
                    "heart of this design."
                ),
            ),
            UseCaseItem(
                category_id="software",
                option_id="sw-metro-witness",
                qty=2,
                rationale=(
                    "Without a witness, losing the preferred site also stops "
                    "the surviving array. Two instances, each in a failure "
                    "domain apart from both sites."
                ),
            ),
            UseCaseItem(
                category_id="software",
                option_id="sw-snapvx",
                qty=1,
                rationale=(
                    "Linked SnapVX snapshots turn dev/test refreshes into "
                    "seconds-long, near-zero-capacity operations."
                ),
            ),
            UseCaseItem(
                category_id="software",
                option_id="sw-service-levels",
                qty=1,
                rationale=(
                    "Per-storage-group response-time targets held "
                    "automatically across the database portfolio."
                ),
            ),
            UseCaseItem(
                category_id="management",
                option_id="mgmt-automation",
                qty=1,
                rationale=(
                    "The snapshot → clone → rescan refresh pipeline lives in "
                    "Ansible beside the app."
                ),
            ),
        ],
        outcomes=[
            Stat(label="RPO", value="Zero (SRDF/Metro active/active)"),
            Stat(label="Site failure", value="Transparent — no failover script"),
            Stat(label="Dev/test refresh", value="Weekend → minutes (SnapVX)"),
            Stat(label="Write latency", value="Flat sub-ms · vault-protected"),
        ],
    ),
    UseCase(
        id="cyber-resiliency-vault",
        title="Cyber resiliency: capacity tier with an isolated vault",
        summary=(
            "A capacity-oriented PowerMax 8500 with dense 30.72 TB drives, secure "
            "immutable snapshots, and an isolated Cyber Recovery vault — a "
            "known-good restore point kept off the production network."
        ),
        narrative=[
            L(
                standard=(
                    "The workload: the consolidation target for a large "
                    "organization's primary data, plus a mandate — from "
                    "regulators and the board alike — to guarantee recovery from a "
                    "ransomware attack that has compromised the production "
                    "environment. Capacity is large and growing; the defining "
                    "requirement is not raw speed but a restore point an attacker "
                    "cannot reach or delete."
                ),
                novice=(
                    "The setting is a large organisation that wants one home "
                    "for its main data. It also has an instruction, from its "
                    "regulators and from its board, to guarantee that it can "
                    "recover from a ransomware attack that has taken over its "
                    "live systems. There is a great deal of data and it keeps "
                    "growing. What matters most here is not speed. It is "
                    "having a copy to restore from that an attacker cannot "
                    "reach and cannot delete."
                ),
                expert=(
                    "The consolidation target for primary data, with a "
                    "regulator and board mandate to guarantee recovery from "
                    "ransomware that has compromised production. Large, "
                    "growing capacity; the defining requirement is a restore "
                    "point an attacker cannot reach or delete."
                ),
            ),
            L(
                standard=(
                    "Why PowerMax fits: cyber resiliency is built into the "
                    "platform, not bolted on. Firmware is anchored in a hardware "
                    "root of trust; SnapVX can take secure snapshots that are "
                    "immutable and retention-locked, so even an administrator "
                    "credential cannot delete them within their window; and "
                    "PowerMaxOS analyzes the I/O stream for the entropy signature "
                    "of mass encryption. On the 8500 this extends to Cyber Recovery "
                    "for PowerMax — an isolated vault, delivered through Dell "
                    "Professional Services, holding a copy of critical data on an "
                    "air-gapped network segment. Dense 30.72 TB drives make the capacity "
                    "tier economical, and inline data reduction stretches it "
                    "further."
                ),
                novice=(
                    "Protection against attack is part of PowerMax itself. The "
                    "trust it places in its own built-in software starts from "
                    "a check anchored in the hardware. It can take snapshots "
                    "that are locked for a set time, and during that time not "
                    "even an administrator's password can delete them. It "
                    "watches the data being written for the tell-tale pattern "
                    "of everything being scrambled at once. On the larger "
                    "model there is also an isolated vault, set up by Dell's "
                    "services team, which holds a copy of the most important "
                    "data on a part of the network cut off from the rest. Very "
                    "large drives keep the cost of all this space down, and "
                    "the system's space saving stretches it further."
                ),
                expert=(
                    "Built in: hardware root of trust, immutable "
                    "retention-locked SnapVX snapshots that an administrator "
                    "credential cannot delete, I/O analysis for the entropy "
                    "signature of mass encryption. On the 8500, Cyber Recovery "
                    "for PowerMax: an isolated vault on an air-gapped segment, "
                    "via Dell Professional Services. Dense 30.72 TB drives and "
                    "inline reduction make the tier economical."
                ),
            ),
            L(
                standard=(
                    "Day to day: production data replicates into the vault on a "
                    "schedule through a link that is opened only for the copy and "
                    "closed again, so the vault is unreachable from production the "
                    "rest of the time. CloudIQ watches fleet health and capacity "
                    "and surfaces the anomaly alerts, and system-bay dispersion "
                    "lets the vault cabinet sit physically apart from the "
                    "production bays within the same site while still on the "
                    "fabric."
                ),
                novice=(
                    "In daily use, the live data is copied into the vault at "
                    "set times. The connection to the vault is opened only "
                    "while the copy is made and is then closed again. For the "
                    "rest of the time the vault cannot be reached from the "
                    "live systems at all. Dell's cloud service watches the "
                    "health of the systems and how full they are, and passes "
                    "on any warnings of unusual behaviour. The vault's cabinet "
                    "can stand apart from the live cabinets in the same "
                    "building and still be part of the same system."
                ),
                expert=(
                    "Scheduled replication into the vault over a link opened "
                    "only for the copy. CloudIQ carries fleet health, capacity "
                    "and anomaly alerts. Bay dispersion puts the vault cabinet "
                    "apart from production while staying on the fabric."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="array-family",
                option_id="family-8500",
                qty=1,
                rationale=(
                    "Cyber Recovery for PowerMax and system-bay dispersion are "
                    "8500 capabilities."
                ),
            ),
            UseCaseItem(
                category_id="node-pairs",
                option_id="np-multi",
                qty=2,
                rationale=(
                    "Two node pairs cover the consolidated capacity tier's "
                    "throughput without over-provisioning compute."
                ),
            ),
            UseCaseItem(
                category_id="cache",
                option_id="cache-1792",
                qty=1,
                rationale=(
                    "A capacity tier needs adequate, not maximal, cache — the "
                    "8500's mainstream size fits."
                ),
            ),
            UseCaseItem(
                category_id="drives",
                option_id="drive-30_72tb-qlc",
                qty=48,
                rationale=(
                    "Dense 30.72 TB drives make petabyte-scale capacity "
                    "economical; on the 8500 they are TLC, since Dell lists "
                    "QLC for the 2500 only."
                ),
            ),
            UseCaseItem(
                category_id="dme",
                option_id="dme-48",
                qty=1,
                rationale=(
                    "A full 48-slot DME of dense drives as the capacity "
                    "building block, growing on the fabric."
                ),
            ),
            UseCaseItem(
                category_id="raid",
                option_id="raid-r6",
                qty=1,
                rationale=(
                    "Dual parity is essential with 30 TB drives, where rebuild "
                    "windows are long."
                ),
            ),
            UseCaseItem(
                category_id="software",
                option_id="sw-cyber",
                qty=1,
                rationale=(
                    "Secure immutable snapshots and anomaly detection are the "
                    "point of the design."
                ),
            ),
            UseCaseItem(
                category_id="software",
                option_id="sw-snapvx",
                qty=1,
                rationale=(
                    "SnapVX is the snapshot engine the secure restore points "
                    "are built on."
                ),
            ),
            UseCaseItem(
                category_id="vault",
                option_id="vault-modules",
                qty=1,
                rationale=(
                    "Vault-to-flash guarantees cache survives power loss — the "
                    "baseline durability under the cyber story."
                ),
            ),
            UseCaseItem(
                category_id="management",
                option_id="mgmt-cloudiq",
                qty=1,
                rationale=(
                    "CloudIQ surfaces the anomaly alerts and capacity trend "
                    "for the growing tier."
                ),
            ),
            UseCaseItem(
                category_id="cabinet",
                option_id="cab-dispersion",
                qty=1,
                rationale=(
                    "Dispersion lets the vault cabinet sit apart from "
                    "production bays while staying on the fabric."
                ),
            ),
        ],
        outcomes=[
            Stat(label="Restore point", value="Immutable · retention-locked"),
            Stat(label="Vault", value="Isolated / air-gapped (Cyber Recovery)"),
            Stat(label="Capacity economics", value="30.72 TB drives + inline reduction"),
            Stat(label="Failure tolerance", value="2 drives (RAID 6)"),
        ],
    ),
]
