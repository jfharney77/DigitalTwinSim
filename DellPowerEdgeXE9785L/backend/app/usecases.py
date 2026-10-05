"""Use-case build sheets for the XE9785L twin: backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). Quantities and outcomes are illustrative; the model
sizes are arithmetic (parameters x bytes per parameter), not benchmarks."""

from __future__ import annotations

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
                "The arithmetic is the argument. A 405-billion-parameter model "
                "at 16-bit precision is about 810 GB of weights, before any "
                "KV cache (the per-conversation working memory a model keeps "
                "while it generates). An eight-GPU box of 80 GB parts holds "
                "640 GB, so the model has to be split across two nodes and "
                "every generated token pays a trip over the scale-out network. "
                "Eight MI355X hold 2,304 GB, so the same model fits in one node "
                "with well over a terabyte left for KV cache and batching."
            ),
            (
                "Inside the node, splitting a model across eight GPUs "
                "(tensor parallelism) means an all-reduce after every layer, "
                "every GPU exchanging partial results with every other. That "
                "is the traffic pattern a full mesh is built for: all 28 "
                "links busy at once, each GPU using its full 1,075 GB/s. The "
                "mesh's weak case, one pair talking alone, barely appears. "
                "These figures are sizing arithmetic, not a benchmark."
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
                "Most inference fleets are replicas: the same model served by "
                "many independent copies, each sized to fit one node. With "
                "2.3 TB per node, a replica of a very large model needs no "
                "cross-node traffic at all, so the scale-out network carries "
                "requests and results rather than the model's own internal "
                "chatter. Twelve nodes make 96 GPUs, the per-rack figure in "
                "Dell's blog (trade coverage of the SC25 launch reports 128)."
            ),
            (
                "The facility has to be ready for it. Every watt the GPUs draw "
                "goes into the coolant, AMD allows inlet water up to 43 °C, and "
                "the rack's power shelves feed a busbar rather than per-node "
                "supplies. The IR7000 and PhysicsCDU twins model that side; "
                "this twin's power-on refuses to power silicon until the "
                "loop reports flow."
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
                "Training a model too big for any single node means two kinds "
                "of traffic. Inside a node, tensor-parallel all-reduces run "
                "over the 28-link mesh at up to 1,075 GB/s per GPU. Across "
                "nodes, data-parallel and pipeline traffic runs over the "
                "scale-out fabric, each GPU through its own Pollara 400 NIC at "
                "about 100 GB/s both ways. Training frameworks place the "
                "chattiest parallelism inside the node for exactly this "
                "reason."
            ),
            (
                "The mesh ends at eight GPUs, as the XE9680's NVSwitch domain "
                "does; past that, scale is the fabric's job. What the "
                "switchless node changes is inside: no switch silicon to power "
                "or cool, every pair one hop apart, and enough HBM that fewer "
                "nodes are needed per model replica. The SN6000 twin is one "
                "picture of the fabric on the far side of the NICs."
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
