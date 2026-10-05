"""Three workloads the Pro Max with GB300 is bought for, as data.

Each config line resolves against ``catalog.py`` (``tests/test_catalog.py``).
Quantities count machines or parts per machine; figures are illustrative
unless the anatomy sources say otherwise.
"""

from __future__ import annotations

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
            "The group's evaluation set is patient records, and the policy "
            "is simple: nothing leaves the building. The model they want to "
            "test is a mixture-of-experts of roughly a trillion parameters, "
            "about 480 GB at 4-bit precision. No PCIe GPU they could put on "
            "a desk holds that, and splitting it across cards means building "
            "a small cluster.",
            "On the GB300 machine the model is read from local NVMe once and "
            "mapped across 748 GB of coherent memory: the layers used on "
            "every token in HBM, the rarely routed experts in LPDDR5X. "
            "Nothing is copied between the two pools, and nothing needs to "
            "be. The first load takes minutes; after that the model stays "
            "resident for the week.",
            "The honest trade-off shows up in the token rate. Every byte "
            "read from LPDDR5X costs about eighteen times the time of a "
            "byte from HBM, so the team spends an afternoon on placement, "
            "moving the most frequently routed experts into HBM, and "
            "measures the speed-up. They never have to worry about fit.",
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
            "Production runs on rack-scale GB300 NVL72 systems (see the "
            "XE9712 twin), where each Grace CPU sits beside Blackwell GPUs "
            "over NVLink-C2C. Code that makes good use of that pairing, "
            "such as memory placement, offload of optimizer state to CPU "
            "memory and unified allocations, behaves differently on a PCIe "
            "workstation, so developers used to find out on the cluster.",
            "The deskside GB300 gives each developer the same pairing: the "
            "same coherent link, the same memory hierarchy, the same "
            "software stack. Fine-tuning experiments that park optimizer "
            "state in LPDDR5X run locally, and profiling on the desk "
            "predicts where time goes in the rack.",
            "The ConnectX-8 ports let two stations share a dataset server "
            "at fabric speed, and the team books rack time only for runs "
            "that have already been shaped here.",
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
            "Dell's March 2026 shipping announcement pitched the machine at "
            "autonomous agents, with NVIDIA OpenShell as the runtime. The "
            "appeal is the same as for any local model, sharpened: agents "
            "read internal documents and act on internal systems, and a "
            "hosted model would see all of it.",
            "An agent loop is a long run of decode: many short generations, "
            "each reading the model again. That makes the sustained phase of "
            "the trace the relevant one. With placement fixed at load and "
            "nothing paged, the thousandth step runs as fast as the first, "
            "and the machine stays inside a 1.6 kW envelope on an office "
            "circuit.",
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
