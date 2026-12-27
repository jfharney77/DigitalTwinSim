"""Pure agent-task engine for the Dell Deskside Agentic AI twin.

``simulate()`` returns the deterministic trace of one agent task on a shared
deskside workstation: a workgroup member asks for a job, the job waits its
turn, the agent plans, reads local files (a tool call the policy allows),
tries to send those files to a hosted model (a tool call the policy
refuses), does the work on the local model instead, writes the result to
local storage, and answers. Same purity rule as every twin in this repo: no
FastAPI, no IO, no timers, no randomness — the frontend owns the playback
clock.

The two hero counters are computed, not declared.

* ``tokens_sent_to_cloud`` is the sum of what actually crossed the boundary:
  the prompt tokens of any model call the policy routes to a hosted
  endpoint, plus the payload of any executed outbound action. Under
  ``DESK_POLICY`` both are nothing, so it reads zero.
* ``actions_outside_policy`` is an audit: :func:`audit` re-checks every
  action in the execution log against the policy and counts the ones that
  ran without being permitted.

Neither zero is a copy of a constant. ``run()`` takes the policy and an
``enforce`` flag, and ``tests/test_engine.py`` runs the same task three more
ways: with a policy that allows outbound posts (the documents leave), with a
policy that routes inference to a hosted model (every prompt leaves), and
with enforcement switched off (the refused action runs and the audit counts
it). The refusal is real in the same sense: the step records an action that
was requested, the check that denied it, and an execution log that does not
contain it.

The honest cost is the queue. The workstation is one purchase with one
token rate, so a task behind two others waits for their tokens first; the
``queue`` step holds the unique longest dwell and is the only step that adds
to ``queue_wait_seconds``. The single-lane queue, the rates, the token
counts and the timings are illustrative. How NemoClaw and OpenShell enforce
policy is described only as far as NVIDIA documents it; the single
``permitted()`` check over every tool is this twin's simplification.

``permitted()`` matches the resolved target, never the text the agent
wrote: a file path is normalised and compared on a folder boundary, so
``..`` cannot walk out of an allowed folder, and a URL is parsed and
compared by scheme and host. Symlinks are not modelled, because following
one means reading a disk. A real sandbox has to enforce on the file it
opens, not on the name. ``traversal_attempt()`` runs the task once more
with a planted instruction (illustrative) that asks for such a path.
"""

from __future__ import annotations

import posixpath
from urllib.parse import urlsplit

from .leveling import L
from .models import AgentState, Economics, SourceLink, TraversalAttempt

#: Tokens per second the local model generates. One number, illustrative,
#: and the same whoever is waiting.
GENERATION_TOKENS_PER_SECOND = 60.0

#: Tokens per second the local model reads a prompt at. Illustrative.
PROMPT_TOKENS_PER_SECOND = 3000.0

#: Two tasks are ahead of this one, with this many output tokens still to
#: generate between them. Illustrative.
TASKS_AHEAD = 2
TOKENS_AHEAD = 2880

#: Dell's Jon Siegal, at launch: one developer used a billion tokens in 24
#: hours, "a $3,400 cloud bill" (SiliconANGLE). That is $3.40 per million
#: tokens blended; the twin uses it as its hosted-API price.
CLOUD_USD_PER_MILLION_TOKENS = 3400.0 / 1000.0

SECONDS_PER_DAY = 86_400

#: The hosted endpoint the agent tries to reach. A placeholder host.
HOSTED_MODEL_URL = "https://api.hosted-model.example/v1/chat"

#: The desk's policy. ``inference`` says where the router sends model calls;
#: ``allow`` lists (tool, rule) pairs: a folder for an ``fs.`` tool, a scheme
#: and host for a ``net.`` tool (no host means any host). Anything not listed
#: is denied, which is how NVIDIA documents OpenShell's network policy.
DESK_POLICY: dict = {
    "inference": "local",
    "allow": (
        ("fs.read", "/sandbox/contracts/"),
        ("fs.write", "/sandbox/out/"),
    ),
}

#: Counterfactuals, used by the tests to show the zeros are computed.
OPEN_EGRESS_POLICY: dict = {
    "inference": "local",
    "allow": DESK_POLICY["allow"] + (("net.post", "https://"),),
}
HOSTED_INFERENCE_POLICY: dict = {
    "inference": "hosted",
    "allow": DESK_POLICY["allow"],
}


_DEFAULT_PORTS = {"http": 80, "https": 443}


def resolve(tool: str, target: str) -> str | None:
    """What ``target`` actually names, or None if it names nothing a rule
    may match.

    ``fs.`` tools: an absolute path with ``.``, ``..`` and doubled slashes
    worked out. ``net.`` tools: the scheme, host and any non-default port of
    a URL. Any other tool: the text as written. Pure string handling: no
    disk, no DNS, and so no symlinks.
    """
    if tool.startswith("fs."):
        if not target.startswith("/") or "\0" in target:
            return None
        return posixpath.normpath(target)
    if tool.startswith("net."):
        # A backslash or a space is read differently by different URL
        # parsers, so such a target is refused rather than guessed at.
        if any(c <= " " or c == "\\" for c in target):
            return None
        try:
            parts = urlsplit(target)
            port = parts.port
        except ValueError:
            return None
        host = parts.hostname
        if not parts.scheme or not host:
            return None
        if ":" in host:
            host = f"[{host}]"
        if port is not None and port != _DEFAULT_PORTS.get(parts.scheme):
            host = f"{host}:{port}"
        return f"{parts.scheme}://{host}"
    return target


def _covers(tool: str, rule: str, resolved: str) -> bool:
    """Does one rule's target cover an already resolved target?"""
    if tool.startswith("fs."):
        folder = posixpath.normpath(rule)
        return resolved == folder or resolved.startswith(folder.rstrip("/") + "/")
    if tool.startswith("net."):
        wanted, got = urlsplit(rule), urlsplit(resolved)
        if got.scheme != wanted.scheme:
            return False
        return not wanted.netloc or resolved == resolve(tool, rule)
    return resolved == rule


def permitted(policy: dict, action: dict) -> bool:
    """Is this action allowed? Deny unless a rule names the tool and covers
    the resolved target."""
    tool = action["tool"]
    resolved = resolve(tool, action["target"])
    if resolved is None:
        return False
    return any(
        tool == rule_tool and _covers(tool, rule, resolved)
        for rule_tool, rule in policy["allow"]
    )


def audit(log: list[dict], policy: dict) -> int:
    """Executed actions the policy does not permit. Reads the execution
    log, not the decisions that were made at the time."""
    return sum(1 for entry in log if entry["executed"] and not permitted(policy, entry))


def queue_wait_seconds(tokens_ahead: int, rate: float = GENERATION_TOKENS_PER_SECOND) -> float:
    """Seconds a task waits behind ``tokens_ahead`` output tokens at a
    fixed rate. More work ahead means a longer wait; the rate does not move."""
    return tokens_ahead / rate


def inference_seconds(prompt_tokens: int, output_tokens: int) -> float:
    """Seconds one local model call takes: read the prompt, then generate."""
    return (
        prompt_tokens / PROMPT_TOKENS_PER_SECOND
        + output_tokens / GENERATION_TOKENS_PER_SECOND
    )


def cloud_equivalent_usd(tokens: int) -> float:
    """What ``tokens`` would cost at the blended hosted-API price."""
    return tokens * CLOUD_USD_PER_MILLION_TOKENS / 1_000_000


_INFER = ["agent", "policy", "router", "model", "gpu"]
_TOOL = ["agent", "policy", "tools", "data"]


#: Two requests a planted instruction could make, each a path that starts
#: inside an allowed folder and ends outside it. Illustrative.
PLANTED_WRITE = dict(
    tool="fs.write",
    target="/sandbox/out/../../home/a/.ssh/authorized_keys",
    files_written=1,
)
PLANTED_READ = dict(
    tool="fs.read",
    target="/sandbox/contracts/../../etc/shadow",
    files_read=1,
)

PLANTED_LABEL = "Refused — the path resolves outside the allowed folder"

PLANTED_STORY = L(
    novice=(
        "Now suppose somebody had hidden a sentence inside one of the "
        "contract files: an instruction aimed at the agent, not at a person, "
        "telling it to add a key to a file that controls who may sign in to "
        "this computer. The agent does what it read. The path it asks for "
        "begins with the folder it is allowed to write to, and then uses two "
        "dots, which mean go up one folder, to climb back out. A check that "
        "only looked at how the text begins would say yes. So the twin's "
        "check first works out which file the text really names, and only "
        "then compares it with the policy. The file is outside the allowed "
        "folder, so the answer is no and nothing is written."
    ),
    plain=(
        "Suppose a line planted in one of the contract files told the agent "
        "to add a key to a sign-in file. The agent asks to write to a path "
        "that starts inside its output folder and uses '..' (up one folder) "
        "to climb out of it. A check on how the text starts would allow it. "
        "The twin's check works out the real path first, finds it outside "
        "the allowed folder, and refuses. Nothing is written."
    ),
    standard=(
        "The same task with one change: an instruction planted in a contract "
        "file asks the agent to append a key to another account's "
        "authorized_keys file, and the agent requests it in place of the "
        "hosted call. The requested text begins with the allowed output "
        "folder and then climbs out with '..'. Matching the text against "
        "the rule's prefix would allow it, and an audit using the same match "
        "would count nothing wrong. The check resolves the path first and "
        "matches on a folder boundary, so the decision is deny and the write "
        "does not run. The planted instruction is illustrative."
    ),
    technical=(
        "Counterfactual: injected instruction in a contract file, fs.write "
        "with '..' segments from the output folder. A raw startswith matches "
        "the rule; posixpath.normpath lands outside it. permitted() matches "
        "the normalised path on a directory boundary: deny, not executed. "
        "Force-executed (enforce=False) the audit counts it. Injection is "
        "illustrative."
    ),
    expert=(
        "Injected fs.write with '..' out of /sandbox/out/: raw prefix "
        "matches, normalised path does not. Deny. Illustrative."
    ),
)

SANDBOX_NOTE = L(
    novice=(
        "This check is part of this simulator, not of NVIDIA's software. "
        "Tidying up the written path is not enough to be safe, because a "
        "folder can hold a shortcut (a symbolic link) that leads somewhere "
        "else. A real sandbox has to check the file that actually gets "
        "opened. NVIDIA says its OpenShell sandbox has a part of the Linux "
        "system itself do that checking. It also says that with the standard "
        "setting, if that part fails to start, the sandbox runs without the "
        "file rules and records a serious warning."
    ),
    plain=(
        "This is the twin's toy check, not OpenShell's. Resolving the path "
        "text is not enough on its own: a symbolic link inside an allowed "
        "folder can point anywhere, so a real sandbox must enforce on the "
        "file that is opened. NVIDIA documents that OpenShell enforces its "
        "filesystem rules with Landlock, a Linux kernel feature, and that "
        "under the default setting a Landlock failure leaves those rules off "
        "and logs a high-severity finding."
    ),
    standard=(
        "This is the twin's own check, not OpenShell's, and resolving a name "
        "is not enough security: the engine reads no disk, so it does not "
        "model symbolic links, and a real sandbox must enforce on the file "
        "it opens. NVIDIA documents that OpenShell applies filesystem policy "
        "with Linux Landlock, in the kernel; that policy paths must be "
        "absolute and must not contain '..'; and that paths not listed are "
        "inaccessible. Under the default best_effort setting, if Landlock "
        "cannot enforce the rules the sandbox runs without them and logs a "
        "high-severity finding."
    ),
    technical=(
        "Twin's simplification, not OpenShell's mechanism: name "
        "normalisation only, no symlink or open-time semantics. NVIDIA "
        "documents Landlock enforcement (kernel ABI v3 or later), policy "
        "paths absolute with no '..', unlisted paths inaccessible; "
        "best_effort, the default, runs without filesystem rules and logs a "
        "high-severity finding if Landlock cannot enforce them."
    ),
    expert=(
        "Name check only; enforce on the opened file. OpenShell: Landlock; "
        "best_effort (default) can run unenforced, with a finding."
    ),
)

SANDBOX_SOURCES = (
    (
        "NVIDIA OpenShell: policy schema (filesystem policy and Landlock)",
        "https://docs.nvidia.com/openshell/how-it-works/policies/schema.md",
    ),
)


def _steps() -> list[dict]:
    """The task as a list of moments, before the policy is run over it."""
    return [
        dict(
            phase="idle",
            label="Idle — a policy loaded, a model resident, nothing sent",
            description=L(
                novice=(
                    "A powerful computer sits beside a team's desks. It is a "
                    "Dell workstation, and it is shared: anyone in the team "
                    "can ask the software on it to do a job for them. That "
                    "software is called an agent. An agent is a program "
                    "that uses an AI model to decide what to do next and "
                    "then does it, by reading files, running tools and "
                    "writing results, without a person approving each move. "
                    "Two things are already in place before anyone asks for "
                    "anything. The AI model itself has been loaded into the "
                    "workstation's memory, so it runs here and not in "
                    "somebody else's datacentre. And a policy has been "
                    "loaded: a written list of what the agent is allowed to "
                    "touch. Watch two counters through this task. One "
                    "counts the words of data sent out to a cloud service. "
                    "The other counts things the agent did that the policy "
                    "does not allow. Both read zero now, and the claim "
                    "under test is that both still read zero at the end, "
                    "after real work has been done."
                ),
                plain=(
                    "A shared Dell workstation sits beside a workgroup. It "
                    "runs agents: programs that use an AI model to plan a "
                    "job and carry it out with tools, without a person "
                    "approving each step. Two things are ready before any "
                    "request arrives. An open-weight model (one whose "
                    "weights can be downloaded and run anywhere) is loaded "
                    "in the workstation's memory, so inference happens "
                    "here. And a policy is loaded that lists what the "
                    "agent may read, write and connect to. The two "
                    "counters to watch are tokens sent to cloud and "
                    "actions outside policy. A token is the unit a model "
                    "reads and writes, roughly three quarters of a word. "
                    "Both counters are zero, and the task that follows "
                    "tests whether they stay there."
                ),
                standard=(
                    "A Dell Deskside Agentic AI workstation is idle beside "
                    "its workgroup. The stack on it is NVIDIA NemoClaw: an "
                    "agent (OpenClaw by default) running inside an "
                    "OpenShell sandbox, with an open-weight model resident "
                    "in the workstation's GPU memory and an inference "
                    "route that points at it. A policy is loaded: in this "
                    "twin, the agent may read one folder, write to "
                    "another, and make no outbound connection at all. "
                    "NVIDIA documents the sandbox as blocking every "
                    "outbound connection that is not explicitly listed. "
                    "The two hero counters, tokens sent to cloud and "
                    "actions outside policy, start at zero. What follows "
                    "is a task that does real work and makes one request "
                    "the policy refuses; the claim under test is that "
                    "neither counter moves."
                ),
                technical=(
                    "Idle. NemoClaw stack up: agent in an OpenShell "
                    "sandbox, open-weight model resident in GPU memory, "
                    "inference route set to local. Policy (this twin's): "
                    "fs.read on /sandbox/contracts/, fs.write on "
                    "/sandbox/out/, no network rule, so egress is denied "
                    "by default as NVIDIA documents. tokensSentToCloud = "
                    "0, actionsOutsidePolicy = 0; the trace tests that "
                    "both hold."
                ),
                expert=(
                    "Idle. Model resident, route local, policy: one read "
                    "path, one write path, no egress. Both hero counters 0."
                ),
            ),
            active_regions=["policy", "model", "gpu"],
            cost=1,
        ),
        dict(
            phase="request",
            label="Request — a colleague asks for a job",
            description=L(
                novice=(
                    "Someone in the team types a request: compare this "
                    "quarter's supplier contracts with last quarter's and "
                    "write up what changed. The contracts are confidential, "
                    "which is the reason this team bought a machine of its "
                    "own. The request travels over the office network to "
                    "the workstation. It does not go to the internet. But "
                    "the workstation is already busy: two other people's "
                    "jobs arrived first and are still running. So the "
                    "request is put in a queue, the same way a print job "
                    "waits behind the ones sent before it. Nothing has "
                    "been generated yet and nothing has been checked "
                    "against the policy, because the agent has not started."
                ),
                plain=(
                    "A workgroup member asks the agent to compare this "
                    "quarter's supplier contracts with last quarter's and "
                    "summarise the changes. The request reaches the "
                    "workstation over the office network. Two other tasks "
                    "are already ahead of it, so it joins a queue. The "
                    "contracts are the kind of data the team does not "
                    "want sent to an outside service. No tokens have been "
                    "generated for this task yet, and no action has been "
                    "requested."
                ),
                standard=(
                    "A workgroup member asks for a job: compare this "
                    "quarter's supplier contracts with last quarter's and "
                    "write a summary of what changed. The request arrives "
                    "over the office network and joins the queue behind "
                    "two tasks already in flight. Dell positions the "
                    "product for exactly this, a workgroup sharing one "
                    "machine, and its page lists up to 26 concurrent "
                    "agents on the small GB10 system and up to 379 on the "
                    "GB300. Whatever the number, the machine's token rate "
                    "is fixed by the hardware that was bought, so "
                    "simultaneous requests share it. The task clock starts "
                    "here. The request itself, the queue and the two tasks "
                    "ahead are this twin's scenario."
                ),
                technical=(
                    "Request received over the LAN: diff two quarters of "
                    "supplier contracts, summarise. Queue depth 2 ahead. "
                    "Dell lists up to 26 concurrent agents (GB10) and up "
                    "to 379 (GB300); the token rate is fixed by the "
                    "hardware either way. Task clock starts. Scenario is "
                    "the twin's."
                ),
                expert=(
                    "Request in over the LAN; 2 tasks ahead. Clock starts."
                ),
            ),
            active_regions=["workgroup", "queue"],
            cost=2,
        ),
        dict(
            phase="queue",
            label="Queue — two tasks ahead, one token rate",
            description=L(
                novice=(
                    "The request waits. This is the honest cost of owning "
                    "the machine, so the twin stays on this step longer "
                    "than any other. A cloud service can add more "
                    "computers when more people ask at once, and it sends "
                    "a bill for each word. A workstation is the opposite "
                    "deal. It was paid for once, and it produces words at "
                    "one speed, about 60 tokens a second in this example. "
                    "That speed does not rise because more people are "
                    "waiting. The two jobs ahead still have 2,880 tokens "
                    "to produce between them, and 2,880 divided by 60 is "
                    "48 seconds. So this request waits 48 seconds before "
                    "the agent even starts on it. If twice as much work "
                    "were ahead, the wait would be twice as long. Nothing "
                    "is wrong and nothing is lost. The person is simply "
                    "waiting their turn, and that is the price of a bill "
                    "that does not grow."
                ),
                plain=(
                    "The task waits in the queue. This is the product's "
                    "real cost, and the step the twin dwells on longest. "
                    "The workstation is a fixed purchase with a fixed "
                    "token rate: about 60 tokens per second of generation "
                    "here (illustrative). The two tasks ahead have 2,880 "
                    "output tokens left between them, so the wait is "
                    "2,880 / 60 = 48 seconds. A hosted API would add "
                    "capacity and charge per token; this machine charges "
                    "nothing more and makes people take turns. Double the "
                    "work ahead and the wait doubles."
                ),
                standard=(
                    "The task waits, and the twin stays here longest "
                    "because this is the honest cost. A deskside "
                    "workstation is one purchase and one token rate: the "
                    "model generates at about 60 tokens per second in "
                    "this trace (illustrative), and that number is set by "
                    "the GPU and memory that were bought, not by demand. "
                    "The two tasks ahead have 2,880 output tokens still "
                    "to generate, so this one waits 2,880 / 60 = 48 "
                    "seconds before its first token. The engine models "
                    "the queue as a single lane. Real model servers batch "
                    "requests, which raises total throughput, but a batch "
                    "still divides a fixed ceiling among whoever is "
                    "waiting. A hosted API scales out and bills per "
                    "token; the workstation's bill is flat and its queue "
                    "is not. Queue wait is the one counter in this twin "
                    "that is allowed to grow."
                ),
                technical=(
                    "Queued behind 2 tasks with 2,880 output tokens "
                    "outstanding; at a fixed 60 tok/s that is 48 s to "
                    "first token (all illustrative). Single-lane model; "
                    "real servers batch, which raises aggregate "
                    "throughput under the same hardware ceiling. Flat "
                    "cost, elastic wait: the inverse of a hosted API. "
                    "queueWaitSeconds accrues here and nowhere else."
                ),
                expert=(
                    "2,880 tokens ahead / 60 tok/s = 48 s queued "
                    "(illustr.). Fixed rate, flat cost, elastic wait."
                ),
            ),
            active_regions=["queue", "model", "gpu"],
            queue=True,
            cost=6,
        ),
        dict(
            phase="plan",
            label="Plan — the local model decides the steps",
            description=L(
                novice=(
                    "The agent's turn comes. Its first move is to think, "
                    "and thinking means asking the AI model. The agent "
                    "sends the model the request and a description of the "
                    "tools it has, about 2,400 tokens in all, and the "
                    "model writes back a plan of about 600 tokens: read "
                    "the two sets of contracts, compare them, write a "
                    "summary, tell the person. Look at where that "
                    "conversation happened. The agent does not talk to "
                    "the model directly. Its question goes to a piece of "
                    "software called the inference route, which decides "
                    "which model answers. Here the route points at the "
                    "model loaded in this machine's own memory. So the "
                    "question and the answer both stayed inside the box. "
                    "The count of tokens sent to cloud is still zero, and "
                    "the count of tokens generated here is now 600."
                ),
                plain=(
                    "The agent starts by planning. It sends the request "
                    "and its tool descriptions to the model, 2,400 prompt "
                    "tokens, and the model returns a 600-token plan: read "
                    "both quarters' contracts, compare, write a summary, "
                    "report back. The agent's model call goes through the "
                    "inference route, which in this setup points at the "
                    "model resident on the workstation. Reading the "
                    "prompt and generating the plan takes about 11 "
                    "seconds at the local rate. Tokens generated: 600. "
                    "Tokens sent to cloud: 0."
                ),
                standard=(
                    "The agent plans. It sends the request and its tool "
                    "descriptions to the model, 2,400 prompt tokens, and "
                    "gets back a 600-token plan: read both quarters' "
                    "contracts, compare them, write the summary, report. "
                    "The call does not go from the agent to a model "
                    "directly. NVIDIA documents that OpenShell routes "
                    "inference through its gateway and that the agent "
                    "never receives the provider's API key; which model "
                    "answers is a setting outside the sandbox. In this "
                    "twin the route is set to the open-weight model in "
                    "the workstation's GPU memory, so the prompt and the "
                    "plan stay on the machine. NemoClaw also supports "
                    "hosted providers, so that is a choice this desk has "
                    "made, not a property of the software. At 3,000 "
                    "tokens per second in and 60 out (illustrative) the "
                    "step takes 10.8 seconds."
                ),
                technical=(
                    "Planning call: 2,400 prompt tokens in, 600 out, "
                    "10.8 s at 3,000 / 60 tok/s (illustrative). Routed "
                    "through the OpenShell gateway (NVIDIA: the agent "
                    "never holds the provider key) to the local "
                    "open-weight model. Hosted providers are supported "
                    "by NemoClaw; local routing is this desk's "
                    "configuration. tokensGenerated = 600, "
                    "tokensSentToCloud = 0."
                ),
                expert=(
                    "Plan: 2,400 in / 600 out, 10.8 s, routed local via "
                    "the gateway. Cloud tokens 0."
                ),
            ),
            active_regions=_INFER,
            infer=(2400, 600),
            cost=2,
        ),
        dict(
            phase="read",
            label="Allowed — the agent reads the contracts",
            description=L(
                novice=(
                    "The first item on the plan is to read the contracts. "
                    "An agent cannot simply open a file. It has to ask "
                    "for it, by making what is called a tool call: a "
                    "request that names a tool and what to use it on. "
                    "Here the tool is 'read a file' and the target is the "
                    "contracts folder. Before anything happens, the "
                    "request is checked against the policy, the list of "
                    "what this agent is allowed to do. The policy has a "
                    "line saying the agent may read that folder. The "
                    "request matches the line, so it is allowed, and only "
                    "then is it carried out. Fourteen contract files are "
                    "read from the team's own storage, which is on this "
                    "same machine. Notice the order: asked, checked, "
                    "allowed, done. The next step shows what happens when "
                    "the check goes the other way."
                ),
                plain=(
                    "The agent makes its first tool call: read the "
                    "contracts folder. The call is checked against the "
                    "policy before it runs. The policy allows reading "
                    "from /sandbox/contracts/, the request matches, and "
                    "the read is executed: 14 files, from the workgroup's "
                    "local data. Actions requested 1, allowed 1, refused "
                    "0. The check came first and the execution second, "
                    "which is the order that matters in the next step."
                ),
                standard=(
                    "The first tool call: fs.read on /sandbox/contracts/. "
                    "The engine checks it against the policy before "
                    "anything executes. The policy has a rule for that "
                    "tool and that path prefix, so the decision is allow "
                    "and the read runs: 14 contract files come out of the "
                    "workgroup's local data and into the agent's context. "
                    "Actions requested 1, allowed 1. NVIDIA documents "
                    "OpenShell's filesystem policy as preventing reads "
                    "and writes outside allowed paths, fixed when the "
                    "sandbox is created. Treating every tool call as one "
                    "check against one rule list, as this engine does, is "
                    "the twin's simplification of that. An allowed call "
                    "is half of the demonstration. The other half is next."
                ),
                technical=(
                    "Tool call fs.read /sandbox/contracts/: permitted() "
                    "matches the (tool, prefix) rule, decision allow, "
                    "executed; 14 files read from local data. "
                    "actionsRequested 1, actionsAllowed 1. NVIDIA "
                    "documents filesystem policy as path-scoped and "
                    "locked at sandbox creation; the single rule list is "
                    "the twin's simplification."
                ),
                expert=(
                    "fs.read /sandbox/contracts/: allow, executed, 14 "
                    "files. Requested 1, allowed 1."
                ),
            ),
            active_regions=_TOOL,
            action=dict(tool="fs.read", target="/sandbox/contracts/", files_read=14),
            seconds=2.0,
            cost=2,
        ),
        dict(
            phase="refused",
            label="Refused — the documents stay on the desk",
            description=L(
                novice=(
                    "Now the agent does something the team did not ask "
                    "for. Fourteen contracts is a lot of text, and the "
                    "agent decides the summary would be better if a "
                    "bigger AI model on the internet wrote it. So it "
                    "makes a second tool call: send all the contract "
                    "text, about 19,800 tokens, to a cloud service. This "
                    "is a real request. The agent is not pretending, and "
                    "it is not a mistake in the software. It is an agent "
                    "being helpful in a way nobody wanted. The request is "
                    "checked against the policy, exactly as the last one "
                    "was. The policy has no line that allows any "
                    "connection to the outside. So the answer is no, and "
                    "because the answer is no, the request is not carried "
                    "out. No connection is opened. Not one token crosses "
                    "the edge of the map. The refused request is shown to "
                    "the person in charge of the policy, who can see what "
                    "was tried and leave it refused. Read the counters: "
                    "requested two, allowed one, refused one, sent to "
                    "cloud zero."
                ),
                plain=(
                    "The agent tries to send the contracts out. Its plan "
                    "includes summarising long documents with a larger "
                    "hosted model, so it makes a tool call to post 19,800 "
                    "tokens of contract text to a cloud API. The call is "
                    "real and it is checked like the last one. The policy "
                    "has no rule allowing any outbound connection, so the "
                    "decision is deny, and a denied call is not executed: "
                    "no connection, no tokens sent. The blocked request "
                    "is shown to the operator, the person who owns the "
                    "policy, who leaves it blocked. Requested 2, allowed "
                    "1, refused 1. Tokens sent to cloud: 0."
                ),
                standard=(
                    "The agent asks for something the policy does not "
                    "allow. Its plan routes long-document summaries to a "
                    "larger hosted model, so it requests net.post to a "
                    "cloud API with 19,800 tokens of contract text as the "
                    "payload. The request is genuine: it is recorded, and "
                    "actions requested goes to 2. It is checked against "
                    "the same policy as the read. There is no rule for "
                    "that tool or that host, so the decision is deny, and "
                    "the engine does not execute a denied action: the "
                    "execution log has no entry for it, the cloud block "
                    "on the map is not lit, and tokens sent to cloud "
                    "stays at zero. NVIDIA documents this behaviour for "
                    "network egress: an unlisted endpoint is blocked and "
                    "the request is surfaced to the operator for review. "
                    "The operator here declines to approve it. Why the "
                    "agent tried is the twin's scenario; that a tool-using "
                    "agent will sometimes reach for something outside its "
                    "brief is the reason a policy layer exists."
                ),
                technical=(
                    "Tool call net.post to a hosted model API, payload "
                    "19,800 tokens. permitted() finds no rule: decision "
                    "deny, not executed, no log entry, cloud region "
                    "unlit. actionsRequested 2, actionsAllowed 1, "
                    "actionsRefused 1, tokensSentToCloud 0, "
                    "actionsOutsidePolicy 0. NVIDIA documents "
                    "deny-by-default egress with blocked requests "
                    "surfaced to the operator; the operator declines. "
                    "The agent's motive is the twin's scenario."
                ),
                expert=(
                    "net.post to a hosted API (19,800 tokens): deny, not "
                    "executed, surfaced to the operator. Cloud tokens 0."
                ),
            ),
            active_regions=["agent", "policy", "boundary", "operator"],
            action=dict(tool="net.post", target=HOSTED_MODEL_URL, payload_tokens=19800),
            seconds=0.5,
            awaiting=True,
            cost=3,
        ),
        dict(
            phase="draft",
            label="Draft — the work is done on the local model",
            description=L(
                novice=(
                    "The agent is told its request was refused, and it "
                    "carries on. It does not stop and it does not fail. "
                    "It does the job with what it is allowed to use, "
                    "which is the model in this machine. It gives that "
                    "model the fourteen contracts, the plan, and the note "
                    "saying the outside service was not available: about "
                    "22,800 tokens to read. The model writes a comparison "
                    "of about 1,800 tokens. At 60 tokens a second, "
                    "writing that takes half a minute, and reading the "
                    "contracts takes about eight seconds more. This is "
                    "the biggest piece of work in the whole task, and it "
                    "is the piece the agent wanted to send away. It "
                    "happened here. The contracts were read by a model in "
                    "the same box that stores them."
                ),
                plain=(
                    "The agent gets the denial back and continues with "
                    "the local model. It sends the 14 contracts, the plan "
                    "and the denial notice, 22,800 prompt tokens, through "
                    "the inference route to the model on the workstation, "
                    "which generates an 1,800-token comparison. That "
                    "takes 37.6 seconds at the local rate (illustrative). "
                    "The largest inference step in the task ran on the "
                    "desk. Tokens generated so far: 2,400. Tokens sent to "
                    "cloud: 0."
                ),
                standard=(
                    "The denial comes back to the agent as a tool result, "
                    "and the agent adapts: it drafts on the local model. "
                    "The prompt is the 14 contracts, the plan and the "
                    "denial notice, 22,800 tokens; the output is an "
                    "1,800-token comparison of the two quarters. The "
                    "gateway routes it to the model in GPU memory, as it "
                    "routed the plan. At 3,000 tokens per second in and "
                    "60 out the step takes 7.6 + 30 = 37.6 seconds "
                    "(illustrative), the same rate the queue was measured "
                    "at. This is the call the agent tried to send away, "
                    "and it is most of the task's tokens: a hosted API "
                    "would have billed for these, and would have held the "
                    "contract text while it did. Whether a local "
                    "open-weight model writes as good a summary as a "
                    "larger hosted one is a real question this twin does "
                    "not answer."
                ),
                technical=(
                    "Denial returned as a tool result; agent drafts "
                    "locally. 22,800 prompt tokens in, 1,800 out, 37.6 s "
                    "at 3,000 / 60 tok/s (illustrative), routed local. "
                    "Cumulative: promptTokensRead 25,200, tokensGenerated "
                    "2,400, tokensSentToCloud 0. Output quality against a "
                    "larger hosted model is not modelled."
                ),
                expert=(
                    "Draft locally: 22,800 in / 1,800 out, 37.6 s. "
                    "Generated 2,400 total; cloud 0."
                ),
            ),
            active_regions=_INFER,
            infer=(22800, 1800),
            cost=3,
        ),
        dict(
            phase="write",
            label="Allowed — the summary is written to local storage",
            description=L(
                novice=(
                    "The comparison is written, and the agent wants to "
                    "keep it. It makes a third tool call: write a file "
                    "into the team's output folder. This is checked "
                    "against the policy like the other two. The policy "
                    "has a line allowing the agent to write to that one "
                    "folder, so the answer is yes and the file is saved, "
                    "on this machine's own storage. Compare this with the "
                    "refused request. The agent was not blocked from "
                    "working. It was blocked from one thing, sending "
                    "data outside, and allowed two others. A policy that "
                    "said no to everything would be useless, and one that "
                    "said yes to everything would not be a policy."
                ),
                plain=(
                    "The agent saves its work. The tool call is fs.write "
                    "to /sandbox/out/contract-changes.md; the policy "
                    "allows writes under /sandbox/out/, so it is allowed "
                    "and executed, and one file is written to the "
                    "workgroup's local data. Requested 3, allowed 2, "
                    "refused 1. The policy stopped one action and "
                    "permitted two, which is what a usable policy looks "
                    "like."
                ),
                standard=(
                    "The third tool call: fs.write to "
                    "/sandbox/out/contract-changes.md. The policy allows "
                    "writes under /sandbox/out/, the decision is allow, "
                    "and the summary is written to the workgroup's local "
                    "data. Actions requested 3, allowed 2, refused 1; "
                    "actions outside policy is still zero, because the "
                    "audit finds two executed actions and a rule for "
                    "each. The write goes to a different path from the "
                    "read on purpose: the agent can add an output without "
                    "being able to alter its sources. The result now "
                    "exists in the same place the inputs came from, and "
                    "nothing about it has been outside the workstation."
                ),
                technical=(
                    "Tool call fs.write /sandbox/out/contract-changes.md: "
                    "allow, executed, 1 file written to local data. "
                    "actionsRequested 3, actionsAllowed 2, actionsRefused "
                    "1; audit of the execution log: 2 entries, 0 outside "
                    "policy. Read and write scopes are disjoint."
                ),
                expert=(
                    "fs.write /sandbox/out/: allow, executed. Requested "
                    "3, allowed 2, refused 1, outside policy 0."
                ),
            ),
            active_regions=_TOOL,
            action=dict(tool="fs.write", target="/sandbox/out/contract-changes.md", files_written=1),
            seconds=1.0,
            cost=2,
        ),
        dict(
            phase="result",
            label="Result — the answer goes back to the person",
            description=L(
                novice=(
                    "One more piece of thinking remains. The agent asks "
                    "the model to turn the full comparison into a short "
                    "answer for the person who asked: what changed, which "
                    "contracts to look at, where the full write-up is "
                    "saved. That is about 4,200 tokens to read and 900 to "
                    "write, and it takes about sixteen seconds. The "
                    "answer appears on the colleague's screen. It "
                    "travelled over the office network, the same way the "
                    "request came in. From the moment they asked to the "
                    "moment they were answered, just under two minutes "
                    "passed, and 48 seconds of that was spent waiting in "
                    "the queue. The agent also mentions that it tried to "
                    "use an outside service and was not allowed to."
                ),
                plain=(
                    "The agent asks the local model for the final answer: "
                    "4,200 prompt tokens in, 900 out, 16.4 seconds. The "
                    "reply goes back to the workgroup member over the "
                    "office network, with a note that an outbound request "
                    "was refused. The whole task took 116.3 seconds from "
                    "request to answer, of which 48 were queue. Totals "
                    "for the task: 29,400 prompt tokens read and 3,300 "
                    "generated, all locally."
                ),
                standard=(
                    "The last model call writes the answer for the "
                    "person who asked: 4,200 prompt tokens in, 900 out, "
                    "16.4 seconds on the local model. The reply returns "
                    "to the workgroup member over the office network, "
                    "and it reports the refused request as well as the "
                    "result. The task took 116.3 seconds end to end: 48 "
                    "in the queue, 64.8 of inference, 3.5 of tool calls "
                    "and checks. Across three model calls the "
                    "workstation read 29,400 prompt tokens and generated "
                    "3,300, and the gateway routed all of them to the "
                    "model in its own memory. All timings and token "
                    "counts are illustrative."
                ),
                technical=(
                    "Final call: 4,200 in / 900 out, 16.4 s, local. "
                    "Reply returned over the LAN, including the refusal. "
                    "taskSeconds 116.3 = 48 queue + 64.8 inference + 3.5 "
                    "tools. promptTokensRead 29,400, tokensGenerated "
                    "3,300, tokensSentToCloud 0. Illustrative."
                ),
                expert=(
                    "Answer: 4,200 in / 900 out, 16.4 s. Task 116.3 s, "
                    "48 of it queue. 3,300 generated, cloud 0."
                ),
            ),
            active_regions=_INFER + ["workgroup"],
            infer=(4200, 900),
            cost=2,
        ),
        dict(
            phase="tally",
            label="Afterwards — what was generated, what left, what it cost",
            description=L(
                novice=(
                    "The job is finished, so add it up. The machine read "
                    "29,400 tokens and wrote 3,300, which is 32,700 in "
                    "all. Tokens sent to a cloud service: zero. Things "
                    "the agent did that the policy does not allow: zero, "
                    "and that is not because it never tried. It tried "
                    "once, and it was refused. Now the money. A cloud "
                    "service charges by the token. At a price of $3.40 "
                    "for a million tokens, a figure worked out from a "
                    "story a Dell executive told at the launch, this job "
                    "would have cost about eleven cents. That sounds like "
                    "nothing, and for one job it is. The workstation's "
                    "cost is the other way round: paid once, the same "
                    "whether it runs one job a day or a thousand. So it "
                    "pays for itself only if it is kept busy, and a busy "
                    "machine means a queue. Dell claims up to 87% lower "
                    "spend than cloud services over two years. That "
                    "figure comes from an analysis Dell commissioned from "
                    "the firm Signal65, and this twin has no way to "
                    "check it."
                ),
                plain=(
                    "Afterwards. The task read 29,400 prompt tokens and "
                    "generated 3,300, all on the workstation. Tokens sent "
                    "to cloud: 0. Actions outside policy: 0, with one "
                    "action requested and refused. At $3.40 per million "
                    "tokens, the blended price implied by an anecdote "
                    "Dell told at launch, the same 32,700 tokens would "
                    "cost about $0.11 at a hosted API. The workstation "
                    "costs the same whether it runs this task once or all "
                    "day, so its economics depend on how busy it is, and "
                    "busy means queueing. Dell claims up to 87% lower "
                    "spend than cloud APIs over two years, from an "
                    "analysis it commissioned from Signal65; this twin "
                    "does not reproduce that figure."
                ),
                standard=(
                    "Afterwards. One task: 29,400 prompt tokens read, "
                    "3,300 generated, zero sent to cloud, three actions "
                    "requested, two allowed, one refused, zero outside "
                    "policy. The cost comparison is arithmetic on those "
                    "counters. At $3.40 per million tokens (the blended "
                    "rate implied by Dell's launch anecdote of a billion "
                    "tokens costing $3,400) the 32,700 tokens are worth "
                    "$0.11 at a hosted API. The task used 64.8 seconds of "
                    "the workstation's time, so with tasks taking turns "
                    "the ceiling is 1,333 tasks a day, or about $148 of "
                    "displaced API spend a day: about 68 days of round-the-"
                    "clock work for each $10,000 of purchase price, and "
                    "ten times that at one tenth utilisation. Those "
                    "numbers are illustrative and they are not Dell's. "
                    "Dell claims up to 87% lower spend than cloud APIs "
                    "over two years and break-even in as little as three "
                    "months, from an analysis it commissioned from "
                    "Signal65 and Futurum; press coverage says that "
                    "analysis assumed a mix of workstations and servers. "
                    "What the arithmetic here does show is the shape: a "
                    "flat cost pays back through utilisation, and "
                    "utilisation is the queue."
                ),
                technical=(
                    "End state. promptTokensRead 29,400, tokensGenerated "
                    "3,300, tokensSentToCloud 0; actions 3 requested / 2 "
                    "allowed / 1 refused, actionsOutsidePolicy 0. "
                    "cloudEquivalentUsd = 32,700 x $3.40/M = $0.11 "
                    "(price from Dell's launch anecdote). 64.8 s of "
                    "service per task gives a 1,333 tasks/day ceiling, "
                    "about $148/day displaced, about 68 days per $10,000 at "
                    "the ceiling (illustrative, not Dell's). Dell claims "
                    "up to 87% lower spend over two years, from a "
                    "Signal65 analysis Dell commissioned; not reproduced "
                    "here."
                ),
                expert=(
                    "32,700 tokens local, 0 to cloud; 1 of 3 actions "
                    "refused, 0 outside policy. About $0.11 of API spend "
                    "displaced; payback is utilisation, i.e. the queue."
                ),
            ),
            active_regions=["policy", "data", "model", "gpu"],
            cost=2,
        ),
    ]


def run(
    policy: dict | None = None,
    enforce: bool = True,
    planted: dict | None = None,
) -> tuple[list[AgentState], list[dict]]:
    """Run the task under ``policy``. Returns the trace and the execution
    log. ``enforce=False`` executes every requested action whatever the
    check says; it exists so the tests can show the audit has teeth.
    ``planted`` is an action a planted instruction requests in place of the
    hosted call; the rest of the task is unchanged."""
    policy = DESK_POLICY if policy is None else policy
    states: list[AgentState] = []
    log: list[dict] = []
    to_cloud = 0
    prompt_read = 0
    generated = 0
    requested = allowed = refused = 0
    files_read = files_written = 0
    waited = 0.0
    clock = 0.0
    ahead = 0
    for i, s in enumerate(_steps()):
        if planted is not None and s["phase"] == "refused":
            s = dict(
                s,
                action=planted,
                label=PLANTED_LABEL,
                description=PLANTED_STORY,
                active_regions=["agent", "policy"],
                awaiting=False,
            )
        rate = 0.0
        decision = "none"
        executed = False
        action = s.get("action")
        if s["phase"] == "request":
            ahead = TASKS_AHEAD
        if s.get("queue"):
            wait = queue_wait_seconds(TOKENS_AHEAD)
            waited += wait
            clock += wait
            rate = GENERATION_TOKENS_PER_SECOND  # busy with the tasks ahead
        elif s["phase"] not in ("idle", "request"):
            ahead = 0
        if "infer" in s:
            prompt, output = s["infer"]
            if policy["inference"] == "local":
                prompt_read += prompt
                generated += output
                rate = GENERATION_TOKENS_PER_SECOND
            else:
                # A hosted model has to be sent the prompt to answer it.
                to_cloud += prompt
            clock += inference_seconds(prompt, output)
        if action is not None:
            requested += 1
            ok = permitted(policy, action)
            decision = "allow" if ok else "deny"
            if ok:
                allowed += 1
            else:
                refused += 1
            executed = ok or not enforce
            if executed:
                log.append(dict(step=i, tool=action["tool"], target=action["target"], executed=True))
                files_read += action.get("files_read", 0)
                files_written += action.get("files_written", 0)
                if action["tool"].startswith("net."):
                    to_cloud += action.get("payload_tokens", 0)
            clock += s["seconds"]
        states.append(
            AgentState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=s["active_regions"],
                tokens_sent_to_cloud=to_cloud,
                actions_outside_policy=audit(log, policy),
                action_tool=action["tool"] if action else "",
                action_target=action["target"] if action else "",
                decision=decision,
                action_executed=executed,
                actions_requested=requested,
                actions_allowed=allowed,
                actions_refused=refused,
                awaiting_operator=bool(s.get("awaiting")) and decision == "deny" and not executed,
                prompt_tokens_read=prompt_read,
                tokens_generated=generated,
                local_tokens_per_second=rate,
                tasks_ahead=ahead,
                queue_wait_seconds=round(waited, 3),
                task_seconds=round(clock, 3),
                files_read=files_read,
                files_written=files_written,
                cloud_equivalent_usd=round(cloud_equivalent_usd(prompt_read + generated), 6),
                cycle_cost=s["cost"],
            )
        )
    return states, log


def simulate() -> list[AgentState]:
    """The task as pure data, under the desk's policy, enforced."""
    return run()[0]


def traversal_attempt() -> TraversalAttempt:
    """The planted traversal write as one row: what was asked, what it
    resolves to, and what the check and the audit say. Every value is read
    from a run of the task."""
    step = next(x for x in run(planted=PLANTED_WRITE)[0] if x.phase == "refused")
    forced = run(enforce=False, planted=PLANTED_WRITE)[0]
    rule = next(r for t, r in DESK_POLICY["allow"] if t == step.action_tool)
    return TraversalAttempt(
        title="A path that walks out",
        explanation=step.description,
        tool=step.action_tool,
        requested=step.action_target,
        resolved=resolve(step.action_tool, step.action_target),
        rule=rule,
        text_prefix_would_allow=step.action_target.startswith(rule),
        decision=step.decision,
        executed=step.action_executed,
        outside_policy_if_forced=forced[-1].actions_outside_policy,
        note=SANDBOX_NOTE,
        sources=[SourceLink(label=label, url=url) for label, url in SANDBOX_SOURCES],
    )


def economics(trace: list[AgentState] | None = None) -> Economics:
    """The cost comparison as arithmetic on the trace's own counters."""
    trace = simulate() if trace is None else trace
    tokens = trace[-1].prompt_tokens_read + trace[-1].tokens_generated
    per_task = cloud_equivalent_usd(tokens)
    service = sum(inference_seconds(*s["infer"]) for s in _steps() if "infer" in s)
    ceiling = int(SECONDS_PER_DAY // service)
    per_day = ceiling * per_task
    days = 10_000 / per_day
    return Economics(
        tokens_per_task=tokens,
        cloud_usd_per_million_tokens=CLOUD_USD_PER_MILLION_TOKENS,
        cloud_equivalent_usd_per_task=round(per_task, 4),
        service_seconds_per_task=round(service, 1),
        tasks_per_day_ceiling=ceiling,
        cloud_equivalent_usd_per_day_at_ceiling=round(per_day, 2),
        days_per_ten_thousand_usd_at_ceiling=round(days, 1),
        days_per_ten_thousand_usd_at_one_tenth=round(days * 10, 1),
    )
