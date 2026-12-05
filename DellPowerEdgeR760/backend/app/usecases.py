"""Worked use cases: real deployments an R760 gets bought for.

Each ``UseCase`` tells the story for a technically skilled reader new to
the product, then grounds it in an actual bill of materials — every config
line references a real ``category_id``/``option_id`` pair from catalog.py
(enforced by tests/test_catalog.py).
"""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

VIRTUALIZATION = UseCase(
    id="virtualization",
    title="Virtualization consolidation host",
    summary=(
        "Three racks of aging single-purpose servers become a three-node "
        "cluster of R760s running a hypervisor — the single most common "
        "job this machine is bought for."
    ),
    narrative=[
        (
            L(
                standard=(
                    "The scenario: a mid-size company has forty-odd physical "
                    "servers, most under 10% CPU utilization, each with its own "
                    "power feeds, warranty, and failure modes. The fix is the "
                    "standard one — virtualize. Each R760 in a small cluster runs "
                    "a hypervisor (VMware ESXi, Proxmox, or Hyper-V) and hosts "
                    "dozens of those machines as virtual machines. What the "
                    "hypervisor actually sells is cores and memory, which drives "
                    "every line of the configuration below: two 32-core Gold "
                    "processors give 64 cores/128 threads per node, and 1 TB of "
                    "DDR5 across all 16 channels-worth of slots keeps VM density "
                    "memory-bound rather than bandwidth-bound."
                ),
                novice=(
                    "Picture a medium-sized company with forty or so physical "
                    "servers. Most of them use less than a tenth of their "
                    "processing power. Each one has its own power "
                    "connections, its own warranty and its own ways of "
                    "breaking. The usual cure is to virtualize. A small group "
                    "of R760s, called a cluster, each runs a program called a "
                    "hypervisor (VMware ESXi, Proxmox and Hyper-V are three) "
                    "that lets one physical server act as dozens of separate "
                    "ones, known as virtual machines. The old servers become "
                    "virtual machines. What a hypervisor really hands out is "
                    "processor cores and memory, and that explains every line "
                    "of the parts list below. Two 32-core Gold processors "
                    "give each server 64 cores, which the software sees as "
                    "128. And 1 TB of memory, spread over all sixteen of the "
                    "memory pathways, means the number of virtual machines a "
                    "server can hold is set by how much memory it has, and "
                    "not by how fast data can move in and out of that memory."
                ),
                expert=(
                    "Forty-odd physical servers, mostly under 10% "
                    "utilization, consolidated onto a small cluster of R760s "
                    "running ESXi, Proxmox or Hyper-V. The hypervisor sells "
                    "cores and memory: two 32-core Golds give 64 cores / 128 "
                    "threads per node, and 1 TB of DDR5 across all 16 "
                    "channels keeps density memory-bound, not "
                    "bandwidth-bound."
                ),
            )
        ),
        (
            L(
                standard=(
                    "Storage is the part that has changed since the last refresh "
                    "cycle: instead of a separate SAN, the 24 front NVMe bays in "
                    "each node pool into a software-defined datastore (vSAN-style) "
                    "spanning the cluster. That is why the config carries the "
                    "HBA355i pass-through adapter rather than a PERC RAID card — "
                    "the storage layer wants raw drives it can watch and rebuild "
                    "itself; a RAID controller in the path would hide exactly the "
                    "drive state it needs. The hypervisor itself boots from the "
                    "BOSS-N1 mirror at the rear, so all 24 bays stay in the "
                    "datastore, and losing a boot stick is a hot-swap, not an "
                    "outage."
                ),
                novice=(
                    "Storage is the part that has changed since companies "
                    "last replaced their servers. It used to live in a "
                    "separate storage system reached over its own network (a "
                    "SAN). Now the 24 fast NVMe drives in the front of each "
                    "server are pooled by software into one shared store that "
                    "spans the whole cluster, in the style of VMware's vSAN. "
                    "That explains an odd-looking choice in the parts list: a "
                    "plain pass-through adapter, the HBA355i, where you might "
                    "expect a PERC RAID card. The storage software wants to "
                    "see each drive directly, so it can watch its health and "
                    "rebuild data itself. A RAID controller in between would "
                    "hide exactly what it needs to see. The hypervisor starts "
                    "from the BOSS-N1, the pair of mirrored drives at the "
                    "back. So all 24 front slots stay in the shared store, "
                    "and if one of the two start-up drives fails it is "
                    "swapped while the server runs, with no outage."
                ),
                expert=(
                    "No separate SAN: each node's 24 front NVMe bays pool "
                    "into a vSAN-style software-defined datastore. Hence the "
                    "HBA355i pass-through, not a PERC; the storage layer "
                    "needs raw drive state. The hypervisor boots from the "
                    "BOSS-N1 mirror, so all 24 bays stay in the datastore and "
                    "a boot-stick loss is a hot-swap."
                ),
            )
        ),
        (
            L(
                standard=(
                    "Day-to-day, the cluster runs itself and iDRAC9 Enterprise is "
                    "how humans touch the hardware. New node? Mount the installer "
                    "ISO over virtual media from a desk and never visit the rack. "
                    "Failed DIMM at 2 a.m.? iDRAC already emailed the exact slot "
                    "number, VMs migrated off automatically, and the part swap "
                    "happens during business hours. The dual 25 GbE ports carry "
                    "VM, storage, and live-migration traffic bonded across two "
                    "top-of-rack switches; the 1400 W PSUs run 1+1 from separate "
                    "power feeds, so a failed feed — like a failed fan, drive, or "
                    "PSU — is an event in a log, not an incident."
                ),
                novice=(
                    "From day to day the cluster looks after itself, and "
                    "people deal with the hardware through iDRAC9 Enterprise, "
                    "the management computer inside each server. Adding a new "
                    "server? Attach the installer disc image over the network "
                    "from your desk, and never go to the rack. A memory "
                    "module fails at two in the morning? iDRAC has already "
                    "emailed the exact slot number, the virtual machines have "
                    "moved to other servers on their own, and someone "
                    "replaces the module during working hours. The two "
                    "25-gigabit network ports work as a pair, connected to "
                    "two different switches at the top of the rack, and carry "
                    "all the traffic. The two 1400 watt power supplies are "
                    "each fed from a separate power source, and either can "
                    "run the server alone. So when a power source fails, or a "
                    "fan, a drive or a power supply, it shows up as a line in "
                    "a log. It does not become an emergency."
                ),
                expert=(
                    "iDRAC9 Enterprise is the human interface: installer ISO "
                    "over virtual media, a failed DIMM reported by slot with "
                    "VMs already migrated. Dual 25 GbE bonded across two "
                    "top-of-rack switches carries VM, storage and "
                    "live-migration traffic; 1400 W PSUs run 1+1 on separate "
                    "feeds, so a failed feed, fan, drive or PSU is a log "
                    "event."
                ),
            )
        ),
    ],
    config=[
        UseCaseItem(
            category_id="processors", option_id="xeon-gold-6430", qty=2,
            rationale=(
                "64 cores/128 threads per node — VM density comes from "
                "core count, and Gold is the price/core sweet spot."
            ),
        ),
        UseCaseItem(
            category_id="memory", option_id="rdimm-32gb", qty=32,
            rationale=(
                "1 TB per node with every channel populated; hypervisor "
                "hosts run out of RAM long before they run out of CPU."
            ),
        ),
        UseCaseItem(
            category_id="storage-chassis", option_id="bay-24x25", qty=1,
            rationale="Maximum NVMe bays to feed the shared datastore.",
        ),
        UseCaseItem(
            category_id="drives", option_id="nvme-u2-gen4", qty=12,
            rationale=(
                "Half-populated to start; software-defined storage grows "
                "by hot-adding drives, not by forklift."
            ),
        ),
        UseCaseItem(
            category_id="raid", option_id="hba355i", qty=1,
            rationale=(
                "Pass-through, not RAID: the storage layer does its own "
                "redundancy and needs to see raw drives."
            ),
        ),
        UseCaseItem(
            category_id="boot", option_id="boss-n1", qty=1,
            rationale="Mirrored hypervisor boot without spending data bays.",
        ),
        UseCaseItem(
            category_id="network", option_id="ocp-broadcom-25gbe", qty=1,
            rationale=(
                "2× 25 GbE bonded across two switches carries VM, "
                "storage, and migration traffic."
            ),
        ),
        UseCaseItem(
            category_id="power", option_id="psu-1400w", qty=2,
            rationale="1+1 redundant with headroom for full drive growth.",
        ),
        UseCaseItem(
            category_id="management", option_id="idrac-enterprise", qty=1,
            rationale=(
                "Remote console + virtual media: nodes are installed and "
                "serviced without a datacenter visit."
            ),
        ),
        UseCaseItem(
            category_id="rack", option_id="readyrails", qty=1,
            rationale="Slide-out service for fans and DIMMs while running.",
        ),
    ],
    outcomes=[
        Stat(label="Consolidation", value="~40 legacy servers → 3 nodes"),
        Stat(label="Per-node capacity", value="64 cores · 1 TB RAM"),
        Stat(label="Storage", value="Shared NVMe datastore, no SAN"),
        Stat(label="Hardware touch", value="Remote via iDRAC; parts hot-swap"),
    ],
)

AI_INFERENCE = UseCase(
    id="ai-inference",
    title="AI inference node",
    summary=(
        "Two L40S GPUs turn the same 2U chassis into an on-prem inference "
        "box — serving LLM and vision models where the data already lives."
    ),
    narrative=[
        (
            L(
                standard=(
                    "The scenario: a team wants to run language-model and vision "
                    "inference against internal data that cannot leave the "
                    "building. Training happens elsewhere (cloud, or a dedicated "
                    "GPU chassis); what's needed on-prem is steady, private "
                    "serving capacity. Two double-wide NVIDIA L40S cards — 96 GB "
                    "of GPU memory combined — sit on the R760's risers and handle "
                    "mid-size LLMs and high-volume embedding or vision loads. The "
                    "CPUs matter less here: a pair of 12-core Silvers feeds the "
                    "GPUs, tokenizes requests, and runs the serving stack, and "
                    "spending the budget on the accelerators instead is the point."
                ),
                novice=(
                    "A team wants to use artificial-intelligence models, for "
                    "language and for images, on company data that is not "
                    "allowed to leave the building. Teaching a model "
                    "(training) is done somewhere else, in the cloud or on a "
                    "machine built for it. What is needed here is a steady, "
                    "private place to run finished models and answer "
                    "requests, which is called inference. Two NVIDIA L40S "
                    "graphics cards go in the R760's riser slots. Each is "
                    "twice the width of a normal card, and together they have "
                    "96 GB of memory. That is enough for medium-sized "
                    "language models and for large volumes of image work or "
                    "of embedding, which turns text into numbers a computer "
                    "can search. The processors matter less in this server. A "
                    "pair of 12-core Silver chips passes work to the graphics "
                    "cards, prepares incoming requests and runs the serving "
                    "software. Spending the money on the graphics cards and "
                    "not on the processors is the whole idea."
                ),
                expert=(
                    "Private on-prem serving for LLM and vision inference; "
                    "training happens elsewhere. Two double-wide L40S cards "
                    "(96 GB combined) on the risers handle mid-size LLMs and "
                    "high-volume embedding or vision. A pair of 12-core "
                    "Silvers feeds the GPUs, tokenizes and runs the serving "
                    "stack; the budget goes to accelerators."
                ),
            )
        ),
        (
            L(
                standard=(
                    "Everything else in the config is a consequence of those two "
                    "cards. At 350 W each on passive heatsinks, they are cooled "
                    "entirely by the chassis fan wall, so the build mandates the "
                    "high-performance Gold fans; total draw approaches 1.4 kW, so "
                    "the PSUs step up to 2400 W to keep 1+1 redundancy — which "
                    "quietly assumes 200–240 V rack power. Models load from local "
                    "NVMe (a multi-gigabyte model pull from network storage on "
                    "every restart gets old fast), and a 100 GbE ConnectX card "
                    "keeps batch traffic and model syncs off the management "
                    "network."
                ),
                novice=(
                    "Everything else on the parts list follows from those two "
                    "cards. Each uses 350 watts and has no fan of its own, so "
                    "the row of fans inside the server has to cool them, and "
                    "that requires the high-performance Gold fans. The whole "
                    "server draws close to 1.4 kilowatts. For either power "
                    "supply to be able to carry that alone, the supplies go "
                    "up to 2400 watts, and supplies that size quietly assume "
                    "the rack provides 200 to 240 volt power. The models are "
                    "kept on fast NVMe drives inside the server, because "
                    "fetching a model of several gigabytes from network "
                    "storage every time the software restarts soon becomes "
                    "tiresome. A 100-gigabit ConnectX network card carries "
                    "the bulk data and the copying of models, so that traffic "
                    "stays off the network used for managing the servers."
                ),
                expert=(
                    "At 350 W each on passive heatsinks the cards mandate "
                    "Gold fans; total draw approaches 1.4 kW, so PSUs step to "
                    "2400 W for 1+1, which assumes 200–240 V. Models load "
                    "from local NVMe, and a 100 GbE ConnectX keeps batch "
                    "traffic and model syncs off the management network."
                ),
            )
        ),
        (
            L(
                standard=(
                    "Operationally this node runs hotter and closer to its limits "
                    "than a general-purpose server, which makes the management "
                    "plane more, not less, important: iDRAC's per-sensor telemetry "
                    "shows GPU inlet temperatures drifting weeks before thermal "
                    "throttling would show up as mysteriously slow responses, and "
                    "power capping can shave peak draw during a rack-level crunch. "
                    "When the model outgrows 96 GB, the honest answer is not a "
                    "third card — it is the XE-series purpose-built GPU chassis; "
                    "the R760's job is the wide middle of the inference market, "
                    "and it covers it in standard 2U."
                ),
                novice=(
                    "This server runs hotter and nearer its limits than an "
                    "ordinary one, and that makes the management computer "
                    "more important, not less. iDRAC records readings from "
                    "each temperature sensor. Those readings show the air "
                    "reaching the graphics cards getting gradually warmer, "
                    "weeks before the cards would slow themselves down to "
                    "stay cool. Without the readings, the first sign would be "
                    "answers that are mysteriously slow. iDRAC can also put a "
                    "ceiling on the server's power use when the rack as a "
                    "whole is short. And when a model needs more than 96 GB, "
                    "the honest answer is not to add a third card. It is to "
                    "move to Dell's XE series, which is built for graphics "
                    "processors. The R760 is meant for the broad middle of "
                    "this kind of work, and it does that in a standard case "
                    "two rack units tall."
                ),
                expert=(
                    "Running near its limits makes the management plane more "
                    "important: iDRAC per-sensor telemetry shows GPU inlet "
                    "drift weeks before throttling appears as slow responses, "
                    "and power capping trims peaks during a rack-level "
                    "crunch. Past 96 GB the answer is the XE-series, not a "
                    "third card."
                ),
            )
        ),
    ],
    config=[
        UseCaseItem(
            category_id="gpu", option_id="gpu-l40s", qty=2,
            rationale=(
                "96 GB combined GPU memory serves mid-size LLMs; the "
                "chassis maximum for double-wide cards."
            ),
        ),
        UseCaseItem(
            category_id="processors", option_id="xeon-silver-4410y", qty=2,
            rationale=(
                "GPUs do the math; the CPUs feed them. Budget goes to "
                "accelerators, not cores."
            ),
        ),
        UseCaseItem(
            category_id="memory", option_id="rdimm-32gb", qty=16,
            rationale=(
                "512 GB at one DIMM per channel — full memory bandwidth "
                "for preprocessing without paying for capacity idle GPUs "
                "can't use."
            ),
        ),
        UseCaseItem(
            category_id="storage-chassis", option_id="bay-8x25", qty=1,
            rationale="Models and caches, not a data lake: 8 bays suffice.",
        ),
        UseCaseItem(
            category_id="drives", option_id="nvme-u2-gen4", qty=4,
            rationale="Local NVMe so model loads take seconds, not minutes.",
        ),
        UseCaseItem(
            category_id="boot", option_id="boss-n1", qty=1,
            rationale="OS on the mirrored rear module, as on every build.",
        ),
        UseCaseItem(
            category_id="network", option_id="nvidia-connectx-100gbe", qty=1,
            rationale=(
                "100 GbE with RDMA for batch inference traffic and fast "
                "model distribution."
            ),
        ),
        UseCaseItem(
            category_id="cooling", option_id="fans-hpr-gold", qty=6,
            rationale=(
                "Mandatory: the passive GPU cards rely wholly on chassis "
                "airflow."
            ),
        ),
        UseCaseItem(
            category_id="power", option_id="psu-2400w", qty=2,
            rationale=(
                "~1.4 kW peak with redundancy intact; assumes 200–240 V "
                "feeds."
            ),
        ),
        UseCaseItem(
            category_id="management", option_id="idrac-datacenter", qty=1,
            rationale=(
                "Streaming thermal/power telemetry catches GPU throttling "
                "before users do."
            ),
        ),
    ],
    outcomes=[
        Stat(label="GPU memory", value="2× 48 GB L40S"),
        Stat(label="Peak draw", value="~1.4 kW, 1+1 redundant"),
        Stat(label="Data locality", value="Inference stays on-prem"),
        Stat(label="Fit", value="Mid-size models; XE-series beyond"),
    ],
)

DATABASE = UseCase(
    id="database",
    title="OLTP database server",
    summary=(
        "A transactional database wants fast cores, a big cache, lots of "
        "RAM, and storage that never lies about a committed write — a "
        "different R760 than the virtualization build."
    ),
    narrative=[
        (
            L(
                standard=(
                    "The scenario: the company's order-processing database — the "
                    "system where a slow query is a slow checkout. OLTP (online "
                    "transaction processing) is many small reads and writes with "
                    "users waiting on each one, and it inverts the virtualization "
                    "logic: per-core speed beats core count. The 5th-gen Gold "
                    "6548Y+ is chosen for its higher base clock and faster "
                    "DDR5-5200 memory over the 4th-gen 32-core Golds — and, just "
                    "as decisive, because commercial databases are licensed per "
                    "core: 64 fast cores can cost less to license than 128 slow "
                    "ones doing the same work. 2 TB of RAM from 128 GB modules at "
                    "one DIMM per channel keeps the working set in memory at the "
                    "processor's full DDR5-5200 speed, with 16 slots still empty "
                    "for growth."
                ),
                novice=(
                    "This is the database behind the company's order "
                    "processing, the system where a slow lookup means a slow "
                    "checkout for a customer. The work is called OLTP, online "
                    "transaction processing. It consists of a great many "
                    "small reads and writes, each with a person waiting for "
                    "it. That turns the reasoning for virtual machines upside "
                    "down: here the speed of each core matters more than the "
                    "number of cores. The 5th-generation Gold 6548Y+ is "
                    "chosen over the 32-core Gold of the generation before "
                    "because its cores run faster and its memory runs at the "
                    "higher DDR5-5200 speed. There is a second reason, just "
                    "as strong. Commercial databases charge a licence fee for "
                    "every core. The licences for 64 fast cores can cost less "
                    "than those for 128 slow cores doing the same work. The "
                    "server gets 2 TB of memory from 128 GB modules, one on "
                    "each memory pathway. That keeps the data in active use "
                    "in memory at the processor's full memory speed, and "
                    "leaves 16 slots empty for later."
                ),
                expert=(
                    "OLTP inverts the virtualization logic: per-core speed "
                    "beats core count. The Gold 6548Y+ is chosen for base "
                    "clock and DDR5-5200 over the 4th-gen 32-core Golds, and "
                    "because per-core licensing makes 64 fast cores cheaper "
                    "than 128 slow ones. 2 TB from 128 GB modules at one DIMM "
                    "per channel holds the working set at full speed with 16 "
                    "slots free."
                ),
            )
        ),
        (
            L(
                standard=(
                    "Storage is where a database build is conservative on purpose. "
                    "SAS SSDs sit behind a PERC 12 H965i with battery-backed "
                    "cache: when the database calls fsync on a transaction commit, "
                    "the controller acknowledges from protected cache — fast — and "
                    "that write survives a power cut. This is the classic "
                    "operational model (RAID-10 volume, controller manages "
                    "rebuilds) that database administrators have trusted for "
                    "twenty years, chosen here over raw NVMe not for speed but "
                    "for its failure semantics. The 16-bay chassis leaves the two "
                    "rear bays as a separate mirrored pair for transaction logs, "
                    "isolating log I/O from data I/O the way DBA doctrine says."
                ),
                novice=(
                    "Storage is where a database server is cautious on "
                    "purpose. Flash drives of the SAS kind sit behind a PERC "
                    "12 H965i controller, which has memory protected by a "
                    "battery. When the database finishes a transaction it "
                    "asks for the data to be made permanent (a request "
                    "programmers call fsync). The controller says \"done\" from "
                    "its protected memory, which is fast, and that write will "
                    "still be there after a power cut. The drives are "
                    "arranged in the pattern called RAID-10, and the "
                    "controller rebuilds the set itself when a drive is "
                    "replaced. Database administrators have relied on this "
                    "way of working for twenty years. It is chosen here over "
                    "NVMe drives connected directly, and the reason is not "
                    "speed. The reason is that everyone knows exactly how it "
                    "behaves when something fails. The 16-slot chassis also "
                    "leaves the two slots at the back for a separate mirrored "
                    "pair of drives that hold the transaction log, which "
                    "keeps the writing of the log apart from the reading and "
                    "writing of the data, as database practice recommends."
                ),
                expert=(
                    "Conservative by design: SAS SSDs behind a PERC 12 H965i, "
                    "so an fsync on commit is acknowledged from "
                    "battery-backed cache and survives a power cut. RAID-10 "
                    "with controller-managed rebuilds, chosen over raw NVMe "
                    "for failure semantics. The 16-bay chassis leaves the "
                    "rear pair as a separate log mirror."
                ),
            )
        ),
        (
            L(
                standard=(
                    "The steady-state concern is uptime through change: firmware "
                    "updates staged via iDRAC and applied in one planned reboot; "
                    "a predictive drive failure emailed before it happens, fixed "
                    "by hot-swap while the RAID volume keeps serving; quarterly "
                    "DR tests run from the remote console. Optionally, direct "
                    "liquid cooling keeps the high-clock parts at full boost in a "
                    "warm datacenter — sustained clock speed is the resource this "
                    "workload actually buys — though it commits the facility to "
                    "rack plumbing. Ten years ago this role took a 4U box and an "
                    "attached storage shelf; it is now one R760 and, for the "
                    "standby replica, a second one in another rack."
                ),
                novice=(
                    "Once the server is in service, the worry is keeping it "
                    "running while things change. Updates to its built-in "
                    "software are loaded in advance through iDRAC and applied "
                    "together in one planned restart. A drive that is about "
                    "to fail is reported by email before it does, and is "
                    "swapped while the other drives carry on serving the "
                    "database. Every three months the disaster-recovery plan "
                    "is tested from the remote console. One option is cooling "
                    "the processors with liquid. That keeps these fast chips "
                    "at their top speed in a warm data centre, and speed held "
                    "over time is what this job is really paying for. It also "
                    "commits the building to plumbing in the racks. Ten years "
                    "ago this job needed a server four rack units tall with a "
                    "separate shelf of drives attached. Today it is one R760, "
                    "plus a second in another rack as the standby copy."
                ),
                expert=(
                    "Uptime through change: firmware staged via iDRAC and "
                    "applied in one planned reboot, predictive drive failures "
                    "hot-swapped under a live RAID volume, quarterly DR tests "
                    "from the remote console. Optional DLC holds sustained "
                    "clock in a warm room at the cost of rack plumbing. Once "
                    "a 4U box plus a storage shelf; now one R760 and a "
                    "standby in another rack."
                ),
            )
        ),
    ],
    config=[
        UseCaseItem(
            category_id="processors", option_id="xeon-gold-6548y-plus", qty=2,
            rationale=(
                "Clock and cache over core count — and per-core licensing "
                "makes fast cores the cheap ones."
            ),
        ),
        UseCaseItem(
            category_id="memory", option_id="rdimm-128gb", qty=16,
            rationale=(
                "2 TB keeps the working set in RAM; buffer-cache hit rate "
                "is the database's real performance knob."
            ),
        ),
        UseCaseItem(
            category_id="storage-chassis", option_id="bay-16x25", qty=1,
            rationale=(
                "16 bays plus the rear pair — logs mirrored separately "
                "from data, per DBA doctrine."
            ),
        ),
        UseCaseItem(
            category_id="drives", option_id="sas-ssd", qty=10,
            rationale=(
                "Flash behind the RAID controller: dual-ported, "
                "controller-managed, boring in the good way."
            ),
        ),
        UseCaseItem(
            category_id="raid", option_id="perc-h965i", qty=1,
            rationale=(
                "Battery-backed cache makes committed writes survive a "
                "power cut — the feature the whole build leans on."
            ),
        ),
        UseCaseItem(
            category_id="boot", option_id="boss-n1", qty=1,
            rationale="OS mirror at the rear; every front bay stays data.",
        ),
        UseCaseItem(
            category_id="network", option_id="ocp-intel-10gbe", qty=1,
            rationale=(
                "Four 10 GbE ports: client traffic, replication to the "
                "standby, and backups on separate ports."
            ),
        ),
        UseCaseItem(
            category_id="power", option_id="psu-1400w", qty=2,
            rationale="Comfortable 1+1 for a CPU/flash build.",
        ),
        UseCaseItem(
            category_id="cooling", option_id="dlc", qty=1,
            rationale=(
                "Optional: cold plates hold full boost clocks — the "
                "resource OLTP actually pays for."
            ),
        ),
        UseCaseItem(
            category_id="management", option_id="idrac-enterprise", qty=1,
            rationale=(
                "Staged firmware, predictive failure alerts, remote "
                "console for DR drills."
            ),
        ),
    ],
    outcomes=[
        Stat(label="Memory", value="2 TB @ DDR5-5200, 16 slots free"),
        Stat(label="Commit safety", value="Battery-backed write cache"),
        Stat(label="Licensing", value="Fewer, faster cores"),
        Stat(label="Footprint", value="4U + shelf, ten years ago → 2U"),
    ],
)

USE_CASES: list[UseCase] = [VIRTUALIZATION, AI_INFERENCE, DATABASE]
