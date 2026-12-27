"""Use-case build sheets for the Multi-Instance GPU twin: backend data.
Every ``category_id``/``option_id`` must resolve against catalog.py
(enforced in tests/test_catalog.py). All three deployments are
representative, not reports of named customers; quantities and outcomes are
illustrative arithmetic on the trace's own numbers."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="four-inference-tenants",
        title="Four teams' inference services on one GPU (representative)",
        summary=(
            "Four services owned by four teams share an H100. Each has a "
            "latency target, and none may be able to break another's."
        ),
        narrative=[
            L(
                standard=(
                    "A platform group runs model-serving for several product "
                    "teams. No single service fills an H100, so giving each its "
                    "own GPU strands most of every card. Time-slicing would use "
                    "the capacity, and it would also let any team that scales "
                    "up its replica count take time from the rest, because the "
                    "GPU gives an equal share of time to every process."
                ),
                novice=(
                    "A platform group runs AI models as services for several "
                    "product teams. No one service needs a whole H100. Giving each "
                    "service a GPU of its own would leave most of every card idle. "
                    "Time-slicing, where the services take turns on one GPU, would "
                    "put the capacity to use. But it has a weakness. The GPU gives "
                    "an equal share of time to every process, so a team that "
                    "starts more copies of its service takes time away from all "
                    "the others."
                ),
                expert=(
                    "No single service fills an H100, so a GPU each strands most "
                    "of every card. Time-slicing uses the capacity but lets any "
                    "team that scales its replicas take time from the rest, since "
                    "every process gets an equal share."
                ),
            ),
            L(
                standard=(
                    "The group cuts each GPU as the map draws it: three "
                    "2g.20gb instances and one 1g.20gb, the last for a service "
                    "whose model is large and whose traffic is light. This is "
                    "the trace. When one team's sweep saturates its instance, "
                    "its own queue grows and nobody else's latency moves. When "
                    "its application faults, three services keep serving."
                ),
                novice=(
                    "The group cuts each GPU the way the map draws it. There are "
                    "three 2g.20gb instances, and one 1g.20gb instance for a "
                    "service whose model is large but whose traffic is light. This "
                    "is the situation the trace plays. When one team sends its "
                    "instance more work than it can handle, that team's own queue "
                    "grows, and nobody else's response time changes. When that "
                    "team's application crashes, the other three services keep "
                    "serving."
                ),
                expert=(
                    "Each GPU is cut as drawn: three 2g.20gb and one 1g.20gb, the "
                    "last for a large model with light traffic. This is the trace. "
                    "A saturating sweep grows only its own queue; an application "
                    "fault leaves three services serving."
                ),
            ),
            L(
                standard=(
                    "The price appears on the same step. Thirty percent of the "
                    "GPU sits idle while one team waits, and the group cannot "
                    "lend it without stopping the instances involved. In a "
                    "server such as the one in the DellPowerEdgeXE9680 twin, "
                    "with eight GPUs, the group cuts some GPUs and leaves "
                    "others whole for the jobs that need them."
                ),
                novice=(
                    "The price shows up on the same step of the trace. Thirty "
                    "percent of the GPU sits idle while one team waits for "
                    "capacity. The group cannot lend that idle part to the team "
                    "without stopping the instances involved. A server like the "
                    "one in the DellPowerEdgeXE9680 twin has eight GPUs. On such a "
                    "server the group cuts some GPUs and leaves others whole, for "
                    "the jobs that need a whole one."
                ),
                expert=(
                    "The price, on the same step: 30 percent of the GPU idle while "
                    "one team waits, unlendable without stopping the instances "
                    "involved. On an eight-GPU server such as the "
                    "DellPowerEdgeXE9680 twin's, some GPUs are cut and others left "
                    "whole."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="gpu", option_id="h100", qty=1,
                rationale="Eight 10 GB memory slices divide cleanly into four 20 GB instances.",
            ),
            UseCaseItem(
                category_id="layout", option_id="l-mixed", qty=1,
                rationale="Uses all eight memory slices and all seven SM slices.",
            ),
            UseCaseItem(
                category_id="profile", option_id="p-2g20", qty=3,
                rationale="Three services with ordinary compute-to-memory ratios.",
            ),
            UseCaseItem(
                category_id="profile", option_id="p-1g20", qty=1,
                rationale="A large model with light traffic: memory without much compute.",
            ),
            UseCaseItem(
                category_id="orchestration", option_id="o-operator", qty=1,
                rationale="Mixed strategy, so each service requests its profile by name.",
            ),
            UseCaseItem(
                category_id="operations", option_id="x-faults", qty=1,
                rationale="The runbook states which faults stay in one instance and which drain the GPU.",
            ),
        ],
        outcomes=[
            Stat(label="Neighbours disturbed by one tenant's sweep or fault", value="0 (2, then 3, under time-slicing)"),
            Stat(label="Memory assigned", value="80 of 80 GB nominal"),
            Stat(label="Worst-step idle capacity stranded", value="30% of the GPU (illustrative)"),
        ],
    ),
    UseCase(
        id="seven-notebooks",
        title="Seven notebooks from one GPU (representative)",
        summary=(
            "A teaching cluster gives each student session a small GPU that "
            "another student's runaway cell cannot exhaust."
        ),
        narrative=[
            L(
                standard=(
                    "Interactive notebooks are idle most of the time and then "
                    "briefly greedy, and their authors are learning. The "
                    "failure the operators fear is memory: one session "
                    "allocates everything and six others get out-of-memory "
                    "errors they did not cause. Under time-slicing nothing "
                    "prevents that, since all processes allocate from one "
                    "pool."
                ),
                novice=(
                    "A notebook is an interactive page in which a student writes "
                    "and runs code a piece at a time. Notebooks sit idle most of "
                    "the time and then briefly want a great deal, and the people "
                    "using them are still learning. What the operators fear most "
                    "is a memory failure. One session takes all the GPU's memory, "
                    "and six other students get out-of-memory errors that they did "
                    "nothing to cause. With time-slicing, nothing prevents that, "
                    "because every program takes its memory from one shared pool."
                ),
                expert=(
                    "Notebooks idle, then spike, and their authors are learning. "
                    "The feared failure is memory: one session allocates "
                    "everything and six others take OOM errors they did not cause. "
                    "Time-slicing cannot prevent it; all processes allocate from "
                    "one pool."
                ),
            ),
            L(
                standard=(
                    "Seven 1g.10gb instances give each session its own memory "
                    "slice. A session that over-allocates gets its own error "
                    "and nobody else's. The operators accept two costs. One "
                    "memory slice of the eight belongs to no instance in this "
                    "layout. And a session that needs a bigger GPU for an "
                    "afternoon cannot borrow from idle neighbours; it has to "
                    "be moved to a node cut differently."
                ),
                novice=(
                    "Cutting the GPU into seven 1g.10gb instances gives every "
                    "session a slice of memory that is its own. A session that "
                    "asks for too much gets an error itself, and nobody else is "
                    "affected. The operators accept two costs. One of the GPU's "
                    "eight memory slices belongs to no instance in this layout, so "
                    "it goes unused. And a session that needs a bigger GPU for an "
                    "afternoon cannot borrow from neighbours that are idle. It has "
                    "to be moved to a server whose GPU is cut differently."
                ),
                expert=(
                    "Seven 1g.10gb instances: a slice of memory per session, and "
                    "over-allocation errors stay with their author. Two costs: one "
                    "of eight memory slices is unassigned, and a session needing "
                    "more cannot borrow from idle neighbours; it moves to a node "
                    "cut differently."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="gpu", option_id="h100", qty=1,
                rationale="Seven instances is the maximum on this class of GPU.",
            ),
            UseCaseItem(
                category_id="layout", option_id="l-seven", qty=1,
                rationale="Seven identical devices are simple to schedule.",
            ),
            UseCaseItem(
                category_id="profile", option_id="p-1g10", qty=7,
                rationale="One SM slice and nominally 10 GB per session.",
            ),
            UseCaseItem(
                category_id="memory", option_id="m-slices", qty=7,
                rationale="An over-allocating session fails alone.",
            ),
            UseCaseItem(
                category_id="operations", option_id="x-monitoring", qty=1,
                rationale="Per-session utilization comes from DCGM.",
            ),
        ],
        outcomes=[
            Stat(label="Sessions per GPU", value="7"),
            Stat(label="Memory slices assigned", value="7 of 8"),
            Stat(label="Sessions affected by one session's out-of-memory", value="1"),
        ],
    ),
    UseCase(
        id="one-team-batch",
        title="One team's batch queue, where MIG is the wrong tool (representative)",
        summary=(
            "A single team runs many small training jobs. They trust each "
            "other and want every idle cycle, so they do not cut the GPU."
        ),
        narrative=[
            L(
                standard=(
                    "The trace's counterfactual is not a straw man. During the "
                    "sweep it delivers 700 units where MIG delivers 490, "
                    "because it lends whatever is idle. A team whose jobs all "
                    "belong to the same people, restart cheaply from "
                    "checkpoints and have no latency target is paying for "
                    "walls it does not need if it uses MIG."
                ),
                novice=(
                    "The trace compares MIG with time-slicing on every step, and "
                    "time-slicing is not there just to lose. During the sweep it "
                    "delivers 700 units of work where MIG delivers 490, because it "
                    "lends out whatever capacity is idle. Consider a team whose "
                    "jobs all belong to the same people, can restart cheaply from "
                    "saved checkpoints, and have no response time to meet. If that "
                    "team uses MIG, it is paying for walls it does not need."
                ),
                expert=(
                    "The counterfactual is no straw man: in the sweep it delivers "
                    "700 units to MIG's 490 by lending idle capacity. One team "
                    "with mutually trusted, cheaply restartable, latency-free jobs "
                    "pays for walls it does not need under MIG."
                ),
            ),
            L(
                standard=(
                    "This team leaves the GPU whole and shares it by "
                    "time-slicing. It accepts what NVIDIA's documentation "
                    "says it must: no memory isolation and no fault isolation "
                    "between the jobs, and an equal share of time per process "
                    "whatever a job asked for. When a job misbehaves the team "
                    "restarts the batch. A scheduler that hands out fractions "
                    "job by job, the subject of the sibling NvidiaRunAI twin, "
                    "is the next step if the queue grows."
                ),
                novice=(
                    "So this team leaves the GPU whole and shares it by "
                    "time-slicing, with the jobs taking turns. It accepts what "
                    "NVIDIA's documentation says comes with that. Jobs are not "
                    "protected from one another's memory use or from one another's "
                    "crashes. And every process gets an equal share of time, "
                    "whatever a job asked for. When a job misbehaves, the team "
                    "restarts the batch. If the queue grows, the next step is a "
                    "scheduler that hands out fractions of a GPU job by job. The "
                    "sibling NvidiaRunAI twin is about one."
                ),
                expert=(
                    "The team keeps the GPU whole and time-slices it, accepting "
                    "what NVIDIA documents: no memory or fault isolation between "
                    "jobs and an equal time share per process regardless of "
                    "request. A misbehaving job means a batch restart. A "
                    "fractional scheduler (the NvidiaRunAI twin) is the next step "
                    "if the queue grows."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="gpu", option_id="h100", qty=1,
                rationale="The same GPU; the decision is how to share it.",
            ),
            UseCaseItem(
                category_id="alternative", option_id="a-timeslice", qty=1,
                rationale="Work-conserving: idle time is lent to whoever has work.",
            ),
            UseCaseItem(
                category_id="orchestration", option_id="o-scheduler", qty=1,
                rationale="Fractions per job once the queue outgrows equal turns.",
            ),
        ],
        outcomes=[
            Stat(label="Work delivered during the trace's sweep", value="700 units (490 under MIG)"),
            Stat(label="Idle capacity stranded", value="0%"),
            Stat(label="Neighbours a reset-class fault stops", value="All of them"),
        ],
    ),
]
