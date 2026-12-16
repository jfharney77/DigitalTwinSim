"""Use cases: three configurations of a Pro Max Plus, as backend data.

Each one is a build sheet whose category and option ids must resolve
against ``catalog.py`` — enforced in ``tests/test_catalog.py``. The
narratives are written for a reader who understands computers but has not
run a large model locally before.

All three turn on the same property from different directions: the model is
resident on the machine, so the data never leaves it and the network is not
in the loop. What differs is which consequence of that matters — legal
exposure, iteration speed, or the simple absence of connectivity.
"""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="regulated-review",
        title="Case review on material that cannot leave the building",
        summary=(
            "A clinical or legal reviewer puts confidential documents "
            "through a 109-billion-parameter model that runs entirely on "
            "the laptop in front of them."
        ),
        narrative=[
            L(
                standard=(
                    "The blocking problem in regulated work is rarely that the "
                    "model is not good enough. It is that the material cannot be "
                    "sent anywhere. A patient record, a sealed filing, an "
                    "unannounced merger — pasting any of these into a hosted "
                    "assistant is a disclosure, and no amount of contractual "
                    "assurance about retention makes it stop being one. So the "
                    "capability sits unused next to the people who would benefit "
                    "most from it."
                ),
                novice=(
                    "In work governed by strict rules, the thing that stops "
                    "people using AI is seldom that the AI is not good enough. "
                    "It is that the documents may not be sent anywhere. Think "
                    "of a patient's record, a court filing that has been "
                    "sealed, or a company merger that has not been announced. "
                    "Pasting any of these into an online AI assistant gives "
                    "the information to someone else. No promise in a contract "
                    "about how long it is kept changes that. So the tool goes "
                    "unused, right beside the people it would help most."
                ),
                expert=(
                    "In regulated work the blocker is rarely model quality. It "
                    "is that the material cannot leave: pasting a patient "
                    "record or sealed filing into a hosted assistant is a "
                    "disclosure whatever the retention terms."
                ),
            ),
            L(
                standard=(
                    "A discrete NPU with 64 GB of its own memory removes the "
                    "question rather than answering it. The model is loaded onto "
                    "the card in the morning and stays there. Every token is "
                    "produced on the machine, the network plays no part after "
                    "load, and there is no log on anyone else's infrastructure "
                    "because no request was ever made. The security review stops "
                    "being about a vendor's data handling and becomes the ordinary "
                    "endpoint question the organization already knows how to "
                    "answer — full-disk encryption, device management, who has the "
                    "laptop."
                ),
                novice=(
                    "A separate AI card with 64 GB of memory of its own does "
                    "not answer that worry. It makes the worry go away. The "
                    "model is loaded onto the card in the morning and stays "
                    "there. Every word of every answer is produced inside the "
                    "laptop. The network plays no part once the model is "
                    "loaded. No record exists on anyone else's computers, "
                    "because no request was ever sent to them. The security "
                    "check is no longer about how some supplier handles data. "
                    "It becomes the ordinary question about any laptop, which "
                    "the organisation already knows how to answer: is the "
                    "drive encrypted, is the device managed, and who has it."
                ),
                expert=(
                    "The model loads onto the card and stays resident. Every "
                    "token is produced on the machine, the network is unused "
                    "after load, and no third-party log exists. The review "
                    "becomes the endpoint question: disk encryption, device "
                    "management, custody."
                ),
            ),
            L(
                standard=(
                    "The configuration follows from that single requirement. Use "
                    "all 64 GB of the card, because the whole point is to run a model "
                    "good enough that people prefer it to no model at all. Size "
                    "host memory and the processor for ordinary work, since neither "
                    "affects what the card can hold. Then spend the remaining "
                    "effort on the part that actually determines whether this "
                    "succeeds: evaluating the quantized model on the real task, "
                    "with real documents, before anyone relies on it."
                ),
                novice=(
                    "The choice of parts follows from that one requirement. "
                    "Use all 64 GB of the card. The whole point is to run a "
                    "model good enough that people would sooner use it than go "
                    "without. Choose the laptop's ordinary memory and "
                    "processor for ordinary work, because neither changes what "
                    "the card can hold. Then put the remaining effort where "
                    "success is really decided. The model has been compressed "
                    "to fit, so test it on the real task with real documents "
                    "before anyone relies on it."
                ),
                expert=(
                    "Use all 64 GB: the model must be good enough to be "
                    "preferred to none. Size host memory and CPU for ordinary "
                    "work. Spend the effort on evaluating the quantized model "
                    "on the real task before anyone relies on it."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="promax16plus", qty=1,
                rationale=(
                    "Portable enough to be the reviewer's only machine, "
                    "which matters — a second device that must be "
                    "collected from a locker gets used once."
                ),
            ),
            UseCaseItem(
                category_id="npu", option_id="ai100-dual", qty=1,
                rationale=(
                    "Both NPUs and all 64 GB. A model too small to be trusted "
                    "on the task is worse than none, because it will be "
                    "trusted anyway."
                ),
            ),
            UseCaseItem(
                category_id="models", option_id="large-moe", qty=1,
                rationale=(
                    "A ~109B mixture-of-experts model: frontier-class "
                    "quality, and its architecture spends memory rather "
                    "than bandwidth, which is the trade this card wins."
                ),
            ),
            UseCaseItem(
                category_id="host-cpu", option_id="cpu-balanced", qty=1,
                rationale=(
                    "The CPU is idle during generation, so size it for the "
                    "day job and not for the model."
                ),
            ),
            UseCaseItem(
                category_id="sysmem", option_id="mem-32", qty=1,
                rationale=(
                    "The model does not live in system memory, so the "
                    "usual instinct to over-buy DRAM does not apply."
                ),
            ),
            UseCaseItem(
                category_id="storage", option_id="ssd-2tb", qty=1,
                rationale=(
                    "Room for the model plus a domain-tuned variant to "
                    "compare it against."
                ),
            ),
            UseCaseItem(
                category_id="toolchain", option_id="quantization", qty=1,
                rationale=(
                    "Four-bit (MXINT4) weights, about 4.5 bits each in this twin's estimate, are what make 109B parameters fit — "
                    "so the accuracy cost has to be measured on the actual "
                    "task, not assumed from a benchmark."
                ),
            ),
            UseCaseItem(
                category_id="deployment", option_id="data-residency", qty=1,
                rationale=(
                    "The architectural property is the security control "
                    "here; everything else is supporting evidence."
                ),
            ),
        ],
        outcomes=[
            Stat(label="Data leaving the device", value="None, after model load"),
            Stat(label="Model", value="~109B parameters, resident"),
            Stat(label="Sustained rate", value="~21 tokens/second (illustrative)"),
            Stat(label="Network required", value="No"),
        ],
    ),
    UseCase(
        id="agent-dev-loop",
        title="Building agents without a metered API in the loop",
        summary=(
            "An engineer iterates on prompts, tools, and evaluation runs "
            "against a locally resident model — no per-token cost, no rate "
            "limit, no round trip."
        ),
        narrative=[
            L(
                standard=(
                    "Developing anything agentic means running the model an "
                    "absurd number of times. Every prompt change is a re-run, "
                    "every tool signature is a re-run, and any evaluation worth "
                    "trusting is hundreds of runs across a fixed set of cases. "
                    "Against a hosted API that loop is metered, rate-limited, and "
                    "separated from the developer by a network round trip that "
                    "shows up in every iteration."
                ),
                novice=(
                    "An AI agent is a program that uses a model to work "
                    "through a task step by step. Building one means running "
                    "the model an enormous number of times. Every change to "
                    "the instructions means another run. So does every change "
                    "to the tools the agent may call. A test worth trusting is "
                    "hundreds of runs over a fixed set of cases. When the "
                    "model is rented over the internet, every one of those "
                    "runs is charged for, the number per minute is limited, "
                    "and each has to travel across the network and back."
                ),
                expert=(
                    "Agent development is re-runs: every prompt change, every "
                    "tool signature, and hundreds of runs per trustworthy "
                    "evaluation. Against a hosted API the loop is metered, "
                    "rate-limited and a network round trip away."
                ),
            ),
            L(
                standard=(
                    "A resident model changes the economics of experimenting. The "
                    "marginal cost of a run is electricity, so the natural "
                    "instinct — try it and see — stops being something to ration. "
                    "The evaluation suite can run on every commit rather than "
                    "before releases. And because the compiled model is fixed, the "
                    "results are reproducible in a way that a hosted endpoint, "
                    "which may be silently updated beneath you, is not."
                ),
                novice=(
                    "A model that is loaded on the laptop changes what it "
                    "costs to try things. One more run costs only electricity. "
                    "The natural urge to try something and see what happens no "
                    "longer has to be held back. The full set of tests can be "
                    "run after every change to the code, and not just before a "
                    "release. And the results can be repeated exactly, because "
                    "the prepared model never changes. A model rented over the "
                    "internet may be updated by its owner without notice."
                ),
                expert=(
                    "A resident model makes the marginal run cost electricity: "
                    "experiments stop being rationed and the evaluation suite "
                    "runs on every commit. The compiled model is fixed, so "
                    "results reproduce, unlike a hosted endpoint that may be "
                    "silently updated."
                ),
            ),
            L(
                standard=(
                    "This configuration favours several resident models over one "
                    "very large one. Agents spend most of their time on work that "
                    "does not need a frontier model — routing, classification, "
                    "embedding for retrieval — and only occasionally on the hard "
                    "reasoning step. Holding a generalist, a small fast model, and "
                    "an embedding model in the pool simultaneously means switching "
                    "between them costs nothing, which is worth more in this "
                    "workload than raw capability. The production system will "
                    "still call a hosted frontier model; the point is that the "
                    "development loop no longer has to."
                ),
                novice=(
                    "For this work it is better to keep several models loaded "
                    "than one very large one. An agent spends most of its time "
                    "on jobs that do not need the best model: deciding where a "
                    "request should go, sorting things into categories, "
                    "finding relevant documents. Only now and then does it "
                    "reach a hard step of reasoning. With a general model, a "
                    "small quick model and a document-finding model all loaded "
                    "together, moving between them takes no time. That is "
                    "worth more here than raw ability. The finished product "
                    "will still use a top model rented over the internet. The "
                    "point is that building and testing it no longer has to."
                ),
                expert=(
                    "Favour several resident models: agents mostly route, "
                    "classify and embed, and only occasionally reason hard. A "
                    "generalist, a small fast model and an embedding model in "
                    "the pool make switching free. Production still calls a "
                    "hosted frontier model; the development loop does not have "
                    "to."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="promax18plus", qty=1,
                rationale=(
                    "Evaluation sweeps run for hours, so thermal headroom "
                    "is the difference between finishing and throttling. "
                    "The 18-inch card option is reported, not confirmed."
                ),
            ),
            UseCaseItem(
                category_id="npu", option_id="ai100-dual", qty=1,
                rationale=(
                    "The card's two 32 GB banks hold three models at once, which "
                    "matters more here than holding one enormous one."
                ),
            ),
            UseCaseItem(
                category_id="models", option_id="multi-model", qty=1,
                rationale=(
                    "Generalist, embedding model, and a small router — "
                    "resident together, so switching costs nothing."
                ),
            ),
            UseCaseItem(
                category_id="toolchain", option_id="onnx-compile", qty=1,
                rationale=(
                    "Ahead-of-time compilation fixes the model, which is "
                    "what makes an evaluation run reproducible."
                ),
            ),
            UseCaseItem(
                category_id="host-cpu", option_id="cpu-top", qty=1,
                rationale=(
                    "Chosen for the build, the container stack, and the "
                    "test harness — not for the model."
                ),
            ),
            UseCaseItem(
                category_id="sysmem", option_id="mem-64", qty=1,
                rationale=(
                    "Local services, containers, and datasets alongside "
                    "the agent under development."
                ),
            ),
            UseCaseItem(
                category_id="storage", option_id="ssd-4tb", qty=1,
                rationale=(
                    "A model library with variants adds up fast; keeping "
                    "it off the OS drive makes re-imaging survivable."
                ),
            ),
            UseCaseItem(
                category_id="thermal-power", option_id="sustained-cooling", qty=1,
                rationale=(
                    "The metric that matters is the rate held over an "
                    "hour-long sweep, not a peak figure."
                ),
            ),
        ],
        outcomes=[
            Stat(label="Marginal cost per run", value="Electricity"),
            Stat(label="Rate limits", value="None"),
            Stat(label="Models resident together", value="3"),
            Stat(label="Reproducibility", value="Fixed compiled model"),
        ],
    ),
    UseCase(
        id="disconnected-field",
        title="A field engineer where there is no connectivity at all",
        summary=(
            "Diagnostics, manuals, and technical reasoning on a machine in "
            "a substation, a ship, or a mine — places where the network is "
            "not slow but absent."
        ),
        narrative=[
            L(
                standard=(
                    "There is a category of work where connectivity is not a "
                    "quality-of-service problem but a fact of the environment: "
                    "below decks, underground, inside a substation, at a remote "
                    "site whose satellite link is reserved for telemetry. The "
                    "people doing that work are often the ones with the least "
                    "margin for error and the least access to a specialist, which "
                    "is precisely the gap an assistant would fill — and precisely "
                    "where a hosted one is useless."
                ),
                novice=(
                    "In some kinds of work the lack of a network connection is "
                    "not a nuisance. It is simply how the place is: below the "
                    "decks of a ship, underground, inside an electrical "
                    "substation, or at a remote site whose one satellite link "
                    "is kept for instrument readings. The people who work in "
                    "such places often have the least room for mistakes and "
                    "the least chance of reaching a specialist. That is "
                    "exactly where an AI assistant would help most. It is also "
                    "exactly where one that depends on the internet is no use "
                    "at all."
                ),
                expert=(
                    "Places where connectivity is absent, not slow: below "
                    "decks, underground, in a substation, on a telemetry-only "
                    "satellite link. Least margin, least access to a "
                    "specialist, and a hosted assistant is useless."
                ),
            ),
            L(
                standard=(
                    "On-device inference is not a degraded fallback here; it is "
                    "the only architecture that works. Load the model and the "
                    "relevant documentation before leaving, and the machine is "
                    "self-contained for the duration. The final step of this "
                    "twin's trace is exactly this scenario: disconnect the network "
                    "and no counter moves, because nothing after model load ever "
                    "depended on anything outside the chassis."
                ),
                novice=(
                    "Here, running the model on the laptop is not a "
                    "second-best substitute. It is the only arrangement that "
                    "works. Load the model and the manuals you will need "
                    "before setting out, and the laptop needs nothing else for "
                    "the whole trip. The last step of this twin's trace shows "
                    "exactly this. The network is disconnected and none of the "
                    "counters changes, because after the model was loaded "
                    "nothing ever depended on anything outside the laptop."
                ),
                expert=(
                    "On-device inference is the only architecture that works "
                    "here. Load model and documentation before leaving. The "
                    "trace's final step is this case: disconnect the network "
                    "and no counter moves."
                ),
            ),
            L(
                standard=(
                    "This is also where the twin touches the rest of the repo's "
                    "edge story. Dell's NativeEdge platform exists to manage "
                    "estates of distributed machines that are rarely, briefly, or "
                    "unpredictably connected — pushing a validated model out when "
                    "a window opens and knowing which build landed where. The "
                    "laptop is one endpoint in that estate. Fleet tooling is what "
                    "keeps the model on it current without assuming someone can "
                    "download sixty gigabytes over a field connection."
                ),
                novice=(
                    "This is also where the twin meets the rest of this "
                    "project's account of computers far from the data centre. "
                    "Dell's NativeEdge product manages large numbers of "
                    "scattered machines that are connected only rarely, "
                    "briefly or unpredictably. When a connection appears, it "
                    "sends out a tested model and records which version "
                    "reached which machine. The laptop is one of those "
                    "machines. Tools of that kind keep its model up to date "
                    "without assuming that anyone can download sixty gigabytes "
                    "from the field."
                ),
                expert=(
                    "NativeEdge manages estates of intermittently connected "
                    "machines: push a validated model when a window opens, "
                    "know which build landed where. The laptop is one "
                    "endpoint; fleet tooling keeps its model current without a "
                    "60 GB field download."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="promax16plus", qty=1,
                rationale=(
                    "It has to be carried to the site, so the 16-inch "
                    "chassis is the practical ceiling."
                ),
            ),
            UseCaseItem(
                category_id="npu", option_id="ai100-single", qty=1,
                rationale=(
                    "A mid-size model handles diagnostics and manual "
                    "lookup well; it fits one NPU's 32 GB, which keeps "
                    "draw down and leaves the second NPU free."
                ),
            ),
            UseCaseItem(
                category_id="models", option_id="dense-mid", qty=1,
                rationale=(
                    "A dense mid-size model with generous KV cache room — "
                    "long manuals matter more here than frontier reasoning."
                ),
            ),
            UseCaseItem(
                category_id="storage", option_id="ssd-2tb", qty=1,
                rationale=(
                    "The model plus the entire documentation corpus, "
                    "because neither can be fetched on site."
                ),
            ),
            UseCaseItem(
                category_id="thermal-power", option_id="adapter", qty=1,
                rationale=(
                    "On battery the model still runs, at a lower held "
                    "wattage — which is the difference between usable and "
                    "not when there is no outlet."
                ),
            ),
            UseCaseItem(
                category_id="accelerators", option_id="igpu-npu", qty=1,
                rationale=(
                    "The integrated NPU handles always-on transcription of "
                    "spoken notes at negligible power."
                ),
            ),
            UseCaseItem(
                category_id="deployment", option_id="fleet", qty=1,
                rationale=(
                    "Knowing which model build is on which field machine, "
                    "and updating it when a connection window opens."
                ),
            ),
            UseCaseItem(
                category_id="toolchain", option_id="ai-studio", qty=1,
                rationale=(
                    "Packaging one validated model for a fleet of field "
                    "laptops is a different job from compiling it once."
                ),
            ),
        ],
        outcomes=[
            Stat(label="Connectivity required on site", value="None"),
            Stat(label="Corpus", value="Model and manuals, resident locally"),
            Stat(label="On battery", value="Reduced sustained wattage (assumed)"),
            Stat(label="Update path", value="Fleet push when a window opens"),
        ],
    ),
]
