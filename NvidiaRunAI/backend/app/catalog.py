"""Capability catalog for the NVIDIA Run:ai twin — backend data, not frontend
code, exactly like the other twins. Categories map onto the map's regions via
``region_ids`` so the UI can light up where an option lives. Copy is written
for a technically skilled reader new to GPU scheduling: project, deserved
quota, over quota, reclaim, preempt, gang and checkpoint are spelled out on
first use. Facts come from NVIDIA's Run:ai documentation and the two NVIDIA
blog posts listed in the anatomy sources; what those pages do not state is
said to be unstated, and every number that describes this twin's own pool is
illustrative."""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

_PROJECTS = ["project-vision", "project-nlp", "project-robotics"]
_QUEUES = ["queue-vision", "queue-nlp", "queue-robotics"]
_NODES = ["node-1", "node-2", "node-3", "node-4"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="How you get it",
        blurb=(
            "The same scheduler arrives three ways: inside a supported "
            "product, inside an open source platform, or alone."
        ),
        limits="NVIDIA's October 2026 announcement names Apache 2.0 for KAI Scheduler only; the licences of the other platform components are not named there",
        region_ids=["control-plane", "kai-scheduler"],
        options=[
            CatalogOption(
                id="runai-supported",
                name="NVIDIA Run:ai, supported",
                summary=(
                    "The commercial offering: the control plane as a "
                    "service or self-hosted, with NVIDIA support."
                ),
                details=(
                    "NVIDIA says its supported commercial offerings "
                    "continue alongside the open source release: as a "
                    "standalone product, through NVIDIA Mission Control "
                    "(the operations software for rack-scale systems such "
                    "as the one DellPowerEdgeXE9712/ draws), through "
                    "NVIDIA AI Enterprise, and in some cloud marketplaces. "
                    "Licensing and support terms vary by offering. The "
                    "documentation exists in a SaaS edition and a "
                    "self-hosted edition; the scheduling behaviour this "
                    "twin models is described identically in both."
                ),
            ),
            CatalogOption(
                id="runai-community",
                name="NVIDIA Run:ai, open source Community Product",
                summary=(
                    "The full platform as open source, installed from a "
                    "Helm chart on NGC, with no subscription and no "
                    "NVIDIA enterprise support."
                ),
                details=(
                    "On October 13, 2026 NVIDIA announced that it was "
                    "making the full Run:ai platform available as open "
                    "source software, with the source on GitHub and a "
                    "Community Product on NGC (NVIDIA's software "
                    "catalogue) that carries a Helm chart, the usual way "
                    "to install an application on Kubernetes. NVIDIA "
                    "states that no paid subscription or support "
                    "entitlement is needed for it and that enterprise "
                    "support is not included. Using it still means "
                    "accepting NVIDIA's software licence agreement and "
                    "product-specific terms."
                ),
            ),
            CatalogOption(
                id="kai-alone",
                name="KAI Scheduler alone",
                summary=(
                    "Only the scheduler, on an existing Kubernetes "
                    "cluster: queues, quotas and reclaim without the "
                    "control plane."
                ),
                details=(
                    "KAI Scheduler was open-sourced on April 1, 2025 "
                    "under Apache 2.0 and is a Cloud Native Computing "
                    "Foundation Sandbox project. It was developed inside "
                    "Run:ai and still ships as part of it. Used alone it "
                    "gives hierarchical queues with quota, over-quota "
                    "weight, limit and priority, gang scheduling, GPU "
                    "sharing and the reclaim behaviour in this twin's "
                    "trace. What it does not bring is the control plane: "
                    "projects are queue objects written as Kubernetes "
                    "resources, and there is no user interface. The two "
                    "sources read for this twin disagree on when the "
                    "CNCF accepted it (December 2025 or at KubeCon Europe "
                    "2026), so no date is given here."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="tenancy",
        name="Who shares with whom",
        blurb=(
            "The organisation, written down as objects the scheduler "
            "understands."
        ),
        limits="Quotas are set per project and per department, separately on each node pool",
        region_ids=["dept-research", *_PROJECTS, "node-pool"],
        options=[
            CatalogOption(
                id="project",
                name="Project",
                summary=(
                    "One team's scheduling queue on a node pool, with a "
                    "deserved quota."
                ),
                details=(
                    "A project is the unit a researcher submits into. For "
                    "each node pool it has a deserved quota per resource "
                    "type (GPUs here; CPU and memory can have quotas too). "
                    "The scheduler keeps a queue for every pair of project "
                    "and node pool. This twin has three projects with "
                    "quotas of 12, 12 and 8 GPUs, which are illustrative."
                ),
            ),
            CatalogOption(
                id="department",
                name="Department",
                summary=(
                    "A group of projects with a deserved quota of its "
                    "own, giving two levels of sharing."
                ),
                details=(
                    "Departments let a business unit be guaranteed a "
                    "share that its projects then divide. The same rules "
                    "apply at both levels: in-quota first, over quota "
                    "from what is unused, reclaim when an owner returns. "
                    "A project's request can therefore be held back by "
                    "its department's numbers while its own quota has "
                    "room. This twin draws one department whose quota "
                    "equals the pool, so it never binds."
                ),
            ),
            CatalogOption(
                id="node-pool",
                name="Node pool",
                summary=(
                    "A named set of GPU servers scheduled as one unit; "
                    "every quota is per node pool."
                ),
                details=(
                    "Node pools separate hardware that is not "
                    "interchangeable, for example two GPU generations. "
                    "Within one, the scheduler treats GPUs as one supply. "
                    "A cluster with several pools has several "
                    "independent copies of the ledger this twin shows. "
                    "The twin has one pool of four 8-GPU nodes."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="quota",
        name="What a quota is",
        blurb=(
            "Three numbers per project, and the partition they replace."
        ),
        limits="Quotas need not add up to the pool; in this twin they do, which is what makes borrowed + idle = unused quota an exact identity",
        region_ids=_PROJECTS,
        options=[
            CatalogOption(
                id="deserved-quota",
                name="Deserved quota",
                summary=(
                    "The GPUs a project can always get: a guarantee, not "
                    "a ceiling."
                ),
                details=(
                    "NVIDIA's documentation calls it the deserved quota. "
                    "Requests inside it are allocated before any request "
                    "over quota, and if no GPU is idle the scheduler "
                    "reclaims from projects running over quota to serve "
                    "them. In the trace NLP uses 2 of its 12 GPUs all "
                    "morning, lends the other 10, and gets 8 back within "
                    "one minute of asking."
                ),
            ),
            CatalogOption(
                id="over-quota-weight",
                name="Over quota and its weight",
                summary=(
                    "A project's share of whatever GPUs are unused, "
                    "usable only by preemptible workloads."
                ),
                details=(
                    "Unused GPUs in a node pool are divided among the "
                    "projects that want them in proportion to their "
                    "over-quota weights; with the weight setting off, the "
                    "weight follows the quota. NVIDIA's documentation "
                    "defines a project's fairshare as its quota plus its "
                    "over-quota share. This twin does not simulate the "
                    "weights: its over-quota GPUs go to whoever asks "
                    "while any are idle, and the trace is arranged so "
                    "that two projects never compete for the last ones."
                ),
            ),
            CatalogOption(
                id="limit",
                name="Limit",
                summary=(
                    "An optional hard ceiling on a project's total "
                    "allocation, unlimited by default."
                ),
                details=(
                    "The limit is the fence, available when one is "
                    "wanted: it caps deserved plus over-quota GPUs. A "
                    "limit equal to the quota turns a project back into "
                    "a static partition. That it is a separate, optional "
                    "setting is the clearest statement in the product "
                    "that the quota itself is not a ceiling."
                ),
            ),
            CatalogOption(
                id="static-partition",
                name="Static partition (the alternative)",
                summary=(
                    "Each team owns fixed GPUs and uses only those."
                ),
                details=(
                    "This is how GPUs are shared without a scheduler of "
                    "this kind: servers bought per team, or one "
                    "namespace per team with a hard resource quota. It "
                    "is simple and nobody is ever interrupted. Its cost "
                    "is in the table under the map: on this twin's "
                    "illustrative day it leaves 7,520 GPU-minutes idle "
                    "against 4,440, and one workload never runs."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="workload-priority",
        name="What may be interrupted",
        blurb=(
            "Every workload is either safe from eviction or allowed to "
            "borrow. Not both."
        ),
        limits="A priority of 100 or more is treated as non-preemptible unless preemptibility is set explicitly (NVIDIA docs)",
        region_ids=_QUEUES,
        options=[
            CatalogOption(
                id="non-preemptible",
                name="Non-preemptible workload",
                summary=(
                    "Never stopped by the scheduler once running, and "
                    "allowed only inside deserved quota."
                ),
                details=(
                    "Inference services (default priority 150) and "
                    "interactive workspaces such as notebooks (125) are "
                    "non-preemptible by default. NVIDIA's documentation "
                    "is explicit about the other half of the bargain: "
                    "they can be scheduled only within the project's "
                    "deserved quota. One consequence is not shown in "
                    "this twin's trace and should be known: a "
                    "non-preemptible request beyond quota waits even "
                    "when GPUs are idle. That is the rule working, not a "
                    "fault."
                ),
            ),
            CatalogOption(
                id="preemptible",
                name="Preemptible workload",
                summary=(
                    "May run over quota on idle GPUs, and may be evicted "
                    "back to pending."
                ),
                details=(
                    "Training workloads are preemptible by default, at "
                    "priority 40. They are the only workloads that can "
                    "use over-quota GPUs. When evicted they return to "
                    "pending and are started again automatically when "
                    "GPUs are available. Whether that costs minutes or "
                    "hours of work depends entirely on the workload's "
                    "own checkpointing."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="actions",
        name="What the scheduler does each cycle",
        blurb=(
            "Four actions, in a fixed order, after a fair-share "
            "computation."
        ),
        limits="This twin simulates allocate and reclaim; consolidate and preempt are described and not modelled",
        region_ids=["kai-scheduler", "node-pool"],
        options=[
            CatalogOption(
                id="allocate",
                name="Allocate",
                summary=(
                    "Bind pending workloads to free GPUs: in-quota "
                    "requests first, then over quota."
                ),
                details=(
                    "The scheduler orders projects and workloads and "
                    "binds what fits. NVIDIA's documentation states that "
                    "over-quota resources are allocated only after all "
                    "in-quota allocations are satisfied. Step 5 of the "
                    "trace shows the order inside one cycle: Robotics' "
                    "in-quota job is placed before its over-quota one."
                ),
            ),
            CatalogOption(
                id="reclaim",
                name="Reclaim",
                summary=(
                    "Take GPUs back from a project running over quota, "
                    "to serve another project inside its quota."
                ),
                details=(
                    "Reclaim acts between projects and between "
                    "departments. It rests on fairness between queues, "
                    "not on workload priority. The evicted workload goes "
                    "back to pending. Which over-quota workload is "
                    "chosen is not specified in the pages read for this "
                    "twin beyond that principle; the twin takes from the "
                    "project furthest over its quota, then the lowest "
                    "priority, then the most recently started, and "
                    "labels that as its own reading."
                ),
            ),
            CatalogOption(
                id="preempt",
                name="Preempt",
                summary=(
                    "Inside one project, a higher-priority workload "
                    "displaces a lower-priority preemptible one."
                ),
                details=(
                    "Preempt is the within-queue action: it never "
                    "crosses a project boundary. People often say "
                    "preemption for both, but the two answer different "
                    "questions. Reclaim settles who is owed GPUs between "
                    "teams. Preempt settles what a single team would "
                    "rather run. Not simulated here."
                ),
            ),
            CatalogOption(
                id="consolidate",
                name="Consolidate",
                summary=(
                    "Move running workloads to defragment GPUs so a "
                    "pending workload fits."
                ),
                details=(
                    "A pool can have enough free GPUs in total and no "
                    "single node with enough of them. Consolidation "
                    "repacks preemptible workloads to open a large "
                    "enough gap. This twin's pool places a workload on "
                    "any free GPUs and lets it span nodes, so the "
                    "problem does not arise in the trace."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="placement",
        name="How a workload lands on GPUs",
        blurb=(
            "All of a workload's GPUs at once, and a choice of where."
        ),
        limits="Placement in this twin is illustrative: first free GPU, no topology",
        region_ids=_NODES,
        options=[
            CatalogOption(
                id="gang-scheduling",
                name="Gang scheduling",
                summary=(
                    "A workload's pods are all bound together or all "
                    "left pending."
                ),
                details=(
                    "A distributed training job that holds five of its "
                    "eight GPUs does no work and blocks five GPUs. Gang "
                    "scheduling removes that state: the whole group is "
                    "bound or the whole group waits and is retried next "
                    "cycle. It is also why this twin's idle counter "
                    "counts a waiting workload only when every one of "
                    "its GPUs would fit."
                ),
            ),
            CatalogOption(
                id="bin-pack-spread",
                name="Bin-pack or spread",
                summary=(
                    "Pack workloads onto as few nodes and GPUs as "
                    "possible, or spread them out."
                ),
                details=(
                    "Bin-packing keeps whole nodes free for large "
                    "workloads; spreading lowers the load on each "
                    "device. The strategy is set per node pool. For GPU "
                    "workloads the node is chosen first and then the "
                    "device within it."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="fairness",
        name="How the unused GPUs are divided",
        blurb=(
            "When more than one project wants to borrow, something has "
            "to decide."
        ),
        limits="Not simulated: the trace never has two projects competing for the last idle GPUs",
        region_ids=["kai-scheduler"],
        options=[
            CatalogOption(
                id="fairshare",
                name="Fairshare",
                summary=(
                    "Deserved quota plus a weighted share of what is "
                    "unused, recomputed every cycle."
                ),
                details=(
                    "A project's fairshare is capped by what its "
                    "workloads actually request. When one queue is below "
                    "its fairshare and another above, the scheduler "
                    "rebalances, which can evict over-quota preemptible "
                    "workloads. An example in NVIDIA's documentation: 20 "
                    "unused GPUs and a project holding 3 of 6 weight "
                    "units gets 10 of them, for a fairshare of its quota "
                    "plus 10."
                ),
            ),
            CatalogOption(
                id="time-based-fairshare",
                name="Time-based fairshare",
                summary=(
                    "Divide over-quota GPUs by recent GPU-hours used, "
                    "not only by the present moment."
                ),
                details=(
                    "An optional mode per node pool. The scheduler keeps "
                    "each project's historical usage and gives the "
                    "over-quota pool to those who have used less than "
                    "their weight. It applies only to over-quota "
                    "resources; deserved quota is untouched. It answers "
                    "the complaint that whoever submits first keeps the "
                    "spare GPUs indefinitely."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="gpu-sharing",
        name="Less than one GPU",
        blurb=(
            "Several small workloads on one device. The trace uses whole "
            "GPUs; this is the other axis of sharing."
        ),
        limits="Not in the trace. NVIDIA's documentation says Run:ai GPU fractions and MIG mode cannot be used on the same node",
        region_ids=_NODES,
        options=[
            CatalogOption(
                id="fractions",
                name="GPU fractions",
                summary=(
                    "A workload asks for part of a GPU's memory and the "
                    "scheduler packs several onto one device."
                ),
                details=(
                    "A notebook that needs a quarter of a GPU's memory "
                    "requests a fraction. NVIDIA's documentation says the "
                    "requested memory size is enforced, so one workload "
                    "cannot use another's. Fractions divide memory, not "
                    "compute: by default the workloads share the GPU's "
                    "processing time without limits on each. The October "
                    "2026 release publishes the fractioning operator as "
                    "its own open source component."
                ),
            ),
            CatalogOption(
                id="time-slicing",
                name="GPU time-slicing",
                summary=(
                    "Adds a compute share to a fraction, strict or fair."
                ),
                details=(
                    "With Run:ai's time-slicing enabled, a strict mode "
                    "gives each workload a compute share equal to its "
                    "memory fraction, and a fair mode guarantees that "
                    "share while letting a workload use more when the "
                    "others are quiet. This is software sharing on one "
                    "device."
                ),
            ),
            CatalogOption(
                id="mig",
                name="MIG partitions (hardware)",
                summary=(
                    "The GPU itself is split into isolated instances; a "
                    "different mechanism from fractions."
                ),
                details=(
                    "Multi-Instance GPU divides a supported GPU into "
                    "instances with their own memory and compute, "
                    "isolated in hardware. NvidiaMIG/ is the twin of "
                    "that mechanism. It is the fence done properly, at "
                    "the level of one chip, where this twin's subject is "
                    "the absence of fences at the level of a pool. The "
                    "two are not combined on one node."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="checkpointing",
        name="Surviving an eviction",
        blurb=(
            "The scheduler stops and restarts a workload. Saving its "
            "state is the workload's job."
        ),
        limits="Lost work in the trace is 25 minutes x 8 GPUs = 200 GPU-minutes, from an illustrative 45-minute checkpoint interval",
        region_ids=["checkpoint-store"],
        options=[
            CatalogOption(
                id="periodic-checkpoint",
                name="Periodic checkpoints",
                summary=(
                    "Save state at regular intervals, such as the end of "
                    "each epoch."
                ),
                details=(
                    "The work at risk at any moment is the time since "
                    "the last save, multiplied by the GPUs held. A "
                    "shorter interval loses less at an eviction and "
                    "spends more time writing. PhysicsAIFactory/ works "
                    "through that trade for hardware failures and finds "
                    "an optimum in the middle; evictions are one more "
                    "cause of interruption in the same arithmetic."
                ),
            ),
            CatalogOption(
                id="exit-hook",
                name="Save when signalled to exit",
                summary=(
                    "Catch the termination signal and checkpoint before "
                    "the workload is stopped."
                ),
                details=(
                    "NVIDIA's documentation describes a grace period for "
                    "standard and distributed training: by default a "
                    "workload has 30 seconds to save after it is "
                    "signalled, configurable up to 5 minutes. The signal "
                    "has to be passed from the startup script to the "
                    "training process for the handler to see it. A "
                    "workload that does this loses almost nothing at a "
                    "reclaim. The sweep in the trace does not."
                ),
            ),
            CatalogOption(
                id="shared-checkpoint-storage",
                name="Checkpoints on shared storage",
                summary=(
                    "Write them where every node can read them."
                ),
                details=(
                    "A resumed workload may land on a different node, so "
                    "a checkpoint on a node's local disk may be out of "
                    "reach. NVIDIA's documentation recommends shared "
                    "network storage such as NFS, and notes that the "
                    "resumed workload runs the same startup script as "
                    "the first time: the script must look for a "
                    "checkpoint and load it."
                ),
            ),
        ],
    ),
]
