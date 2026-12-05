"""Use-case build sheets for the XE8812 twin: backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). Only the first use case is a sourced deployment
(NERSC's Doudna, named in Dell's June 22, 2026 release); the other two are
representative. Quantities and outcomes are illustrative."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="doudna-nersc",
        title="Doudna: a national lab's next flagship supercomputer",
        summary=(
            "Sourced: Dell, NVIDIA and NERSC are building Doudna at Lawrence "
            "Berkeley National Laboratory on XE8812 with Vera Rubin NVL4 and "
            "Quantum-X800 InfiniBand."
        ),
        narrative=[
            L(
                standard=(
                    "Dell's June 22, 2026 release names Doudna, the next flagship "
                    "U.S. Department of Energy supercomputer at NERSC (the "
                    "National Energy Research Scientific Computing Center, at "
                    "Lawrence Berkeley National Laboratory), as built on PowerEdge "
                    "XE8812 servers with Vera Rubin NVL4 and NVIDIA Quantum-X800 "
                    "InfiniBand networking. NERSC serves thousands of researchers "
                    "across climate, materials, fusion, biology and physics, and "
                    "their codes are the reason for the platform's shape: most "
                    "are decomposed across many nodes with MPI (the Message "
                    "Passing Interface), and many still depend on FP64."
                ),
                novice=(
                    "Dell's announcement of June 22, 2026 names a customer: Doudna, "
                    "the next flagship supercomputer of the U.S. Department of "
                    "Energy. It will sit at NERSC, the National Energy Research "
                    "Scientific Computing Center, at Lawrence Berkeley National "
                    "Laboratory. Dell says it is built on PowerEdge XE8812 servers "
                    "with Vera Rubin NVL4 boards and NVIDIA Quantum-X800 InfiniBand "
                    "networking. NERSC serves thousands of researchers in climate, "
                    "materials, fusion, biology and physics, and their programs "
                    "explain the shape of this machine. Most of those programs split "
                    "a big problem across many computers that swap messages using a "
                    "standard called MPI, the Message Passing Interface. Many still "
                    "depend on FP64, arithmetic that keeps numbers to about sixteen "
                    "digits."
                ),
                expert=(
                    "Dell's June 22, 2026 release names Doudna, DOE's next flagship "
                    "at NERSC (Lawrence Berkeley), on XE8812 with Vera Rubin NVL4 and "
                    "Quantum-X800 InfiniBand. NERSC's thousands of users run "
                    "MPI-decomposed codes, many FP64-dependent, and that sets the "
                    "platform's shape."
                ),
            ),
            L(
                standard=(
                    "For that workload a four-GPU NVLink domain is not a "
                    "limitation to work around, it is the natural node. A "
                    "domain holds one rank's subdomain; halos and reductions "
                    "cross the InfiniBand fabric, which is lossless by "
                    "construction. The fanless design matters as much: a "
                    "national lab's energy bill and water loop are planned years "
                    "ahead, and a rack whose every watt leaves in one pipe is a "
                    "rack whose heat can be measured exactly and rejected with "
                    "warm water. The system size and schedule are NERSC's to "
                    "announce; the quantities below are illustrative."
                ),
                novice=(
                    "For that kind of work, a group of only four tightly linked GPUs "
                    "is not a shortcoming to get around. It is the natural building "
                    "block. Each group works on one piece of the problem. The data "
                    "that neighbouring pieces must share, and the totals collected "
                    "across all of them, travel over the InfiniBand network, which is "
                    "built so that it never drops data. Having no fans matters just "
                    "as much. A national laboratory plans its electricity bill and "
                    "its cooling water years ahead. When every watt of a rack's heat "
                    "leaves through one pipe, that heat can be measured exactly and "
                    "carried away with warm water. How big the system is and when it "
                    "arrives are for NERSC to announce. The quantities below are "
                    "illustrative."
                ),
                expert=(
                    "A four-GPU NVLink domain is the natural node: one rank's "
                    "subdomain per domain, halos and reductions over lossless "
                    "InfiniBand. Fanless matters as much: all heat in one pipe is "
                    "exactly measurable and rejectable with warm water. Size and "
                    "schedule are NERSC's to announce; quantities are illustrative."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="xe8812-powerrack-9100", qty=1,
                rationale="Per rack; Doudna's rack count is not part of Dell's release (illustrative quantity).",
            ),
            UseCaseItem(
                category_id="nvl4-board", option_id="vr-nvl4", qty=36,
                rationale="36 boards is the 144-GPU rack Dell describes (144 ÷ 4).",
            ),
            UseCaseItem(
                category_id="scale-out", option_id="cx9-quantum-x800", qty=36,
                rationale="Dell names Quantum-X800 InfiniBand for Doudna; NICs per board unpublished, so counted per board.",
            ),
            UseCaseItem(
                category_id="liquid-cooling", option_id="dlc-fanless", qty=1,
                rationale="Fanless, 100% direct liquid-cooled CPUs and GPUs, per Dell.",
            ),
            UseCaseItem(
                category_id="storage", option_id="parallel-fs", qty=1,
                rationale="Representative: an HPC centre's data lives on a parallel file system; Doudna's storage is not in Dell's release.",
            ),
        ],
        outcomes=[
            Stat(label="Deployment basis", value="Sourced: Dell press release, June 22, 2026"),
            Stat(label="GPUs per rack", value="Up to 144 (Dell)"),
            Stat(label="Heat to air", value="0 W per rack in this model (fanless)"),
        ],
    ),
    UseCase(
        id="warm-water-retrofit",
        title="A research centre that cannot add chillers",
        summary=(
            "Representative: a university HPC centre whose building has "
            "water but no room for more air handling."
        ),
        narrative=[
            L(
                standard=(
                    "A regional research centre runs an aging air-cooled cluster "
                    "and wants a GPU generation jump, but its machine room is at "
                    "its air-handling limit and the chiller plant cannot grow. An "
                    "air-cooled GPU system of the same size would add hundreds of "
                    "kilowatts of hot air the room cannot move. A fanless rack "
                    "adds none: every watt goes to the loop, and direct liquid "
                    "cooling can run warm enough that dry coolers on the roof "
                    "reject the heat for most of the year without chillers."
                ),
                novice=(
                    "A regional research centre runs an old cluster of computers "
                    "cooled by air and wants to move up to a new generation of GPUs. "
                    "But its machine room cannot move any more air, and its chiller "
                    "plant, the equipment that makes cold water for cooling, cannot "
                    "be made bigger. An air-cooled GPU system of the same size would "
                    "pour hundreds of kilowatts of hot air into a room that cannot "
                    "take it away. A rack with no fans adds none. Every watt goes "
                    "into the liquid loop. And direct liquid cooling can run warm "
                    "enough that simple dry coolers on the roof, which pass the heat "
                    "to outdoor air, can get rid of it for most of the year with no "
                    "chillers."
                ),
                expert=(
                    "The machine room is at its air-handling limit and the chiller "
                    "plant cannot grow. An air-cooled system would add hundreds of "
                    "kilowatts of hot air; a fanless rack adds none, and warm-water "
                    "DLC lets rooftop dry coolers reject the heat most of the year "
                    "without chillers."
                ),
            ),
            L(
                standard=(
                    "The trade is operational discipline. With no fans there is "
                    "no graceful degradation if a branch loses flow, so the site "
                    "invests in the commissioning and monitoring the trace dwells "
                    "on: leak and flow checks per branch, coolant chemistry, and "
                    "a power policy that refuses to run a board without verified "
                    "flow. This scenario is representative, not a published "
                    "deployment."
                ),
                novice=(
                    "What the centre gives in exchange is care in how it runs the "
                    "machine. With no fans, nothing takes over if one branch of pipe "
                    "loses its coolant flow. So the centre puts its effort into the "
                    "checks and the watching that the trace spends so long on: "
                    "testing every branch for leaks and flow, keeping the coolant "
                    "chemically right, and a rule that refuses to power a board "
                    "unless its flow has been confirmed. This scenario is a "
                    "representative example. It is not a published installation."
                ),
                expert=(
                    "The trade is operational discipline: no graceful degradation on "
                    "lost flow, so per-branch leak and flow checks, coolant "
                    "chemistry, and a no-verified-flow, no-power policy. "
                    "Representative, not a published deployment."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="xe8812-powerrack-9100", qty=2,
                rationale="Two racks, 288 GPUs: a large step for a regional centre (illustrative).",
            ),
            UseCaseItem(
                category_id="liquid-cooling", option_id="cdu", qty=2,
                rationale="Coolant plant per rack in this sketch; Dell has not published in-rack versus in-row.",
            ),
            UseCaseItem(
                category_id="leak-flow", option_id="per-branch-sensing", qty=72,
                rationale="One check per board branch, 36 per rack (this twin's model).",
            ),
            UseCaseItem(
                category_id="management", option_id="idrac-openmanage", qty=2,
                rationale="Flow-gated power policy enforced through the management stack.",
            ),
            UseCaseItem(
                category_id="scale-out", option_id="cx9-quantum-x800", qty=72,
                rationale="InfiniBand for MPI jobs, per board (illustrative).",
            ),
        ],
        outcomes=[
            Stat(label="New heat into the room", value="~0 kW (fanless; illustrative)"),
            Stat(label="Heat to the water loop", value="~600 kW at full load (illustrative)"),
            Stat(label="Basis", value="Representative scenario"),
        ],
    ),
    UseCase(
        id="nvl4-vs-nvl72",
        title="Choosing NVL4 over NVL72 for mixed science and AI",
        summary=(
            "Representative: a sovereign science programme weighs one giant "
            "NVLink domain against many small ones and a fast fabric."
        ),
        narrative=[
            L(
                standard=(
                    "A national research programme must serve two communities: "
                    "simulation groups whose codes are MPI-decomposed and "
                    "FP64-heavy, and AI groups fine-tuning and serving models. An "
                    "NVL72 rack (the XE9712 twin) fuses 72 GPUs into one domain, "
                    "which is ideal for training a single very large model but "
                    "buys scale-up bandwidth the simulation codes cannot use. A "
                    "rack of 36 NVL4 domains gives every job a natural four-GPU "
                    "node, keeps the CPU-to-GPU ratio high (two Vera per four "
                    "Rubin), and puts the budget into the fabric that both "
                    "communities already use."
                ),
                novice=(
                    "A national research programme has two groups to serve. One runs "
                    "simulations: programs that split a problem across many computers "
                    "with MPI and lean heavily on FP64, high-precision arithmetic. "
                    "The other works on AI, adjusting and running models. An NVL72 "
                    "rack (this repo's XE9712 twin) joins 72 GPUs into one tightly "
                    "linked group. That is ideal for training a single very large AI "
                    "model, but it pays for fast GPU-to-GPU links that the simulation "
                    "programs cannot use. A rack of 36 NVL4 boards gives every job a "
                    "natural unit of four GPUs. It keeps plenty of general-purpose "
                    "processors on hand, two Vera CPUs for every four Rubin GPUs. And "
                    "it puts the money into the network that both groups already use."
                ),
                expert=(
                    "Two communities: MPI-decomposed, FP64-heavy simulation and AI "
                    "fine-tuning and serving. NVL72 (the XE9712 twin) is ideal for "
                    "one very large model but buys scale-up bandwidth simulation "
                    "cannot use. 36 NVL4 domains give a natural four-GPU node, a high "
                    "CPU-to-GPU ratio (two Vera per four Rubin) and budget for the "
                    "shared fabric."
                ),
            ),
            L(
                standard=(
                    "The honest cost is on the AI side: a model that needs more "
                    "than four GPUs' memory communicates over InfiniBand rather "
                    "than NVLink, which is slower per GPU. The programme accepts "
                    "that for its model sizes and keeps an NVL72 option for the "
                    "few jobs that need it. Representative scenario, not a "
                    "published deployment."
                ),
                novice=(
                    "The honest cost falls on the AI group. A model that needs more "
                    "memory than four GPUs hold has to send its data between boards "
                    "over the InfiniBand network and not over NVLink, the faster "
                    "private link, so each GPU gets less done. The programme accepts "
                    "that for the sizes of model it runs, and keeps the option of an "
                    "NVL72 rack for the few jobs that need one. This is a "
                    "representative scenario, not a published installation."
                ),
                expert=(
                    "The cost is on the AI side: a model beyond four GPUs' memory "
                    "communicates over InfiniBand, slower per GPU than NVLink. "
                    "Accepted for the programme's model sizes, with an NVL72 option "
                    "kept. Representative."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="xe8812-powerrack-9100", qty=4,
                rationale="Four racks, 576 GPUs, 144 NVL4 domains (illustrative).",
            ),
            UseCaseItem(
                category_id="nvl4-board", option_id="vr-nvl4", qty=144,
                rationale="The unit every job schedules onto: four GPUs, two CPUs.",
            ),
            UseCaseItem(
                category_id="gpu", option_id="rubin", qty=576,
                rationale="HBM4 capacity per GPU is what decides which models fit in one domain.",
            ),
            UseCaseItem(
                category_id="cpu", option_id="vera", qty=288,
                rationale="Two CPUs per four GPUs keeps pre- and post-processing on the node.",
            ),
            UseCaseItem(
                category_id="scale-out", option_id="cx9-spectrum-x", qty=144,
                rationale="Ethernet chosen here to share one network with general workloads (illustrative choice).",
            ),
        ],
        outcomes=[
            Stat(label="NVLink domains", value="144 of 4 GPUs, versus 8 of 72 on NVL72"),
            Stat(label="Heat to air", value="0 W per rack in this model"),
            Stat(label="Basis", value="Representative scenario"),
        ],
    ),
]
