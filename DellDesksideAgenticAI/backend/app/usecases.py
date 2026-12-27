"""Use-case build sheets for the Deskside Agentic AI twin — backend data.
Every ``category_id``/``option_id`` must resolve against catalog.py (enforced
in tests/test_catalog.py). The three organisations are representative, not
named customers, and the counts, timings and rates in the outcomes are
illustrative unless labelled as Dell's figure."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="contract-review-that-cannot-leave",
        title="A procurement team whose contracts cannot leave the building",
        summary=L(
            standard=(
                "Eight people share one workstation. Agents compare, summarise "
                "and check supplier contracts, and the policy has no outbound "
                "rule, so the text has nowhere to go."
            ),
            novice=(
                "Eight people share one workstation. Agents, programs that "
                "work through a job on their own, compare, summarise and "
                "check contracts from suppliers. The rule list that "
                "governs the agents has no entry allowing any connection "
                "to the outside, so there is no route by which the "
                "contract text could leave."
            ),
            expert=(
                "Eight users, one workstation, contract-review agents "
                "under a no-egress policy."
            ),
        ),
        narrative=[
            L(
                standard=(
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
                novice=(
                    "This is the twin's step-by-step story told as an "
                    "everyday way of working. The contracts are stored on "
                    "the workstation. The language model runs on the "
                    "workstation. The agent's rules let it read from one "
                    "folder and write to another, and nothing else. At "
                    "some point an agent decides that a model run by an "
                    "outside company would write a better summary, and "
                    "asks to send the documents there. The request is "
                    "checked against the rules, refused, and shown to the "
                    "person on the team who owns the rules. Nobody had to "
                    "guess in advance that an agent would try this. The "
                    "rules did not need to understand why it wanted to."
                ),
                expert=(
                    "The trace as a working practice: contracts and model "
                    "on the workstation, one read path and one write path. "
                    "An agent's request to send documents to a hosted "
                    "model is checked, refused and shown to the operator. "
                    "The policy needed neither foresight nor the agent's "
                    "reasons."
                ),
            ),
            L(
                standard=(
                    "The team pays for that in two ways. The agents cannot "
                    "look anything up on the web, because the same rule that "
                    "keeps contracts in keeps everything else out. And at the "
                    "end of a quarter, when all eight people want a "
                    "comparison at once, the requests queue: the machine "
                    "generates at one rate however many are waiting. The "
                    "team's answer is to run the long comparisons overnight, "
                    "which is also what makes a flat-cost machine pay."
                ),
                novice=(
                    "The team gives up two things for this. First, the "
                    "agents cannot look anything up on the web. The same "
                    "rule that keeps contracts in keeps everything else "
                    "out. Second, there is waiting. At the end of a "
                    "quarter all eight people want a comparison at the "
                    "same moment, and the requests line up, because the "
                    "machine writes its answers at one fixed speed no "
                    "matter how many people are waiting. The team's answer "
                    "is to run the long comparisons overnight. That also "
                    "keeps the machine busy for more hours, which is how a "
                    "machine with a flat cost earns its price."
                ),
                expert=(
                    "Two costs. No web lookups, since the rule is "
                    "symmetric. And a queue at quarter-end, because the "
                    "token rate is fixed. The team runs long comparisons "
                    "overnight, which also raises utilisation."
                ),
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
        summary=L(
            standard=(
                "Coding agents read and write far more tokens than a person "
                "chatting does. A team moves them from a metered API to a "
                "shared machine with a flat cost, and trades a bill for a queue."
            ),
            novice=(
                "Agents that write software read and produce far more text "
                "than a person typing questions into a chat window. This "
                "team moves its agents off an outside service that charges "
                "for every token, the small pieces of text a model reads "
                "and writes, and onto a shared machine that costs the same "
                "however much it is used. The bill stops growing. In "
                "exchange, people sometimes wait their turn."
            ),
            expert=(
                "Token-heavy coding agents moved from a metered API to a "
                "flat-cost shared machine: a bill traded for a queue."
            ),
        ),
        narrative=[
            L(
                standard=(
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
                novice=(
                    "An agent that writes code reads whole files, runs the "
                    "tests, reads what failed and tries again. Each round "
                    "uses thousands of tokens, the small pieces of text a "
                    "model reads and writes. At launch Dell told the story "
                    "of a single developer who used a billion tokens in "
                    "one day and ran up a bill of $3,400, as reported by "
                    "SiliconANGLE. With an outside service that charges "
                    "per token, the bill climbs with every agent the team "
                    "starts. On a workstation the team already owns, it "
                    "does not climb at all. That is Dell's argument. Dell "
                    "claims up to 87% lower spending than cloud services "
                    "over two years, and the figure comes from a study "
                    "Dell commissioned, meaning paid for, from the firm "
                    "Signal65."
                ),
                expert=(
                    "Coding agents loop over files and test output at "
                    "thousands of tokens per pass; Dell's launch anecdote "
                    "was one developer, a billion tokens, $3,400 in a day "
                    "(SiliconANGLE). Hosted spend scales with agents; "
                    "workstation spend is flat. Dell claims up to 87% "
                    "lower spend over two years, from a commissioned "
                    "Signal65 analysis."
                ),
            ),
            L(
                standard=(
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
                novice=(
                    "What goes up on a shared machine is the waiting. "
                    "Dell's page says its ready-made coding setup on the "
                    "largest machine serves about 96 developers at a "
                    "comfortable speed, and adds that actual numbers will "
                    "vary. There is a limit, even though nobody has "
                    "published exactly where it lies. The rules matter for "
                    "this team as well, but in the other direction. Agents "
                    "that write code need to download software packages "
                    "from public sites. So this team uses the installer's "
                    "default rule set, called Balanced, which lets the "
                    "agents reach those sites. The team's own source code "
                    "still never goes to a company that runs models, "
                    "because the setting that decides which model answers "
                    "points at the one on the workstation."
                ),
                expert=(
                    "The cost is latency. Dell cites about 96 developers "
                    "on the large tier's coding blueprint and notes "
                    "numbers vary; the limit is real, its position "
                    "unpublished. Coding agents need package registries, "
                    "so the team runs the Balanced tier. The repository "
                    "still never reaches a model provider because the "
                    "inference route is local."
                ),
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
        summary=L(
            standard=(
                "Two engineers develop an agent and its policy on a compact "
                "machine, then move both to servers when the whole company "
                "wants to use it."
            ),
            novice=(
                "Two engineers build an agent, and the list of rules it "
                "has to follow, on a small machine at their desks. When "
                "the whole company wants to use what they built, they move "
                "both the agent and the rules onto servers in the "
                "datacentre."
            ),
            expert=(
                "Agent and policy developed on the compact tier, then "
                "moved to servers at company scale."
            ),
        ),
        narrative=[
            L(
                standard=(
                    "The small tier is a development seat. Two engineers "
                    "write an agent, and, just as importantly, they write its "
                    "policy: they watch which requests get refused, decide "
                    "which were reasonable, and add those rules. By the time "
                    "the agent is ready the policy is a tested artefact, not "
                    "a guess. With one or two people there is no queue to "
                    "speak of, and the machine is idle most of the day."
                ),
                novice=(
                    "The smallest machine is a place to build things. Two "
                    "engineers write an agent on it. Just as importantly, "
                    "they write the list of rules the agent has to follow. "
                    "They watch which of the agent's requests get refused, "
                    "decide which of those were reasonable, and add rules "
                    "to allow them. By the time the agent is finished, the "
                    "rule list has been tried out in practice and is not "
                    "guesswork. With only one or two people using the "
                    "machine, hardly anything ever waits, and it sits idle "
                    "for most of the day."
                ),
                expert=(
                    "The small tier is a development seat for the agent "
                    "and for its policy, which is built from reviewed "
                    "refusals and so arrives tested. No meaningful queue "
                    "at one or two users; the machine idles most of the "
                    "day."
                ),
            ),
            L(
                standard=(
                    "When three hundred people want the agent, a deskside "
                    "machine's fixed rate is the wrong shape. Dell says "
                    "OpenShell is supported from workstations to PowerEdge XE "
                    "servers, so the sandbox and the policy move with the "
                    "agent. The DellProMaxGB300 twin in this repo has the "
                    "same idea as its third use case, from the hardware side; "
                    "the DellProMaxPlus twin is the other end of the range, "
                    "one person and a model that never leaves a laptop."
                ),
                novice=(
                    "When three hundred people want to use the agent, a "
                    "machine under a desk is the wrong tool, because it "
                    "writes answers at one fixed speed however many people "
                    "ask. Dell says OpenShell, the program that makes the "
                    "closed-off area the agent runs in, is supported on "
                    "everything from workstations to its PowerEdge XE "
                    "servers. So the closed-off area and the rule list "
                    "move along with the agent. Two other twins in this "
                    "repo are worth a look. The DellProMaxGB300 twin has "
                    "the same idea as its third use case, seen from the "
                    "hardware side. The DellProMaxPlus twin is the "
                    "opposite end of the range: one person, and a model "
                    "that never leaves a laptop."
                ),
                expert=(
                    "At three hundred users a fixed deskside rate is the "
                    "wrong shape. Dell says OpenShell is supported from "
                    "workstations to PowerEdge XE, so sandbox and policy "
                    "move with the agent. See the DellProMaxGB300 twin's "
                    "third use case for the hardware side and the "
                    "DellProMaxPlus twin for the single-user end."
                ),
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
