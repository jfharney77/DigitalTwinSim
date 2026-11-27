"""Catalog for the Deskside Agentic AI twin — backend data.

Eleven categories: what a workgroup chooses when it runs agents on a machine
it owns. Each maps to regions of the map via ``region_ids``; use cases in
``usecases.py`` reference these ids (enforced in tests/test_catalog.py).
Product facts are from the sources in ``anatomy.py``. Anything described as a
claim is Dell's; behaviour attributed to NemoClaw or OpenShell is what
NVIDIA's documentation states; token rates and task sizes are illustrative.
"""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="workstation",
        name="Workstation",
        blurb=(
            "The fixed purchase. Its memory decides which models fit, and "
            "its GPU decides how fast tokens come out, for as long as the "
            "machine is owned."
        ),
        limits="Dell publishes model sizes and concurrent-agent counts per system, and no tokens-per-second figure",
        region_ids=["gpu"],
        options=[
            CatalogOption(
                id="gb10-compact",
                name="Compact system on NVIDIA GB10",
                summary="The small tier: an individual or a small team, prototyping agents.",
                details=(
                    "Launch coverage calls it the Dell Pro Max with GB10; "
                    "Dell's page now lists it as Dell Pro Precision with "
                    "GB10, the small tier. Up to 128 GB of LPDDR5X memory, "
                    "models up to 200 billion parameters, and up to 26 "
                    "concurrent agents (Dell's figures). Launch coverage "
                    "disagrees on the low end: one report gives 30 to 200 "
                    "billion parameters, another says up to 30 billion."
                ),
            ),
            CatalogOption(
                id="xeon-rtx-tower",
                name="Tower with Xeon and RTX PRO Blackwell GPUs",
                summary="A conventional workstation tower with several discrete GPUs.",
                details=(
                    "Launch coverage names the Dell Pro Precision 9 tower: "
                    "Intel Xeon 600 processors and up to five NVIDIA RTX "
                    "PRO Blackwell Workstation Edition GPUs, for models of "
                    "30 to 500 billion parameters. Dell's page lists up to "
                    "4 TB of DDR5 for its Precision towers. Each GPU has "
                    "its own memory, reached over PCIe, which is the "
                    "arrangement the DellProMaxGB300 twin in this repo is "
                    "the counterpoint to."
                ),
            ),
            CatalogOption(
                id="gb300-superchip",
                name="System on the NVIDIA GB300 superchip",
                summary="The medium and large tiers: a department, up to hundreds of users (Dell).",
                details=(
                    "The NVIDIA GB300 Grace Blackwell Ultra Desktop "
                    "Superchip with 748 GB of coherent memory, 252 GB of it "
                    "HBM3e, for models up to 1 trillion parameters and up "
                    "to 379 concurrent agents (Dell's figures). Launch "
                    "coverage calls it the Dell Pro Max with GB300; Dell's "
                    "page now says Dell Pro Precision with GB300. The "
                    "DellProMaxGB300 twin in this repo follows one "
                    "inference on this machine and explains why a model "
                    "bigger than the HBM still runs."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="agent-runtime",
        name="Agent runtime",
        blurb=(
            "The program that plans and acts. It calls the model to decide "
            "and calls tools to do, and it runs inside the sandbox."
        ),
        limits="NVIDIA describes NemoClaw as an early-preview reference stack for a trusted operator on one host",
        region_ids=["agent"],
        options=[
            CatalogOption(
                id="openclaw",
                name="OpenClaw on NemoClaw",
                summary="The default agent NemoClaw installs.",
                details=(
                    "NVIDIA describes NemoClaw as an open-source reference "
                    "stack for running agents more safely inside OpenShell "
                    "sandboxes. It installs OpenShell, applies the chosen "
                    "agent's integration layer and a versioned blueprint, "
                    "and by default installs OpenClaw as the agent. This "
                    "twin's trace is drawn for this option."
                ),
            ),
            CatalogOption(
                id="other-agents",
                name="Another supported agent",
                summary="NemoClaw's documentation also lists Hermes and LangChain Deep Agents.",
                details=(
                    "The sandbox, the policy and the inference route are "
                    "the same; the agent inside differs. NVIDIA keeps "
                    "agents that are still being qualified separate from "
                    "supported ones, and not every local inference option "
                    "is offered for every agent. Dell's page lists a "
                    "Hermes on NemoClaw blueprint among its prebuilt ones."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="policy",
        name="Sandbox policy",
        blurb=(
            "The list of what the agent may read, write and connect to. "
            "This is the choice that makes the second hero counter mean "
            "something."
        ),
        limits="NVIDIA states that enforcement varies by host and is not applied to an agent run outside the managed gateway path",
        region_ids=["policy", "boundary"],
        options=[
            CatalogOption(
                id="no-egress",
                name="No outbound rule at all",
                summary="The policy this twin's trace runs under: one read path, one write path, no network.",
                details=(
                    "The strictest useful setting for confidential work. "
                    "NVIDIA documents the network policy as deny by "
                    "default, so a policy with no listed endpoint lets "
                    "nothing out. The cost is that the agent cannot fetch "
                    "a web page or install a package either; each of those "
                    "would be a refused request for the operator to look at."
                ),
            ),
            CatalogOption(
                id="balanced-tier",
                name="NemoClaw's Balanced tier",
                summary="The installer's default: a short list of package and model registries.",
                details=(
                    "NVIDIA documents that onboarding defaults to the "
                    "Balanced tier, which allows endpoints such as the npm "
                    "and PyPI package registries and Hugging Face, and that "
                    "a Restricted tier allows less. Everything unlisted is "
                    "still blocked and sent to the operator. An agent "
                    "under this tier can leave the desk for those hosts, "
                    "so tokens sent to cloud stays zero only if no model "
                    "provider is among them."
                ),
            ),
            CatalogOption(
                id="open-egress",
                name="Open internet egress",
                summary="The widest tier: any host on the web ports.",
                details=(
                    "NVIDIA documents a tier that opens outbound "
                    "connections on ports 80 and 443 and warns it is for "
                    "trusted single-user use only. Under it the refused "
                    "step in this twin's trace would be an allowed one: "
                    "the test suite runs that counterfactual, and 19,800 "
                    "tokens of contract text leave the desk."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="inference-route",
        name="Inference route",
        blurb=(
            "Which model answers the agent. The agent does not choose and "
            "does not hold the credentials; the route is set outside the "
            "sandbox."
        ),
        limits="NVIDIA: inference is routed through the OpenShell gateway and the agent never receives the provider API key",
        region_ids=["router"],
        options=[
            CatalogOption(
                id="local-model-server",
                name="A local model server",
                summary="Route to a model on the workstation: the configuration this product is sold for.",
                details=(
                    "NemoClaw's documented local providers are Ollama and "
                    "a vLLM server, either one already running or one "
                    "NemoClaw manages where supported. Prompts and outputs "
                    "stay on the machine, and the first hero counter is "
                    "zero as a result. The token rate is whatever the "
                    "hardware gives."
                ),
            ),
            CatalogOption(
                id="hosted-provider",
                name="A hosted provider",
                summary="Route to NVIDIA's endpoints or another vendor's API.",
                details=(
                    "NemoClaw's documentation lists hosted providers "
                    "including NVIDIA endpoints, OpenAI, Anthropic and "
                    "Google Gemini. The sandbox and the policy still "
                    "apply to tools, but every prompt is sent to the "
                    "provider. The test suite runs this route over the "
                    "same task: 29,400 prompt tokens cross the boundary. "
                    "Nothing in the software forces the local choice; the "
                    "desk makes it."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="model",
        name="Model",
        blurb=(
            "The open-weight model resident in the workstation's memory. "
            "Its size has to fit the machine, and its quality has to fit "
            "the job."
        ),
        limits="30 billion to 1 trillion parameters depending on the workstation (launch coverage)",
        region_ids=["model"],
        options=[
            CatalogOption(
                id="nemotron",
                name="NVIDIA Nemotron models",
                summary="The models named in Dell's stack, described as optimised for reasoning and coding.",
                details=(
                    "Dell lists Nemotron models as part of the validated "
                    "stack. Which Nemotron model ships on which tier is "
                    "not stated in the sources read for this twin."
                ),
            ),
            CatalogOption(
                id="other-open-weight",
                name="Another open-weight model",
                summary="Any model the hardware can hold and the model server can run.",
                details=(
                    "Dell's argument at launch was that more than half of "
                    "agentic workflows already run on open-weight models "
                    "(Dell's figure). A larger model fits fewer "
                    "concurrent agents in the same memory and generates "
                    "more slowly, so model choice is also a queue choice."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="tools",
        name="Tools and blueprints",
        blurb=(
            "What the agent can do besides think. Every tool is a way to "
            "act, so every tool is something the policy has to cover."
        ),
        limits="Dell's page lists the blueprints; the file tools in this twin's trace are generic",
        region_ids=["tools"],
        options=[
            CatalogOption(
                id="agentic-coding",
                name="Agentic coding blueprint",
                summary="Agents that read a repository, write code and run it.",
                details=(
                    "Dell's page says the blueprint on its large GB300 "
                    "tier serves approximately 96 developers with "
                    "responsive performance, based on usage modelling, and "
                    "notes actual numbers will vary. Coding agents are "
                    "token-heavy: SiliconANGLE quotes a Dell executive on "
                    "one developer using a billion tokens in a day."
                ),
            ),
            CatalogOption(
                id="video-search",
                name="Video search and summarisation blueprint",
                summary="Agents that answer questions about video.",
                details=(
                    "Listed on Dell's page as Agentic VSS. The inputs are "
                    "large and often sensitive, which is the same case for "
                    "local inference the contract example makes."
                ),
            ),
            CatalogOption(
                id="file-tools",
                name="File tools scoped by path",
                summary="Read from one folder, write to another: the tools in this twin's trace.",
                details=(
                    "NVIDIA documents OpenShell's filesystem policy as "
                    "confining reads and writes to allowed paths, fixed "
                    "when the sandbox is created. Giving the agent "
                    "separate read and write scopes means it can add an "
                    "output without being able to change its sources."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="local-data",
        name="Local data",
        blurb=(
            "The files the agents work on. The product's premise is that "
            "they are already inside the organisation and should stay "
            "there."
        ),
        limits="How the workstation's storage is configured for the bundle is not stated in the sources read",
        region_ids=["data"],
        options=[
            CatalogOption(
                id="workstation-storage",
                name="Files on the workstation",
                summary="The data sits on the same machine as the model.",
                details=(
                    "The simplest arrangement and the one drawn here. The "
                    "agent's read and write paths are folders on the "
                    "workstation's own drives, and backup is the "
                    "workgroup's job."
                ),
            ),
            CatalogOption(
                id="ai-q-reference",
                name="Dell-NVIDIA AI-Q 2.0 Reference Architecture",
                summary="Multi-agent research workflows over enterprise data, announced the same day.",
                details=(
                    "Launch coverage describes it as built on the Dell AI "
                    "Data Platform for on-premises use in regulated "
                    "industries. It is the datacentre-scale relative of "
                    "this desk, not part of the deskside bundle."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="operator",
        name="Operator controls",
        blurb=(
            "A person owns the policy. Refused requests come to them, and "
            "what they approve becomes part of what the agent can do."
        ),
        limits="NVIDIA recommends reviewing each blocked request before approving it",
        region_ids=["operator"],
        options=[
            CatalogOption(
                id="review-blocked-requests",
                name="Review of blocked requests",
                summary="An unlisted endpoint is blocked and shown to the operator.",
                details=(
                    "NVIDIA documents that OpenShell blocks the request "
                    "and prompts the operator in its terminal interface, "
                    "and that an approved endpoint is merged into the "
                    "policy for the life of that sandbox. In this twin's "
                    "trace the operator declines. An operator who "
                    "approves everything has an open policy with extra "
                    "steps, which is the failure the DellFortZero twin in "
                    "this repo describes for zero trust."
                ),
            ),
            CatalogOption(
                id="telemetry-off",
                name="Telemetry switched off",
                summary="NemoClaw reports anonymous usage by default; one setting stops it.",
                details=(
                    "NVIDIA documents that NemoClaw sends anonymous "
                    "telemetry by default, that the payloads exclude user "
                    "content, credentials and file paths, and that "
                    "setting NEMOCLAW_DISABLE_TELEMETRY=1 disables it. A "
                    "desk that means nothing leaves should set it. The "
                    "twin's counter counts model tokens and assumes it is "
                    "set."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="sharing",
        name="Sharing and scale",
        blurb=(
            "How many people take turns. This is where the fixed token "
            "rate is felt, and where the product hands off to the "
            "datacentre."
        ),
        limits="Concurrent-agent figures are Dell's; the single-lane queue in this twin is a simplification",
        region_ids=["workgroup", "queue"],
        options=[
            CatalogOption(
                id="single-developer",
                name="One person, one machine",
                summary="No queue, and most of the day idle.",
                details=(
                    "The small tier's intended use. Nothing waits, and the "
                    "flat cost is spread over one person's tasks, which is "
                    "the weakest case for the economics."
                ),
            ),
            CatalogOption(
                id="shared-workgroup",
                name="A workgroup sharing one machine",
                summary="The product's stated purpose: more use of the same purchase, and a queue.",
                details=(
                    "Dell's page gives the medium tier as a department of "
                    "ten or more. More people make the machine busier, "
                    "which improves the cost per task and lengthens the "
                    "wait. In this twin, two tasks ahead cost 48 seconds "
                    "(illustrative)."
                ),
            ),
            CatalogOption(
                id="scale-to-datacentre",
                name="Scale out to PowerEdge servers",
                summary="The same sandbox and policy model on datacentre hardware.",
                details=(
                    "Dell says OpenShell is supported across the Dell AI "
                    "Factory with NVIDIA, from workstations to PowerEdge "
                    "XE servers, so agents built at the desk can move to "
                    "a rack when the queue gets too long. The analysis "
                    "behind Dell's cost claim assumed such a mix of "
                    "workstations and servers, according to press "
                    "coverage."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="services-security",
        name="Dell Services and endpoint security",
        blurb=(
            "The part of the bundle that is not hardware or NVIDIA "
            "software: people to deploy it and protection for the machine "
            "itself."
        ),
        limits="Service scope and pricing are not stated in the sources read",
        region_ids=[],
        options=[
            CatalogOption(
                id="dell-services",
                name="Dell Services",
                summary="Four phases on Dell's page: strategise, implement, adopt, scale.",
                details=(
                    "Launch coverage describes the services as covering "
                    "strategy, hardware deployment, workflow alignment, "
                    "agent prioritisation and ongoing optimisation. "
                    "Dell's page also mentions deployment and lifecycle "
                    "services such as ProDeploy."
                ),
            ),
            CatalogOption(
                id="trusted-workspace",
                name="Dell Trusted Workspace with CrowdStrike Falcon",
                summary="Protection for the workstation below the operating system.",
                details=(
                    "Dell's page lists it in the software stack and "
                    "describes BIOS-level protection. It guards the "
                    "machine; the sandbox policy guards what the agent "
                    "does on it. They answer different questions."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cost-baseline",
        name="The cloud comparison",
        blurb=(
            "What the workstation is weighed against: a hosted model that "
            "bills per token and never makes anyone queue."
        ),
        limits="The workstation's price is not in the sources read, so this twin computes displaced spend, not payback on a quoted price",
        region_ids=["cloud"],
        options=[
            CatalogOption(
                id="per-token-api",
                name="A hosted API, billed per token",
                summary="Elastic capacity and a bill that follows usage.",
                details=(
                    "This twin prices it at $3.40 per million tokens, the "
                    "blended rate implied by a Dell executive's launch "
                    "anecdote of a billion tokens costing $3,400 "
                    "(SiliconANGLE). At that price the trace's 32,700 "
                    "tokens cost about $0.11. Real prices differ by model "
                    "and by input and output."
                ),
            ),
            CatalogOption(
                id="dells-commissioned-claim",
                name="Dell's commissioned cost claim",
                summary="The headline figure, with its owner named.",
                details=(
                    "Dell claims up to 87% lower spend than cloud APIs "
                    "over two years and break-even in as little as three "
                    "months, from an analysis it commissioned from "
                    "Signal65 and Futurum. Press coverage says the "
                    "analysis assumed multi-year deployments, a mix of "
                    "workstations and servers, and general, sales and "
                    "software development workloads; one outlet called "
                    "the figure difficult to verify. This twin does not "
                    "reproduce it. What its own arithmetic shows is that "
                    "a flat cost pays back only through utilisation."
                ),
            ),
        ],
    ),
]
