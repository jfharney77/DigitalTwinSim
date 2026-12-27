"""Use-case build sheets for the XE9785L twin: backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). Quantities and outcomes are illustrative; the model
sizes are arithmetic (parameters x bytes per parameter), not benchmarks."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="big-model-one-box",
        title="Serve a model that elsewhere needs two nodes, from one",
        summary=(
            "2.3 TB of HBM turns a multi-node serving job into a single-node "
            "one, and the switchless mesh carries the tensor-parallel traffic."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "The arithmetic is the argument. A 405-billion-parameter model "
                        "at 16-bit precision is about 810 GB of weights, before any "
                        "KV cache (the per-conversation working memory a model keeps "
                        "while it generates). An eight-GPU box of 80 GB parts holds "
                        "640 GB, so the model has to be split across two nodes and "
                        "every generated token pays a trip over the scale-out network. "
                        "Eight MI355X hold 2,304 GB, so the same model fits in one node "
                        "with well over a terabyte left for KV cache and batching."
                    ),
                    novice=(
                        "The case for this server is a sum. An AI model "
                        "is made of numbers called parameters. A model "
                        "with 405 billion of them, each stored in 16 "
                        "bits, takes about 810 GB of memory just to hold. "
                        "On top of that comes the KV cache, the working "
                        "memory the model keeps for each conversation "
                        "while it writes its answer. Now take a server "
                        "with eight GPUs that have 80 GB of memory each. "
                        "It holds 640 GB, which is not enough. The model "
                        "has to be split across two servers, and every "
                        "single word it produces has to wait for data to "
                        "cross the network between them. Eight MI355X "
                        "GPUs hold 2,304 GB. The same model fits in one "
                        "server, with well over a terabyte left for the "
                        "KV cache and for answering several requests at "
                        "once."
                    ),
                    expert=(
                        "405 billion parameters at 16 bits is about 810 "
                        "GB before KV cache. Eight 80 GB GPUs hold 640 "
                        "GB: two nodes, and every token pays a scale-out "
                        "hop. Eight MI355X hold 2,304 GB: one node, with "
                        "over a terabyte left for KV cache and batching."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "Inside the node, splitting a model across eight GPUs "
                        "(tensor parallelism) means an all-reduce after every layer, "
                        "every GPU exchanging partial results with every other. That "
                        "is the traffic pattern a full mesh is built for: all 28 "
                        "links busy at once, each GPU using its full 1,075 GB/s. The "
                        "mesh's weak case, one pair talking alone, barely appears. "
                        "These figures are sizing arithmetic, not a benchmark."
                    ),
                    novice=(
                        "Inside the server the model is spread across all "
                        "eight GPUs, which is called tensor parallelism. "
                        "After every layer of the model, each GPU has to "
                        "swap its part of the result with all the others. "
                        "That exchange is called an all-reduce. A full "
                        "mesh, with every GPU wired to every other, is "
                        "built for exactly this pattern. All 28 links are "
                        "busy at the same moment, and each GPU uses its "
                        "whole 1,075 GB per second. The mesh's weak case, "
                        "where just one pair of GPUs talks, hardly comes "
                        "up. These figures are sums done to size the "
                        "machine. They are not the result of a speed "
                        "test."
                    ),
                    expert=(
                        "Tensor parallelism across eight GPUs means an "
                        "all-reduce after every layer: all 28 links busy, "
                        "each GPU at its full 1,075 GB/s. The lone-pair "
                        "weak case barely appears. Sizing arithmetic, not "
                        "a benchmark."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="xe9785l-dlc", qty=1,
                rationale="One node is the point: the whole model lives inside one mesh.",
            ),
            UseCaseItem(
                category_id="gpu-baseboard", option_id="mi355x-ubb", qty=1,
                rationale="2,304 GB of HBM3E holds ~810 GB of weights with room for KV cache.",
            ),
            UseCaseItem(
                category_id="scale-up", option_id="if-full-mesh", qty=1,
                rationale="Tensor-parallel all-reduce is all-to-all traffic, the mesh's best case.",
            ),
            UseCaseItem(
                category_id="storage", option_id="e1s-16", qty=1,
                rationale="Sixteen drives in parallel shorten the model load into HBM.",
            ),
            UseCaseItem(
                category_id="software", option_id="rocm", qty=1,
                rationale="RCCL schedules the collectives over the 28 links.",
            ),
        ],
        outcomes=[
            Stat(label="Weights (405B at 16-bit)", value="~810 GB (arithmetic)"),
            Stat(label="HBM in the node", value="2,304 GB"),
            Stat(label="Nodes needed", value="1 here; 2 on 8x 80 GB parts"),
        ],
    ),
    UseCase(
        id="liquid-inference-rack",
        title="A dense inference rack on a liquid-cooled floor",
        summary=(
            "A rack of 3 OU nodes on the IR7000 loop: many independent "
            "model replicas, each inside its own mesh."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "Most inference fleets are replicas: the same model served by "
                        "many independent copies, each sized to fit one node. With "
                        "2.3 TB per node, a replica of a very large model needs no "
                        "cross-node traffic at all, so the scale-out network carries "
                        "requests and results rather than the model's own internal "
                        "chatter. Twelve nodes make 96 GPUs, the per-rack figure in "
                        "Dell's blog (trade coverage of the SC25 launch reports 128)."
                    ),
                    novice=(
                        "Inference means using a finished model to answer "
                        "requests. Most places that do it at scale run "
                        "replicas: many separate copies of the same "
                        "model, each one sized to fit in a single server. "
                        "With 2.3 TB of GPU memory in each server, even a "
                        "very large model fits in one. No part of the "
                        "model's own inner traffic then has to cross "
                        "between servers. The network between servers "
                        "carries only the requests coming in and the "
                        "answers going out. Twelve servers hold 96 GPUs, "
                        "which is the figure Dell's blog gives for one "
                        "rack. Trade press reports from the SC25 launch "
                        "give 128."
                    ),
                    expert=(
                        "Inference fleets are replicas sized to a node. "
                        "At 2.3 TB per node even a very large replica "
                        "needs no cross-node traffic, so the scale-out "
                        "network carries requests and results only. "
                        "Twelve nodes is 96 GPUs, Dell's per-rack figure "
                        "(SC25 trade coverage reports 128)."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The facility has to be ready for it. Every watt the GPUs draw "
                        "goes into the coolant, AMD allows inlet water up to 43 °C, and "
                        "the rack's power shelves feed a busbar rather than per-node "
                        "supplies. The IR7000 and PhysicsCDU twins model that side; "
                        "this twin's power-on refuses to power silicon until the "
                        "loop reports flow."
                    ),
                    novice=(
                        "The building has to be ready for a rack like "
                        "this. All the power the GPUs draw ends up as "
                        "heat in the coolant, so the site needs a liquid "
                        "loop that can take it away. AMD allows the "
                        "coolant to arrive as warm as 43 °C. Power comes "
                        "from shelves in the rack that feed a shared "
                        "metal bar, called a busbar, and not from "
                        "supplies inside each server. The IR7000 and "
                        "PhysicsCDU twins model that side of things. In "
                        "this twin, the power-on sequence will not give "
                        "power to any chip until the loop reports that "
                        "coolant is flowing."
                    ),
                    expert=(
                        "Facility requirements: GPU power goes to "
                        "coolant, inlet up to 43 °C (AMD), power shelves "
                        "on a busbar. See the IR7000 and PhysicsCDU "
                        "twins. This twin's power-on refuses to power "
                        "silicon until the loop reports flow."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="xe9785l-dlc", qty=12,
                rationale="Twelve nodes, 96 GPUs: Dell's stated per-rack maximum for the IR7000.",
            ),
            UseCaseItem(
                category_id="cooling", option_id="ir7000-loop", qty=1,
                rationale="One rack loop and CDU carry all twelve nodes' heat.",
            ),
            UseCaseItem(
                category_id="power", option_id="power-shelf", qty=6,
                rationale="~14 kW per node x 12 is ~168 kW; six 33 kW shelves, illustrative sizing.",
            ),
            UseCaseItem(
                category_id="scale-out", option_id="storage-nics", qty=12,
                rationale="Model loads and logs travel on their own ports.",
            ),
            UseCaseItem(
                category_id="management", option_id="idrac10", qty=12,
                rationale="Twelve iDRACs watching twelve nodes' heat and leak sensors.",
            ),
        ],
        outcomes=[
            Stat(label="GPUs per rack", value="96 (Dell blog); 128 reported at SC25"),
            Stat(label="HBM per rack", value="12 x 2,304 GB = ~27.6 TB"),
            Stat(label="Cross-node traffic per replica", value="None, when the model fits one node"),
        ],
    ),
    UseCase(
        id="training-on-ethernet",
        title="A training cluster on an Ethernet fabric",
        summary=(
            "Mesh inside each node, one 400 GbE NIC per GPU outside it: the "
            "two-level hierarchy large training runs are built around."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "Training a model too big for any single node means two kinds "
                        "of traffic. Inside a node, tensor-parallel all-reduces run "
                        "over the 28-link mesh at up to 1,075 GB/s per GPU. Across "
                        "nodes, data-parallel and pipeline traffic runs over the "
                        "scale-out fabric, each GPU through its own Pollara 400 NIC at "
                        "about 100 GB/s both ways. Training frameworks place the "
                        "chattiest parallelism inside the node for exactly this "
                        "reason."
                    ),
                    novice=(
                        "Training means teaching a model from data. When "
                        "the model is too big for any one server, two "
                        "kinds of traffic appear. The first stays inside "
                        "a server. The model's layers are spread across "
                        "the eight GPUs, and they swap results over the "
                        "28 direct links at up to 1,075 GB per second for "
                        "each GPU. The second kind crosses between "
                        "servers. Different servers work on different "
                        "batches of data or on different stages of the "
                        "model, and they exchange results over the "
                        "network, each GPU through its own Pollara 400 "
                        "network card at about 100 GB per second counting "
                        "both directions. That is far slower than the "
                        "links inside. So the software that runs the "
                        "training puts the parts that talk the most "
                        "inside one server, and leaves the quieter "
                        "exchanges to the network."
                    ),
                    expert=(
                        "Two traffic classes. In-node: tensor-parallel "
                        "all-reduces on the 28-link mesh, up to 1,075 "
                        "GB/s per GPU. Cross-node: data-parallel and "
                        "pipeline traffic on the scale-out fabric, one "
                        "Pollara 400 per GPU at about 100 GB/s both ways. "
                        "Frameworks therefore place the chattiest "
                        "parallelism in-node."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The mesh ends at eight GPUs, as the XE9680's NVSwitch domain "
                        "does; past that, scale is the fabric's job. What the "
                        "switchless node changes is inside: no switch silicon to power "
                        "or cool, every pair one hop apart, and enough HBM that fewer "
                        "nodes are needed per model replica. The SN6000 twin is one "
                        "picture of the fabric on the far side of the NICs."
                    ),
                    novice=(
                        "The direct wiring ends at eight GPUs. The same "
                        "is true of the XE9680, whose GPUs are joined "
                        "through a switch chip called NVSwitch: its group "
                        "stops at the edge of the box too. Beyond eight, "
                        "growing bigger is the network's job. What this "
                        "server changes is on the inside. There is no "
                        "switch chip to power or to cool. Every pair of "
                        "GPUs is one step apart. And there is enough GPU "
                        "memory that fewer servers are needed for each "
                        "copy of a model. The SN6000 twin shows one "
                        "version of the network that sits on the far side "
                        "of the network cards."
                    ),
                    expert=(
                        "The mesh ends at eight, as the XE9680's NVSwitch "
                        "domain does; beyond that it is the fabric's job. "
                        "The in-node difference: no switch silicon, every "
                        "pair one hop, and enough HBM to need fewer nodes "
                        "per replica. The SN6000 twin shows the far-side "
                        "fabric."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="xe9785l-dlc", qty=64,
                rationale="64 nodes, 512 GPUs: an illustrative mid-size training pod.",
            ),
            UseCaseItem(
                category_id="scale-out", option_id="pollara-400", qty=512,
                rationale="One 400 GbE NIC per GPU, never shared between siblings.",
            ),
            UseCaseItem(
                category_id="host", option_id="epyc-9005", qty=64,
                rationale="Two EPYC per node keep the data pipeline ahead of the GPUs.",
            ),
            UseCaseItem(
                category_id="memory", option_id="ddr5-24", qty=64,
                rationale="Host memory at least as large as HBM stages a full checkpoint.",
            ),
            UseCaseItem(
                category_id="storage", option_id="u2-8", qty=64,
                rationale="Local capacity for checkpoints between flushes to shared storage.",
            ),
        ],
        outcomes=[
            Stat(label="GPUs", value="512 (illustrative)"),
            Stat(label="In-node vs out-of-node per GPU", value="1,075.2 vs ~100 GB/s, about 10.8:1"),
            Stat(label="Switch hops inside a node", value="0"),
        ],
    ),
]
