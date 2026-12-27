"""Annotated map of a GPU pool shared under NVIDIA Run:ai.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized. It is a logical map, not a picture of a rack or of the product's
screens.

Top to bottom:

* the **control plane** (where projects, departments and quotas are
  declared) beside the **scheduler** (the part NVIDIA open-sourced as KAI
  Scheduler, and the only thing that binds a workload to a GPU);
* one **department** band over all three projects;
* three **projects**, drawn with widths in proportion to their deserved
  quotas (12 : 12 : 8), each with its pending **queue** directly beneath it;
* the **node pool**, one band across the full width, and under it four
  identical **nodes** of eight GPUs. The frontend draws the 32 GPUs inside
  the nodes from the trace;
* and at the bottom the shared **storage** that training checkpoints are
  written to.

The geometry lessons, all pinned by tests: there is one pool and it spans
every project; nothing is drawn between a project's queue and the pool; the
nodes are identical, there are four of them for three projects, and no node
boundary lines up with a project boundary, so no fence is drawn where the
quotas are; and a quota is a width at the top of the map, never a box around
GPUs at the bottom.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import Photo, PoolAnatomy, PoolRegion, SourceLink, Stat

# Photographs of real parts, attached to the regions they illustrate. Local
# files under frontend/public/photos, fetched and locked by
# scripts/fetch_images.py (images.json, photos.lock.json); url, caption and
# credit are literals copied from the lock.
PHOTO_DGX_B200_GPU_BOARD = Photo(
    url="/photos/dgx-b200-gpu-board-1600.webp",
    caption=(
        "The eight-GPU board of an NVIDIA DGX B200 server, out of its "
        "chassis. Run:ai is software; a node in the pool it schedules is a "
        "server built around a board like this one."
    ),
    credit="Pokiiri · CC BY-SA 4.0 · Wikimedia Commons",
)

#: project id -> (x, w). Widths are in proportion to the quotas 12 : 12 : 8.
_PROJECT_X = {"vision": (4.0, 33.0), "nlp": (39.0, 33.0), "robotics": (74.0, 22.0)}

_NODE_W = 21.5
_NODE_GAP = 2.0


def _project(pid: str, label: str, quota: int, what: str) -> PoolRegion:
    x, w = _PROJECT_X[pid]
    return PoolRegion(
        id=f"project-{pid}", kind="project", label=label,
        x=x, y=18, w=w, h=9,
        description=(
            L(
                standard=(
                    f"{what} A project is NVIDIA Run:ai's unit of sharing: a team's "
                    "scheduling queue on a node pool, with a deserved quota. This "
                    f"one's deserved quota is {quota} GPUs, and the block is drawn "
                    "that wide in proportion. The quota says what the project can "
                    "always get. It does not say which GPUs, and it is not a "
                    "ceiling: a preemptible workload may run past it on GPUs "
                    "nobody else is using, and an administrator who wants a "
                    "ceiling sets a separate limit. Quotas and workloads here are "
                    "illustrative."
                ),
                novice=(
                    f"{what} A project is how NVIDIA Run:ai shares GPUs. It is one team's "
                    "waiting line for a group of GPU servers, together with a number "
                    "called its deserved quota. This project's deserved quota is "
                    f"{quota} GPUs, and the block is drawn that wide to match. The quota "
                    "is the number of GPUs the project can always get. It does not say "
                    "which particular GPUs those are. It is also not an upper limit. A "
                    "job that the scheduler is allowed to stop, called preemptible, may "
                    "run beyond the quota on GPUs that nobody else is using. An "
                    "administrator who does want an upper limit sets a separate number "
                    "for it. The quotas and jobs shown here are illustrative."
                ),
                expert=(
                    f"{what} A project: a team's queue on a node pool with a deserved "
                    f"quota, here {quota} GPUs, drawn to width. A guarantee, not a "
                    "placement and not a ceiling: preemptible workloads may run over it "
                    "on idle GPUs; a ceiling is the separate limit. Illustrative."
                ),
            )
        ),
    )


def _queue(pid: str, label: str) -> PoolRegion:
    x, w = _PROJECT_X[pid]
    return PoolRegion(
        id=f"queue-{pid}", kind="queue", label=label,
        x=x, y=29, w=w, h=5,
        description=(
            L(
                standard=(
                    "Workloads this project has submitted that are not running "
                    "yet. A workload waits here as a whole: with gang scheduling "
                    "it is bound to all of its GPUs at once or to none. A workload "
                    "evicted by a reclaim comes back here, keeps its place in the "
                    "project, and is started again by the scheduler without being "
                    "resubmitted. This block lights when something is waiting in "
                    "it."
                ),
                novice=(
                    "This is the waiting line for one team. It holds the jobs the "
                    "team has submitted that are not running yet. A job waits here "
                    "as a whole. Under a rule called gang scheduling, a job is "
                    "given all the GPUs it asked for at the same moment, or it is "
                    "given none. A job that was stopped so that its GPUs could go "
                    "back to their owner, which is called a reclaim, comes back to "
                    "this line. It keeps its place in the team, and the scheduler "
                    "starts it again later without anyone having to submit it a "
                    "second time. This block lights up when something is waiting in "
                    "it."
                ),
                expert=(
                    "The project's pending workloads. Gang-scheduled: bound to all "
                    "GPUs or none. A reclaimed workload returns here, keeps its "
                    "place and is restarted by the scheduler without resubmission. "
                    "Lit when non-empty."
                ),
            )
        ),
    )


def _node(i: int) -> PoolRegion:
    return PoolRegion(
        id=f"node-{i + 1}", kind="node", label=f"node {i + 1}",
        x=4 + i * (_NODE_W + _NODE_GAP), y=42, w=_NODE_W, h=14,
        description=(
            L(
                standard=(
                    f"GPU server {i + 1} of 4 in the node pool, with eight GPUs. "
                    "The small squares are its GPUs, coloured by the project "
                    "whose workload holds them; a dashed outline marks a GPU that "
                    "is running over its project's quota. No node belongs to a "
                    "project. Which GPUs a workload lands on is the scheduler's "
                    "choice at the moment it starts; this twin packs from the "
                    "first free GPU, and a workload of eight may span two nodes. "
                    "An eight-GPU server of this class is what DellPowerEdgeXE9680/ "
                    "draws from the inside. Placement here is illustrative."
                ),
                novice=(
                    f"This is GPU server {i + 1} of the 4 in the shared group of "
                    "servers, called the node pool. It has eight GPUs, shown as the "
                    "small squares. Each square takes the colour of the project whose "
                    "job is using it. A dashed outline marks a GPU that is being used "
                    "beyond its project's quota. No server belongs to any project. The "
                    "scheduler chooses which GPUs a job gets at the moment the job "
                    "starts. This twin fills GPUs in order from the first free one, so a "
                    "job that needs eight may be spread across two servers. The "
                    "DellPowerEdgeXE9680/ twin draws an eight-GPU server of this kind "
                    "from the inside. Where jobs are placed here is illustrative."
                ),
                expert=(
                    f"Node {i + 1} of 4, eight GPUs. Squares are GPUs, coloured by "
                    "holding project; dashed means over quota. Nodes belong to no "
                    "project. Placement is the scheduler's at start; here first-free "
                    "packing, and an eight-GPU workload may span two nodes. See "
                    "DellPowerEdgeXE9680/. Illustrative."
                ),
            )
        ),
    )


ANATOMY = PoolAnatomy(
    id="nvidia-run-ai",
    name="NVIDIA Run:ai · one pool of GPUs, three projects, no fences",
    vendor="NVIDIA",
    form_factor="Software: a control plane and a scheduler on Kubernetes (no hardware of its own)",
    generation="NVIDIA Run:ai 3.0, with KAI Scheduler; full platform announced as open source October 2026",
    year=2026,
    width=100,
    height=66,
    overview=L(
        novice=(
            "This is a map of how three teams share 32 expensive graphics "
            "processors, or GPUs, the chips that train and run AI models. "
            "The software doing the sharing is NVIDIA Run:ai. Read the map "
            "from the top. The two blocks at the top are the software "
            "itself: one where an administrator writes down the rules, and "
            "one, the scheduler, that decides second by second which job "
            "runs on which GPU. Below them are the three teams. Each is "
            "drawn as wide as its quota, the number of GPUs it has been "
            "promised: 12, 12 and 8. Under each team is its waiting line. "
            "Then comes the pool: four server computers with eight GPUs "
            "each. Look at what is missing. There are four servers and "
            "three teams, and no line divides the servers into a Vision "
            "part, an NLP part and a Robotics part. A team's quota is a "
            "promise about how many GPUs it can always have. It is not a "
            "fence around particular GPUs. When a team is not using its "
            "share, another team may borrow it, and when the first team "
            "comes back the borrowed GPUs are taken back. At the very "
            "bottom is the shared disk where long jobs save their "
            "progress, which is what makes it safe to interrupt them."
        ),
        plain=(
            "The map shows a pool of 32 GPUs shared by three projects "
            "under NVIDIA Run:ai. At the top are the control plane, where "
            "projects and quotas are set, and the scheduler, which places "
            "workloads on GPUs. Below are the three projects, each drawn "
            "as wide as its quota (12, 12 and 8 GPUs), with its queue of "
            "waiting workloads underneath. The node pool is one band "
            "across the whole map, with four 8-GPU servers under it. No "
            "server belongs to a project. A project is guaranteed its "
            "quota, may borrow idle GPUs beyond it for work that can be "
            "interrupted, and gives them back when their owner asks. "
            "Shared storage at the bottom holds the checkpoints that "
            "interrupted training jobs restart from."
        ),
        standard=(
            "NVIDIA Run:ai is a GPU orchestration platform that runs on "
            "Kubernetes. This map draws its scheduling model on one node "
            "pool. At the top are the control plane, where an "
            "administrator declares departments, projects and their "
            "deserved quotas, and the scheduler, which NVIDIA released as "
            "open source under the name KAI Scheduler and which is the "
            "only component that binds a workload to a GPU. One "
            "department spans three projects. Each project is drawn with a "
            "width in proportion to its quota, and its pending queue sits "
            "beneath it. The node pool is a single band over four "
            "identical 8-GPU nodes, and it is the only thing between the "
            "queues and the GPUs. The geometry carries the argument: four "
            "nodes for three projects, and no node boundary under a "
            "project boundary. A quota is a guarantee, not a fence. "
            "Workloads inside quota are allocated first; preemptible "
            "workloads may then run over quota on idle GPUs; and when a "
            "project asks for GPUs inside its quota, the scheduler "
            "reclaims them from projects running over quota. The evicted "
            "workload goes back to pending and later resumes from a "
            "checkpoint on the shared storage at the bottom of the map. "
            "DellOpenManageEnterprise/ is the same shape one layer down: a "
            "declared state, and a control plane that closes the gap to it."
        ),
        technical=(
            "Run:ai on Kubernetes, one node pool. Control plane (tenancy: "
            "department > project, deserved quota, over-quota weight, "
            "limit, per node pool) and scheduler (KAI Scheduler, Apache "
            "2.0, CNCF Sandbox). Cycle: snapshot, fair-share computation "
            "(deserved quota, then over-quota by weight), actions "
            "allocate, consolidate, reclaim, preempt. Map: 3 project "
            "queues, widths 12 : 12 : 8, over one pool of 4 x 8 GPUs; "
            "node boundaries do not coincide with project boundaries. "
            "Non-preemptible (priority >= 100) runs in quota only; "
            "preemptible may run over quota and is reclaimable. Evicted "
            "workloads return to pending and resume from checkpoints on "
            "shared storage."
        ),
        expert=(
            "One node pool, 32 GPUs, three project queues (12/12/8) in "
            "one department. In-quota first, preemptible over quota, "
            "inter-queue reclaim. No per-project nodes."
        ),
    ),
    regions=[
        PoolRegion(
            id="control-plane", kind="controlplane", label="Run:ai control plane",
            x=4, y=2, w=44, h=6,
            description=(
                L(
                    standard=(
                        "Where the sharing rules are declared: departments, "
                        "projects, each project's deserved quota per node pool, "
                        "its over-quota weight (its share of whatever is unused) "
                        "and an optional limit (a hard ceiling, unlimited by "
                        "default). It also carries the user interface, the API "
                        "and the command line that researchers submit workloads "
                        "through, and policies that set defaults for them. It "
                        "declares; it does not place anything on a GPU. NVIDIA "
                        "offers it as a service or self-hosted, and in October "
                        "2026 announced the full platform as open source. The "
                        "source is the repository dsx-ai-factory/run-ai on "
                        "GitHub, under the Apache 2.0 licence, on a 3.0 release "
                        "branch."
                    ),
                    novice=(
                        "This is where the rules for sharing are written down. The "
                        "rules name the departments and the teams inside them, which "
                        "are called projects. For each project they give three numbers. "
                        "The first is its deserved quota, the number of GPUs it can "
                        "always get from a given group of servers. The second is its "
                        "over-quota weight, which sets its share of whatever GPUs "
                        "nobody is using. The third is an optional limit, a hard "
                        "ceiling that is switched off unless someone sets it. This part "
                        "also holds the screens, the programming interface and the "
                        "typed commands that researchers use to submit their jobs, "
                        "along with policies that fill in default settings for them. It "
                        "states the rules. It does not put any job on a GPU. NVIDIA "
                        "offers it as a service that NVIDIA runs, or as software a "
                        "customer runs for itself. In October 2026 NVIDIA announced the "
                        "whole platform as open source, which means anyone may read and "
                        "use its program code. The code is in the repository "
                        "dsx-ai-factory/run-ai on GitHub, under the Apache 2.0 licence, "
                        "on a branch for release 3.0."
                    ),
                    expert=(
                        "Declares departments, projects, per-node-pool deserved quota, "
                        "over-quota weight and optional limit (unlimited by default); "
                        "carries the UI, API, CLI and workload policies. Declares, "
                        "places nothing. SaaS or self-hosted; announced as open source "
                        "in October 2026 (dsx-ai-factory/run-ai, Apache 2.0, 3.0 "
                        "release branch)."
                    ),
                )
            ),
        ),
        PoolRegion(
            id="kai-scheduler", kind="scheduler", label="Scheduler (KAI Scheduler)",
            x=52, y=2, w=44, h=6,
            description=(
                L(
                    standard=(
                        "The component that binds workloads to GPUs. It runs "
                        "beside the default Kubernetes scheduler and schedules "
                        "the workloads that name it; NVIDIA's repository says it "
                        "extends native scheduling and does not replace it. "
                        "NVIDIA released it as open source in April 2025 under the "
                        "Apache 2.0 licence as KAI Scheduler, and the Cloud "
                        "Native Computing Foundation accepted it as a Sandbox "
                        "project on December 21, 2025. NVIDIA "
                        "describes each cycle as a snapshot of the cluster, a "
                        "fair-share computation (deserved quota first, then "
                        "over-quota by weight) and a set of actions: allocate, "
                        "consolidate, reclaim and preempt. Reclaim takes GPUs back "
                        "from a project running over quota; preempt lets a "
                        "higher-priority workload displace a lower one inside the "
                        "same project. NVIDIA's documentation lists the order "
                        "tried for a workload that is owed GPUs and cannot be "
                        "placed: consolidation, then reclaim, then preemption "
                        "inside its own project. This twin models allocate and "
                        "reclaim. Consolidation, preemption inside a project and "
                        "the over-quota weights are named and not simulated."
                    ),
                    novice=(
                        "This is the part that actually gives GPUs to jobs. The servers "
                        "here are run by Kubernetes, a widely used system for running "
                        "programs across many machines, and Kubernetes has a scheduler "
                        "of its own. This scheduler runs beside that one and handles "
                        "only the jobs that ask for it by name. NVIDIA's repository "
                        "says it extends the built-in scheduling and does not replace "
                        "it. NVIDIA released it as open source in April 2025, under the "
                        "Apache 2.0 licence, with the name KAI Scheduler. The Cloud "
                        "Native Computing Foundation, an industry body, accepted it as "
                        "a Sandbox project on December 21, 2025. NVIDIA describes the "
                        "scheduler as working in repeated rounds. In each round it "
                        "takes a snapshot of the whole cluster. It works out a fair "
                        "share for each team, covering the deserved quotas first and "
                        "then dividing the spare GPUs by weight. Then it carries out a "
                        "set of actions: allocate, consolidate, reclaim and preempt. "
                        "Reclaim takes GPUs back from a team that is using more than "
                        "its quota. Preempt lets a more important job push out a less "
                        "important one inside the same team. For a job that is owed "
                        "GPUs and cannot be placed, NVIDIA's documentation lists the "
                        "order in which remedies are tried: rearranging running jobs to "
                        "make room, then reclaim, then preemption inside the job's own "
                        "team. This twin models allocate and reclaim. It names the "
                        "rearranging, the preemption inside a team and the over-quota "
                        "weights, and does not simulate them."
                    ),
                    expert=(
                        "KAI Scheduler: binds workloads to GPUs, running beside the "
                        "default Kubernetes scheduler for workloads that name it. Open "
                        "source since April 2025 (Apache 2.0); CNCF Sandbox since "
                        "December 21, 2025. Each cycle: cluster snapshot, fair-share "
                        "computation (deserved quota, then over-quota by weight), then "
                        "allocate, consolidate, reclaim, preempt. For a workload owed "
                        "GPUs: consolidation, then reclaim, then in-project preemption. "
                        "The twin models allocate and reclaim; consolidation, "
                        "in-project preemption and over-quota weights are named, not "
                        "simulated."
                    ),
                )
            ),
        ),
        PoolRegion(
            id="dept-research", kind="department", label="Department: Research",
            x=4, y=11, w=92, h=5,
            description=(
                L(
                    standard=(
                        "A department groups projects and has a deserved quota of "
                        "its own on each node pool, so sharing works at two "
                        "levels: between departments, and between the projects "
                        "inside one. Here there is a single department over all "
                        "three projects with a quota equal to the pool, so it "
                        "never binds. It is drawn because the hierarchy is part of "
                        "the product, and because a real project's request can be "
                        "refused by its department's quota while its own still "
                        "has room."
                    ),
                    novice=(
                        "A department is a group of teams, which are called projects "
                        "here. A department has its own deserved quota, a number of "
                        "GPUs it can always get, on each group of servers. So sharing "
                        "happens at two levels: between departments, and between the "
                        "projects inside one department. In this twin there is a single "
                        "department over all three projects, and its quota equals the "
                        "whole pool of GPUs. That means it never holds anything back. "
                        "It is drawn anyway, for two reasons. The two levels are part "
                        "of the product. And in a real system a project's request can "
                        "be refused because its department has run out of quota, even "
                        "though the project's own quota still has room."
                    ),
                    expert=(
                        "A department groups projects and has its own per-node-pool "
                        "deserved quota: two-level sharing. Here one department spans "
                        "all three projects with quota equal to the pool, so it never "
                        "binds. Drawn because the hierarchy is real and a department "
                        "quota can refuse a project that still has room."
                    ),
                )
            ),
        ),
        _project("vision", "Project: Vision", 12, "The computer-vision team."),
        _project("nlp", "Project: NLP", 12, "The language-model team."),
        _project("robotics", "Project: Robotics", 8, "The robotics team."),
        _queue("vision", "Vision queue"),
        _queue("nlp", "NLP queue"),
        _queue("robotics", "Robotics queue"),
        PoolRegion(
            id="node-pool", kind="pool", label="Node pool: 32 GPUs, shared",
            photo=PHOTO_DGX_B200_GPU_BOARD,
            x=4, y=37, w=92, h=4,
            description=(
                L(
                    standard=(
                        (
                            "A node pool is "
                            + term("node pool", "a named set of GPU servers that Run:ai schedules as one unit")
                            + "; quotas are set per node pool. This band is the only thing "
                            "between the three queues and the GPUs, and it reaches across "
                            "all three projects. That is the whole design: every project "
                            "draws from the same 32 GPUs. In a static partition this band "
                            "would be three separate boxes, and a GPU idle in one could not "
                            "serve a workload waiting in another. The table under the map "
                            "runs the same day that way."
                        )
                    ),
                    novice=(
                        "A node pool is a named group of GPU servers that Run:ai treats "
                        "as a single supply of GPUs. Quotas are set separately for each "
                        "node pool. On the map this band is the only thing between the "
                        "three teams' waiting lines and the GPUs, and it stretches "
                        "across all three teams. That is the whole idea of the design. "
                        "Every team draws from the same 32 GPUs. The older way to share "
                        "is to give each team its own fixed servers, called a static "
                        "partition. Drawn that way, this band would be three separate "
                        "boxes. A GPU sitting idle in one box could not help a job "
                        "waiting in another. The table under the map runs the same day "
                        "that way for comparison."
                    ),
                    expert=(
                        "A node pool: a named set of GPU servers scheduled as one unit, "
                        "with quotas set per pool. The band spans all three projects: "
                        "one supply of 32 GPUs. In a static partition it would be three "
                        "boxes and idle GPUs could not cross; the table under the map "
                        "runs the same day that way."
                    ),
                )
            ),
        ),
        _node(0),
        _node(1),
        _node(2),
        _node(3),
        PoolRegion(
            id="checkpoint-store", kind="storage", label="Shared storage: checkpoints",
            x=4, y=59, w=92, h=5,
            description=(
                L(
                    standard=(
                        "Network storage every node can reach. A training "
                        "workload writes checkpoints here: saved copies of its "
                        "state that it can restart from. NVIDIA's documentation "
                        "recommends shared storage for this, because a workload "
                        "evicted from one node may resume on another, and says "
                        "the workload's own startup script must find and load "
                        "the checkpoint. Run:ai does not save a workload's state "
                        "for it. What a reclaim costs is whatever the workload "
                        "did after its last checkpoint. Storage is not sized "
                        "here; DellPowerScale/ and DellExascale/ draw systems "
                        "that fill this role."
                    ),
                    novice=(
                        "This is storage on the network that every server can reach. A "
                        "training job saves checkpoints here. A checkpoint is a saved "
                        "copy of the job's progress that it can start again from. "
                        "NVIDIA's documentation recommends shared storage for this, "
                        "because a job that was stopped on one server may start again "
                        "on a different one. It also says the job's own start-up script "
                        "has to look for the checkpoint and load it. Run:ai does not "
                        "save a job's progress for it. So what a reclaim costs is "
                        "whatever the job did after its last checkpoint. This twin does "
                        "not work out how much storage is needed. The DellPowerScale "
                        "and DellExascale twins draw systems that do this job."
                    ),
                    expert=(
                        "Shared network storage for checkpoints, recommended because an "
                        "evicted workload may resume on another node; the workload's "
                        "startup script must find and load the checkpoint. Run:ai saves "
                        "no state. A reclaim costs the work since the last checkpoint. "
                        "Not sized here; see DellPowerScale/ and DellExascale/."
                    ),
                )
            ),
        ),
    ],
    stats=[
        Stat(label="What it is", value="GPU orchestration platform on Kubernetes: a control plane, and a scheduler that runs beside the default one and places the GPU workloads assigned to it"),
        Stat(label="Open source", value="KAI Scheduler: Apache 2.0, announced April 1, 2025, CNCF Sandbox since December 21, 2025 (CNCF). Full Run:ai platform: announced open source October 13, 2026 (NVIDIA); repository dsx-ai-factory/run-ai, Apache 2.0, release branch 3.0 (3.0.26 on November 16, 2026)"),
        Stat(label="How it is offered", value="Open source on GitHub, and a Community Product on NGC with a Helm chart (no subscription, no NVIDIA enterprise support); supported commercial offerings continue, including with NVIDIA Mission Control and NVIDIA AI Enterprise, and the 3.0 documentation names a Support-Entitled Release (NVIDIA)"),
        Stat(label="Sharing hierarchy", value="Department > project, each with a deserved quota per node pool"),
        Stat(label="Queue properties (KAI)", value="Quota, over-quota weight, limit, priority"),
        Stat(label="Scheduler actions", value="Allocate, consolidate, reclaim (between projects), preempt (within a project)"),
        Stat(label="Default priorities", value="Deploy 150 and build 125, non-preemptible; train 40, preemptible. 100 and above is non-preemptible unless set otherwise. Version 3.0 adds a semi-preemptible mode, not used in this twin"),
        Stat(label="Over quota", value="Only preemptible workloads, and only after all in-quota requests are satisfied"),
        Stat(label="Checkpoint on exit", value="30 seconds by default to save when signalled, configurable up to 5 minutes (NVIDIA docs)"),
        Stat(label="Documentation read", value="Self-hosted 3.0 (docs.nvidia.com/run-ai) and 2.26 (run-ai-docs.nvidia.com); the scheduling rules in this twin read the same in both"),
        Stat(label="Pool in this twin", value="32 GPUs in four 8-GPU nodes; quotas 12 / 12 / 8; eight workloads over one day: illustrative"),
    ],
    photo=None,
    sources=[
        SourceLink(
            label="NVIDIA Run:ai docs, self-hosted 3.0 — How the Scheduler works (in-quota before over quota, fairshare, reclaim and preempt, gang scheduling)",
            url="https://docs.nvidia.com/run-ai/self-hosted/v3.0/documentation/platform-management/runai-scheduler/scheduling/how-the-scheduler-works",
        ),
        SourceLink(
            label="NVIDIA Run:ai docs, self-hosted 3.0 — The Scheduler: concepts and principles (deserved quota, over quota, limit, non-preemptible in quota only)",
            url="https://docs.nvidia.com/run-ai/self-hosted/v3.0/documentation/platform-management/runai-scheduler/scheduling/concepts-and-principles",
        ),
        SourceLink(
            label="NVIDIA Run:ai docs, self-hosted 3.0 — Workload priority and preemption (default priority and preemptibility per workload type; semi-preemptible)",
            url="https://docs.nvidia.com/run-ai/self-hosted/v3.0/documentation/platform-management/runai-scheduler/scheduling/workload-priority-control",
        ),
        SourceLink(
            label="NVIDIA Run:ai docs, self-hosted 3.0 — Best practices: checkpointing preemptible training workloads",
            url="https://docs.nvidia.com/run-ai/self-hosted/v3.0/documentation/workloads-in-nvidia-run-ai/using-training/checkpointing-preemptible-workloads",
        ),
        SourceLink(
            label="NVIDIA Run:ai docs, self-hosted 3.0 — GPU memory fractions (CUDA-based from 3.0)",
            url="https://docs.nvidia.com/run-ai/self-hosted/v3.0/documentation/platform-management/runai-scheduler/resource-optimization/gpu-fractions/memory-fractions",
        ),
        SourceLink(
            label="NVIDIA Run:ai docs, self-hosted 3.0 — GPU compute modes (time-slicing and SM-sharing)",
            url="https://docs.nvidia.com/run-ai/self-hosted/v3.0/documentation/platform-management/runai-scheduler/resource-optimization/gpu-fractions/compute-modes",
        ),
        SourceLink(
            label="NVIDIA Run:ai docs, 2.26 — GPU fractions (the earlier, proprietary implementation; fractions and MIG not on one node)",
            url="https://run-ai-docs.nvidia.com/self-hosted/platform-management/runai-scheduler/resource-optimization/fractions",
        ),
        SourceLink(
            label="NVIDIA Run:ai docs, 2.26 — GPU time-slicing (strict and fair modes, absent from the 3.0 pages)",
            url="https://run-ai-docs.nvidia.com/self-hosted/platform-management/runai-scheduler/resource-optimization/time-slicing",
        ),
        SourceLink(
            label="NVIDIA Developer Blog, April 1, 2025 — NVIDIA open sources Run:ai Scheduler (KAI Scheduler, Apache 2.0)",
            url="https://developer.nvidia.com/blog/nvidia-open-sources-runai-scheduler-to-foster-community-collaboration/",
        ),
        SourceLink(
            label="NVIDIA Developer Blog, October 13, 2026 — NVIDIA Run:ai is now open source as part of the NVIDIA DSX AI Factory Platform",
            url="https://developer.nvidia.com/blog/nvidia-runai-is-now-open-source-as-part-of-nvidia-dsx-ai-factory-platform/",
        ),
        SourceLink(
            label="GitHub — kai-scheduler/KAI-Scheduler (licence, CNCF Sandbox status, feature list; reclaim rules and victim order in docs/ and pkg/scheduler)",
            url="https://github.com/kai-scheduler/KAI-Scheduler",
        ),
        SourceLink(
            label="GitHub — dsx-ai-factory/run-ai (the open source Run:ai platform: Apache 2.0 LICENSE, release branch 3.0)",
            url="https://github.com/dsx-ai-factory/run-ai",
        ),
        SourceLink(
            label="CNCF — KAI Scheduler project page (accepted December 21, 2025 at the Sandbox maturity level)",
            url="https://www.cncf.io/projects/kai-scheduler/",
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
SCHEDULE_INTRO_TITLE = L(
    novice="A team's share of the GPUs is a promise it can always collect, not a wall around it",
    plain="Idle GPUs are lent out, and given back when their owner asks",
    standard="A quota is a guarantee, not a fence",
    technical="NVIDIA Run:ai: in-quota allocation, over-quota borrowing and inter-project reclaim on one node pool",
    expert="gpusIdleWhileJobsWait = 0; guaranteesViolated = 0; cost = unsaved work",
)

SCHEDULE_INTRO = L(
    novice=(
        "Three teams share 32 GPUs, the chips that train AI models. Each "
        "team has a quota: 12, 12 and 8. One way to share is to fence the "
        "GPUs off, so a team can never use more than its quota. Then GPUs "
        "sit idle whenever their team is busy elsewhere, while another "
        "team waits. NVIDIA Run:ai shares them differently. A team that "
        "needs more may borrow GPUs nobody is using. When the team those "
        "GPUs were promised to comes back, the borrowed job is stopped and "
        "the GPUs are returned. Press Run to watch one day of this. The "
        "table under the map shows the same day with fences, and with "
        "borrowing that is never undone, so you can see what each choice "
        "costs. The price of Run:ai's way is the work the stopped job had "
        "done since it last saved."
    ),
    plain=(
        "One pool of 32 GPUs is shared by three projects with quotas of "
        "12, 12 and 8. Under NVIDIA Run:ai a project can always get its "
        "quota, and can run interruptible work beyond it on GPUs that are "
        "idle. When another project asks for its own quota back, the "
        "borrowed GPUs are reclaimed and the interrupted job restarts "
        "later from its last checkpoint. The trace follows one day. The "
        "table under the map compares it with a static partition and with "
        "borrowing that is never reclaimed."
    ),
    standard=(
        "NVIDIA Run:ai schedules GPU workloads on Kubernetes. Each project "
        "has a deserved quota on a node pool. The quota is what the "
        "project can always get; it is not a ceiling. Preemptible "
        "workloads may run over quota on GPUs nobody is using, and when a "
        "project asks for GPUs inside its own quota the scheduler "
        "reclaims them from projects running over quota. This trace is "
        "one day on 32 GPUs shared by three projects. Two counters are "
        "meant to stay at 0: idle GPUs that a waiting workload would fit "
        "on, and projects waiting inside their own quota with nothing "
        "being freed for them. The same demand is run under a static "
        "partition and under borrowing without reclaim, where each "
        "counter in turn is not 0. The cost of the idea is shown too: the "
        "evicted workload loses what it did since its last checkpoint."
    ),
    technical=(
        "One node pool, 4 x 8 GPUs, three project queues with deserved "
        "quota 12 / 12 / 8. Nine scheduling steps over 13 hours: in-quota "
        "allocation, over-quota allocation for preemptible workloads, an "
        "inter-project reclaim, eviction to pending, resume from "
        "checkpoint. Exact ledgers per step: allocated + idle = pool; per "
        "project allocated = within quota + over quota; borrowed + idle = "
        "unused quota. Counterfactual runs of the same demand: static "
        "partition and no-reclaim. Demand and timings illustrative."
    ),
    expert=(
        "32 GPUs, quotas 12/12/8, one day. In-quota first, preemptible "
        "over quota, reclaim on owner demand. Counterfactuals: static, "
        "no-reclaim. Cost: 200 GPU-min lost at one eviction."
    ),
)
