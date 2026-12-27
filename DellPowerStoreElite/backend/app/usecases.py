"""Use-case build sheets for the PowerStore Elite twin.

Each use case is a concrete estate story assembled from catalog options —
category and option ids must resolve against catalog.py (enforced in
tests/test_catalog.py). Narratives are written for a technically skilled
reader new to storage; capacities and timings are illustrative.
"""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="hospital-modernization",
        title="A hospital modernizes without a maintenance window",
        summary=(
            "A regional hospital replaces the performance tier under its "
            "electronic health records without scheduling a single minute "
            "of downtime — the twin's trace as a purchase order."
        ),
        narrative=[
            L(
                standard=(
                    "The hospital's PowerStore 5000T holds the electronic health "
                    "record database, imaging metadata, and the VM farm behind "
                    "registration and pharmacy. It is at 87% capacity and two "
                    "generations old — but an EHR system has no good weekend "
                    "for a migration, because the emergency department does not "
                    "close. Every refresh plan the team drafted began with a "
                    "risk-review meeting about the cutover window."
                ),
                novice=(
                    "The hospital's present storage system, a PowerStore 5000T, "
                    "holds its electronic patient records, the index to its "
                    "medical images, and the virtual machines behind patient "
                    "registration and the pharmacy. It is 87% full and two "
                    "generations old. But there is never a good weekend to move "
                    "patient records to a new system, because the emergency "
                    "department never closes. Every plan the team wrote for "
                    "replacing it began with a meeting about the risks of the "
                    "hours when things would be switched over."
                ),
                expert=(
                    "A PowerStore 5000T under the EHR database, imaging metadata "
                    "and the VM farm for registration and pharmacy: 87% full, two "
                    "generations old, and no acceptable cutover window because "
                    "the emergency department does not close."
                ),
            ),
            L(
                standard=(
                    "The Elite path deletes the window instead of arguing about "
                    "it. A new PowerStore 5500 racks in below the existing "
                    "array, joins its cluster live, and drains the volumes "
                    "over the cluster network while clinicians keep charting. "
                    "Cutover is a multipathing event no application notices. "
                    "The old 5000T stays in the cluster as the snapshot-retention "
                    "and test tier — a lighter job on hardware the hospital "
                    "already owns and trusts. Off-site replication still goes to "
                    "a separate cluster, as it must."
                ),
                novice=(
                    "With the Elite there is no switch-over period to argue "
                    "about. A new PowerStore 5500 is fitted into the rack below "
                    "the existing system and joins its cluster while everything "
                    "stays running. The volumes are moved across to it over the "
                    "cluster network while doctors and nurses keep updating "
                    "records. The moment of switching is handled by the computers "
                    "changing which route they use to reach their data, and no "
                    "application notices. The old 5000T stays in the cluster, "
                    "holding older saved copies and serving tests. That is "
                    "lighter work, on equipment the hospital already owns and "
                    "trusts. Copies kept at another site still go to a separate "
                    "cluster, as they have to."
                ),
                expert=(
                    "A PowerStore 5500 racks in below, joins the cluster live and "
                    "drains the volumes over the cluster network; cutover is a "
                    "multipathing event. The 5000T stays as the "
                    "snapshot-retention and test tier. Off-site replication still "
                    "targets a separate cluster."
                ),
            ),
            L(
                standard=(
                    "The numbers the CIO reports upward: reads up to 70% "
                    "faster by Dell's own test figure, which a metadata-heavy "
                    "EHR profile is well placed to approach; six years "
                    "of imaging growth absorbed by the 6:1-guaranteed E3 pool, "
                    "and a modernization whose total service interruption was "
                    "zero seconds."
                ),
                novice=(
                    "These are the figures the head of IT reports to the "
                    "hospital's management. Reads are up to 70% faster by Dell's "
                    "own test, and patient records, which depend heavily on "
                    "looking up where data is, are the kind of work most likely "
                    "to come close to that. Six years' growth in medical images "
                    "fits in the new drives with their guaranteed six-to-one "
                    "shrinking of data. And the total time that service was "
                    "interrupted during the whole replacement was zero seconds."
                ),
                expert=(
                    "Reported upward: reads up to 70% faster by Dell's test "
                    "figure, which a metadata-heavy EHR profile is well placed to "
                    "approach; six years of imaging growth in the 6:1-guaranteed "
                    "E3 pool; zero seconds of service interruption."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="model", option_id="elite-5500", qty=1,
                rationale=(
                    "The midrange model matches the 5000T-class array it "
                    "relieves — like for like, two generations up."
                ),
            ),
            UseCaseItem(
                category_id="modernization", option_id="mixed-gen-cluster", qty=1,
                rationale=(
                    "The whole point: join, rebalance and cut over with the "
                    "EHR online throughout."
                ),
            ),
            UseCaseItem(
                category_id="modernization", option_id="repurpose", qty=1,
                rationale=(
                    "The old 5000T becomes the snapshot and test tier "
                    "instead of a decommissioning line item."
                ),
            ),
            UseCaseItem(
                category_id="drives", option_id="e3-tlc", qty=24,
                rationale=(
                    "TLC endurance for a write-heavy transactional EHR "
                    "database."
                ),
            ),
            UseCaseItem(
                category_id="memory", option_id="metadata-acceleration", qty=1,
                rationale=(
                    "EHR reads are metadata-bound, which is the workload "
                    "Dell's 70%-faster-reads claim describes."
                ),
            ),
            UseCaseItem(
                category_id="resilience", option_id="cyber-detect", qty=1,
                rationale=(
                    "Healthcare is ransomware's favorite target; byte-level "
                    "snapshot scanning names the last clean copy."
                ),
            ),
        ],
        outcomes=[
            Stat(label="Cutover downtime", value="0 seconds"),
            Stat(label="Reads", value="Up to 70% faster (Dell claim)"),
            Stat(label="Old array's fate", value="Snapshot & test tier"),
        ],
    ),
    UseCase(
        id="consolidation-3u",
        title="Nine arrays become one 3U appliance",
        summary=(
            "A manufacturer collapses a sprawl of aging midrange arrays "
            "into a single PowerStore 9500 — 5.8 PB effective in three rack "
            "units, serving block, file, VMs and containers at once."
        ),
        narrative=[
            L(
                standard=(
                    "Fifteen years of plant acquisitions left the manufacturer "
                    "with nine midrange arrays from three vendors across two "
                    "rooms — each with its own management tool, support "
                    "contract, spares shelf and administrator muscle memory. "
                    "The estate's real workload would fit comfortably in one "
                    "modern box; the sprawl exists because migrating off any "
                    "single array was never worth the outage."
                ),
                novice=(
                    "Over fifteen years the manufacturer bought other factories, "
                    "and each purchase brought its own storage. It now has nine "
                    "mid-sized storage systems from three makers in two rooms. "
                    "Each has its own management program, its own support "
                    "contract, its own shelf of spare parts, and staff who know "
                    "its particular ways. All the real work would fit easily in "
                    "one modern system. The clutter remains because moving off "
                    "any one of the nine never seemed worth the shutdown it would "
                    "need."
                ),
                expert=(
                    "Nine midrange arrays from three vendors across two rooms, "
                    "each with its own tooling, contract, spares and habits. The "
                    "workload fits one modern box; the sprawl persists because no "
                    "single migration was worth its outage."
                ),
            ),
            L(
                standard=(
                    "One PowerStore 9500 takes the whole estate: block LUNs for the "
                    "ERP database, NFS and SMB shares for engineering, vVols "
                    "for the VMware farm, and container volumes for the new "
                    "MES services — four workload classes that historically "
                    "justified four separate purchases. Forty QLC E3 drives "
                    "behind the 6:1 guarantee present Dell's 5.8 PB effective, which "
                    "swallows the nine arrays' combined contents with room for "
                    "a decade of growth."
                ),
                novice=(
                    "A single PowerStore 9500 takes over all of it. It provides "
                    "raw disk volumes for the company's main business database, "
                    "shared folders for the engineers, storage for the virtual "
                    "machines, and storage for the new factory software that runs "
                    "in containers. In the past those four kinds of work would "
                    "each have been a reason to buy a separate system. Forty QLC "
                    "drives, counted with the guaranteed six-to-one shrinking of "
                    "data, give Dell's figure of 5.8 PB of effective space. That "
                    "holds everything from the nine old systems, with room for "
                    "ten years of growth."
                ),
                expert=(
                    "One PowerStore 9500 serves block LUNs for ERP, NFS and SMB "
                    "for engineering, vVols for VMware and container volumes for "
                    "MES. Forty QLC E3 drives behind the 6:1 guarantee present "
                    "Dell's 5.8 PB effective: the nine arrays' contents plus a "
                    "decade of growth."
                ),
            ),
            L(
                standard=(
                    "The consolidation itself is nine small migrations rather "
                    "than one giant one — and the two arrays that were "
                    "PowerStores join the Elite's cluster and drain live, their "
                    "hosts given paths to the Elite first and no outage taken. Dynamic core allocation keeps the "
                    "ERP's latency flat while the file and container loads "
                    "come aboard; the 40-port front end means no workload "
                    "queues behind another for connectivity."
                ),
                novice=(
                    "The work is done as nine small moves, not one enormous one. "
                    "Two of the nine old systems were PowerStores. Those join the "
                    "Elite's cluster and are emptied while still in use. The "
                    "computers that use them are first given routes to the Elite, "
                    "so nothing has to be shut down. While the shared folders and "
                    "container storage are being brought across, the Elite shifts "
                    "processor cores to where they are needed, and the business "
                    "database stays as responsive as before. With 40 network "
                    "ports, no kind of work has to wait behind another for a "
                    "connection."
                ),
                expert=(
                    "Nine small migrations. The two existing PowerStores join the "
                    "Elite's cluster and drain live, hosts pathed to the Elite "
                    "first. Dynamic core allocation holds ERP latency while file "
                    "and container loads arrive; 40 front-end ports avoid "
                    "contention for connectivity."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="model", option_id="elite-9500", qty=1,
                rationale=(
                    "Nine arrays' worth of mixed workloads need the top "
                    "model's cores, memory and port count."
                ),
            ),
            UseCaseItem(
                category_id="drives", option_id="e3-qlc", qty=40,
                rationale=(
                    "Capacity-first economics: a full QLC bay behind 6:1 "
                    "reaches the 5.8 PB-effective headline."
                ),
            ),
            UseCaseItem(
                category_id="reduction", option_id="drr-guarantee", qty=1,
                rationale=(
                    "The guarantee is what makes sizing nine estates into "
                    "one bay a contract instead of a hope."
                ),
            ),
            UseCaseItem(
                category_id="frontend", option_id="fc64", qty=16,
                rationale="The ERP SAN keeps its Fibre Channel personality.",
            ),
            UseCaseItem(
                category_id="frontend", option_id="eth100", qty=16,
                rationale=(
                    "File, NVMe/TCP and container traffic ride 100 GbE "
                    "beside the FC estate."
                ),
            ),
            UseCaseItem(
                category_id="processors", option_id="dynamic-cores", qty=1,
                rationale=(
                    "Four workload classes on one box only works if cores "
                    "follow the load automatically."
                ),
            ),
            UseCaseItem(
                category_id="modernization", option_id="mixed-gen-cluster", qty=1,
                rationale=(
                    "The two existing PowerStores join and drain live "
                    "rather than being migrated by hand."
                ),
            ),
        ],
        outcomes=[
            Stat(label="Footprint", value="9 arrays · 2 rooms → 1× 3U"),
            Stat(label="Effective capacity", value="5.8 PB in one appliance"),
            Stat(label="Workloads", value="Block · file · vVols · containers"),
        ],
    ),
    UseCase(
        id="rolling-refresh",
        title="The estate that never gets migrated again",
        summary=(
            "A SaaS company adopts Elite for the architecture, not the "
            "speed: controller swaps and cluster joins turn every future "
            "refresh into a background task, permanently."
        ),
        narrative=[
            L(
                standard=(
                    "The platform team runs customer databases on storage that "
                    "must grow every quarter and get faster every second year — "
                    "and their postmortem archive says every past storage "
                    "migration slipped its window and paged someone at 3 a.m. "
                    "Their buying criterion this cycle was blunt: whatever we "
                    "buy, we are never doing a data migration again."
                ),
                novice=(
                    "A team at a software company keeps its customers' databases "
                    "on storage that has to get bigger every three months and "
                    "faster every two years. Their records of past incidents show "
                    "that every time they moved data to new storage, the work "
                    "overran its planned hours and someone was woken at 3 a.m. So "
                    "this time they had one blunt requirement: whatever they "
                    "bought, they would never move data from one system to "
                    "another again."
                ),
                expert=(
                    "Customer databases on storage that grows quarterly and must "
                    "speed up every second year, with a postmortem archive of "
                    "migrations that slipped and paged at 3 a.m. The criterion: "
                    "never do a data migration again."
                ),
            ),
            L(
                standard=(
                    "Elite's modular architecture is the answer to that "
                    "criterion rather than to a benchmark. Capacity refresh: "
                    "new E3 drives slot into the live bay. Performance "
                    "refresh: next-generation controllers swap into the same "
                    "chassis, keeping the drives and the data in place. "
                    "Platform refresh: the next Elite generation joins the "
                    "cluster over the cluster network and volumes rebalance "
                    "to it live — the same sequence this twin's trace plays, "
                    "repeated on whatever hardware 2028 ships."
                ),
                novice=(
                    "The Elite's design in replaceable parts answers that "
                    "requirement, which is a different thing from winning a speed "
                    "test. When more space is needed, new drives are pushed into "
                    "the bay while the system runs. When more speed is needed, "
                    "the next generation of controllers is swapped into the same "
                    "case, and the drives and data stay where they are. When a "
                    "whole new generation arrives, it joins the cluster and the "
                    "volumes move across to it while still in use. That last one "
                    "is the sequence this twin's trace plays, repeated on "
                    "whatever hardware comes out in 2028."
                ),
                expert=(
                    "Capacity refresh: E3 drives into the live bay. Performance "
                    "refresh: next-generation controllers into the same chassis, "
                    "data in place. Platform refresh: the next Elite joins the "
                    "cluster and volumes rebalance live, the trace's sequence "
                    "replayed."
                ),
            ),
            L(
                standard=(
                    "The prior-generation array from this cycle's refresh "
                    "stays in the cluster serving the staging environment — "
                    "the team's rule is that hardware leaves the rack when it "
                    "dies, not when marketing renames its successor. Autonomous "
                    "balancing plus AIOps telemetry means the quarterly growth "
                    "is absorbed by the array's own placement decisions, and "
                    "the 3 a.m. migration page has no failure mode left to "
                    "fire on."
                ),
                novice=(
                    "The older system replaced in this round stays in the "
                    "cluster, where it now serves the environment used to try out "
                    "changes before they go live. The team's rule is that "
                    "equipment leaves the rack when it stops working, not when a "
                    "newer model is announced. The system decides for itself "
                    "where to place data as it grows each quarter, and it reports "
                    "its readings to Dell's monitoring service. With no data move "
                    "left to go wrong, there is nothing left to wake anyone at 3 "
                    "a.m."
                ),
                expert=(
                    "This cycle's prior-generation array stays in the cluster for "
                    "staging; hardware leaves the rack when it dies. Autonomous "
                    "balancing plus AIOps telemetry absorb quarterly growth, and "
                    "the migration page has no failure mode left."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="model", option_id="elite-1500", qty=2,
                rationale=(
                    "Two smaller appliances in one cluster beat one big "
                    "one when the goal is rolling, incremental refresh."
                ),
            ),
            UseCaseItem(
                category_id="modernization", option_id="controller-swap", qty=1,
                rationale=(
                    "The two-year performance refresh becomes a canister "
                    "swap, not an array replacement."
                ),
            ),
            UseCaseItem(
                category_id="modernization", option_id="mixed-gen-cluster", qty=1,
                rationale=(
                    "The generational refresh becomes a cluster join — "
                    "this trace, replayed every cycle."
                ),
            ),
            UseCaseItem(
                category_id="interconnect", option_id="cluster-network", qty=1,
                rationale=(
                    "Every future rebalance rides the cluster network "
                    "between appliances, in the background."
                ),
            ),
            UseCaseItem(
                category_id="autonomous", option_id="ai-balancing", qty=1,
                rationale=(
                    "Quarterly growth is placed by the cluster itself, not "
                    "by a change ticket."
                ),
            ),
            UseCaseItem(
                category_id="autonomous", option_id="aiops", qty=1,
                rationale=(
                    "Fleet telemetry gives the team forecasts instead of "
                    "surprises."
                ),
            ),
        ],
        outcomes=[
            Stat(label="Future migrations planned", value="0"),
            Stat(label="Refresh unit", value="Drive · controller · appliance"),
            Stat(label="3 a.m. pages", value="Retired with the forklift"),
        ],
    ),
]
