"""Map of a Dell Deskside Agentic AI deployment, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 60 coordinate space that the frontend renders as SVG. The
subject is software, so this is an architecture map, not a floorplan
(project scope guardrail).

The drawing reads left to right and makes two arguments in space.

The first is the policy. On the left are the people: the workgroup, the
queue their requests wait in, and the operator who owns the policy. Then the
agent in its sandbox. Then a tall band, the policy layer, and only to the
right of it the things an agent can act on: its tools, the local data, the
inference route, the model and the GPU. Every horizontal path from the agent
to anything it could touch crosses the band.

The second is the boundary. Near the right edge is a narrow strip, the edge
of the desk, and beyond it one block: a hosted model API. It is the only
region outside, it is drawn because it is the thing the product is an
alternative to, and in the trace it is never lit.

The GPU and memory are the largest block on the map, because they are the
fixed purchase that sets the token rate.
"""

from __future__ import annotations

from .leveling import L
from .models import SourceLink, StackAnatomy, StackRegion, Stat

ANATOMY = StackAnatomy(
    id="deskside-agentic-ai",
    name="Dell Deskside Agentic AI · NVIDIA NemoClaw on a Dell workstation",
    vendor="Dell Technologies with NVIDIA",
    form_factor="Deskside workstation shared by a workgroup, plus software and services",
    generation="Dell AI Factory with NVIDIA · announced May 18, 2026 · available now",
    year=2026,
    width=100,
    height=60,
    overview=L(
        novice=(
            "Dell Deskside Agentic AI is a powerful workstation that sits "
            "beside a team and runs AI agents for them. An agent is a "
            "program that uses an AI model to work out the steps of a job "
            "and then carries them out itself, reading files and running "
            "tools along the way. This map reads from left to right. On the "
            "left are the people: the team who ask for jobs, the queue "
            "where jobs wait, and the operator, the person who decides what "
            "the agent is allowed to do. Next is the agent. Then comes a "
            "tall band, the policy, which is the written list of what the "
            "agent may touch. Everything the agent could act on is to the "
            "right of that band: its tools, the team's files, and the AI "
            "model, which is loaded in this machine's own memory. So the "
            "agent cannot reach anything without passing the policy first. "
            "Near the right edge is a thin strip, the edge of the desk, and "
            "past it a cloud AI service. The cloud is on the map because "
            "it is what most teams use today, paying for every word. In "
            "this setup nothing crosses the strip: the thinking happens on "
            "the workstation, and the policy does not allow the agent to "
            "send anything out. The price is that one machine has one "
            "speed, so when several people ask at once they wait their "
            "turn. Dell claims up to 87% lower spend than cloud services "
            "over two years; that number comes from an analysis Dell "
            "commissioned, and this twin cannot check it."
        ),
        plain=(
            "Dell Deskside Agentic AI is a Dell workstation, NVIDIA's "
            "NemoClaw software and Dell services, sold together so a "
            "workgroup can run AI agents locally. An agent uses a model to "
            "plan a job and tools to carry it out. The map reads left to "
            "right. On the left are the workgroup, the queue their tasks "
            "wait in, and the operator who owns the policy. Then the agent, "
            "which runs in a sandbox, an isolated environment it cannot "
            "reach out of. Then the policy layer, a band the full height "
            "of the workstation. To its right is everything the agent can "
            "act on: tools, local data, the inference route (which decides "
            "which model answers), the open-weight model and the GPU it "
            "runs on. Past a narrow boundary strip is a hosted model API, "
            "the only block outside. In this configuration the route points "
            "at the local model and the policy allows no outbound "
            "connection, so no tokens leave. The cost is a fixed token "
            "rate: many agents queue. Dell claims up to 87% lower spend "
            "than cloud APIs over two years, from an analysis it "
            "commissioned from Signal65."
        ),
        standard=(
            "Dell Deskside Agentic AI, announced at Dell Technologies World "
            "on May 18, 2026 as part of the Dell AI Factory with NVIDIA, is "
            "a Dell workstation plus the NVIDIA NemoClaw software stack "
            "plus Dell Services, so that a workgroup runs agentic AI "
            "workflows on a machine it owns. The map is drawn around two "
            "lines. The first is the policy layer, the tall band left of "
            "centre. The workgroup, the task queue and the operator are on "
            "the far left; the agent (OpenClaw by default) runs in an "
            "NVIDIA OpenShell sandbox beside them; and everything the agent "
            "can act on (tools, local data, the inference route, the "
            "open-weight model, the GPU) is on the other side of the band, "
            "so every action passes a check. The second line is the narrow "
            "strip near the right edge, the boundary of the desk, with a "
            "hosted model API drawn beyond it. NVIDIA documents that the "
            "sandbox blocks outbound connections unless they are listed, "
            "and that inference is routed through a gateway that holds the "
            "credentials. NemoClaw can route to hosted providers too; this "
            "twin draws the configuration the product is sold for, with "
            "the route set to the local model and no outbound rule, so "
            "nothing crosses the strip. The GPU is the largest block "
            "because it is the fixed purchase: its token rate does not "
            "grow with demand, and the queue is where that shows. Dell "
            "claims up to 87% lower spend than cloud APIs over two years, "
            "from an analysis it commissioned from Signal65 and Futurum."
        ),
        technical=(
            "Workgroup, queue and operator; agent (OpenClaw default) in an "
            "OpenShell sandbox; policy band; then tools, local data, "
            "inference route, open-weight model, GPU and memory; boundary "
            "strip; one hosted model API outside. Every agent action "
            "crosses the policy band. NVIDIA documents deny-by-default "
            "egress, path-scoped filesystem policy and gateway-routed "
            "inference with credentials held outside the sandbox. This "
            "twin's configuration: route local, no egress rule, so tokens "
            "sent to cloud is zero by policy, not by construction; "
            "NemoClaw supports hosted providers. The GPU is the fixed "
            "token rate, and the queue is its cost. Announced May 18, "
            "2026. Dell claims up to 87% lower spend over two years, per "
            "an analysis Dell commissioned from Signal65."
        ),
        expert=(
            "Sandboxed agent, policy band, local tools / data / route / "
            "model / GPU, boundary, hosted API outside and unreached. "
            "Route local + no egress rule: zero cloud tokens by "
            "configuration. Fixed token rate, so agents queue."
        ),
    ),
    regions=[
        # ---- The people ---------------------------------------------------
        StackRegion(
            id="workgroup", kind="workgroup", label="Workgroup", zone="people",
            x=3, y=4, w=13, h=18,
            description=(
                "The team that shares the workstation. Their requests reach "
                "it over the office network and the answers go back the "
                "same way. Dell's page describes its small tier as serving "
                "an individual or small team, the medium tier a department "
                "of ten or more, and the large tier hundreds of users or "
                "more. How many people one machine really serves depends on "
                "how long their tasks are; see the queue."
            ),
        ),
        StackRegion(
            id="queue", kind="queue", label="Task queue", zone="people",
            x=3, y=25, w=13, h=13,
            description=(
                "Where tasks wait for the workstation. The machine "
                "generates tokens at a rate set by its hardware, so "
                "simultaneous requests share that rate. Dell's page lists "
                "up to 26 concurrent agents for the GB10 system and up to "
                "379 for the GB300, and about 96 developers on its "
                "agentic coding blueprint on the large tier, noting actual "
                "numbers will vary. This twin models the sharing as a "
                "single lane where tasks take turns, which is a "
                "simplification: real model servers batch requests. Either "
                "way the ceiling is fixed by what was bought."
            ),
        ),
        StackRegion(
            id="operator", kind="operator", label="Operator", zone="people",
            x=3, y=41, w=13, h=15,
            description=(
                "The person who owns the policy. NVIDIA documents that when "
                "an agent tries to reach an endpoint that is not listed, "
                "OpenShell blocks the request and prompts the operator, "
                "who can approve it or leave it blocked, and recommends "
                "reviewing each request before approving. NVIDIA describes "
                "NemoClaw as an early-preview reference stack for a "
                "trusted operator on one host. In this twin's trace the "
                "operator sees one blocked request and declines it."
            ),
        ),
        # ---- The workstation ---------------------------------------------
        StackRegion(
            id="agent", kind="agent", label="Agent in its sandbox", zone="workstation",
            x=20, y=4, w=11, h=52,
            description=(
                "The agent runtime. NemoClaw installs OpenClaw as the "
                "default agent and runs it inside an NVIDIA OpenShell "
                "sandbox, which NVIDIA documents as having filesystem, "
                "process and network controls. The agent decides what to "
                "do by calling the model, and acts by calling tools; it "
                "holds no model provider credentials (NVIDIA: the agent "
                "never receives the provider API key). It is drawn left of "
                "the policy band because nothing it asks for happens until "
                "the request has crossed that band."
            ),
        ),
        StackRegion(
            id="policy", kind="policy", label="Policy layer", zone="workstation",
            x=34, y=4, w=6, h=52,
            description=(
                "The check every action passes. In OpenShell it is "
                "declarative policy written in YAML. NVIDIA documents "
                "network policy as deny by default, with outbound "
                "connections blocked unless the endpoint is listed, and "
                "changeable while the sandbox runs; filesystem and process "
                "policy as fixed when the sandbox is created; and three "
                "preset tiers at install. NVIDIA also states limits: "
                "enforcement varies by host, and policy is not enforced "
                "for an agent run outside the managed gateway path. This "
                "twin reduces all of that to one rule list and one check "
                "per tool call, which is its own simplification. The "
                "desk's rules here: read one folder, write another, "
                "connect to nothing."
            ),
        ),
        StackRegion(
            id="tools", kind="tools", label="Tools", zone="workstation",
            x=43, y=4, w=17, h=10,
            description=(
                "What the agent can do besides think: read a file, write a "
                "file, run a command, call a service. Each use is a tool "
                "call, and each tool call is a request that can be allowed "
                "or refused. Dell's page lists prebuilt blueprints for the "
                "product, including agentic coding and video search; the "
                "file tools in this twin's trace are generic stand-ins."
            ),
        ),
        StackRegion(
            id="data", kind="data", label="Local data", zone="workstation",
            x=62, y=4, w=17, h=10,
            description=(
                "The workgroup's own files, on the workstation's storage: "
                "the contracts the agent reads and the folder it writes "
                "its summary to. Keeping the data and the model in the "
                "same box is the product's argument. Dell's chief "
                "operating officer put it as the most efficient token "
                "being the one produced closest to the data."
            ),
        ),
        StackRegion(
            id="router", kind="router", label="Inference route", zone="workstation",
            x=43, y=17, w=36, h=6,
            description=(
                "Where the agent's model calls are sent. NVIDIA documents "
                "that OpenShell routes inference through its gateway and "
                "keeps provider credentials outside the sandbox, so which "
                "model answers is not the agent's decision. NemoClaw's "
                "supported providers include local ones (Ollama, a vLLM "
                "server) and hosted ones (NVIDIA endpoints, OpenAI, "
                "Anthropic, Google and others). On this desk the route "
                "points at the local model. Point it at a hosted provider "
                "and every prompt would cross the boundary, which is why "
                "tokens sent to cloud is a property of the configuration."
            ),
        ),
        StackRegion(
            id="model", kind="model", label="Open-weight model", zone="workstation",
            x=43, y=26, w=36, h=10,
            description=(
                "The model, resident in the workstation's memory. Dell's "
                "stack includes NVIDIA Nemotron models, which Dell "
                "describes as optimised for reasoning and coding; any "
                "open-weight model the hardware can hold could sit here. "
                "Press coverage of the launch gives the range as 30 "
                "billion to 1 trillion parameters depending on the "
                "workstation. Whether a model this size does a given job "
                "as well as a larger hosted one is a question the twin "
                "does not answer."
            ),
        ),
        StackRegion(
            id="gpu", kind="gpu", label="GPU and memory", zone="workstation",
            x=43, y=39, w=36, h=17,
            description=(
                "The fixed purchase. Dell names three workstation "
                "families for the product: a compact system on NVIDIA "
                "GB10 (up to 128 GB of memory; Dell's page lists models up "
                "to 200 billion parameters), towers with Intel Xeon "
                "processors and NVIDIA RTX PRO Blackwell GPUs, and a "
                "system on the NVIDIA GB300 Grace Blackwell Ultra Desktop "
                "Superchip (748 GB of coherent memory, 252 GB of it HBM3e; "
                "models up to 1 trillion parameters). The launch coverage "
                "calls the GB10 and GB300 systems Dell Pro Max; Dell's "
                "page now calls them Dell Pro Precision. Whichever is "
                "bought, its token rate is what it is: Dell publishes "
                "concurrent-agent counts but no tokens-per-second figure, "
                "and the 60 tokens per second in this twin is "
                "illustrative. See the DellProMaxGB300 twin in this repo "
                "for the GB300 machine itself."
            ),
        ),
        # ---- The edge and beyond -------------------------------------------
        StackRegion(
            id="boundary", kind="boundary", label="Edge of the desk", zone="edge",
            x=83, y=4, w=3, h=52,
            description=(
                "The line between the workstation and everything else: its "
                "outbound network connection. NVIDIA documents that the "
                "sandbox blocks all outbound connections unless the "
                "endpoint is explicitly listed, identifies which program "
                "is making each connection, and hard-blocks some "
                "destinations outright. One honest footnote: NVIDIA also "
                "documents that NemoClaw sends anonymous usage telemetry "
                "by default, excluding user content and credentials, "
                "which can be switched off. The counter in this twin "
                "counts model tokens, and assumes that switch is off."
            ),
        ),
        StackRegion(
            id="cloud", kind="cloud", label="Hosted model API", zone="outside",
            x=90, y=4, w=7, h=52,
            description=(
                "A hosted model behind an API, billed per token. It is on "
                "the map because it is the thing Dell compares the "
                "product with: Dell claims up to 87% lower spend than "
                "cloud APIs over two years, from an analysis it "
                "commissioned from Signal65 and Futurum. It is drawn "
                "outside the boundary, and no step of the trace lights "
                "it. The agent asks to reach it once and is refused."
            ),
        ),
    ],
    stats=[
        Stat(label="Announced", value="May 18, 2026, Dell Technologies World; available now (Techzine)"),
        Stat(label="What is sold", value="Dell workstations + NVIDIA NemoClaw stack + Dell Services"),
        Stat(label="Workstations (launch coverage)", value="Dell Pro Max with GB10 · Dell Pro Precision 9 tower · Dell Pro Max with GB300"),
        Stat(label="Workstations (Dell's page today)", value="Dell Pro Precision with GB10 · Precision towers · Dell Pro Precision with GB300"),
        Stat(label="Model sizes (launch coverage)", value="30B-200B (GB10) · 30B-500B (tower, up to five RTX PRO Blackwell GPUs) · 120B-1T (GB300)"),
        Stat(label="Concurrent agents (Dell's page)", value="Up to 26 (GB10) · up to 379 (GB300)"),
        Stat(label="Software", value="NVIDIA NemoClaw · OpenShell · OpenClaw agent · Nemotron models"),
        Stat(label="Policy enforcement (NVIDIA docs)", value="Deny-by-default egress; blocked requests go to the operator"),
        Stat(label="NemoClaw status (NVIDIA docs)", value="Early-preview reference stack for a trusted operator on one host"),
        Stat(label="Cost claim", value="Dell claims up to 87% lower spend than cloud APIs over two years and break-even in as little as three months, from an analysis it commissioned from Signal65 and Futurum"),
        Stat(label="Token rate per workstation", value="Not published by Dell"),
        Stat(label="Bundle price", value="Not published in the sources read"),
        Stat(label="Task, tokens, rates and timings in this twin", value="Illustrative"),
    ],
    sources=[
        SourceLink(
            label="Dell — Deskside Agentic AI page (tiers, GB10 / GB300 / tower specifications, concurrent agents, software stack, blueprints, services)",
            url="https://www.dell.com/en-us/shop/ai/lp/deskside-agentic-ai",
        ),
        SourceLink(
            label="Techzine — Dell brings agentic AI to your desk with Deskside Agentic AI (May 18, 2026: three workstations, NemoClaw stack, the assumptions behind the cost claim Dell commissioned, availability)",
            url="https://www.techzine.eu/news/devices/141426/dell-brings-agentic-ai-to-your-desk-with-deskside-agentic-ai/",
        ),
        SourceLink(
            label="IT Brief UK — Dell launches Deskside Agentic AI for local workloads (parameter ranges, Dell Services, the commissioned cost claims, Signal65 and Futurum, executive quotes)",
            url="https://itbrief.co.uk/story/dell-launches-deskside-agentic-ai-for-local-workloads",
        ),
        SourceLink(
            label="SiliconANGLE — Dell targets enterprise AI execution gap with local agentic AI systems (May 18, 2026: OpenShell described, the billion-token / $3,400 anecdote)",
            url="https://siliconangle.com/?p=757863",
        ),
        SourceLink(
            label="NVIDIA — NemoClaw documentation (what NemoClaw installs, agents, inference providers local and hosted, telemetry)",
            url="https://docs.nvidia.com/nemoclaw/latest/",
        ),
        SourceLink(
            label="NVIDIA — NemoClaw with OpenClaw: overview (sandbox controls, blocked destinations surfaced for operator review, credentials outside the sandbox, early-preview status)",
            url="https://docs.nvidia.com/nemoclaw/latest/user-guide/openclaw/about/overview.md",
        ),
        SourceLink(
            label="NVIDIA — NemoClaw security best practices (deny-by-default network policy, operator approval, gateway-routed inference, policy tiers, telemetry, stated limitations)",
            url="https://docs.nvidia.com/nemoclaw/latest/user-guide/openclaw/security/best-practices",
        ),
        SourceLink(
            label="NVIDIA — OpenShell documentation (sandboxed agent runtime, declarative YAML policy, which policy domains change at runtime)",
            url="https://docs.nvidia.com/openshell/latest/",
        ),
    ],
)


AGENT_INTRO_TITLE = L(
    novice="One job, done by an AI agent on a computer the team owns",
    plain="An agent task, from request to result, on a shared workstation",
    standard="One agent task: nothing leaves the desk, and nothing runs outside the policy",
    technical="Agent task trace: queue, plan, allowed call, refused call, local inference, result",
    expert="Deskside agent task trace",
)

AGENT_INTRO = L(
    novice=(
        "Follow one job through a workstation that a team shares. A "
        "colleague asks an AI agent, a program that plans and carries out "
        "work by itself, to compare two sets of confidential contracts. The "
        "job waits in a queue. Then the agent plans, reads the contracts, "
        "and tries to send them to an AI service on the internet. That "
        "request is refused, so the agent does the work on the AI model "
        "inside the workstation, saves the result and answers. Watch three "
        "numbers. Tokens sent to cloud counts data that left the machine, "
        "and it reads zero at every step. Actions outside policy counts "
        "things the agent did that it was not allowed to do, and it also "
        "reads zero, even though the agent really did ask for something "
        "forbidden. The third number is the queue wait, and that one is "
        "not zero. A machine you own has one speed, so people take turns, "
        "and that is the honest price."
    ),
    plain=(
        "Follow one agent task on a Dell Deskside Agentic AI workstation. "
        "A workgroup member asks for a comparison of two quarters of "
        "contracts. The task queues behind two others, then the agent "
        "plans on the local model, reads the files (a tool call the policy "
        "allows), tries to post them to a hosted model (a tool call the "
        "policy refuses), drafts locally instead, writes the result and "
        "answers. Watch tokens sent to cloud and actions outside policy "
        "stay at zero while tokens generated climbs, and watch the queue "
        "wait, which is the cost of a fixed token rate."
    ),
    standard=(
        "Follow one agent task on a Dell Deskside Agentic AI workstation "
        "running the NVIDIA NemoClaw stack. A workgroup member asks for a "
        "comparison of two quarters of supplier contracts. The task waits "
        "behind two others, because the machine has one token rate. Then "
        "the agent plans on the local model, makes a tool call the policy "
        "allows, makes one the policy refuses (an attempt to send the "
        "contracts to a hosted model), drafts on the local model, writes "
        "the result to local storage and answers. Two counters exist to be "
        "zero: tokens sent to cloud and actions outside policy. Tokens "
        "generated runs alongside them, so the cost comparison is "
        "arithmetic on the trace. The task, the token counts, the rates "
        "and the timings are illustrative, and the single policy check is "
        "this twin's simplification of what NVIDIA documents."
    ),
    technical=(
        "Agent task trace: request, single-lane queue at a fixed token "
        "rate, planning call, fs.read (allow), net.post to a hosted API "
        "(deny, not executed, surfaced to the operator), drafting call, "
        "fs.write (allow), final call, tally. tokensSentToCloud and "
        "actionsOutsidePolicy are computed and zero throughout; "
        "tokensGenerated and queueWaitSeconds are not. Numbers "
        "illustrative; policy model simplified from NVIDIA's documentation."
    ),
    expert=(
        "Queue, plan, allow, deny, draft, allow, answer. Cloud tokens 0, "
        "out-of-policy actions 0; the cost is the queue."
    ),
)
