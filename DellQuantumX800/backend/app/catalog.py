"""Component catalog for the Quantum-X800 InfiniBand fabric twin — backend
data, not frontend code, exactly like the other twins. Categories map onto
the anatomy's regions via ``region_ids`` so the UI can light up where an
option lives. Copy is written for a technically skilled reader new to
InfiniBand: vocabulary (subnet manager, credit-based flow control, SHARP,
fat tree, rail-optimized, OSFP, SuperNIC, GPUDirect) is spelled out on
first use. Counts and capacities are illustrative, anchored to the NVIDIA
and Dell sources carried in anatomy.py."""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_SPINE_REGIONS = ["spine-s1", "spine-s2"]
_LEAF_REGIONS = [f"leaf-l{i}" for i in range(1, 5)]
_ENDPOINT_REGIONS = [f"endpoint-e{i}" for i in range(1, 5)]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Switch platform",
        blurb=(
            "The InfiniBand generation sets the fabric's speed of light — "
            "and the previous one is still most of the installed base."
        ),
        limits="144× 800 Gb/s ports per Q3400 spine chassis",
        region_ids=_SPINE_REGIONS + _LEAF_REGIONS,
        options=[
            CatalogOption(
                id="quantum-x800",
                name="Quantum-X800 (Q3400, 800 Gb/s XDR)",
                summary=(
                    "The current generation: 144 ports of 800 Gb/s per "
                    "chassis, air- or liquid-cooled, SHARP v4 in the "
                    "ASIC — Horizon's fabric."
                ),
                details=(
                    L(
                        standard=(
                            "The Q3400 chassis switches 115.2 Tb/s: 144 ports "
                            "of 800 Gb/s InfiniBand (the XDR generation) across "
                            "72 OSFP cages. NVIDIA ships it air-cooled (Q3400-RA, "
                            "4U) and liquid-cooled (Q3400-LD), with a smaller "
                            "Q3200 for modest fabrics. SHARP v4 reduction "
                            "engines sit in the switch silicon itself, and by "
                            "NVIDIA's figure a two-tier fat tree of Q3400s "
                            "reaches 10,368 adapters. This is "
                            "the generation TACC's Horizon names, joining Dell "
                            "IRSS Grace Blackwell racks at 4,000 GPUs."
                        ),
                        novice=(
                            "The Q3400 is the main switch of this generation. A "
                            "switch is the box that passes data between the machines "
                            "plugged into it. This one can carry 115.2 terabits per "
                            "second in total. It has 144 connections (ports) of 800 "
                            "gigabits per second each, the InfiniBand speed grade "
                            "called XDR, arranged in 72 sockets of a type called "
                            "OSFP. NVIDIA sells it cooled by air, as the Q3400-RA, "
                            "which is four rack units tall, and cooled by liquid, as "
                            "the Q3400-LD. There is also a smaller model, the Q3200, "
                            "for modest networks. The chip inside the switch includes "
                            "SHARP version 4, a feature that lets the switch do some "
                            "of the arithmetic an AI job needs. By NVIDIA's figure, a "
                            "network built from two layers of Q3400s can connect "
                            "10,368 network adapters. This is the generation that the "
                            "Texas Advanced Computing Center (TACC) names for its "
                            "Horizon supercomputer, where it joins racks of Grace "
                            "Blackwell machines, integrated by Dell's IRSS program, "
                            "holding 4,000 graphics processors."
                        ),
                        expert=(
                            "Q3400: 115.2 Tb/s, 144 XDR ports of 800 Gb/s across 72 "
                            "OSFP cages; air-cooled Q3400-RA (4U) or liquid-cooled "
                            "Q3400-LD, with a smaller Q3200. SHARP v4 in the ASIC; a "
                            "two-tier fat tree reaches 10,368 adapters (NVIDIA). The "
                            "generation Horizon names, at 4,000 GPUs on Dell IRSS "
                            "Grace Blackwell racks."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="quantum-2",
                name="Quantum-2 (QM9700, 400 Gb/s NDR)",
                summary=(
                    "The previous generation, and most of the installed "
                    "base — same architecture at half the port rate."
                ),
                details=(
                    L(
                        standard=(
                            "Quantum-2 carries the identical architectural story "
                            "— central subnet manager, credit-based flow "
                            "control, SHARP — at 400 Gb/s per port. It matters "
                            "here for honesty's sake: most production InfiniBand "
                            "clusters run this or older generations, and a "
                            "campus upgrading to X800 spines can keep NDR "
                            "leaves during the transition, because the "
                            "architecture, not the port rate, is what the "
                            "software stack depends on."
                        ),
                        novice=(
                            "Quantum-2 is the generation before. It works in exactly "
                            "the same way: one central program that plans all the "
                            "routes (the subnet manager), a rule that a sender must "
                            "be granted space before it sends (credit-based flow "
                            "control), and SHARP, the feature that lets switches do "
                            "arithmetic. The difference is the speed, 400 gigabits "
                            "per second on each port, a grade called NDR. It is "
                            "listed here to be honest about the real world. Most "
                            "InfiniBand clusters in use today run this generation or "
                            "an older one. A site that upgrades its upper layer of "
                            "switches (the spines) to X800 can keep its Quantum-2 "
                            "switches in the lower layer (the leaves) while it "
                            "changes over. That works because the software depends on "
                            "the way the network operates, and not on the speed of "
                            "its ports."
                        ),
                        expert=(
                            "The same architecture (central subnet manager, "
                            "credit-based flow control, SHARP) at 400 Gb/s NDR. Most "
                            "production InfiniBand runs this or older; a campus "
                            "moving to X800 spines can keep NDR leaves, since the "
                            "software stack depends on the architecture, not the port "
                            "rate."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="topology",
        name="Topology",
        blurb=(
            "How the tree is shaped decides what the fabric guarantees — "
            "full bisection for any traffic, or rails tuned to training."
        ),
        limits="Two-tier fat tree shown; NVIDIA cites 10,368 endpoints in two tiers, three tiers beyond",
        region_ids=_SPINE_REGIONS + _LEAF_REGIONS,
        options=[
            CatalogOption(
                id="fat-tree",
                name="Non-blocking fat tree",
                summary=(
                    "Every leaf to every spine at full bandwidth: any "
                    "traffic pattern, no oversubscription, two hops."
                ),
                details=(
                    L(
                        standard=(
                            "A fat tree "
                            + term("fat tree", "keeps total uplink bandwidth equal to total downlink bandwidth at every tier")
                            + ", so the fabric is non-blocking: any set of pairs can "
                            "converse at line rate simultaneously. The subnet manager "
                            "exploits the symmetry when it computes routes, spreading "
                            "pairs evenly across spines. Academic systems choose this "
                            "shape because their workload mix is unknowable in advance "
                            "— MPI codes today, training jobs tomorrow; TACC's user "
                            "guide describes Horizon's trees as having no "
                            "oversubscription."
                        ),
                        novice=(
                            "A fat tree is a way of arranging switches in layers. At "
                            "every layer, the total capacity of the links going up "
                            "equals the total capacity of the links going down. "
                            "Because of that the network never becomes a bottleneck. "
                            "Any set of pairs of machines can talk at full speed, all "
                            "at the same moment. Engineers call this non-blocking. "
                            "The layout is also symmetrical, and the subnet manager, "
                            "the program that plans the routes, uses that to spread "
                            "conversations evenly over the top layer of switches (the "
                            "spines). University and national research systems choose "
                            "this shape because they cannot know in advance what work "
                            "they will be asked to run. Today it may be traditional "
                            "scientific programs written with MPI, the standard "
                            "toolkit for programs that run across many machines. "
                            "Tomorrow it may be AI training. TACC's user guide "
                            "describes the trees in Horizon as having no "
                            "oversubscription, which means the same thing."
                        ),
                        expert=(
                            "Uplink bandwidth equals downlink bandwidth at every "
                            "tier, so the fabric is non-blocking. The subnet manager "
                            "exploits the symmetry to spread pairs across spines. "
                            "Chosen where the workload mix is unknowable; TACC's user "
                            "guide describes Horizon's trees as having no "
                            "oversubscription."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="rail-optimized",
                name="Rail-optimized (training-tuned)",
                summary=(
                    "Each GPU position gets its own rail of the fabric — "
                    "cheaper at scale, tuned for collective traffic."
                ),
                details=(
                    L(
                        standard=(
                            "AI-factory builds often wire GPU N of every server "
                            "to the same leaf, forming per-position 'rails' that "
                            "match how collective libraries schedule traffic. It "
                            "buys cost and cable-length savings at hyperscale in "
                            "exchange for generality — the exact trade a "
                            "single-tenant training factory can take and a "
                            "shared academic machine usually cannot."
                        ),
                        novice=(
                            "Networks built purely for AI training are often wired a "
                            "particular way. The first graphics processor (GPU) in "
                            "every server is connected to one switch, the second GPU "
                            "in every server to another switch, and so on. Each of "
                            "these groups is called a rail. The pattern matches the "
                            "way the software that coordinates GPUs sends its "
                            "traffic. At very large sizes it saves money and allows "
                            "shorter cables. What is given up is flexibility, because "
                            "the network is now shaped for one kind of traffic. A "
                            "training site with a single owner, who knows exactly "
                            "what will run, can accept that trade. A shared "
                            "university machine usually cannot."
                        ),
                        expert=(
                            "GPU N of every server on the same leaf, forming "
                            "per-position rails that match how collective libraries "
                            "schedule traffic. Saves cost and cable length at "
                            "hyperscale in exchange for generality: a trade for a "
                            "single-tenant training factory, not a shared academic "
                            "machine."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="transport",
        name="Lossless transport",
        blurb=(
            "Not an option but the constitution: permission precedes "
            "transmission on every link."
        ),
        limits="Credit-based flow control on every link, always on",
        region_ids=_LEAF_REGIONS + _SPINE_REGIONS,
        options=[
            CatalogOption(
                id="credit-flow-control",
                name="Credit-based flow control",
                summary=(
                    "Senders transmit only against granted receiver "
                    "buffers — loss is unexpressible, waiting is the "
                    "worst case."
                ),
                details=(
                    L(
                        standard=(
                            "On every InfiniBand link "
                            + term("credit-based flow control", "the receiver advertises its free buffer space as credits and the sender spends them to transmit, pausing when they run out")
                            + ". There is no configuration in which this is off — it is "
                            "the link layer's constitution, and the reason the twin's "
                            "packets-sent-without-credit counter cannot move. Contrast "
                            "the SN6000 twin: Ethernet drops by default and Spectrum-X "
                            "earns losslessness with ECN, PFC, and adaptive routing "
                            "reacting in time. Constructive versus reactive is the "
                            "deepest line between the two fabrics."
                        ),
                        novice=(
                            "On every InfiniBand cable, the receiving end tells the "
                            "sending end how much free space it has for incoming "
                            "data. That allowance is counted in units called credits. "
                            "The sender uses up credits as it sends, and stops when "
                            "it has none left. So data is never sent to a receiver "
                            "that has no room for it, and nothing has to be thrown "
                            "away. This cannot be switched off. It is part of how the "
                            "link works at the most basic level. That is why one of "
                            "this twin's counters, packets sent without a credit, can "
                            "never move from zero. Compare the SN6000 twin, which is "
                            "about an Ethernet network. Ethernet normally discards "
                            "data when a receiver is full. NVIDIA's Spectrum-X "
                            "version avoids loss by noticing congestion and reacting "
                            "in time, using three mechanisms known as ECN, PFC and "
                            "adaptive routing. One network is built so that loss "
                            "cannot happen. The other reacts quickly enough to "
                            "prevent it. That is the deepest difference between the "
                            "two."
                        ),
                        expert=(
                            "The receiver advertises free buffer as credits; the "
                            "sender spends them and pauses at zero. It cannot be "
                            "disabled, which is why the packets-sent-without-credit "
                            "counter cannot move. Contrast the SN6000 twin: Ethernet "
                            "drops by default and Spectrum-X earns losslessness with "
                            "ECN, PFC and adaptive routing. Constructive versus "
                            "reactive."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Subnet management",
        blurb=(
            "One brain maps the fabric and programs every route — then "
            "leaves the data path."
        ),
        limits="One active SM per fabric (with standbys)",
        region_ids=["manager"],
        options=[
            CatalogOption(
                id="ufm",
                name="NVIDIA UFM (Unified Fabric Manager)",
                summary=(
                    "The subnet manager plus fleet telemetry: topology, "
                    "routes, cable health, and congestion analytics."
                ),
                details=(
                    L(
                        standard=(
                            "UFM hosts the subnet manager — "
                            + term("subnet manager", "the process that discovers the fabric, assigns addresses, computes every forwarding table, and installs them")
                            + " — and wraps it in operations tooling: cable and "
                            "transceiver health, congestion telemetry, predictive "
                            "maintenance. It runs beside the fabric, not in the data "
                            "path; standby instances take over management if it fails, "
                            "and traffic never notices. The twin's trace dwells on its "
                            "route computation because that work grows with fabric "
                            "size; the timing is illustrative."
                        ),
                        novice=(
                            "UFM is NVIDIA's management software for an InfiniBand "
                            "network. Its core is the subnet manager. That is the "
                            "program that finds every device on the network, gives "
                            "each one an address, works out the route every piece of "
                            "data should take, and loads those routes into the "
                            "switches. Around that, UFM adds tools for the people "
                            "running the network: checks on the health of cables and "
                            "the optical modules at their ends, measurements of "
                            "congestion, and warnings about parts likely to fail. UFM "
                            "runs on a computer beside the network. No data passes "
                            "through it. If it fails, a standby copy takes over the "
                            "managing, and the data keeps flowing without noticing. "
                            "This twin's sequence spends some time on the step where "
                            "UFM works out the routes, because that job gets bigger "
                            "as the network grows. The time shown for it is "
                            "illustrative."
                        ),
                        expert=(
                            "Hosts the subnet manager (discovery, addressing, "
                            "forwarding tables) plus operations tooling: cable and "
                            "transceiver health, congestion telemetry, predictive "
                            "maintenance. Out of the data path; standby instances "
                            "take over and traffic never notices. The trace dwells on "
                            "route computation because it grows with fabric size; "
                            "timing is illustrative."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="embedded-sm",
                name="Embedded subnet manager",
                summary=(
                    "The SM run on a switch itself — right-sized for "
                    "small fabrics and edge pods."
                ),
                details=(
                    L(
                        standard=(
                            "Small fabrics — a rack or two of nodes — can run "
                            "the subnet manager directly on a switch's "
                            "management CPU instead of dedicating a UFM host. "
                            "Same protocol, same central authority, none of the "
                            "fleet analytics; the honest option when the fabric "
                            "is eight cables and a dashboard would outnumber "
                            "the switches."
                        ),
                        novice=(
                            "A small network, a rack or two of machines, does not "
                            "need a separate computer running UFM. The subnet "
                            "manager, the program that plans every route, can run on "
                            "the small management processor inside one of the "
                            "switches. It follows the same rules and is still the "
                            "single authority for the network. What it lacks is the "
                            "analysis tools meant for large installations. It is the "
                            "sensible choice when the whole network is eight cables, "
                            "and a management dashboard would be a bigger thing than "
                            "the network it watches."
                        ),
                        expert=(
                            "Small fabrics can run the SM on a switch's management "
                            "CPU. Same protocol and central authority, no fleet "
                            "analytics; the right option when the fabric is eight "
                            "cables."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="in-network-compute",
        name="In-network computing",
        blurb=(
            "The switch as part of the calculator: reductions computed "
            "as the data travels."
        ),
        limits="SHARP engines per switch ASIC; trees span the fabric",
        region_ids=_SPINE_REGIONS + _LEAF_REGIONS,
        options=[
            CatalogOption(
                id="sharp",
                name="SHARP v4 (in-fabric reductions)",
                summary=(
                    "All-reduce arithmetic in the switch ASICs — data "
                    "crosses once, pre-summed."
                ),
                details=(
                    L(
                        standard=(
                            "SHARP (Scalable Hierarchical Aggregation and Reduction "
                            "Protocol) "
                            + term("SHARP", "builds a reduction tree through the switches: leaves add their racks' gradient streams, spines merge partial sums, and one result multicasts back down")
                            + ". Raw traffic falls while effective all-reduce throughput "
                            "rises — the twin's sharp step shows the counters "
                            "crossing. NCCL and MPI both offload to it transparently. "
                            "This is the qualitative capability the SN6000 twin's "
                            "Ethernet fabric does not claim: not moving bytes faster, "
                            "but moving fewer bytes because the network did the math."
                            " By this twin's estimates the gain is about 2 times for "
                            "large messages and far more for small ones, for a job "
                            "that gets an aggregation tree (the When SHARP pays page)."
                        ),
                        novice=(
                            "SHARP stands for Scalable Hierarchical Aggregation and "
                            "Reduction Protocol. It lets the switches do arithmetic. "
                            "When many graphics processors (GPUs) train one AI model, "
                            "they repeatedly have to add up numbers that each of them "
                            "has calculated, called gradients. With SHARP, the switch "
                            "at the top of each rack (a leaf) adds up the numbers "
                            "from its own rack. The switches in the layer above (the "
                            "spines) add those partial totals together. Then the "
                            "single result is sent back down to everyone. Less data "
                            "travels across the network, and yet the adding-up, known "
                            "as an all-reduce, finishes faster. In this twin's SHARP "
                            "step you can watch the two counters cross. The common "
                            "software libraries for this work, NCCL for GPUs and MPI "
                            "for scientific programs, both use SHARP without the user "
                            "having to change anything. The Ethernet network in the "
                            "SN6000 twin does not claim this ability. The gain is not "
                            "that bytes move faster. It is that fewer bytes move, "
                            "because the network did the sums."
                            " How much faster depends on the job. This twin "
                            "estimates about twice as fast for big batches of numbers "
                            "and much more than that for small ones. A switch can do "
                            "this for only a few jobs at a time, so a job has to be "
                            "given a place first. The When SHARP pays page shows the "
                            "sums."
                        ),
                        expert=(
                            "Builds a reduction tree through the switches: leaves sum "
                            "their racks' gradient streams, spines merge partial "
                            "sums, one result multicasts down. Raw traffic falls "
                            "while effective all-reduce throughput rises; the sharp "
                            "step shows the counters crossing. NCCL and MPI offload "
                            "transparently. Fewer bytes, not faster bytes: what the "
                            "SN6000 twin's Ethernet fabric does not claim."
                            " Estimated gain about 2x on large messages, more on "
                            "small, given a tree slot."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="host-collectives",
                name="Host-based collectives (fallback)",
                summary=(
                    "The classical path: endpoints do all the "
                    "arithmetic, the fabric only carries."
                ),
                details=(
                    L(
                        standard=(
                            "Without SHARP, collective libraries run "
                            "ring or tree all-reduce entirely on the "
                            "endpoints: every gradient crosses the fabric "
                            "twice (up as inputs, down as results) and the "
                            "GPUs spend cycles adding. It works everywhere — "
                            "it is how the twin's collective step runs before "
                            "the sharp step — and its cost is exactly what "
                            "SHARP exists to delete."
                        ),
                        novice=(
                            "Without SHARP, the adding-up is done entirely by the "
                            "machines at the ends of the network. The software passes "
                            "the numbers around from machine to machine, in a ring or "
                            "a tree pattern, until everyone has the total. Every "
                            "number crosses the network twice: once on the way up as "
                            "something to be added, and once on the way down as part "
                            "of the result. The graphics processors also have to "
                            "spend time doing the additions themselves. This method "
                            "works on any network. It is how the collective step in "
                            "this twin's sequence runs, before the SHARP step. And "
                            "its cost is exactly what SHARP was made to remove."
                        ),
                        expert=(
                            "Ring or tree all-reduce on the endpoints: every gradient "
                            "crosses the fabric twice and the GPUs spend cycles "
                            "adding. Works everywhere, is how the collective step "
                            "runs before the sharp step, and is the cost SHARP "
                            "deletes."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="endpoints",
        name="Endpoints & adapters",
        blurb="The fabric ends at a SuperNIC in every node — one port per GPU.",
        limits="Up to one 800 Gb/s port per GPU; Horizon reports 800 Gb/s per GPU node",
        region_ids=_ENDPOINT_REGIONS,
        options=[
            CatalogOption(
                id="connectx8",
                name="ConnectX-8 SuperNIC",
                summary=(
                    "800 Gb/s InfiniBand per adapter, RDMA and GPUDirect "
                    "— the host CPU never touches a tensor."
                ),
                details=(
                    L(
                        standard=(
                            "The ConnectX-8 SuperNIC terminates the fabric in "
                            "every node: RDMA (remote direct memory access) "
                            "moves data between GPU memories without the host "
                            "CPU, and GPUDirect lets the NIC read and write HBM "
                            "directly. One adapter per GPU is the same design "
                            "signature the XE9680 twin draws as paired rows — "
                            "every accelerator with its own private on-ramp, no "
                            "queueing behind siblings."
                        ),
                        novice=(
                            "The ConnectX-8 SuperNIC is the network adapter in each "
                            "machine, the part where the network ends and the machine "
                            "begins. It uses a technique called RDMA, remote direct "
                            "memory access, to move data straight from the memory of "
                            "a graphics processor (GPU) in one machine to the memory "
                            "of a GPU in another. The machine's main processor is not "
                            "involved. A related feature, GPUDirect, lets the adapter "
                            "read and write the GPU's own fast memory (HBM) directly. "
                            "There is one adapter for every GPU. The XE9680 twin in "
                            "this repo draws the same arrangement as rows of pairs. "
                            "Each GPU has its own private way onto the network and "
                            "never has to wait in a queue behind the others."
                        ),
                        expert=(
                            "Terminates the fabric in every node: RDMA between GPU "
                            "memories with no host CPU, GPUDirect straight to HBM. "
                            "One adapter per GPU, the design the XE9680 twin draws as "
                            "paired rows: a private on-ramp per accelerator."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="bluefield3",
                name="BlueField-3 DPU",
                summary=(
                    "An adapter with its own Arm cores for storage, "
                    "isolation, and services traffic."
                ),
                details=(
                    L(
                        standard=(
                            "A DPU (data processing unit) is a NIC that runs "
                            "software: storage access, tenant isolation, and "
                            "telemetry execute on the adapter instead of the "
                            "host. In a shared academic machine it keeps "
                            "management and storage traffic off the compute "
                            "rails; the per-GPU ConnectX ports move tensors "
                            "while the DPU moves everything else."
                        ),
                        novice=(
                            "A DPU, data processing unit, is a network adapter that "
                            "can run software of its own. Jobs such as reaching "
                            "storage, keeping different users' work separate, and "
                            "collecting measurements run on the adapter and not on "
                            "the machine's main processor. In a machine shared by "
                            "many researchers, this keeps management traffic and "
                            "storage traffic off the links that are meant for "
                            "computing. The ConnectX adapters, one per graphics "
                            "processor, carry the data of the calculation itself. The "
                            "DPU carries everything else."
                        ),
                        expert=(
                            "A NIC that runs software: storage access, tenant "
                            "isolation and telemetry on the adapter. In a shared "
                            "machine it keeps management and storage traffic off the "
                            "compute rails; ConnectX ports move tensors, the DPU "
                            "moves everything else."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="optics",
        name="Optics & cabling",
        blurb=(
            "At 800 Gb/s the cable plant is a first-class engineering "
            "problem, not an accessory."
        ),
        limits="Thousands of transceivers at Horizon scale",
        region_ids=["optics"],
        options=[
            CatalogOption(
                id="osfp-optics",
                name="OSFP twin-port optics",
                summary=(
                    "The workhorse: two 800 Gb/s ports per OSFP cage, "
                    "fibre runs between tiers."
                ),
                details=(
                    L(
                        standard=(
                            "OSFP (octal small form-factor pluggable) "
                            "transceivers carry the 800 Gb/s links between "
                            "tiers over fibre. At fabric scale their power "
                            "draw and failure rate are budget lines of their "
                            "own — thousands of transceivers, each a small "
                            "laser — which is why UFM tracks per-cable health "
                            "and why co-packaged optics (lasers moved onto the "
                            "switch package) is the direction the SN6000 twin's "
                            "catalog also points."
                        ),
                        novice=(
                            "Between the layers of switches, data travels as light "
                            "through glass fibre. At each end of a fibre is a plug-in "
                            "module called a transceiver that turns electrical "
                            "signals into light and back again. These ones are in a "
                            "format called OSFP and carry the 800 gigabit per second "
                            "links. A large network has thousands of them, and each "
                            "contains a small laser. Added together, the electricity "
                            "they use and the rate at which they fail are big enough "
                            "to need their own lines in the budget. That is why UFM, "
                            "the management software, keeps track of the health of "
                            "every cable. It is also why the industry is moving "
                            "towards co-packaged optics, where the lasers are built "
                            "into the switch chip's own package. The catalog of the "
                            "SN6000 twin points in the same direction."
                        ),
                        expert=(
                            "OSFP transceivers carry the 800 Gb/s inter-tier links "
                            "over fibre. Thousands of small lasers make power and "
                            "failure rate budget lines, hence UFM's per-cable health "
                            "tracking and the move toward co-packaged optics that the "
                            "SN6000 twin's catalog also notes."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="dac-copper",
                name="Passive copper (in-rack)",
                summary=(
                    "Short runs skip the lasers: cheaper, cooler, more "
                    "reliable — where distance allows."
                ),
                details=(
                    L(
                        standard=(
                            "Leaf-to-node runs inside a rack are short enough "
                            "for passive copper, which has no laser to fail "
                            "and no transceiver watts to pay. The rule of "
                            "thumb across this repo's fabric twins: copper "
                            "wherever geometry permits (the XE9712's NVLink "
                            "cartridge is the extreme case), optics only where "
                            "distance forces them."
                        ),
                        novice=(
                            "Inside one rack, the cables from the rack's switch to "
                            "its machines are short. Short runs can use plain copper "
                            "cables with no electronics in them, called passive "
                            "copper or DAC. A copper cable has no laser that can "
                            "fail, and no optical module using electricity at each "
                            "end. The same rule of thumb appears in every network "
                            "twin in this repo. Use copper wherever the distances "
                            "allow it, and use optical fibre only where the distance "
                            "leaves no choice. The most extreme example of copper is "
                            "the NVLink cartridge in the XE9712 twin."
                        ),
                        expert=(
                            "In-rack leaf-to-node runs are short enough for passive "
                            "copper: no laser to fail, no transceiver watts. The "
                            "repo-wide rule: copper where geometry permits (the "
                            "XE9712's NVLink cartridge is the extreme), optics only "
                            "where distance forces them."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling",
        name="Switch cooling",
        blurb="The network joined the liquid loop when its ASICs got GPU-dense.",
        limits="Liquid-cooled Q3400-LD drawn; air-cooled Q3400-RA and Q3200 also ship",
        region_ids=["cooling"],
        options=[
            CatalogOption(
                id="liquid-chassis",
                name="Liquid-cooled spine chassis",
                summary=(
                    "Cold plates on the switch ASICs, plumbed to the "
                    "same loop as the GPU racks."
                ),
                details=(
                    L(
                        standard=(
                            "A Q3400 spine moves 115.2 Tb/s through one "
                            "chassis. NVIDIA offers it air-cooled as well, but "
                            "the liquid-cooled Q3400-LD puts the switch ASICs "
                            "on cold plates — the same CDU-and-manifold story "
                            "the IR7000 twin tells for compute, extended to the "
                            "network. Illustrative: a machine room that is "
                            "already liquid-cooled can plumb its spines like "
                            "its racks; which variant Horizon uses is not "
                            "published."
                        ),
                        novice=(
                            "One Q3400 switch in the top layer of the network carries "
                            "115.2 terabits per second through a single box, and that "
                            "makes a lot of heat. NVIDIA also sells the switch cooled "
                            "by air. In the liquid-cooled model, the Q3400-LD, the "
                            "switch's main chips sit against metal plates with "
                            "coolant flowing through them, called cold plates. The "
                            "same equipment that cools the computing racks with "
                            "liquid, described in the IR7000 twin, is extended to the "
                            "network. As an illustration: a machine room that already "
                            "has liquid cooling can connect its switches to the pipes "
                            "in the same way as its racks. Which model the Horizon "
                            "supercomputer uses has not been published."
                        ),
                        expert=(
                            "A Q3400 spine moves 115.2 Tb/s through one chassis. "
                            "Air-cooled is available; the Q3400-LD cold-plates the "
                            "ASICs, extending the IR7000 twin's CDU-and-manifold "
                            "story to the network. Illustrative; Horizon's variant is "
                            "not published."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="delivery",
        name="Delivery & integration",
        blurb=(
            "How a fabric this size actually arrives: in Dell's "
            "factory-integrated racks, pre-cabled and burned in."
        ),
        limits="Fabric delivered with the racks it joins",
        options=[
            CatalogOption(
                id="irss",
                name="Dell IRSS (Integrated Rack Scalable Systems)",
                summary=(
                    "Racks arrive with leaves installed and cabled; "
                    "on-site work is spine uplinks and validation."
                ),
                details=(
                    L(
                        standard=(
                            "Dell's factory integration puts the leaf switches, "
                            "node cabling, and (for liquid racks) the plumbing "
                            "in before delivery — the same program behind the "
                            "XE9712 rack twin and TACC's Horizon build. "
                            "On-site, a fabric of thousands of cables reduces "
                            "to running spine uplinks, then letting the subnet "
                            "manager sweep and validate what the factory "
                            "built."
                        ),
                        novice=(
                            "IRSS is Dell's program for assembling whole racks in its "
                            "factory. The switch at the top of each rack, the cables "
                            "to every machine, and, for liquid-cooled racks, the "
                            "pipes are all fitted before the rack is delivered. The "
                            "same program is behind the rack in the XE9712 twin and "
                            "behind TACC's Horizon supercomputer. On site, a network "
                            "with thousands of cables comes down to a much smaller "
                            "job. The crew connects the links from each rack up to "
                            "the top layer of switches. Then the subnet manager, the "
                            "program that plans the routes, scans the network and "
                            "confirms that what the factory built is correct."
                        ),
                        expert=(
                            "Factory integration fits leaf switches, node cabling and "
                            "liquid plumbing before delivery; the program behind the "
                            "XE9712 rack twin and Horizon. On site, the work reduces "
                            "to spine uplinks and a subnet-manager sweep to validate "
                            "the factory build."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="fabric-services",
                name="Fabric design & validation services",
                summary=(
                    "Topology sizing, cable plans, and acceptance runs "
                    "before the machine is handed over."
                ),
                details=(
                    L(
                        standard=(
                            "A supercomputer fabric is commissioned, not "
                            "plugged in: topology sizing against the workload "
                            "mix, cable-length planning, and acceptance "
                            "testing — sweeping the fabric, driving synthetic "
                            "collectives and incasts, and comparing measured "
                            "bandwidth against the design — before handover. "
                            "The twin's burst step is a one-screen version of "
                            "an acceptance test."
                        ),
                        novice=(
                            "The network of a supercomputer is not simply plugged in "
                            "and switched on. It goes through a formal process of "
                            "being brought into service, called commissioning. First "
                            "the layout is sized to suit the mix of work expected, "
                            "and the lengths of the cables are planned. Before the "
                            "system is handed over, it is put through acceptance "
                            "tests. The network is scanned. Artificial traffic is "
                            "driven through it, including the group calculations that "
                            "AI jobs use and sudden surges where many senders aim at "
                            "one receiver. The speeds measured are then compared with "
                            "what the design promised. The burst step in this twin's "
                            "sequence is a small version of such a test that fits on "
                            "one screen."
                        ),
                        expert=(
                            "Commissioned, not plugged in: topology sizing, "
                            "cable-length planning and acceptance testing (sweep, "
                            "synthetic collectives and incasts, measured against "
                            "design bandwidth) before handover. The twin's burst step "
                            "is a one-screen acceptance test."
                        ),
                    )
                ),
            ),
        ],
    ),
]
