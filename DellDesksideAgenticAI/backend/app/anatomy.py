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

from twinkit.glossary import term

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
            description=L(
                standard=(
                    "The team that shares the workstation. Their requests reach "
                    "it over the office network and the answers go back the "
                    "same way. Dell's page describes its small tier as serving "
                    "an individual or small team, the medium tier a department "
                    "of ten or more, and the large tier hundreds of users or "
                    "more. How many people one machine really serves depends on "
                    "how long their tasks are; see the queue."
                ),
                novice=(
                    "The people who share this one computer. They send it "
                    "work over the ordinary office network and get their "
                    "answers back the same way. Dell's page sorts the "
                    "product into three sizes: a small one for one person "
                    "or a small team, a medium one for a department of ten "
                    "or more, and a large one for hundreds of users or "
                    "more. Those are Dell's descriptions. How many people "
                    "a machine can really keep happy depends on how long "
                    "each person's job takes, because jobs wait for each "
                    "other. The queue next door shows that."
                ),
                expert=(
                    "The users, reaching the workstation over the office "
                    "LAN. Dell's tiers: small for an individual or small "
                    "team, medium for a department of ten or more, large "
                    "for hundreds of users or more. Real capacity depends "
                    "on task length; see the queue."
                ),
            ),
        ),
        StackRegion(
            id="queue", kind="queue", label="Task queue", zone="people",
            x=3, y=25, w=13, h=13,
            description=L(
                standard=(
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
                novice=(
                    "The waiting line. A language model writes its answer "
                    "a small piece at a time, and each piece is called a "
                    "token. This computer can produce only so many tokens "
                    "each second, and that speed was fixed when it was "
                    "bought. When several people ask at once they share "
                    "that speed, so somebody waits. Dell's page lists up "
                    "to 26 agents at once for the small GB10 system and up "
                    "to 379 for the GB300, and about 96 developers on the "
                    "large tier for its coding setup, and says actual "
                    "numbers will vary. This twin draws the sharing as one "
                    "lane where jobs take turns. Real software is cleverer "
                    "and runs several requests together, so the single "
                    "lane is a simplification. The limit is real either "
                    "way."
                ),
                expert=(
                    "Tasks contend for a hardware-fixed token rate. Dell "
                    "lists up to 26 concurrent agents on GB10, up to 379 "
                    "on GB300 and about 96 developers on the large-tier "
                    "coding blueprint, with a note that numbers vary. The "
                    "twin models a single lane; real model servers batch. "
                    "The ceiling is fixed at purchase."
                ),
            ),
        ),
        StackRegion(
            id="operator", kind="operator", label="Operator", zone="people",
            x=3, y=41, w=13, h=15,
            description=L(
                standard=(
                    "The person who owns the policy. NVIDIA documents that when "
                    "an agent tries to reach an endpoint that is not listed, "
                    "OpenShell blocks the request and prompts the operator, "
                    "who can approve it or leave it blocked, and recommends "
                    "reviewing each request before approving. NVIDIA describes "
                    "NemoClaw as an early-preview reference stack for a "
                    "trusted operator on one host. In this twin's trace the "
                    "operator sees one blocked request and declines it."
                ),
                novice=(
                    "The person in charge of the rules. An agent is a "
                    "program that acts on its own, so somebody has to "
                    "decide what it is allowed to do. NVIDIA's "
                    "documentation says that when an agent tries to "
                    "contact an address on the network that is not on its "
                    "allowed list, the software, called OpenShell, stops "
                    "the request and asks this person. They can approve it "
                    "or leave it blocked, and NVIDIA recommends looking at "
                    "each one before approving. NVIDIA also describes the "
                    "wider package, NemoClaw, as an early preview meant "
                    "for one trusted person running one machine. In this "
                    "twin's story the operator is shown one blocked "
                    "request and says no."
                ),
                expert=(
                    "The policy owner. OpenShell blocks any request to an "
                    "unlisted endpoint and prompts the operator to approve "
                    "or leave it blocked; NVIDIA recommends reviewing "
                    "each. NemoClaw is an early-preview reference stack "
                    "for a trusted operator on one host. In this trace the "
                    "operator declines one request."
                ),
            ),
        ),
        # ---- The workstation ---------------------------------------------
        StackRegion(
            id="agent", kind="agent", label="Agent in its sandbox", zone="workstation",
            x=20, y=4, w=11, h=52,
            description=L(
                standard=(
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
                novice=(
                    "The agent: a program that is given a goal and works "
                    "out the steps for itself. It asks the language model "
                    "what to do next, then does it by using tools such as "
                    "reading or writing a file. The package called "
                    "NemoClaw installs an agent named OpenClaw by default "
                    "and runs it inside a sandbox, NVIDIA OpenShell. A "
                    "sandbox is "
                    + term(
                        "sandbox",
                        "a closed-off area that limits which files a "
                        "program can touch, which other programs it can "
                        "start and which network addresses it can reach",
                    )
                    + ". The agent is never given the password for the model "
                    "service; NVIDIA's documentation says the key stays "
                    "out of its hands. On the map the agent sits to the "
                    "left of the policy band because nothing it asks for "
                    "happens until the request has passed through that "
                    "band."
                ),
                expert=(
                    "The agent runtime: OpenClaw by default, installed by "
                    "NemoClaw inside an OpenShell sandbox with filesystem, "
                    "process and network controls. It plans through model "
                    "calls and acts through tool calls, and never receives "
                    "the provider API key. Drawn left of the policy band "
                    "because every request crosses it first."
                ),
            ),
        ),
        StackRegion(
            id="policy", kind="policy", label="Policy layer", zone="workstation",
            x=34, y=4, w=6, h=52,
            description=L(
                standard=(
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
                novice=(
                    "The checkpoint. Every action the agent wants to take "
                    "is compared with a written list of rules before it is "
                    "carried out. In OpenShell the list is a plain text "
                    "file. NVIDIA's documentation says the network rule "
                    "starts from no: a connection to the outside is "
                    "blocked unless its destination is on the list, and "
                    "that list can be changed while the agent is running. "
                    "The rules about files and about starting programs are "
                    "set when the sandbox is created and stay put. There "
                    "are three ready-made rule sets to choose from at "
                    "install time. NVIDIA is also open about the limits: "
                    "how well the rules are enforced depends on the "
                    "computer, and an agent started outside the managed "
                    "path is not covered. This twin boils all of that down "
                    "to one list and one check per action, which is its "
                    "own simplification. The rules on this desk are short: "
                    "read one folder, write to another, connect to "
                    "nothing."
                ),
                expert=(
                    "Declarative YAML policy in OpenShell. Network policy "
                    "is deny by default and mutable at runtime; filesystem "
                    "and process policy are fixed at sandbox creation; "
                    "three preset tiers at install. Stated limits: "
                    "enforcement varies by host and does not cover an "
                    "agent run outside the managed gateway path. The twin "
                    "collapses this to one rule list and one check per "
                    "tool call. Here: one read path, one write path, no "
                    "network."
                ),
            ),
        ),
        StackRegion(
            id="tools", kind="tools", label="Tools", zone="workstation",
            x=43, y=4, w=17, h=10,
            description=L(
                standard=(
                    "What the agent can do besides think: read a file, write a "
                    "file, run a command, call a service. Each use is a tool "
                    "call, and each tool call is a request that can be allowed "
                    "or refused. Dell's page lists prebuilt blueprints for the "
                    "product, including agentic coding and video search; the "
                    "file tools in this twin's trace are generic stand-ins."
                ),
                novice=(
                    "The agent's hands. A language model on its own can "
                    "only produce text. A tool is what lets the agent do "
                    "something with it: read a file, write a file, run a "
                    "command or call another service. Each use of a tool "
                    "is a request, and each request can be allowed or "
                    "refused by the rules. Dell's page lists ready-made "
                    "setups for the product, including one for writing "
                    "code and one for searching video. The file tools in "
                    "this twin's story are generic stand-ins, not a named "
                    "Dell or NVIDIA component."
                ),
                expert=(
                    "File, command and service calls. Every tool call is a "
                    "policy-checked request. Dell lists prebuilt "
                    "blueprints including agentic coding and video search; "
                    "the file tools in this trace are generic stand-ins."
                ),
            ),
        ),
        StackRegion(
            id="data", kind="data", label="Local data", zone="workstation",
            x=62, y=4, w=17, h=10,
            description=L(
                standard=(
                    "The workgroup's own files, on the workstation's storage: "
                    "the contracts the agent reads and the folder it writes "
                    "its summary to. Keeping the data and the model in the "
                    "same box is the product's argument. Dell's chief "
                    "operating officer put it as the most efficient token "
                    "being the one produced closest to the data."
                ),
                novice=(
                    "The team's own documents, stored on the workstation's "
                    "drives. In this twin's story they are the contracts "
                    "the agent reads, plus a separate folder where it "
                    "saves its summary. The whole case for the product is "
                    "that the documents and the model that reads them sit "
                    "in the same box, so the documents never have to "
                    "travel. Dell's chief operating officer put it this "
                    "way: the most efficient token is the one produced "
                    "closest to the data."
                ),
                expert=(
                    "The workgroup's files on local storage: the contracts "
                    "read and the output folder written. Co-locating data "
                    "and model is the product's argument; Dell's COO "
                    "called the most efficient token the one produced "
                    "closest to the data."
                ),
            ),
        ),
        StackRegion(
            id="router", kind="router", label="Inference route", zone="workstation",
            x=43, y=17, w=36, h=6,
            description=L(
                standard=(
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
                novice=(
                    "The switch that decides which model answers. Each "
                    "time the agent needs the model to think, the question "
                    "is sent somewhere, and the agent does not get to pick "
                    "where. NVIDIA's documentation says OpenShell sends "
                    "these questions through its own gateway and keeps the "
                    "passwords for model services outside the sandbox. The "
                    "choices include models running on this machine, "
                    "through programs called Ollama or vLLM, and models "
                    "run by other companies and reached over the internet, "
                    "such as NVIDIA's own service, OpenAI, Anthropic and "
                    "Google. On this desk the switch points at the local "
                    "model. Point it at an outside service and every "
                    "question, with the contract text inside it, would "
                    "leave the building. So the counter of tokens sent to "
                    "the cloud is zero because of a setting, not because "
                    "of a law of nature."
                ),
                expert=(
                    "The inference route. OpenShell routes model calls "
                    "through its gateway and holds provider credentials "
                    "outside the sandbox. NemoClaw supports local "
                    "providers (Ollama, vLLM) and hosted ones (NVIDIA "
                    "endpoints, OpenAI, Anthropic, Google and others). "
                    "Here the route is local; a hosted route sends every "
                    "prompt across the boundary, so tokens sent to cloud "
                    "is a configuration property."
                ),
            ),
        ),
        StackRegion(
            id="model", kind="model", label="Open-weight model", zone="workstation",
            x=43, y=26, w=36, h=10,
            description=L(
                standard=(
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
                novice=(
                    "The language model itself, loaded into the "
                    "workstation's memory and kept there. Dell's package "
                    "includes NVIDIA's Nemotron models, which Dell "
                    "describes as tuned for reasoning and for writing "
                    "code. Any open-weight model, meaning "
                    + term(
                        "open-weight model",
                        "one whose trained numbers are published so anyone "
                        "can run a copy",
                    )
                    + ", could sit here as long as the machine has room for "
                    "it. Model size is counted in parameters, and press "
                    "coverage of the launch gives a range from 30 billion "
                    "to 1 trillion depending on which workstation is "
                    "bought. Whether a model of this size does a "
                    "particular job as well as a bigger one run by a cloud "
                    "company is a question this twin does not answer."
                ),
                expert=(
                    "The resident model. Dell's stack includes NVIDIA "
                    "Nemotron models, described as optimised for reasoning "
                    "and coding; any open-weight model that fits could run "
                    "here. Launch coverage gives 30 billion to 1 trillion "
                    "parameters by workstation. Quality against a larger "
                    "hosted model is out of scope."
                ),
            ),
        ),
        StackRegion(
            id="gpu", kind="gpu", label="GPU and memory", zone="workstation",
            x=43, y=39, w=36, h=17,
            description=L(
                standard=(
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
                novice=(
                    "The computer that was bought, and the one thing here "
                    "that cannot be changed later. A GPU is the chip that "
                    "runs the model, and its speed and memory set how big "
                    "a model fits and how fast answers come out. Dell "
                    "names three kinds of workstation for the product. The "
                    "first is a compact system built on NVIDIA's GB10 "
                    "chip, with up to 128 GB of memory, for models of up "
                    "to 200 billion parameters by Dell's page. The second "
                    "is a tower with Intel Xeon processors and separate "
                    "NVIDIA RTX PRO Blackwell graphics cards. The third is "
                    "built on NVIDIA's GB300 chip, with 748 GB of memory "
                    "that the processor and the GPU share, 252 GB of it a "
                    "very fast kind called HBM3e, for models of up to 1 "
                    "trillion parameters. News coverage at launch called "
                    "the GB10 and GB300 systems Dell Pro Max, and Dell's "
                    "page now calls them Dell Pro Precision. Whichever one "
                    "is bought, its speed is fixed. Dell publishes how "
                    "many agents each can run at once and does not publish "
                    "a tokens-per-second figure, so the 60 tokens per "
                    "second in this twin is an illustration. The "
                    "DellProMaxGB300 twin in this repo looks inside the "
                    "GB300 machine."
                ),
                expert=(
                    "The fixed purchase. Three families: GB10 compact (up "
                    "to 128 GB; models to 200 billion parameters per "
                    "Dell), Xeon towers with RTX PRO Blackwell GPUs, and "
                    "the GB300 Grace Blackwell Ultra Desktop Superchip "
                    "(748 GB coherent memory, 252 GB HBM3e; models to 1 "
                    "trillion parameters). Launch coverage says Dell Pro "
                    "Max, Dell's page says Dell Pro Precision. Dell "
                    "publishes concurrent-agent counts and no "
                    "tokens-per-second figure; this twin's 60 tokens per "
                    "second is illustrative. See the DellProMaxGB300 twin."
                ),
            ),
        ),
        # ---- The edge and beyond -------------------------------------------
        StackRegion(
            id="boundary", kind="boundary", label="Edge of the desk", zone="edge",
            x=83, y=4, w=3, h=52,
            description=L(
                standard=(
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
                novice=(
                    "The edge of the workstation: the one network "
                    "connection through which anything could leave for the "
                    "outside world. NVIDIA's documentation says the "
                    "sandbox blocks every outgoing connection unless its "
                    "destination is named on the allowed list, works out "
                    "which program is trying to connect, and refuses some "
                    "destinations outright whatever the list says. One "
                    "honest footnote belongs here. NVIDIA also documents "
                    "that NemoClaw reports anonymous usage figures back by "
                    "default. They leave out the user's content and "
                    "passwords, and the reporting can be switched off. The "
                    "counter in this twin counts only text sent to a "
                    "model, and assumes the reporting has been switched "
                    "off."
                ),
                expert=(
                    "The outbound network connection. The sandbox blocks "
                    "all egress to unlisted endpoints, attributes each "
                    "connection to its binary and hard-blocks some "
                    "destinations. Footnote: NemoClaw sends anonymous "
                    "telemetry by default, excluding user content and "
                    "credentials, and it can be disabled. The twin's "
                    "counter counts model tokens and assumes it is "
                    "disabled."
                ),
            ),
        ),
        StackRegion(
            id="cloud", kind="cloud", label="Hosted model API", zone="outside",
            x=90, y=4, w=7, h=52,
            description=L(
                standard=(
                    "A hosted model behind an API, billed per token. It is on "
                    "the map because it is the thing Dell compares the "
                    "product with: Dell claims up to 87% lower spend than "
                    "cloud APIs over two years, from an analysis it "
                    "commissioned from Signal65 and Futurum. It is drawn "
                    "outside the boundary, and no step of the trace lights "
                    "it. The agent asks to reach it once and is refused."
                ),
                novice=(
                    "A language model run by another company and reached "
                    "over the internet. You send it text, it sends back an "
                    "answer, and you are billed for every token in both "
                    "directions. It is on the map because it is what Dell "
                    "compares the product with. Dell claims up to 87% "
                    "lower spending than these cloud services over two "
                    "years, and that figure comes from a study Dell "
                    "commissioned, meaning paid for, from two analyst "
                    "firms, Signal65 and Futurum. On the map it sits "
                    "outside the boundary line and never lights up. The "
                    "agent asks to reach it once and is refused."
                ),
                expert=(
                    "A hosted model behind a per-token API: the comparison "
                    "case. Dell claims up to 87% lower spend over two "
                    "years, from an analysis it commissioned from Signal65 "
                    "and Futurum. Drawn outside the boundary; no trace "
                    "step lights it. The agent's one request to reach it "
                    "is refused."
                ),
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
