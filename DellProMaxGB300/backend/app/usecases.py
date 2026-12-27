"""Three workloads the Pro Max with GB300 is bought for, as data.

Each config line resolves against ``catalog.py`` (``tests/test_catalog.py``).
Quantities count machines or parts per machine; figures are illustrative
unless the anatomy sources say otherwise.
"""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="frontier-model-in-house",
        title="Evaluating a trillion-parameter-class model on data that cannot leave",
        summary=(
            "A research group needs to test a very large open-weights model "
            "against confidential material, without a cluster and without "
            "sending anything out."
        ),
        narrative=[
            L(
                standard=(
                    "The group's evaluation set is patient records, and the policy "
                    "is simple: nothing leaves the building. The model they want to "
                    "test is a mixture-of-experts of roughly a trillion parameters, "
                    "about 480 GB at 4-bit precision. No PCIe GPU they could put on "
                    "a desk holds that, and splitting it across cards means building "
                    "a small cluster."
                ),
                novice=(
                    "The research group wants to test an AI model on patient "
                    "records, and its rule is simple: nothing leaves the "
                    "building. The model in question is of a kind called a "
                    "mixture-of-experts, made of many specialist sections of "
                    "which only a few are used at any moment. It has roughly a "
                    "trillion parameters and takes up about 480 GB when each is "
                    "stored in 4 bits. No graphics card that plugs into a desk "
                    "computer can hold that much. Spreading it across several "
                    "cards would mean building a small cluster of machines."
                ),
                expert=(
                    "The evaluation set is patient records and nothing leaves the "
                    "building. The target is a mixture-of-experts of roughly a "
                    "trillion parameters, about 480 GB at 4-bit: beyond any desk "
                    "PCIe GPU, and a small cluster if split across cards."
                ),
            ),
            L(
                standard=(
                    "On the GB300 machine the model is read from local NVMe once and "
                    "mapped across 748 GB of coherent memory: the layers used on "
                    "every token in HBM, the rarely routed experts in LPDDR5X. "
                    "Nothing is copied between the two pools, and nothing needs to "
                    "be. The first load takes minutes; after that the model stays "
                    "resident for the week."
                ),
                novice=(
                    "On the GB300 machine the model is read once from the "
                    "built-in drives and laid out across the 748 GB of shared "
                    "memory. The layers that are used for every token, each piece "
                    "of a word, go into the fast memory beside the GPU. The "
                    "specialist sections that are seldom called on go into the "
                    "large pool beside the CPU. Nothing is copied from one pool "
                    "to the other, and nothing needs to be. The first load takes "
                    "minutes. After that the model stays in memory for the whole "
                    "week."
                ),
                expert=(
                    "Read once from local NVMe and mapped across 748 GB of "
                    "coherent memory: every-token layers in HBM, rarely routed "
                    "experts in LPDDR5X, no copies between pools. Minutes to "
                    "load, then resident for the week."
                ),
            ),
            L(
                standard=(
                    "The honest trade-off shows up in the token rate. Every byte "
                    "read from LPDDR5X costs about eighteen times the time of a "
                    "byte from HBM, so the team spends an afternoon on placement, "
                    "moving the most frequently routed experts into HBM, and "
                    "measures the speed-up. They never have to worry about fit."
                ),
                novice=(
                    "The price shows up in how fast the model produces its "
                    "answer. Each byte read from the large pool takes about "
                    "eighteen times as long as a byte read from the fast memory. "
                    "So the team spends an afternoon rearranging. They move the "
                    "specialist sections that are called on most often into the "
                    "fast memory, and measure how much quicker the model becomes. "
                    "What they never have to worry about is whether the model "
                    "will fit."
                ),
                expert=(
                    "The cost is token rate: a byte from LPDDR5X costs about "
                    "eighteen times a byte from HBM. An afternoon of placement "
                    "moves the most routed experts into HBM and the speed-up is "
                    "measured. Fit is never the question."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="platform", option_id="promax-gb300", qty=1,
                        rationale="One machine holds the whole model; no cluster to build or secure."),
            UseCaseItem(category_id="gpu-memory", option_id="hbm3e-252", qty=1,
                        rationale="Hot layers and the KV cache live here; it sets the token rate."),
            UseCaseItem(category_id="cpu-memory", option_id="lpddr5x-496", qty=1,
                        rationale="Holds the cold experts that do not fit in HBM, readable in place."),
            UseCaseItem(category_id="storage", option_id="nvme-16tb", qty=1,
                        rationale="Several candidate checkpoints kept locally, encrypted at rest."),
            UseCaseItem(category_id="software", option_id="ubuntu-nvidia-ai", qty=1,
                        rationale="An inference runtime that allocates across the unified space instead of copying."),
        ],
        outcomes=[
            Stat(label="Largest model resident", value="~480 GB of 4-bit weights (illustrative)"),
            Stat(label="Explicit copies between pools", value="0 GB"),
            Stat(label="Data leaving the building", value="None"),
        ],
    ),
    UseCase(
        id="develop-here-deploy-there",
        title="Developing on the desk for a GB300 NVL72 rack",
        summary=(
            "An AI platform team writes and profiles code on the same CPU-GPU "
            "architecture its production racks use."
        ),
        narrative=[
            L(
                standard=(
                    "Production runs on rack-scale GB300 NVL72 systems (see the "
                    "XE9712 twin), where each Grace CPU sits beside Blackwell GPUs "
                    "over NVLink-C2C. Code that makes good use of that pairing, "
                    "such as memory placement, offload of optimizer state to CPU "
                    "memory and unified allocations, behaves differently on a PCIe "
                    "workstation, so developers used to find out on the cluster."
                ),
                novice=(
                    "The team's finished software runs on rack-sized GB300 NVL72 "
                    "systems in a data centre (see the XE9712 twin). In those, "
                    "each Grace CPU sits next to Blackwell GPUs and is joined to "
                    "them by NVLink-C2C. Software can take advantage of that "
                    "close pairing in several ways: by choosing which memory "
                    "holds what, by parking some of the training process's "
                    "working data in the CPU's memory, and by treating all the "
                    "memory as one. Software written that way behaves differently "
                    "on an ordinary workstation, where the graphics processor is "
                    "a card in a slot. So developers used to discover how it "
                    "really behaved only once it was running on the big systems."
                ),
                expert=(
                    "Production is GB300 NVL72 (see XE9712): Grace beside "
                    "Blackwell over NVLink-C2C. Code that exploits the pairing "
                    "(memory placement, optimizer-state offload to CPU memory, "
                    "unified allocations) behaves differently on a PCIe "
                    "workstation, so developers found out on the cluster."
                ),
            ),
            L(
                standard=(
                    "The deskside GB300 gives each developer the same pairing: the "
                    "same coherent link, the same memory hierarchy, the same "
                    "software stack. Fine-tuning experiments that park optimizer "
                    "state in LPDDR5X run locally, and profiling on the desk "
                    "predicts where time goes in the rack."
                ),
                novice=(
                    "The GB300 beside the desk gives each developer that same "
                    "pairing. It has the same link between the two chips, the "
                    "same arrangement of fast and large memory, and the same "
                    "software. Experiments in adjusting a model that park their "
                    "working data in the large pool can be run on the spot. "
                    "Measuring where the time goes on the desk machine predicts "
                    "where it will go in the rack."
                ),
                expert=(
                    "The same coherent link, memory hierarchy and software stack "
                    "on each desk. Fine-tuning runs that park optimizer state in "
                    "LPDDR5X run locally, and desk profiling predicts the rack."
                ),
            ),
            L(
                standard=(
                    "The ConnectX-8 ports let two stations share a dataset server "
                    "at fabric speed, and the team books rack time only for runs "
                    "that have already been shaped here."
                ),
                novice=(
                    "The machine's fast network ports let two of these machines "
                    "use the same data server at the speeds a data centre network "
                    "runs at. The team reserves time on the rack systems only for "
                    "jobs that have already been worked out here."
                ),
                expert=(
                    "ConnectX-8 lets two stations share a dataset server at "
                    "fabric speed; rack time is booked only for runs already "
                    "shaped here."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="platform", option_id="promax-gb300", qty=4,
                        rationale="One per senior developer; the architecture matches the rack."),
            UseCaseItem(category_id="superchip", option_id="gb300-desktop", qty=4,
                        rationale="The same Grace-to-Blackwell coherent pairing as the production racks."),
            UseCaseItem(category_id="networking", option_id="connectx-8", qty=4,
                        rationale="Datasets pulled from shared storage at 400 Gb/s rather than copied by hand."),
            UseCaseItem(category_id="interconnect", option_id="nvlink-c2c", qty=4,
                        rationale="The thing being developed against: placement decisions profiled locally."),
        ],
        outcomes=[
            Stat(label="Architecture gap to production", value="None at the CPU-GPU boundary"),
            Stat(label="Cluster time spent on first attempts", value="Down (illustrative)"),
        ],
    ),
    UseCase(
        id="local-agents",
        title="Autonomous agents that run on premises",
        summary=(
            "A security-conscious enterprise runs long-lived agents against "
            "internal systems with a large model that never leaves its site."
        ),
        narrative=[
            L(
                standard=(
                    "Dell's March 2026 shipping announcement pitched the machine at "
                    "autonomous agents, with NVIDIA OpenShell as the runtime. The "
                    "appeal is the same as for any local model, sharpened: agents "
                    "read internal documents and act on internal systems, and a "
                    "hosted model would see all of it."
                ),
                novice=(
                    "When Dell announced in March 2026 that the machine was "
                    "shipping, it presented it as a machine for autonomous "
                    "agents, AI programs that carry out tasks on their own, with "
                    "NVIDIA OpenShell as the software to run them. The attraction "
                    "is the same as for running any model on your own machine, "
                    "only stronger. Agents read a company's internal documents "
                    "and take actions on its internal systems. A model run by an "
                    "outside service would see all of that."
                ),
                expert=(
                    "The March 2026 shipping announcement pitched the machine at "
                    "autonomous agents on NVIDIA OpenShell. Agents read internal "
                    "documents and act on internal systems, all of which a hosted "
                    "model would see."
                ),
            ),
            L(
                standard=(
                    "An agent loop is a long run of decode: many short generations, "
                    "each reading the model again. That makes the sustained phase of "
                    "the trace the relevant one. With placement fixed at load and "
                    "nothing paged, the thousandth step runs as fast as the first, "
                    "and the supply stays inside its 1.6 kW rating, on a 20 A "
                    "circuit."
                ),
                novice=(
                    "An agent works in a long series of small steps. At each step "
                    "the model writes a short piece of text, and to do so it has "
                    "to read through itself again. So the part of the trace that "
                    "matters here is the long steady phase after loading. Where "
                    "each part of the model sits is settled when it is loaded, "
                    "and nothing is moved in or out of memory afterwards. The "
                    "thousandth step therefore runs as fast as the first. The "
                    "power supply stays within its 1.6 kW rating. The "
                    "machine needs a 20 amp electrical circuit."
                ),
                expert=(
                    "An agent loop is sustained decode: many short generations, "
                    "each rereading the model. With placement fixed at load and "
                    "nothing paged, step one thousand runs like step one, inside "
                    "the 1.6 kW supply rating, on a 20 A circuit."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="platform", option_id="promax-gb300", qty=1,
                        rationale="A large model and its agents on one machine, on site."),
            UseCaseItem(category_id="software", option_id="openshell", qty=1,
                        rationale="The agent runtime Dell paired with the machine at shipping."),
            UseCaseItem(category_id="power", option_id="psu-1600", qty=1,
                        rationale="Needs its own 20 A circuit; plan it before delivery."),
            UseCaseItem(category_id="cooling", option_id="maxcool", qty=1,
                        rationale="Long sustained decode runs are a thermal test, not a burst."),
        ],
        outcomes=[
            Stat(label="Token rate after an hour", value="Same as the first minute (no paging)"),
            Stat(label="Internal data sent to a hosted model", value="None"),
        ],
    ),
]
