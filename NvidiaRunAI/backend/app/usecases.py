"""Use-case build sheets for the NVIDIA Run:ai twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). All three deployments are representative, not named
customers, and their sizes and timings are illustrative."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="shared-research-pool",
        title="Three research groups stop owning servers (representative)",
        summary=(
            L(
                standard=(
                    "Groups that each bought their own GPU servers, and each "
                    "queue for their own while the others' sit idle."
                ),
                novice=(
                    "Several research groups each bought their own GPU servers. "
                    "Each group waits in line for its own servers, while the other "
                    "groups' servers sit doing nothing."
                ),
                expert=(
                    "Per-group GPU servers: each group queues for its own while the "
                    "others' idle."
                ),
            )
        ),
        narrative=[
            (
                L(
                    standard=(
                        "Each group was funded separately and bought separately, "
                        "so each has its own servers. Usage is uneven: one group "
                        "is always full before a conference deadline while "
                        "another's GPUs idle between projects. Lending by "
                        "agreement has been tried and fails for a plain reason. "
                        "Nobody will lend a GPU they cannot be sure of getting "
                        "back the moment they need it."
                    ),
                    novice=(
                        "Each group got its own funding and bought its own equipment, "
                        "so each has its own servers. They are used unevenly. One group "
                        "is always full in the weeks before a conference deadline, "
                        "while another group's GPUs sit idle between projects. The "
                        "groups have tried lending GPUs to each other by agreement. It "
                        "fails for a simple reason. Nobody will lend a GPU unless they "
                        "can be sure of getting it back the moment they need it."
                    ),
                    expert=(
                        "Separate funding, separate servers, uneven use: one group "
                        "saturated before a deadline, another idle between projects. "
                        "Lending by agreement fails because nobody lends a GPU without "
                        "a guaranteed immediate return."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The servers go into one node pool and each group gets a "
                        "project whose deserved quota equals what it contributed. "
                        "Nothing is lost by joining: the quota is at least what "
                        "the group had. Training is submitted as preemptible, so "
                        "it can spill past quota when GPUs are idle. Notebooks "
                        "stay non-preemptible and inside quota. This is the day "
                        "on this twin's first page."
                    ),
                    novice=(
                        "All the servers are put into one shared group, called a node "
                        "pool. Each research group gets a project, and the project's "
                        "deserved quota, the number of GPUs it can always get, equals "
                        "the number of GPUs the group put in. So no group loses "
                        "anything by joining. Its quota is at least what it had before. "
                        "Training jobs are submitted as preemptible, which means the "
                        "scheduler is allowed to stop them. In return they may use more "
                        "GPUs than the quota whenever GPUs are sitting idle. Notebooks, "
                        "the interactive sessions researchers work in directly, stay "
                        "non-preemptible and inside the quota, so they are never "
                        "stopped. This is the day shown on the first page of this twin."
                    ),
                    expert=(
                        "One node pool; each group gets a project with deserved quota "
                        "equal to its contribution, so joining costs nothing. Training "
                        "is preemptible and spills over quota onto idle GPUs; notebooks "
                        "are non-preemptible and in-quota. This is the trace's day."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The condition that makes it work is checkpointing. A "
                        "group that borrows must expect to be evicted and must "
                        "save its state, on shared storage, often enough that an "
                        "eviction is an annoyance. Groups that do not will "
                        "experience the pool as unreliable, and they will be "
                        "right about their own jobs."
                    ),
                    novice=(
                        "One thing has to be true for this to work: jobs must save "
                        "their progress, which is called checkpointing. A group that "
                        "borrows GPUs must expect to have its job stopped. It must save "
                        "the job's progress to shared storage often enough that being "
                        "stopped is only a nuisance. Groups that do not do this will "
                        "find the shared pool unreliable. About their own jobs, they "
                        "will be right."
                    ),
                    expert=(
                        "It depends on checkpointing: borrowers must expect eviction "
                        "and save to shared storage often enough to make it an "
                        "annoyance. Those who do not will find the pool unreliable, "
                        "correctly, for their own jobs."
                    ),
                )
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
            L(
                standard=(
                    "A product team whose inference demand peaks in working "
                    "hours and whose training team wants every GPU it can get."
                ),
                novice=(
                    "A product team runs AI models that answer users' requests, "
                    "which is called inference, and the demand is highest during "
                    "working hours. A training team in the same company wants every "
                    "GPU it can get."
                ),
                expert=(
                    "Inference demand peaks in working hours; training wants every "
                    "spare GPU."
                ),
            )
        ),
        narrative=[
            (
                L(
                    standard=(
                        "The inference services are sized for the daytime peak "
                        "and must never be interrupted. At night most of that "
                        "capacity is unused. The training team, in the same "
                        "building, has a backlog. Two clusters would mean buying "
                        "the peak twice."
                    ),
                    novice=(
                        "The services that answer users' requests have enough GPUs for "
                        "the busiest part of the day, and they must never be "
                        "interrupted. At night most of those GPUs go unused. The "
                        "training team, in the same building, has a pile of work "
                        "waiting. Building two separate clusters would mean paying for "
                        "the daytime peak twice."
                    ),
                    expert=(
                        "Inference is sized for the daytime peak and must not be "
                        "interrupted; at night most of it idles while training has a "
                        "backlog. Two clusters buy the peak twice."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "Inference runs as non-preemptible workloads inside its "
                        "project's deserved quota, which is set to the peak. "
                        "Training runs as preemptible workloads in a second "
                        "project with a smaller quota. At night training runs "
                        "far over its quota on what inference is not using. In "
                        "the morning, as inference scales up inside its quota, "
                        "the scheduler reclaims the GPUs and training shrinks "
                        "back."
                    ),
                    novice=(
                        "The inference services run as non-preemptible jobs, which the "
                        "scheduler never stops. They stay inside their project's "
                        "deserved quota, and that quota is set to the daytime peak. "
                        "Training runs as preemptible jobs, which may be stopped, in a "
                        "second project that has a smaller quota. At night, training "
                        "uses far more GPUs than its quota, running on the ones "
                        "inference is not using. In the morning the inference services "
                        "grow again, inside their quota. As they do, the scheduler "
                        "takes the GPUs back and training shrinks to what it had."
                    ),
                    expert=(
                        "Inference: non-preemptible, in a project whose deserved quota "
                        "is the peak. Training: preemptible, in a second project with a "
                        "smaller quota, running far over quota at night. In the morning "
                        "inference scales up in-quota, the scheduler reclaims, and "
                        "training shrinks back."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "Two details decide whether this is pleasant. Training "
                        "jobs should catch the termination signal and save, "
                        "since the morning reclaim is predictable and happens "
                        "every day. And the inference services cannot themselves "
                        "burst past quota, because non-preemptible workloads run "
                        "only inside it. If the peak grows, the quota has to "
                        "grow with it."
                    ),
                    novice=(
                        "Two details decide whether this arrangement is pleasant to "
                        "live with. The first concerns training. The GPUs are taken "
                        "back every morning at a time anyone can predict. So a training "
                        "job should watch for the signal that it is about to be "
                        "stopped, and save its progress when the signal comes. The "
                        "second concerns inference. The inference services cannot go "
                        "above their own quota, because jobs that are never stopped are "
                        "allowed to run only inside the quota. If the daytime peak "
                        "grows, the quota has to be raised with it."
                    ),
                    expert=(
                        "Two details. Training should catch the termination signal and "
                        "save, since the morning reclaim is daily and predictable. And "
                        "inference cannot burst past quota, because non-preemptible "
                        "workloads run only inside it: a growing peak needs a growing "
                        "quota."
                    ),
                )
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
            L(
                standard=(
                    "A platform team with Kubernetes, GPUs, and distributed "
                    "training jobs that deadlock on partial allocations."
                ),
                novice=(
                    "A team already runs Kubernetes, a system for running programs "
                    "across many machines, on servers with GPUs. Their training "
                    "jobs each need several GPUs at once. The jobs keep getting "
                    "stuck, each holding some of the GPUs it needs and waiting for "
                    "the rest."
                ),
                expert=(
                    "An existing Kubernetes GPU cluster whose distributed training "
                    "jobs deadlock on partial allocations."
                ),
            )
        ),
        narrative=[
            (
                L(
                    standard=(
                        "The default Kubernetes scheduler places pods one at a "
                        "time. A training job of eight workers can get five and "
                        "wait for three, holding five GPUs and doing nothing, "
                        "while a second job holds the other three and waits for "
                        "five. The team's namespaces have hard resource quotas, "
                        "which are fences, so idle GPUs in one namespace do not "
                        "help another."
                    ),
                    novice=(
                        "The scheduler built into Kubernetes places the parts of a job "
                        "one at a time. A part of a job is called a pod. Take a "
                        "training job with eight workers. It can be given five GPUs and "
                        "left waiting for three more. It holds the five and does "
                        "nothing with them. Meanwhile a second job holds the other "
                        "three and waits for five. Neither can ever start. The team has "
                        "also given each group its own area, called a namespace, with a "
                        "fixed cap on GPUs. Those caps are fences. An idle GPU in one "
                        "namespace is no help to a job in another."
                    ),
                    expert=(
                        "The default scheduler binds pods one at a time: an "
                        "eight-worker job gets five GPUs and waits for three while "
                        "another holds three and waits for five. Namespaces carry hard "
                        "resource quotas, which are fences, so idle GPUs do not cross."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The team installs KAI Scheduler beside the default one "
                        "and points GPU workloads at it. Queues replace the hard "
                        "quotas: each team's queue has a quota, an over-quota "
                        "weight and, where wanted, a limit. Gang scheduling ends "
                        "the partial allocations. There is no control plane or "
                        "user interface in this build; queues are Kubernetes "
                        "objects kept in the team's own repository."
                    ),
                    novice=(
                        "The team installs KAI Scheduler next to the built-in one and "
                        "tells its GPU jobs to use it. Waiting lines, called queues, "
                        "take the place of the fixed caps. Each group's queue has a "
                        "quota, a weight that sets its share of spare GPUs and, where "
                        "the team wants one, a hard limit. Gang scheduling puts an end "
                        "to half-started jobs, because a job gets all of its GPUs "
                        "together or none. Installed this way there are no management "
                        "screens and no central service for setting the rules. The "
                        "queues are written as Kubernetes settings and kept in the "
                        "team's own store of configuration files."
                    ),
                    expert=(
                        "KAI Scheduler is installed beside the default one and GPU "
                        "workloads are pointed at it. Queues replace the hard quotas: "
                        "quota, over-quota weight and optional limit per team. Gang "
                        "scheduling ends partial allocations. No control plane or UI; "
                        "queues are Kubernetes objects in the team's repository."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "This is the smallest way to get the behaviour in this "
                        "twin's trace. What it leaves out is what the platform "
                        "adds around the scheduler: self-service projects, "
                        "policies, dashboards and workload templates. A team "
                        "that later wants those can install the open source "
                        "platform on the same cluster."
                    ),
                    novice=(
                        "This is the smallest installation that gives the behaviour "
                        "shown in this twin's playback. What it leaves out is "
                        "everything the full platform adds around the scheduler: a way "
                        "for teams to set up their own projects, policies, screens that "
                        "show what is happening, and ready-made templates for jobs. A "
                        "team that wants those later can install the open source "
                        "platform on the same cluster."
                    ),
                    expert=(
                        "The minimum that yields the trace's behaviour. Missing is what "
                        "the platform adds: self-service projects, policies, "
                        "dashboards, workload templates. The open source platform can "
                        "be installed on the same cluster later."
                    ),
                )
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
