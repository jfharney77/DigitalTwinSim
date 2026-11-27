"""Use-case build sheets for the Deskside Agentic AI twin — backend data.
Every ``category_id``/``option_id`` must resolve against catalog.py (enforced
in tests/test_catalog.py). The three organisations are representative, not
named customers, and the counts, timings and rates in the outcomes are
illustrative unless labelled as Dell's figure."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="contract-review-that-cannot-leave",
        title="A procurement team whose contracts cannot leave the building",
        summary=(
            "Eight people share one workstation. Agents compare, summarise "
            "and check supplier contracts, and the policy has no outbound "
            "rule, so the text has nowhere to go."
        ),
        narrative=[
            (
                "This is the twin's trace as a way of working. The "
                "contracts are on the workstation, the model is on the "
                "workstation, and the agent's policy lets it read one "
                "folder and write to another. When an agent decides a "
                "hosted model would write a better summary and asks to "
                "send the documents out, the request is checked, refused "
                "and shown to the team's operator. Nobody had to predict "
                "that the agent would try; the policy did not need to "
                "know why."
            ),
            (
                "The team pays for that in two ways. The agents cannot "
                "look anything up on the web, because the same rule that "
                "keeps contracts in keeps everything else out. And at the "
                "end of a quarter, when all eight people want a "
                "comparison at once, the requests queue: the machine "
                "generates at one rate however many are waiting. The "
                "team's answer is to run the long comparisons overnight, "
                "which is also what makes a flat-cost machine pay."
            ),
        ],
        config=[
            UseCaseItem(category_id="workstation", option_id="gb300-superchip", qty=1,
                        rationale="Enough memory for a large open-weight model and long contract prompts."),
            UseCaseItem(category_id="agent-runtime", option_id="openclaw", qty=1,
                        rationale="NemoClaw's default agent, in an OpenShell sandbox."),
            UseCaseItem(category_id="policy", option_id="no-egress", qty=1,
                        rationale="No outbound rule: the refused step in the trace is this line doing its job."),
            UseCaseItem(category_id="inference-route", option_id="local-model-server", qty=1,
                        rationale="Every prompt contains contract text, so every prompt stays local."),
            UseCaseItem(category_id="model", option_id="nemotron", qty=1,
                        rationale="The reasoning model in Dell's validated stack."),
            UseCaseItem(category_id="tools", option_id="file-tools", qty=1,
                        rationale="Read the contracts folder, write the output folder, nothing else."),
            UseCaseItem(category_id="local-data", option_id="workstation-storage", qty=1,
                        rationale="The documents and the model in one box."),
            UseCaseItem(category_id="operator", option_id="review-blocked-requests", qty=1,
                        rationale="One named person sees every refused request."),
            UseCaseItem(category_id="operator", option_id="telemetry-off", qty=1,
                        rationale="Nothing leaves means the usage telemetry too."),
            UseCaseItem(category_id="sharing", option_id="shared-workgroup", qty=1,
                        rationale="Eight people, one queue."),
        ],
        outcomes=[
            Stat(label="Contract tokens sent to a hosted model", value="0, by policy and by route"),
            Stat(label="When the agent asks to send them", value="Refused, not executed, shown to the operator"),
            Stat(label="Quarter-end, everyone at once", value="A queue: 48 s behind two tasks in this twin (illustrative)"),
        ],
    ),
    UseCase(
        id="coding-agents-for-a-development-team",
        title="A development team that stopped watching the token meter",
        summary=(
            "Coding agents read and write far more tokens than a person "
            "chatting does. A team moves them from a metered API to a "
            "shared machine with a flat cost, and trades a bill for a queue."
        ),
        narrative=[
            (
                "A coding agent reads whole files, runs tests, reads the "
                "failures and tries again, and each loop is thousands of "
                "tokens. Dell's launch anecdote was a single developer "
                "using a billion tokens in a day, a $3,400 bill "
                "(SiliconANGLE). On a hosted API that spend rises with "
                "every agent the team starts. On a workstation it does "
                "not rise at all, which is the case Dell makes. Dell claims "
                "up to 87% lower spend than cloud APIs over two years, "
                "from an analysis it commissioned from Signal65."
            ),
            (
                "What rises instead is the wait. Dell's page says its "
                "agentic coding blueprint on the large tier serves about "
                "96 developers responsively and that actual numbers will "
                "vary; the limit is real even if its exact position is "
                "not published. The policy matters here too, in the "
                "other direction: coding agents need package registries, "
                "so this team runs NemoClaw's Balanced tier, and the "
                "agents can reach those hosts. The repository still "
                "never goes to a model provider, because the inference "
                "route is local."
            ),
        ],
        config=[
            UseCaseItem(category_id="workstation", option_id="gb300-superchip", qty=1,
                        rationale="Dell's large tier, the one its 96-developer figure refers to."),
            UseCaseItem(category_id="agent-runtime", option_id="openclaw", qty=1,
                        rationale="The default agent."),
            UseCaseItem(category_id="policy", option_id="balanced-tier", qty=1,
                        rationale="Package registries allowed; everything else still blocked and reviewed."),
            UseCaseItem(category_id="inference-route", option_id="local-model-server", qty=1,
                        rationale="The source code is in every prompt."),
            UseCaseItem(category_id="model", option_id="nemotron", qty=1,
                        rationale="Dell describes the Nemotron models as optimised for coding."),
            UseCaseItem(category_id="tools", option_id="agentic-coding", qty=1,
                        rationale="Dell's prebuilt blueprint for this use."),
            UseCaseItem(category_id="sharing", option_id="shared-workgroup", qty=1,
                        rationale="The more of the day the machine is busy, the better the cost per task."),
            UseCaseItem(category_id="services-security", option_id="dell-services", qty=1,
                        rationale="Deployment and tuning of the blueprint."),
            UseCaseItem(category_id="cost-baseline", option_id="per-token-api", qty=1,
                        rationale="The bill being replaced."),
        ],
        outcomes=[
            Stat(label="Marginal cost of one more agent run", value="Nothing in dollars; time in the queue"),
            Stat(label="Developers served on the large tier", value="About 96 (Dell's figure; Dell notes it will vary)"),
            Stat(label="Source code sent to a model provider", value="0 tokens while the route is local"),
        ],
    ),
    UseCase(
        id="prototype-at-the-desk-run-in-the-rack",
        title="Build the agent at a desk, run it in the datacentre",
        summary=(
            "Two engineers develop an agent and its policy on a compact "
            "machine, then move both to servers when the whole company "
            "wants to use it."
        ),
        narrative=[
            (
                "The small tier is a development seat. Two engineers "
                "write an agent, and, just as importantly, they write its "
                "policy: they watch which requests get refused, decide "
                "which were reasonable, and add those rules. By the time "
                "the agent is ready the policy is a tested artefact, not "
                "a guess. With one or two people there is no queue to "
                "speak of, and the machine is idle most of the day."
            ),
            (
                "When three hundred people want the agent, a deskside "
                "machine's fixed rate is the wrong shape. Dell says "
                "OpenShell is supported from workstations to PowerEdge XE "
                "servers, so the sandbox and the policy move with the "
                "agent. The DellProMaxGB300 twin in this repo has the "
                "same idea as its third use case, from the hardware side; "
                "the DellProMaxPlus twin is the other end of the range, "
                "one person and a model that never leaves a laptop."
            ),
        ],
        config=[
            UseCaseItem(category_id="workstation", option_id="gb10-compact", qty=1,
                        rationale="Small models and a small team: enough to develop against."),
            UseCaseItem(category_id="agent-runtime", option_id="other-agents", qty=1,
                        rationale="The team compares agents before settling on one."),
            UseCaseItem(category_id="policy", option_id="no-egress", qty=1,
                        rationale="Start closed and add rules as refused requests justify them."),
            UseCaseItem(category_id="inference-route", option_id="local-model-server", qty=1,
                        rationale="Development against the model class that will run in production."),
            UseCaseItem(category_id="model", option_id="other-open-weight", qty=1,
                        rationale="A model small enough for 128 GB."),
            UseCaseItem(category_id="operator", option_id="review-blocked-requests", qty=1,
                        rationale="The refused-request list is how the policy gets written."),
            UseCaseItem(category_id="sharing", option_id="single-developer", qty=1,
                        rationale="No queue at this size."),
            UseCaseItem(category_id="sharing", option_id="scale-to-datacentre", qty=1,
                        rationale="The same sandbox model on PowerEdge XE when demand outgrows the desk."),
        ],
        outcomes=[
            Stat(label="What moves to the datacentre", value="The agent and its policy, unchanged in kind (Dell: OpenShell across the AI Factory)"),
            Stat(label="Concurrent agents on the small tier", value="Up to 26 (Dell's figure)"),
            Stat(label="Why it moves", value="A fixed token rate does not grow with the audience"),
        ],
    ),
]
