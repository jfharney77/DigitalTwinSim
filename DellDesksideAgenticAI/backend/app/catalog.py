"""Catalog for the Deskside Agentic AI twin — backend data.

Eleven categories: what a workgroup chooses when it runs agents on a machine
it owns. Each maps to regions of the map via ``region_ids``; use cases in
``usecases.py`` reference these ids (enforced in tests/test_catalog.py).
Product facts are from the sources in ``anatomy.py``. Anything described as a
claim is Dell's; behaviour attributed to NemoClaw or OpenShell is what
NVIDIA's documentation states; token rates and task sizes are illustrative.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="workstation",
        name="Workstation",
        blurb=L(
            standard=(
                "The fixed purchase. Its memory decides which models fit, and "
                "its GPU decides how fast tokens come out, for as long as the "
                "machine is owned."
            ),
            novice=(
                "The computer itself, and the one choice that cannot be "
                "undone later. How much memory it has decides which "
                "language models will fit inside it. How fast its GPU, the "
                "chip that runs the model, works decides how quickly "
                "answers are written out. Both stay the same for as long "
                "as the team owns the machine."
            ),
            expert=(
                "The fixed purchase: memory bounds model size, the GPU "
                "bounds token rate."
            ),
        ),
        limits="Dell publishes model sizes and concurrent-agent counts per system, and no tokens-per-second figure",
        region_ids=["gpu"],
        options=[
            CatalogOption(
                id="gb10-compact",
                name="Compact system on NVIDIA GB10",
                summary="The small tier: an individual or a small team, prototyping agents.",
                details=L(
                    standard=(
                        "Launch coverage calls it the Dell Pro Max with GB10; "
                        "Dell's page now lists it as Dell Pro Precision with "
                        "GB10, the small tier. Up to 128 GB of LPDDR5X memory, "
                        "models up to 200 billion parameters, and up to 26 "
                        "concurrent agents (Dell's figures). Launch coverage "
                        "disagrees on the low end: one report gives 30 to 200 "
                        "billion parameters, another says up to 30 billion."
                    ),
                    novice=(
                        "The smallest of the three machines. News coverage "
                        "at launch called it the Dell Pro Max with GB10, "
                        "and Dell's own page now lists it as Dell Pro "
                        "Precision with GB10, so both names refer to the "
                        "same small tier. By Dell's figures it has up to "
                        "128 GB of memory, runs models of up to 200 "
                        "billion parameters (parameters are the trained "
                        "numbers that make up a model, and more of them "
                        "means a bigger model), and can run up to 26 "
                        "agents at once. The news reports do not agree "
                        "about the smallest models it is meant for: one "
                        "says 30 to 200 billion parameters and another "
                        "says up to 30 billion."
                    ),
                    expert=(
                        "Dell Pro Max with GB10 in launch coverage, Dell "
                        "Pro Precision with GB10 on Dell's page. Up to 128 "
                        "GB LPDDR5X, models to 200 billion parameters, up "
                        "to 26 concurrent agents (Dell). Coverage "
                        "conflicts on the low end: 30 to 200 billion in "
                        "one report, up to 30 billion in another."
                    ),
                ),
            ),
            CatalogOption(
                id="xeon-rtx-tower",
                name="Tower with Xeon and RTX PRO Blackwell GPUs",
                summary="A conventional workstation tower with several discrete GPUs.",
                details=L(
                    standard=(
                        "Launch coverage names the Dell Pro Precision 9 tower: "
                        "Intel Xeon 600 processors and up to five NVIDIA RTX "
                        "PRO Blackwell Workstation Edition GPUs, for models of "
                        "30 to 500 billion parameters. Dell's page lists up to "
                        "4 TB of DDR5 for its Precision towers. Each GPU has "
                        "its own memory, reached over PCIe, which is the "
                        "arrangement the DellProMaxGB300 twin in this repo is "
                        "the counterpoint to."
                    ),
                    novice=(
                        "A traditional large desktop case with room for "
                        "several graphics cards. News coverage names the "
                        "Dell Pro Precision 9 tower, with Intel Xeon 600 "
                        "processors and up to five NVIDIA RTX PRO "
                        "Blackwell Workstation Edition graphics cards, for "
                        "models of 30 to 500 billion parameters. Dell's "
                        "page lists up to 4 TB of ordinary system memory "
                        "for its Precision towers. In this design each "
                        "graphics card has its own separate memory, and "
                        "data has to travel to it across a connection "
                        "inside the computer called PCIe. The "
                        "DellProMaxGB300 twin in this repo shows the "
                        "opposite design, where the processor and the GPU "
                        "share one memory."
                    ),
                    expert=(
                        "The Dell Pro Precision 9 tower in launch "
                        "coverage: Xeon 600 and up to five RTX PRO "
                        "Blackwell Workstation Edition GPUs, for 30 to 500 "
                        "billion parameters; Dell lists up to 4 TB DDR5. "
                        "Per-GPU memory behind PCIe, the arrangement the "
                        "DellProMaxGB300 twin is the counterpoint to."
                    ),
                ),
            ),
            CatalogOption(
                id="gb300-superchip",
                name="System on the NVIDIA GB300 superchip",
                summary="The medium and large tiers: a department, up to hundreds of users (Dell).",
                details=L(
                    standard=(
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
                    novice=(
                        "The largest machine. It is built around one "
                        "NVIDIA part, the GB300 Grace Blackwell Ultra "
                        "Desktop Superchip, which joins a processor and a "
                        "GPU so that they share one pool of memory. That "
                        "pool is 748 GB, and 252 GB of it is a very fast "
                        "kind called HBM3e. By Dell's figures it runs "
                        "models of up to 1 trillion parameters and up to "
                        "379 agents at once. News coverage at launch "
                        "called it the Dell Pro Max with GB300, and Dell's "
                        "page now says Dell Pro Precision with GB300. The "
                        "DellProMaxGB300 twin in this repo follows a "
                        "single request through this machine and explains "
                        "how a model too big for the fast memory still "
                        "runs."
                    ),
                    expert=(
                        "GB300 Grace Blackwell Ultra Desktop Superchip: "
                        "748 GB coherent memory, 252 GB HBM3e, models to 1 "
                        "trillion parameters, up to 379 concurrent agents "
                        "(Dell). Dell Pro Max with GB300 in coverage, Dell "
                        "Pro Precision with GB300 on Dell's page. See the "
                        "DellProMaxGB300 twin for one inference on it."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="agent-runtime",
        name="Agent runtime",
        blurb=L(
            standard=(
                "The program that plans and acts. It calls the model to decide "
                "and calls tools to do, and it runs inside the sandbox."
            ),
            novice=(
                "The agent: a program that is handed a goal and works out "
                "the steps on its own. To decide what to do next it asks "
                "the language model. To actually do something, such as "
                "open a file, it uses a tool. All of this happens inside "
                "the sandbox, a closed-off area that limits what the "
                "program can touch."
            ),
            expert=(
                "The planner and actor: model calls to decide, tool calls "
                "to do, all inside the sandbox."
            ),
        ),
        limits="NVIDIA describes NemoClaw as an early-preview reference stack for a trusted operator on one host",
        region_ids=["agent"],
        options=[
            CatalogOption(
                id="openclaw",
                name="OpenClaw on NemoClaw",
                summary="The default agent NemoClaw installs.",
                details=L(
                    standard=(
                        "NVIDIA describes NemoClaw as an open-source reference "
                        "stack for running agents more safely inside OpenShell "
                        "sandboxes. It installs OpenShell, applies the chosen "
                        "agent's integration layer and a versioned blueprint, "
                        "and by default installs OpenClaw as the agent. This "
                        "twin's trace is drawn for this option."
                    ),
                    novice=(
                        "NemoClaw is a free, open-source package from "
                        "NVIDIA. NVIDIA describes it as a worked example "
                        "of how to run agents more safely by keeping them "
                        "inside sandboxes made by a program called "
                        "OpenShell. When it is installed it sets up "
                        "OpenShell, adds the pieces that connect the "
                        "chosen agent to it, applies a numbered set of "
                        "settings NVIDIA calls a blueprint, and, unless "
                        "told otherwise, installs an agent named OpenClaw. "
                        "The step-by-step story in this twin assumes this "
                        "choice."
                    ),
                    expert=(
                        "NemoClaw is NVIDIA's open-source reference stack "
                        "for running agents in OpenShell sandboxes. It "
                        "installs OpenShell, the agent's integration layer "
                        "and a versioned blueprint, with OpenClaw as the "
                        "default agent. The trace is drawn for this "
                        "option."
                    ),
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
        blurb=L(
            standard=(
                "The list of what the agent may read, write and connect to. "
                "This is the choice that makes the second hero counter mean "
                "something."
            ),
            novice=(
                "The written list of what the agent is allowed to do: "
                "which folders it may read, which it may write to, and "
                "which addresses on the network it may contact. The twin "
                "keeps a count of what the rules refused, and this choice "
                "is what gives that count its meaning."
            ),
            expert=(
                "The agent's read, write and connect rules. This choice "
                "gives the second hero counter its meaning."
            ),
        ),
        limits="NVIDIA states that enforcement varies by host and is not applied to an agent run outside the managed gateway path",
        region_ids=["policy", "boundary"],
        options=[
            CatalogOption(
                id="no-egress",
                name="No outbound rule at all",
                summary="The policy this twin's trace runs under: one read path, one write path, no network.",
                details=L(
                    standard=(
                        "The strictest useful setting for confidential work. "
                        "NVIDIA documents the network policy as deny by "
                        "default, so a policy with no listed endpoint lets "
                        "nothing out. The cost is that the agent cannot fetch "
                        "a web page or install a package either; each of those "
                        "would be a refused request for the operator to look at."
                    ),
                    novice=(
                        "The tightest setting that still lets the agent do "
                        "useful work, meant for confidential material. "
                        "NVIDIA's documentation says the network rule "
                        "starts from no: nothing may connect outward "
                        "unless its destination is on the list. With an "
                        "empty list, nothing gets out at all. That has a "
                        "price. The agent cannot look at a web page or "
                        "download a piece of software either. Each time it "
                        "tries, the attempt is refused and shown to the "
                        "operator."
                    ),
                    expert=(
                        "The strictest useful setting. Network policy is "
                        "deny by default, so an empty endpoint list means "
                        "no egress. The agent also cannot fetch pages or "
                        "install packages; each attempt is a refused "
                        "request for the operator."
                    ),
                ),
            ),
            CatalogOption(
                id="balanced-tier",
                name="NemoClaw's Balanced tier",
                summary="The installer's default: a short list of package and model registries.",
                details=L(
                    standard=(
                        "NVIDIA documents that onboarding defaults to the "
                        "Balanced tier, which allows endpoints such as the npm "
                        "and PyPI package registries and Hugging Face, and that "
                        "a Restricted tier allows less. Everything unlisted is "
                        "still blocked and sent to the operator. An agent "
                        "under this tier can leave the desk for those hosts, "
                        "so tokens sent to cloud stays zero only if no model "
                        "provider is among them."
                    ),
                    novice=(
                        "The setting the installer picks unless you choose "
                        "another. NVIDIA's documentation says it allows a "
                        "short list of well-known addresses, such as the "
                        "npm and PyPI sites that programmers download "
                        "software packages from and Hugging Face, a site "
                        "that hosts models. A stricter ready-made setting, "
                        "Restricted, allows less. Anything not on the list "
                        "is still blocked and shown to the operator. Under "
                        "this setting the agent can reach those outside "
                        "sites, so the count of tokens sent to a cloud "
                        "model stays at zero only if none of the allowed "
                        "sites is a company that runs models."
                    ),
                    expert=(
                        "The onboarding default: npm, PyPI, Hugging Face "
                        "and similar endpoints allowed; a Restricted tier "
                        "allows less. Unlisted endpoints are still blocked "
                        "and escalated. Egress exists under this tier, so "
                        "tokens sent to cloud stays zero only if no model "
                        "provider is listed."
                    ),
                ),
            ),
            CatalogOption(
                id="open-egress",
                name="Open internet egress",
                summary="The widest tier: any host on the web ports.",
                details=L(
                    standard=(
                        "NVIDIA documents a tier that opens outbound "
                        "connections on ports 80 and 443 and warns it is for "
                        "trusted single-user use only. Under it the refused "
                        "step in this twin's trace would be an allowed one: "
                        "the test suite runs that counterfactual, and 19,800 "
                        "tokens of contract text leave the desk."
                    ),
                    novice=(
                        "The loosest ready-made setting. NVIDIA's "
                        "documentation says it allows outgoing connections "
                        "to any address over the two channels that "
                        "ordinary web traffic uses, numbered 80 and 443, "
                        "and warns that it is only for one trusted person "
                        "working alone. With this setting, the step in "
                        "this twin's story where the agent is refused "
                        "would go through. The twin's tests run that "
                        "what-if version, and in it 19,800 tokens of "
                        "contract text leave the desk."
                    ),
                    expert=(
                        "Opens outbound 80 and 443 to any host; NVIDIA "
                        "warns it is for trusted single-user use. Under it "
                        "the trace's refused step is allowed: the test "
                        "suite runs that counterfactual and 19,800 "
                        "contract tokens leave the desk."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="inference-route",
        name="Inference route",
        blurb=L(
            standard=(
                "Which model answers the agent. The agent does not choose and "
                "does not hold the credentials; the route is set outside the "
                "sandbox."
            ),
            novice=(
                "The setting that decides which language model answers "
                "when the agent asks a question. The agent has no say in "
                "it and never holds the password for a model service. The "
                "choice is made outside the closed-off area the agent runs "
                "in."
            ),
            expert=(
                "Which model answers. Set outside the sandbox; the agent "
                "neither chooses nor holds credentials."
            ),
        ),
        limits="NVIDIA: inference is routed through the OpenShell gateway and the agent never receives the provider API key",
        region_ids=["router"],
        options=[
            CatalogOption(
                id="local-model-server",
                name="A local model server",
                summary="Route to a model on the workstation: the configuration this product is sold for.",
                details=L(
                    standard=(
                        "NemoClaw's documented local providers are Ollama and "
                        "a vLLM server, either one already running or one "
                        "NemoClaw manages where supported. Prompts and outputs "
                        "stay on the machine, and the first hero counter is "
                        "zero as a result. The token rate is whatever the "
                        "hardware gives."
                    ),
                    novice=(
                        "The agent's questions go to a model running on "
                        "this same computer. NemoClaw's documentation "
                        "names two programs that can serve a model "
                        "locally, Ollama and vLLM. Either can already be "
                        "running, or, where that is supported, NemoClaw "
                        "can start and look after one itself. The "
                        "questions and the answers never leave the "
                        "machine, which is why the twin's first counter, "
                        "tokens sent to the cloud, reads zero. How fast "
                        "answers come depends only on the hardware."
                    ),
                    expert=(
                        "Documented local providers are Ollama and vLLM, "
                        "pre-existing or NemoClaw-managed where supported. "
                        "Prompts and outputs stay on the machine, so the "
                        "first hero counter is zero. Token rate is the "
                        "hardware's."
                    ),
                ),
            ),
            CatalogOption(
                id="hosted-provider",
                name="A hosted provider",
                summary="Route to NVIDIA's endpoints or another vendor's API.",
                details=L(
                    standard=(
                        "NemoClaw's documentation lists hosted providers "
                        "including NVIDIA endpoints, OpenAI, Anthropic and "
                        "Google Gemini. The sandbox and the policy still "
                        "apply to tools, but every prompt is sent to the "
                        "provider. The test suite runs this route over the "
                        "same task: 29,400 prompt tokens cross the boundary. "
                        "Nothing in the software forces the local choice; the "
                        "desk makes it."
                    ),
                    novice=(
                        "The agent's questions go to a model run by "
                        "another company and reached over the internet. "
                        "NemoClaw's documentation lists NVIDIA's own "
                        "service, OpenAI, Anthropic and Google Gemini "
                        "among the choices. The closed-off area and the "
                        "rule list still limit what the agent's tools can "
                        "do, but every question, with whatever documents "
                        "are inside it, is sent to that company. The "
                        "twin's tests run the same job this way, and "
                        "29,400 tokens of prompt text cross the boundary. "
                        "The software does not insist on the local choice. "
                        "The team does."
                    ),
                    expert=(
                        "Hosted providers include NVIDIA endpoints, "
                        "OpenAI, Anthropic and Google Gemini. Sandbox and "
                        "policy still govern tools, but every prompt goes "
                        "to the provider: 29,400 prompt tokens cross the "
                        "boundary in the test suite's run of the same "
                        "task. Nothing in the software forces local."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="model",
        name="Model",
        blurb=L(
            standard=(
                "The open-weight model resident in the workstation's memory. "
                "Its size has to fit the machine, and its quality has to fit "
                "the job."
            ),
            novice=(
                "The language model that lives in the workstation's "
                "memory. It is open-weight, meaning its trained numbers "
                "are published so anyone can run their own copy. Two "
                "things have to be true of it: it has to be small enough "
                "to fit in the machine, and good enough at the work the "
                "team needs done."
            ),
            expert=(
                "The resident open-weight model: sized to the memory, "
                "chosen for the job."
            ),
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
                details=L(
                    standard=(
                        "Dell's argument at launch was that more than half of "
                        "agentic workflows already run on open-weight models "
                        "(Dell's figure). A larger model fits fewer "
                        "concurrent agents in the same memory and generates "
                        "more slowly, so model choice is also a queue choice."
                    ),
                    novice=(
                        "At launch Dell argued that more than half of the "
                        "work agents do already runs on open-weight "
                        "models. That figure is Dell's. Choosing a model "
                        "is a trade. A bigger model takes more of the "
                        "memory, so fewer agents can run beside it, and it "
                        "writes its answers more slowly. So choosing a "
                        "model is also choosing how long people will wait."
                    ),
                    expert=(
                        "Dell's launch argument: more than half of agentic "
                        "workflows already run on open-weight models "
                        "(Dell's figure). A larger model fits fewer "
                        "concurrent agents and generates more slowly, so "
                        "model choice is a queue choice."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="tools",
        name="Tools and blueprints",
        blurb=L(
            standard=(
                "What the agent can do besides think. Every tool is a way to "
                "act, so every tool is something the policy has to cover."
            ),
            novice=(
                "The things the agent can do apart from producing text, "
                "such as reading a file or running a command. Each tool is "
                "a way for the agent to change something in the real "
                "world, so the rules have to say something about every one "
                "of them."
            ),
            expert=(
                "The agent's actions. Each tool is a capability the policy "
                "must cover."
            ),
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
                details=L(
                    standard=(
                        "NVIDIA documents OpenShell's filesystem policy as "
                        "confining reads and writes to allowed paths, fixed "
                        "when the sandbox is created. Giving the agent "
                        "separate read and write scopes means it can add an "
                        "output without being able to change its sources."
                    ),
                    novice=(
                        "NVIDIA's documentation says OpenShell limits the "
                        "agent to reading and writing only in the folders "
                        "it has been allowed, and that this list is set "
                        "when the closed-off area is created and does not "
                        "change afterwards. Giving the agent one folder it "
                        "can only read and a different folder it can write "
                        "to has a useful effect: it can save new work, and "
                        "it cannot alter the documents it was given."
                    ),
                    expert=(
                        "OpenShell's filesystem policy confines reads and "
                        "writes to allowed paths, fixed at sandbox "
                        "creation. Separate read and write scopes let the "
                        "agent add output without changing its sources."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="local-data",
        name="Local data",
        blurb=L(
            standard=(
                "The files the agents work on. The product's premise is that "
                "they are already inside the organisation and should stay "
                "there."
            ),
            novice=(
                "The documents the agents work on. The product starts from "
                "the idea that these already sit inside the organisation's "
                "own walls and ought to stay there, not be sent to someone "
                "else's computers."
            ),
            expert=(
                "The files the agents read. The premise: they are "
                "on-premises already and stay there."
            ),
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
        blurb=L(
            standard=(
                "A person owns the policy. Refused requests come to them, and "
                "what they approve becomes part of what the agent can do."
            ),
            novice=(
                "One named person is responsible for the rule list. When "
                "the agent is refused something, the refusal is shown to "
                "them. If they approve it, the agent is allowed to do that "
                "thing from then on."
            ),
            expert=(
                "A person owns the policy: refusals come to them, "
                "approvals extend it."
            ),
        ),
        limits="NVIDIA recommends reviewing each blocked request before approving it",
        region_ids=["operator"],
        options=[
            CatalogOption(
                id="review-blocked-requests",
                name="Review of blocked requests",
                summary="An unlisted endpoint is blocked and shown to the operator.",
                details=L(
                    standard=(
                        "NVIDIA documents that OpenShell blocks the request "
                        "and prompts the operator in its terminal interface, "
                        "and that an approved endpoint is merged into the "
                        "policy for the life of that sandbox. In this twin's "
                        "trace the operator declines. An operator who "
                        "approves everything has an open policy with extra "
                        "steps, which is the failure the DellFortZero twin in "
                        "this repo describes for zero trust."
                    ),
                    novice=(
                        "NVIDIA's documentation says that OpenShell stops "
                        "a request to an address that is not on the list "
                        "and asks the operator about it on their screen. "
                        "If they approve, that address is added to the "
                        "rules for as long as that closed-off area exists. "
                        "In this twin's story the operator says no. There "
                        "is a way for this to go wrong. A person who "
                        "approves everything they are asked has, in "
                        "effect, no rules at all, only extra clicks. The "
                        "DellFortZero twin in this repo describes the same "
                        "failure in security systems built on checking "
                        "every request."
                    ),
                    expert=(
                        "OpenShell blocks the request and prompts the "
                        "operator in its terminal UI; an approved endpoint "
                        "is merged into the policy for the sandbox's "
                        "lifetime. Here the operator declines. Approving "
                        "everything is an open policy with extra steps, "
                        "the failure the DellFortZero twin describes for "
                        "zero trust."
                    ),
                ),
            ),
            CatalogOption(
                id="telemetry-off",
                name="Telemetry switched off",
                summary="NemoClaw reports anonymous usage by default; one setting stops it.",
                details=L(
                    standard=(
                        "NVIDIA documents that NemoClaw sends anonymous "
                        "telemetry by default, that the payloads exclude user "
                        "content, credentials and file paths, and that "
                        "setting NEMOCLAW_DISABLE_TELEMETRY=1 disables it. A "
                        "desk that means nothing leaves should set it. The "
                        "twin's counter counts model tokens and assumes it is "
                        "set."
                    ),
                    novice=(
                        "Telemetry is "
                        + term(
                            "telemetry",
                            "a program quietly reporting how it is being "
                            "used back to the people who made it",
                        )
                        + ". NVIDIA's documentation says NemoClaw does this "
                        "by default, without names attached, and that the "
                        "reports leave out the user's content, passwords "
                        "and file locations. One setting, "
                        "NEMOCLAW_DISABLE_TELEMETRY=1, turns it off. A "
                        "team that really means nothing leaves the desk "
                        "should turn it off. The twin's counter counts "
                        "only text sent to a model, and assumes this "
                        "setting is on."
                    ),
                    expert=(
                        "NemoClaw sends anonymous telemetry by default, "
                        "excluding user content, credentials and file "
                        "paths; NEMOCLAW_DISABLE_TELEMETRY=1 disables it. "
                        "A no-egress desk should set it. The twin's "
                        "counter counts model tokens and assumes it is "
                        "set."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="sharing",
        name="Sharing and scale",
        blurb=L(
            standard=(
                "How many people take turns. This is where the fixed token "
                "rate is felt, and where the product hands off to the "
                "datacentre."
            ),
            novice=(
                "How many people share the machine and take turns on it. "
                "The machine writes answers at a fixed speed, and this is "
                "where people feel that as waiting. It is also the point "
                "where a team outgrows a desk and moves the work to "
                "servers in a datacentre."
            ),
            expert=(
                "The number of users. Where the fixed token rate becomes a "
                "queue, and where the desk hands off to the datacentre."
            ),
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
                details=L(
                    standard=(
                        "Dell says OpenShell is supported across the Dell AI "
                        "Factory with NVIDIA, from workstations to PowerEdge "
                        "XE servers, so agents built at the desk can move to "
                        "a rack when the queue gets too long. The analysis "
                        "behind Dell's cost claim assumed such a mix of "
                        "workstations and servers, according to press "
                        "coverage."
                    ),
                    novice=(
                        "Dell says OpenShell is supported across its range "
                        "of AI systems built with NVIDIA, from "
                        "workstations under a desk up to PowerEdge XE "
                        "servers in a datacentre. So an agent and its "
                        "rules that were built at the desk can be moved to "
                        "a rack of servers when the wait gets too long. "
                        "According to press coverage, the study behind "
                        "Dell's cost claim assumed exactly such a mix of "
                        "workstations and servers."
                    ),
                    expert=(
                        "OpenShell is supported across the Dell AI Factory "
                        "with NVIDIA, workstations to PowerEdge XE, so "
                        "desk-built agents move to a rack when the queue "
                        "grows. The analysis behind Dell's cost claim "
                        "assumed that mix, per press coverage."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="services-security",
        name="Dell Services and endpoint security",
        blurb=L(
            standard=(
                "The part of the bundle that is not hardware or NVIDIA "
                "software: people to deploy it and protection for the machine "
                "itself."
            ),
            novice=(
                "Everything in the package that is neither a computer nor "
                "NVIDIA's software. That means people from Dell who help "
                "set it up, and protection for the workstation itself."
            ),
            expert=(
                "The non-hardware, non-NVIDIA part: deployment services "
                "and platform security."
            ),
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
                details=L(
                    standard=(
                        "Dell's page lists it in the software stack and "
                        "describes BIOS-level protection. It guards the "
                        "machine; the sandbox policy guards what the agent "
                        "does on it. They answer different questions."
                    ),
                    novice=(
                        "Dell's page lists this as part of the software "
                        "that comes with the product and describes it as "
                        "protection at the level of the BIOS, "
                        + term(
                            "BIOS",
                            "the small program a computer runs before its "
                            "operating system starts",
                        )
                        + ". It protects the machine. The agent's rule list "
                        "protects against what the agent might do on that "
                        "machine. Those are two different jobs, and one "
                        "does not replace the other."
                    ),
                    expert=(
                        "Listed in Dell's software stack as BIOS-level "
                        "protection. It guards the machine; sandbox policy "
                        "guards the agent's actions. Different questions."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cost-baseline",
        name="The cloud comparison",
        blurb=L(
            standard=(
                "What the workstation is weighed against: a hosted model that "
                "bills per token and never makes anyone queue."
            ),
            novice=(
                "The alternative the workstation is compared with: a "
                "language model run by another company, which charges for "
                "every token and has so much capacity that nobody ever "
                "waits in a line."
            ),
            expert=(
                "The comparison: a hosted per-token model with no queue."
            ),
        ),
        limits="The workstation's price is not in the sources read, so this twin computes displaced spend, not payback on a quoted price",
        region_ids=["cloud"],
        options=[
            CatalogOption(
                id="per-token-api",
                name="A hosted API, billed per token",
                summary="Elastic capacity and a bill that follows usage.",
                details=L(
                    standard=(
                        "This twin prices it at $3.40 per million tokens, the "
                        "blended rate implied by a Dell executive's launch "
                        "anecdote of a billion tokens costing $3,400 "
                        "(SiliconANGLE). At that price the trace's 32,700 "
                        "tokens cost about $0.11. Real prices differ by model "
                        "and by input and output."
                    ),
                    novice=(
                        "A hosted model charges by the token, usually "
                        "quoted as a price for each million. This twin "
                        "uses $3.40 per million. That number is worked out "
                        "from a story a Dell executive told at launch, "
                        "reported by SiliconANGLE, about a billion tokens "
                        "costing $3,400. At that price the 32,700 tokens "
                        "in this twin's story would cost about 11 cents. "
                        "Real prices vary from model to model, and text "
                        "sent in is usually priced differently from text "
                        "sent back."
                    ),
                    expert=(
                        "Priced here at $3.40 per million tokens, the "
                        "blended rate implied by a Dell executive's "
                        "anecdote of a billion tokens for $3,400 "
                        "(SiliconANGLE). The trace's 32,700 tokens cost "
                        "about $0.11. Real prices vary by model and by "
                        "input and output."
                    ),
                ),
            ),
            CatalogOption(
                id="dells-commissioned-claim",
                name="Dell's commissioned cost claim",
                summary="The headline figure, with its owner named.",
                details=L(
                    standard=(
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
                    novice=(
                        "Dell claims the product costs up to 87% less than "
                        "cloud model services over two years, and pays for "
                        "itself in as little as three months. The number "
                        "comes from a study Dell commissioned, meaning "
                        "paid for, from two analyst firms, Signal65 and "
                        "Futurum. Press coverage says the study assumed "
                        "the machines are kept for several years, that "
                        "workstations and servers are used together, and "
                        "that the work is a mix of general office, sales "
                        "and software development tasks. One news outlet "
                        "called the figure difficult to verify. This twin "
                        "does not try to reproduce it. What the twin's own "
                        "sums do show is simpler: a machine with a flat "
                        "cost only pays for itself if it is kept busy."
                    ),
                    expert=(
                        "Dell claims up to 87% lower spend than cloud APIs "
                        "over two years and break-even in as little as "
                        "three months, from a commissioned Signal65 and "
                        "Futurum analysis. Reported assumptions: "
                        "multi-year deployments, mixed workstations and "
                        "servers, general, sales and software development "
                        "workloads; one outlet called it difficult to "
                        "verify. Not reproduced here. The twin's "
                        "arithmetic shows only that a flat cost pays back "
                        "through utilisation."
                    ),
                ),
            ),
        ],
    ),
]
