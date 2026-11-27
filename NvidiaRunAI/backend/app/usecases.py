"""Use-case build sheets for the NVIDIA Run:ai twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). All three deployments are representative, not named
customers, and their sizes and timings are illustrative."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="shared-research-pool",
        title="Three research groups stop owning servers (representative)",
        summary=(
            "Groups that each bought their own GPU servers, and each "
            "queue for their own while the others' sit idle."
        ),
        narrative=[
            (
                "Each group was funded separately and bought separately, "
                "so each has its own servers. Usage is uneven: one group "
                "is always full before a conference deadline while "
                "another's GPUs idle between projects. Lending by "
                "agreement has been tried and fails for a plain reason. "
                "Nobody will lend a GPU they cannot be sure of getting "
                "back the moment they need it."
            ),
            (
                "The servers go into one node pool and each group gets a "
                "project whose deserved quota equals what it contributed. "
                "Nothing is lost by joining: the quota is at least what "
                "the group had. Training is submitted as preemptible, so "
                "it can spill past quota when GPUs are idle. Notebooks "
                "stay non-preemptible and inside quota. This is the day "
                "on this twin's first page."
            ),
            (
                "The condition that makes it work is checkpointing. A "
                "group that borrows must expect to be evicted and must "
                "save its state, on shared storage, often enough that an "
                "eviction is an annoyance. Groups that do not will "
                "experience the pool as unreliable, and they will be "
                "right about their own jobs."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="runai-community", qty=1,
                rationale="A research department can run the open source platform itself; support is the trade.",
            ),
            UseCaseItem(
                category_id="tenancy", option_id="node-pool", qty=1,
                rationale="The contributed servers are the same GPU generation, so one pool serves everyone.",
            ),
            UseCaseItem(
                category_id="tenancy", option_id="project", qty=3,
                rationale="One per group, so each has a queue and a quota of its own.",
            ),
            UseCaseItem(
                category_id="quota", option_id="deserved-quota", qty=3,
                rationale="Set to what each group brought. That is the promise that gets them to join.",
            ),
            UseCaseItem(
                category_id="workload-priority", option_id="preemptible", qty=1,
                rationale="Training runs preemptible, which is what lets it use another group's idle GPUs.",
            ),
            UseCaseItem(
                category_id="actions", option_id="reclaim", qty=1,
                rationale="The mechanism that makes lending safe for the lender.",
            ),
            UseCaseItem(
                category_id="checkpointing", option_id="periodic-checkpoint", qty=1,
                rationale="Bounds what a borrower loses at an eviction.",
            ),
            UseCaseItem(
                category_id="checkpointing", option_id="shared-checkpoint-storage", qty=1,
                rationale="A resumed job may land on another group's server.",
            ),
        ],
        outcomes=[
            Stat(label="Idle GPUs while a job waits", value="0 in the twin's day, against up to 10 with fences"),
            Stat(label="Wait for your own quota", value="About the length of an eviction; 1 minute in the twin"),
            Stat(label="Cost", value="Work since the last checkpoint, for the borrower only; 200 GPU-minutes in the twin"),
            Stat(label="All figures", value="Illustrative, from this twin's invented day"),
        ],
    ),
    UseCase(
        id="inference-by-day-training-by-night",
        title="Inference by day, training in the trough (representative)",
        summary=(
            "A product team whose inference demand peaks in working "
            "hours and whose training team wants every GPU it can get."
        ),
        narrative=[
            (
                "The inference services are sized for the daytime peak "
                "and must never be interrupted. At night most of that "
                "capacity is unused. The training team, in the same "
                "building, has a backlog. Two clusters would mean buying "
                "the peak twice."
            ),
            (
                "Inference runs as non-preemptible workloads inside its "
                "project's deserved quota, which is set to the peak. "
                "Training runs as preemptible workloads in a second "
                "project with a smaller quota. At night training runs "
                "far over its quota on what inference is not using. In "
                "the morning, as inference scales up inside its quota, "
                "the scheduler reclaims the GPUs and training shrinks "
                "back."
            ),
            (
                "Two details decide whether this is pleasant. Training "
                "jobs should catch the termination signal and save, "
                "since the morning reclaim is predictable and happens "
                "every day. And the inference services cannot themselves "
                "burst past quota, because non-preemptible workloads run "
                "only inside it. If the peak grows, the quota has to "
                "grow with it."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="runai-supported", qty=1,
                rationale="Production inference is on the cluster; the team wants a support contract.",
            ),
            UseCaseItem(
                category_id="tenancy", option_id="project", qty=2,
                rationale="One for inference, one for training.",
            ),
            UseCaseItem(
                category_id="workload-priority", option_id="non-preemptible", qty=1,
                rationale="Inference must not be evicted, and accepts running only inside quota in exchange.",
            ),
            UseCaseItem(
                category_id="workload-priority", option_id="preemptible", qty=1,
                rationale="Training takes the trough and gives it back.",
            ),
            UseCaseItem(
                category_id="quota", option_id="over-quota-weight", qty=1,
                rationale="Decides how the night's spare GPUs divide if a third project appears.",
            ),
            UseCaseItem(
                category_id="checkpointing", option_id="exit-hook", qty=1,
                rationale="The reclaim comes every morning; saving on the signal makes it nearly free.",
            ),
            UseCaseItem(
                category_id="gpu-sharing", option_id="fractions", qty=1,
                rationale="Small models share a GPU's memory, so the daytime quota goes further.",
            ),
        ],
        outcomes=[
            Stat(label="Clusters", value="1, sized for the inference peak"),
            Stat(label="Night-time GPUs", value="Used by training over quota"),
            Stat(label="Inference interruptions from scheduling", value="None: non-preemptible workloads are never evicted"),
            Stat(label="Limit to know", value="Inference cannot exceed its own quota, even when GPUs are idle"),
        ],
    ),
    UseCase(
        id="kai-on-an-existing-cluster",
        title="Only the scheduler, on a cluster you already run (representative)",
        summary=(
            "A platform team with Kubernetes, GPUs, and distributed "
            "training jobs that deadlock on partial allocations."
        ),
        narrative=[
            (
                "The default Kubernetes scheduler places pods one at a "
                "time. A training job of eight workers can get five and "
                "wait for three, holding five GPUs and doing nothing, "
                "while a second job holds the other three and waits for "
                "five. The team's namespaces have hard resource quotas, "
                "which are fences, so idle GPUs in one namespace do not "
                "help another."
            ),
            (
                "The team installs KAI Scheduler beside the default one "
                "and points GPU workloads at it. Queues replace the hard "
                "quotas: each team's queue has a quota, an over-quota "
                "weight and, where wanted, a limit. Gang scheduling ends "
                "the partial allocations. There is no control plane or "
                "user interface in this build; queues are Kubernetes "
                "objects kept in the team's own repository."
            ),
            (
                "This is the smallest way to get the behaviour in this "
                "twin's trace. What it leaves out is what the platform "
                "adds around the scheduler: self-service projects, "
                "policies, dashboards and workload templates. A team "
                "that later wants those can install the open source "
                "platform on the same cluster."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="kai-alone", qty=1,
                rationale="Apache 2.0, and nothing else to operate.",
            ),
            UseCaseItem(
                category_id="placement", option_id="gang-scheduling", qty=1,
                rationale="The reason for the change: no more jobs holding part of what they need.",
            ),
            UseCaseItem(
                category_id="quota", option_id="deserved-quota", qty=4,
                rationale="One queue per team, replacing a hard namespace quota.",
            ),
            UseCaseItem(
                category_id="quota", option_id="limit", qty=1,
                rationale="One team is billed per GPU and wants a ceiling. The limit is the fence, where a fence is wanted.",
            ),
            UseCaseItem(
                category_id="actions", option_id="reclaim", qty=1,
                rationale="Lets the other three teams lend safely.",
            ),
            UseCaseItem(
                category_id="fairness", option_id="time-based-fairshare", qty=1,
                rationale="Stops the first team to submit from keeping the spare GPUs all week.",
            ),
        ],
        outcomes=[
            Stat(label="Partial allocations", value="None: a job is bound whole or waits whole"),
            Stat(label="Software added", value="One scheduler; no control plane, no UI"),
            Stat(label="Licence", value="Apache 2.0 (NVIDIA)"),
            Stat(label="Support", value="Community; NVIDIA enterprise support is not part of the open source release"),
        ],
    ),
]
