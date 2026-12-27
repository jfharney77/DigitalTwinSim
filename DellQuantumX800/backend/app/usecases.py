"""Use-case build sheets for the Quantum-X800 twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). Quantities and outcomes are illustrative, anchored
to the public reporting cited in anatomy.py."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="tacc-horizon",
        title="An academic frontier system: TACC Horizon's interconnect",
        summary=(
            "The sourced deployment: Quantum-X800 joining Dell IRSS Grace "
            "Blackwell racks — 4,000 GPUs, one million CPU cores, 300 "
            "petaflops, and a workload mix no one can predict."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "Horizon (announced November 2025) is the largest academic "
                        "supercomputer in the US, and its interconnect is named in "
                        "the announcement: NVIDIA Quantum-X800 InfiniBand joining "
                        "Dell IRSS racks of direct-liquid-cooled Grace Blackwell "
                        "nodes. The choice follows from what an academic machine "
                        "is. A cloud training cluster serves one workload it "
                        "understands completely; a national research system serves "
                        "thousands of allocations it has never seen — MPI codes "
                        "from the 1990s, fresh PyTorch, and everything between — "
                        "so the fabric must be non-blocking, general, and "
                        "deterministic rather than tuned to one traffic pattern."
                    ),
                    novice=(
                        "Horizon was announced in November 2025 and is the "
                        "largest university supercomputer in the United States. "
                        "The announcement names the network that connects it: "
                        "NVIDIA Quantum-X800 InfiniBand, joining racks of "
                        "liquid-cooled Grace Blackwell machines that Dell "
                        "assembles in its factory under its IRSS program. The "
                        "choice follows from what a university machine is for. A "
                        "cluster in a commercial cloud that trains AI models runs "
                        "one kind of work, and its owners understand that work "
                        "completely. A national research system serves thousands "
                        "of research projects it has never seen before. Some run "
                        "scientific programs from the 1990s written with MPI, the "
                        "standard toolkit for programs that span many machines. "
                        "Some run brand-new AI software written with PyTorch. "
                        "Others are anything in between. So the network cannot be "
                        "tuned for one pattern of traffic. It has to let any "
                        "machines talk at full speed at once, suit any kind of "
                        "work, and behave the same way every time."
                    ),
                    expert=(
                        "Horizon (announced November 2025), the largest US "
                        "academic supercomputer, names its interconnect: "
                        "Quantum-X800 InfiniBand joining Dell IRSS racks of "
                        "direct-liquid-cooled Grace Blackwell nodes. A national "
                        "research system serves thousands of unseen allocations, "
                        "1990s MPI to fresh PyTorch, so the fabric must be "
                        "non-blocking, general and deterministic."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "InfiniBand is the incumbent grammar of that world. The "
                        "MPI stacks, schedulers, and operational muscle of "
                        "academic HPC grew up on subnet managers and RDMA verbs; "
                        "TACC's own Frontera and Vista run on it. "
                        "Horizon extends the tradition to the AI era: SHARP "
                        "accelerates both an MPI_Allreduce and an NCCL gradient "
                        "exchange, credit-based transport gives the fortnight-long "
                        "climate run and the overnight fine-tune the same "
                        "zero-loss floor, and the centrally computed routes make "
                        "performance reproducible — which, for a machine whose "
                        "product is published science, is a feature of the "
                        "instrument itself."
                    ),
                    novice=(
                        "InfiniBand is the kind of network that this world "
                        "already speaks. The scientific software, the systems "
                        "that queue and start jobs, and the hands-on experience "
                        "of the staff in university computing all grew up with "
                        "it. TACC's own earlier systems, Frontera and Vista, run "
                        "on it. Horizon carries that tradition into the age of "
                        "AI. SHARP, the feature that lets switches do arithmetic, "
                        "speeds up the adding-up step both in traditional "
                        "scientific programs and in AI training. The rule that "
                        "nothing is sent until the receiver has room gives a "
                        "climate simulation that runs for two weeks, and an AI "
                        "job that runs overnight, the same guarantee that no data "
                        "is lost. And since one central program works out every "
                        "route, the same job performs the same way each time it "
                        "runs. For a machine whose product is published science, "
                        "being repeatable is a quality of the instrument itself."
                    ),
                    expert=(
                        "InfiniBand is the incumbent: MPI stacks, schedulers and "
                        "operations grew up on subnet managers and RDMA verbs, "
                        "and Frontera and Vista run on it. Horizon extends that: "
                        "SHARP accelerates MPI_Allreduce and NCCL alike, credits "
                        "give every job the same zero-loss floor, and central "
                        "routing makes performance reproducible."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="quantum-x800", qty=8,
                rationale=(
                    "The generation the Horizon announcement names — "
                    "spine capacity for a 4,000-GPU fat tree."
                ),
            ),
            UseCaseItem(
                category_id="topology", option_id="fat-tree", qty=1,
                rationale=(
                    "Unknowable workload mix — full bisection for any "
                    "traffic pattern, not one tuned pattern."
                ),
            ),
            UseCaseItem(
                category_id="management", option_id="ufm", qty=1,
                rationale=(
                    "One brain for a campus-scale fabric, plus the cable "
                    "telemetry thousands of transceivers demand."
                ),
            ),
            UseCaseItem(
                category_id="in-network-compute", option_id="sharp", qty=1,
                rationale=(
                    "Accelerates MPI and NCCL collectives alike — both "
                    "communities share the machine."
                ),
            ),
            UseCaseItem(
                category_id="endpoints", option_id="connectx8", qty=2000,
                rationale=(
                    "TACC's user guide gives 2,000 Grace Blackwell nodes, "
                    "each on a full 800 Gb/s link; the adapter model is "
                    "not published, so ConnectX-8 is inferred."
                ),
            ),
            UseCaseItem(
                category_id="delivery", option_id="irss", qty=1,
                rationale=(
                    "The fabric arrives inside Dell's factory-integrated "
                    "racks — Horizon's stated delivery model."
                ),
            ),
        ],
        outcomes=[
            Stat(label="System", value="300 PF · 4,000 GPUs · 1M CPU cores"),
            Stat(label="Fabric", value="Quantum-X800, fat tree with no oversubscription (TACC)"),
            Stat(label="Lineage", value="10× Frontera — same InfiniBand grammar"),
        ],
    ),
    UseCase(
        id="ai-factory-ib",
        title="A training factory that chose InfiniBand",
        summary=(
            "The other fork of the AI Factory: XE9680-class fleets on NDR/XDR "
            "rails with SHARP, where the Colossus estate chose Spectrum-X."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "Dell's AI Factory ships both fabrics, and the fork is "
                        "real: xAI's Colossus put its XE9680 fleet on Spectrum-X "
                        "Ethernet (the SN6000 twin's story), while operators with "
                        "InfiniBand roots — national labs turned model shops, HPC "
                        "cloud providers — buy the same servers on Quantum rails. "
                        "The per-GPU adapter design carries over unchanged; what "
                        "changes is everything underneath it: routes programmed "
                        "instead of converged, losslessness constitutional instead "
                        "of earned, and the all-reduce computed in the switches."
                    ),
                    novice=(
                        "Dell's AI Factory is sold with either kind of network, "
                        "and the choice between them is a real one. The company "
                        "xAI put the XE9680 servers of its Colossus system on "
                        "Spectrum-X Ethernet. That is the story the SN6000 twin "
                        "tells. Other operators come from an InfiniBand "
                        "background, such as national laboratories that now build "
                        "AI models, and cloud providers that specialize in "
                        "scientific computing. They buy the same servers and "
                        "connect them with Quantum InfiniBand switches. The "
                        "design with one network adapter for each graphics "
                        "processor is the same in both. What changes is "
                        "everything beneath it. The routes are worked out "
                        "centrally and loaded in, where Ethernet switches settle "
                        "them among themselves. Freedom from lost data is built "
                        "into the rules, where Ethernet has to earn it. And the "
                        "adding-up step of AI training is done inside the "
                        "switches."
                    ),
                    expert=(
                        "Dell's AI Factory ships both fabrics. Colossus put its "
                        "XE9680 fleet on Spectrum-X (the SN6000 twin); operators "
                        "with InfiniBand roots buy the same servers on Quantum "
                        "rails. The per-GPU adapter design carries over; "
                        "underneath, routes are programmed not converged, "
                        "losslessness is constitutional not earned, and the "
                        "all-reduce runs in the switches."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "A rail-optimized topology fits this buyer where it did "
                        "not fit Horizon: a single-tenant training factory knows "
                        "its traffic pattern completely, so it can wire GPU N of "
                        "every server to rail N, shorten cables, and spend the "
                        "savings on more endpoints. SHARP then removes a "
                        "fraction of the collective's bytes before they exist. "
                        "The honest summary of Ethernet-versus-InfiniBand at "
                        "this scale: operational familiarity and ecosystem "
                        "against determinism and in-network compute — a choice "
                        "of grammar, not of speed."
                    ),
                    novice=(
                        "Wiring in rails suits this buyer, although it did not "
                        "suit Horizon. A training site with a single owner knows "
                        "exactly what its traffic will look like. So it can "
                        "connect the same-numbered graphics processor (GPU) in "
                        "every server to the same switch, use shorter cables, and "
                        "spend what it saves on more machines. SHARP then goes "
                        "further and removes part of the data from the adding-up "
                        "step before that data is ever sent. Here is an honest "
                        "summary of the choice between Ethernet and InfiniBand at "
                        "this size. On one side is a technology most staff "
                        "already know, with a wide range of products around it. "
                        "On the other is a network that behaves the same way "
                        "every time and can do arithmetic itself. It is a choice "
                        "between two ways of working, and not a choice about "
                        "speed."
                    ),
                    expert=(
                        "Rail-optimized fits a single-tenant factory that knows "
                        "its traffic: GPU N to rail N, shorter cables, savings "
                        "into endpoints. SHARP then removes a fraction of "
                        "collective bytes. Ethernet versus InfiniBand at this "
                        "scale is familiarity and ecosystem against determinism "
                        "and in-network compute: grammar, not speed."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="quantum-x800", qty=16,
                rationale="XDR spines sized for a multi-thousand-GPU fleet.",
            ),
            UseCaseItem(
                category_id="topology", option_id="rail-optimized", qty=1,
                rationale=(
                    "Single-tenant, known traffic — rails trade "
                    "generality for cost the factory can keep."
                ),
            ),
            UseCaseItem(
                category_id="in-network-compute", option_id="sharp", qty=1,
                rationale="Gradient bytes deleted in-flight, every step.",
            ),
            UseCaseItem(
                category_id="endpoints", option_id="connectx8", qty=8192,
                rationale="One adapter per GPU across the fleet.",
            ),
            UseCaseItem(
                category_id="endpoints", option_id="bluefield3", qty=1024,
                rationale="Storage and control traffic kept off the compute rails.",
            ),
            UseCaseItem(
                category_id="cooling", option_id="liquid-chassis", qty=16,
                rationale="XDR spines join the same loop as the GPU racks.",
            ),
        ],
        outcomes=[
            Stat(label="Fleet", value="8,192 GPUs on XDR rails"),
            Stat(label="Collectives", value="SHARP-offloaded, every training step"),
            Stat(label="The fork", value="Determinism chosen over Ethernet familiarity"),
        ],
    ),
    UseCase(
        id="campus-hpc",
        title="A campus cluster carrying two communities",
        summary=(
            "Sixteen XE9680s on a small fat tree: the MPI old guard and "
            "the deep-learning lab share one fabric without knowing it."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "Most InfiniBand is not a frontier system. The common "
                        "deployment is a campus or departmental cluster — a few "
                        "racks, a two-tier tree, an embedded subnet manager — "
                        "where the physics group's decades-old MPI code and the "
                        "ML lab's PyTorch jobs schedule onto the same nodes. "
                        "InfiniBand's virtue here is that neither community has "
                        "to think about it: verbs and RDMA look identical to "
                        "both stacks, and the credit-based floor means a "
                        "misbehaving job can congest the fabric but cannot make "
                        "it lose anyone else's packets."
                    ),
                    novice=(
                        "Most InfiniBand networks are not in record-breaking "
                        "systems. The common case is a cluster belonging to a "
                        "university or a single department. It has a few racks, "
                        "two layers of switches, and the route-planning program "
                        "(the subnet manager) running inside one of the switches. "
                        "On it, the physics group's decades-old scientific code "
                        "and the machine-learning lab's AI jobs take turns on the "
                        "same machines. The good thing about InfiniBand here is "
                        "that neither group has to think about it. The way "
                        "software asks the network to move data looks the same to "
                        "both kinds of program. And the rule that nothing is sent "
                        "until the receiver has room sets a floor under everyone. "
                        "A badly behaved job can slow the network down. It cannot "
                        "cause anybody else's data to be lost."
                    ),
                    expert=(
                        "Most InfiniBand is a campus or departmental cluster: a "
                        "few racks, a two-tier tree, an embedded SM, with old MPI "
                        "codes and PyTorch jobs sharing nodes. Verbs and RDMA "
                        "look identical to both stacks, and the credit floor "
                        "means a misbehaving job can congest the fabric but "
                        "cannot lose others' packets."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The build stays deliberately modest: Quantum-2 leaves "
                        "are plentiful and cheap on the secondary market, copper "
                        "runs in-rack skip transceiver costs, and the embedded "
                        "SM spares a management host. The architecture is "
                        "byte-for-byte the one Horizon runs — sweep, program, "
                        "credits, SHARP — which is the point of the twin's "
                        "story: the grammar scales down as faithfully as it "
                        "scales up."
                    ),
                    novice=(
                        "The build is kept modest on purpose. Switches of the "
                        "previous generation, Quantum-2, are easy to find "
                        "second-hand at low prices. Copper cables inside each "
                        "rack avoid the cost of optical modules. Running the "
                        "subnet manager inside a switch saves buying a separate "
                        "management computer. Yet the way the network operates is "
                        "exactly the way Horizon's does: scan the network, load "
                        "the routes, grant space before sending, and add up in "
                        "the switches. That is the point of this twin's story. "
                        "The design works the same when scaled down as it does "
                        "when scaled up."
                    ),
                    expert=(
                        "Deliberately modest: Quantum-2 leaves from the secondary "
                        "market, in-rack copper, an embedded SM. The architecture "
                        "is byte-for-byte Horizon's (sweep, program, credits, "
                        "SHARP): the grammar scales down as faithfully as up."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="quantum-2", qty=6,
                rationale=(
                    "NDR is the campus workhorse — same architecture, "
                    "budget-friendly."
                ),
            ),
            UseCaseItem(
                category_id="topology", option_id="fat-tree", qty=1,
                rationale="Two communities, unknowable mix — stay general.",
            ),
            UseCaseItem(
                category_id="management", option_id="embedded-sm", qty=1,
                rationale="A rack-scale fabric does not justify a UFM host.",
            ),
            UseCaseItem(
                category_id="in-network-compute", option_id="host-collectives", qty=1,
                rationale=(
                    "Honest default at this scale; SHARP arrives with "
                    "the next refresh."
                ),
            ),
            UseCaseItem(
                category_id="optics", option_id="dac-copper", qty=64,
                rationale="In-rack copper: no lasers to fail, no watts to pay.",
            ),
        ],
        outcomes=[
            Stat(label="Cluster", value="16 nodes · 128 GPUs · 2 racks"),
            Stat(label="Communities", value="MPI and NCCL on one fabric, unaware"),
            Stat(label="Grammar", value="Identical to Horizon's, scaled down"),
        ],
    ),
]
