"""Worked use cases: what an SN6000 AI fabric actually gets built for.

Each use case is a narrative plus a build sheet whose category/option ids
must resolve against catalog.py (enforced in tests/test_catalog.py).
Written for a technically skilled reader new to AI networking. Quantities
count the unit named (switches, adapters, designs).
"""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="trainingcluster",
        title="Scale-out fabric for an eight-rack training cluster",
        summary=(
            L(
                standard=(
                    "576 GPUs across eight NVL72 racks joined by a non-blocking "
                    "leaf/spine fabric — the network that decides whether eight "
                    "racks behave like eight racks or like one computer."
                ),
                novice=(
                    "Eight racks hold 576 GPUs between them, and a network joins "
                    "the racks together. The network is built so that it never "
                    "becomes the narrow point. It is what decides whether the eight "
                    "racks work like eight separate machines or like one large "
                    "computer."
                ),
                expert=(
                    "576 GPUs in eight NVL72 racks on a non-blocking leaf/spine "
                    "fabric: eight racks or one computer."
                ),
            )
        ),
        narrative=[
            (
                L(
                    standard=(
                        "The workload: the eight-rack GB200 NVL72 cluster from the "
                        "XE9712 twin, training one model for weeks. Inside each "
                        "rack, NVLink already fuses 72 GPUs into a single domain at "
                        "1.8 TB/s per GPU. The fabric's job begins at the rack "
                        "wall, where available bandwidth drops by roughly an order "
                        "of magnitude — and every training step ends with an "
                        "all-reduce that must cross it before the next step can "
                        "start. The fabric does not make the cluster fast; it "
                        "determines how much of the GPUs' speed survives being "
                        "spread across eight racks."
                    ),
                    novice=(
                        "The job is to train one AI model for weeks on the eight-rack "
                        "cluster from the XE9712 twin. Inside each rack, a very fast "
                        "link called NVLink already joins 72 GPUs into a single group, "
                        "at 1.8 terabytes per second for each GPU. The network's job "
                        "starts at the wall of the rack, where the capacity on offer "
                        "falls to roughly a tenth. Every step of training ends with all "
                        "the GPUs combining their results, an operation called an "
                        "all-reduce. That exchange has to cross the network before the "
                        "next step can begin. The network does not make the cluster "
                        "fast. It decides how much of the GPUs' speed is left after "
                        "they have been spread across eight racks."
                    ),
                    expert=(
                        "Workload: the XE9712 twin's eight-rack GB200 NVL72 cluster, "
                        "one model for weeks. NVLink gives 1.8 TB/s per GPU in-rack; at "
                        "the rack wall bandwidth drops roughly an order of magnitude, "
                        "and every step ends in an all-reduce that must cross it. The "
                        "fabric sets how much GPU speed survives the spread."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The design: a non-blocking leaf/spine fabric of SN6000 "
                        "switches — as much uplink bandwidth as endpoint bandwidth, "
                        "because AI traffic is synchronized rather than bursty and "
                        "any oversubscription becomes a permanent tax on every "
                        "step. Spectrum-X congestion control and adaptive routing "
                        "handle the incast that collectives produce, and SuperNIC "
                        "adapters implement the endpoint half so senders actually "
                        "respond to congestion signals. The collective library is "
                        "tuned to the topology, because on Ethernet the reduction "
                        "arithmetic stays on the GPUs: in-network reduction (SHARP) "
                        "is an InfiniBand and NVLink feature."
                    ),
                    novice=(
                        "The design is a network of SN6000 switches in two rows, leaves "
                        "below and spines above. It is built with as much capacity "
                        "going up from each leaf as coming in from the racks, which is "
                        "called non-blocking. The reason is that AI traffic does not "
                        "come in random bursts. All the GPUs send at the same moment. "
                        "Any shortage of capacity going up would slow down every single "
                        "step, permanently. When many senders aim at one receiver at "
                        "once, it is called incast, and the combining step produces "
                        "exactly that. NVIDIA's Spectrum-X handles it by warning "
                        "senders to slow down and by moving traffic onto less busy "
                        "routes. Special network cards called SuperNICs do the other "
                        "half of the work at each rack, so that the senders really do "
                        "slow down when told. The software library that organises the "
                        "combining step is tuned to the layout of the network. On "
                        "Ethernet the arithmetic of combining stays on the GPUs. Doing "
                        "part of it inside the switches, a feature called SHARP, is "
                        "available only on InfiniBand and NVLink."
                    ),
                    expert=(
                        "Design: non-blocking SN6000 leaf/spine, since AI traffic is "
                        "synchronized and any oversubscription taxes every step. "
                        "Spectrum-X congestion control and adaptive routing absorb "
                        "collective incast; SuperNICs implement the endpoint half. The "
                        "collective library is topology-tuned, because on Ethernet the "
                        "reduction stays on the GPUs: SHARP is InfiniBand and NVLink "
                        "only."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "Job placement is designed with the fabric, not after it: "
                        "tensor-parallel slices — the chattiest communication — "
                        "stay inside a rack's NVLink domain, and only data-parallel "
                        "traffic crosses the fabric. Get that mapping wrong and no "
                        "amount of switch capacity rescues the cluster's scaling "
                        "efficiency."
                    ),
                    novice=(
                        "Deciding which part of the job runs on which GPUs is done "
                        "together with the design of the network, and not afterwards. "
                        "Some parts of a job are slices of a single calculation and "
                        "exchange data constantly. This is called tensor parallelism. "
                        "Those parts are kept inside one rack, on NVLink. Only the "
                        "traffic between separate copies of the model working on "
                        "different data, called data parallelism, crosses the network. "
                        "If that layout is wrong, no amount of switch capacity will "
                        "bring back the efficiency the cluster loses as it grows."
                    ),
                    expert=(
                        "Placement is co-designed with the fabric: tensor-parallel "
                        "slices stay in a rack's NVLink domain, only data-parallel "
                        "traffic crosses. Get the mapping wrong and switch capacity "
                        "cannot recover scaling efficiency."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="switch", option_id="sw-sn6000", qty=10,
                rationale="Eight leaves plus two spines: Spectrum-6 at 800 Gb/s per port.",
            ),
            UseCaseItem(
                category_id="topology", option_id="topo-nonblocking", qty=1,
                rationale=(
                    "Synchronized AI traffic makes any oversubscription a "
                    "tax on every training step."
                ),
            ),
            UseCaseItem(
                category_id="congestion", option_id="cong-adaptive", qty=1,
                rationale="Spreads colliding flows instead of pinning them for the job's life.",
            ),
            UseCaseItem(
                category_id="endpoint", option_id="ep-supernic", qty=8,
                rationale="Endpoints must honor congestion signals or the fabric is not lossless.",
            ),
            UseCaseItem(
                category_id="collective", option_id="col-libs", qty=1,
                rationale="Topology-aware collectives keep the chattiest ranks inside a rack.",
            ),
            UseCaseItem(
                category_id="optics", option_id="opt-cpo", qty=1,
                rationale="At 800 Gb/s per port, co-packaged optics save real power and failure surface.",
            ),
            UseCaseItem(
                category_id="services", option_id="svc-validated", qty=1,
                rationale="Topology, cabling, and congestion tuning tested before delivery.",
            ),
        ],
        outcomes=[
            Stat(label="GPUs joined", value="576 across 8 NVL72 racks"),
            Stat(label="Path length", value="Two hops, any endpoint pair"),
            Stat(label="Packet loss", value="Zero, including under incast"),
            Stat(label="Oversubscription", value="1:1 — non-blocking"),
        ],
    ),
    UseCase(
        id="storagefabric",
        title="Storage fabric for a parallel file system",
        summary=(
            L(
                standard=(
                    "The Exascale rack's fan-out reads are incast by construction — "
                    "many data servers answering one client at once. This is the "
                    "fabric that absorbs it."
                ),
                novice=(
                    "A storage rack answers every read by having many storage "
                    "servers reply to one computer at the same moment. When many "
                    "senders aim at one receiver like that, it is called incast. "
                    "The Exascale rack does it by design, and this is the network "
                    "that copes with it."
                ),
                expert=(
                    "Exascale fan-out reads are incast by construction; this fabric "
                    "absorbs it."
                ),
            )
        ),
        narrative=[
            (
                L(
                    standard=(
                        "The workload: the Lightning parallel file system from this "
                        "repo's Exascale twin, feeding GPU racks at roughly 6 TB/s. "
                        "The traffic pattern is unusual and unforgiving. When a "
                        "client holds a layout and pulls its stripes, it opens "
                        "simultaneous streams to *every* data server holding part "
                        "of the file — so many senders converge on one receiver's "
                        "switch port at the same instant. That is textbook incast, "
                        "and it is not an edge case here; it is how every single "
                        "read works."
                    ),
                    novice=(
                        "The job is to carry data for the Lightning parallel file "
                        "system from this repo's Exascale twin. A parallel file system "
                        "spreads each file across many storage servers. This one feeds "
                        "the racks of GPUs at roughly 6 terabytes per second. Its "
                        "traffic has an unusual pattern that leaves no room for error. "
                        "A computer that wants a file first learns where the pieces "
                        "are. It then opens connections to every storage server holding "
                        "a piece, all at the same time. So many senders arrive at one "
                        "receiver's switch port in the same instant. That is a textbook "
                        "case of incast. It is not a rare event here. It is how every "
                        "single read works."
                    ),
                    expert=(
                        "Workload: the Exascale twin's Lightning parallel file system, "
                        "feeding GPU racks at roughly 6 TB/s. A client holding a layout "
                        "opens simultaneous streams to every data server with a stripe, "
                        "so many senders converge on one receiver port: textbook "
                        "incast, on every read."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The design: a lossless fabric is non-negotiable because "
                        "the storage path runs RDMA, whose recovery from a dropped "
                        "packet is far more disruptive than TCP's. ECN marks "
                        "packets as buffers fill so the data servers throttle "
                        "before anything is lost, and priority flow control pauses "
                        "the storage traffic class rather than discarding it. "
                        "Checkpoints invert the pattern — thousands of GPUs writing "
                        "simultaneously — so the fabric must absorb bursts in both "
                        "directions."
                    ),
                    novice=(
                        "The design has to be a network that never throws data away, "
                        "and that is not open to negotiation. The storage traffic uses "
                        "RDMA, a way for one computer to read another's memory "
                        "directly. When RDMA loses a piece of data, recovering is far "
                        "more disruptive than it is for ordinary internet traffic "
                        "(TCP). Two mechanisms prevent loss. ECN marks data as a "
                        "switch's waiting area fills up, so the storage servers slow "
                        "down before anything is lost. Priority flow control pauses the "
                        "storage traffic for a moment, so none of it is discarded. "
                        "Saving a checkpoint, a copy of a half-trained model, turns the "
                        "pattern around. Thousands of GPUs write at the same time. So "
                        "the network has to absorb sudden floods in both directions."
                    ),
                    expert=(
                        "Design: lossless is mandatory because the storage path is "
                        "RDMA, whose loss recovery is far more disruptive than TCP's. "
                        "ECN throttles data servers as buffers fill; PFC pauses the "
                        "storage class and never discards it. Checkpoints invert the "
                        "pattern, thousands of GPUs writing at once, so bursts go both "
                        "ways."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "Air-cooled switches are chosen here deliberately: the "
                        "storage fabric lives in networking racks at the end of the "
                        "row rather than inside the liquid-cooled compute block, so "
                        "there is no loop to tap. It is a small reminder that "
                        "cooling design and network placement are decided together, "
                        "and the storage network is often where the last air-cooled "
                        "positions in a facility end up."
                    ),
                    novice=(
                        "The switches here are cooled by air, and that is a deliberate "
                        "choice. The storage network sits in racks of network equipment "
                        "at the end of the row. It is not inside the block of "
                        "liquid-cooled computers, so there is no loop of coolant nearby "
                        "to connect to. This is a small reminder that the cooling "
                        "design and the position of the network are decided together. "
                        "The storage network is often where the last air-cooled places "
                        "in a building end up."
                    ),
                    expert=(
                        "Air-cooled by choice: the storage fabric sits in end-of-row "
                        "network racks outside the liquid-cooled compute block, with no "
                        "loop to tap. Cooling design and network placement are decided "
                        "together."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="switch", option_id="sw-sn6000", qty=6,
                rationale="Four leaves plus two spines serving the storage rack and clients.",
            ),
            UseCaseItem(
                category_id="congestion", option_id="cong-roce", qty=1,
                rationale="The storage path is RDMA; loss recovery here is brutal.",
            ),
            UseCaseItem(
                category_id="congestion", option_id="cong-ecnpfc", qty=1,
                rationale="Fan-out reads are incast on every request — signal, don't drop.",
            ),
            UseCaseItem(
                category_id="topology", option_id="topo-leafspine", qty=1,
                rationale="Uniform two-hop distance from any client to any data server.",
            ),
            UseCaseItem(
                category_id="optics", option_id="opt-pluggable", qty=1,
                rationale="Familiar module-swap serviceability for a mid-size fabric.",
            ),
            UseCaseItem(
                category_id="cooling", option_id="cool-air", qty=1,
                rationale="Network racks sit outside the liquid-cooled compute block.",
            ),
            UseCaseItem(
                category_id="management", option_id="mgmt-validation", qty=1,
                rationale="A miscabled uplink silently halves someone's read bandwidth.",
            ),
        ],
        outcomes=[
            Stat(label="Storage bandwidth carried", value="~6 TB/s to the GPU fleet"),
            Stat(label="Incast handling", value="ECN + PFC; zero drops"),
            Stat(label="Checkpoint bursts", value="Absorbed in both directions"),
            Stat(label="Pairs with", value="The Exascale + Lightning twin"),
        ],
    ),
    UseCase(
        id="multitenant",
        title="Multi-tenant AI cloud fabric",
        summary=(
            L(
                standard=(
                    "A service provider rents GPU capacity by the hour: the fabric "
                    "must isolate tenants from each other's traffic while keeping "
                    "every tenant's collectives fast."
                ),
                novice=(
                    "A company rents out GPUs by the hour to many customers. The "
                    "network has to keep each customer's traffic apart from "
                    "everyone else's. At the same time it has to keep each "
                    "customer's combining steps, in which all their GPUs exchange "
                    "results, fast."
                ),
                expert=(
                    "GPU capacity rented by the hour: tenant isolation without "
                    "slowing any tenant's collectives."
                ),
            )
        ),
        narrative=[
            (
                L(
                    standard=(
                        "The workload: a provider selling GPU capacity to many "
                        "customers at once, some training, some serving, some just "
                        "experimenting. The fabric problem is different from a "
                        "single-tenant cluster. One tenant's checkpoint burst must "
                        "not slow another tenant's inference latency, tenants must "
                        "not be able to observe or reach each other's traffic, and "
                        "the whole thing must still deliver near-dedicated "
                        "collective performance to whoever is training."
                    ),
                    novice=(
                        "The job belongs to a provider that sells the use of GPUs to "
                        "many customers at once. Some are training models, some are "
                        "answering questions with them, and some are only "
                        "experimenting. The network problem is different from a cluster "
                        "with a single owner. One customer's burst of writing while "
                        "saving a checkpoint must not slow down another customer's "
                        "quick answers. Customers must not be able to see or reach each "
                        "other's traffic. And through all of this, whoever is training "
                        "must still get performance close to having the network to "
                        "themselves."
                    ),
                    expert=(
                        "Workload: many concurrent tenants training, serving or "
                        "experimenting. One tenant's checkpoint burst must not hit "
                        "another's inference latency, tenants must not observe or reach "
                        "each other, and trainers still need near-dedicated collective "
                        "performance."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The design: SONiC as the network OS, because the provider "
                        "wants one software stack across hardware from several "
                        "vendors and the ability to patch on its own schedule. "
                        "BlueField DPUs at every endpoint form the tenancy boundary "
                        "— isolation enforced below any tenant's operating system, "
                        "where a compromised guest cannot reach it — and they carry "
                        "the endpoint half of congestion control so no tenant can "
                        "opt out of being well-behaved. Adaptive routing keeps one "
                        "tenant's heavy flow from monopolizing an uplink that "
                        "another tenant's traffic hashes onto."
                    ),
                    novice=(
                        "The design uses SONiC as the operating system on the switches. "
                        "The provider wants the same software on hardware from several "
                        "makers, and wants to apply fixes on its own timetable. At "
                        "every rack there are BlueField DPUs, network cards with a "
                        "small computer of their own. They form the wall between "
                        "customers. The separation is enforced beneath any customer's "
                        "operating system, in a place a customer's machine cannot reach "
                        "even if it has been broken into. The same cards do the "
                        "sender's half of congestion control, so no customer can choose "
                        "to ignore a signal to slow down. Adaptive routing moves "
                        "traffic between routes. It stops one customer's heavy stream "
                        "from taking over a link that another customer's traffic has "
                        "also been assigned to."
                    ),
                    expert=(
                        "Design: SONiC, for one stack across vendors and patching on "
                        "the provider's schedule. BlueField DPUs at every endpoint are "
                        "the tenancy boundary, enforced below the guest OS, and carry "
                        "the endpoint half of congestion control so no tenant can opt "
                        "out. Adaptive routing keeps one tenant's heavy flow off an "
                        "uplink another's traffic hashes onto."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "Liquid-cooled switches suit a purpose-built facility where "
                        "the whole row is liquid anyway, and continuous fabric "
                        "validation matters more than usual: the provider's "
                        "customers cannot see the network, so the provider must be "
                        "able to prove the fabric is healthy when a tenant reports "
                        "that their job got slower."
                    ),
                    novice=(
                        "Liquid-cooled switches suit a building made for the purpose, "
                        "where the whole row is cooled by liquid anyway. Checking the "
                        "network continuously matters more than usual here. The "
                        "provider's customers cannot see the network. So when a "
                        "customer reports that a job has become slower, the provider "
                        "must be able to prove that the network is healthy."
                    ),
                    expert=(
                        "Liquid-cooled switches fit an all-liquid row. Continuous "
                        "fabric validation matters more than usual: tenants cannot see "
                        "the network, so the provider must prove its health when a job "
                        "slows."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="switch", option_id="sw-sn6000", qty=14,
                rationale="A larger leaf/spine fabric spanning multiple tenant pods.",
            ),
            UseCaseItem(
                category_id="endpoint", option_id="ep-supernic", qty=32,
                rationale="DPUs are the tenancy boundary, below any tenant's OS.",
            ),
            UseCaseItem(
                category_id="management", option_id="mgmt-nos", qty=1,
                rationale="SONiC gives one software stack across mixed hardware.",
            ),
            UseCaseItem(
                category_id="congestion", option_id="cong-adaptive", qty=1,
                rationale="Stops one tenant's heavy flow from owning a shared uplink.",
            ),
            UseCaseItem(
                category_id="collective", option_id="col-libs", qty=1,
                rationale="Topology-aware collectives so each tenant scales near-dedicated.",
            ),
            UseCaseItem(
                category_id="cooling", option_id="cool-liquid", qty=1,
                rationale="Purpose-built liquid row; no reason to keep air handling for switches.",
            ),
            UseCaseItem(
                category_id="services", option_id="svc-tuning", qty=1,
                rationale=(
                    "Recovering scaling efficiency is the provider's "
                    "margin, and its answer to 'why was my job slow?'"
                ),
            ),
        ],
        outcomes=[
            Stat(label="Tenant isolation", value="DPU-enforced, below the guest OS"),
            Stat(label="Noisy neighbors", value="Contained by adaptive routing"),
            Stat(label="Software stack", value="One NOS across mixed hardware"),
            Stat(label="Provable health", value="Continuous fabric validation"),
        ],
    ),
]
