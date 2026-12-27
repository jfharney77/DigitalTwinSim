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

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_PROJECTS = ["project-vision", "project-nlp", "project-robotics"]
_QUEUES = ["queue-vision", "queue-nlp", "queue-robotics"]
_NODES = ["node-1", "node-2", "node-3", "node-4"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="How you get it",
        blurb=(
            L(
                standard=(
                    "The same scheduler arrives three ways: inside a supported "
                    "product, inside an open source platform, or alone."
                ),
                novice=(
                    "The same scheduler can be obtained in three ways. It comes "
                    "inside a product that NVIDIA supports. It comes inside a "
                    "platform whose program code is open for anyone to use. Or it "
                    "can be installed alone."
                ),
                expert=(
                    "One scheduler, three deliveries: supported product, open "
                    "source platform, standalone."
                ),
            )
        ),
        limits="NVIDIA's October 2026 announcement names Apache 2.0 for KAI Scheduler and says only that the platform source is under its applicable open source licences; the platform repository, dsx-ai-factory/run-ai, carries an Apache 2.0 LICENSE file",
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
                    "version 3.0 documentation calls the supported build "
                    "the Support-Entitled Release, installed from "
                    "separate artifacts from the open source one. The "
                    "documentation exists for the self-hosted product "
                    "(3.0 is current; 2.26 came before it) and for the "
                    "SaaS edition; the scheduling rules this twin models "
                    "read the same in the 2.26 and 3.0 pages."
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
                    L(
                        standard=(
                            "On October 13, 2026 NVIDIA announced that it was "
                            "making the full Run:ai platform available as open "
                            "source software, with the source on GitHub and a "
                            "Community Product on NGC (NVIDIA's software "
                            "catalogue) that carries a Helm chart, the usual way "
                            "to install an application on Kubernetes. NVIDIA "
                            "states that no paid subscription or support "
                            "entitlement is needed for it and that enterprise "
                            "support is not included. Downloading it from NGC "
                            "still means accepting NVIDIA's software licence "
                            "agreement and product-specific terms. The source "
                            "is the repository dsx-ai-factory/run-ai, whose "
                            "LICENSE file is Apache 2.0. Its releases are "
                            "numbered 3.0.x: 3.0.0 is dated September 7, 2026, "
                            "five weeks before the announcement, and 3.0.26 "
                            "November 16, 2026. The announcement names four "
                            "parts that can be used separately: KAI Scheduler, "
                            "GPU Fractioning Operator, KAI Resource Management "
                            "and Workload Map."
                        ),
                        novice=(
                            "On October 13, 2026, NVIDIA announced that it was making the "
                            "whole Run:ai platform open source, which means anyone may read "
                            "and use its program code. The code is on GitHub. There is also "
                            "a version called the Community Product on NGC, NVIDIA's "
                            "catalogue of software. It comes with a Helm chart, the usual "
                            "way to install an application on Kubernetes. NVIDIA states "
                            "that it needs no paid subscription and no support contract, "
                            "and that enterprise support is not included with it. "
                            "Downloading it from NGC still means accepting NVIDIA's "
                            "software licence agreement and some terms specific to the "
                            "product. The code is in the repository dsx-ai-factory/run-ai, "
                            "and its LICENSE file is Apache 2.0. Its releases are numbered "
                            "3.0.x. Release 3.0.0 is dated September 7, 2026, five weeks "
                            "before the announcement, and 3.0.26 is dated November 16, "
                            "2026. The announcement names four parts that can be used "
                            "separately: KAI Scheduler, GPU Fractioning Operator, KAI "
                            "Resource Management and Workload Map."
                        ),
                        expert=(
                            "Announced October 13, 2026: the full platform as open source, "
                            "source on GitHub (dsx-ai-factory/run-ai, Apache 2.0) and a "
                            "Community Product on NGC with a Helm chart. No subscription or "
                            "support entitlement needed, no enterprise support; NGC "
                            "download still requires NVIDIA's licence agreement and product "
                            "terms. Releases 3.0.x: 3.0.0 on September 7, 2026; 3.0.26 on "
                            "November 16, 2026. Separable parts: KAI Scheduler, GPU "
                            "Fractioning Operator, KAI Resource Management, Workload Map."
                        ),
                    )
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
                    L(
                        standard=(
                            "KAI Scheduler was open-sourced on April 1, 2025 "
                            "under Apache 2.0. The Cloud Native Computing "
                            "Foundation's project page says it was accepted at "
                            "the Sandbox level on December 21, 2025. It was "
                            "developed inside "
                            "Run:ai and still ships as part of it. Used alone it "
                            "gives hierarchical queues with quota, over-quota "
                            "weight, limit and priority, gang scheduling, GPU "
                            "sharing and the reclaim behaviour in this twin's "
                            "trace. What it does not bring is the control plane: "
                            "projects are queue objects written as Kubernetes "
                            "resources, and there is no user interface. The "
                            "repository's changelog shows version 0.19.0 on "
                            "November 11, 2026."
                        ),
                        novice=(
                            "KAI Scheduler was made open source on April 1, 2025, under the "
                            "Apache 2.0 licence. The project page of the Cloud Native "
                            "Computing Foundation, an industry body, says it was accepted "
                            "at the Sandbox level on December 21, 2025. It was developed "
                            "inside Run:ai and is still delivered as part of it. Used "
                            "alone, it provides waiting lines arranged in levels, each with "
                            "a quota, a weight for sharing spare GPUs, a limit and a "
                            "priority. It provides gang scheduling, where a job gets all of "
                            "its GPUs or none, sharing of a single GPU, and the taking back "
                            "of lent GPUs shown in this twin's playback. What it does not "
                            "provide is the part that manages the rules. Teams are set up "
                            "as queue settings written directly for Kubernetes, and there "
                            "are no management screens. The repository's list of changes "
                            "shows version 0.19.0 on November 11, 2026."
                        ),
                        expert=(
                            "Open-sourced April 1, 2025 (Apache 2.0); CNCF Sandbox on "
                            "December 21, 2025. Developed inside Run:ai and still shipped "
                            "with it. Alone: hierarchical queues with quota, over-quota "
                            "weight, limit and priority; gang scheduling; GPU sharing; the "
                            "trace's reclaim. No control plane: projects are queue objects "
                            "as Kubernetes resources, no UI. Version 0.19.0 on November 11, "
                            "2026."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="tenancy",
        name="Who shares with whom",
        blurb=(
            L(
                standard=(
                    "The organisation, written down as objects the scheduler "
                    "understands."
                ),
                novice=(
                    "The shape of the organisation, its departments and teams, "
                    "written down in a form the scheduler can work with."
                ),
                expert=(
                    "The org chart as scheduler objects."
                ),
            )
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
                    L(
                        standard=(
                            "A project is the unit a researcher submits into. For "
                            "each node pool it has a deserved quota per resource "
                            "type (GPUs here; CPU and memory can have quotas too). "
                            "The scheduler keeps a queue for every pair of project "
                            "and node pool. This twin has three projects with "
                            "quotas of 12, 12 and 8 GPUs, which are illustrative."
                        ),
                        novice=(
                            "A project is what a researcher submits a job into. It usually "
                            "stands for one team. For each group of servers, called a node "
                            "pool, the project has a deserved quota for each kind of "
                            "resource. Here that means GPUs, though processors and memory "
                            "can have quotas too. The scheduler keeps a separate waiting "
                            "line for every pairing of a project with a node pool. This "
                            "twin has three projects, with quotas of 12, 12 and 8 GPUs. "
                            "Those numbers are illustrative."
                        ),
                        expert=(
                            "The unit of submission, with a per-node-pool deserved quota "
                            "per resource type (GPUs here; CPU and memory too). One queue "
                            "per project and node pool pair. This twin: three projects, "
                            "quotas 12, 12 and 8 GPUs (illustrative)."
                        ),
                    )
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
                    L(
                        standard=(
                            "Departments let a business unit be guaranteed a "
                            "share that its projects then divide. The same rules "
                            "apply at both levels: in-quota first, over quota "
                            "from what is unused, reclaim when an owner returns. "
                            "A project's request can therefore be held back by "
                            "its department's numbers while its own quota has "
                            "room. This twin draws one department whose quota "
                            "equals the pool, so it never binds."
                        ),
                        novice=(
                            "A department lets one part of a business be guaranteed a share "
                            "of the GPUs, which its projects then divide among themselves. "
                            "The same rules apply at both levels. Requests inside the quota "
                            "come first. Requests beyond the quota are met from whatever is "
                            "unused. And lent GPUs are taken back when their owner asks. As "
                            "a result, a project's request can be held back by its "
                            "department's numbers even though the project's own quota still "
                            "has room. This twin draws one department whose quota equals "
                            "the whole pool, so it never holds anything back."
                        ),
                        expert=(
                            "Guarantees a business unit a share its projects divide. Same "
                            "rules at both levels: in-quota first, over quota from the "
                            "unused, reclaim on the owner's return. A project can be held "
                            "by its department's numbers with room in its own quota. Here "
                            "the one department's quota equals the pool and never binds."
                        ),
                    )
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
                    L(
                        standard=(
                            "Node pools separate hardware that is not "
                            "interchangeable, for example two GPU generations. "
                            "Within one, the scheduler treats GPUs as one supply. "
                            "A cluster with several pools has several "
                            "independent copies of the ledger this twin shows. "
                            "The twin has one pool of four 8-GPU nodes."
                        ),
                        novice=(
                            "A node pool is a named group of servers. Node pools keep apart "
                            "hardware that cannot stand in for each other, such as two "
                            "different generations of GPU. Inside one node pool, the "
                            "scheduler treats all the GPUs as a single supply. A cluster "
                            "with several pools has several separate copies of the running "
                            "count this twin shows, one for each pool. The twin has one "
                            "pool, made of four servers with eight GPUs each."
                        ),
                        expert=(
                            "Separates non-interchangeable hardware, such as two GPU "
                            "generations; within a pool GPUs are one supply. Several pools "
                            "mean several independent ledgers. Here: one pool of four 8-GPU "
                            "nodes."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="quota",
        name="What a quota is",
        blurb=(
            L(
                standard=(
                    "Three numbers per project, and the partition they replace."
                ),
                novice=(
                    "Each project has three numbers that govern its share of the "
                    "GPUs. This section explains them, along with the older "
                    "arrangement of fixed, fenced-off shares that they replace."
                ),
                expert=(
                    "Quota, weight, limit, versus a static partition."
                ),
            )
        ),
        limits="Quotas need not add up to the pool; in this twin they do, which is what makes borrowed + idle = unused quota an exact identity",
        region_ids=_PROJECTS,
        options=[
            CatalogOption(
                id="deserved-quota",
                name="Deserved quota",
                summary=(
                    (
                        term("deserved quota", "The GPUs a project can always get: a guarantee, not a ceiling.")
                    )
                ),
                details=(
                    L(
                        standard=(
                            "NVIDIA's documentation calls it the deserved quota. "
                            "Requests inside it are allocated before any request "
                            "over quota, and if no GPU is idle the scheduler "
                            "reclaims from projects running over quota to serve "
                            "them. In the trace NLP uses 2 of its 12 GPUs all "
                            "morning, lends the other 10, and gets 8 back within "
                            "one minute of asking."
                        ),
                        novice=(
                            "NVIDIA's documentation calls this number the deserved quota. "
                            "It is the number of GPUs a project can always get. Requests "
                            "that fall inside it are served before any request that goes "
                            "beyond a quota. If no GPU is idle, the scheduler takes GPUs "
                            "back from projects that are using more than their quota, in "
                            "order to serve those requests. The playback shows it working. "
                            "The NLP team uses only 2 of its 12 GPUs all morning and lends "
                            "out the other 10. When it asks for more, it gets 8 back within "
                            "one minute."
                        ),
                        expert=(
                            "The deserved quota: in-quota requests are allocated before any "
                            "over-quota request, and with nothing idle the scheduler "
                            "reclaims from over-quota projects to serve them. Trace: NLP "
                            "uses 2 of 12 all morning, lends 10, and gets 8 back within a "
                            "minute of asking."
                        ),
                    )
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
                    L(
                        standard=(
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
                        novice=(
                            "When a group of servers has GPUs that nobody is using, they "
                            "are divided among the projects that want them. Each project's "
                            "share is in proportion to a number called its over-quota "
                            "weight. If the weight setting is switched off, the weight "
                            "simply follows the size of the quota. NVIDIA's documentation "
                            "defines a project's fairshare as its quota plus its share of "
                            "the spare GPUs. This twin does not simulate the weights. Its "
                            "spare GPUs go to whoever asks for them, for as long as any are "
                            "idle. The playback is arranged so that two projects never "
                            "compete for the last few."
                        ),
                        expert=(
                            "Unused GPUs are split among requesting projects by over-quota "
                            "weight; with the setting off, weight follows quota. Fairshare "
                            "is quota plus over-quota share (NVIDIA). Not simulated: here "
                            "over-quota GPUs go to whoever asks while any are idle, and the "
                            "trace avoids contention for the last ones."
                        ),
                    )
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
                    L(
                        standard=(
                            "The limit is the fence, available when one is "
                            "wanted: it caps deserved plus over-quota GPUs. A "
                            "limit equal to the quota turns a project back into "
                            "a static partition. That it is a separate, optional "
                            "setting is the clearest statement in the product "
                            "that the quota itself is not a ceiling."
                        ),
                        novice=(
                            "The limit is the fence, for the cases where a fence is wanted. "
                            "It is a cap on the total number of GPUs a project can hold, "
                            "counting the ones inside its quota and the ones beyond it "
                            "together. Setting the limit equal to the quota turns a project "
                            "back into a fixed, fenced-off share. The limit is a separate "
                            "setting, and it is optional. That fact is the clearest sign in "
                            "the product that the quota by itself is not a ceiling."
                        ),
                        expert=(
                            "The optional fence: caps deserved plus over-quota GPUs. Limit "
                            "equal to quota makes a static partition. Its being separate "
                            "and optional is the product's clearest statement that quota is "
                            "not a ceiling."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="static-partition",
                name="Static partition (the alternative)",
                summary=(
                    "Each team owns fixed GPUs and uses only those."
                ),
                details=(
                    L(
                        standard=(
                            "This is how GPUs are shared without a scheduler of "
                            "this kind: servers bought per team, or one "
                            "namespace per team with a hard resource quota. It "
                            "is simple and nobody is ever interrupted. Its cost "
                            "is in the table under the map: on this twin's "
                            "illustrative day it leaves 7,520 GPU-minutes idle "
                            "against 4,440, and one workload never runs."
                        ),
                        novice=(
                            "This is how GPUs are shared when there is no scheduler of this "
                            "kind. Either each team buys its own servers, or each team gets "
                            "its own area in Kubernetes, called a namespace, with a fixed "
                            "cap on GPUs. It is simple, and nobody's job is ever "
                            "interrupted. What it costs is shown in the table under the "
                            "map. On this twin's illustrative day, it leaves GPUs idle for "
                            "a total of 7,520 GPU-minutes, where the shared pool leaves "
                            "4,440. One job never gets to run at all."
                        ),
                        expert=(
                            "Sharing without such a scheduler: servers per team, or a "
                            "namespace per team with a hard resource quota. Simple, never "
                            "interrupted. Cost, from the table under the map: 7,520 idle "
                            "GPU-minutes against 4,440 on the illustrative day, and one "
                            "workload never runs."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="workload-priority",
        name="What may be interrupted",
        blurb=(
            L(
                standard=(
                    "A workload is either safe from eviction or allowed to "
                    "borrow. Version 3.0 lets one workload be split between the "
                    "two; no single pod is both."
                ),
                novice=(
                    "A job is one of two kinds. Either it is safe from being "
                    "stopped by the scheduler, or it is allowed to borrow spare "
                    "GPUs. Version 3.0 lets a single job be split into a part of "
                    "each kind. No single piece of a job, called a pod, is ever "
                    "both."
                ),
                expert=(
                    "Evict-safe or allowed to borrow; 3.0 can split one workload "
                    "across both, never one pod."
                ),
            )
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
                    L(
                        standard=(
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
                        novice=(
                            "Two kinds of job are non-preemptible unless someone changes "
                            "the setting, which means the scheduler never stops them once "
                            "they are running. One is inference services, which answer "
                            "users' requests, at a starting priority of 150. The other is "
                            "interactive workspaces such as notebooks, at 125. NVIDIA's "
                            "documentation is clear about what they give up in return. They "
                            "can be scheduled only within their project's deserved quota. "
                            "One result of that does not appear in this twin's playback, "
                            "and it is worth knowing. A request of this kind that goes "
                            "beyond the quota waits, even when GPUs are sitting idle. That "
                            "is the rule working as intended, and not a fault."
                        ),
                        expert=(
                            "Inference (default priority 150) and interactive workspaces "
                            "(125) are non-preemptible by default and schedulable only "
                            "within deserved quota. Not in the trace: a non-preemptible "
                            "request beyond quota waits even with idle GPUs. The rule "
                            "working, not a fault."
                        ),
                    )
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
                    L(
                        standard=(
                            "Training workloads are preemptible by default, at "
                            "priority 40. They are the only workloads that can "
                            "use over-quota GPUs. When evicted they return to "
                            "pending and are started again automatically when "
                            "GPUs are available. Whether that costs minutes or "
                            "hours of work depends entirely on the workload's "
                            "own checkpointing."
                        ),
                        novice=(
                            "Training jobs are preemptible unless someone changes the "
                            "setting, which means the scheduler is allowed to stop them. "
                            "Their starting priority is 40. They are the only jobs that can "
                            "use GPUs beyond their project's quota. When one is stopped, it "
                            "goes back to the waiting line. The scheduler starts it again "
                            "automatically when GPUs become available. Whether being "
                            "stopped costs minutes of work or hours depends entirely on how "
                            "often the job saves its own progress."
                        ),
                        expert=(
                            "Training is preemptible by default at priority 40, and alone "
                            "may use over-quota GPUs. Evicted workloads return to pending "
                            "and restart automatically. The cost of eviction is set "
                            "entirely by the workload's checkpointing."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="semi-preemptible",
                name="Semi-preemptible workload (version 3.0)",
                summary=(
                    "A guaranteed minimum of replicas inside quota, and "
                    "any more as preemptible."
                ),
                details=(
                    L(
                        standard=(
                            "NVIDIA's version 3.0 documentation adds a third "
                            "mode. A semi-preemptible workload runs its minimum "
                            "required replicas inside the project's deserved "
                            "quota, where they are not interrupted; replicas "
                            "above the minimum behave as preemptible ones and "
                            "may use over-quota GPUs. The rule under it is "
                            "unchanged: an over-quota GPU is always held by "
                            "something that can be evicted. No workload in this "
                            "twin's trace uses the mode."
                        ),
                        novice=(
                            "NVIDIA's documentation for version 3.0 adds a third kind of "
                            "job. A job is often made of several identical copies working "
                            "together, called replicas. A semi-preemptible job runs a "
                            "stated minimum number of its replicas inside the project's "
                            "deserved quota, where they are not interrupted. Any replicas "
                            "above that minimum behave like preemptible ones. They may use "
                            "GPUs beyond the quota, and they may be stopped. The rule "
                            "underneath has not changed. A GPU beyond the quota is always "
                            "held by something that can be stopped. No job in this twin's "
                            "playback uses this mode."
                        ),
                        expert=(
                            "New in 3.0: minimum required replicas run inside deserved "
                            "quota, uninterrupted; replicas above the minimum are "
                            "preemptible and may use over-quota GPUs. Invariant unchanged: "
                            "an over-quota GPU is always held by something evictable. Not "
                            "used in the trace."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="actions",
        name="What the scheduler does each cycle",
        blurb=(
            L(
                standard=(
                    "Four actions, in a fixed order, after a fair-share "
                    "computation."
                ),
                novice=(
                    "The scheduler works in repeated rounds. In each round it first "
                    "works out a fair share for every team. Then it carries out "
                    "four kinds of action, always in the same order."
                ),
                expert=(
                    "Fair share, then four actions in fixed order."
                ),
            )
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
                    L(
                        standard=(
                            "The scheduler orders projects and workloads and "
                            "binds what fits. NVIDIA's documentation states that "
                            "over-quota resources are allocated only after all "
                            "in-quota allocations are satisfied. Step 5 of the "
                            "trace shows the order inside one cycle: Robotics' "
                            "in-quota job is placed before its over-quota one."
                        ),
                        novice=(
                            "The scheduler puts the projects and their jobs in order, and "
                            "gives GPUs to the ones that fit. NVIDIA's documentation states "
                            "that GPUs beyond a quota are handed out only after every "
                            "request inside a quota has been met. Step 5 of the playback "
                            "shows that order within a single round. The Robotics team's "
                            "job that fits inside its quota is placed before its job that "
                            "goes beyond it."
                        ),
                        expert=(
                            "Orders projects and workloads and binds what fits; over-quota "
                            "is allocated only after all in-quota allocations (NVIDIA). "
                            "Step 5 shows it within one cycle: Robotics' in-quota job "
                            "before its over-quota one."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="reclaim",
                name="Reclaim",
                summary=(
                    (
                        term("reclaim", "Take GPUs back from a project running over quota, to serve another project inside its quota.")
                    )
                ),
                details=(
                    "Reclaim acts between projects and between "
                    "departments. It rests on fairness between queues, "
                    "not on workload priority. The evicted workload goes "
                    "back to pending. NVIDIA's Run:ai pages do not say "
                    "which over-quota workload is chosen. KAI "
                    "Scheduler's documentation and source do: the victim "
                    "must be preemptible, in another queue, and that "
                    "queue must be above its fair share or its deserved "
                    "quota; a queue using only its quota is not "
                    "reclaimed from by default. Candidate queues are "
                    "taken in the reverse of scheduling order, so "
                    "between queues of equal priority the one holding "
                    "the most against its fair share goes first, and "
                    "inside a queue the lowest-priority "
                    "workload goes first and then the most recently "
                    "created. Victims are added until a simulation "
                    "places the whole pending workload. The twin uses a "
                    "simpler rule that gives the same victim on this "
                    "day: the project with the most GPUs over quota "
                    "(Vision, 8, against Robotics, 2), then the lowest "
                    "priority, then the most recently started. Taking "
                    "quota as a stand-in for fair share, a ratio puts "
                    "Vision first as well: it holds 20 GPUs against 12, "
                    "and Robotics 10 against 8."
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
                    L(
                        standard=(
                            "Preempt is the within-queue action: it never "
                            "crosses a project boundary. People often say "
                            "preemption for both, but the two answer different "
                            "questions. Reclaim settles who is owed GPUs between "
                            "teams. Preempt settles what a single team would "
                            "rather run. Not simulated here."
                        ),
                        novice=(
                            "Preempt works inside a single project's waiting line. It never "
                            "reaches across from one project to another. People often use "
                            "the word preemption for both this and reclaim, but the two "
                            "answer different questions. Reclaim settles which team is owed "
                            "GPUs. Preempt settles which of its own jobs a single team "
                            "would prefer to run. This twin does not simulate it."
                        ),
                        expert=(
                            "The within-queue action; never crosses a project boundary. "
                            "Reclaim settles who is owed GPUs between teams; preempt "
                            "settles what one team would rather run. Not simulated."
                        ),
                    )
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
                    L(
                        standard=(
                            "A pool can have enough free GPUs in total and no "
                            "single node with enough of them. Consolidation "
                            "repacks preemptible workloads to open a large "
                            "enough gap. This twin's pool places a workload on "
                            "any free GPUs and lets it span nodes, so the "
                            "problem does not arise in the trace."
                        ),
                        novice=(
                            "A group of servers can have enough free GPUs in total, and "
                            "still have no single server with enough of them free for a job "
                            "that needs them together. Consolidation fixes that. It moves "
                            "running jobs that are allowed to be stopped, packing them "
                            "together so that a large enough gap opens up. In this twin's "
                            "pool a job can be placed on any free GPUs, and it may be "
                            "spread across servers. So the problem never comes up in the "
                            "playback."
                        ),
                        expert=(
                            "Enough free GPUs in total, no node with enough: consolidation "
                            "repacks preemptible workloads to open a gap. The twin's pool "
                            "lets a workload span nodes, so it does not arise in the trace."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="placement",
        name="How a workload lands on GPUs",
        blurb=(
            L(
                standard=(
                    "All of a workload's GPUs at once, and a choice of where."
                ),
                novice=(
                    "A job receives all of its GPUs at the same moment, and the "
                    "scheduler has a choice about which ones to give it."
                ),
                expert=(
                    "All-or-nothing binding, and node choice."
                ),
            )
        ),
        limits="Placement in this twin is illustrative: first free GPU, no topology",
        region_ids=_NODES,
        options=[
            CatalogOption(
                id="gang-scheduling",
                name="Gang scheduling",
                summary=(
                    (
                        term("gang scheduling", "A workload's pods are all bound together or all left pending.")
                    )
                ),
                details=(
                    L(
                        standard=(
                            "A distributed training job that holds five of its "
                            "eight GPUs does no work and blocks five GPUs. Gang "
                            "scheduling removes that state: the whole group is "
                            "bound or the whole group waits and is retried next "
                            "cycle. It is also why this twin's idle counter "
                            "counts a waiting workload only when every one of "
                            "its GPUs would fit."
                        ),
                        novice=(
                            "Picture a training job that is spread across eight GPUs but "
                            "has been given only five. It cannot do any work, and it is "
                            "keeping five GPUs away from everyone else. Gang scheduling "
                            "makes that situation impossible. Either the whole job is given "
                            "its GPUs, or the whole job waits and is tried again in the "
                            "next round. This is also why the twin's counter of idle GPUs "
                            "counts a waiting job only when every one of the GPUs it needs "
                            "would fit."
                        ),
                        expert=(
                            "A distributed job holding five of eight GPUs does no work and "
                            "blocks five. Gang scheduling removes that state: bind the "
                            "whole group or retry next cycle. Hence the idle counter counts "
                            "a waiting workload only when all its GPUs would fit."
                        ),
                    )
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
            L(
                standard=(
                    "When more than one project wants to borrow, something has "
                    "to decide."
                ),
                novice=(
                    "When more than one team wants to borrow the spare GPUs, "
                    "something has to decide who gets them."
                ),
                expert=(
                    "Dividing the over-quota pool."
                ),
            )
        ),
        limits="Not simulated: the trace never has two projects competing for the last idle GPUs",
        region_ids=["kai-scheduler"],
        options=[
            CatalogOption(
                id="fairshare",
                name="Fairshare",
                summary=(
                    (
                        term("fairshare", "Deserved quota plus a weighted share of what is unused, recomputed every cycle.")
                    )
                ),
                details=(
                    L(
                        standard=(
                            "A project's fairshare is capped by what its "
                            "workloads actually request. When one queue is below "
                            "its fairshare and another above, the scheduler "
                            "rebalances, which can evict over-quota preemptible "
                            "workloads. An example in NVIDIA's documentation: 20 "
                            "unused GPUs and a project holding 3 of 6 weight "
                            "units gets 10 of them, for a fairshare of its quota "
                            "plus 10."
                        ),
                        novice=(
                            "A project's fairshare is the number of GPUs the scheduler "
                            "works out that it ought to have. It can never be more than the "
                            "project's jobs are actually asking for. When one waiting line "
                            "has less than its fairshare and another has more, the "
                            "scheduler evens things out. That can mean stopping jobs that "
                            "are running on GPUs beyond their quota. NVIDIA's documentation "
                            "gives an example. There are 20 unused GPUs, and one project "
                            "holds 3 of the 6 units of weight. It gets 10 of the 20. Its "
                            "fairshare is its quota plus 10."
                        ),
                        expert=(
                            "Capped by actual requests. A queue below fairshare with "
                            "another above triggers rebalancing, which can evict over-quota "
                            "preemptible workloads. NVIDIA's example: 20 unused GPUs, a "
                            "project with 3 of 6 weight units gets 10, so fairshare is "
                            "quota plus 10."
                        ),
                    )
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
                    L(
                        standard=(
                            "An optional mode per node pool. The scheduler keeps "
                            "each project's historical usage and gives the "
                            "over-quota pool to those who have used less than "
                            "their weight. It applies only to over-quota "
                            "resources; deserved quota is untouched. It answers "
                            "the complaint that whoever submits first keeps the "
                            "spare GPUs indefinitely."
                        ),
                        novice=(
                            "This is an optional setting that can be switched on for a "
                            "group of servers. The scheduler keeps a record of how many "
                            "GPU-hours each project has used in the recent past. It gives "
                            "the spare GPUs to the projects that have used less than their "
                            "weight says they should have. It applies only to the spare "
                            "GPUs. The deserved quotas are not affected. It answers a "
                            "common complaint: that whoever submits a job first keeps the "
                            "spare GPUs for as long as they like."
                        ),
                        expert=(
                            "Optional, per node pool: historical usage is tracked and the "
                            "over-quota pool goes to those under their weight. Over-quota "
                            "only; deserved quota untouched. Answers "
                            "first-submitter-keeps-the-spare."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="gpu-sharing",
        name="Less than one GPU",
        blurb=(
            L(
                standard=(
                    "Several small workloads on one device. The trace uses whole "
                    "GPUs; this is the other axis of sharing."
                ),
                novice=(
                    "Several small jobs can share a single GPU. The playback uses "
                    "only whole GPUs. This section is about that other kind of "
                    "sharing."
                ),
                expert=(
                    "Sub-GPU sharing; the trace uses whole GPUs."
                ),
            )
        ),
        limits="Not in the trace. NVIDIA's 2.26 documentation says Run:ai GPU fractions and MIG mode cannot be used on the same node; the 3.0 fractions page does not repeat the sentence",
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
                    "cannot use another's. Fractions divide memory; how "
                    "the workloads share the GPU's compute is a separate "
                    "setting. The mechanism changed in version 3.0. "
                    "Through 2.26 the enforcement was Run:ai's own "
                    "software on each node. In 3.0 NVIDIA's "
                    "documentation says that implementation is replaced "
                    "by memory partitioning built into CUDA, which needs "
                    "CUDA 13.4 or later, driver r615 or later and GPU "
                    "Operator 26.7.1 or later on every GPU node. The "
                    "October 2026 release publishes the GPU Fractioning "
                    "Operator as its own open source component."
                ),
            ),
            CatalogOption(
                id="time-slicing",
                name="GPU compute modes: time-slicing and SM-sharing",
                summary=(
                    "How workloads holding fractions of one GPU divide "
                    "its compute: in turns, or at the same time."
                ),
                details=(
                    "The version 3.0 documentation gives two compute "
                    "modes, set per workload. Time-slicing is the "
                    "default: workloads take turns on the whole GPU. "
                    "SM-sharing divides the GPU's streaming "
                    "multiprocessors so the workloads run at once, and "
                    "they then share one error domain. In both, each "
                    "workload gets a roughly equal share when all are "
                    "busy and unused compute goes to the others. The "
                    "2.26 documentation described something else under "
                    "the name time-slicing: a strict mode that gave "
                    "each workload a compute share equal to its memory "
                    "fraction, and a fair mode that guaranteed that "
                    "share and let it use more. Those modes are not in "
                    "the 3.0 pages. This is software sharing on one "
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
                    "2.26 documentation says fractions and MIG mode "
                    "cannot be used on the same node; the 3.0 fractions "
                    "page does not repeat that sentence, and this twin "
                    "does not conclude from its absence that they can be."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="checkpointing",
        name="Surviving an eviction",
        blurb=(
            L(
                standard=(
                    "The scheduler stops and restarts a workload. Saving its "
                    "state is the workload's job."
                ),
                novice=(
                    "The scheduler stops a job and starts it again later. Saving "
                    "the job's progress in between is something the job has to do "
                    "for itself."
                ),
                expert=(
                    "The scheduler evicts and restarts; state is the workload's "
                    "job."
                ),
            )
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
                    L(
                        standard=(
                            "The work at risk at any moment is the time since "
                            "the last save, multiplied by the GPUs held. A "
                            "shorter interval loses less at an eviction and "
                            "spends more time writing. PhysicsAIFactory/ works "
                            "through that trade for hardware failures and finds "
                            "an optimum in the middle; evictions are one more "
                            "cause of interruption in the same arithmetic."
                        ),
                        novice=(
                            "At any moment, the work a job could lose is the time since it "
                            "last saved its progress, multiplied by the number of GPUs it "
                            "holds. Saving more often means less is lost when the job is "
                            "stopped, but more time is spent writing the saved copies. "
                            "Another app in this repo, PhysicsAIFactory, works through that "
                            "trade-off for hardware failures and finds that the best answer "
                            "lies in the middle. Being stopped by the scheduler is one more "
                            "cause of interruption in the same sum."
                        ),
                        expert=(
                            "Work at risk is time since last save times GPUs held. Shorter "
                            "intervals lose less and write more. PhysicsAIFactory/ finds "
                            "the optimum for hardware failures; evictions are another "
                            "interruption source in the same arithmetic."
                        ),
                    )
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
                    L(
                        standard=(
                            "NVIDIA's documentation describes a hook called "
                            "before a workload is suspended: by default it has "
                            "30 seconds to save its checkpoints, configurable up "
                            "to 5 minutes. The same page describes a grace "
                            "period for standard and distributed training, a "
                            "configurable delay before a workload is forcibly "
                            "stopped, and gives no figure for it. The signal "
                            "has to be passed from the startup script to the "
                            "training process for the handler to see it. A "
                            "workload that does this loses almost nothing at a "
                            "reclaim. The sweep in the trace does not."
                        ),
                        novice=(
                            "NVIDIA's documentation describes a warning that a job receives "
                            "before it is paused. Unless the setting is changed, the job "
                            "has 30 seconds to save its progress, and the time can be set "
                            "as high as 5 minutes. The same page describes a grace period "
                            "for training jobs, a delay that can be adjusted before a job "
                            "is stopped by force, and it gives no figure for it. One "
                            "practical point matters here. The warning signal has to be "
                            "passed on from the job's start-up script to the training "
                            "program itself, or the program never sees it. A job that "
                            "handles the signal loses almost nothing when its GPUs are "
                            "taken back. The sweep job in the playback does not handle it."
                        ),
                        expert=(
                            "A pre-suspend hook: 30 seconds by default to checkpoint, "
                            "configurable up to 5 minutes. A grace period before forced "
                            "stop for standard and distributed training is described with "
                            "no figure. The signal must be forwarded from the startup "
                            "script to the training process. A workload that handles it "
                            "loses almost nothing at a reclaim; the trace's sweep does not."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="shared-checkpoint-storage",
                name="Checkpoints on shared storage",
                summary=(
                    "Write them where every node can read them."
                ),
                details=(
                    L(
                        standard=(
                            "A resumed workload may land on a different node, so "
                            "a checkpoint on a node's local disk may be out of "
                            "reach. NVIDIA's documentation recommends shared "
                            "network storage such as NFS, and notes that the "
                            "resumed workload runs the same startup script as "
                            "the first time: the script must look for a "
                            "checkpoint and load it."
                        ),
                        novice=(
                            "A job that starts again may be placed on a different server "
                            "from the one it was running on. A saved copy of its progress "
                            "on the first server's own disk may then be out of reach. So "
                            "NVIDIA's documentation recommends storage on the network that "
                            "every server shares, such as NFS. It also notes that the "
                            "restarted job runs the same start-up script as it did the "
                            "first time. So the script itself has to look for a saved copy "
                            "and load it."
                        ),
                        expert=(
                            "A resumed workload may land elsewhere, so node-local "
                            "checkpoints may be unreachable. NVIDIA recommends shared "
                            "network storage such as NFS; the resumed workload runs the "
                            "same startup script, which must find and load the checkpoint."
                        ),
                    )
                ),
            ),
        ],
    ),
]
